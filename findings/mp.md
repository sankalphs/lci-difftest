# MP: repositories that develop actions and test them with `uses: ./`

lci main e0abca6 against GitHub `ubuntu-latest`, Linux only, also 5b2d0a9. 2026-12-24, 03:12 to 03:55 UTC. Fixtures `fixtures/mp-*`, issue texts `findings/issues-mp.json`, comment `findings/mp_c1048.md`, generators `findings/mp_gen/`, driver `findings/mp_tool.py`.

## mp1: Post step of a composite (or docker) action: GitHub reads its action.yml again and fails the job when a step removed or broke it (`git checkout --orphan gh-pages && git rm -rf .`); lci runs the post and is green (false green)

Fixture `mp-min-comppost`.

A docs or release job sets up its tools with a local composite action and then switches the work tree to another branch:

```yaml
# .github/actions/setup/action.yml
runs:
  using: composite
  steps:
    - uses: actions/setup-node@v5
      with: { node-version: 24, package-manager-cache: false }
```

```yaml
on: push
jobs:
  setup:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: ./.github/actions/setup
      - run: |
          git checkout -q --orphan gh-pages
          git rm -rfq .
          echo "<h1>docs</h1>" > index.html
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51499960337. All steps pass, then `Post Run ./.github/actions/setup` fails the job: `Can't find 'action.yml', 'action.yaml' or 'Dockerfile' under '.../.github/actions/setup'. Did you forget to run actions/checkout before running your local action?` The same for

- `cache`: a composite with `actions/cache` inside,
- `outer`: a composite that only calls another local composite with one `run:` step, so there is no post script at all,
- `skipped`: the inner `actions/setup-node` has `if: false`,
- `broken`: a later step leaves an `action.yml` that is not valid YAML (`runs: [`).

**Actual (lci):** these five jobs are `success`, no gap, no warning. The controls match GitHub: `runonly` (only `run:` steps) and `upload` (`actions/upload-artifact`) get no post step and pass, `kept` (nothing removed) passes, `node` (JavaScript action with a post) and `nested` (a composite with that action) fail in both.

A docker action with `post-entrypoint` has the same difference (fixture `mp-docker`, job `gone`, https://github.com/sankalphs/lci-difftest/actions/runs/51500626011): after `mv base base2` GitHub fails `Post Run ./base`, lci (`--isolate`) runs the post script and passes.

**Design:** #510 made lci read action.yml again for the post of a local node action. This is the rest of it.

**Likely cause:** `internal/runner/action.go`: `reloadPost` returns at once for docker posts and for posts of shims, and `runGroupPost` does not read the action file of the composite itself. A composite whose inner actions registered no post gets no post step, so there is no place for the check.

**Repro**

```sh
git clone -q -b fx/mp-min-comppost --single-branch https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mp-min-comppost
lci run --json --no-cache --isolate                       # setup, cache, outer, skipped, broken: success
lci run --json --no-cache --job ci.yml/broken             # default mode: success; edits .github/actions/setup/action.yml in this clone
```

**Versions:** lci main e0abca6 and 5b2d0a9, Linux (Ubuntu 24.04). Same with `--isolate` (all jobs) and in default mode (job `broken`).

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.

## mp2: Post step of a composite action: after one inner post fails, lci gives the next inner posts the failed status (`failure()` runs, `success()` is skipped, `job.status` is `failure`); on GitHub they still see success

Fixture `mp-min-postcond`.

`comp` calls three actions that differ only in `post-if`, then one whose post fails (posts run last first):

```yaml
# comp/action.yml
runs:
  using: composite
  steps:
    - uses: ./onfail      # post-if: failure()
    - uses: ./onok        # post-if: success()
    - uses: ./status      # post-if: job.status == 'failure'
    - uses: ./plain       # post-if: always(); its post exits 1
      with: { fail: post.js }
```

```yaml
on: push
jobs:
  incomp:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: ./comp
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51499968167. After the failed post of `plain`, only the post of `onok` runs, and it reads `job.status` = `success`. The job fails when the whole post step is done.

**Actual (lci):** the posts of `status` and `onfail` run, the post of `onok` does not. The job fails too. So a cache or upload action with `post-if: success()` does not save, and a clean-up or notify action with `post-if: failure()` runs, other than on GitHub.

Controls that match: the same four actions as job steps (job `injob`: `status` and `onfail` run in both), and a second composite whose post runs after the failed one (job `two`: `c1` sees `failure` in both).

**Likely cause:** `internal/runner/action.go:runStage` takes `lr.status()` for each post. In `runGroupPost` the failed inner post has already set the leg to failed; on GitHub the inner posts are steps of one post step, and the job status changes when that step ends.

**Repro**

```sh
git clone -q -b fx/mp-min-postcond --single-branch https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mp-min-postcond
lci run --json --no-cache                                 # also with --isolate
grep -rhE 'DIFF::comp-.*post.js=ran' .git/lci/runs/       # lci: plain, status, onfail; GitHub: plain, onok
```

**Versions:** lci main e0abca6 and 5b2d0a9 (there `status` and `onfail` run too), Linux (Ubuntu 24.04), default mode and `--isolate`.

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.

## mp3: A local action that an earlier step generates with an action.yml that GitHub cannot load (YAML error, unknown key, `secrets` in it) is skipped as `unsupported:local-action-missing` and the job is green (false green)

Fixture `mp-min-genbad`.

```yaml
on: push
jobs:
  badyaml:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: mkdir -p act && cp tpl/badyaml.yml act/action.yml      # stands for a generator
      - uses: ./act
```

`tpl/badyaml.yml` starts with `name: gen: x`. Repositories that build their action.yml from a template, or test a scaffolding tool, have this form.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51500725999. `./act` fails with `Failed to load .../act/action.yml` in the jobs `badyaml`, `unknownkey` (`main:` next to `using: composite`) and `badexpr` (`${{ secrets.T }}` in a `run:` of the action).

**Actual (lci):** the step is skipped with the gap `unsupported:local-action-missing`, exit 0 for these jobs, `success`. The file is there; it is broken. The controls match: `good` runs, `noshell` (no `shell:` on the `run:` step) fails.

**Design:** ADR 0027 makes a missing file a gap, but this file is there when the step runs. When it is there at plan time already, lci fails the step as GitHub does. So in default mode the second run in the same clone is red: the first one left `act/action.yml` in the work tree.

**Likely cause:** `internal/runner/step.go:appearedAction` returns the old plan step when `ReadLocalActionOn` gives an error. Its reason is still "missing", `localActionMissing` says no, so the step falls through to `notRun`.

**Repro**

```sh
git clone -q -b fx/mp-min-genbad --single-branch https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mp-min-genbad
lci run --json --no-cache --job ci.yml/badyaml,ci.yml/unknownkey,ci.yml/badexpr --isolate     # success, gap
lci run --json --no-cache --job ci.yml/badyaml,ci.yml/unknownkey,ci.yml/badexpr               # the same (in a clone where act/ does not exist yet)
```

**Versions:** lci main e0abca6 and 5b2d0a9, Linux (Ubuntu 24.04), default mode and `--isolate`, each in a fresh clone.

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.

## mp4: A repository that calls its own action or reusable workflow by its own branch (`uses: owner/repo/path@<this branch>`, `remote_actions: true`): lci tests the old commit of the server, GitHub the pushed one: a breaking commit is green (false green)

Fixture `mp-min-selfref`.

```yaml
# .lci.yml: remote_actions: true
on: push
jobs:
  action:
    runs-on: ubuntu-latest
    steps:
      - uses: sankalphs/lci-difftest/.github/actions/greet@fx/mp-min-selfref          # own repository, own branch
  call:
    uses: sankalphs/lci-difftest/.github/workflows/lib.yml@fx/mp-min-selfref
```

Repositories with shared actions often test them in this form (`@main` in the workflows of `main`).

**Expected (GitHub):** the push moves the branch first, so the run uses the new commit.

- good state: https://github.com/sankalphs/lci-difftest/actions/runs/51500737351, success
- commit that renames the input `who` of the action and empties the default of the called workflow: https://github.com/sankalphs/lci-difftest/actions/runs/51500995204, both jobs fail
- back to the good state: https://github.com/sankalphs/lci-difftest/actions/runs/51501157235, success

**Actual (lci):** with the breaking commit local and not pushed, `lci run` is `ok: true`, exit 0, `gaps` and `warnings` empty, also with `--isolate`. The other way round too: with the broken commit on the server and the fix local, both jobs fail (false red). So the check before the push always tests the commit before this one.

**Design:** ADR 0093 resolves the ref with `git ls-remote`, which is right for every other repository and branch. When the ref names the repository of the run and the branch that the run is for, the commit of the run is what GitHub will use after the push. A warning in that case would already help.

**Likely cause:** `internal/remote` does not compare owner/repo and the ref with the repository and `github.ref` of the run.

**Repro**

```sh
git clone -q -b fx/mp-min-selfref --single-branch https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mp-min-selfref
sed -i 's/{ who: {/{ name: {/' .github/actions/greet/action.yml
sed -i "s/default: world/default: ''/" .github/workflows/lib.yml
git -c user.name=t -c user.email=t@example.invalid commit -qam "rename the input"
lci run --json --no-cache                                 # exit 0, both jobs success; also with --isolate
```

**Versions:** lci main e0abca6 and 5b2d0a9, Linux (Ubuntu 24.04), default mode and `--isolate`.

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.

## mp5: A local action whose `runs.main` is git-ignored (`dist/` built but not committed) passes in default mode without a warning; GitHub fails with "File not found: dist/index.js" (false green; #374 covers only an ignored action.yml)

Fixture `mp-min-ignoreddist`.

The classic mistake in a repository with a JavaScript action: `dist/` is in `.gitignore` (or in the global one), the developer has built it, the commit does not have it.

```yaml
# action.yml: runs: { using: node24, main: dist/index.js }      .gitignore: dist/ and node_modules/
on: push
jobs:
  bundle:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: ./
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51500731890. `bundle` fails with `File not found: '.../dist/index.js'`; `nobundle` (`require` of a package that is only in the ignored `node_modules`) and `composite` (a `run:` step of the action starts an ignored script) fail too.

**Actual (lci):** default mode: all three jobs `success`, exit 0, no gap, no warning. `--isolate` fails all three as GitHub does.

**Design:** jobs share the work tree by default (README, ADR 0030), so a `run:` step can read ignored files. But the action file itself is an exception since #374 (ADR 0141): an ignored action.yml fails "also in the shared workspace", because no commit has it. `runs.main`, `runs.pre` and `runs.post` are loaded by the runner in the same way, and their paths are known before the step starts. The two other jobs show the wider case; they need no more than `--isolate`.

**Likely cause:** `internal/runner/step.go:ignoredAction` checks only `action.yml`, `action.yaml` and `Dockerfile`.

**Repro**

```sh
git clone -q -b fx/mp-min-ignoreddist --single-branch https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/mp-min-ignoreddist
npm run --silent build                                    # makes the ignored dist/index.js
git status --short                                        # empty
lci run --json --no-cache --job ci.yml/bundle             # success
lci run --json --no-cache --job ci.yml/bundle --isolate   # failure, as on GitHub
```

**Versions:** lci main e0abca6 and 5b2d0a9, Linux (Ubuntu 24.04), default mode only.

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.

## All fixtures

| Fixture | GitHub run | Content | Result |
|---|---|---|---|
| mp-jsnew | https://github.com/sankalphs/lci-difftest/actions/runs/51499077548 | JavaScript action, @actions/core 3, ESM bundle, node24: inputs, outputs, setFailed, exit codes, unflushed output, env | match (host env, key order of toJSON: ADR 0032, 0117) |
| mp-jsold | https://github.com/sankalphs/lci-difftest/actions/runs/51499084678 | the same with @actions/core 1.10.1, CJS, `using: node16` | match, as above |
| mp-mods | https://github.com/sankalphs/lci-difftest/actions/runs/51502310039 | 30 bundle layouts: CJS in a `type: module` package, chunks, worker, assets, committed node_modules, `main` without extension, as folder, absolute, TypeScript, with space, BOM, CRLF; SIGKILL, exit 300, top-level await that never ends | match in both modes |
| mp-post2 | https://github.com/sankalphs/lci-difftest/actions/runs/51499674601 | state, post order, post-if (also from a matrix), action moved, renamed, orphan branch, in job and composite | mp1, mp2; else match with --isolate |
| mp-comp | https://github.com/sankalphs/lci-difftest/actions/runs/51499466384 | composite: inputs, action_path, shells, nested actions, failing steps | comment on #1048; composite step without shell (ADR 0043) |
| mp-comp2 | https://github.com/sankalphs/lci-difftest/actions/runs/51499682179 | composite: contexts, defaults, outputs of failed steps, working-directory | match; `github.action_status` in outputs is known (#988) |
| mp-meta3 | https://github.com/sankalphs/lci-difftest/actions/runs/51499953638 | about 100 forms of action.yml: node12 to node26, links, yml and yaml, odd names and values, huge input, generated and changed files | mp3; `.//` is known (#1112) |
| mp-tk | https://github.com/sankalphs/lci-difftest/actions/runs/51500420003 | toolkit cache, artifact, glob, exec, io, tool-cache, new and old major | match; shared tool cache (ADR 0144) |
| mp-docker | https://github.com/sankalphs/lci-difftest/actions/runs/51500626011 | Dockerfile actions: args, entrypoint, post, env, .dockerignore, user, multi-stage, broken builds, in a composite | mp1 (job `gone`); known: #1006 (a second build removes the first image), warning text for a Dockerfile without action.yml (#99) |
| mp-gh | https://github.com/sankalphs/lci-difftest/actions/runs/51501468914 | @actions/github 2 majors: context, `github.token` as default, read-only API, matcher, job summary | no token and no `sender` in lci, as this host has no login; problem matcher and summary match |
| mp-template | https://github.com/sankalphs/lci-difftest/actions/runs/51501482025 and https://github.com/sankalphs/lci-difftest/actions/runs/51501481888 | like actions/typescript-action: check-dist with a stale dist, unit tests on node 22 and 24, failing-input test, matrix | match with --isolate. Default mode: the check-dist job rebuilds the tracked dist and `Test (20)` then passes (README, one work tree); the run is red all the same |
| mp-misc2 | https://github.com/sankalphs/lci-difftest/actions/runs/51502082402 | odd input names and YAML values, INPUT_ from env, signals at a step timeout, posts of a failing composite, checkout in `path:`, second checkout | match, except one race, see below |
| mp-dev | https://github.com/sankalphs/lci-difftest/actions/runs/51502858091 | overridden GITHUB_ variables, unit test with `env -i`, moving v1 tags, upgrade test with `ref:`, docs check | no new difference (`checkout` with `ref:` is a gap, GITHUB_ACTOR is empty, `paths` on a branch without a base) |
| mp-dirty | (local only) | 12 uncommitted edits of an action (dist, chmod, link, rename, binary, CRLF) with --isolate, against the same edits committed | equal |
| mp-min-comppost | https://github.com/sankalphs/lci-difftest/actions/runs/51499960337 | minimal | mp1 |
| mp-min-postcond | https://github.com/sankalphs/lci-difftest/actions/runs/51499968167 | minimal | mp2 |
| mp-min-genbad | https://github.com/sankalphs/lci-difftest/actions/runs/51500725999 | minimal | mp3 |
| mp-min-selfref | https://github.com/sankalphs/lci-difftest/actions/runs/51500737351 good, https://github.com/sankalphs/lci-difftest/actions/runs/51500995204 broken, https://github.com/sankalphs/lci-difftest/actions/runs/51501157235 good | minimal, three pushes | mp4 |
| mp-min-ignoreddist | https://github.com/sankalphs/lci-difftest/actions/runs/51500731890 | minimal | mp5 |
| mp-min-paths | https://github.com/sankalphs/lci-difftest/actions/runs/51502316048 | `.//a//b`, `a/`, `a/../b`, `../x` in job and composite | comment on #1048; `.//` known (#1112) |
| mp-min-toolcache | https://github.com/sankalphs/lci-difftest/actions/runs/51502321363 | setup action that installs into RUNNER_TOOL_CACHE | known design (ADR 0144), see below |

## Other modes

- Second run with the leg cache, default and `--isolate`: an edit of only action.yml, only `dist/index.js`, the dist of a nested action, a file that the action reads, its mode bits, an ignored file, each first uncommitted; then a commit. Every edit gave a new run, no old pass was used. Without an edit the leg was cached.
- Task cache: read in the source only. A job with a local action never uses it (`taskcache.go:taskOff`).
- The wide fixtures ran with `--isolate`; mp-mods, mp-template, mp-gh, mp-comp2, mp-post2, mp-meta3, mp-jsnew and mp-dev also in default mode. Default mode adds only effects of the one work tree. mp-jsold, mp-tk, mp-docker and mp-misc2 did not run in default mode.

## Looked at, not reported

- Tool cache: an action whose install path is broken stays green from the second run on, as `RUNNER_TOOL_CACHE` is kept (default, `--isolate`, `--hosted`; on GitHub not run with the broken install). ADR 0144 lists this as a known difference.
- Composite step with `timeout-minutes`: GitHub ran a very short inner `if: always()` step after the limit (mp-misc2, job `t3`, one run), lci started it and stopped it at once. Older findings (pe, mb) saw no such run on GitHub, so this looks like a race with the signal. Not repeated.
- `process.exit(0)` after 3000 lines: GitHub lost the last rows in one run of mp-jsnew, lci had all. Race in the action.
- An `action.yml` left by a default mode run changes the next run in the same clone. This first gave a wrong "main only" for mp3; fresh clones of both versions show the same result.

## Not verified

- mp1: the docker form only with `--isolate`. mp4: only a branch, not a tag that the push moves. The likely causes come from reading the source, no fix was tried.
- `--hosted` only for mp4, mp5 and the tool cache.
- `pull_request` events, Windows, macOS; real ncc and rollup bundles (all bundles are from esbuild, chunks by hand).

## Rule slips and leftovers

- `lci run --hosted` with mp-min-toolcache wrote `/opt/hostedtoolcache/mp-mytool` (5 small entries, 03:41 UTC), outside my folder. Not removed, as writes to /opt are forbidden. To remove: the folder `mp-mytool` there, nothing else uses it.
- My folder was over 1 GB twice (1.2 GB and 1.5 GB) for some minutes.
- A few waits of up to 80 s in the foreground shell.
- Obsolete branches on GitHub: `fx/mp-post`, `fx/mp-meta`, `fx/mp-meta2`, `fx/mp-misc`. `fx/mp-comp` and `fx/mp-min-genbad` must stay (the second is checked out by `mp-dev`).

## Filing (orchestrator)
- #1307-#1311 (mp1 #1307, mp2 #1308, mp3 #1309, mp4 #1310, mp5 #1311). Comment #1048. All repros and mp-docker job gone repeated on e0abca6 and 5b2d0a9 from fresh clones.
