# Reference stack

The `fe-*` skills are written for the following stack. Version numbers in the skills reflect
this reference stack; check the project's installed versions before relying on an API detail.

| Concern | Tool |
|---|---|
| Build, dev, check, tests, lint, format | `vite-plus` (`vp`) |
| React | 19 + `@stylexjs/stylex` |
| UI logic | `@typeonce/effect-machine` on Effect 4, bound via `@typeonce/effect-machine-react` and `@effect/atom-react` |
| UI primitives | `@ui-sdk/*` |
| Component workshop | Storybook 11 |
| Tests | Vitest `unit`, `storybook`, and `visual` browser projects |
| Package manager | `pnpm` |

## What is generic and what is an example

The skills contain no project name, repository or private managed skill. File names such as
`src/name-machine.ts` and `src/Greeting.tsx`, commands such as `pnpm check` and `vp`, and
paths such as `tests/visual` are the reference stack's examples. Map them to the project's own
`package.json` scripts and paths before running them.

## Layer ownership

- **StyleX** owns component styling.
- **Effect Machine** owns UI state and transitions.
- **`@ui-sdk`** owns accessible primitives and behaviors.
- **React** renders and dispatches; business logic belongs in the machine.
- **The registry** owns machine disposal.
- **Global CSS** is limited to `src/global.css`; side-effect CSS imports need the Vite client
  type reference.

## Test layers

| Layer | Proves |
|---|---|
| Model (`MachineTest`) | State transitions, guards and checkpoints behave as modeled |
| Storybook play | Components render and respond to interactions in the real DOM |
| Chromium screenshots | Rendered states match reviewed, platform-specific baselines |
| Coverage gate | Bounded exploration reaches the machine checkpoints the project declares |

Each layer catches a different failure; none replaces another.
