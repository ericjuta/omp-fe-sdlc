---
name: fe-ui-workflow
description: "Build or change React components with StyleX, the Effect Machine atom binding, and @ui-sdk primitives. Use when adding a component, wiring machine state to UI, styling, or reaching for a ui-sdk behavior."
license: MIT
metadata:
  version: 0.1.0
---

# Building UI

Three tools with strict roles. Do not mix them:

| Concern | Tool | Rule |
|---|---|---|
| Component styles | `@stylexjs/stylex` | All visual styling lives in `stylex.create(...)` + `stylex.props(...)`. No CSS files for components. |
| Behavior / state | `@typeonce/effect-machine` + `effect-machine-react` | The machine decides what renders; React only renders and dispatches. |
| Accessible primitives | `@ui-sdk/*` | Use shipped behaviors (dialog, select, tabs, toggle…) instead of hand-rolling ARIA. Unstyled — style via StyleX or its data attributes. |

Global CSS is limited to `src/global.css` (`body { margin: 0 }`) in the reference setup. If you add a global side-effect CSS import anywhere, the importing file needs `/// <reference types="vite/client" />` at the top or `vp check` fails with TS2882 (verified: `.storybook/preview.ts`).

## Component pattern

```tsx
import * as stylex from "@stylexjs/stylex";
import { RegistryProvider, useAtomSet } from "@effect/atom-react";
import { useMachineAtom, MachineState } from "@typeonce/effect-machine-react";
import { AtomMachine } from "@typeonce/effect-machine/reactivity";
import { NameEvents, NameMachine } from "./name-machine";

const styles = stylex.create({
  page: { display: "grid", /* ... */ },
  heading: { fontSize: "clamp(2rem, 6vw, 5rem)" },
});

const makeNameMachine = AtomMachine.factory(NameMachine);

function GreetingBody({ initialName }: { initialName: string }) {
  const machine = useMachineAtom(() => makeNameMachine({ name: initialName }));
  const send = useAtomSet(machine.send);

  return (
    <main {...stylex.props(styles.page)}>
      <MachineState machine={machine} path="Blank">
        {() => <h1 {...stylex.props(styles.heading)}>Hello, there!</h1>}
      </MachineState>
      <MachineState machine={machine} path="Named">
        {({ value }) => <h1 {...stylex.props(styles.heading)}>Hello, {value.display}!</h1>}
      </MachineState>
      <input
        {...stylex.props(styles.input)}
        aria-label="Your name"
        placeholder="Your name"
        defaultValue={initialName}
        onChange={(event) => send(NameEvents.Changed({ value: event.target.value }))}
      />
    </main>
  );
}

export function Greeting({ initialName = "" }: { initialName?: string }) {
  return (
    <RegistryProvider>
      <GreetingBody initialName={initialName} />
    </RegistryProvider>
  );
}
```

Rules:

- **No business logic in JSX.** A conditional render that encodes state (`name ? "User" : "Guest"`) is a modeling bug — add a machine state and a `MachineState` branch. `trim()`-style fallback logic belongs in the resolver, not the component.
- **One machine per registry subtree.** `RegistryProvider` owns disposal; `useMachineAtom` creates the machine lazily and queues startup writes.
- **Feed the machine and DOM inputs from the same prop** (`initialName`), so prefilled input and initial heading cannot disagree.
- **`MachineState` children receive the state value with `_tag`.** Read fields directly (`value.display`).
- **Name every control** (`aria-label` or visible label). `page.getByLabelText` in visual tests depends on it.
- **No `as` props, no `role=` hand-rolls** when a ui-sdk component exists.
- **Comments are rare** — only browser quirks, APG rules, or trade-offs, in one or two lines. No JSDoc on app code.

## Using ui-sdk (`@ui-sdk/*`)

If the project has `@ui-sdk/*` installed, follow the `ui-sdk` skill (`skill://ui-sdk`) and read `node_modules/@ui-sdk/<framework>/docs/llms.txt` first. To build a new primitive, search `docs/core.md` by heading and read `rendering.md` next to it. Key rules:

- Import from per-component entries (`@ui-sdk/react/toggle`, not the package root).
- Components are unstyled. Style with StyleX or CSS targeting `data-slot` / state attributes (`data-pressed`, `data-open`). Never inline styles for state.
- Add `@import "@ui-sdk/core/layer.css";` at the top of `src/global.css` only if using their default look (`web.css`) or Tailwind layer. Without that, no import needed.
- Check contrast in a real browser (4.5:1 text, 3:1 control edges/focus) — jsdom cannot see color.

## Styling constraints

- StyleX values are plain numbers/strings: `paddingBlock: "0.9rem"`, `backgroundColor: "#15131c"`, `fontSize: "clamp(2rem, 6vw, 5rem)"`.
- One `styles = stylex.create({...})` per component file, applied with `{...stylex.props(styles.x)}`.
- Changing styles changes screenshot baselines — expect to regenerate `src/__screenshots__` deliberately and review the diff.
- `@stylexjs/unplugin/vite` and `@vitejs/plugin-react` are registered once at the root of `vite.config.ts`; every Vitest project inherits them. Do not add per-project plugin copies.
