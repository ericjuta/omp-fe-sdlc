---
name: fe-machine-modeling
description: "Model a feature as an @typeonce/effect-machine statechart: schema-defined states/events, choice routing for startup input, guards/updates, and the React atom binding. Use when adding or changing state, transitions, or UI behavior in a project using Effect Machine."
license: MIT
metadata:
  version: 0.1.0
---

# Modeling state with Effect Machine (0.48, Effect 4.2.1)

The machine is the source of truth. Model it before building UI, and prove it with `MachineTest` before adding pixels. Version numbers reflect the reference stack; check the project's installed versions before relying on an API detail.

## Anatomy

```ts
// src/name-machine.ts
export const NameInput = Schema.Struct({ name: Schema.String });

export const NameStates = Machine.state({
  fields: { initialName: Schema.String },          // root data
  states: {
    Routing: { type: "choice" },                   // startup router
    Blank: {},
    Named: { fields: { raw: Schema.String, display: Schema.String } },
  },
});

export const NameEvents = Machine.events({ Changed: { value: Schema.String } });

export const NameMachine = Machine.make({
  id: "Name", root: NameStates, input: NameInput, events: NameEvents,
}).handle({
  root: ({ input }) => ({ initialName: input.name }),
  initial: { target: "Routing" },
  states: { /* ... */ },
});
```

Rules that cause compile errors or silent bugs:

- **State values carry `_tag`.** `NameStates.get(snapshot, "Named")` returns `{ _tag: "Named", raw, display }`. Assertions include `_tag`.
- **`initial` is static.** To route startup input between sibling states, add a `{ type: "choice" }` state, target it from `initial`, and resolve with `choice: { branches, resolve }` reading `root` data.
- **Branches and resolver must match.** Every `select.target`/`select.update`/`select.stay` the resolver can return must appear in `branches`, and vice versa. `select.update({ Named: {...} })` requires `{ update: "Named" }` in `branches`.
- **Handlers accept targets, updates, or `{ stay: true }`** — never raw values. Chained `handle` calls create independent machines.
- **Public and internal event tags must be disjoint**; source names unique across registries; root state cannot be named `root`.
- `Machine.events` gives deferred constructors (`NameEvents.Changed({ value })`); raw `{ _tag: "Changed", value }` also works at runtime. Validation happens on delivery and refused events raise `MachineSchemaDecodeError` without stopping the machine.

## Choosing a shape

- Two or more distinct views → explicit states (`Blank` / `Named`), not booleans on one state.
- Startup depends on input → `choice` state (`Routing`), not a derived render check.
- Empty/whitespace fallback → compute in the resolver (`trim()`), store both raw and derived display if they differ.
- Guards and decline: `stay` accepts; guards/decline refuse only on `on`/`always`. Check `NameStates.matches` and `MachineState` paths for which branch fired.

## React binding

```tsx
const makeNameMachine = AtomMachine.factory(NameMachine);

function Body({ initialName }: { initialName: string }) {
  const machine = useMachineAtom(() => makeNameMachine({ name: initialName }));
  const send = useAtomSet(machine.send);
  return (
    <>
      <MachineState machine={machine} path="Blank">{() => <h1>Hello, there!</h1>}</MachineState>
      <MachineState machine={machine} path="Named">
        {({ value }) => <h1>Hello, {value.display}!</h1>}
      </MachineState>
      <input onChange={(e) => send(NameEvents.Changed({ value: e.target.value }))} />
    </>
  );
}

export function Greeting({ initialName = "" }: { initialName?: string }) {
  return <RegistryProvider><Body initialName={initialName} /></RegistryProvider>;
}
```

- One `AtomMachine` instance per registry; `RegistryProvider` owns the subtree registry and disposes the machine.
- `useMachineAtom` queues startup writes; `MachineState` renders without suspending (do not wrap hydrated forms in Suspense).
- React input `defaultValue` reflects `initialName`, but the machine routes from its own `input` — keep both fed from the same prop so a prefilled input cannot disagree with the heading.
- `useAtomSet(machine.send)` mounts without subscribing — good for event dispatch only.

## Verify the model

- Run `MachineTest.check` (planner errors), `it.effect.prop` with `runtimeCommands` + `runCausalCommands` (live machine vs reference model, shrinkable, seeded), and startup tests. See the feature's `src/name-machine.test.ts` in the reference repo.
- Coverage gate: a test like `src/visual-checkpoints.test.ts` fails when a reachable state or transition branch has no visual checkpoint. Adding a state to the machine without adding a checkpoint is a red test — that is the point. See `fe-visual-qa`.
- Mutation-prove every model change: break one resolver branch, watch the prop test shrink to a counterexample, restore.
- Trust Vitest over ad-hoc Bun scripts. Standalone Bun can load duplicate Effect copies and report `Missing key at ["_tag"]` even when the Vitest run is green.
