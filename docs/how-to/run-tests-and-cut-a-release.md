# Run the tests and cut a release

The test suite is standard-library Python and finishes in under a second. This guide runs it,
checks the package, and produces a tagged release.

## Run the suite

```sh
python3 -m unittest discover -s tests -v
```

The tests check:

- the `omp` manifest marker, package name and version;
- the exact 15 skill directories, their frontmatter names, quoted descriptions and versions;
- that skills are real directories (package tarballs drop symlinks);
- version consistency across `package.json`, every `SKILL.md` `metadata.version`, the README
  install pin and `CHANGELOG.md`;
- that every skill, reference and licence file is covered by `package.json` `files`;
- that no project-specific names leaked into the generic skills;
- that every `skill://<name>` reference resolves;
- that every relative link in `README.md` and `docs/` resolves;
- that `setup.sh` installs all skills into a scratch directory;
- that the eval fixture, case files, overlay and grader work without model access.

## Check the package

```sh
tmp=$(mktemp -d)
npm pack --pack-destination "$tmp"
tar -tzf "$tmp"/*.tgz | sort
rm -rf "$tmp"
```

The tarball must contain every `skills/*/SKILL.md`, `LICENSE`, both files under `licenses/`,
`README.md` and `CHANGELOG.md`, and no `__pycache__` or symlinks. `docs/` and `evals/` stay
repo-only.

## Bump the version

Change the version in all four places in one commit:

1. `package.json` `"version"`
2. `metadata.version` in every `skills/*/SKILL.md`
3. the install pin in `README.md`
4. a new `## [version]` heading in `CHANGELOG.md`

One test fails if any of the four disagrees.

## Commit, tag and push

```sh
git add -A
git commit -m "release: v0.1.0"
git tag -a v0.1.0 -m "v0.1.0: generic front-end SDLC skills as an OMP plugin"
git push origin main
git push origin v0.1.0
```

Wait for CI to finish on both pushes:

```sh
gh run list -L 4 --json databaseId,headBranch,status
gh run watch <id> --exit-status
```

## Prove the tag installs

```sh
printf 'y\n' | omp plugin install 'git+https://github.com/ericjuta/omp-fe-sdlc.git#v0.1.0' --force
omp plugin doctor
omp -p --no-session "Use read on skill://fe-onboarding/SKILL.md and reply with only its name." < /dev/null
```

To leave your global plugin list unchanged afterwards:

```sh
omp plugin uninstall @ericjuta/omp-fe-sdlc
```
