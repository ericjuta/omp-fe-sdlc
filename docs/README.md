# omp-fe-sdlc documentation

Documentation for `@ericjuta/omp-fe-sdlc`, an [Oh My Pi](https://github.com/can1357/oh-my-pi)
skills plugin for a machine-first front-end workflow. Each page is written for one kind of task.

## Tutorial

| If you want to learn by doing | Read |
|---|---|
| Take one small change through the full SDLC | [Your first modeled change](tutorial/first-modeled-change.md) |

## How-to guides

| If you want to get a job done | Read |
|---|---|
| Install the plugin in Oh My Pi and prove the skills load | [Install in Oh My Pi](how-to/install-in-omp.md) |
| Use the skills from Claude Code, Codex, Cursor or another agent | [Install for other agents](how-to/install-for-other-agents.md) |
| Run the test suite or cut a release | [Run the tests and cut a release](how-to/run-tests-and-cut-a-release.md) |
| Measure skill triggering and outcomes | [Run the evals](how-to/run-the-evals.md) |

## Reference

| If you need to look something up | Read |
|---|---|
| Every skill, its job, its licence and whether it triggers automatically | [Skills](reference/skills.md) |
| The stack the `fe-*` skills assume and how they map to a project | [Reference stack](reference/reference-stack.md) |
| Packed files, repo-only files and upstream provenance | [Package layout](reference/package-layout.md) |

## Explanation

| If you want to understand why | Read |
|---|---|
| Why the SDLC puts the state model first, and what the proof rules do and do not prove | [Why machine-first](explanation/why-machine-first.md) |

## Limits

- The `fe-*` skills are generic instructions, not an application template. They assume the
  reference stack; a project on other tools should map commands and paths before following them.
- The eval harness measures whether a skill is opened and checks deterministic answer markers.
  It is not a quality benchmark. See [Run the evals](../evals/README.md#limits-worth-stating).
- Files under `skills/ui-sdk/` are a vendored copy from `vercel-labs/ui`; send changes there to
  the upstream repository instead.
