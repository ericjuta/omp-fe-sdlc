# Install for other agents

Claude Code, Codex, Cursor and any other agent that reads `SKILL.md` folders can use the same
skills. `setup.sh` copies them into a skills directory, replacing earlier copies of the same
names.

## Install to the default location

```sh
git clone https://github.com/ericjuta/omp-fe-sdlc.git
sh omp-fe-sdlc/setup.sh
```

The skills land in `~/.agents/skills/<skill-name>`. The script prints every path it installed.

## Install somewhere else

Pass the target directory as the first argument:

```sh
sh omp-fe-sdlc/setup.sh .claude/skills
sh omp-fe-sdlc/setup.sh .codex/skills
sh omp-fe-sdlc/setup.sh .cursor/skills
```

The script is idempotent: it removes each same-named target directory before copying the
current skill, so re-run it after pulling updates.

## What is installed

- All 15 skill directories from `skills/`, each with `SKILL.md` and its supporting files.
- `agents/openai.yaml` manifests for each skill, used by hosts that read them.
- Supporting references: `skills/ui-sdk/references/`, `skills/prototype/LOGIC.md` and
  `UI.md`, `skills/domain-modeling/ADR-FORMAT.md` and `GLOSSARY-FORMAT.md`, and the
  `setup-fe-skills` templates.

The skills are Markdown instructions only; there is no runtime code to install. Cross-skill
references use `skill://<name>/<path>`. In Oh My Pi those URIs resolve directly. In another
host, read the referenced file from the installed skill directory.

## Invocation notes

- `grill-with-docs`, `setup-fe-skills` and `wayfinder` set `disable-model-invocation: true`.
  Invoke them explicitly in hosts that honor that flag.
- `setup-fe-skills` scaffolds `docs/agents/issue-tracker.md` and `docs/agents/domain.md` for the
  repository you are in. It never files issues outside your own repository.

## Keep vendored files unmodified

`skills/ui-sdk/` is a copy of `vercel-labs/ui` at commit
`de7f3e91abe2426ffb3738a09e53aa5c292dda30`, under Apache-2.0. Send fixes upstream rather than
editing the vendored copy. The planning and domain skills are adapted from
`mattpocock/skills` under MIT. See [Licence and attribution](../../LICENSE) and `licenses/`.
