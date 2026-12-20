"""Offline checks for the eval harness: fixture, cases, overlay, scoring and preflight."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evals import cases as cases_mod  # noqa: E402
from evals import fixture, grade, run  # noqa: E402


class EvalHarnessTests(unittest.TestCase):
    def test_fixture_build_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            root_a = fixture.build(first)
            root_b = fixture.build(second)
            files_a = sorted(
                path.relative_to(root_a).as_posix() for path in root_a.rglob("*") if path.is_file()
            )
            files_b = sorted(
                path.relative_to(root_b).as_posix() for path in root_b.rglob("*") if path.is_file()
            )
            self.assertEqual(files_a, files_b)
            self.assertEqual(len(files_a), len(fixture.FILES))
            for relative in files_a:
                self.assertEqual(
                    (root_a / relative).read_bytes(), (root_b / relative).read_bytes(), relative
                )
            self.assertEqual(fixture.digest(), fixture.digest())

    def test_case_files_validate_and_cover_every_automatic_skill(self) -> None:
        dev = cases_mod.load_cases(REPO_ROOT / "evals" / "cases.json")
        cases_mod.load_cases(REPO_ROOT / "evals" / "cases-smoke.json")
        cases_mod.load_cases(REPO_ROOT / "evals" / "holdout.json")

        explicit = set()
        for name in cases_mod.known_skills():
            text = (REPO_ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            frontmatter = text.split("---", 2)[1]
            if "disable-model-invocation: true" in frontmatter:
                explicit.add(name)
        covered = {
            skill
            for case in dev
            if case["expect"] == "trigger"
            for skill in case.get("skills", [])
        }
        self.assertEqual(covered, set(cases_mod.known_skills()) - explicit)

    def test_overlay_pins_skill_arm_and_disables_none_arm(self) -> None:
        skills = cases_mod.known_skills()
        skill_overlay = run.overlay_text("skill", Path("/repo/skills"), skills)
        self.assertIn("customDirectories:", skill_overlay)
        self.assertIn('"/repo/skills"', skill_overlay)
        none_overlay = run.overlay_text("none", Path("/repo/skills"), skills)
        self.assertNotIn("customDirectories:", none_overlay)
        for name in skills:
            self.assertIn(f'- "{name}"', none_overlay)
            self.assertNotIn(f'- "{name}"', skill_overlay)
            self.assertIn(f'- "*/**/{name}"', skill_overlay)
            self.assertIn(f'- "*/**/{name}"', none_overlay)

    def test_skills_in_call_counts_loads_not_mentions(self) -> None:
        known = {"fe-onboarding", "ui-sdk"}
        self.assertEqual(
            run.skills_in_call("read", {"path": "skill://fe-onboarding/SKILL.md"}, known),
            ["fe-onboarding"],
        )
        self.assertEqual(
            run.skills_in_call("eval", {"code": "%load skill://ui-sdk/SKILL.md"}, known),
            ["ui-sdk"],
        )
        self.assertEqual(
            run.skills_in_call(
                "write", {"path": "notes.md", "content": "skill://fe-onboarding/SKILL.md"}, known
            ),
            [],
        )
        self.assertEqual(run.skills_in_call("read", {"path": "README.md"}, known), [])

    def test_score_row_scores_triggers_and_outcomes(self) -> None:
        trigger_case = {
            "id": "trigger_case",
            "prompt": "p",
            "expect": "trigger",
            "skills": ["fe-onboarding"],
        }
        good = grade.score_row(
            trigger_case,
            {"skill_read": True, "skills_read": ["fe-onboarding"], "answer": "done"},
        )
        self.assertTrue(good["trigger_pass"])
        self.assertIsNone(good["outcome_pass"])

        wrong_skill = grade.score_row(
            trigger_case,
            {"skill_read": True, "skills_read": ["prototype"], "answer": "done"},
        )
        self.assertFalse(wrong_skill["trigger_pass"])

        negative_case = {
            "id": "negative_case",
            "prompt": "p",
            "expect": "no_trigger",
            "skills": [],
            "outcome": {"must_match_all": [{"name": "five", "pattern": "\\b5\\b"}]},
        }
        clean = grade.score_row(
            negative_case, {"skill_read": False, "skills_read": [], "answer": "There are 5 files."}
        )
        self.assertTrue(clean["trigger_pass"])
        self.assertTrue(clean["outcome_pass"])

        false_trigger = grade.score_row(
            negative_case,
            {"skill_read": True, "skills_read": ["grilling"], "answer": "5"},
        )
        self.assertFalse(false_trigger["trigger_pass"])

        wrong_answer = grade.score_row(
            negative_case, {"skill_read": False, "skills_read": [], "answer": "four"}
        )
        self.assertFalse(wrong_answer["outcome_pass"])

    def test_classify_stop_marks_omp_max_time_exits_as_deadline(self) -> None:
        self.assertEqual(run.classify_stop("exit", 0, 120.2, 120, ""), "deadline")
        self.assertEqual(run.classify_stop("exit", 0, 124.6, 120, ""), "deadline")
        self.assertEqual(run.classify_stop("exit", 1, 120.1, 120, ""), "deadline")
        self.assertEqual(run.classify_stop("exit", 0, 118.0, 120, ""), "exit")
        self.assertEqual(run.classify_stop("exit", 0, 120.5, 120, "final answer"), "exit")
        self.assertEqual(run.classify_stop("max_calls", 0, 120.5, 120, ""), "max_calls")

    def test_preflight_runs_without_omp(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "evals" / "run.py"),
                "--preflight",
                "--cases",
                str(REPO_ROOT / "evals" / "cases-smoke.json"),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("preflight ok: 4 cases", result.stdout)

    def test_grader_cli_reads_rows_and_cases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rows = Path(tmp) / "rows.jsonl"
            rows.write_text(
                "\n".join(
                    json.dumps(row)
                    for row in [
                        {
                            "case": "smoke_file_count",
                            "arm": "skill",
                            "expect": "no_trigger",
                            "skill_read": False,
                            "skills_read": [],
                            "answer": "5",
                            "secs": 1.0,
                        },
                        {
                            "case": "smoke_machine_loading",
                            "arm": "skill",
                            "expect": "trigger",
                            "skill_read": True,
                            "skills_read": ["fe-machine-modeling"],
                            "answer": "Added a loading state.",
                            "secs": 2.0,
                        },
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            cases_path = Path(tmp) / "rows.jsonl.cases.json"
            cases_path.write_text(
                json.dumps(
                    {
                        "arm": "skill",
                        "cases": [
                            {
                                "id": "smoke_file_count",
                                "prompt": "p",
                                "expect": "no_trigger",
                                "outcome": {
                                    "must_match_all": [{"name": "count", "pattern": "\\b5\\b"}]
                                },
                            },
                            {
                                "id": "smoke_machine_loading",
                                "prompt": "p",
                                "expect": "trigger",
                                "skills": ["fe-machine-modeling", "fe-feature-sdlc"],
                                "outcome": {
                                    "must_match_all": [
                                        {"name": "state", "pattern": "(?i)state"},
                                        {"name": "loading", "pattern": "(?i)loading"},
                                    ]
                                },
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(REPO_ROOT / "evals" / "grade.py"), str(rows), "--fail-on-miss"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("trigger cases: expected skill opened 1/1", result.stdout)
            self.assertIn("negative controls: false triggers 0/1", result.stdout)
            self.assertIn("outcome checks: passed 2/2", result.stdout)


if __name__ == "__main__":
    unittest.main()
