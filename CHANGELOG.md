# Changelog

All notable changes to this project are recorded here. Versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Development-set eval results (15 cases, 3 reps, `skill` and `none` arms) under
  `evals/results/`, with the measured tables in `evals/README.md`.

### Fixed

- `evals/run.py` now labels OMP `--max-time` exits with returncode 0 and no final
  answer as `deadline` instead of `exit`.

## [0.1.0] - 2026-12-20

### Added

- Initial generic port of the front-end SDLC skills: `fe-onboarding`,
  `fe-feature-sdlc`, `fe-machine-modeling`, `fe-testing-layers`, `fe-visual-qa`,
  `fe-ui-workflow`, and `fe-release-workflow`.
- Planning and domain skills: `domain-modeling`, `grilling`, `grill-with-docs`,
  `prototype`, `research`, `wayfinder`, and `setup-fe-skills` (adapted from
  mattpocock/skills).
- Vendored `ui-sdk` skill from vercel-labs/ui at commit
  `de7f3e91abe2426ffb3738a09e53aa5c292dda30`.
- OMP plugin manifest, README, component licensing notice, `setup.sh` installer,
  packaging tests, and CI workflow.
- Diátaxis-style `docs/` set: tutorial, install/release/eval how-tos, skill and
  reference-stack references, package layout, and rationale.
- `evals/` harness with a deterministic fixture, development/smoke/holdout case sets,
  bounded `omp` runner for `skill` and `none` arms, and an offline trigger/outcome grader.
