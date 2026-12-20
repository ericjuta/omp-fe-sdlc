---
name: fe-release-workflow
description: "Finish and release a front-end slice: run the verification gate, commit in logical slices, tag annotated versions, and prove behavior live through Storybook. Use when asked to commit, multi-commit, tag, or demonstrate the app."
license: MIT
metadata:
  version: 0.1.0
---

# Release and proof workflow

## 1. Verification gate (always, after the last edit)

```bash
pnpm check    # vp check: format + type-aware lint + tsrs type check
pnpm test     # unit + storybook + visual projects
pnpm build    # vp build
```

Map the commands to the project's own scripts if it does not use `pnpm`/`vp`.

If the change touches Storybook config or preview, also `pnpm build-storybook`.
If the change touches dependency pins or overrides, also `pnpm install --frozen-lockfile`.

A piped exit code (`... | tail`) can mask a failure — check output text or use `set -o pipefail`. Formatting fails before lint/type checks run; run `pnpm exec vp fmt <files>` then re-run `pnpm check`.

## 2. Commit in logical slices

In an OMP session, use the eval `commit` namespace (`help://eval/commit`); never `git add`/`git commit` when other agents or unrecorded edits share the tree.

```js
const d = await commit.draft();
console.log(String(d).slice(0, 2000)); // see what is preselected — it selects everything
await d.only("src/name-machine.ts", "src/name-machine.test.ts");
const r = await d.commit("feat: drive Greeting with an Effect Machine", ["- bullet"]);
```

Hard-won rules:

- **Narrow first.** A fresh draft preselects all Main edits. `only(globs)` before any partial commit.
- **Mixed files:** `d.show(path)` lists unit ids; `d.take(path, [id])` for specific hunks, `d.take(path)` whole file. Formatter rewrites appear as separate unrecorded units and must be taken explicitly.
- **Generated binaries (PNG baselines):** whole-file units — `d.take(path, [1])`.
- **Verify before committing:** `String(await d.diff())` and check the `diff --git` file list matches the intent.
- **Accidental sweep:** `git reset --soft HEAD~1 && git reset` unstages, then redraft. Plain `git reset` is acceptable; `git add`/`git commit` is not inside the eval kernel.
- Conventional commits: `feat:`, `fix:`, `chore:`, `test:`, `docs:` + why-focused body bullets. Match `git log --oneline -10`.
- Outside the eval kernel, stage by intent (`git add -p` or explicit paths) and check `git diff --cached --stat` before committing.

Commit order for a feature: model/tests → component/story → visual project → generated baselines. Each commit should be independently installable: verify lockfile-touching splits with `pnpm install --frozen-lockfile --lockfile-only --ignore-scripts --offline` in a scratch `git worktree`.

## 3. Tag

Annotated tags, only on a clean tree with green checks:

```bash
git tag -a v0.3.0 -m "v0.3.0: <one-line summary of the slice>"
git tag -n5
```

Push tags only when the project's workflow asks for them.

## 4. Live proof (when asked to show it works)

```bash
pnpm storybook   # port 6006; run as a supervised service (name, ready: {port: 6006})
```

- Story URLs: `http://127.0.0.1:6006/?path=/story/<story-id>`.
- The preview lives in `iframe#storybook-preview-iframe`; frame handles lack `waitForText` — poll `text("body")`.
- Storybook's **Run tests** sidebar runs the play functions and reports "N components passed".
- Show the **Interactions** tab for step-by-step PASS evidence, and a terminal run of `pnpm exec vitest run --project=unit --reporter=verbose` for the model test.
- Password-manager autofill frames can detach a browser relay tab; the input still lands. Re-inspect before retrying a fill.
- Leave the Storybook service running only if the user wants it; otherwise stop it after the proof.

## 5. Mutation proof (the standard, not optional)

For any change claiming an invariant is guarded: temporarily break the code (swap `display` for `raw`, drop a branch), run the specific layer, capture the red failure, restore, rerun green. Report both results. A check that cannot be made red is not a guard.
