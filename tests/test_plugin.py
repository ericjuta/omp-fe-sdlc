"""Oh My Pi plugin packaging checks: manifest, skill discovery layout, packed files and generic content."""

from __future__ import annotations

import fnmatch
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE = json.loads((REPO_ROOT / "package.json").read_text(encoding="utf-8"))
SKILLS = {
    "domain-modeling",
    "fe-feature-sdlc",
    "fe-machine-modeling",
    "fe-onboarding",
    "fe-release-workflow",
    "fe-testing-layers",
    "fe-ui-workflow",
    "fe-visual-qa",
    "grill-with-docs",
    "grilling",
    "prototype",
    "research",
    "setup-fe-skills",
    "ui-sdk",
    "wayfinder",
}


def _frontmatter(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines and lines[0].strip() == "---", f"{path} must start with ---"
    end = next(i for i, line in enumerate(lines[1:], 1) if line.strip() == "---")
    fields: dict[str, str] = {}
    section: str | None = None
    for line in lines[1:end]:
        if not line.strip():
            continue
        if line.startswith((" ", "\t")):
            if section is not None:
                key, _, value = line.strip().partition(":")
                fields[f"{section}.{key.strip()}"] = value.strip()
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if not value:
            section = key
            fields[key] = ""
        else:
            section = None
            fields[key] = value
    return fields


def _packed(rel: str) -> bool:
    for entry in PACKAGE["files"]:
        if any(c in entry for c in "*?["):
            if fnmatch.fnmatch(rel, entry):
                return True
        elif rel == entry or rel.startswith(entry.rstrip("/") + "/"):
            return True
    return False


class OmpPluginPackagingTests(unittest.TestCase):
    def test_manifest_marks_package_as_omp_plugin(self) -> None:
        # OMP's plugin loader treats any package.json with an `omp` (or legacy `pi`) object as a plugin.
        self.assertEqual(PACKAGE["name"], "@ericjuta/omp-fe-sdlc")
        self.assertIsInstance(PACKAGE.get("omp"), dict)
        self.assertIn("omp-plugin", PACKAGE["keywords"])
        self.assertRegex(PACKAGE["version"], r"^\d+\.\d+\.\d+$")

    def test_skills_directory_holds_exactly_the_shipped_skills(self) -> None:
        # OMP discovers `<plugin>/skills/<dir>/SKILL.md` and requires a name and description.
        skills_dir = REPO_ROOT / "skills"
        found = {p.name for p in skills_dir.iterdir() if not p.name.startswith(".")}
        self.assertEqual(found, SKILLS)
        for name in SKILLS:
            fields = _frontmatter(skills_dir / name / "SKILL.md")
            self.assertEqual(fields.get("name"), name)
            description = fields.get("description", "")
            self.assertTrue(description, f"skills/{name}/SKILL.md needs a description")
            self.assertTrue(
                description.startswith('"') and description.endswith('"'),
                f"skills/{name}/SKILL.md description must be quoted",
            )

    def test_skills_are_real_directories(self) -> None:
        # Package tarballs drop symlinks, so a symlinked skill would vanish on install.
        for name in SKILLS:
            path = REPO_ROOT / "skills" / name
            self.assertFalse(path.is_symlink(), f"skills/{name} must not be a symlink")
            self.assertTrue(path.is_dir())

    def test_release_version_is_consistent(self) -> None:
        # The README install pin and the skill metadata must name the version being released.
        version = PACKAGE["version"]
        for name in SKILLS:
            fields = _frontmatter(REPO_ROOT / "skills" / name / "SKILL.md")
            self.assertEqual(fields.get("metadata.version"), version, f"skills/{name}/SKILL.md metadata.version")
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        pins = set(re.findall(r"omp-fe-sdlc\.git#(v[^'\s]+)", readme))
        self.assertEqual(pins, {f"v{version}"})
        changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn(f"## [{version}]", changelog)

    def test_every_skill_and_license_file_is_packed(self) -> None:
        candidates = [REPO_ROOT / "LICENSE", REPO_ROOT / "README.md", REPO_ROOT / "CHANGELOG.md"]
        candidates += sorted((REPO_ROOT / "skills").rglob("*"))
        candidates += sorted((REPO_ROOT / "licenses").rglob("*"))
        files = [p.relative_to(REPO_ROOT).as_posix() for p in candidates if p.is_file()]
        self.assertTrue(files)
        missing = [rel for rel in files if not _packed(rel)]
        self.assertEqual(missing, [])

    def test_skills_are_generic(self) -> None:
        # No project-specific references from the source repository should leak into the generic port.
        for path in sorted((REPO_ROOT / "skills").rglob("*")):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            self.assertNotRegex(text.lower(), r"phantom", f"{path.relative_to(REPO_ROOT)} mentions phantom")
            self.assertNotIn("setup-matt-pocock-skills", text, f"{path.relative_to(REPO_ROOT)} references the old setup skill name")

    def test_skill_references_resolve(self) -> None:
        # Every `skill://<name>` reference must point at a shipped skill (and file, when a path is given).
        pattern = re.compile(r"skill://([a-z0-9-]+)(/[A-Za-z0-9._/-]+)?")
        for path in sorted((REPO_ROOT / "skills").rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            for match in pattern.finditer(text):
                name, subpath = match.group(1), match.group(2)
                self.assertIn(name, SKILLS, f"{path.relative_to(REPO_ROOT)} references missing skill://{name}")
                if subpath:
                    target = REPO_ROOT / "skills" / name / subpath.lstrip("/")
                    self.assertTrue(target.exists(), f"{path.relative_to(REPO_ROOT)} references missing {target}")

    def test_docs_links_resolve(self) -> None:
        # Every relative Markdown link in README and docs must point at a tracked file.
        link = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
        pages = [REPO_ROOT / "README.md", *sorted((REPO_ROOT / "docs").rglob("*.md"))]
        for path in pages:
            text = path.read_text(encoding="utf-8")
            for target in link.findall(text):
                target = target.strip().split()[0]
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target = target.split("#", 1)[0]
                if not target:
                    continue
                resolved = (path.parent / target).resolve()
                self.assertTrue(
                    resolved.exists(),
                    f"{path.relative_to(REPO_ROOT)} links to missing {target}",
                )
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("docs/README.md", readme)

    def test_docs_reference_lists_every_skill(self) -> None:
        reference = (REPO_ROOT / "docs" / "reference" / "skills.md").read_text(encoding="utf-8")
        for name in SKILLS:
            self.assertIn(f"`{name}`", reference, f"docs/reference/skills.md missing {name}")

    def test_setup_script_installs_all_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "skills"
            result = subprocess.run(
                ["sh", str(REPO_ROOT / "setup.sh"), str(target)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertIn("Installed omp-fe-sdlc skills", result.stdout)
            installed = {p.name for p in target.iterdir() if p.is_dir()}
            self.assertEqual(installed, SKILLS)
            for name in SKILLS:
                self.assertTrue((target / name / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
