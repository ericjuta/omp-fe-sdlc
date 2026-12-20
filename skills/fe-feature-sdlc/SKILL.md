---
name: fe-feature-sdlc
description: "Run the front-end SDLC for any change: the highest-ROI order from issue/spec to modeled state, UI, four test layers, checks, multi-commit, and tag. Use when starting, planning, or finishing a feature, refactor, or bug fix in a front-end project that follows this plugin's stack."
license: MIT
metadata:
  version: 0.1.0
---

# Front-end feature SDLC

The highest-ROI sequence for a front-end change in a project that follows this plugin. Each step exists because skipping it costs more later. Do not reorder the test layers; do reorder everything else to fit the size of the change.

## ROI order

1. **Decide the state first, pixels last.** Most front-end bugs are wrong state, not wrong CSS. A machine plus a model test catches them in milliseconds; a screenshot test catches them in seconds and only if a checkpoint exists.
2. **One source of truth.** Machine defines states/events. The model test compares it to a reference. Story play and screenshots exercise the same checkpoints. Never let a test hand-write expectations the machine already encodes.
3. **Cheap gate before expensive gate.** `pnpm check` (seconds) → `pnpm test` (seconds) → `pnpm build` → live Storybook proof. Never debug through the browser what a unit test can tell you.
4. **Proof beats assertion.** A test you have not seen fail is a guess. For every new invariant, mutate the code, watch the right test go red, restore.

## Steps

### 1. Frame the change

- Read the project's `AGENTS.md` or `CLAUDE.md`, and if the change touches domain concepts, check `GLOSSARY.md` / `docs/adr/` (may not exist yet — proceed silently).
- Read the ticket from the repo's issue tracker (see `docs/agents/issue-tracker.md`; run the `setup-fe-skills` skill if the repo has no tracker config). Read the ticket before writing code.
- Small change (one behavior, one file): skip the spec. Larger change or a behavior change with trade-offs: copy the project's spec template (e.g. `specs/_template.md`) to `specs/<slug>.md` and keep it current. Too big for one session: chart a Wayfinder map (`skill://wayfinder`), which plans decisions and does not build.

### 2. Model the state

Use `fe-machine-modeling` (`skill://fe-machine-modeling`). Write or edit the machine and its unit tests before the component. A component edit that changes behavior without a machine change means the state leaked into React — fix that first.

### 3. Build the UI

Use `fe-ui-workflow` (`skill://fe-ui-workflow`). Render states with `MachineState`, dispatch events with `useAtomSet`, style with StyleX, pull primitives from `@ui-sdk/*` when they exist.

### 4. Test the four layers

Use `fe-testing-layers`; for the visual QA layer (checkpoints, Chromium baselines, coverage gate), use `fe-visual-qa`:

| Layer | Project | File pattern | Runs |
|---|---|---|---|
| Machine model | `unit` | `src/*.test.ts` | node, ms |
| Coverage gate | `unit` | `src/*.test.ts` | node, ms |
| Story play (wiring) | `storybook` | `src/*.stories.tsx` | headless Chromium |
| Pixels | `visual` | `src/*.visual.test.tsx` | headless Chromium + committed PNGs |

Project and file names are the reference Vitest configuration; adapt them to the project's config. Run one layer while iterating (`pnpm exec vitest run --project=unit`), all of them before committing.

### 5. Verify

```bash
pnpm check        # vp: format + lint (type-aware) + type check
pnpm test         # all three projects
pnpm build        # production bundle
```

Chunk-size warnings on build are advisory unless the project sets a budget. If `vp check` fails in `.agents/**` or `.claude/**`, the formatter is scanning agent skill files — add those directories to the formatter's ignore list rather than editing the skills. Map the commands to the project's own scripts if it does not use `pnpm`/`vp`.

### 6. Commit in logical slices

Split the working tree by intent, not by file. In an OMP session, use the eval `commit` namespace (`help://eval/commit`) for shared trees; it captures only the lines you and your subagents wrote, leaving other agents' work untouched:

```js
const d = await commit.draft();
await d.only("src/name-machine.ts", "src/name-machine.test.ts"); // narrow first — a fresh draft selects everything
const r = await d.commit("feat: ...", ["- bullet"]);
```

Rules that have bitten here:

- A fresh draft preselects **all** Main edits. Always `only(...)` before committing a subset.
- Formatter rewrites show up as unrecorded units; `d.show(path)` to inspect, `d.take(path, [unitId])` to include, `d.take(path)` for whole files.
- Generated screenshot PNGs are unrecorded whole-file units — `take(path, [1])`.
- Commit messages: conventional prefix + why-focused body bullets. Match existing history (`git log --oneline -10`).
- Without the eval kernel, stage by intent (`git add -p` or explicit paths) and check `git diff --cached --stat` before committing.

### 7. Tag when the slice is coherent

Annotated tag, only after checks and tests pass on a clean tree. See `fe-release-workflow` (`skill://fe-release-workflow`).

## Stop conditions

Do not call a change done until:

- [ ] Machine (if behavior changed) + model test updated, mutation-tested
- [ ] Coverage gate passes within its exploration bounds: every reachable state has a checkpoint and state/branch/event misses are zero
- [ ] Story play and visual baselines updated deliberately (`-u` only after reviewing diffs)
- [ ] `pnpm check`, `pnpm test`, `pnpm build` green after the last edit
- [ ] Working tree clean, commits split by intent, tag placed if requested
