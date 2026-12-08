# VV: actions/checkout (v4, v5) in depth

lci build: 5b2d0a9 (Windows `lci`, WSL `~/.local/bin/lci`). Fixtures run with `--isolate --parallel 1` unless noted
(shared legs: ADR 0040, checkout changes nothing). Source lines: `git show 5b2d0a9:internal/shims/fresh.go`.

Summary: 7 fixtures, 4 findings (1 SSH submodule URL, 2 timeout vs shim git, 3 lock files, 4 failed prepare not
recreated), 3 comment candidates (#69, #454, #147). Areas: submodules (depth, recursive, relative/SSH URLs, state),
re-checkout of a changed clone, composite checkout, PR refs, other repository, filter + sparse, global git config.

## 1. --isolate: checkout `submodules:` fetches a `git@github.com:` submodule over SSH; actions/checkout rewrites it to HTTPS, so GitHub passes and lci fails or hangs

- OS: both. Severity: medium (false red; on Linux with a terminal it hangs, see finding 2).
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/48116269409 (fixture vv-subssh). All 4 `ssh` legs
  (ubuntu/windows, `persist-credentials` default and `false`) check out `lib` (VERSION 1). The log of each shows
  `Setting up auth for fetching submodules` and
  `git config --global --add url.https://github.com/.insteadOf git@github.com:` (temporary global config, removed
  after the step). `persist-credentials: false` does not change that: `configureGlobalAuth()` runs for every
  `submodules:` checkout without `ssh-key`.
- lci Windows: the checkout step fails: `git -c protocol.version=2 submodule update --init --force --depth=1: exit
  status 1: ... Cloning into '.../lib'... Host key verification failed. fatal: Could not read from remote repository.`
  (host has no SSH access to github.com; with a working SSH key it would pass, so the result depends on the host).
- lci Linux (WSL, run from a terminal): `ssh` waits at the host-key prompt on the terminal (process state `S+` on
  the pty, foreground group of the harness) and the run never ends (finding 2).
- Minimal fixture: `fixtures/vv-subssh` (`.gitmodules` `url = git@github.com:sankalphs/lci-difftest.git`, gitlink
  `lib` = fx/yv-sublib1 b269fef8; publish with `python findings/xu_pub.py all vv-subssh`).
  ```yaml
  - uses: actions/checkout@v4
    with:
      submodules: true          # same with persist-credentials: false
  - run: test "$(cat lib/VERSION)" = 1
  ```
- Expected: as actions/checkout without `ssh-key`, the submodule update rewrites `git@github.com:` to
  `https://github.com/` (lci must not write the user's global config for it: `git -c url...insteadOf=` or
  `GIT_CONFIG_COUNT` would do). With `persist-credentials` (default true) GitHub also leaves `url.https://github.com/.insteadof` in each
  submodule's local config (vv-sub `*.cfg` markers).
- Likely cause: `updateSubmodules` (`internal/shims/fresh.go:458`) runs `git submodule update` with no insteadOf.
- Not fixed on main 554ce550 (no `insteadOf` in `internal/shims`).
- Duplicates: none found (`submodule ssh`, `insteadOf` on sankalphs/lci and Sathvikar01/lci). Related:
  Sathvikar01/lci#71 (submodules init).

## 2. --isolate: job timeout-minutes does not stop the checkout shim's git: lci kills only the direct child and waits for its children (hook, ssh) to close the pipe

- OS: both. Severity: medium (the timeout is the user's guard against hangs).
- Minimal repro (host-independent): `fixtures/vv-min-hang`, `python harness/difftest.py all vv-min-hang`.
  ```yaml
  hook:
    runs-on: ${{ matrix.os }}       # ubuntu-latest, windows-latest
    timeout-minutes: 1
    defaults: { run: { shell: bash } }
    steps:
      - uses: actions/checkout@v4
      - run: |
          printf '#!/bin/sh\nsleep 200\n' > .git/hooks/post-checkout
          chmod +x .git/hooks/post-checkout
      - uses: actions/checkout@v4      # git checkout runs the hook
  ```
  GitHub https://github.com/sankalphs/lci-difftest/actions/runs/48119244003: both `hook` jobs `cancelled` after
  64-65 s (17:31:13 to 17:32:17/18). lci (`--isolate --parallel 1`): the job is `cancelled:timeout` too, but the run
  takes 202.5 s (Windows) and 200.2 s (Linux): the step ends only when the hook's `sleep 200` exits. The other job of
  the fixture takes a few seconds.
- Second repro (vv-subssh, Linux, run from a terminal): `ssh` of a `git@github.com:` submodule (finding 1) waits at
  its host-key prompt forever. vv-subssh `ssh (ubuntu-latest, pc)` with `timeout-minutes: 4`, `lci run --isolate --parallel 1` in WSL from
  a terminal. At 17:17:42 lci starts `git -C <slot> -c protocol.version=2 submodule update --init --force --depth=1`;
  at 17:2x the direct git child is gone (killed at the timeout), but `git submodule--helper update`, `git
  submodule--helper clone`, `git clone --no-checkout --depth=1 ...` and `/usr/bin/ssh ... git-upload-pack` are still
  there (same process group as lci, `S+` on the pty) and `lci run` was still waiting at 17:29:03, 7 minutes after the
  job timeout. I killed the `ssh` process at 17:29:13; only then the leg ended as `cancelled:timeout` (lci run 700 s
  for a 4-minute job; the `nopc` leg then failed after 3 more `ssh` kills). GitHub: the job ends at its timeout
  (and never prompts: finding 1). Global git config, `~/.gitconfig` and `~/.ssh/known_hosts` unchanged (hashes).
- Likely cause: `gitOut` (`internal/shims/fresh.go:602`) uses `exec.CommandContext` with a `bytes.Buffer` for
  stdout/stderr and no `WaitDelay` and no process-tree kill (`internal/proctree` is used for steps,
  `internal/toolexec` sets `WaitDelay = 2s` for the same reason, per its source comment). `cmd.Wait` blocks until the grandchildren
  close the pipe. The shim git also has the terminal: `GIT_TERMINAL_PROMPT=0` does not stop `ssh` prompts
  (`GIT_SSH_COMMAND`/`ssh -o BatchMode=yes` would).
- Duplicates: #215 (kill at once, no SIGINT), #336 (cancel-timeout-minutes), #456 (FIFO summary past timeout), #208
  (closed; /dev/tty in steps). None covers a shim's git child tree. Fork: Sathvikar01/lci#514 (closed; same class in
  `internal/toolexec`: no process-tree kill), Sathvikar01/lci#498 (executor cancel race), Sathvikar01/lci#767 (docker shell
  lookup outlives the step timeout). Not fixed on main 554ce550: `internal/shims` has no `WaitDelay`.

## 3. --isolate: a second actions/checkout fails on a stale .git/index.lock or .git/shallow.lock; actions/checkout deletes both first (false red)

- OS: both. Severity: low (a step that leaves a lock file: a killed git, a crashed tool).
- Minimal repro: `fixtures/vv-min-lock` job `relock`, `python harness/difftest.py all vv-min-lock`; GitHub
  https://github.com/sankalphs/lci-difftest/actions/runs/48119231520: `again` = success for both locks on both OSes;
  lci = failure on both OSes.
  ```yaml
  steps:
    - uses: actions/checkout@v4
    - run: touch .git/index.lock        # or .git/shallow.lock
    - id: again
      continue-on-error: true
      uses: actions/checkout@v4
    - run: echo "DIFF::again=${{ steps.again.outcome }}"   # GitHub success, lci failure
  ```
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/48116287314 (fixture vv-reco), jobs `reco (*, lock)`
  and `reco (*, shlock)`: a step runs `touch .git/index.lock` (or `.git/shallow.lock`), the next
  `actions/checkout@v4` passes (no lock left, HEAD = GITHUB_SHA, branch `fx/vv-reco`).
- lci (both hosts): the second checkout fails.
  index.lock: `checkout: git reset --hard HEAD: exit status 128: fatal: Unable to create '<slot>/.git/index.lock': File exists.`
  shallow.lock: `checkout: git -c protocol.version=2 -c maintenance.auto=false fetch ... --depth=1 <repo> +<sha>:refs/remotes/origin/fx/vv-reco: exit status 128: fatal: Unable to create '<slot>/.git/shallow.lock' ...`
  (on Linux the clone is then left on a detached HEAD).
- Expected: `prepareExistingDirectory` (git-directory-helper.ts) runs `io.rmRF` on `.git/index.lock` and
  `.git/shallow.lock` first.
- Likely cause: the `sameClone` branch of `freshCheckout` (`internal/shims/fresh.go:123-139`) removes no lock files.
- Not fixed on main 554ce550 (no lock handling in `internal/shims`).
- Duplicates: none (`index.lock`, `lock file checkout`, `lock` on Sathvikar01/lci).

## 4. (low) --isolate: checkout fails when preparing the existing clone fails (unmerged index, clean: false); actions/checkout warns and recreates the clone

- OS: both.
- Minimal repro: `fixtures/vv-min-lock` job `unmerged` (run 48119231520 above): GitHub `again` = success and
  `app.txt` = `base`; lci `again` = failure and `app.txt` starts with `<<<<<<< HEAD`, both OSes.
  ```yaml
  steps:
    - uses: actions/checkout@v4
    - run: |
        g="git -c user.name=vv -c user.email=vv@example.invalid"
        $g checkout -q -b side; echo two > app.txt; $g commit -qam two
        $g checkout -q -; echo one > app.txt; $g commit -qam one
        $g merge side || true             # leaves UU app.txt
    - id: again
      continue-on-error: true
      uses: actions/checkout@v4
      with:
        clean: false
  ```
- GitHub (first seen): run 48116287314, job `reco (*, conflict_noclean)`: a step leaves a merge conflict (`UU app.txt`) and an untracked
  `leftover.txt`; `actions/checkout@v4` with `clean: false` logs the warning, deletes the workspace and clones again:
  step success, HEAD = GITHUB_SHA, `app.txt` = `base`, no `leftover.txt`, no `side` branch, 1 commit.
- lci (both hosts): `checkout: git checkout -q --detach: exit status 1: error: you need to resolve your current
  index first app.txt: needs merge`; the step fails and the clone keeps the conflict.
- Expected: any error while preparing the existing directory (detach, branch delete, clean, reset) makes
  actions/checkout recreate it (with a warning), not fail.
- Likely cause: `dropStaleRefs` and the clean/reset in the `sameClone` branch (`internal/shims/fresh.go:123-139,
  289`) return the git error. With `clean: true` (job `conflict_clean`) lci's `reset --hard` resolves the conflict
  first, so both pass.
- Not fixed on main 554ce550.
- Duplicates: none (`recreate` on both trackers). Same area as Sathvikar01/lci#906 (clean input).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| vv-sub (--isolate; 2 submodules, abs + relative URL; depth 1/0/2, nopc, recursive) | only cfg names: gc.auto in submodules (#69 comment), extraheader/insteadOf (no token, ADR 0082), core.symlinks (#69) | same + `d0` branch lists (repo moved between runs) | https://github.com/sankalphs/lci-difftest/actions/runs/48116256968 |
| vv-subssh (--isolate; SSH submodule URL) | finding 1 (fails) | finding 1 + 2 (hangs) | https://github.com/sankalphs/lci-difftest/actions/runs/48116269409 |
| vv-reco (--isolate; re-checkout after a step changed the clone; checkout in a composite) | findings 3, 4; cfg names (#69, #454 comment) | findings 3, 4; cfg names (same) | https://github.com/sankalphs/lci-difftest/actions/runs/48116287314 |
| vv-min-lock (--isolate) | findings 3, 4 (all 3 legs) | findings 3, 4 (all 3 legs) | https://github.com/sankalphs/lci-difftest/actions/runs/48119231520 |
| vv-min-hang (--isolate) | MATCH in conclusions; finding 2 (run 202.5 s for a 1-min job) | same (200.2 s) | https://github.com/sankalphs/lci-difftest/actions/runs/48119244003 |
| vv-misc (shared) | listed gaps only: `refs/pull/37/*` + `path:`, `repository:` other repo, composite `path:` (`unsupported:checkout-path`/`-other-repo`); sparse not applied (ADR 0040) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48118915082 |
| vv-misc-iso (--isolate) | `refs/pull/37/merge` and `/head` fail (ADR 0086: ref not in the local clone); other repo is a listed gap; #147 comment (`tree:0`) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48118925355 |
| fx/vv-prbase, fx/vv-prhead (test PR sankalphs/lci-difftest pull 37) | no workflows; PR refs for vv-misc | | |

## Comment candidates

- **#69** (fresh checkout git config): submodules too: GitHub runs `git submodule foreach 'git config --local gc.auto 0'`
  after a `submodules:` checkout; lci's submodule clones have no `gc.auto` (vv-sub `*.lib.cfg`, `*.rel.cfg`, both OSes).
- **#454** (worktreeConfig left set after sparse then plain): not only after a sparse checkout. Any second
  checkout of the same clone (`git sparse-checkout disable` in the `sameClone` branch, `fresh.go:138`) sets
  `extensions.worktreeconfig=true`, on both OSes (vv-reco `conflict_clean`, `hook`, `nested`, `refs`, `shlock` cfg markers;
  GitHub unsets it after its own `sparse-checkout disable`).

- **#147** (`filter:` ignored): with `sparse-checkout` the `filter:` input is ignored too. `filter: tree:0` +
  `sparse-checkout: src` gives `remote.origin.partialclonefilter` = `blob:none` in lci (`sparseCheckout`,
  `fresh.go:483`), `tree:0` on GitHub (the filter input wins over the sparse default). vv-misc-iso job `filt`, both OSes,
  https://github.com/sankalphs/lci-difftest/actions/runs/48118925355.

## Notes

- Findings 2-4 need an isolated leg (`--isolate`, `--hosted`, `isolate: true`); `lci push` isolates by default
  (ADR 0109), so they also hit `lci push`. Shared legs run no git fetch/checkout in the shim (ADR 0040).
- Finding 1 in a shared leg: `submodules: true` with an uninitialized SSH submodule is the listed gap
  `unsupported:checkout-submodules` (ADR 0040); not run separately.
- Global git config: `~/.gitconfig` (Windows), `git config --global --list` names (both hosts) and WSL `~/.gitconfig`
  (absent) had the same hashes before and after all vv runs. lci writes no global config (no `--global` /
  `safe.directory` writes in `internal/`). `~/.ssh/known_hosts` (Windows) not changed by the runs.
- Test PR: https://github.com/sankalphs/lci-difftest/pull/37 (fx/vv-prhead -> fx/vv-prbase), closed after the runs (branches kept).
  vv-misc reads `refs/pull/37/merge`, which GitHub may drop for a closed PR; reopen it to rerun.
- Rerun hazard: vv-subssh run from a terminal hangs its WSL leg (finding 1+2); kill its `ssh` to end it.
- WSL vv-subssh: I killed the hung `ssh` processes (4 in total) of my own harness session to end the leg.
- GitHub windows-latest quirk (not lci): in vv-reco `refs (windows-latest)` actions/checkout did not delete the local
  branch `extra` (no `git branch --delete` lines in its log); on ubuntu-latest it did. lci deletes it on both. Not reported.

## Checked and matching

- vv-sub (both OSes, `--isolate`): `git submodule status` lines (prefix, SHA, describe text), submodule VERSION,
  `rev-list --count`, `--is-shallow-repository`, detached HEAD, branch list (depth 1/2), tag count, origin URL
  (absolute and relative `../lci-difftest.git` resolved to the GitHub URL), `status --porcelain` (top and submodules),
  `submodule foreach` names, `.git/modules` names, for `fetch-depth` 1, 0, 2, `persist-credentials: false` and
  `submodules: recursive` on checkout v4 and v5. Planted `lib version 2` fails on both.
- vv-reco: re-checkout after `git remote set-url` + untracked file (recreated, file gone), after local branch/tag/commit
  (`refs`, Linux), with a `post-checkout` hook (runs on both), `path:` naming an existing file (fails on both),
  `path: sub` then a root checkout (`sub` removed), `conflict` with `clean: true`, a checkout inside a local composite
  action with `path: inner`, then with `path: ''` (root cleaned, junk removed).
- vv-misc (shared): every unsupported checkout is in `result.skipped` with its reason (`checkout-path` for `ref:
  refs/pull/37/*` + `path:` and for a composite's `path:`, `checkout-other-repo` for `repository: octocat/Hello-World`
  with and without `path:`). The `gaps` summary lists one reason per job and action id (the per-step list is complete).
- vv-misc-iso: a composite action's checkout with `path: inner` gives the same files as GitHub; `sparse-checkout`
  file list, `remote.origin.promisor`.
- Covered by earlier children, not repeated: `fetch-depth`/`fetch-tags` counts, `ref:` forms, tag refs, `clean:
  false`, `path:` forms and `..`, `set-safe-directory`, `persist-credentials` (YH, WK, #120, #121, #337-#341, #450),
  sparse cone/no-cone (WK, #452-#454), LFS (XU, #287), dirty-tree overlay (YV), slot state (ZC, #145).
  `show-progress` changes only the log.

## Ruled out

- Credential config names (`http.https://github.com/.extraheader`, `url.https://github.com/.insteadof` in submodules)
  missing in lci: no GITHUB_TOKEN secret given (ADR 0082 note), design.
- `ref: refs/pull/37/merge` / `refs/pull/37/head`: shared leg = listed gap, isolated leg = step fails (the local clone
  has no `refs/pull/*`; ADR 0086 "A ref that the local clone does not have fails the step. Fetch it first."). Design.
- `repository:` another repository: `unsupported:checkout-other-repo` in both modes (ADR 0040). Design.
- `vv-sub d0.*.branches`: the submodule is lci-difftest itself; other children push fx/* branches between the GitHub
  and lci runs.
