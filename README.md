# omp-fe-sdlc

An [Oh My Pi](https://github.com/can1357/oh-my-pi) plugin shipping a generic front-end
software-development-lifecycle skill set. The `fe-*` skills cover a machine-first React
workflow: Effect Machine state modeling, StyleX and `@ui-sdk` UI work, four test layers
(model, Storybook wiring, Chromium pixels, coverage gate), model-driven visual QA, and
release/proof discipline. The plugin also ships the planning and domain skills those
workflows lean on: grilling, domain modeling, prototypes, research, Wayfinder maps, and
a per-repo setup skill.

Everything is generic: there is no project name, repository, or private managed skill in
the instructions. File and package names such as `src/name-machine.ts`,
`src/Greeting.tsx`, `pnpm check`, or `vp` are the reference stack's examples; map them to
the project's own scripts and paths.

## Skills

| Skill | What it does |
|---|---|
| `fe-onboarding` | Orient a new engineer or agent: reference stack, skill map, loop order, verification commands |
| `fe-feature-sdlc` | The highest-ROI order for a change: frame → model state → UI → four test layers → verify → slice commits → tag |
| `fe-machine-modeling` | Model state as an `@typeonce/effect-machine` statechart, with schema states/events, choice routing, and the React atom binding |
| `fe-testing-layers` | Machine model tests, bounded visual coverage gate, Storybook play wiring, Chromium screenshot baselines |
| `fe-visual-qa` | Connect machine checkpoints to Storybook stories, Vitest browser screenshots, and the coverage gate; mutation proof |
| `fe-ui-workflow` | Build React components with StyleX, the machine atom binding, and `@ui-sdk` primitives |
| `fe-release-workflow` | Verification gate, logical-slice commits, annotated tags, live Storybook proof, mutation proof |
| `domain-modeling` | Build and sharpen a project's domain model: `GLOSSARY.md` and ADRs |
| `grilling` | Relentless design-tree interview, one frontier round at a time |
| `grill-with-docs` | Grilling plus domain modeling in one pass |
| `prototype` | Throwaway logic (single HTML file) or UI (switchable variants) prototypes |
| `research` | Investigate a question against primary sources and capture cited findings |
| `wayfinder` | Plan work larger than one session as a map of decision tickets on the issue tracker |
| `setup-fe-skills` | Scaffold per-repo issue tracker, triage labels, and domain-doc configuration |
| `ui-sdk` | Build interfaces with `@ui-sdk/*` across frameworks (vendored from vercel-labs/ui) |

Start with `fe-onboarding` in a project that uses this stack. Run `setup-fe-skills` once
per repo to create `docs/agents/issue-tracker.md` and `docs/agents/domain.md`.

## Install

In Oh My Pi:

```sh
omp plugin install 'git+https://github.com/ericjuta/omp-fe-sdlc.git#v0.1.0'
```

Add `--force` to replace an existing installation, or pass a local path to link a
checkout. Start a new OMP session afterwards; the skills are discovered by description or
loaded explicitly with `/skill:<name>` (for example `/skill:fe-onboarding`).

For other agents (Claude Code, Codex, Cursor), copy the skills into a skills directory:

```sh
sh setup.sh ~/.agents/skills
```

## Documentation

Full documentation lives in [docs/README.md](docs/README.md): a tutorial, install and
release how-to guides, skill and reference-stack references, and the rationale for the
machine-first workflow.

## Reference stack

The `fe-*` skills assume the following stack and map their commands to the project's
`package.json` scripts:

| Concern | Tool |
|---|---|
| Build, dev, check, tests, lint, format | `vite-plus` (`vp`) |
| React | 19 + `@stylexjs/stylex` |
| UI logic | `@typeonce/effect-machine` on Effect 4, bound via `@typeonce/effect-machine-react` and `@effect/atom-react` |
| UI primitives | `@ui-sdk/*` |
| Component workshop | Storybook 11 |
| Tests | Vitest `unit`, `storybook`, and `visual` browser projects |

## Repository layout

```
skills/         one directory per skill, each with SKILL.md (and references)
licenses/       upstream license texts for vendored skills
docs/           tutorial, how-to guides, reference and explanation
evals/          deterministic fixture, case sets, skill-trigger runner and offline grader
tests/          packaging, docs-link and eval-harness checks (Python stdlib)
setup.sh        install skills into a skills directory for other agents
package.json    OMP plugin manifest (the "omp" object marks it as a plugin)
CHANGELOG.md    release history
```

## Tests

Python 3.10 or newer, standard library only:

```sh
python3 -m unittest discover -s tests -v
```

The tests check the plugin manifest, skill discovery layout, frontmatter and version
consistency, packed files, install pin, docs links, that no project-specific references
leaked into the generic skills, and that the eval harness works without model access.

## Licence and attribution

MIT for the original `fe-*` skills and plugin code; MIT for the planning and domain
skills adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (Copyright
(c) 2026 Matt Pocock); Apache-2.0 for the vendored `ui-sdk` skill from
[vercel-labs/ui](https://github.com/vercel-labs/ui). See `LICENSE` and `licenses/` for
the component breakdown and upstream license texts.
