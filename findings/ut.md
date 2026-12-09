# UT: lci reuse layers on main vs 5b2d0a9 (cold -> warm)

Result: no new bug. On main every reuse layer still gives the GitHub result: 0 conclusion or marker differences
in 12 result sets (2 builds x Windows/WSL x 2 fixtures, plus Windows `--isolate` for ut-npm and ut-snap), and no stale reuse after an
input change. One more layer is lost on main for the #595 root cause (ADR 0138 per-leg npm prefix): duplicate-legs after
setup-node. It is listed under Comment candidates, not as a new issue.

Builds: main = sankalphs/lci `origin/main` 4e2d132b9d88151fc4c059b7190f707b757056b1
(`lci 0.0.0-20261209030153-4e2d132b9d88`), built from a detached worktree `%TEMP%\ut-lci` (Windows `go build`,
`CGO_ENABLED=0 GOOS=linux`); base = installed 5b2d0a9 (Windows and WSL). origin/main had not moved since UO.

Fixtures (published with `findings/vz_tool.py publish`, 3 commits each):
- `fixtures/ut-reuse` (branch `fx/ut-reuse`: edd345cac0, 26ae23e597, 732656ee58) tests these layers:
  - leg cache: `legc`, a plain run plus a local composite action.
  - task cache: `task`, and `tasknode` (setup-node 22.23.5, `tools: [node]`).
  - duplicate legs: `dup` (plain run), `dupnode` (after setup-node), `dupgit` (after checkout).
  - setup-python fast venv: `venv` prints the template count before and after, checks for a template leak, and runs
    `pip install -r py/req.txt`.
  - Its `npm`/`npmhost` jobs use a local `.tgz` dependency. lci turns npm ci reuse off for that by design ("installs a
    copy of the local dependency ... whose files the key does not hold"), so this fixture gives no npm data.
- `fixtures/ut-npm` (branch `fx/ut-npm`: c6704315fb, fd7c6919b1, f8335cb308) tests npm ci reuse:
  - `.lci.yml`: `reuse: [npm-ci]`. The registry dependency `is-number` is 7.0.0 in c1 and c2, and 6.0.0 in c3.
  - Jobs: `npm` (setup-node 22, root dir) and `npmhost` (Windows only, host node, dir `h`).
- `fixtures/ut-snap` (branch `fx/ut-snap`: 44d9bacb3a, ff3e5bc7a4, e7b8f4e599): ut-npm with `reuse: [npm-ci-snapshot]`,
  run with `--isolate` (Windows only).
- c2 changes only README: no declared input and no npm input.
- c3 changes these inputs:
  - the declared input `tc/v.txt` (ok -> bad): `task` and `tasknode` fail;
  - the npm lock;
  - `py/req.txt` (iniconfig removed): `venv` fails;
  - `legc.txt`.

GitHub runs: ut-reuse c1 https://github.com/sankalphs/lci-difftest/actions/runs/48243397927,
c2 https://github.com/sankalphs/lci-difftest/actions/runs/48243446154,
c3 https://github.com/sankalphs/lci-difftest/actions/runs/48243495285;
ut-snap c1 https://github.com/sankalphs/lci-difftest/actions/runs/48245640319,
c2 https://github.com/sankalphs/lci-difftest/actions/runs/48245691585,
c3 https://github.com/sankalphs/lci-difftest/actions/runs/48245743277;
ut-npm c1 https://github.com/sankalphs/lci-difftest/actions/runs/48244141034,
c2 https://github.com/sankalphs/lci-difftest/actions/runs/48244190641,
c3 https://github.com/sankalphs/lci-difftest/actions/runs/48244246501.

Driver: `findings/ut_tool.py`. Commands: `win|linux <build> <fx> [lci args]` and `show <fx> [filter]`; compare with
`ut_tool.cmp(fx)`.
- One clone per build and host. Runs: c1 cold, c1 again, c2, c3, then c3 with `--no-cache`. Flags:
  `--os-policy strict --parallel 1`.
- Private `LCI_STATE_DIR`, `LCI_TOOL_CACHE` and `LCI_ACTIONS_DIR` per build: `%TEMP%\ut-<build>` and `/var/tmp/ut-<build>`.
  Node 22.23.5 was copied in from the shared tool cache.
- Results: `out/ut/<fx>/<build>-<host>[-isolate].json`.
- Logs:
  - `findings/out_ut_1.log` .. `out_ut_4.log`: Windows runs.
  - `out_ut_5.log`: WSL runs.
  - `out_ut_6.log`: Windows `--isolate`.
  - `out_ut_7.log`, `out_ut_8.log`, `out_ut_10.log`: GitHub fetch.
  - `out_ut_9.log`: Windows `--isolate` ut-snap.
- `findings/ut_mkdep.py` makes the `.tgz` dependency. `findings/ut_wslcheck.sh` checks the WSL environment.
  `findings/ut_wsltmpl.sh` prints the WSL template times.

## Layers: 5b2d0a9 vs main (same on Windows and WSL unless noted)

| layer | warm run that tests it | 5b2d0a9 | main 4e2d132b |
|---|---|---|---|
| leg cache (ADR 0037) | c1 again | all executed legs `success:cached` (Win 0.7 s, WSL 0.2 s) | same; also the leg with a local action (new push key, `cache.go` `readsEvent`) |
| task cache (ADR 0103) | c2 hit, c3 miss | c2 `hit: ... (2 input files unchanged)`; c3 `miss: 1 input file(s) changed: tc/v.txt`, job fails as on GitHub | same |
| task cache with setup-node, `tools: [node]` | c2, c3 | hit / miss | same |
| setup-python fast venv template (ADR 0080) | c2, c3 | template made once (`pipt_before` 0 -> 1), reused at c2 and c3; no installed package in the template; c3 `import iniconfig` fails as on GitHub | same |
| duplicate-legs, plain run (ADR 0072) | each run | leg b `success:duplicate` | same |
| duplicate-legs after checkout (per-leg git config, ADR 0139) | each run | leg b `success:duplicate` | same (`GIT_CONFIG_GLOBAL` is set in the step env, not in the env context) |
| duplicate-legs after setup-node | each run | leg b `success:duplicate` in c1, c2, c3 | never: both legs execute (Comment candidates, #595) |
| npm-ci after setup-node (ADR 0071) | c2 | reused: `npm ci did not run; node_modules in . is the result of an npm ci with the same inputs` | not reused. Windows: `npm ci is not reused: cannot find the version of npm at %TEMP%\lci-<n>\_lci\node\22.23.5-x64\npm.cmd`. WSL: no notice (#595) |
| npm-ci with the host node (Windows) | c2 | reused | reused |
| npm-ci after an input change | c3 | npm ci runs; 6.0.0 as on GitHub | same |
| `--isolate` stable slot + npm-ci (ADR 0122, Windows) | c2 | both npm ci reused | host-node npm ci reused; setup-node npm ci not reused (#595) |
| npm-ci-snapshot (ADR 0100), `--isolate` (Windows, `ut-snap`) | c2 | both restored from the snapshot (`node_modules in h is a copy of the npm ci snapshot 1b07e09826ab`), c3 new snapshot, 6.0.0 as on GitHub | host node: same (same snapshot ids `1b07e09826ab`, `8263a7007675`); setup-node: `npm ci snapshot is not used: cannot find the version of npm at ...npm.cmd` (#595) |
| leg cache + toolkit cache service (ADR 0139) | code | n/a | a leg whose node action used the cache store is not stored (`internal/runner/action.go:726`); no fixture run |
| remote action cache (ADR 0095) | - | covered by UD/UO (#571 still present; UO saw #572 fixed on main, the issue is still open) | not run again |

Template times: all files under `<tool cache>/_lci/pip` date from the c1-cold run on both builds and both hosts
(Windows main 06:26:51-06:27:16Z, WSL main 06:33:39-06:33:44Z); c2 and c3 did not write them.

Free commit memory was 3493 MB or more at every check; no waits were needed. No `lci-*` or `xk-*` dirs were left in
`%TEMP%` (listed before and after the runs).

## Fixtures run

| fixture | windows (main / 5b2d0a9) | linux (main / 5b2d0a9) |
|---|---|---|
| ut-reuse (5 runs each) | MATCH / MATCH | MATCH / MATCH |
| ut-npm (5 runs each) | MATCH / MATCH (also `--isolate`) | MATCH / MATCH |
| ut-snap (`--isolate`, 5 runs each) | MATCH / MATCH | not run |

## Other checks (code reading)

- Leg cache push key (main `internal/runner/cache.go` `pushKey`): `run` and `push` plan with the same code
  (`internal/cli/cmd_plan.go:330-352`), so a passed leg of `run` keeps the same key at `push` (ADR 0091). No finding.
- `internal/runner/reuse.go` and `internal/runner/snapshot.go` have no change between 5b2d0a9 and main. ADR 0138 does not
  mention reuse or duplicate legs.

## Comment candidates

- **#595** The same root cause also turns off `reuse: [duplicate-legs]` after setup-node. Seen on main 4e2d132b,
  both OS.
  - Fixture `fx/ut-reuse`, job `dupnode`: matrix `os` x `k: [a, b]`, `k` never read, steps
    `actions/setup-node@v4 (node-version: 22)` + one run step.
  - 5b2d0a9: leg b is `success:duplicate` in every run (c1, c2, c3; Windows and WSL).
  - main: both legs execute in every run.
  - The same job without setup-node (`dup`) and with only checkout (`dupgit`) still dedupes on main.
  - Cause: on main, setup-node adds two values that differ per leg: the per-leg bin dir under `RUNNER_TEMP` on PATH, and
    `NPM_CONFIG_PREFIX=<RUNNER_TEMP>/_lci/node/<version>-<arch>` (`internal/shims/toolchain.go:582-583`). `dupState`
    (`internal/runner/duplicate.go:201`) compares the env context and `lr.paths`, so two legs never compare equal.
  - setup-python legs never dedupe for the same reason (per-leg venv, UA notes). With 7344c279, setup-node now behaves the
    same way.
  - No wrong result, only lost reuse (both legs match GitHub).
  - Also on main: npm-ci reuse and npm-ci-snapshot with the host node still work, and so do the `--isolate` slot and the
    leg and task caches. Only reuse that follows setup-node is lost.

## Notes

- `ut-reuse` `npm`/`npmhost` use a local `.tgz` dependency, so lci logs `npm ci is not reused: package-lock.json installs a
  copy of the local dependency node_modules/ut-dep, whose files the key does not hold`. This happens on both builds and
  is design (ADR 0071). `ut-npm` uses a registry dependency instead.
- In `ut-reuse` the `npm` notice on Windows main is the `.tgz` notice, not #595's npm.cmd notice, because the `.tgz`
  check comes first.
- WSL has no host node, so `npmhost` is Windows only. On WSL, `tasknode` (`tools: [node]`, setup-node 22.23.5) hits at c2
  and misses at c3 as on Windows (the stored key parts were not read).
- The duplicate legs (`success:duplicate`) and cached legs print no markers. The GitHub comparison checks their
  conclusions only.
