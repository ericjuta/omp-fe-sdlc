# Skills

The plugin ships 15 skills under `skills/`. Each directory holds `SKILL.md`, an
`agents/openai.yaml` manifest, and any supporting files listed below.

## Front-end SDLC skills

These seven skills assume the [reference stack](reference-stack.md). They are invoked by
description or with `/skill:<name>`.

| Skill | What it does | Supporting files |
|---|---|---|
| `fe-onboarding` | Orient a new engineer or agent: reference stack, skill map, loop order, verification commands | — |
| `fe-feature-sdlc` | The highest-ROI order for a change: frame, model state, UI, four test layers, verify, slice commits, tag | — |
| `fe-machine-modeling` | Model state as an `@typeonce/effect-machine` statechart: schema states and events, choice routing, guards and updates, React atom binding | — |
| `fe-ui-workflow` | Build React components with StyleX, the machine atom binding and `@ui-sdk` primitives | — |
| `fe-testing-layers` | Model tests, Storybook play wiring, Chromium screenshot baselines and the bounded visual coverage gate | — |
| `fe-visual-qa` | Connect machine checkpoints to Storybook stories, browser screenshots and the coverage gate; mutation proof | — |
| `fe-release-workflow` | Verification gate, logical-slice commits, annotated tags and live proof through Storybook | — |

## Planning and domain skills

| Skill | What it does | Invocation | Supporting files |
|---|---|---|---|
| `domain-modeling` | Build and sharpen the domain model: `GLOSSARY.md`, ADRs, edge-case scenarios | Automatic | `ADR-FORMAT.md`, `GLOSSARY-FORMAT.md` |
| `grilling` | Relentless design-tree interview, one frontier round at a time | Automatic | — |
| `grill-with-docs` | Grilling plus domain modeling in one pass | Explicit only | — |
| `prototype` | Throwaway logic (single HTML file) or UI (switchable variants) prototypes | Automatic | `LOGIC.md`, `UI.md` |
| `research` | Investigate a question against primary sources and capture cited findings | Automatic | — |
| `wayfinder` | Plan work larger than one session as a map of decision tickets on the issue tracker | Explicit only | — |
| `setup-fe-skills` | Scaffold per-repo issue tracker, triage labels and domain-doc configuration | Explicit only | `domain.md`, `issue-tracker-github.md`, `issue-tracker-gitlab.md`, `issue-tracker-local.md`, `triage-labels.md` |
| `ui-sdk` | Build interfaces with `@ui-sdk/*` across frameworks | Automatic | `references/` (8 files) |

## Licences

| Skills | Licence | Origin |
|---|---|---|
| `fe-*` (7) | MIT | Original to this plugin |
| `domain-modeling`, `grilling`, `grill-with-docs`, `prototype`, `research`, `wayfinder`, `setup-fe-skills` | MIT | Adapted from [mattpocock/skills](https://github.com/mattpocock/skills), Copyright (c) 2026 Matt Pocock |
| `ui-sdk` | Apache-2.0 | Vendored from [vercel-labs/ui](https://github.com/vercel-labs/ui) at commit `de7f3e91abe2426ffb3738a09e53aa5c292dda30` |

See `LICENSE` and `licenses/` for the full notices and upstream licence texts.

## Frontmatter rules

- `name` must equal the skill directory name.
- `description` must be quoted and non-empty; it drives automatic selection.
- `metadata.version` must equal the package version.
- `license` names the skill's licence.
- `disable-model-invocation: true` marks skills that only load on explicit request.
