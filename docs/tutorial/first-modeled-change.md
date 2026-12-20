# Your first modeled change

This tutorial takes one small change through the front-end SDLC using the plugin's skills. It
uses the small fixture project shipped in `evals/` so you can follow along without touching a
real repository. It takes about fifteen minutes and needs Oh My Pi with model access.

## What you will do

Add a **Reset** control to the greeting flow: a state-machine event that returns to `Idle`, a
button that dispatches it, a test for the transition, and a story for the new state.

## 1. Install the plugin

```sh
omp plugin install 'git+https://github.com/ericjuta/omp-fe-sdlc.git#v0.1.0'
```

Start a new Oh My Pi session after installing. If you already use the plugin, skip this step.

## 2. Build the fixture project

From a clone of this repository:

```sh
git clone https://github.com/ericjuta/omp-fe-sdlc.git
cd omp-fe-sdlc
python3 -c 'import sys; sys.path.insert(0, "evals"); from pathlib import Path; import fixture; print(fixture.build(Path("/tmp/fe-demo")))'
cd /tmp/fe-demo
```

The fixture contains an Effect Machine statechart (`src/greeting-machine.ts`), its React
component (`src/Greeting.tsx`), a Storybook story, a model test, and the reference-stack
`package.json`. It is plain text; nothing needs to be installed to read it.

## 3. Start from onboarding

In an Oh My Pi session opened in `/tmp/fe-demo`:

```text
/skill:fe-onboarding
```

Follow its orientation: read the reference stack, the skill map and the verification commands.
If the project's scripts differ from the reference stack, map them before continuing.

## 4. Ask for the change

Ask for the goal, not the skill:

```text
Add a Reset event to the greeting machine and a Reset button to the Greeting component,
then cover the transition with a model test.
```

Watch which skills load. A good run opens `fe-machine-modeling` first, then `fe-ui-workflow`
and `fe-testing-layers`. The skills tell the model to:

1. change the statechart schema and transition before touching the component;
2. bind the component to the machine atom and keep business logic out of React;
3. add a `MachineTest` case for the new transition;
4. prove the test can fail before trusting it.

If the model edits the component before the statechart, redirect it to the state model first.

## 5. Check the proof

Ask for the verification gate:

```text
Run the verification gate for this change and show me the results.
```

In the fixture there are no installed dependencies, so `pnpm check` or `vp test` cannot run.
That is expected: the tutorial is about the order of work and the proof discipline, not a
working toolchain. On a real project, the release skill runs the project's check, test and
build scripts and reports their actual output.

## 6. Finish

When you are done, delete the fixture:

```sh
rm -rf /tmp/fe-demo
```

## Where to go next

- Read [Why machine-first](../explanation/why-machine-first.md) for the reasoning behind the
  order and the proof rules.
- Run `setup-fe-skills` once in a real repository to scaffold its issue tracker and domain docs.
- Use [Run the evals](../how-to/run-the-evals.md) to measure whether the skills trigger on
  your own prompts.
