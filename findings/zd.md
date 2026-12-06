# zd: remote actions (repository actions with `remote_actions: true`)

lci: Windows `lci 0.0.0-dev+5b2d0a9` (5b2d0a9df5d2, windows/amd64); WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (linux/amd64).

Premise note: remote actions do NOT go through `internal/fetch` (System32 curl.exe). `internal/remote` resolves refs with
`git ls-remote` and downloads with `git init` + `git fetch --depth 1` + `git checkout` (`internal/remote/remote.go:424-485`,
runner `git.IsolatedRunner`). Only `internal/toolcache/release.go` (node/go downloads) and `internal/runner/identity.go` use
`internal/fetch`. So git, not the Go proxy rules, decides proxy behavior for action fetches. The curl path was tested by hand (see
"Hand tests").

Action library fixtures (published once with `difftest.py publish`, used as `sankalphs/lci-difftest/<dir>@fx/zd-actlib`):
`zd-actlib` (sha 85776bf552fd78daa9ce8cdc160aec03192a74dc: js16/js20/js24 node actions with pre/post, jsfail with
`post-if: failure()`, composite `comp` with run.sh, `yaml/action.yaml`, `req` with a required input, `noaction/`) and
`zd-actlib2` (`crlf`, `moved`). Both have a comment-only `.gitattributes`, like most action repositories.

---

## 1. Windows: remote action files get CRLF line endings (host core.autocrlf); GitHub keeps the repository bytes

- OS: windows
- lci version: 5b2d0a9 (Windows)
- Minimal workflow (`fixtures/zd-min-crlf`, `.lci.yml`: `remote_actions: true`). The action repository has no eol rules in
  `.gitattributes`; `crlf/data.txt` is `line1\nline2\n` (12 bytes):

```yaml
on: push
jobs:
  crlf:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - id: c
        uses: sankalphs/lci-difftest/crlf@fx/zd-actlib2
# crlf/action.yml (composite):
#   - shell: bash
#     run: echo "DIFF::crlf.data_sum=$(cksum < "$GITHUB_ACTION_PATH/data.txt" | tr -s ' ' '-')"
```

- Steps: `python harness/difftest.py all zd-min-crlf` (on a host where Git for Windows has the default system
  `core.autocrlf=true`: `C:/Program Files/Git/etc/gitconfig`).
- Expected (GitHub windows-latest): `crlf.data_sum=1776605154-12` (LF, 12 bytes).
  https://github.com/sankalphs/lci-difftest/actions/runs/47706606401/job/146262470624
- Actual (lci Windows): `crlf.data_sum=2644903368-14` (CRLF). Every text file in the cache copy has CRLF:
  `file %LOCALAPPDATA%/lci/actions/sankalphs/lci-difftest/85776bf…/comp/run.sh` → "with CRLF line terminators"
  (also `action.yml`, `js24/index.js`). In `zd-use`, `data_bytes` of every node and composite action is 9 on lci
  Windows, 6 on GitHub. WSL lci matches GitHub.
- Impact: any action that reads, hashes, copies or applies its own text files (templates, config, patches, checksums)
  sees other bytes than on GitHub. Git Bash tolerates CRLF in `.sh` scripts, so `bash $GITHUB_ACTION_PATH/x.sh` still
  ran (no step failure seen); a stricter consumer (e.g. `git apply` of a shipped patch, sha check) would fail.
- Likely cause: `internal/remote/remote.go:456-461` `download`: `git checkout -q --detach <sha>` runs with the host git
  config, so the system `core.autocrlf=true` converts LF to CRLF. GitHub downloads a tarball (no conversion). Fix idea:
  `-c core.autocrlf=false -c core.eol=lf` (or read the tree with `git archive`). The cached commit directory is reused, so
  existing caches keep CRLF.
- Duplicates: none for remote actions. Searched "autocrlf", "CRLF remote action", "line endings action" in sankalphs/lci
  and Sathvikar01/lci. Related only: sankalphs/lci#69 (fresh checkout git config), Sathvikar01/lci#306 (--isolate worktrees
  inherit core.autocrlf=true).

## 2. `uses: owner/repo@refs/heads/<branch>` / `@refs/tags/<tag>` (and `heads/…`, `tags/…`) is skipped (remote actions and shims); GitHub runs it

- OS: both
- lci version: 5b2d0a9
- Minimal workflow (`fixtures/zd-min-refs`, `remote_actions: true`):

```yaml
on: push
jobs:
  refs_tags:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - id: x
        uses: actions/hello-world-javascript-action@refs/tags/v1.1
      - if: always()
        shell: bash
        run: echo "DIFF::refs_tags.outcome=${{ steps.x.outcome }}"
# same for @refs/heads/fx/zd-actlib, @heads/fx/zd-actlib, @tags/v1.1
```

- Steps: `python harness/difftest.py all zd-min-refs`; or `lci plan --json` in a clone of `fx/zd-min-refs`.
- Expected (GitHub): all four forms run. Log: `Download action repository 'actions/hello-world-javascript-action@refs/tags/v1.1'
  (SHA:ad41a6c2…)`; outcome `success`; `GITHUB_ACTION_REF=refs/heads/fx/zd-actlib` (as written).
  refs/tags: https://github.com/sankalphs/lci-difftest/actions/runs/47706617003/job/146262504252
  refs/heads: https://github.com/sankalphs/lci-difftest/actions/runs/47706617003/job/146262503936
  heads/: https://github.com/sankalphs/lci-difftest/actions/runs/47706617003/job/146262504206
  tags/: https://github.com/sankalphs/lci-difftest/actions/runs/47706617003/job/146262504212
- Actual (lci, Windows and WSL): step `skipped`, `skip:remote-action-unavailable`, note
  `actions/hello-world-javascript-action@refs/tags/v1.1: no tag or branch of that name` (same for the other forms).
  Outcome marker `skipped`; the run lists a gap.
- Likely cause: `internal/remote/remote.go:424-441` `resolve` asks `git ls-remote` only for `refs/tags/<ref>`,
  `refs/tags/<ref>^{}` and `refs/heads/<ref>`, so `refs/tags/v1.1` becomes `refs/tags/refs/tags/v1.1`. GitHub resolves the
  ref like `git rev-parse` (full ref names and `heads/`/`tags/` prefixes too).
- Shims too: `uses: actions/checkout@refs/tags/v4` (job `shim_refs_tags` in zd-min-refs) runs on GitHub
  (https://github.com/sankalphs/lci-difftest/actions/runs/47707396477/job/146264990400, windows: …/job/146264990419);
  lci (both OSes) marks the step `unsupported:invalid-step`, note `ref not found: actions/checkout@refs/tags/v4: no tag or
  branch of that name`, outcome `skipped`, gap. ADR 0116's check (`Fetcher.Verify`) uses the same `resolve`.
- Duplicates: none. Searched "refs/heads remote", "refs/tags", "remote-action-unavailable".

## 3. A remote action under `if: false` with a ref GitHub cannot resolve is no gap; GitHub fails the job (and: missing ref/repo/short SHA leave the job green)

- OS: both
- lci version: 5b2d0a9
- Minimal workflow (`fixtures/zd-min-notfound`, `remote_actions: true`):

```yaml
on: push
jobs:
  missing-ref:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/hello-world-javascript-action@zd-no-such-ref
      - run: echo "DIFF::missing_ref.after=ran"
  missing-ref-if-false:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::if_false.before=ran"
      - if: false
        uses: actions/hello-world-javascript-action@zd-no-such-ref
```

- Steps: `python harness/difftest.py all zd-min-notfound` (wider set: `zd-err`).
- Expected (GitHub): the job fails in "Set up job" before any step runs, also with `if: false` and with
  `continue-on-error: true`: `##[error]Unable to resolve action `actions/hello-world-javascript-action@zd-no-such-ref`,
  unable to find version `zd-no-such-ref``.
  https://github.com/sankalphs/lci-difftest/actions/runs/47706621534/job/146262517576 (missing-ref),
  https://github.com/sankalphs/lci-difftest/actions/runs/47706621534/job/146262517871 (if: false).
  Other texts (zd-err, run https://github.com/sankalphs/lci-difftest/actions/runs/47706162842): missing repo
  `Unable to resolve action sankalphs/zd-no-such-repo, repository not found`; short SHA `the provided ref `ad41a6c` is the
  shortened version of a commit SHA, which is not supported. Please use the full commit SHA …`; unknown 40-hex SHA
  `unable to find version`; subdir without action file `Can't find 'action.yml', 'action.yaml' or 'Dockerfile' for action …`.
- Actual (lci, Windows and WSL): the step is `skipped` (`skip:remote-action-unavailable`; no action file:
  `unsupported:remote-action-missing`), the steps before and after it run, the job concludes `success`, `lci run --json`
  exits 0 with `ok: true` and lists the step under `gaps`.
  **The `if: false` case lists NO gap** (`out/zd-err/*.json` `gaps` has `coe` but not `iffalse`; same in zd-min-notfound),
  so `lci push` can post a green status for a commit whose job always fails on GitHub. This part is the real bug.
- lci notes (`lci plan --json` in a clone of `fx/zd-err`), Windows and WSL:
  - missing ref, short SHA (`@ad41a6c`, `@85776bf`): `…: no tag or branch of that name` (no short-SHA message).
  - missing repo: Windows (GCM credentials) `cannot resolve the ref: git ls-remote … exit 128: remote: Repository not found.`;
    WSL (no credentials) `cannot resolve the ref: … fatal: could not read Username for 'https://github.com': ter[minal prompts disabled]`.
    Both are treated as "cannot ask the server", so a saved ref of a deleted repo would be used offline.
  - unknown 40-hex SHA: `git fetch -q --depth 1 --no-tags -- … exit 128: fatal …`.
  - no action file: `unsupported:remote-action-missing`, no note.
- Design check: a shim with a missing ref (`actions/checkout@zd-no-such-ref`, ADR 0116) behaves the same in lci by hand
  (`unsupported:invalid-step` gap, job `success`, `ok: true`). So the green job for a step that runs is ADR 0093/0116 design
  (gap blocks `post`/`push` under ADR 0090). Report only the `if: false` part as a bug; the rest is a design question
  (GitHub fails all these jobs; the gap id is per action, so `accept_skips` for an action also hides a bad ref).
- Likely cause: `internal/planner/steps.go:186-191` `remoteAction` maps every `Remote` error to
  `ReasonRemoteActionUnavailable`; only `checkRefs` (`internal/cli/remote.go:62`) distinguishes `remote.ErrNotFound`. A step
  with `if: false` is not resolved or listed as a gap, but GitHub resolves every `uses:` of the job in "Set up job".
- Duplicates: none. Searched "remote action not found", "remote-action-unavailable", "short SHA". Nearest:
  Sathvikar01/lci#822 (offline long ref, different), Sathvikar01/lci#519 (checkout short SHA, different).

## 4. lci's cache marker `.lci-fetched` is visible in the root of every remote action repository

- OS: both
- lci version: 5b2d0a9
- Workflow: `fixtures/zd-use` (a node action lists `readdirSync(path.resolve(__dirname, '..'))`; a composite runs
  `ls -A "$GITHUB_ACTION_PATH/.."`).
- Expected (GitHub): `.gitattributes,comp,difftest.json,js16,…` https://github.com/sankalphs/lci-difftest/actions/runs/47706157582
- Actual (lci): `.gitattributes,.lci-fetched,comp,difftest.json,js16,…` (the file holds the commit and the tree sum).
- Impact: low. An action that lists, archives or hashes its own directory (or a root-level action, where the marker is in
  `GITHUB_ACTION_PATH` itself) sees an extra file. An action that writes into its directory can also damage the marker
  (ADR 0093: actions that write to their directory change the shared cache copy).
- Likely cause: `internal/remote/remote.go:473` writes `fetchedMarker` into the commit directory itself.
- Duplicates: sankalphs/lci#44 is about an empty marker (different). Low priority; may be accepted design.

## Note (no new issue): node12/node16 actions run on node 12/16 in lci; GitHub forces node24

`actions/hello-world-javascript-action@v1.1` (`using: node12`): lci downloads node 12.22.12 into the shared tool cache and
runs it; GitHub runs it on node 24 (`##[warning]Node.js 20 is deprecated. The following actions target Node.js 20 but are
being forced to run on Node.js 24: … actions/hello-world-javascript-action@v1.1 …`). Our `js16` action: GitHub
`node_major=24`, lci `16`. Same mapping problem as sankalphs/lci#62 (node20 forced to node24); add node12/node16 there.

---

## Ruled out / matched

- Matched on both OSes: tag, branch, full SHA, upper-case full SHA, mixed-case `Owner/Repo` (`GITHUB_ACTION_REPOSITORY` as
  written on both), `owner/repo/subdir@ref`, `action.yaml`, composite outputs, input defaults with expressions
  (`push-true`), missing `required` input (no error on both, value empty, `INPUT_MUST` unset), unexpected input, `pre:`
  state into main/post, `post-if: failure()`, a planted failing node action (exit 3), `./` inside a remote composite (both
  resolve against the workspace: `inner_from=consumer`), a renamed repository (`nick-invision/retry@v3` → nick-fields/retry,
  runs on both), a branch that moved between runs (`zd-min-moved`: version 1, then 2 on both after republish).
- `GITHUB_ACTION_PATH` is empty in node actions on GitHub too (matched). Node action inside a composite: #64, #62.
- `actions/github-script` fails locally with `Input required and not supplied: github-token` because `github.token` is
  empty locally (environment gap); with `github-token: not-used` it matches (`zd-pub2`).
- `zd-pub2` exit-code diff `[7]`: retry action logs differ; outcomes and outputs match (harness noise).
- `zd-use/planted`: lci lists `Pre Run` after the main steps in the result step list; the markers show it ran first
  (listing only).

## Coverage notes

- Tag move: not tested (the brief allows no tag push). A branch move was tested instead (`zd-min-moved`, MATCH).
- "Same action in 3 legs at once": the first `zd-use` run was cold (new `zd-actlib` commit) and 3 jobs × legs used `js24`
  at once in one lci process (one fetch, ADR 0099); the cross-process race was tested by hand (below).
- Tool cache side effect: the `node12` action made lci download node 12.22.12 into the shared tool cache on BOTH hosts
  (`%LOCALAPPDATA%\lci\toolcache\node\12.22.12`, `~/.cache/lci/toolcache/node/12.22.12`). I did not remove it.
  Action caches now also hold `sankalphs/lci-difftest` (zd-actlib, zd-actlib2) and `actions/hello-world-javascript-action`.

## Hand tests (no GitHub counterpart; Windows host, scratch `LCI_ACTIONS_DIR`, `--job plain` of `zd-min-refs`)

- Download race: two `lci run` processes at once on one empty `LCI_ACTIONS_DIR`: both pass, both `cached: false`, one
  commit directory, no `fetch-*` temp directory left.
- Cache reuse: second run `cached: true`.
- `HTTPS_PROXY=http://127.0.0.1:9`: warm cache → runs with `offline: true` (no gap); cold cache → step skipped,
  `skip:remote-action-unavailable` gap (ADR 0093). With `NO_PROXY=github.com` → fetch works. (git reads these variables.)
- curl.exe path: `LCI_TOOL_CACHE=<scratch> HTTPS_PROXY=http://127.0.0.1:9 lci tools install node@14` → `env.download_failed`,
  `curl: (7) Failed to connect to nodejs.org:443 over proxy 127.0.0.1`; with `ALL_PROXY` (dead) + `NO_PROXY=nodejs.org` →
  installs 14.21.3 (ALL_PROXY ignored, as Go does). No issue.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| zd-actlib, zd-actlib2 | library (published only) | library |
| zd-use | diffs: F1 (data_bytes), F4, node majors (#62/#64), github-script token gap | diffs: F4, node majors (#62/#64), github-script token gap |
| zd-err | diffs: F2, F3 | diffs: F2, F3 |
| zd-min-crlf | F1 | MATCH |
| zd-min-refs (run twice; 2nd adds shim_refs_tags) | F2 | F2 |
| zd-min-notfound | F3 | F3 |
| zd-min-moved (run twice, before and after the branch move) | MATCH | MATCH |
| zd-pub2 | MATCH (exit-code noise only) | MATCH (exit-code noise only) |
