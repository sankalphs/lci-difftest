# ZU findings: leg cache and false greens

lci: `0.0.0-dev+5b2d0a9` (Windows, ldflags) and `0.0.0-20261206211229-5b2d0a9df5d2` (WSL Ubuntu-26.04, buildinfo), both commit 5b2d0a9.

Method: the harness runs lci once with `--no-cache`, so it cannot show a cache hit. `findings/zu_cache.py <work> <scenario>`
clones `fx/<fixture>` into a throwaway directory (state in the clone's `.git/lci`), runs `lci run --json --os-policy strict
--workflow <wf>` several times with a change between runs, and prints per leg `status`, `reason`, `cached`, `mode`, the
`DIFF::` markers and `lci status --json` `local.ok`. Windows work dir: the session scratchpad `zu-work`; WSL: `~/zu-work`.
No `lci push`, no commit status.

Key inputs read: `internal/cli/cache.go:74-135` (`cacheInputs`), `internal/cli/cmd_run.go:662-666`,
`internal/runner/cache.go:184-296` (`legCacheKeys`, `readsRunMeta`, `readsRunID`), ADR 0037, 0093, 0108.

---

## 1. Leg cache: `toJSON(github)` in a step is not seen as a read of `github.run_attempt`; `--rerun` reuses the cached pass

- OS: both (windows, linux)
- lci version: 5b2d0a9
- Fixture: `fixtures/zu-cache/.github/workflows/attempt.yml` (branch `fx/zu-cache`), job `attempt-tojson`; the jobs
  `attempt-composite` (local composite `.github/actions/attempt`) and `attempt-script` (`ci/attempt.sh`) show the same
  stale hit, but those two are documented limits (see "By design").

ADR 0108: "A job that reads `github.run_number`, `github.run_attempt`, `GITHUB_RUN_NUMBER`, `GITHUB_RUN_ATTEMPT` or
`github[...]` (in a step, an `if`, `env`, `outputs` of the job or its workflow) has the number and the attempt in its
leg cache key." `${{ toJSON(github) }}` in a step `env:` is in that scope (a step's `env` of the job), and it reads the
whole context, as `github[...]` does, which the ADR lists. The scan regex does not match it. So `lci run --rerun last`
(attempt 2) gives the job the cached pass of attempt 1. GitHub's attempt 2 runs it and it fails. The inline read
(control) misses the cache and fails, as ADR 0108 says. No ADR names `toJSON(github)` as a limit. ADR 0108
"Consequences" does name the composite case: "A local composite action that reads it is not seen by the scan."

By code, not run: the same regex decides `github.run_number` (a plain second run has a new number) and, through
`runIDRE`, `github.run_id` (Sathvikar01#804 family), so `toJSON(github)` reads of those are stale too.

Minimal workflow (the composite job is the documented-limit comparison):

```yaml
# .github/workflows/attempt.yml
on: push
jobs:
  attempt-composite:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/attempt
  attempt-tojson:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    steps:
      - shell: bash
        env:
          GH: ${{ toJSON(github) }}
        run: |
          a=$(python -c "import json,os; print(json.loads(os.environ['GH'])['run_attempt'])")
          test "$a" = 1
# .github/actions/attempt/action.yml
runs:
  using: composite
  steps:
    - shell: bash
      run: test "${{ github.run_attempt }}" = 1
```

Steps to reproduce (clean clone of the branch):

```sh
git clone -b fx/zu-cache https://github.com/sankalphs/lci-difftest.git c && cd c
lci run --json --os-policy strict --workflow attempt.yml          # attempt 1: all pass, cache.stored 4
lci run --json --os-policy strict --workflow attempt.yml --rerun last   # attempt 2
lci status --json
# or: python findings/zu_cache.py <work> attempt
```

Expected (GitHub): attempt 2 of run https://github.com/sankalphs/lci-difftest/actions/runs/47723948346/attempts/2
(`gh run rerun`): `attempt-inline`, `attempt-composite`, `attempt-script`, `attempt-tojson` (ubuntu-latest) all
`failure`; windows legs `cancelled` by fail-fast. Attempt 1 (same run id, attempt 1): all `success`.

Actual (lci, identical on Windows and WSL; leg = host OS leg):

| run | run_number/attempt | attempt-inline | attempt-composite | attempt-script | attempt-tojson |
|---|---|---|---|---|---|
| run1 | 1/1 | success (executed) | success (executed) | success (executed) | success (executed) |
| run2 (plain) | 2/1 | success (executed, key has the run number) | success:cached | success:cached | success:cached |
| `--rerun last` | 2/2 | **failure** (`DIFF::attempt_inline=2`) | **success:cached, cached=true** | **success:cached** | **success:cached** |

`--rerun last`: `ok=false`, `1 of 4 jobs failed`; GitHub fails 4 of 4. `lci status --json`: `local.ok=false` here only
because of the inline job. Without it the rerun is a false green (checked on Windows):
`lci run --json --os-policy strict --workflow attempt.yml --job attempt-tojson --rerun last` → run 2 attempt 4,
`ok=true`, leg `success:cached`, `lci status --json` `local.ok=true`, "passed locally on windows: 1 job"
(the same with `--job attempt-composite`, attempt 3).

Likely cause: `internal/runner/cache.go:264-269`: `runMetaRE`/`runIDRE` match only `github.run_number|run_attempt`,
the env names and `github\s*\[`; `toJSON(github)` (the whole context as a function argument) is not matched, although
`jobReads` (`cache.go:279-296`) does scan the step `env`. Fix: also match a bare `github` context operand
(`toJSON(github)`, `format(..., github)`, `fromJSON(toJSON(github))`), e.g. `\bgithub\s*[),]`. Optional: scan local
composite action steps too (ADR 0108 accepts that gap now), or key every job on the attempt under `--rerun`
(GitHub reruns every job of the run).

Duplicate check: `gh issue list -R sankalphs/lci --state all --search "run_attempt cache" / "rerun cache composite" /
"run_number cache" / "toJSON(github)"`: none. Sathvikar01/lci: #91 (closed, added run numbers and the key rule), #804
(closed, inline run_id read by a consumer), #753 (workflow_run replay attempt): related, not the same.

Worth an issue: yes (low-medium): a false green of a rerun through `toJSON(github)`. Mention the documented composite
limit in the issue as context only.

---

## 2. Leg cache key lacks the push range: a cached pass is reused after `origin/<branch>` moves or goes (event `before`/`created`/`commits` change)

- OS: both
- lci version: 5b2d0a9
- Fixture: `fixtures/zu-cache/.github/workflows/pushrange.yml` (branch `fx/zu-cache`)

For a push, lci builds `github.event.before`, `created`, `forced`, `compare` and `commits` from
`refs/remotes/<remote>/<branch>` (`git.PushRange`, Sathvikar01#704). That ref is not in the tree, the commit or the branch
name, and `cacheInputs` has no field for it (`Base` is only the default branch name). When the remote-tracking ref
moves (`git fetch`, a deleted or force-pushed remote branch, `git fetch --prune` after a merge), the push payload of
the next run changes, but every leg keeps its key and reuses the old pass. A job that reads the range
(`git diff ${{ github.event.before }}`, commit-message lint over `github.event.commits`, `if: github.event.created`)
gets a stale result.

Minimal workflow:

```yaml
on: push
jobs:
  pushrange:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: |
          echo "DIFF::created=${{ github.event.created }}"
          # A branch's first push has no range to check: fail.
          test "${{ github.event.created }}" = false
```

Steps to reproduce:

```sh
git clone -b fx/zu-cache https://github.com/sankalphs/lci-difftest.git c && cd c   # origin/fx/zu-cache exists
lci run --json --os-policy strict --workflow pushrange.yml     # created=false: success, stored 1
lci run --json --os-policy strict --workflow pushrange.yml     # success:cached (ok)
git update-ref -d refs/remotes/origin/fx/zu-cache              # the push now creates the branch; git status stays clean
lci run --json --os-policy strict --workflow pushrange.yml     # BUG: success:cached
lci run --json --os-policy strict --workflow pushrange.yml --no-cache   # failure, before_zero=true (correct)
# or: python findings/zu_cache.py <work> pushrange
```

Expected (GitHub): the push that creates the branch has `created=true`, `before=000…0`, the job fails:
https://github.com/sankalphs/lci-difftest/actions/runs/47723948208 (`pushrange (ubuntu-latest)` failure,
`DIFF::created=true`; windows leg cancelled by fail-fast).

Actual (lci, identical on Windows and WSL):

| run | origin/fx/zu-cache | result | cache |
|---|---|---|---|
| run1 | present | success, `before_zero=false` | stored 1 |
| run2 | present | success:cached | hit |
| run3 | deleted | **success:cached, cached=true**, `ok=true`, `lci status` `local.ok=true` | hit (stale) |
| run4 `--no-cache` | deleted | failure, `before_zero=true` | off |

Likely cause: `internal/cli/cache.go:74-135` (`cacheInputs` has `Ref`, `Base`, `Commit`, no push range) and
`internal/cli/cmd_run.go:662-666`; the payload comes from `internal/git/git.go:497-530` (`PushRange`) and
`internal/runner/event.go:80-110`. Fix: add `b.opt.Git.Push` (before SHA, forced; the commits follow from before..HEAD)
to `cacheInputs` for push events, or only for jobs that read `github.event`/`GITHUB_EVENT_PATH`.

Duplicate check: sankalphs/lci searches "event.before cache", "push range cache", "origin branch cache key",
"created cache": none (#48 on: create, #118/#119 payload fields: other topics). Sathvikar01/lci: #704 (closed, added the
range to the payload, not to the key), #922 (closed, range read race): related, not the same.

No ADR names this limit: ADR 0037 lists the tree, commit, branch and event; ADR 0104 (refined by #704) and ADR 0123
describe the range in the payload, not in the key.

Worth an issue: yes (medium): a stale green after a remote branch change, with no change to the tree.

---

## 3. (low) `LCI_PYTHON_VENV=0` in lci's process environment is not in the key

- OS: both. Fixture: `fixtures/zu-cache/.github/workflows/venv.yml`.
- `LCI_PYTHON_VENV=0 lci run` (setup-python without the venv, `venv_active=False`, pass, stored) then a plain `lci run`:
  `success:cached`; `--no-cache` gives `failure`, `venv_active=True` (lci's default venv, ADR 0076).
- `internal/shims/setup.go:1046` reads it through `c.Host.Getenv`. ADR 0076 documents it as a step `env:` (then it is
  in the tree, so keyed). In the process env it is a host variable, which ADR 0037 accepts as unkeyed. `LCI_BASH` is
  keyed (#534), `LCI_GIT_BASH_LAUNCHER` (Windows) is not; same class.
- Worth an issue: no, or a one-line comment (key lci's own `LCI_*` behaviour switches with `LCI_BASH`).

---

## By design (documented, no issue)

- `github.run_attempt` read in a local composite action (`attempt-composite`): stale `success:cached` on `--rerun`,
  GitHub attempt 2 fails. Documented: ADR 0108 "Consequences": "A local composite action that reads it is not seen
  by the scan."
- `$GITHUB_RUN_ATTEMPT` read by a repository script (`attempt-script`): same stale hit. ADR 0108 limits the scan to
  workflow text (step, `if`, `env`, `outputs`); a script is outside it, and ADR 0037 says to use `--no-cache`.

- Host tools, `PATH`, tool cache contents (a setup-* range that a newer cached patch would match), the network, date and
  random values, `github.run_number` read outside workflow text in general: ADR 0037 "Consequences" ("tool versions on
  the host, the network, ignored files, the time ... use `--no-cache`").
- Ignored files (`.git/info/exclude`, `node_modules`, `.env`), `hashFiles` over ignored files: ADR 0037; files of a
  job that another job needs are stamped (#69/#100/#427).
- Remote action and reusable-workflow tags: ADR 0093 (#556). Checked below, all correct.
- `actions/cache*` steps, uploading legs, setup-* that fall back to another version: never cached (shims set `NoCache`).
- A matrix caller of a reusable workflow with a nested call is `unsupported:reusable-workflow` (`matrixCallable`,
  `internal/workflow/call.go:217`): a listed gap, not a false green (seen in `zu-remote`).

## Checked, no bug

| probe | result |
|---|---|
| remote action `@zu-v1` at job level, tag moved | miss, failure (key holds the SHA from `git ls-remote`) |
| remote action `@zu-v1` inside a local composite | never cached (`noCache`, `internal/runner/action.go:143`) |
| remote reusable workflow `@zu-v1`, tag moved | miss, called jobs fail |
| nested: remote action and remote reusable workflow `@zu-n1` inside the remote workflow, only `zu-n1` moved | `nested-action` and `nested-call/leaf` miss and fail; `inner` stays cached (correct) |
| `git update-index --skip-worktree` / `--assume-unchanged` on a changed tracked file (`git status` clean) | lci sees it: `cache.off=dirty-tree`, nothing stored; `lci status` `guard.dirty_tree` |
| replay fidelity: fresh run vs cached run, all top-level result fields (venv and remote scenarios; they had a shimmed step and remote refs, no annotations, warnings or version mismatches) | only `summary.legs_cached`, `summary.steps_run` and `remote[].cached` differ |

## Read in code, not run

| input | where it is keyed |
|---|---|
| `--event-file`, `--pr`, `--tag` | `Replay.Key()` (`internal/planner/replay.go:134`) hashes the replay and its payload |
| `--inputs`, `--secret`/`--secret-file` (HMAC), `.lci.yml` `env`/`vars`/`shells.bash`, `LCI_BASH`, toolchains, isolate, strict, hosted, docker | `cacheInputs` (`internal/cli/cmd_run.go:662-666`) |
| matrix from `fromJSON(needs.x.outputs.y)`; an upstream job that failed, then passed | leg matrix values and the needs results and outputs (`internal/runner/cache.go:189-255`) |
| `.lci.yml` `remote_actions` toggled | the leg's remote step SHAs change the key |

Not tested: `task_cache` (ADR 0103, opt-in; already has many off rules); time-boxed out.

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| zu-cache | diffs: `content`/`pushrange` windows legs cancelled on GitHub (fail-fast), `venv` in_venv (known design) | diffs: `venv` in_venv (known design) |
| zu-remote | diffs: `reusable` unsupported (matrix caller + nested call, `matrixCallable`; listed gap) | same |
| zu-remote2 | MATCH (only lci's synthetic call-job entries) | MATCH (same) |

GitHub runs: zu-cache https://github.com/sankalphs/lci-difftest/actions/runs/47723948346 (attempt.yml, attempts 1 and 2),
47723948208 (pushrange), 47723948138 (content), 47723948239 (venv); zu-remote 47723954408; zu-remote2 47724526996.

Cache scenarios (`findings/zu_cache.py`): attempt, pushrange, skipwt, assume, venv, remote (3 phases), each on Windows and WSL.

## Remote refs made for the remote probes

Branch `zu-action` and tags `zu-v1`, `zu-n1` in sankalphs/lci-difftest (workflow_call-only files, no runs started).
Log: created 00:40Z, `zu-n1` moved 00:47Z, `zu-v1` moved 00:47Z, all three deleted 00:49Z (2026-12-07).
`git ls-remote` after cleanup: only the harness branches `fx/zu-cache`, `fx/zu-remote`, `fx/zu-remote2` remain.
Note: `zu-remote` and `zu-remote2` now name deleted tags; a new run of them fails to resolve `@zu-v1`
(recreate them as below, or do not rerun them).

To recreate: an orphan branch `zu-action` with two commits, "good" (`EXIT=0`, `LABEL=good`) and "bad" (`EXIT=1`,
`LABEL=bad`); tags `zu-v1` and `zu-n1` on "good". Files (fill in `EXIT` and `LABEL`):

```yaml
# action.yml
name: zu-action
description: difftest remote action
runs:
  using: composite
  steps:
    - shell: bash
      run: |
        echo "DIFF::remote_action=LABEL"
        exit EXIT
# .github/workflows/zu-reuse.yml
name: zu-reuse
on:
  workflow_call:
    inputs:
      os: {type: string, required: true}
jobs:
  inner:
    runs-on: ${{ inputs.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::reuse_inner=LABEL"
          exit EXIT
  nested-action:
    runs-on: ${{ inputs.os }}
    steps:
      - uses: sankalphs/lci-difftest@zu-n1
  nested-call:
    uses: sankalphs/lci-difftest/.github/workflows/zu-reuse2.yml@zu-n1
    with:
      os: ${{ inputs.os }}
# .github/workflows/zu-reuse2.yml
name: zu-reuse2
on:
  workflow_call:
    inputs:
      os: {type: string, required: true}
jobs:
  leaf:
    runs-on: ${{ inputs.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::reuse_leaf=LABEL"
          exit EXIT
```
