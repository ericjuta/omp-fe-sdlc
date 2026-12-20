---
name: fe-testing-layers
description: "Add or repair tests across the four front-end layers: Effect Machine model tests, Storybook play wiring, Chromium screenshot baselines, and the visual coverage gate. Use when writing tests, adding a state, changing a component, or updating screenshots."
license: MIT
metadata:
  version: 0.1.0
---

# Testing layers

Four layers, bottom-up. Each catches a different failure; none replaces another. The visual QA procedure lives in `skill://fe-visual-qa`. Project and file names below are the reference Vitest configuration; adapt them to the project's own config.

| Layer | Project | File | Proves | Speed |
|---|---|---|---|---|
| Model | `unit` | `src/name-machine.test.ts` | Machine matches a reference model over generated sequences | ms |
| Gate | `unit` | `src/visual-checkpoints.test.ts` | Explored states and checkpoint traces cover declared states/branches within exploration bounds | ms |
| Wiring | `storybook` | `src/Greeting.stories.tsx` | React ↔ AtomMachine ↔ DOM through real user interaction | s |
| Pixels | `visual` | `src/Greeting.visual.test.tsx` | Layout, typography, color did not regress | s |

Run one layer while iterating: `pnpm exec vitest run --project=unit|storybook|visual`. Run all: `pnpm test`.

## 1. Model tests (`unit`)

Three kinds, all present in a reference `src/name-machine.test.ts`:

- **Planner check** — `MachineTest.check(NameMachine, { input, events })`, assert `report.ok` with `MachineTest.formatCheckReport(report)`. Do not assert on sampled limits you did not ask for; explicit events add a `customEvents` limit.
- **Model-based property test** — `it.effect.prop` with `MachineTest.runtimeCommands(...).arbitrary` (bounded: 0–12 commands, no advance/stop/checkpoint) and `MachineTest.runCausalCommands(probe, commands, { initialModel, transition, assert })`. The transition function updates a plain reference model (`{ raw }`) and returns expected values; `assert` checks the live snapshot against both. Seed it (`{ arbitrary: { runs: 50, seed: 20261217 } }`) so failures replay.
- **Startup tests** — `LocalMachine.start(machine, { name: "  Ada  " })`, assert initial routing, send an event, assert the next state.

A failure prints a replay token; paste it back to reproduce. When a property test shrinks to a counterexample, add that input to the checkpoint list — it is now a known bug case.

## 2. Coverage gate (`unit`)

A test like `src/visual-checkpoints.test.ts` ties the machine to the pixels:

- `MachineTest.explore(NameMachine, { input, events, stateKey })` — bounded BFS of logical states. Assert `completeness` is `Complete` and every reachable non-root path appears in `visualCheckpoints`' expected paths. New state without checkpoint → red. `Complete` is only within the exploration input, representative events, `stateKey`, and limits.
- `MachineTest.run` each checkpoint's input + events, then `MachineTest.coverage(NameMachine, traces)` — assert state activation, transition branches, and available events all have `missing === 0`.

Keep the representative event list small but branch-covering (blank, whitespace, nonblank). If coverage misses a branch, add a checkpoint or representative event that reaches it; do not weaken the assertion.

## 3. Wiring tests (`storybook`)

Stories with `play` functions in `src/Greeting.stories.tsx`. Import `expect, userEvent, waitFor, within` from `storybook/test`.

- Machine-driven updates are async: re-query inside `waitFor(() => expect(...))` after typing. A direct post-type assertion fails.
- Assert by role/label (`getByRole("heading")`, `getByLabelText("Your name")`), not by class or test id.
- Keep pixel assertions out of play functions: `storybook/test`'s `expect` is Storybook's Chai-based expect, not Vitest browser `expect`, and has no `toMatchScreenshot`.
- Keep stories minimal: `Default`, one with args (`Personalized`), one interaction script (`Typing`).

## 4. Pixel tests (`visual`)

Full visual QA procedure, limits, and checklist: `skill://fe-visual-qa`. Essentials:

`src/Greeting.visual.test.tsx` renders the composed story and compares screenshots:

- Checkpoints live in `src/visual-checkpoints.ts` as `{ name, input, events }` — event sequences, not props. Same list feeds the gate and the visual test.
- For each checkpoint: run it through `LocalMachine` to derive the expected heading, render the composed story (`composeStories(Greeting.stories).Default`) with `initialName`, replay events with `userEvent.fill`, assert heading, then `expect(page).toMatchScreenshot(checkpoint.name, { comparatorName: "pixelmatch", comparatorOptions: { allowedMismatchedPixelRatio: 0 } })`.
- Setup file `src/visual-test-setup.ts` applies Storybook preview annotations, awaits fonts, disables animation/transition/caret. It also sets `IS_REACT_ACT_ENVIRONMENT`.
- Baselines: `src/__screenshots__/Greeting.visual.test.tsx/<name>-chromium-<platform>.png`. Missing reference fails; `pnpm exec vitest run --project=visual -u` regenerates. Review the diff before updating; never blind `-u`.
- Baselines are platform-specific. Commit baselines for the platforms CI runs; generate Linux baselines on Linux rather than hand-renaming.

## Project wiring facts (do not re-learn these)

- `unit` project explicitly excludes `src/**/*.visual.test.tsx`; without it the node pool imports `vitest/browser` and fails.
- Each Chromium project needs a unique instance name (`storybook-chromium`, `visual-chromium`) or Vitest refuses duplicate nested project names.
- Storybook's Vitest plugin ignores `test.include`; that is why pixels are a separate project.
- Keep `browser.expect.toMatchScreenshot.screenshotDirectory: "__screenshots__"` so paths stay relative to `src/`.
- `.vitest/` (attachments) is gitignored.

## Proof discipline

A green test that was never seen red proves nothing. After writing or changing a test, mutate the code it guards, run the layer, confirm the specific test fails for the right reason, restore, rerun green. Example: swapping `display` to `raw` in the `Named` transition failed only the `named-trimmed` checkpoint and the model property test, then restoring passed all.
