---
name: fe-visual-qa
description: "Do visual QA in a machine-modeled front-end: connect Effect Machine checkpoints to Storybook stories, Vitest browser screenshots, and a bounded model coverage gate. Use when adding or changing UI states, stories, screenshot baselines, or visual tests."
license: MIT
metadata:
  version: 0.1.0
---

# Visual QA

Visual QA proves three separate things; none replaces another:

1. **Logic** — the Effect Machine matches a reference model over generated event sequences.
2. **Wiring** — the rendered React component matches the machine through real interaction.
3. **Pixels** — layout, typography, and color match an intentional baseline for every checkpoint.

The coverage gate keeps the checkpoint list honest: a state or branch reachable within the gate's exploration bounds cannot ship without a checkpoint.

## Layer map

| Layer | Vitest project | File (reference) | Proves | Cost |
|---|---|---|---|---|
| Logic | `unit` | `src/name-machine.test.ts` | Machine matches a reference model; failures shrink to a replay | ms |
| Glue | `unit` | `src/visual-checkpoints.test.ts` | Explored states and checkpoint traces cover the declared states and branches | ms |
| Wiring | `storybook` | `src/Greeting.stories.tsx` | React ↔ AtomMachine ↔ DOM through real typing | s |
| Pixels | `visual` | `src/Greeting.visual.test.tsx` | Chromium screenshots match reviewed baselines | s |

Project and file names are the reference Vitest configuration; adapt them to the project's own config. Run one layer while iterating:

```bash
pnpm exec vitest run --project=unit
pnpm exec vitest run --project=storybook
pnpm exec vitest run --project=visual
```

Run all: `pnpm test`. Run the full gate before committing: `pnpm check && pnpm test && pnpm build`.

## 1. Model tests (`unit`)

The feature's `src/name-machine.test.ts` has three kinds:

- **Planner check** — `MachineTest.check(NameMachine, { input, events })`; assert `report.ok` with `MachineTest.formatCheckReport(report)`. Do not assert on sampled limits you did not ask for; explicit events add a `customEvents` limit.
- **Model-based property test** — `it.effect.prop` with `MachineTest.runtimeCommands(...).arbitrary` (bounded: 0–12 commands, no advance/stop/checkpoint) and `MachineTest.runCausalCommands(probe, commands, { initialModel, transition, assert })`. The transition updates a plain reference model (`{ raw }`); `assert` compares the live snapshot to both. Seed it (`{ arbitrary: { runs: 50, seed: 20261217 } }`) so failures replay.
- **Startup tests** — `LocalMachine.start(machine, { name: "  Ada  " })`; assert initial routing, send an event, assert the next state.

A failure prints a replay token; paste it back to reproduce. When a property test shrinks to a counterexample, add that input to `src/visual-checkpoints.ts` so it is exercised visually too.

## 2. Checkpoint source of truth

`src/visual-checkpoints.ts` defines `VisualCheckpoint` as `{ name, input, events }` — event sequences, not component props. The same list feeds the coverage gate and the pixel test, so they cannot drift.

Example checkpoints for the reference greeting feature: `blank-default`, `named-personalized`, `named-trimmed`, `blank-stays-blank`, `typed-ada`, `cleared-blank`, `updated-name`.

Rules:

- Add a checkpoint whenever a new state or branch becomes reachable, or a shrunk counterexample appears.
- Keep names stable and kebab-case; the screenshot filename includes the checkpoint name and browser/platform.
- Derive expected state/display from the machine (`LocalMachine` or `MachineTest.run`), not by hand-writing the greeting in the test. `expectedStatePath` in `src/visual-checkpoints.ts` is the gate-side derivation for this simple machine.

## 3. Coverage gate (`unit`)

`src/visual-checkpoints.test.ts` ties the machine to the pixels:

- `MachineTest.explore(NameMachine, { input: { name: "" }, events: () => representativeEvents, stateKey: ({ snapshot }) => JSON.stringify(snapshot) })` — bounded BFS over logical states. Assert `completeness` is `{ _tag: "Complete" }`.
- Every reachable non-root path in `explored.nodes` must appear among the checkpoints' `expectedStatePath` values. A new state without a checkpoint fails the gate.
- Run each checkpoint through `MachineTest.run(NameMachine, { input, events })`; assert its final configuration matches `expectedStatePath`.
- `MachineTest.coverage(NameMachine, traces)` must report:
  - `states.activation.missing === 0`
  - `transitions.branches.missing === 0` and `transitions.branches.misses` empty
  - `events.available && coverage.events.missing === 0`

**Bounded, not exhaustive.** `explore` is limited by its input, representative events, `stateKey`, depth/state/transition limits, and the event representative set. `Complete` means complete within those bounds. If coverage misses a branch, add a checkpoint or representative event that reaches it; do not weaken the assertion. If identical states can run different work, include `trace.work` in `stateKey`. Keep the planner check in `src/name-machine.test.ts`.

## 4. Storybook play (`storybook`)

Stories live in `src/Greeting.stories.tsx`: `Default`, `Personalized` (args), and `Typing` (interaction script).

- Import `expect, userEvent, waitFor, within` from `storybook/test`.
- Machine-driven updates are async: re-query inside `waitFor(() => expect(...))` after typing. A direct post-type assertion fails.
- Assert by role/label (`getByRole("heading")`, `getByLabelText("Your name")`), not by class or test id.
- Keep pixel assertions out of play functions: `storybook/test`'s `expect` is Storybook's Chai-based expect, not Vitest browser `expect`, and has no `toMatchScreenshot`. Pixels belong in the `visual` project.
- Storybook's Vitest plugin ignores `test.include`; it runs stories, not arbitrary test files. That is why the visual project is separate.

## 5. Pixel tests (`visual`)

`src/Greeting.visual.test.tsx` renders the composed story and compares screenshots:

1. For each checkpoint, run `LocalMachine` to derive the expected greeting.
2. Render `composeStories(Greeting.stories).Default` with `initialName={checkpoint.input}` into a fresh container.
3. Replay checkpoint events with `userEvent.fill` on `page.getByLabelText("Your name")`.
4. Assert the heading has the model-derived text via `await expect.element(page.getByRole("heading")).toHaveTextContent(expected)`.
5. Compare the page: `await expect(page).toMatchScreenshot(checkpoint.name, { comparatorName: "pixelmatch", comparatorOptions: { allowedMismatchedPixelRatio: 0 } })`.
6. Clean up in `afterEach` with `act`, `root.unmount()`, and `container.remove()`.

Setup and wiring facts:

- `src/visual-test-setup.ts` calls `setProjectAnnotations(preview)`, sets `IS_REACT_ACT_ENVIRONMENT`, awaits `document.fonts.ready`, and disables animation, transition, and caret for stable captures.
- `vite.config.ts` gives the visual project `include: ["src/**/*.visual.test.tsx"]`, `setupFiles: ["./src/visual-test-setup.ts"]`, headless Playwright Chromium, viewport `1200×900`, and `expect.toMatchScreenshot.screenshotDirectory: "__screenshots__"`.
- `unit` explicitly excludes `src/**/*.visual.test.tsx`; without it the node pool imports `vitest/browser` and fails.
- Each Chromium project needs a unique browser instance name (`storybook-chromium`, `visual-chromium`); duplicate nested project names fail at startup.
- `composeStories` and `setProjectAnnotations` come from `@storybook/react-vite`; `.storybook/preview.ts` exports a typed `Preview` default.
- `toMatchScreenshot` does not retry; DOM assertions via `expect.element` do. Wait for the heading before capturing.
- Baselines live under `src/__screenshots__/Greeting.visual.test.tsx/<name>-chromium-<platform>.png`. Missing references fail.
- Regenerate only after reviewing the failure: `pnpm exec vitest run --project=visual -u`. Inspect the generated PNGs and attachments under `.vitest/attachments` (gitignored). Never blind-update.
- Baselines are platform-specific: commit baselines for the platforms CI runs. Linux CI needs Linux baselines generated on Linux; do not hand-rename. `.vitest/` is gitignored.

## 6. Proof discipline

A green test that was never seen red proves nothing. After writing or changing a test, mutate the code it guards, run the layer, confirm the specific test fails for the right reason, restore, and rerun green.

Verified example: swapping `display` to `raw` in `Named` transitions failed only `named-trimmed` (`1 failed | 6 passed`) and the model property test; restoring passed all seven visual checkpoints. Report both the red failure and the restored green run.

## Workflow

1. Change the machine and model tests first; run `--project=unit`.
2. Update Storybook stories/play; run `--project=storybook`.
3. Add or adjust checkpoints in `src/visual-checkpoints.ts`; the gate must pass.
4. Update the visual test if interaction or expectations changed; run `--project=visual`.
5. Review screenshot changes. If intentional, regenerate with `-u`, inspect the new PNGs, then run the project again without `-u`.
6. Run `pnpm check`, `pnpm test`, `pnpm build`.
7. Commit code and generated baselines separately when possible; never commit `.vitest/` attachments.

## Limits and out-of-scope

- **Aesthetics** — screenshots catch regressions, not whether the design is good. Review visually.
- **Accessibility semantics** — use a dedicated a11y check (for example `toMatchAriaSnapshot`, currently experimental) or manual review; do not claim it from pixels alone.
- **Cross-browser** — only the `visual-chromium` instance exists. Firefox/WebKit need additional browser instances and their own baselines.
- **Linux CI** — Darwin baselines do not apply; generate Linux references on Linux before relying on CI.
- **State correctness** — screenshots alone do not prove the machine is right; the model test and coverage gate do that.

## Checklist

- [ ] Machine/model test updated and mutation-proved
- [ ] Gate: exploration complete within its bounds; every path reachable within those bounds has a checkpoint; state, branch, and event misses are zero
- [ ] Story play passes with role/label assertions and `waitFor`
- [ ] Visual test derives expected text from the model and asserts it before the screenshot
- [ ] Baselines reviewed and intentionally updated; `.vitest/` not committed
- [ ] `pnpm check`, `pnpm test`, `pnpm build` green after the last edit
- [ ] A11y, aesthetics, cross-browser, and Linux limitations stated when relevant
