"""Build issues-zc.json from the child ZC findings (findings/zc.md)."""
import json

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'

slot_body = f"""## Problem

The stable `--isolate` slot (ADR 0122) scrub keeps git state that a step of the last run made. On GitHub each run starts from a new clone.

```yaml
jobs:
  leg:
    strategy: {{ fail-fast: false, matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    defaults: {{ run: {{ shell: bash }} }}
    steps:
      - uses: actions/checkout@v4
      - name: git state at start
        run: |
          echo "DIFF::assume=$(git ls-files -v | grep '^[a-z]' | tr '\\n' ' ')"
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

Steps: commit the workflow and `au.txt`, then run `lci run --json --isolate --no-cache` two times.

- Expected (GitHub, every run, {R}47705216391): `assume=''`, `index_version=2`, `bisecting=0`, `worktrees=1`, `rr_cache=no`.
- Actual (lci, 2nd run, Windows and WSL): `assume='h au.txt '`, `index_version=4`, `bisecting=2` ("You are currently bisecting"), `worktrees=2` (a stale, prunable worktree), `rr_cache=yes` (rerere stays on without the config). Fixture `zc-iso` shows the same in every reused leg ({R}47704750486).
- The scrub handles all other tested state: untracked/ignored files, staged and changed files, symlink replaced by a file, modes, local config, branches, tags, stash.

Likely cause: `internal/shims/fresh.go:650` `scrubClone`; the list at `:716` removes only config, config.worktree, hooks, info, logs, packed-refs, FETCH_HEAD, ORIG_HEAD, MERGE_HEAD, CHERRY_PICK_HEAD, REVERT_HEAD and refs. The index is kept on purpose (stat data), but `checkout --force` keeps the CE_VALID flag and the index version. The comment at `:642` promises "equal to a new clone before the fetch, as far as a step can see it". Not caused by PR #139: `git reset --hard` also keeps `h` and version 4.

Fix idea: also remove `BISECT_*`, `rr-cache`, `worktrees` (probably also `rebase-merge`, `rebase-apply`, `sequencer`, `MERGE_MSG`, `MERGE_MODE`, `AUTO_MERGE`; not tested). When `ls-files -v` shows a lower-case tag or the index version is not 2, do not reuse the slot, as `slotLeftovers` does for skip-worktree (Sathvikar01/lci#914).

Related: Sathvikar01/lci#853, #914, #915, #916."""

ref_body = f"""## Problem

In an `--isolate` leg, `actions/checkout` with `ref: <branch>` fails when the local clone has the branch only as `origin/<branch>` (the normal case for every branch other than the checked-out one). It fails even when the branch is at the tested commit. GitHub checks out the branch.

```yaml
on:
  push:
    branches: ['fx/**']
jobs:
  co:
    strategy: {{ matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - uses: actions/checkout@v4
        with:
          ref: zc-min-co-remote-branch-same   # pushed at the tested commit; no local branch
      - shell: bash
        run: echo "DIFF::head_sym=$(git symbolic-ref -q HEAD || echo detached)"
```

Steps: push the tested commit also to branch `X` (so the clone has only `origin/X`), use `ref: X`, run `lci run --json --isolate --no-cache`.

- Expected (GitHub, {R}47706181335; also {R}47705818077): checkout passes, `head_sym=refs/heads/<branch>`, HEAD = tested commit.
- Actual (lci, Windows and WSL): `##[error]checkout: a branch, tag or commit with the name zc-min-co-remote-branch-same could not be found in the local clone`. A fetch does not help: it updates only `origin/X`. For a branch at another commit the leg also fails, instead of the `unsupported:checkout-ref` gap that a tag at another commit gets (ADR 0086).

Likely cause: `internal/shims/checkout.go:157-171` resolves `refs/heads/<ref>` and then `<ref>^{{commit}}`; it does not try `refs/remotes/origin/<ref>`. actions/checkout resolves a branch name through `refs/remotes/origin/<ref>` (`ref-helper.ts`). Fix idea: try `refs/remotes/origin/<ref>` before the error, and give a branch at another commit the same gap as a tag.

Related: #120, Sathvikar01/lci#735."""

filter_body = f"""## Problem

```yaml
      - uses: actions/checkout@v4
        with:
          filter: blob:none
      - shell: bash
        run: |
          echo "DIFF::promisor=$(git config --get remote.origin.promisor || echo unset)"
          echo "DIFF::filter=$(git config --get remote.origin.partialclonefilter || echo unset)"
```

Steps: `lci run --json --isolate --no-cache`.

- Expected (GitHub, {R}47705222677): `promisor=true`, `filter=blob:none`.
- Actual (lci, Windows and WSL): `promisor=unset`, `filter=unset`. The leg passes, but a step that reads the config, runs `git rev-list --filter-print-omitted` or relies on a lazy fetch sees a normal clone.

Likely cause: `internal/shims/fresh.go:479` `sparseCheckout` sets `remote.origin.promisor` and `partialclonefilter blob:none` only for `sparse-checkout:`; `checkoutFresh` never reads the `filter` input. Low impact."""

issues = [
    {'key': 'zc1-slot-git-state', 'fx': 'zc-min-slot-git',
     'title': '--isolate: a reused slot keeps git state of the last run (assume-unchanged, index version 4, bisect, rr-cache, worktrees)',
     'body': slot_body},
    {'key': 'zc3-checkout-ref-remote-branch', 'fx': 'zc-min-co-remote-branch',
     'title': '--isolate: checkout ref: <branch> fails when the clone has only origin/<branch>, also at the tested commit',
     'body': ref_body},
    {'key': 'zc2-checkout-filter', 'fx': 'zc-min-co-filter',
     'title': '--isolate: checkout filter: blob:none ignored (no remote.origin.promisor / partialclonefilter) (low)',
     'body': filter_body},
]
json.dump(issues, open('issues-zc.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues))
