# NV: model-based fuzz of a developer session (Linux)

lci main e0abca6, Ubuntu 24.04, git 2.43.0. Compared with 5b2d0a9 where a finding says so.

Driver: `findings/nv_fuzz.py` (seeded random sessions: edit, new, rm, mv, chmod, commit, amend, revert, branch, tag, worktree, config, secret, run, `--failed`, `--rerun`, `--workflow-run`, status, plan, watch, two runs at once). After each lci run the oracle makes a new clone with a new HOME and state and runs `--isolate --no-cache`; the driver compares job states and `DIFF::` lines, `lci status` ready against the oracle, the plan against the run, `actions/cache` hits against a model of the scopes, and `workflow_run` fields against the recorded run. A difference is reduced to a short step list. `findings/nv_npm.py` is the same driver on an npm workspace repository with `reuse:` (no network).

```sh
NV_ROOT=<empty folder> LCI=<lci> python3 findings/nv_fuzz.py fuzz <first seed> <seconds> [steps]   # as a normal user
python3 findings/nv_fuzz.py replay <mode> <n> '<json steps>'
NV_PLANT=sparse python3 findings/nv_fuzz.py fuzz 5000 60     # sanity check: finds #1174
```

## Numbers

| lane (seeds) | sequences | plays with reductions | steps | lci commands | comparisons | jobs compared | status-ready checks | watch runs | differences |
|---|---|---|---|---|---|---|---|---|---|
| nv_fuzz 15000-15174 | 175 | 193 | 2525 | 1750 | 751 | 9936 | 151 | 119 | 2, both errors of the oracle |
| nv_fuzz 16000-16188 | 189 | 206 | 2724 | 1785 | 758 | 10083 | 162 | 136 | nv5, 1 error of the oracle |
| nv_fuzz 20000-20064 | 65 | 77 | 947 | 700 | 295 | 3831 | 56 | 37 | 1 error of the oracle |
| nv_npm 1001-1185 | 185 | 185 | 2220 | 1564 | 785 | 1653 | 234 | - | 0 |
| sum | 614 | 661 | 8416 | 5799 | 2589 | 25503 | 603 | 292 | |

Earlier lanes that I stopped to fix the driver have no final count: at least 170 more sequences and 1290 commands by their progress lines (seeds 1-14, 1030-1050, 2030-2050, 3000-3025, 6000-6028, npm 1-50). They gave #912 and false alarms of the driver. nv1 to nv4 came from hand-made sequences and the config sweep around the driver, not from the random part. The runs took more than the 2 seconds of the plan on the busy machine (about 8 to 11 seconds per sequence). Sanity check: `NV_PLANT=sparse` finds #1174 at the start and again with the final driver. The errors of the oracle are fixed in the committed driver; the lanes above ran with the versions before.


## nv1. A leg that fails with `--no-cache`, `--strict` or `--hosted` keeps its older cached pass: `lci run --failed` then reports `success:cached` without running it, and the next `lci run` makes `lci status` "ready" (false green)

Minimal workflow (fixture `nv-min-failedcached`), a test with a date in it (an expired token or certificate):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: test "$(date +%s)" -lt "$(cat expires)"
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: test -s expires
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51439664469: `test` fails, `lint` passes. By GitHub's documentation, "Re-run failed jobs" runs a failed job again; it does not report an older pass (not measured here: the harness has no rerun).

**Actual (lci):** one commit, clean tree, the date is passed between run 1 and run 2:

| command | exit | `test` |
|---|---|---|
| `lci run` | 0 | success (stored in the leg cache) |
| `lci run --no-cache` | 1 | failure, as on GitHub; `lci status`: `guard.run_failed` |
| `lci run --failed` | **0** | **`success:cached`: the failed job did not run** |
| `lci run` | **0** | **`success:cached`; `lci status`: `post ready`** |

A failed `lci run --no-cache --job test` in the second place is forgotten too: `lci status` then says `newest run ... was narrowed with --job or --workflow and failed` and still `post ready` (the newest full run counts, `internal/cli/github.go`).

The same with `--isolate`, and with `--strict` or `--hosted` in place of `--no-cache` in the second run. `warnings` does not name it.

With `task_cache:` for the job the failure is hidden in later commits too: after the failed run, a commit that changes only `README` gives `test` `success:cached` ("task cache: hit: reused the pass of run ...") and exit 0.

ADR 0037 says that the time, the network and the host are not in the key and "Use `--no-cache` when one of these matters". The user did that, lci saw the failure of exactly this leg and this tree, and then forgets it: the older pass wins again. The other direction matters too: a flaky test that passed once can never be shown as failed by `--failed`, and one `lci run` clears the failed guard state with no leg run.

**Likely cause:** `internal/runner/cache.go:cachePut` returns when `key == ""` or the status is not success, so a failure never removes the entry of its key; with `--no-cache` (`internal/cli/cmd_run.go`, `cacheOffFlag`) the key is not computed at all. Two possible fixes: compute the key also with the cache off and delete the entry when the leg fails; and let `--failed` run the failed legs without a cache read.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the script makes a new repository, the test passes for 4 seconds
bash fixtures/nv-min-failedcached/repro.sh /tmp/nv1            # shared work tree
bash fixtures/nv-min-failedcached/repro.sh /tmp/nv1i --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 behaves the same, so this is not "(main only)".

Duplicate check: `dd.py` (snapshot to #858) and all titles in `findings/issues-*.json`: no match.

## nv2. --isolate: one git warning on stderr (`core.fsyncObjectFiles` in `~/.gitconfig`, `GIT_TRACE=1`) makes the checkout drop the uncommitted changes without a note: the run tests HEAD and is green (false green)

Minimal workflow (fixture `nv-min-gitstderr`; `calc.sh` on the branch is the broken edit):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: cat calc.sh && . ./calc.sh && test "$(add 2 3)" = 5
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51438839838: `test` fails for the edit.

**Actual (`lci run --isolate --no-cache`, the same edit not committed yet):**

| environment | exit |
|---|---|
| plain | 1 (the edit is copied into the workspace, ADR 0121) |
| `git config --global core.fsyncObjectFiles true` | **0**: the leg tests HEAD |
| `GIT_TRACE=1`, `GIT_TRACE2=1`, `trace2.normalTarget=1`, `trace2.eventTarget=1` | **0** |

`parity` is `complete`, `warnings` is empty, and the checkout log has no line about the edit. The shared run (no `--isolate`) fails correctly. `core.fsyncObjectFiles` was the usual setting for safe object writes before git 2.36; since then every git command prints `warning: core.fsyncObjectFiles is deprecated; use core.fsync instead`, and old dotfiles still have it.

**Likely cause:** `internal/shims/overlay.go:gitEnvIn` gives stdout and stderr the same buffer, and callers read the text as a value. In `readOverlay`, `git rev-parse HEAD^{commit}` is then `warning: ...\n<sha>`, so `head != sha` is true and the function returns "nothing to copy" (the case of a replayed pull request) with no error. Parsing only stdout fixes it; a note when HEAD of the work tree is not the tested commit would make the other case visible.

A second effect of the same buffer: with `sparse-checkout:`, a clean tree gets the notice "the uncommitted changes of the working tree are not copied", because the output of `git status --porcelain` is not empty. The other callers in `fresh.go` and `checkout.go` (`ls-files`, `for-each-ref`, `rev-parse --git-path`, the submodule list) read the same mixed text; I saw no wrong result there with a clean tree (`fetch-depth: 0`, `ref:` with a branch and a tag, `submodules: true` and `recursive`, slot reuse, `--rerun`).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the script makes a new repository with its own HOME
bash fixtures/nv-min-gitstderr/repro.sh /tmp/nv2    # exit 1, then 0 and 0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 behaves the same, so this is not "(main only)".

Duplicate check: `dd.py` (snapshot to #858) and all titles in `findings/issues-*.json`: no match.

## nv3. User git settings change `github.event`: `i18n.logOutputEncoding` / `i18n.commitEncoding` give a commit message and author in another encoding (`contains(github.event.head_commit.message, 'ü')` is false, the job is skipped), and `log.showSignature` puts gpg text into `commits[].id` and `tree_id`

Minimal workflow (fixture `nv-min-logenc-ü`; the harness commits with the message `fixture <folder name>`, so the message has a ü):

```yaml
on: push
jobs:
  release:
    if: contains(github.event.head_commit.message, 'ü')
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: test ! -e BROKEN            # the planted failure
  message:
    runs-on: ubuntu-latest
    steps:
      - env: {M: "${{ github.event.head_commit.message }}"}
        run: echo "DIFF::bytes=$(printf %s "$M" | tail -c 3 | od -An -tx1)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51442416886: `release` runs and fails; the message ends with `2d c3 bc` (UTF-8). The settings of the machine that made the push play no part.

**Actual (`lci run --no-cache`, the same UTF-8 commit):**

| `~/.gitconfig` | exit | `release` |
|---|---|---|
| (none) | 1 | failure |
| `i18n.logOutputEncoding = ISO-8859-1` | **0** | **skipped** (`skip:if-false`): the message has the byte `fc` |
| `i18n.commitEncoding = GBK` (git uses it for the log output too) | **0** | **skipped** |

`warnings` is empty. `head_commit.author.name` changes in the same way (`José` becomes `4a 6f 73 e9`), so the steps get text that is not valid UTF-8. These settings are common where a legacy code page is in use (GBK, CP932, EUC-KR).

A second setting with the same cause: `log.showSignature = true` and signed commits. The text of gpg comes before the first field, so in the event `head_commit.tree_id` is `"gpg: Signature made ...\ngpg: Good signature from ...\n<tree>"` and `commits[].id` has the same text before each SHA: a step like `git diff ${{ github.event.commits[0].id }}` breaks. The SHA itself is what GitHub documents for these fields; I did not push a signed commit to compare. Seen in shared and `--isolate` mode.

**Likely cause:** `internal/git/git.go` reads commits with `git log --format=...` (`commitFormat`, line 247 and 295, and the push range at line 817; also `internal/cli/github.go:169` for the skip marker) with the config of the user. `git -c i18n.logOutputEncoding=UTF-8 -c log.showSignature=false log ...` (or `--encoding=UTF-8 --no-show-signature`) fixes both.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the script makes a new repository with its own HOME
bash fixtures/nv-min-logenc-ü/repro.sh /tmp/nv3
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 behaves the same in both parts, so this is not "(main only)".

Duplicate check: `dd.py` (snapshot to #858) and all titles in `findings/issues-*.json`: no match.

## nv4. (enhancement) A workflow with `paths:` whose files are changed only by the uncommitted edit does not run and nothing says so: `lci run` and `lci run --isolate` are green for an edit that GitHub fails

Minimal workflows (fixture `nv-min-dirtypaths`):

```yaml
# py.yml
on:
  push:
    paths: ['py/**']
jobs:
  py:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: '! grep -r BAD py'
# js.yml: `on: push`, the same test for js/
```

**Expected (GitHub, the edit pushed):** https://github.com/sankalphs/lci-difftest/actions/runs/51438848027 and https://github.com/sankalphs/lci-difftest/actions/runs/51438848044: `py` fails, `js` passes.

**Actual (lci):** two good commits, then `echo BAD > py/a` without a commit:

| command | exit | jobs |
|---|---|---|
| `lci run --no-cache` | **0** | `js.yml/js` only |
| `lci run --no-cache --isolate` | **0** | `js.yml/js` only |
| `git commit -qam edit; lci run --no-cache` | 1 | `js.yml/js`, `py.yml/py` (failure) |

`parity` is `complete` and `warnings` is empty in the first two runs.

**Design:** ADR 0023 says "Working-tree changes are not part of the diff; lci tests commits", so this is a request, not a broken rule. But since ADR 0121 the jobs that run do test the uncommitted files (shared and isolated), and `lci watch` adds the changed files to the diff (ADR 0097), so `lci watch` and `lci run` answer differently for one edit. The guard refuses a dirty tree, so no wrong status is posted. Possible: add the files of `git status` to the changed files, as watch does, or print a warning ("py.yml was not selected: py/a matches its paths, but the change is not committed").

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the script makes a new repository
bash fixtures/nv-min-dirtypaths/repro.sh /tmp/nv4
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 behaves the same, so this is not "(main only)".

Duplicate check: `dd.py` (snapshot to #858) and all titles in `findings/issues-*.json`: no match.

## nv5. `lci watch`: while one workflow calls a missing (or refused) reusable workflow and another has `paths:`, each run after an edit stops with `config.workflow_invalid` and runs no job; the first run and `lci run` run the valid workflows, as GitHub does

Minimal workflows (fixture `nv-min-watchbadcall`; `v` on the branch is the broken edit):

```yaml
# bad.yml: the called file was renamed
on: push
jobs:
  lib:
    uses: ./.github/workflows/lib.yml
# good.yml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: "! grep BAD v"
# docs.yml: one job, `on: push: paths: ["docs/**"]`
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51445371874 and https://github.com/sankalphs/lci-difftest/actions/runs/51445372417: `bad.yml` fails as an invalid workflow file, `good.yml` runs and `test` fails, `docs.yml` does not run.

**Actual (`lci watch --json`, start with a good `v`, then the edit):**

```
watch.run    run 1, jobs 1, jobs_failed 0; failures: .github/workflows/bad.yml        (good.yml ran)
watch.change all: false, workflows: [bad.yml, good.yml]
watch.run    run 2, run_id "", jobs 0; error config.workflow_invalid: .github/workflows/bad.yml:3: job lib:
             error parsing called workflow "./.github/workflows/lib.yml": workflow was not found
lci run      exit 1; good.yml/test failure; failures: .github/workflows/bad.yml, good.yml/test
```

So the edit in `v` is never tested, and nothing says that `good.yml` did not run; a later fix of `v` is not seen either. It goes on until `bad.yml` is repaired or a file in `.github/` changes.

**Design:** ADR 0022 lets a narrowed run (`--workflow`) refuse for any invalid file. But the user did not narrow this run, and ADR 0097 says that a workflow that does not load makes watch run all.

**Likely cause:** `internal/cli/cmd_watch.go:affectedWorkflows` returns "all" only for an error of `workflow.Load`. The missing called file is found later, by the planner. When a path-filtered workflow is left out, watch then runs with the selection `bad.yml,good.yml`, and the narrowed run refuses. Without `docs.yml` watch works (all: true). Possible: run all when the run before had an invalid file, or let watch keep the valid workflows of its own selection.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest; the script makes a new repository
bash fixtures/nv-min-watchbadcall/repro.sh /tmp/nv5
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 refuses every run with an invalid file (also the first run of watch and `lci run`), so there is no older correct behavior.

Duplicate check: `dd.py` (snapshot to #858) and all titles in `findings/issues-*.json`: no match.

## Fixtures

| fixture | finding | GitHub | lci on the committed fixture | lci in the session (`repro.sh`) |
|---|---|---|---|---|
| nv-min-failedcached | nv1 | red (`test`) | MATCH | `--failed` and the next run green |
| nv-min-gitstderr | nv2 | red (`test`) | MATCH | `--isolate` green with a git warning |
| nv-min-logenc-ü | nv3 | red (`release`) | MATCH | green with `i18n.*` set |
| nv-min-dirtypaths | nv4 | red (`py`) | MATCH | green before the commit |
| nv-min-watchbadcall | nv5 | `bad.yml` invalid, `test` red | `docs.yml/docs` only in lci: the clone of the harness has no base commit, so the changed files are unknown (ADR 0023) | `lci watch` runs no job after the edit |

The bugs need a state or a setting of the developer, so the harness run itself matches; `repro.sh` in each fixture shows the difference.

## Ruled out or known

- Found again by the fuzz: #1174 (planted check) and #912 (`reuse: [npm-ci]` and the mode of a workspace `bin` file, 3 steps, npm driver).
- `lci status` "ready" after `lci run --workflow-run <id>` on a commit whose push run failed: ADR 0134 (the description names the replay), #224.
- `lci status` "ready" after a newer narrowed run failed: the newest full run counts (`internal/cli/github.go`). A line of ADR 0047 still says that a narrowed run makes the combined context refuse with `guard.partial_run`.
- `core.fileMode=false` in a native Linux clone: already in the comment candidate for #210 (nr_c210.md).
- Shared work tree: `build/` of an earlier run, ignored files in `hashFiles`, line ends of the user's files (ADR 0030).
- 80 keys of the global git config, one at a time, on `plan`, `run` and `run --isolate`: apart from nv2 and nv3 only effects on `git` in the steps (#1079): `core.abbrev`, `core.quotePath`, `core.sharedRepository`, `protocol.allow`, `protocol.file.allow`. A `diff.orderFile` that does not exist makes the changed files unknown, so path-filtered workflows run.
- Same results from the root, a subfolder, `.github/workflows` and `.git`; clean and dirty; push, pull_request and `--parallel`.
- Merge, rebase and cherry-pick with conflicts, bisect, stash, soft and mixed reset: shared and `--isolate` test the files on disk. SIGINT, SIGTERM and SIGKILL in a run, then `--failed`: the open jobs run. Two detached worktrees, a branch made again with the same name, a revert to an older tree, a moved and a copied repository: right results.
- `git replace`: `--isolate` tests the real commit, the shared run tests the replaced files and is "ready"; too rare to file.

## Not verified

- a signed commit on GitHub (nv3); "Re-run failed jobs" on GitHub (nv1); `reuse:` with packages from a registry; Docker jobs; Windows and WSL.

## Filing (orchestrator)
- nv1-nv5 are #1200-#1204. Each repro.sh was run on e0abca6 and 5b2d0a9 (nv1 also with `--isolate`) with the results of the issue text. The `--strict`, `--hosted` and `task_cache:` rows of nv1 and the signed commit of nv3 were not repeated.
