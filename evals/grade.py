#!/usr/bin/env python3
"""Grade omp-fe-sdlc eval rows: trigger expectations and deterministic outcome checks.

Reads rows written by evals/run.py and the matching `<rows>.cases.json` (or --cases).
No model calls, no network.

  python3 evals/grade.py /tmp/fe-skill.jsonl
  python3 evals/grade.py /tmp/fe-skill.jsonl --cases evals/cases.json --fail-on-miss

Trigger scoring:
  trigger     pass when any expected skill was opened
  no_trigger  pass when no plugin skill was opened
  either      always passes the trigger check

Outcome scoring runs each case's `outcome.must_match_all` regex against the final
answer. Cases without checks report `-`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

try:
    from . import cases as cases_mod
except ImportError:
    import cases as cases_mod  # type: ignore[no-redef]


def outcome_checks(case: dict) -> list[dict]:
    return (case.get("outcome") or {}).get("must_match_all", [])


def score_row(case: dict, row: dict) -> dict:
    """Pure scoring of one row against its case."""
    triggered = bool(row.get("skill_read"))
    expected_read = any(
        name in (row.get("skills_read") or []) for name in case.get("skills", [])
    )
    expect = case["expect"]
    if expect == "trigger":
        trigger_pass = expected_read
    elif expect == "no_trigger":
        trigger_pass = not triggered
    else:
        trigger_pass = True
    checks = outcome_checks(case)
    outcome = None
    if checks:
        answer = str(row.get("answer") or "")
        outcome = {
            check["name"]: bool(re.search(check["pattern"], answer)) for check in checks
        }
    return {
        "triggered": triggered,
        "expected_read": expected_read,
        "trigger_pass": trigger_pass,
        "outcome": outcome,
        "outcome_pass": None if outcome is None else all(outcome.values()),
    }


def _rows_path(path: str) -> Path:
    rows = Path(path)
    if not rows.exists() and rows.suffix != ".jsonl":
        candidate = Path(str(rows) + ".jsonl")
        if candidate.exists():
            return candidate
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("rows", help="JSONL rows written by evals/run.py")
    parser.add_argument("--cases", help="case file or <rows>.cases.json (default: sibling cases file)")
    parser.add_argument("--fail-on-miss", action="store_true", help="exit 1 if any scored check fails")
    args = parser.parse_args(argv)

    rows_path = _rows_path(args.rows)
    if not rows_path.is_file():
        print(f"error: rows file not found: {args.rows}", file=sys.stderr)
        return 2
    cases_path = Path(args.cases) if args.cases else Path(str(rows_path) + ".cases.json")
    if not cases_path.is_file():
        print(
            f"error: cases file not found: {cases_path} (pass --cases or keep the sibling .cases.json)",
            file=sys.stderr,
        )
        return 2

    cases = cases_mod.load_cases(cases_path)
    case_by_id = {case["id"]: case for case in cases}
    rows = [json.loads(line) for line in rows_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        print("error: rows file is empty", file=sys.stderr)
        return 2

    grouped: dict[str, list[dict]] = {}
    for row in rows:
        case_id = row.get("case")
        if case_id not in case_by_id:
            print(f"error: row names unknown case {case_id!r}", file=sys.stderr)
            return 2
        grouped.setdefault(case_id, []).append(row)

    header = (
        f"{'case':<24} {'expect':<10} {'arm':<6} {'reps':>4} "
        f"{'triggered':>9} {'expected':>8} {'pass':>5} {'outcome':>8} {'avg_s':>6}"
    )
    print(header)
    print("-" * len(header))

    trigger_rows = trigger_pass = 0
    negative_rows = false_triggers = 0
    outcome_rows = outcome_pass = 0
    any_miss = False
    for case in cases:
        case_rows = grouped.get(case["id"])
        if not case_rows:
            continue
        scores = [score_row(case, row) for row in case_rows]
        count = len(case_rows)
        triggered = sum(score["triggered"] for score in scores)
        expected = sum(score["expected_read"] for score in scores)
        passed = sum(score["trigger_pass"] for score in scores)
        checked = [score["outcome_pass"] for score in scores if score["outcome_pass"] is not None]
        outcome_text = f"{sum(checked)}/{len(checked)}" if checked else "-"
        if not all(score["trigger_pass"] for score in scores):
            any_miss = True
        if any(value is False for value in checked):
            any_miss = True
        if case["expect"] == "trigger":
            trigger_rows += count
            trigger_pass += passed
        elif case["expect"] == "no_trigger":
            negative_rows += count
            false_triggers += triggered
        if checked:
            outcome_rows += len(checked)
            outcome_pass += sum(checked)
        avg_secs = sum(float(row.get("secs") or 0) for row in case_rows) / count
        arm = case_rows[0].get("arm", "?")
        print(
            f"{case['id']:<24} {case['expect']:<10} {arm:<6} {count:>4} "
            f"{triggered:>4}/{count:<4} {expected:>3}/{count:<4} {passed:>2}/{count:<2} "
            f"{outcome_text:>8} {avg_secs:>6.1f}"
        )

    print()
    if trigger_rows:
        print(f"trigger cases: expected skill opened {trigger_pass}/{trigger_rows} ({trigger_pass / trigger_rows:.2f})")
    else:
        print("trigger cases: none in this run")
    if negative_rows:
        print(f"negative controls: false triggers {false_triggers}/{negative_rows} ({false_triggers / negative_rows:.2f})")
    else:
        print("negative controls: none in this run")
    if outcome_rows:
        print(f"outcome checks: passed {outcome_pass}/{outcome_rows} ({outcome_pass / outcome_rows:.2f})")
    else:
        print("outcome checks: none in this run")
    if args.fail_on_miss and any_miss:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
