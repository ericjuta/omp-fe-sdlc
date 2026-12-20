# Install in Oh My Pi

This guide installs `@ericjuta/omp-fe-sdlc` into Oh My Pi and proves that the skills load.

## Install a tagged release

```sh
omp plugin install 'git+https://github.com/ericjuta/omp-fe-sdlc.git#v0.1.0'
```

Add `--force` to replace an existing installation, including one pinned to a different tag.

## Install a local checkout

Use this when you are editing the plugin and want your changes live:

```sh
omp plugin install /path/to/omp-fe-sdlc
```

A path install links the directory, so edits apply to new sessions without reinstalling.

## Prove the skills load

Start a new Oh My Pi session after installing, then ask for one skill by URI:

```sh
omp -p --no-session "Use read on skill://fe-onboarding/SKILL.md and reply with only its name." < /dev/null
```

The reply names `fe-onboarding`. Repeat with any other skill directory, for example
`skill://fe-machine-modeling/SKILL.md` or `skill://ui-sdk/SKILL.md`.

Check the installed pin:

```sh
grep omp-fe-sdlc ~/.omp/plugins/package.json
```

The line ends with the tag you installed. `~/.omp/plugins/omp-plugins.lock.json` records the
resolved commit.

## Use the skills

- Ask for the job ("model this state change with Effect Machine") and the model picks a skill
  from its description.
- Type `/skill:<name>` (for example `/skill:fe-onboarding`) to load one directly.
- `grill-with-docs`, `setup-fe-skills` and `wayfinder` set `disable-model-invocation: true`.
  Load those explicitly with `/skill:<name>`; they do not trigger from a description alone.

The plugin's `package.json` carries `"omp": {}`. Without that marker the plugin installs but
loads no skills and reports no error.

## Next

- New to the workflow? Follow [Your first modeled change](../tutorial/first-modeled-change.md).
- Configure a repository once with `setup-fe-skills`; it writes `docs/agents/issue-tracker.md`
  and `docs/agents/domain.md` from the bundled templates.
