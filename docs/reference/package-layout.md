# Package layout

`@ericjuta/omp-fe-sdlc` is a skills-only Oh My Pi plugin. `package.json` carries an `omp`
object; without it the plugin installs but loads nothing and reports no error.

## Packed files

`package.json`'s `files` allow-list includes:

| Path | Role |
|---|---|
| `package.json` | Plugin manifest, `files` allow-list, version |
| `README.md` | Install, skill table, reference stack and licence summary |
| `CHANGELOG.md` | Release history, one `## [version]` heading per release |
| `LICENSE` | Component licence notice |
| `licenses/` | Upstream licence texts for adapted and vendored skills |
| `skills/<name>/SKILL.md` | One directory per skill; frontmatter, instructions and references |
| `skills/<name>/agents/openai.yaml` | Per-skill display name, short description and invocation policy |
| `skills/<name>/…` | Supporting references and templates for the skills that need them |

## Repo-only files

| Path | Why it stays out |
|---|---|
| `docs/` | This documentation set; read in the repository, not loaded from an installed plugin |
| `evals/` | Deterministic fixture, case sets, runner and grader; a development harness, not a runtime dependency |
| `tests/` | Offline packaging, docs and eval-harness checks |
| `setup.sh` | Copies the skills into a skills directory for other agents; run from a checkout |
| `.github/` | CI workflow |
| `.gitignore` | Repository housekeeping |

## Discovery rules the tests enforce

- Oh My Pi discovers `<plugin>/skills/<dir>/SKILL.md`; the directory name must equal the
  frontmatter `name`, and a quoted description is required.
- `skills/` holds exactly the 15 shipped skills.
- Skills must be real directories: a package tarball drops symlinks, so a symlinked skill would
  vanish on install.
- Every file under `skills/` and `licenses/`, plus `LICENSE`, `README.md` and `CHANGELOG.md`,
  must match the `files` allow-list.

## Version consistency

The package version, every `skills/*/SKILL.md` `metadata.version`, the install pin in
`README.md` and a `## [version]` heading in `CHANGELOG.md` must all agree. One test fails if any
disagrees, so a release bump is done in one commit.

## Upstream provenance

| Component | Source | Pinned at | Licence |
|---|---|---|---|
| Planning and domain skills | [mattpocock/skills](https://github.com/mattpocock/skills) | Adapted; see `LICENSE` | MIT |
| `ui-sdk` skill | [vercel-labs/ui](https://github.com/vercel-labs/ui) | `de7f3e91abe2426ffb3738a09e53aa5c292dda30` | Apache-2.0 |

## Runtime requirements

- Oh My Pi 19.8.6 was used to verify discovery from a linked checkout and a tagged install.
- Python 3.10 or newer, standard library only, runs the tests and the eval harness.
- Node and npm are needed only to check `npm pack`.
- The eval runner additionally needs a working `omp` with model access; preflight and grading
  do not.
