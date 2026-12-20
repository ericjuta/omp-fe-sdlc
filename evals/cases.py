"""Case loading and validation for the omp-fe-sdlc eval harness."""

from __future__ import annotations

import json
from pathlib import Path
import re

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"
EXPECTATIONS = ("trigger", "no_trigger", "either")


def known_skills() -> tuple[str, ...]:
    """Skill names shipped by this checkout."""
    return tuple(
        sorted(
            path.name
            for path in SKILLS_DIR.iterdir()
            if path.is_dir() and not path.name.startswith(".")
        )
    )


def load_cases(path: str | Path) -> list[dict]:
    """Load and validate a case file; returns the list of cases."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    cases = data["cases"] if isinstance(data, dict) else data
    validate_cases(cases)
    return cases


def validate_cases(cases: object) -> None:
    """Raise ValueError on any malformed case."""
    if not isinstance(cases, list) or not cases:
        raise ValueError("case file must hold a non-empty list of cases")
    known = set(known_skills())
    seen: set[str] = set()
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("each case must be an object")
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id:
            raise ValueError("each case needs a non-empty string id")
        if case_id in seen:
            raise ValueError(f"duplicate case id {case_id!r}")
        seen.add(case_id)
        prompt = case.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(f"case {case_id!r}: prompt must be a non-empty string")
        expect = case.get("expect")
        if expect not in EXPECTATIONS:
            raise ValueError(f"case {case_id!r}: expect must be one of {EXPECTATIONS}")
        skills = case.get("skills", [])
        if not isinstance(skills, list) or not all(isinstance(name, str) for name in skills):
            raise ValueError(f"case {case_id!r}: skills must be a list of skill names")
        unknown = [name for name in skills if name not in known]
        if unknown:
            raise ValueError(f"case {case_id!r}: unknown skills {unknown}")
        if expect == "trigger" and not skills:
            raise ValueError(f"case {case_id!r}: trigger cases need at least one expected skill")
        if expect == "no_trigger" and skills:
            raise ValueError(f"case {case_id!r}: no_trigger cases must not list expected skills")
        outcome = case.get("outcome")
        if outcome is None:
            continue
        if not isinstance(outcome, dict):
            raise ValueError(f"case {case_id!r}: outcome must be an object")
        checks = outcome.get("must_match_all")
        if not isinstance(checks, list) or not checks:
            raise ValueError(f"case {case_id!r}: outcome.must_match_all must be a non-empty list")
        for check in checks:
            if (
                not isinstance(check, dict)
                or not isinstance(check.get("name"), str)
                or not check["name"]
                or not isinstance(check.get("pattern"), str)
                or not check["pattern"]
            ):
                raise ValueError(f"case {case_id!r}: each outcome check needs name and pattern")
            try:
                re.compile(check["pattern"])
            except re.error as error:
                raise ValueError(
                    f"case {case_id!r}: invalid outcome pattern {check['pattern']!r}: {error}"
                ) from error
