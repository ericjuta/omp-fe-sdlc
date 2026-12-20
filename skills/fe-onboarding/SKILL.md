---
name: fe-onboarding
description: "Orient a new engineer or agent in a project that follows the front-end SDLC: what the reference stack is, which skills cover which slice of the SDLC, the order to learn them in, and the commands that prove the environment works. Start every onboarding here."
license: MIT
metadata:
  version: 0.1.0
---

# Front-end SDLC onboarding

You are new to a project that follows the front-end SDLC shipped by this plugin. Read this skill top to bottom, run the setup commands (mapped to the project's own task runner), then take the loop path in [The loop](#the-loop). Return here whenever you lose the thread.

## What this method is

A React 19 SPA whose UI logic lives in explicit state machines, tested by comparing the machine against a reference model and the pixels against committed baselines. The reference stack, all pinned by the Vite+ toolchain:

| Concern | Tool |
|---|---|
| Build, dev, check, tests, lint, format | `vite-plus` (`vp`), one toolchain |
| React | 19 + `@stylexjs/stylex` (CSS-in-JS, no CSS files for component styles) |
| UI logic | `@typeonce/effect-machine` statecharts on Effect 4, bound to React via `@typeonce/effect-machine-react` + `@effect/atom-react` |
| UI primitives | `@ui-sdk/*` (unstyled behaviors; see the `ui-sdk` skill) |
| Component workshop | Storybook 11 |
| Tests | Vitest in three projects: `unit` (node), `storybook` (headless Chromium, play functions), `visual` (headless Chromium, screenshot baselines) |

The defining idea: **the machine is the single source of truth.** Component rendering, Storybook play functions, and screenshot expectations are all derived from it. A good reference feature to read is a machine module (`src/name-machine.ts` in the reference repo), its rendering component (`src/Greeting.tsx`), then its model test, coverage gate, and visual test — that chain is the whole method on one feature.

If the project uses a different tool or script name, keep the same order and map the commands to the project's own scripts in `package.json`.

## Setup (once)

```bash
pnpm install --frozen-lockfile
pnpm exec playwright install chromium   # browser binaries for storybook + visual projects
pnpm check && pnpm test && pnpm build   # format/lint/types, tests, build
```

All three must pass with a clean tree before you touch anything. If the project's scripts differ, run the equivalents from `package.json`.

## The loop

Work in this order; each step has its own skill:

1. **Orient and read** — you are here (`fe-onboarding`).
2. **Plan** — anything beyond a one-line fix gets a spec from the project's spec template (e.g. `specs/_template.md`), or a Wayfinder map if it is too big to hold in one session (`wayfinder` charts the map).
3. **Model the state** — decide the states and transitions as an Effect Machine before touching UI (`fe-machine-modeling`).
4. **Build the UI** — wire the machine into a React component with StyleX; pull ready-made behaviors from `@ui-sdk/*` when needed (`fe-ui-workflow`).
5. **Test** — four layers, bottom-up (`fe-testing-layers`; visual details in `fe-visual-qa`): machine model, wiring (Storybook play), pixels (screenshot), coverage gate.
6. **Check and commit** — `pnpm check`, then the multi-commit discipline (`fe-feature-sdlc`).
7. **Prove and tag** — live demo through Storybook if asked, then a git tag (`fe-release-workflow`).

## Where to look

| Question | Look at |
|---|---|
| How the machine → UI → tests chain hangs together | The feature's machine module → component → tests (`src/name-machine.ts` → `src/Greeting.tsx` → `src/*.test.*` in the reference repo) |
| Where issues and specs live | `docs/agents/issue-tracker.md` (run `setup-fe-skills` if the repo has none) |
| Where domain terms and decisions live | `docs/agents/domain.md` (single-context: `GLOSSARY.md`, `docs/adr/`) |
| How specs are written | The project's spec template (e.g. `specs/_template.md`) |
| Visual QA: model checkpoints, Storybook play, Chromium screenshots, coverage gate | `skill://fe-visual-qa` |
| Stack constraints and failure modes | The `fe-*` skills in this plugin; each records verified constraints and failure modes |
| Repo conventions for agents | The project's `AGENTS.md` or `CLAUDE.md` |

## Verify your environment

Run the project's unit layer and compare with its expected files and tests:

```bash
pnpm exec vitest run --project=unit
```

If counts drift after a pull, do not chase them — the tests moved, not your environment. Re-read the newest commits before assuming anything about the current numbers.
