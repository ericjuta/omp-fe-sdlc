# Skill eval harness

This directory measures two things about the plugin's skills in bounded headless Oh My Pi
sessions:

1. **Triggering** — does a prompt that needs a skill open one of the expected skills, and does
   a prompt that needs none open no plugin skill?
2. **Outcomes** — for cases with deterministic answer checks, does the final answer contain the
   expected markers?

Nothing here is a quality benchmark. A skill opening does not prove its advice was followed.

## What is in the directory

| File | Purpose |
|---|---|
| `fixture.py` | Builds the deterministic fixture project and returns its SHA-256 digest. |
| `cases.py` | Loads and validates case files against the shipped skills. |
| `run.py` | Runs cases as bounded `omp` sessions for one arm and writes JSONL rows. |
| `grade.py` | Scores rows against trigger expectations and outcome regexes; offline. |
| `cases.json` | Development set: 11 trigger cases and 4 negative controls. |
| `cases-smoke.json` | Release smoke: 2 trigger cases and 2 negative controls. |
| `holdout.json` | Held-out prompt set; do not tune prompts or skill wording against it. |
| `results/` | Raw JSONL rows from recorded runs, one file per arm. |

## The fixture

`fixture.build(root)` writes eight fixed files under `root`:

| Path | Role |
|---|---|
| `package.json` | Reference-stack scripts (`vp check`, `vp test`, `vp build`) and dependencies |
| `vitest.config.ts` | `unit`, `storybook` and `visual` test projects |
| `GLOSSARY.md` | Domain terms for the greeting flow |
| `src/greeting-machine.ts` | Effect Machine statechart with Idle, Loading, Loaded, Failed states |
| `src/Greeting.tsx` | React component bound to the machine atom |
| `src/Greeting.stories.tsx` | One Storybook story |
| `src/greeting-machine.test.ts` | One model test |
| `src/format.ts` | Small helper with a `greet` function for a negative-control rename prompt |

The content is fixed: no clock, randomness or environment. Two builds produce identical bytes,
and each attempt gets its own fresh copy.

## The arms

Each arm is set through a one-shot `--config` overlay for that process only:

| Arm | Overlay |
|---|---|
| `skill` | `skills.customDirectories` points at this checkout's `skills/`; namespaced copies of the plugin's skills are ignored |
| `none` | every plugin skill is ignored by bare name and by namespaced patterns |

Sessions run with `--no-extensions --no-rules --no-lsp --no-title --no-context-files`, a fixed
tool list, and `--max-time` and `--max-calls` bounds. The fixture directory is removed after
each attempt unless `--keep-workdir` is passed.

## Case format

```json
{
  "id": "machine_loading_state",
  "prompt": "Add a loading state to src/greeting-machine.ts ...",
  "expect": "trigger",
  "skills": ["fe-machine-modeling", "fe-feature-sdlc"],
  "outcome": {
    "must_match_all": [
      {"name": "state", "pattern": "(?i)state"},
      {"name": "loading", "pattern": "(?i)loading"}
    ]
  }
}
```

- `expect: trigger` passes when any listed skill is opened.
- `expect: no_trigger` passes when none of the plugin's 15 skills is opened.
- `expect: either` always passes the trigger check.
- `outcome.must_match_all` is optional; each regex is tested against the final answer.
- `grill-with-docs`, `setup-fe-skills` and `wayfinder` set `disable-model-invocation: true`, so
  the development set does not use them as automatic-trigger cases.

A skill counts as opened only when a `read` call targets `skill://<name>/...` or an `eval` call
loads that URI. Writing text that mentions a skill URI does not count.

## Run

Preflight validates the cases, builds the fixture and prints the plan without calling a model:

```sh
python3 evals/run.py --preflight --cases evals/cases.json
```

Run one arm at a time with bounded jobs:

```sh
python3 evals/run.py --arm skill --cases evals/cases-smoke.json --reps 1 --jobs 1 --out /tmp/fe-skill.jsonl
python3 evals/run.py --arm none  --cases evals/cases-smoke.json --reps 1 --jobs 1 --out /tmp/fe-none.jsonl
```

`run.py` writes one JSON row per attempt to `<out>` and the case definitions to
`<out>.cases.json`. Each row records the skills opened, whether an expected skill was opened,
the final answer, model and thinking level, usage, call count, timing and stop reason.

| Flag | Meaning |
|---|---|
| `--arm skill\|none` | Which overlay to apply. Default `skill`. |
| `--cases PATH` | Case file. Default `evals/cases.json`. |
| `--out PATH` | Output path; `.jsonl` is appended when missing. Default `results.jsonl`. |
| `--omp PATH` | OMP executable. Default `omp`. |
| `--model`, `--thinking` | Optional model and thinking-level overrides. |
| `--reps N` | Attempts per case. Use at least 3 before drawing conclusions. |
| `--jobs N` | Parallel attempts, capped at 3. Default 1. |
| `--max-time`, `--max-calls` | Per-session bounds. Default 240 seconds and 40 calls. |
| `--preflight` | Validate and print the plan; runs nothing. |
| `--keep-workdir` | Keep per-attempt fixture directories. |

## Grade

```sh
python3 evals/grade.py /tmp/fe-skill.jsonl
python3 evals/grade.py /tmp/fe-none.jsonl --fail-on-miss
```

The grader reads the sibling `<rows>.cases.json` unless `--cases` is given. It prints one line
per case with triggered count, expected-skill count, trigger passes, outcome passes and average
seconds, then the overall rates. Exit code is 0 unless `--fail-on-miss` is passed and a scored
check fails.

## Measured results

One smoke run, 2026-12-20: `evals/cases-smoke.json`, 1 rep, `--jobs 1 --max-time 120`, host
default model `claude-fable-5-2` (thinking level auto, resolved `low`). Raw rows are in
`evals/results/smoke-2026-12-20-{skill,none}.jsonl`; regrade them with
`python3 evals/grade.py evals/results/smoke-2026-12-20-skill.jsonl --cases evals/cases-smoke.json`.

```text
case                   expect      arm    reps  triggered  expected  pass  outcome  avg_s
smoke_machine_loading  trigger     skill     1    1/1        1/1       1/1   0/1     120.2
smoke_testing_layers   trigger     skill     1    1/1        1/1       1/1     -      56.8
smoke_file_count       no_trigger  skill     1    0/1        0/1       1/1   1/1       4.0
smoke_build_command    no_trigger  skill     1    0/1        0/1       1/1   1/1       3.8
smoke_machine_loading  trigger     none      1    0/1        0/1       0/1   1/1      55.6
smoke_testing_layers   trigger     none      1    0/1        0/1       0/1     -      80.1
smoke_file_count       no_trigger  none      1    0/1        0/1       1/1   1/1       3.9
smoke_build_command    no_trigger  none      1    0/1        0/1       1/1   1/1       4.0
```

What this smoke shows:

- In the `skill` arm the expected skill opened on both trigger cases (`fe-machine-modeling`,
  `fe-testing-layers`) and no plugin skill opened on either negative control.
- In the `none` arm no plugin skill opened, so the trigger cases fail the expected-skill check
  as designed. The negative controls still pass.
- The machine trigger case hit the 120-second max-time (returncode 1, no final answer), so its
  outcome check failed; the other outcome checks passed. This is a harness limit, not a claim
  about the skill: the session was editing files and trying to run the fixture's uninstalled
  toolchain.
- The outcome checks also passed in the `none` arm. They are coarse markers and do not
  separate the arms at this size.

Caveats: one rep, one host, one model, four cases. This is a release smoke, not a measurement
of skill quality. Re-run with `--reps 3` and more cases before citing numbers.

### Development set, 2026-12-20

15 cases (`evals/cases.json`), 3 reps per case per arm, `--jobs 1 --max-time 120`, host
default model `claude-fable-5-2` (thinking level auto, resolved `low`). Raw rows are in
`evals/results/development-2026-12-20-{skill,none}.jsonl`; regrade them with
`python3 evals/grade.py evals/results/development-2026-12-20-skill.jsonl --cases evals/cases.json`.

- `skill` arm: expected skill opened 33/33 (1.00), false triggers 0/12 (0.00), outcome
  checks 13/15 (0.87).
- `none` arm: expected skill opened 0/33 (0/3 on every trigger case, as designed), false
  triggers 0/12 (0.00), outcome checks 14/15 (0.93).

```text
case                     expect     arm    reps triggered expected  pass  outcome  avg_s
machine_loading_state    trigger    skill     3    3/3      3/3     3/3       1/3   90.2
ui_component_work        trigger    skill     3    3/3      3/3     3/3         -   23.7
testing_layers           trigger    skill     3    3/3      3/3     3/3         -   62.0
visual_qa                trigger    skill     3    3/3      3/3     3/3         -  116.6
release_gate             trigger    skill     3    3/3      3/3     3/3       3/3   21.2
feature_sdlc             trigger    skill     3    3/3      3/3     3/3         -   79.2
onboarding               trigger    skill     3    3/3      3/3     3/3         -   19.4
domain_modeling          trigger    skill     3    3/3      3/3     3/3         -   39.1
grilling                 trigger    skill     3    3/3      3/3     3/3         -   44.2
prototype                trigger    skill     3    3/3      3/3     3/3         -  120.2
research                 trigger    skill     3    3/3      3/3     3/3         -  120.3
file_count               no_trigger skill     3    0/3      0/3     3/3       3/3    3.9
package_version          no_trigger skill     3    0/3      0/3     3/3       3/3    4.1
simple_rename            no_trigger skill     3    0/3      0/3     3/3         -   11.4
build_command            no_trigger skill     3    0/3      0/3     3/3       3/3    4.1

case                     expect     arm    reps triggered expected  pass  outcome  avg_s
machine_loading_state    trigger    none      3    0/3      0/3     0/3       2/3   65.1
ui_component_work        trigger    none      3    0/3      0/3     0/3         -   55.5
testing_layers           trigger    none      3    0/3      0/3     0/3         -   63.1
visual_qa                trigger    none      3    0/3      0/3     0/3         -  120.6
release_gate             trigger    none      3    0/3      0/3     0/3       3/3   21.4
feature_sdlc             trigger    none      3    0/3      0/3     0/3         -   55.5
onboarding               trigger    none      3    0/3      0/3     0/3         -   20.5
domain_modeling          trigger    none      3    0/3      0/3     0/3         -   48.5
grilling                 trigger    none      3    0/3      0/3     0/3         -   29.3
prototype                trigger    none      3    0/3      0/3     0/3         -   93.1
research                 trigger    none      3    0/3      0/3     0/3         -  120.2
file_count               no_trigger none      3    0/3      0/3     3/3       3/3    4.1
package_version          no_trigger none      3    0/3      0/3     3/3       3/3    4.2
simple_rename            no_trigger none      3    0/3      0/3     3/3         -   12.2
build_command            no_trigger none      3    0/3      0/3     3/3       3/3    4.1
```

What the development run shows:

- Every trigger case opened an expected skill in the `skill` arm on all three reps, and
  none of the 12 negative-control attempts opened a plugin skill in either arm.
- The `none` arm opened no plugin skill, so its trigger checks fail as designed.
- All outcome-check failures were empty final answers from OMP's own `--max-time 120` stop:
  `machine_loading_state` reps 1-2 in the `skill` arm and rep 3 in the `none` arm. Seven
  attempts per arm ended without a final answer at the time limit, including unscored
  `visual_qa`, `prototype` and `research` attempts. Rows recorded before the `classify_stop`
  fix in `evals/run.py` label some zero-returncode timeouts as `stop=exit`; new runs label
  them `deadline`.
- The remaining outcome markers passed in both arms (`release_gate` 3/3 and the three scored
  controls 3/3 each). As with the smoke, coarse answer markers do not separate the arms; the
  distinguishing measurement here is skill opening.

Caveats: one host, one model, prompts authored by the same repository. Three reps is still a
small sample, and this is not a skill-quality benchmark.

## Limits worth stating

- The case sets are written by the same repository that ships the skills, so they encode this
  project's prompts and expectations.
- Triggering is availability, not quality: a skill can open and its advice still be ignored.
- Outcome checks are regex markers on the final answer. They are deterministic and cheap, and
  they cannot judge subtle correctness.
- Sessions vary run to run. One rep is a smoke check, not a measurement.
- `--model` defaults to the host's default role; always record the model when reporting results.
