# NN: release and changelog automation, document builds, lci main e0abca6

Linux only (Ubuntu 24.04 host). Dummy logins only; nothing was published outside the job. Written by `findings/nn_write.py`.

## 1. `npm publish` and `twine upload` in a job use the login of the user (`~/.npmrc`, `~/.pypirc`), also with --isolate: with a missing registry secret GitHub publishes nothing and fails, lci publishes the package for real and is green

- Key nn1. OS: linux. Label: bug.
- Duplicate check: `dd.py`, issue search, findings/issues-*.json: no match (related issues are named in the text).

Minimal workflow (fixture `nn-min-publish`; `registry.py` is a small server inside the job that stands for the public registry and writes each upload to `published.txt`):

```yaml
name: nn-min-publish
on: push
jobs:
  npm:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-node@v6
        with: {node-version: 24, registry-url: 'http://127.0.0.1:8471'}
      - run: python3 registry.py 8471 & sleep 1        # stands for registry.npmjs.org
      - run: cd pkg && npm publish --registry http://127.0.0.1:8471
        env: {NODE_AUTH_TOKEN: '${{ secrets.NN_NPM_TOKEN }}'}     # planted bug: the secret is not set
      - if: always()
        run: echo "DIFF::published=$(cat published.txt)"
  pypi:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {python-version: '3.13'}
      - run: python3 registry.py 8472 & sleep 1        # stands for upload.pypi.org
      - run: pip install -q twine==6.2.0 build==1.3.0 && python -m build --wheel -o dist py > /dev/null
      - run: twine upload --non-interactive -r nn dist/*      # planted bug: no login
      - if: always()
        run: echo "DIFF::published=$(cat published.txt)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51408503095: both jobs fail and nothing is published. npm says `ENEEDAUTH`, twine has no login.

**Actual (lci run, default mode and --isolate), with a dummy `~/.npmrc` (`//127.0.0.1:8471/:_authToken=...`) and `~/.pypirc` (section `[nn]`):** exit 0, no warning.

| Job | GitHub | lci |
|---|---|---|
| npm | failure, `published=` | success, `published=PUT /nn-min-publish` |
| pypi | failure, `published=` | success, `published=POST /legacy/` |

Without the two files in the home folder the npm job fails in lci with the same `ENEEDAUTH` as on GitHub.

**When it happens:** the user ran `npm login` once (or has `~/.pypirc`), which is usual for a person who releases packages, and the job that publishes runs locally: `on: push` with an "is this version new?" check, `--tag`, `--event release` or `--event workflow_dispatch`. Two results: a missing or misspelled secret is green, and a local test run releases a package. A version number on npm or PyPI cannot be used again.

**Design:** ADR 0087 and ADR 0139 give the steps the real HOME on purpose, and private installs need it. For git and gh, ADR 0189 already refuses the host credentials when the job has no permission. Registry logins have no such rule and no warning, and the README does not name them. #1098 is about settings in `~/.npmrc`, not about logins.

**Likely cause:** `internal/cli/gitwarn.go` is the place that names host state for git only. A warning (or a `token:` gap) for a `run:` step with `npm|pnpm|yarn publish`, `twine upload`, `uv publish`, `cargo publish`, `gem push`, `docker push` while the login comes from the host would show it before the package is out. (Only npm and twine are tested.)

**Repro** (the registry is on 127.0.0.1, the logins are dummies, HOME is private)

```sh
git clone -q -b fx/nn-min-publish https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nn-min-publish
mkdir ../h
echo '//127.0.0.1:8471/:_authToken=dummy' > ../h/.npmrc
printf '[distutils]\nindex-servers = nn\n[nn]\nrepository = http://127.0.0.1:8472/legacy/\nusername = __token__\npassword = dummy\n' > ../h/.pypirc
env -u NPM_CONFIG_USERCONFIG HOME="$(cd ../h && pwd)" lci run --json --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".


## 2. `github.event.repository.default_branch` is empty when the clone has no `origin/HEAD` (a repository made with `git init` and `git push`): the release job of the default branch is skipped, green, without a warning

- Key nn2. OS: linux. Label: bug.
- Duplicate check: `dd.py`, issue search, findings/issues-*.json: no match (related issues are named in the text).

Minimal workflow (fixture `nn-min-defbranch`; the output `ref` stands for `github.ref`, as the fixture branch is not `main`):

```yaml
name: nn-min-defbranch
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    outputs: {ref: refs/heads/main}
    steps:
      - run: echo "DIFF::default=${{ github.event.repository.default_branch }}"
  release:                                # usual form: if: github.ref == format(...)
    needs: test
    if: needs.test.outputs.ref == format('refs/heads/{0}', github.event.repository.default_branch)
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::release=1"; exit 1         # planted bug in the release job
  preview:                                # only for other branches
    needs: test
    if: needs.test.outputs.ref != format('refs/heads/{0}', github.event.repository.default_branch)
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::preview=1"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51409546694 (`failure`): `default=main`, `release` runs and fails, `preview` is skipped.

**Actual (lci run, default mode and --isolate, in a clone without `refs/remotes/origin/HEAD`):** exit 0, no warning. `default=` (empty), `release` is `skipped`, `preview` runs. The set of jobs is the opposite one.

The real form `if: github.ref == format('refs/heads/{0}', github.event.repository.default_branch)` gives the same result on the branch `main` of a new repository: `release` is skipped.

**When it happens:** only `git clone` writes `origin/HEAD`. `git init`, `git remote add origin` and `git push -u origin main` do not (checked with git 2.43; newer git versions may write it on `git fetch`, not tested), so a project that started on this machine has none. The usual "only on the default branch" condition of release, deploy and docs jobs then is false. The push payload always has this field on GitHub. A step with `git diff origin/${{ github.event.repository.default_branch }}` reads the same empty value.

**Likely cause:** `internal/git/git.go`, `DefaultBranch`: it returns "" when `git symbolic-ref refs/remotes/origin/HEAD` fails, and `internal/runner/event.go`, `basePayload`, writes this into the payload. ADR 0023 names the missing `origin/HEAD` for the trigger filters (result `unknown`, the workflow runs); for the payload no document names it and no output does. lci could take `origin/main` or `origin/master` when just one of them exists, and warn when a workflow reads the value and it is not known (`git remote set-head origin --auto` fixes the clone).

**Repro**

```sh
git clone -q -b fx/nn-min-defbranch https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nn-min-defbranch
git remote set-head origin --delete     # the state after git init + git push
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".


## 3. An SSH host alias in the origin URL (`git@github-work:owner/repo.git`) is taken for a GitHub Enterprise server: `github.server_url` is `https://github-work`, and a job with `if: github.server_url == 'https://github.com'` is skipped (false green)

- Key nn3. OS: linux. Label: bug.
- Duplicate check: `dd.py`, issue search, findings/issues-*.json: no match (related issues are named in the text).

Minimal workflow (fixture `nn-min-sshalias`):

```yaml
name: nn-min-sshalias
on: push
jobs:
  notes:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          echo "DIFF::link=${{ github.server_url }}/${{ github.repository }}/compare/v1...v2"
          echo "DIFF::api=$GITHUB_API_URL"
          echo "DIFF::origin=$(git remote get-url origin | sed 's/\.git$//')"
  release:                                          # not on the GitHub Enterprise mirror
    if: github.server_url == 'https://github.com'
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::release=1"; exit 1         # planted bug
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51410137357 (`failure`): `link=https://github.com/sankalphs/lci-difftest/compare/v1...v2`, `api=https://api.github.com`, the `release` job runs and fails.

**Actual (lci run, default mode and --isolate, with the origin `git@github-work:sankalphs/lci-difftest.git`):** exit 0, no warning.

| Value | GitHub | lci |
|---|---|---|
| `github.server_url` in the link | `https://github.com/...` | `https://github-work/...` |
| `GITHUB_API_URL` | `https://api.github.com` | `https://github-work/api/v3` |
| `git remote get-url origin` (--isolate) | `https://github.com/...` | `https://github-work/...` |
| job `release` | failure | **skipped** |

**When it happens:** a `Host github-work` block with `HostName github.com` in `~/.ssh/config` is the usual way to use two GitHub accounts or a deploy key on one machine. Changelog and release tools write the wrong links, and each API call of a step goes to a host that does not exist.

URL forms that are correct: `git@github.com:o/r.git`, `ssh://git@ssh.github.com:443/o/r.git`, `org-123@github.com:o/r.git`, `https://user@github.com/o/r.git`, `git://github.com/o/r.git`, a trailing slash, and `gh:o/r` with a `url.<base>.insteadOf` rule. `https://www.github.com/o/r` also gives `https://www.github.com` and `https://www.github.com/api/v3`; `git@github.com:/o/r` gives an empty `github.repository`.

**Likely cause:** `internal/git/git.go`: the host of the origin URL goes unchanged into `Info.Host`, and `ServerURLs` treats each host other than github.com as an Enterprise server. For an SSH URL the name can be an alias: `ssh -G github-work` prints `hostname github.com` without a connection. A host name without a dot is also a sign.

**Repro**

```sh
git clone -q -b fx/nn-min-sshalias https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nn-min-sshalias
git remote set-url origin git@github-work:sankalphs/lci-difftest.git
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".


## 4. The history and identity warnings know only plain git commands: setuptools-scm and git-cliff after a shallow checkout give another version and changelog, and `changeset tag` / `npm version` without a git identity make a tag that GitHub does not make, all without a warning

- Key nn4. OS: linux. Label: bug.
- Duplicate check: `dd.py`, issue search, findings/issues-*.json: no match (related issues are named in the text).

Minimal workflow (fixture `nn-min-toolwarn`, 4 commits, no tag):

```yaml
name: nn-min-toolwarn
on: push
jobs:
  changelog:                      # planted bug: no fetch-depth: 0
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: npx --yes git-cliff@2.10.1 -o NOTES.md
      - run: echo "DIFF::notes=$(grep '^- ' NOTES.md | paste -sd,)"
  version:                        # planted bug: no fetch-depth: 0
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {python-version: '3.13'}
      - run: pip install -q setuptools-scm==9.2.2
      - run: echo "DIFF::version=$(python -m setuptools_scm)"
  tag:                            # planted bug: no git identity
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: npm install --no-audit --no-fund
      - run: npx changeset tag
      - run: echo "DIFF::tags=$(git tag -l 'v*')"      # git push --follow-tags
  bump:                           # planted bug: no git identity
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: npm version minor
      - run: echo "DIFF::subject=$(git log -1 --format=%s)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51407847061. **Actual (lci run):** exit 0, `warnings` is empty.

| Job | GitHub | lci, default mode | lci --isolate |
|---|---|---|---|
| changelog | success, `notes=- Workflow` | success, `notes=- First,- Second,- Third,- Workflow` | as GitHub |
| version | success, `0.1.dev1+g1c3133ec8` | success, `0.1.dev4+g1c3133ec8` | as GitHub |
| tag | success, `tags=` (no tag) | success, **`tags=v1.4.0`** | success, **`tags=v1.4.0`** |
| bump | failure (no identity) | **success** | **success** |

The jobs `changelog`, `version` and `tag` are green on both sides, so only the released version, the notes or the missing tag show the problem. `changeset tag` exits 0 on GitHub although no tag was made.

**When it happens:** release tools call git themselves. The README says that `result.warnings` names a job that reads the history after a shallow checkout or runs `git commit` with no identity. This is true for the text `git describe` in `run:` (checked: with it in the same step the warning comes), not for tools. Also seen: `changeset status --since`, lerna, standard-version, release-it, semantic-release, `mvn release:prepare` (fails on GitHub with no identity, https://github.com/sankalphs/lci-difftest/actions/runs/51410612832, and commits and tags in lci), conventional-recommended-bump (`patch` on GitHub at depth 1, `minor` in lci).

**Likely cause:** `internal/cli/gitwarn.go`: `historyRe` and `commitRe` match git commands in the text of the step. The names of the common tools could be added (`setuptools_scm`, `hatch version`, `git-cliff`, `semantic-release`, `changeset status|version|tag`, `lerna version|changed`, `standard-version`, `release-it`, `cz bump`, `npm version`, `mvn release:prepare`). The full history and the host identity themselves are design (ADR 0040, ADR 0139); this is only about the warning.

**Repro**

```sh
git clone -q -b fx/nn-min-toolwarn https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nn-min-toolwarn
lci run --json --no-cache            # and with --isolate
```

lci makes the tag `v1.4.0` and one commit in the clone in the default mode (#1074).

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".


## 5. (low) The leg cache does not see a new tag when the step reads tags through a tool (setuptools-scm, `go build`, `git for-each-ref`): after `git tag v9.0.0` the version job is reused with the old version, and `lci status` says ready

- Key nn5. OS: linux. Label: bug.
- Duplicate check: `dd.py`, issue search, findings/issues-*.json: no match (related issues are named in the text).

Workflow: the job `version` of the fixture `nn-min-localtag` (`fetch-depth: 0`, `python -m setuptools_scm`).

**Expected:** a tool with `fetch-depth: 0` reads the tags of each run: GitHub gives `0.1.dev3+gd01d12ad5` for the fixture commit, which has no version tag (https://github.com/sankalphs/lci-difftest/actions/runs/51408057039). The same commit with a tag has another version, so the pass before the tag says nothing about the run after it.

**Actual (default cache):**

| Run | Result |
|---|---|
| `lci run` | success, `version=0.1.dev5+g...` |
| `git tag v9.0.0 && lci run` | `success:cached`, the job does not run; `lci status`: `passed locally`, `post ready` |
| `lci run --no-cache` | success, `version=9.0.0` |

The same with `go build` (`v1.2.1-0.2026...` against `v1.3.0`, the Go 1.24 build stamp) and `git for-each-ref refs/tags` (`v1.2.0` against `v1.2.0,v1.3.0`).

**Documented:** ADR 0037 ("Consequences") names this limit for a script file. It is worth a report because version tools are the normal way to read tags in a release job, and tagging the tested commit is the normal order of work.

**Likely cause:** `internal/runner/cache.go`: `tagsRE` looks for `git ... describe|tag` in the text of the `run:` steps, and only then `legCacheKeys` adds the tag hash. A checkout with `fetch-depth: 0` or `fetch-tags: true` is a better sign that the job reads tags. #187 was the same kind of gap for the push range.

**Repro**

```sh
git clone -q -b fx/nn-min-localtag https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/nn-min-localtag
sed -i '/^  gate:/,$d' .github/workflows/w.yml && git commit -qam 'version only'
lci run --json; git tag v9.0.0; lci run --json; lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 not checked.


## 6. (enhancement) `--event pull_request` gives an empty `github.event.pull_request.base.sha` (and `title`, `commits`) without a message: `git diff --quiet $BASE HEAD -- pkg` compares nothing, and the tests of the changed package do not run (false green)

- Key nn6. OS: linux. Label: enhancement.
- Duplicate check: `dd.py`, issue search, findings/issues-*.json: no match (related issues are named in the text).

Minimal workflow (fixture `nn-min-prbase`):

```yaml
name: nn-min-prbase
on: [push, pull_request]
jobs:
  changed:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: 0}
      - run: echo "DIFF::base=${{ github.event.pull_request.base.sha }}"
      - name: test the package when it changed
        env: {BASE: '${{ github.event.pull_request.base.sha }}'}
        run: |
          if ! git diff --quiet $BASE HEAD -- pkg; then
            echo "DIFF::tests=ran"; grep -q 1 pkg/a.txt         # planted bug: a.txt has no 1
          fi
```

**Expected (GitHub):** in a pull request `base.sha` is always a commit. Older run of this repository with the same expression in a `run:` line: https://github.com/sankalphs/lci-difftest/actions/runs/48016017162 (`cd76c15280d90c43883ee8beac244067de35a67b...11d887d7...`). Then the diff is not empty, `tests=ran`, and the planted bug fails the job. This fixture itself ran on GitHub only for the push event (https://github.com/sankalphs/lci-difftest/actions/runs/51409564796, where `base` is empty on both sides), as no pull request was opened for this report.

**Actual (`lci run --event pull_request`, default mode and --isolate):** exit 0, `base=`, no `tests` marker, no warning. The command becomes `git diff --quiet HEAD -- pkg`, which compares the clean work tree with HEAD.

Other results of the missing fields: `commitlint --from ${{ github.event.pull_request.base.sha }} --to ${{ github.event.pull_request.head.sha }}` checks the whole history (false red with one old bad commit), and a check of the title gets an empty string.

**Design:** ADR 0032 lists the fields of the synthetic payload, and `base.sha` is not one of them. lci knows the value: the trigger filter already compares with `origin/<default branch>`. For the fields that lci cannot know (`title`, `number`, `commits`), a warning that names the expression, as for a missing secret, would show the gap.

**Likely cause:** `internal/runner/event.go`, `basePayload`, case `EventPullRequest`: `base` has only `ref`.

**Repro**

```sh
git clone -q -b fx/nn-min-prbase https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache --event pull_request
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 not checked.


## Comment for an existing issue

- #976: `findings/nn_c976.md`.

## Fixtures

| Fixture | Content | GitHub run | lci --isolate | lci default |
|---|---|---|---|---|
| nn-event | push payload, `GITHUB_*`, git state at depth 1/2/5/0 | https://github.com/sankalphs/lci-difftest/actions/runs/51406097228 | match (remote URL and extraheader: known, ADR 0189) | design only (full history) |
| nn-semrel | semantic-release dry run, env-ci, ci-info, is-ci | https://github.com/sankalphs/lci-difftest/actions/runs/51407021245 | match but "against origin": the proxy of this container logs in to github.com, environment | passes at depth 1 (nn4) |
| nn-changesets | changesets version/status/tag, commitlint | https://github.com/sankalphs/lci-difftest/actions/runs/51406435787 | `changeset tag` (nn4) | nn4, #1074 |
| nn-pyver | setuptools-scm, hatch-vcs, dunamai, versioningit, commitizen, bump-my-version, towncrier, gitlint, reuse, SBOM | https://github.com/sankalphs/lci-difftest/actions/runs/51407877612 | match (first version of the workflow in iso2); file order of bump-my-version is random | tags of other legs (#1074) |
| nn-gorel | goreleaser snapshot, ldflags, Go build stamp | https://github.com/sankalphs/lci-difftest/actions/runs/51408804760 | match with the first version (run 51407173938); the republished one has only `|| true` more and was not run again in lci | tag from full history |
| nn-docs | pandoc HTML/DOCX/EPUB, typst, sphinx HTML/man, asciidoctor man page, codespell, link check, problem matcher | https://github.com/sankalphs/lci-difftest/actions/runs/51406807688 | match, annotations 9 of 9 (shared run); EPUB id and typst date are random | design only |
| nn-flow | version, matrix, checksums, draft, called workflow, environment | https://github.com/sankalphs/lci-difftest/actions/runs/51407040219 | match | `checksums` sees files of the build job (ADR 0030) |
| nn-flowrc | the same for a pre-release | https://github.com/sankalphs/lci-difftest/actions/runs/51407057521 | match | as nn-flow |
| nn-conv | standard-version, release-it, lerna, conventional-changelog, auto-changelog, verdaccio | https://github.com/sankalphs/lci-difftest/actions/runs/51409227552 | match; the auto-changelog hash holds the SHA of a commit made in the job | other bump at depth 1 (nn4) |
| nn-cargo | cargo package/publish --dry-run, set-version, build.rs with git describe | https://github.com/sankalphs/lci-difftest/actions/runs/51409242895 | match | match |
| nn-pyrel | python-semantic-release, scriv, check-manifest, twine check | https://github.com/sankalphs/lci-difftest/actions/runs/51410597678 | match | checkout of the second leg fails after the release commit of the first (#1074) |
| nn-java | git-commit-id plugin, versions:set, deploy to a folder, release:prepare, enforcer | https://github.com/sankalphs/lci-difftest/actions/runs/51410612832 | `release:prepare` commits with the user identity (nn4) | same |
| nn-min-publish | nn1 | https://github.com/sankalphs/lci-difftest/actions/runs/51408503095 | nn1 | nn1 |
| nn-min-defbranch | nn2 | https://github.com/sankalphs/lci-difftest/actions/runs/51409546694 | nn2 (match with origin/HEAD not run) | nn2 |
| nn-min-sshalias | nn3 | https://github.com/sankalphs/lci-difftest/actions/runs/51410137357 | nn3 | nn3 |
| nn-min-toolwarn | nn4 | https://github.com/sankalphs/lci-difftest/actions/runs/51407847061 | nn4 (tag, bump) | nn4 |
| nn-min-localtag | nn5, comment on #976 | https://github.com/sankalphs/lci-difftest/actions/runs/51408057039 | match with equal tags | match with equal tags |
| nn-min-prbase | nn6 | https://github.com/sankalphs/lci-difftest/actions/runs/51409564796 (push only) | nn6 | nn6 |

Red GitHub runs are planted bugs, except where the text says so.

## Ruled out

- By hand with `--isolate`: `--event release --tag`, `--event schedule`, `--event workflow_dispatch --tag`, a push of a `[skip ci]` commit (also detached and with `--tag`), an annotated tag with `[skip ci]` in its message. Values looked right; there was no GitHub run to compare.
- By hand: dirty tree, branch ahead of its remote, worktree, detached HEAD give the expected setuptools-scm version.
- `contains(github.event.commits.*.message, ...)`, `github.event.compare`, `head_commit.message`: match (nn-flow).

## Not verified

- LaTeX: ctan.org and the tectonic bundle hosts are refused (403). NuGet, versioneer, cargo-release: not tried.
- `environment:` with an approval, a deleted remote branch, `workflow_dispatch` with given inputs, `--tag` runs against GitHub (tag pushes are refused).
- `pull_request` on GitHub for these fixtures (no pull requests allowed): nn6 uses an older run.
- nn5 and nn6 with 5b2d0a9.

Tools: `findings/nn_pub.py` (fixture with a history), `nn_local.py`, `nn_cmp.py`, `nn_hist/*.sh`. The branches `fx/nn-event-base`, `fx/nn-changesets-base`, `fx/nn-pyver-base` and `fx/nn-min-prbase-base` belong to their fixtures. nn-flow and nn-flowrc made the GitHub environments `nn-release` and `nn-staging`.

## Filing (orchestrator)
- nn1-nn6 are #1144-#1149, comment on #976. All repeated on e0abca6 and 5b2d0a9 (nn5 and nn6 too: not main only). For nn4 use a new clone for `--isolate`: the default run leaves a commit and tags. nn5: `post` is ready only when the commit is on GitHub.
