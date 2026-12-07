# ZW findings: result caches, round 2 (leg cache and task cache, tested with runs)

lci: `0.0.0-dev+5b2d0a9` (Windows, ldflags) and the WSL Ubuntu-26.04 build of the same commit 5b2d0a9.

Method: `findings/zw_cache.py <work> <scenario>...` makes a fresh local repo per scenario from `fixtures/zw-cache` or
`fixtures/zw-task` (`git init` with an explicit path under the work dir; Windows: session scratchpad `zw`, WSL:
`~/zw-work`). It runs A, A again (must be `success:cached` with an empty `cache.off`), changes one input (B), runs B,
then B with `--no-cache`. A stale result: B is `success:cached` and B `--no-cache` fails. It prints per leg `status`,
`reason`, `cached`, the `DIFF::` markers, the task-cache warnings and `lci status --json` `local.ok`. No `lci push`, no
commit status. Every scenario gave the same result on Windows and WSL (for `secretfile`, `lcisecret`, `vars` and
`skip` the WSL check compared the run lines: `ok`, `cache.stored`, the A2 hits).

Warning: `fixtures/zw-cache` holds `toJSON(secrets)` (`secrets.yml`): never run it through the harness (GitHub makes
such a run `action_required`). It is for `zw_cache.py` only.

---

## 1. task_cache: a job that reads the commit through `toJSON(github)` reuses a pass of another commit (false green)

- OS: both (windows, linux)
- lci version: 5b2d0a9
- Fixture: `fixtures/zw-task` (local repo, scenario `task`); GitHub evidence: `fixtures/zw-min-taskwip`

ADR 0103 turns the task cache off for a job that reads `github.sha`, `github.event`, ... or `github[...]`
(`taskExprRE`). `${{ toJSON(github) }}` reads the whole context (sha, event, head_commit) but the regex does not match
it, so the job is keyed on its declared inputs only and a pass at commit 1 is reused at commit 2. A commit-message
lint (a common job) passes from the cache on a `WIP` commit. This is the #188 regex gap, but here the hit crosses
commits: the task key has no tree and no commit.

```yaml
# .lci.yml
task_cache:
  - job: task.yml/lint
    inputs: ["src/**"]
# .github/workflows/task.yml
on: push
jobs:
  lint:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        env:
          CTX: ${{ toJSON(github) }}
        run: python -c "import json,os,sys; m=json.loads(os.environ['CTX'])['event']['head_commit']['message'].lower(); print('DIFF::wip=' + str('wip' in m)); sys.exit('wip' in m)"
```

Steps to reproduce:

```sh
python findings/zw_cache.py <work> task
# = in a repo with the files above and src/app.py, README.md, all committed:
lci run --json --os-policy strict            # commit 1: lint executed, pass, "task cache: task.yml/lint: miss: no stored pass yet"
lci run --json --os-policy strict            # hit
echo x >> README.md && git commit -qam "WIP: readme only"
lci run --json --os-policy strict            # BUG: lint success:cached, "hit: reused the pass of run ... (2 input files unchanged)"
lci run --json --os-policy strict --no-cache # lint failure, DIFF::wip=True
```

Expected (GitHub): a push whose head commit message contains "wip" fails `lint`. Run
https://github.com/sankalphs/lci-difftest/actions/runs/47726985163 (`fixtures/zw-min-taskwip`, commit message
"fixture zw-min-taskwip"): `lint (ubuntu-latest)` failure (`wip=True`), `lint (windows-latest)` cancelled (fail-fast);
`sha` and `usesha` success on both. The harness lci runs (`--no-cache`) agree (linux MATCH; windows differs only by
fail-fast order). GitHub has no result cache, so the WIP commit always runs `lint`.

Actual (lci, Windows and WSL identical):

| run | commit | lint | warning |
|---|---|---|---|
| run1 | 1 "fixture task" | success (executed), `wip=False` | `miss: no stored pass yet` |
| run2 | 1 | success:cached | `hit` |
| run3 | 2 "WIP: readme only" | **success:cached, cached=true** | `hit: reused the pass of run ... (2 input files unchanged)` |
| run4 `--no-cache` | 2 | failure, `wip=True` | off (no-cache) |

Control: job `plain` with `X: ${{ github.sha }}` is `off: step 1 reads github.sha` (correct).

Likely cause: `internal/runner/taskcache.go:76` (`taskExprRE`) and `taskOff` (`:95-135`): a bare `github` operand
(`toJSON(github)`, `format('{0}', github)`, `fromJSON(toJSON(github)).sha`) is not matched. Fix as for #188 (e.g. also
match `\bgithub\s*[),]`), or off for any `github` context reference that is not a known commit-free property.

Duplicate check: sankalphs/lci "task cache", "task_cache", "toJSON(github)": none; #188 is the same regex shape in
the leg cache (`runMetaRE`), not the task cache. Sathvikar01/lci "task cache": #721, #818-#820, #848, #875, #876,
#888, #889, #896 (all closed, input fingerprint gaps), none for the expression guard.

Worth an issue: yes (medium). One issue with finding 2 is fine (same guard, `taskOff`).

---

## 2. task_cache: the checkout `commit` output is not seen as a commit read; a cached job output gives the old SHA to later jobs

- OS: both
- lci version: 5b2d0a9
- Fixture: `fixtures/zw-task` (scenario `task`, jobs `sha` and `usesha`)

`actions/checkout` sets the output `commit` to the checked out SHA (`internal/shims/checkout.go:108,200`). A job that
publishes it as a job output (`outputs: sha: ${{ steps.co.outputs.commit }}`) reads the commit, but `taskExprRE` only
knows `github.sha`, so the task cache reuses the pass of commit 1, with its outputs, at commit 2. A job that needs it
gets the SHA of commit 1. Here the consumer checks it and fails; a real consumer (tag, release, deploy, image name)
uses the wrong commit with no error.

```yaml
jobs:
  sha:            # declared in task_cache with inputs ["src/**"]
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    outputs:
      sha: ${{ steps.co.outputs.commit }}
    steps:
      - id: co
        uses: actions/checkout@v4
  usesha:         # not declared
    needs: sha
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    steps:
      - shell: bash
        run: |
          echo "DIFF::needs_sha_is_head=${{ needs.sha.outputs.sha == github.sha }}"
          test "${{ needs.sha.outputs.sha }}" = "${{ github.sha }}"
```

Steps: as finding 1 (same runs).

Expected (GitHub): `needs.sha.outputs.sha == github.sha`, `usesha` passes: run
https://github.com/sankalphs/lci-difftest/actions/runs/47726985163, `usesha (ubuntu-latest)` and
`usesha (windows-latest)` success; also lci `--no-cache`.

Actual (lci, Windows and WSL identical): run3 (commit 2): `sha` `success:cached` (`task cache: task.yml/sha: hit: reused
the pass of run ...`), `usesha` **failure**, `DIFF::needs_sha_is_head=false`. run4 `--no-cache`: `usesha` success,
`needs_sha_is_head=true`. Run3 is a failure, not a false green, but the wrong value would pass silently in a job that
does not compare it.

Likely cause: `internal/runner/taskcache.go:76,95-135`: the guard reads expressions only for `github.*`; step outputs of
the checkout shim that hold the commit (`commit`, and `ref` for a SHA ref, #67) are not considered. Fix: turn the task
cache off when a job reads `steps.<checkout id>.outputs.commit` (or any checkout output), or put the commit in the
task key of a job whose outputs read a step output of checkout.

Duplicate check: sankalphs/lci "checkout commit output", "task cache": none (#67 is the checkout ref output value).
Sathvikar01/lci "steps outputs commit": none.

Worth an issue: yes (medium), together with finding 1.

---

## 3. Leg cache: a line-ending change (`core.autocrlf`, `.git/info/attributes`) changes the files of the shared tree but not the key (stale green)

- OS: both
- lci version: 5b2d0a9
- Fixture: `fixtures/zw-cache` (scenarios `crlf`, `crlfattr`)

The key holds the tree SHA (ADR 0037) and assumes that the working tree is the tree. With `core.autocrlf=true`, or an
untracked attribute file `.git/info/attributes` with `*.txt text eol=crlf`, a re-checked-out file has CRLF, `git
status` is clean, and the tree, the commit and every other key part are the same. The steps of a shared-tree leg read
the CRLF bytes; the cache gives the pass of the LF run.

```yaml
on: push
jobs:
  bytes:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        run: |
          python -c "import sys; d=open('ci/data.txt','rb').read(); print('DIFF::crlf=' + ('yes' if b'\r' in d else 'no')); sys.exit(b'\r' in d)"
```

Steps to reproduce (repo with `ci/data.txt` = `line1\nline2\n`, committed with `core.autocrlf=false`):

```sh
lci run --json --os-policy all --workflow crlf.yml     # pass, stored
lci run --json --os-policy all --workflow crlf.yml     # success:cached
git config core.autocrlf true                          # or: printf '*.txt text eol=crlf\n' > .git/info/attributes
rm ci/data.txt && git checkout -- ci/data.txt          # file now has CRLF; git status --porcelain is empty
lci run --json --os-policy all --workflow crlf.yml     # BUG: success:cached, ok=true, lci status local.ok=true
lci run --json --os-policy all --workflow crlf.yml --no-cache   # failure, DIFF::crlf=yes
```

Expected: the leg runs again (or `cache.off` names the change) and fails, as `--no-cache` does: a cache hit must
equal a fresh lci run. No GitHub run: GitHub never reads the developer's `core.autocrlf` or `.git/info/attributes`
(its checkout uses the runner's git config), so a Linux GitHub checkout gives LF, as the cached pass did. The defect is
that lci's own result depends on the cache state: the fresh lci run fails on bytes that the cached run never read.

Actual (both scenarios, Windows and WSL identical): B1 `success:cached`, `ok=true`, `lci status` `local.ok=true`;
B2 `--no-cache` `failure`, `crlf=yes`.

Likely cause: `internal/cli/cmd_run.go:557-564,663` (`Tree` from the start state) and `internal/cli/cache.go:74`
(`cacheInputs`): no part of the key covers the checkout conversion (`core.autocrlf`, `core.eol`, `core.safecrlf`,
`.git/info/attributes`, `core.attributesFile`, filter drivers). Fix: add a hash of these git settings to
`cacheInputs`, or of `git ls-files --eol` for the root (one process).

Documented? ADR 0037 "Consequences" lists secret values, host tools, the network, ignored files and the time; not git
config. ADR 0103 "The contract" lists `core.autocrlf` as a known limit of the task cache only.

Duplicate check: sankalphs/lci "autocrlf cache", "gitattributes cache": #69 (fresh checkout git config) and #148
(remote action copy CRLF): other topics. Sathvikar01/lci "autocrlf": #306 (isolate worktrees inherit autocrlf), #243,
#457: other topics.

Worth an issue: low. It is a cache-consistency defect (hit != fresh run), not a GitHub difference. Could go with
finding 4 as one issue "leg key misses worktree state that is not the tree (line-ending config, refs)", or as a
comment on #187.

---

## 4. Leg cache: refs that a step reads through git (a new local tag at HEAD) are not in the key (stale green)

- OS: both
- lci version: 5b2d0a9
- Fixture: `fixtures/zw-cache` (scenario `tagref`)

A step can read refs other than the branch: `git describe --tags`, `git tag --points-at HEAD` (version stamping,
release checks), `git diff origin/main...HEAD`. A new local tag does not change the tree, the commit, the branch or
`git status`, so the leg keeps its key. ZU's #187 is the same class for `refs/remotes/<remote>/<branch>` through the
push payload; this is the direct `git` read of tags in a step.

```yaml
on: push
jobs:
  describe:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        run: |
          t=$(git tag --points-at HEAD | tr '\n' ' ')
          echo "DIFF::tags=$t"
          case " $t" in *" broken"*) exit 1;; esac
```

```sh
lci run --json --os-policy all --workflow tagref.yml               # pass (tags=''), stored
lci run --json --os-policy all --workflow tagref.yml               # success:cached
git tag broken
lci run --json --os-policy all --workflow tagref.yml               # BUG: success:cached, ok=true, local.ok=true
lci run --json --os-policy all --workflow tagref.yml --no-cache    # failure, DIFF::tags=broken
```

Actual (Windows and WSL identical): as in the comments.

No GitHub run: an unpushed local tag never reaches GitHub, and this step has no checkout. The defect is again hit !=
fresh lci run; on GitHub each run reads the refs of its own fetch.

Likely cause: `internal/cli/cache.go:74-135` (`cacheInputs`: `Ref` and `Base` are names, no ref targets). Fix: hash
`git for-each-ref --points-at HEAD` (tags and branches at HEAD) and the remote-tracking ref of the branch (that also
fixes #187); a step that reads other refs stays a documented limit.

Documented? No: ADR 0037 #38 explains the commit in the key ("steps can read github.sha and the history"); history is
fixed by the commit, refs are not.

Duplicate check: sankalphs/lci "tag cache key", "git tag cache", "cache key tags": none; #187 (push range from the
remote-tracking ref) is the closest. Sathvikar01/lci "leg cache tag": none.

Worth an issue: low; better as a comment on #187 ("the key has no ref targets: also tags at HEAD").

---

## 5. Remote action cache: files that an action changes in its own directory stay for later jobs and later runs

- OS: both
- lci version: 5b2d0a9
- Fixture: `fixtures/zw-astate` (`.lci.yml` `remote_actions: true`; the action lives in the fixture branch itself)

A remote action runs from the shared cache directory `<actions dir>/<owner>/<repo>/<sha>` (`GITHUB_ACTION_PATH`).
GitHub downloads a fresh copy for every job. In lci, a file that the action changes there is seen by the next job of
the same run, and by every later run (also with `--no-cache`) when the change keeps the file size: the intact check
(`treeSum`) hashes only names and sizes. Tested: the same-size write (within a run and across runs). By code, not run:
a new or deleted file changes the sum, so the next run fetches again (Sathvikar01#645), but jobs later in the same run
still see it (the fetch is checked once per run, `remote.go:132-145` memo). Actions that build or write state in their own directory (`npm ci`,
`pip install --target`, generated config, a marker file) depend on this.

```yaml
# .github/actions/zwstate/action.yml (state.txt holds "0", one byte)
runs:
  using: composite
  steps:
    - shell: bash
      run: |
        s=$(cat "$GITHUB_ACTION_PATH/state.txt")
        echo "DIFF::state_${{ github.job }}=$s"
        printf 1 > "$GITHUB_ACTION_PATH/state.txt"
        test "$s" = 0
# .github/workflows/astate.yml
on: push
jobs:
  first:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    steps:
      - uses: sankalphs/lci-difftest/.github/actions/zwstate@fx/zw-astate
  second:
    needs: first
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    steps:
      - uses: sankalphs/lci-difftest/.github/actions/zwstate@fx/zw-astate
```

Steps to reproduce:

```sh
python harness/difftest.py all zw-astate
# cross-run, in a throwaway clone with its own actions dir:
git clone -b fx/zw-astate https://github.com/sankalphs/lci-difftest.git c && cd c
LCI_ACTIONS_DIR=$PWD/../actions lci run --json --no-cache --os-policy strict   # first success, second failure (state=1)
LCI_ACTIONS_DIR=$PWD/../actions lci run --json --no-cache --os-policy strict   # first failure too: state.txt is still 1
```

Expected (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/47726991298: `first` and `second` success
on both OSes, `DIFF::state_second=0`.

Actual (lci, Windows and WSL): run 1 `second` failure, `DIFF::state_second=1`; run 2 (`--no-cache`) `first` failure.
The default cache (`%LOCALAPPDATA%\lci\actions`, `~/.cache/lci/actions`) kept `state.txt` = `1` after the harness run.

Likely cause: `internal/cli/remote.go:48` (`RemoteAction{Root: r.Dir}`: steps run in the shared cache directory) and
`internal/remote/remote.go:489-522` (`treeSum`/`cachedIntact`: names and sizes only). Fix: run each job from a
per-run (or per-job) copy of the action, or make the cache directory read-only and hash the content in the marker.

Duplicate check: sankalphs/lci "remote action cache", "GITHUB_ACTION_PATH", "action_path": #44 (empty marker), #148
(CRLF copy, marker file), #45 (tool cache writes): related, not the same. Sathvikar01/lci: #645 (missing file
re-fetched, closed): the size-only sum is its fix; not this case. Note: a rerun of `zw-astate` through the harness
changes the default cache copy again (remove `<actions dir>/sankalphs/lci-difftest/<sha>` after it).

Worth an issue: yes (low-medium). Cleanup: I removed `<actions dir>/sankalphs/lci-difftest/e48fd7da...` (the changed
copy) from the default cache on both hosts.

---

## By design (documented, no issue)

- Notes for the orchestrator: `lci run` has no `--ref` flag (only `--tag`, `--pr`, `--event-file`, `--workflow-run`).
  `taskCmdRE` matched an env var named `GH` (`os.environ['GH']`) as the `gh` command and turned the task cache off for
  that job: a harmless false "off" (conservative), not filed.

- `actions/setup-*` `check-latest: true` is accepted with the note "check-latest is not applied"
  (`internal/shims/setup.go:458-465`); a cached older match wins (ADR 0073 order). Not a cache-key bug.
- A `workflow_run` replay (`--workflow-run`) keys the upstream payloads (`Replay.Key()`, `upstreamPayloads`).

- `run --failed` at a new commit runs only the jobs that failed in the last run: `ok=true` and `lci status` says
  "passed locally ... 1 job" while job `p` fails at the new commit (`fixtures/zw-cache`, scenario `failed`). Checked
  right after the `--failed` run, both hosts: `lci status --json` `local` = `ok: true, full: false, full_ok: false`.
  ADR 0097: the result is partial and the guard never posts a green status from it; the full run after it fails.
- `hashFiles` over an ignored file (scenario `hashignored`, `*.extra` in `.git/info/exclude`): stale `success:cached`,
  `--no-cache` fails. ADR 0037 "Consequences" (ignored files). The same file untracked and not ignored
  (`hashuntracked`): `cache.off=dirty-tree`, the leg runs and fails (correct). Both hosts.
- Ignored files, `hashFiles` over ignored files, host tools and the tool cache contents: ADR 0037 "Consequences".
  An untracked (not ignored) file that `hashFiles` would match makes the tree dirty (`git status
  --untracked-files=normal`, `internal/git/git.go:561-570`), so the cache is off: no stale hit.
- A remote action ref that cannot be resolved (network error, not "not found") falls back to the SHA saved in
  `<actions dir>/<owner>/<repo>/refs/...` and the run is marked offline (`internal/remote/remote.go:240-252`); a moved
  tag resolves again on every run (ZU: miss after a tag move).
- `lci` version: the key has `Binary: binaryID()` (`internal/cli/cmd_run.go:664`); a dirty build hashes the binary
  (ADR 0059). Read only, not run with another build.

## Checked with runs, keyed (no bug)

All: A2 `success:cached`, B1 executed and failed, B2 `--no-cache` failed. Windows and WSL identical.

| scenario | input changed | result |
|---|---|---|
| evfile | `--event-file` payload `pull_request.title` good → bad (same event, same merge SHA) | miss (`Replay.Key()` hashes the payload) |
| inputs | `--inputs {"mode":"good"}` → `bad` | miss |
| tag | `--tag zw-good` → `--tag zw-bad` (both at HEAD) | miss |
| event | `--event push` → `workflow_dispatch` | miss |
| secretfile | `--secret-file` value `ZW_S` good → bad: jobs reading `secrets.ZW_S`, `toJSON(secrets)`, `secrets[format('ZW_{0}','S')]`, a local reusable call with `secrets: inherit` | all miss and fail; job `vars` also runs again and passes (the secret HMAC is in every key of the run) |
| secretenv | `--secret ZW_S` with the env value good → bad | same |
| lcisecret | `.lci.yml` `secret_file: .zw-secrets` (ignored), file value good → bad | same |
| vars | `.lci.yml` (ignored) `vars.ZW_V` good → bad | job `vars` misses and fails; the secret jobs run again and pass (`.lci.yml` vars are in every key) |
| skip | `.lci.yml` `skip_jobs: [skip.yml/up]` added; `down` (`if: always()`) checks `needs.up.result` | `down` misses (needs result in the key) |
| needsnum | `up` outputs `github.run_number` (runs every time); `down` reads only `needs.up.outputs.n`, tests `= 1` | run 2: `down` misses and fails, `n=2` (needs outputs in the key) |

Note: the local call with `secrets: ZW_S: ${{ secrets.ZW_S }}` (explicit mapping) fails with the good value too: that
is #173 (call secrets mapping empty), already filed.

## Read in code, not run

| input | where it is keyed |
|---|---|
| `.lci.yml` `remote_actions` (not run) | the leg's remote step SHAs (`internal/runner/cache.go:213-220`); off: no SHAs |
| `.lci.yml` `os_policy`, `toolchains`, `isolate`, `hosted`, `reuse`, `shells.bash`, `env`, `vars` | `cacheInputs` |
| `actions_cache`, `parallel`, `memory_headroom`, `accept_skips` | do not change a leg's steps (actions/cache legs are never stored) |
| needs chain | needs results and outputs of each needed job (`cache.go:189-255`); artifact download legs are never stored (`internal/shims/artifact_shims.go:298-305`, Sathvikar01#108) |
| plain `--event pull_request` | payload has head ref/sha (commit) and base ref (`FilterBranch`), no local base SHA (`internal/runner/event.go:51-64`) |
| `--pr` | the PR is read from the API on every run (`internal/cli/replay.go:213`); the payload is in `Replay.Key()` |
| `github.actor` | set only from `--hosted` identity, which is keyed (`internal/runner/runner.go:499-501`) |

## Fixtures

| fixture | windows | linux |
|---|---|---|
| zw-cache | local only (zw_cache.py, 17 scenarios) | local only (same) |
| zw-task | local only (scenario task) | local only (same) |
| zw-min-taskwip | diffs: `lint` windows leg fail-fast order only (lci `--no-cache` = GitHub) | MATCH |
| zw-astate | diffs: `second` GitHub success, lci failure (`state_second` 0 vs 1): finding 5 | same |

GitHub runs: zw-min-taskwip https://github.com/sankalphs/lci-difftest/actions/runs/47726985163; zw-astate
https://github.com/sankalphs/lci-difftest/actions/runs/47726991298.

Refs made: only the harness branches `fx/zw-min-taskwip` and `fx/zw-astate` (no tags, no other branches in
sankalphs/lci-difftest). Local tags (`zw-good`, `zw-bad`, `broken`) exist only in the throwaway repos under the work dirs.
