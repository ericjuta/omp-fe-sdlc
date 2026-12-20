# Run the evals

The eval harness measures two things about the plugin's skills in bounded headless Oh My Pi
sessions:

1. **Triggering** — does the right skill get opened on a prompt that needs it, and does no
   plugin skill open on a prompt that does not?
2. **Outcomes** — for cases with deterministic answer checks, does the final answer contain
   the expected markers?

Full details, the arms, the case format and the limits are in
[the eval README](../../evals/README.md).

## Preflight (no model calls)

```sh
python3 evals/run.py --preflight --cases evals/cases.json
```

This validates the case file, builds the fixture in a temporary directory and prints the plan.
It is what the test suite runs.

## Run the smoke set

One arm at a time, one job at a time:

```sh
python3 evals/run.py --arm skill --cases evals/cases-smoke.json --reps 1 --jobs 1 --out /tmp/fe-skill.jsonl
python3 evals/run.py --arm none  --cases evals/cases-smoke.json --reps 1 --jobs 1 --out /tmp/fe-none.jsonl
```

Each run writes one JSONL row per attempt and `<out>.cases.json` with the case definitions.

## Grade the rows

```sh
python3 evals/grade.py /tmp/fe-skill.jsonl
python3 evals/grade.py /tmp/fe-none.jsonl
```

Grading is deterministic and offline. Add `--fail-on-miss` to exit non-zero when any trigger
expectation or outcome check fails.

## Full and holdout sets

```sh
python3 evals/run.py --arm skill --cases evals/cases.json --reps 3 --jobs 1 --out /tmp/fe-full.jsonl
python3 evals/run.py --arm skill --cases evals/holdout.json --reps 3 --jobs 1 --out /tmp/fe-holdout.jsonl
```

Use at least three reps before drawing conclusions. Keep `--jobs` at 1–3; parallel sessions
share one host. Runs need a working `omp` with model access and cost model tokens.

## Limits

- Triggering is availability, not answer quality. A skill opening does not prove its advice was
  followed.
- Outcome checks are regex markers on the final answer, not a judge. They catch missing
  structure, not subtle correctness.
- The case sets are written by this repository. They are a regression aid, not an independent
  benchmark.
