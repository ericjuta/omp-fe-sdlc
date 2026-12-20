#!/usr/bin/env python3
"""Run omp-fe-sdlc skill-availability evals as bounded headless Oh My Pi sessions.

Each case runs in a fresh deterministic fixture built by evals/fixture.py. `--arm`
controls whether the plugin's skills are available through a one-shot `--config`
overlay for that process only:

  skill  the checkout's skills/ directory is pinned via skills.customDirectories;
         namespaced copies of the same skills are ignored.
  none   every plugin skill is ignored (bare and namespaced names).

Rows record which plugin skills were opened, whether an expected skill was opened,
the final answer, model usage and timing. Grading is offline in evals/grade.py.

  python3 evals/run.py --preflight --cases evals/cases.json
  python3 evals/run.py --arm skill --cases evals/cases-smoke.json --out /tmp/fe-skill.jsonl
  python3 evals/run.py --arm none  --cases evals/cases-smoke.json --out /tmp/fe-none.jsonl
  python3 evals/grade.py /tmp/fe-skill.jsonl

Needs a working `omp` with model access to run sessions. Preflight, --help and
importing this module need neither.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

try:  # `python3 evals/run.py` has evals/ on sys.path; `import evals.run` does not.
    from . import cases as cases_mod
    from . import fixture
except ImportError:
    import cases as cases_mod  # type: ignore[no-redef]
    import fixture  # type: ignore[no-redef]

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"
TOOLS = "read,eval,grep,glob,bash,find,edit,write"
SESSION_FLAGS = ("--no-extensions", "--no-rules", "--no-lsp", "--no-title", "--no-context-files")
SKILL_URI = re.compile(r"skill://([a-z0-9-]+)")
MAX_JOBS = 3


def message_text(msg: dict) -> str:
    content = msg.get("content")
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    return "".join(
        part.get("text", "") for part in content if isinstance(part, dict) and part.get("type") == "text"
    )


def skills_in_call(tool: str, args: dict, known: set[str]) -> list[str]:
    """Plugin skill names loaded by one tool call.

    Only reads of `skill://<name>/...` and eval code loading the same URI count.
    A write or edit that merely mentions a skill URI is not a load.
    """
    if tool == "read":
        text = str(args.get("path", ""))
    elif tool == "eval":
        text = str(args.get("code", ""))
    else:
        return []
    found: list[str] = []
    for match in SKILL_URI.finditer(text):
        name = match.group(1)
        if name in known and name not in found:
            found.append(name)
    return found


def overlay_text(arm: str, skills_dir: Path, skills: tuple[str, ...]) -> str:
    """One-shot OMP config overlay for an arm."""
    lines = ["skills:"]
    if arm == "skill":
        lines.append("  customDirectories:")
        lines.append(f"    - {json.dumps(str(skills_dir))}")
    lines.append("  ignoredSkills:")
    for name in sorted(skills):
        patterns = [f"*/**/{name}", f"*/**/{name}~*"]
        if arm == "none":
            patterns.insert(0, name)
        lines.extend(f"    - {json.dumps(pattern)}" for pattern in patterns)
    return "\n".join(lines) + "\n"


def classify_stop(stop: str, returncode: int | None, elapsed: float, max_time: int, answer: str) -> str:
    """Label an OMP max-time stop as deadline.

    OMP enforces --max-time itself and may exit 0 with no final answer, so a
    zero return code is not proof the attempt finished normally.
    """
    if stop == "exit" and elapsed >= max_time - 1 and (returncode not in (0, None) or not answer):
        return "deadline"
    return stop


def attempt(case: dict, rep: int, arm: str, overlay: Path, args: argparse.Namespace, workdir: Path, known: set[str]) -> dict:
    """Run one bounded omp session for a case and return its fact row."""
    started = time.time()
    case_dir = Path(tempfile.mkdtemp(prefix=f"{case['id']}-{rep}-", dir=workdir))
    repo = fixture.build(case_dir)
    session_dir = case_dir / ".session"
    session_dir.mkdir()
    argv = [
        args.omp,
        "--session-dir", str(session_dir),
        "-p",
        "--mode", "json",
        "--auto-approve",
        "--config", str(overlay),
        *SESSION_FLAGS,
        "--tools", TOOLS,
        "--max-time", str(args.max_time),
    ]
    if args.model:
        argv += ["--model", args.model]
    if args.thinking:
        argv += ["--thinking", args.thinking]
    argv.append(case["prompt"])

    calls = 0
    answers: list[str] = []
    skills_read: list[str] = []
    model = None
    thinking = None
    usage = None
    skill_at = None
    first_data_at = None
    agent_ended = False
    malformed = 0
    stop = "exit"
    deadline = threading.Event()
    proc = None

    def terminate() -> None:
        deadline.set()
        if proc is not None and proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    stderr_path = case_dir / "stderr.log"
    watchdog = None
    with stderr_path.open("w", encoding="utf-8") as stderr_sink:
        proc = subprocess.Popen(
            argv,
            cwd=repo,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=stderr_sink,
            text=True,
            start_new_session=True,
        )
        watchdog = threading.Timer(args.max_time + 30, terminate)
        watchdog.start()
        try:
            assert proc.stdout is not None
            for raw_line in proc.stdout:
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    malformed += 1
                    continue
                if not isinstance(event, dict):
                    malformed += 1
                    continue
                kind = event.get("type")
                msg = event.get("message")
                if isinstance(msg, dict):
                    if model is None and isinstance(msg.get("model"), str):
                        model = msg["model"]
                    if kind == "message_end" and msg.get("role") == "assistant":
                        text = message_text(msg).strip()
                        if msg.get("stopReason") == "stop" and text:
                            answers.append(text)
                        if isinstance(msg.get("usage"), dict):
                            usage = msg["usage"]
                if kind == "thinking_level_changed" and thinking is None:
                    thinking = event.get("resolved")
                elif kind == "agent_end":
                    agent_ended = True
                elif kind == "tool_execution_start":
                    calls += 1
                    tool = str(event.get("toolName") or "")
                    targs = event.get("args")
                    if not isinstance(targs, dict):
                        targs = {}
                    loaded = skills_in_call(tool, targs, known)
                    for name in loaded:
                        if name not in skills_read:
                            skills_read.append(name)
                    if loaded:
                        if skill_at is None:
                            skill_at = calls - 1
                    elif first_data_at is None:
                        first_data_at = calls - 1
                    if calls >= args.max_calls:
                        stop = "max_calls"
                        break
        finally:
            if stop == "max_calls":
                terminate()
            try:
                proc.wait(timeout=args.max_time + 30)
            except subprocess.TimeoutExpired:
                terminate()
                proc.wait()
            if watchdog is not None:
                watchdog.cancel()
            if proc.stdout is not None:
                proc.stdout.close()

    returncode = proc.returncode
    elapsed = round(time.time() - started, 1)
    answer = answers[-1] if answers else ""
    if deadline.is_set() and stop == "exit":
        stop = "deadline"
    stop = classify_stop(stop, returncode, elapsed, args.max_time, answer)
    stderr_tail = ""
    if returncode != 0 or not answer:
        try:
            stderr_tail = stderr_path.read_text(encoding="utf-8")[-1000:]
        except OSError:
            stderr_tail = ""
    expected = case.get("skills", [])
    row = {
        "case": case["id"],
        "rep": rep,
        "arm": arm,
        "expect": case["expect"],
        "expected_skills": expected,
        "skill_read": bool(skills_read),
        "skills_read": skills_read,
        "expected_skill_read": any(name in skills_read for name in expected),
        "skill_before_data": skill_at is not None
        and (first_data_at is None or skill_at < first_data_at),
        "calls": calls,
        "answer": answer,
        "model": model,
        "thinking": thinking,
        "usage": usage,
        "secs": elapsed,
        "stop": stop,
        "returncode": returncode,
        "agent_ended": agent_ended,
        "malformed_lines": malformed,
        "stderr_tail": stderr_tail,
        "prompt_sha256": hashlib.sha256(case["prompt"].encode("utf-8")).hexdigest(),
        "fixture_digest": fixture.digest(),
    }
    if not args.keep_workdir:
        shutil.rmtree(case_dir, ignore_errors=True)
    return row


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--arm", choices=("skill", "none"), default="skill")
    parser.add_argument("--cases", default=str(REPO_ROOT / "evals" / "cases.json"))
    parser.add_argument("--out", default="results.jsonl")
    parser.add_argument("--omp", default="omp")
    parser.add_argument("--model", help="model selector (default: the host default role)")
    parser.add_argument("--thinking", help="thinking level passed to omp")
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--max-time", type=int, default=240)
    parser.add_argument("--max-calls", type=int, default=40)
    parser.add_argument("--preflight", action="store_true", help="validate and print the plan; run nothing")
    parser.add_argument("--keep-workdir", action="store_true", help="keep per-attempt fixture directories")
    args = parser.parse_args(argv)

    if args.reps < 1:
        parser.error("--reps must be at least 1")
    if args.max_time < 1 or args.max_calls < 1:
        parser.error("--max-time and --max-calls must be positive")
    args.jobs = max(1, min(args.jobs, MAX_JOBS))

    cases = cases_mod.load_cases(args.cases)
    known = set(cases_mod.known_skills())
    fixture_digest = fixture.digest()

    with tempfile.TemporaryDirectory(prefix="fe-evals-preflight-") as probe:
        probe_root = fixture.build(probe)
        built = sorted(p.relative_to(probe_root).as_posix() for p in probe_root.rglob("*") if p.is_file())
        if len(built) != len(fixture.FILES):
            raise RuntimeError(f"fixture build wrote {len(built)} files, expected {len(fixture.FILES)}")

    overlay = overlay_text(args.arm, SKILLS_DIR, cases_mod.known_skills())
    if args.preflight:
        print(
            f"preflight ok: {len(cases)} cases, arm {args.arm}, reps {args.reps}, "
            f"skills {len(known)}, fixture {fixture_digest[:12]} ({len(built)} files)"
        )
        return 0

    if shutil.which(args.omp) is None:
        print(f"error: omp executable not found: {args.omp}", file=sys.stderr)
        return 2

    out = Path(args.out)
    if out.suffix != ".jsonl":
        out = Path(str(out) + ".jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    cases_out = Path(str(out) + ".cases.json")
    cases_out.write_text(
        json.dumps(
            {
                "arm": args.arm,
                "fixture_digest": fixture_digest,
                "cases": cases,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    planned = [(case, rep) for case in cases for rep in range(1, args.reps + 1)]
    rows: list[dict] = []
    work = tempfile.mkdtemp(prefix="fe-evals-")
    try:
        workdir = Path(work)
        overlay_path = workdir / "overlay.yml"
        overlay_path.write_text(overlay, encoding="utf-8")
        if args.jobs == 1:
            for case, rep in planned:
                row = attempt(case, rep, args.arm, overlay_path, args, workdir, known)
                rows.append(row)
                print(
                    f"{row['case']} rep {rep} arm={row['arm']} skills={row['skills_read']} "
                    f"secs={row['secs']} stop={row['stop']}",
                    flush=True,
                )
        else:
            with cf.ThreadPoolExecutor(max_workers=args.jobs) as pool:
                futures = {
                    pool.submit(attempt, case, rep, args.arm, overlay_path, args, workdir, known): (case, rep)
                    for case, rep in planned
                }
                for future in cf.as_completed(futures):
                    row = future.result()
                    rows.append(row)
                    print(
                        f"{row['case']} rep {row['rep']} arm={row['arm']} skills={row['skills_read']} "
                        f"secs={row['secs']} stop={row['stop']}",
                        flush=True,
                    )
    finally:
        if not args.keep_workdir:
            shutil.rmtree(work, ignore_errors=True)
        else:
            print(f"kept workdir {work}")

    order = {case["id"]: index for index, case in enumerate(cases)}
    rows.sort(key=lambda row: (order[row["case"]], row["rep"]))
    with out.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")
    print(f"wrote {len(rows)} rows to {out} (cases: {cases_out})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
