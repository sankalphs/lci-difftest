# zc findings: PR #139 (perf/lean, ADR 0124) checkout paths, act copy regression

lci version (both sides): `lci 0.0.0-dev+5b2d0a9` (Windows), `lci 0.0.0-20261206211229-5b2d0a9df5d2` (WSL), commit 5b2d0a9.

Helpers (new, mine): `harness/zc_pub.py` (custom branch names, history with tags + `<name>-other` branch,
symlink/exec entries, `@NAME@` in workflows; falls back to u_pub for other fixtures) and `harness/zc_local.py`
(local setup of the clone before lci: pack-refs, symbolic-ref chain, detached tag, linked worktree, ignored/untracked
files; `twice: true` runs `lci run` two times in the same clone and compares the 2nd run, so the isolated slot is reused).
Run: `PYTHONIOENCODING=utf-8 python harness/zc_pub.py all <fixture>...`.

## 1. Reused isolated slot keeps git state of the last run: assume-unchanged/index version, bisect, rerere, linked worktrees

OS: both (windows, linux).

The stable slot (ADR 0122) scrub removes refs, config, hooks, info, logs and some *_HEAD files, but keeps
`.git/index` (with its flags and version), `.git/BISECT_*`, `.git/rr-cache`, `.git/worktrees/`. A step of the
last run of the same leg changes what the next run sees. On GitHub each run starts from a new clone.

Minimal workflow (`fixtures/zc-src-slot`, run as `zc-min-slot-git` with `--isolate`, two runs):

```yaml
name: slot
on: push
jobs:
  leg:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - name: git state at start
        run: |
          echo "DIFF::assume=$(git ls-files -v | grep '^[a-z]' | tr '\n' ' ')"
          echo "DIFF::index_version=$(git update-index --show-index-version)"
          echo "DIFF::bisecting=$(git status | grep -c 'bisect')"
          echo "DIFF::worktrees=$(git worktree list | wc -l | tr -d ' ')"
          echo "DIFF::rr_cache=$(test -d .git/rr-cache && echo yes || echo no)"
      - name: a step uses git
        run: |
          git update-index --assume-unchanged au.txt
          git update-index --index-version 4
          git bisect start
          git worktree add -q --detach "$RUNNER_TEMP/wt"
          git config rerere.enabled true && mkdir -p .git/rr-cache
```

Steps to reproduce: commit the workflow and `au.txt`, then `lci run --json --isolate --no-cache` two times.

Expected (GitHub, every run): `assume=''`, `index_version=2`, `bisecting=0`, `worktrees=1`, `rr_cache=no`.
https://github.com/sankalphs/lci-difftest/actions/runs/47705216391

Actual (lci, 2nd run, Windows and WSL): `assume='h au.txt '`, `index_version=4`, `bisecting=2`
(`git status` says "You are currently bisecting"; `git branch` shows "(no branch, bisect started on ...)"),
`worktrees=2` (a stale, prunable worktree), `rr_cache=yes` (rerere stays on without the config).
The full fixture `zc-iso` shows the same in every reused leg (default, depth0, depth2, sha, filter, nopersist,
noclean). The scrub handles everything else that the fixture tested: untracked/ignored files, staged files,
changed/deleted tracked files, symlink replaced by a file, chmod +x/444 (Linux modes), local config,
branches, tags, stash.
GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/47704750486

Likely cause: `internal/shims/fresh.go:650` `scrubClone`. The list at fresh.go:716 removes only config,
config.worktree, hooks, info, logs, packed-refs, FETCH_HEAD, ORIG_HEAD, MERGE_HEAD, CHERRY_PICK_HEAD,
REVERT_HEAD, refs. The index is kept on purpose (stat data), but `checkout --force` keeps the CE_VALID flag
and the index version of the kept entries. The scrubClone comment (fresh.go:642) promises "equal to a new
clone before the fetch, as far as a step can see it"; these four states break that. Not new in PR #139: checked by hand that `git reset --hard` keeps
`h` and version 4 too; it exists since the slots (ADR 0122). Possible fix: remove BISECT_*, rr-cache,
worktrees in the scrub (probably also rebase-merge/rebase-apply, sequencer, MERGE_MSG/MERGE_MODE/AUTO_MERGE:
not tested); when
`ls-files -v` shows a lower-case tag or the index version is not 2, do not reuse the slot (as slotLeftovers
does for skip-worktree, #914).

Duplicate check: none on sankalphs/lci ("assume-unchanged", "bisect", "rr-cache", "worktree prune", "scrub",
"index version", "slot"). Sathvikar01/lci: #853 "Isolated checkout can hide an edited file marked
assume-unchanged" (the source tree, not the slot), #914 (skip-worktree after sparse), #915 (submodules),
#916 (stash): same area, other state.

## 2. Isolated checkout ignores `filter:` (no partial-clone config)

OS: both.

```yaml
name: filter
on: push
jobs:
  leg:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
        with:
          filter: blob:none
      - run: |
          echo "DIFF::promisor=$(git config --get remote.origin.promisor || echo unset)"
          echo "DIFF::filter=$(git config --get remote.origin.partialclonefilter || echo unset)"
```

Steps to reproduce: `lci run --json --isolate --no-cache` (fixture `zc-min-co-filter`).

Expected (GitHub): `promisor=true`, `filter=blob:none`.
https://github.com/sankalphs/lci-difftest/actions/runs/47705222677

Actual (lci): `promisor=unset`, `filter=unset`. The leg passes; a step that reads the config (or runs
`git rev-list --filter-print-omitted`, or depends on lazy fetch) sees a normal clone.

Likely cause: `internal/shims/fresh.go:479` `sparseCheckout` sets `remote.origin.promisor` and
`partialclonefilter blob:none` only for `sparse-checkout:`; `checkoutFresh` never reads the `filter` input.
Low impact.

Duplicate check: none on sankalphs/lci or Sathvikar01/lci ("filter blob:none", "partialclonefilter",
"checkout filter").

## 3. Isolated checkout `ref: <branch>` fails when the clone has the branch only as `origin/<branch>`

OS: both.

A normal clone has the other branches only as remote-tracking refs. `ref: <branch>` then fails, also when the
branch points at the tested commit. GitHub checks out the branch. ADR 0086 says "a ref that the local clone
does not have fails"; here the clone has it (`git branch -a` lists `remotes/origin/zc-iso2-same`), and
"Fetch it first" does not help: a fetch updates only `origin/<branch>`.

```yaml
name: iso
on:
  push:
    branches: ['fx/**']
jobs:
  co:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
        with:
          ref: zc-iso2-same   # a branch at the tested commit, pushed, no local branch
      - shell: bash
        run: echo "DIFF::head_sym=$(git symbolic-ref -q HEAD || echo detached)"
```

Steps to reproduce: push the tested commit also to branch `X` (not checked out locally, so only
`origin/X` exists in the clone), `ref: X` in the workflow, `lci run --json --isolate --no-cache`.

Expected (GitHub): checkout passes, `head_sym=refs/heads/<branch>`, HEAD = tested commit.
Minimal fixture `zc-min-co-remote-branch` (`fixtures/zc-src-rb`, ref `zc-min-co-remote-branch-same`):
https://github.com/sankalphs/lci-difftest/actions/runs/47706181335 ; also
https://github.com/sankalphs/lci-difftest/actions/runs/47705818077 (zc-iso2 jobs `co-*-same`).

Actual (lci, 1st and 2nd run): checkout step fails:
`##[error]checkout: a branch, tag or commit with the name zc-iso2-same could not be found in the local clone`.
The same happens for a branch at another commit (`<name>-other` legs of zc-iso/zc-iso1): the leg fails
instead of the `unsupported:checkout-ref` gap that a tag at another commit gets.

Likely cause: `internal/shims/checkout.go:157-171` resolves `refs/heads/<ref>` and then `<ref>^{commit}`;
git rev-parse does not try `refs/remotes/origin/<ref>`. actions/checkout resolves a branch name through
`refs/remotes/origin/<ref>` (ref-helper.ts). Try `refs/remotes/origin/<ref>` before the error, and give a
branch at another commit the same gap as a tag.

Duplicate check: none on sankalphs/lci or Sathvikar01/lci ("could not be found in the local clone",
"remote-tracking checkout ref"). Close: #120 (depth 0 lacks origin/* branches), Sathvikar01#735 (branch/tag
name collision).

## Ruled out / no new bug

- Shared checkout with unusual refs (part 1): packed refs only, branch `fx/zc-uni/ünï/日本-x`, HEAD ->
  `refs/heads/zc-alias` -> branch (symbolic chain), linked worktree (`.git` file), detached HEAD at an
  annotated tag, ignored + untracked files at start: github.sha, GITHUB_SHA, `git rev-parse HEAD`, checkout
  `commit` output and `git status` all MATCH on both OS. The symref chain gives the real branch in github.ref
  (as GitHub). Detached: lci gives `GITHUB_REF=''` (local setup, not a GitHub case; markers ignored).
  Untracked/ignored files are visible in the shared workspace (design, shared tree).
- fastFetch (new clone, `zc-iso1`) and the scrubbed slot (`zc-iso`, 2nd run): HEAD, subject, `git log | wc -l`,
  shallow, branches, tags, `describe`, FETCH_HEAD lines, remote URL, file modes, CRLF (`.bat` eol=crlf), symlink,
  core.filemode/ignorecase all match GitHub for depth 1/2, sha ref, noclean, nopersist.
- Windows `core.symlinks=false` and the link as a plain file: a plain `git init` on this host writes
  `core.symlinks=false` (`git config --show-origin` -> `file:.git/config false`): the host cannot make symlinks.
  lci does not set the value itself. Same value in the 1st and the 2nd run, so the PR #139 slot fix holds.
  Environment.
- `filter:` (finding 2): no ADR mentions the input (grep of docs/DECISIONS.md).
- `ref: <tag>` of another commit: `unsupported:checkout-ref` (ADR 0086). `ref: <tag at the tested commit>`
  (zc-iso2 `htag`, tag fetch path, reused slot): HEAD, detached, describe, tags, log_n, shallow match; only
  `.git/FETCH_HEAD` has 2 lines (sha + tag) against 1 on GitHub (not visible to normal steps; not reported).
- depth 0: FETCH_HEAD 400 vs 14 lines, origin/* branches and tag set differ: #120/#121.
- Part 3 (act model/exprparser/schema copied into internal/act): r-anchors, r-blocks, v-mxiff, j-mx-ff, m-hash,
  i-reuse-types, c-reusable, i-reuse-graph, l-co-sparse-iso, u-sub-iso re-run as `zc-re-*`: reports equal to
  the old ones, except the `needs_keys` order in i-reuse-graph (random, #65). No regression.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| zc-pack | MATCH | MATCH |
| zc-uni | MATCH | MATCH |
| zc-symref | MATCH | MATCH |
| zc-wt | MATCH | MATCH |
| zc-detach | MATCH | MATCH |
| zc-dirty | MATCH | MATCH |
| zc-iso (2 runs, --isolate) | 147 diffs (finding 1, 2; tags/other ref ADR 0086; symlinks env; #120) | 128 diffs (same, no symlink env) |
| zc-iso1 (1 run, --isolate) | 104 diffs (finding 2; tag/other ref ADR 0086; symlinks env; #120) | 84 diffs (same) |
| zc-iso2 (2 runs, --isolate, + htag/same legs) | 196 diffs (findings 1, 2, 3; rest as zc-iso) | 174 diffs (same) |
| zc-min-slot-git | 5 diffs (finding 1) | 5 diffs (finding 1) |
| zc-min-co-remote-branch | checkout fails (finding 3) | checkout fails (finding 3) |
| zc-min-co-filter | 2 diffs (finding 2) | 2 diffs (finding 2) |
| zc-re-r-anchors | MATCH | MATCH |
| zc-re-r-blocks | MATCH | MATCH |
| zc-re-v-mxiff | MATCH | MATCH |
| zc-re-j-mx-ff | MATCH | MATCH |
| zc-re-m-hash | MATCH | MATCH |
| zc-re-l-co-sparse-iso | MATCH | MATCH |
| zc-re-u-sub-iso | MATCH | MATCH |
| zc-re-i-reuse-types | 5 diffs (same as old report) | 5 diffs (same) |
| zc-re-c-reusable | 7 diffs (same as old report) | 7 diffs (same) |
| zc-re-i-reuse-graph | 10 diffs (old ones; needs order #65) | 10 diffs (same) |
