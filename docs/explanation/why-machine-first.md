# Why machine-first

Why the front-end SDLC models state before building UI, how the four test layers divide the
proof, and what the workflow's proof rules actually claim.

## State is the source of truth

A component is a rendering of some state. If the states and transitions are implicit in
component code, every new condition adds branches in more than one place: the component, the
story, the test. Modeling the feature as an `@typeonce/effect-machine` statechart first makes
the states, events, guards and checkpoints explicit and testable without a browser.

That order is the main claim of the SDLC: frame the change, model the state, then render it.
It is a choice about where complexity lives, not a claim that every change needs a statechart.
A presentation-only change can skip the model step; the feature skill says so.

## Four layers, four different failures

The test layers are ordered bottom-up because each is cheaper and narrower than the one above
it:

1. **Model tests** drive the statechart directly. They catch wrong transitions, missing guards
   and unreachable checkpoints without rendering anything.
2. **Storybook play tests** mount the component and interact with it. They catch wiring
   mistakes between the machine, the component and the primitives.
3. **Chromium screenshot baselines** compare rendered pixels. They catch visual regressions,
   and they are reviewed, platform-specific artifacts, not auto-accepted output.
4. **The coverage gate** explores bounded event sequences and checks that the machine's
   declared checkpoints were reached. It is a completeness check over a stated bound, not a
   proof of all possible behaviors.

None of the layers replaces another. A green model test says nothing about pixels; a matching
screenshot says nothing about a transition that was never rendered.

## Shared checkpoints

The model's checkpoints feed both exploration and visuals. The visual QA skill connects each
checkpoint to a Storybook story and a screenshot baseline, so a new state that has no story is
visible as a gap rather than silently untested. Coverage is reported over the bound the project
declares; an honest report says what was explored and what was excluded.

## Mutation proof

A test that has never failed is not yet evidence. After writing or changing a test, temporarily
break the guarded code (for example, drop a branch or swap a variant), run the specific layer,
and confirm the test fails for the right reason. Restore the code and rerun green. Report both
results.

The release and testing skills state this rule directly. It is a discipline for the agent, not
a measured statistic: the source rationale recorded one mutation round-trip, not a measured
return on investment.

## What the workflow does not prove

- It is not a benchmark. The skills encode an ordering and a proof discipline; they do not
  establish that the ordering is faster or better for every codebase.
- A passing coverage gate is bounded. It proves the explored sequences reached the declared
  checkpoints, not that no other behavior exists.
- Screenshot baselines are platform-specific. A baseline recorded on one platform can fail on
  another; review changes instead of regenerating blindly.
- Skills can be opened without being followed. The eval harness measures whether a skill opens
  and checks deterministic answer markers; it does not measure whether the advice improved the
  result. See [the eval README](../../evals/README.md).
