# TP findings: re-check of closed issues #32-#165 on lci main 4b225af1

lci: main `4b225af1` (Windows `%TEMP%\tp-bin\lci.exe`, WSL `/tmp/tp-bin/lci`, built from a detached worktree,
`lci 0.0.0-20261209074303-4b225af1925b`). Before: the installed `lci 0.0.0-dev+5b2d0a9` (Windows) and
`lci 0.0.0-20261206211229-5b2d0a9df5d2` (WSL).

Method:
- Scope: the closed sankalphs/lci issues #32-#165 that the difftest campaign filed (findings/filed.json,
  findings/issues-*.json). Skipped: issues closed as not planned or duplicate, and issues that the campaign did not file.
- For each issue: the fixture from the issue body and comments. It is run with the main build on the OSes that
  the issue names, with a private `LCI_STATE_DIR`/`LCI_TOOL_CACHE`/`LCI_ACTIONS_DIR` (`D:\tp-state`,
  WSL `/var/tmp/tp-state`), `--os-policy strict --no-cache --parallel 1` plus the fixture's `lci_args`. The result
  is compared with the recorded GitHub run (`out/<fixture>/gh.json`) by `harness/difftest.py compare`. GitHub was not re-run.
- Driver `findings/tp_tool.py` (copy of uo_tool.py; `--base` runs 5b2d0a9 with its own private state;
  `--u`/`--zc` run the multi-commit fixtures; `--force` runs the excluded special fixtures; `TP_URL` runs a local clone).
  Results: `out/tp-main[-rN]/<fixture>/`, base: `out/tp-base/<fixture>/`. `findings/tp_rep.py` lists the remaining
  diffs. Other drivers: `tp_disp.py` (dispatch cases), `tp_pr.py` + `tp_pr_local.py` (PR replays from
  `refs/pull/N/head` and the merge sha), `tp_wr.py` (workflow_run replays), `tp_annot.py` (annotations).
  Logs: `findings/out_tp_1.log` ... `out_tp_14.log`.
- These known harness artifacts are not counted:
  - the reusable-call umbrella row (`call`, only in lci);
  - other-OS legs skipped under strict policy (needs-skipped rows, other-OS fail-fast `cancelled`);
  - lci exit code -1, which local.py drops;
  - a lci config error when every workflow file of the fixture is invalid (GitHub: no jobs);
  - a job that GitHub fails before it starts has no GitHub check run, but lci shows a failed job row.
- Host: free commit memory was often under 2 GB, because 3 other children ran at the same time. Every intermittent diff was run again.

## Summary

Each checked issue is in one bucket. "Fixed (gap)" means that lci now reports a declared gap where GitHub fails;
the run still differs from GitHub without `--strict`.

| bucket | count | issues |
|---|---|---|
| fixed | 115 | all issues in "Checked and matching" that are not listed below |
| fixed (gap) | 3 | #50, #77, #141 |
| partly fixed | 9 | #36, #55, #59, #70, #71, #89, #104, #121, #129 (see Comment candidates) |
| not fixed | 0 | - |
| regression | 1 | #161 (finding 1; its other fixtures match) |
| not checked | 1 | #143 (the fixture writes into `%ProgramFiles%\Git`) |

Out of scope in #32-#165: #45, #99 and #127 are open; #139 and #140 are pull requests.

## 1. (regression) Toolkit cache: a cache under the per-job RUNNER_TEMP is saved but not found in a later job (version differs); setup-deno's restore job now fails

- Issue: #161 (closed). Fix commit `045e0a76` (feat(shims): serve the toolkit cache service to node actions).
- OS: both. Fixture `zi-min-toolkit-cache` (branch fx/zi-min-toolkit-cache, sha 57da75c7). `.lci.yml` `remote_actions: true`.
- Workflow (from #161): job `save` sets `DENO_DIR=$RUNNER_TEMP/denodir`, runs `denoland/setup-deno@v2` with
  `cache: true, cache-hash: ${{ github.sha }}`, and writes `$DENO_DIR/zi-marker.txt`. Job `restore` (`needs: save`)
  does the same setup, then prints `DIFF::restore.marker=this-run` when the marker file is there.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47712179029): the restore job logs
  `Cache key used: ...`, `restore.marker=this-run`, job success (both OSes).
- Before (5b2d0a9, `out/tp-base/zi-min-toolkit-cache`): no cache service. `restore.marker=missing`, but every step
  passes: restore job **success** (both OSes).
- Actual (main 4b225af1, `out/tp-main/zi-min-toolkit-cache`):
  - The save job's post step saves: `Cache saved with key: "deno-cache-Windows-X64-save-57da75c7..."`.
  - The restore job asks `GetCacheEntryDownloadURL` for the restore key `deno-cache-Windows-X64`. The response is
    `"ok": false`, and the log says `Cache not found for version 48cf1182... of keys: ...`.
  - The save used version `e46e0fe3...`.
  - The two jobs searched different paths: `%TEMP%\lci-1445823308\denodir` (save) and
    `%TEMP%\lci-4123070922\denodir` (restore). lci gives each job its own `RUNNER_TEMP`, and `@actions/cache`
    hashes the paths into the cache version.
  - Then the restore job's `Post Run denoland/setup-deno@v2` fails:
    `::error::Error: Path Validation Error: Path(s) specified in the action for caching do(es) not exist, hence no cache is being saved.`
  - Result: restore job **failure**, exit code [1], `restore.marker=missing`, on both OSes.
- On GitHub `RUNNER_TEMP` is the same path in every job of a runner image (`D:\a\_temp`, `/home/runner/work/_temp`).
  So a path under `RUNNER_TEMP` gives the same version in all jobs.
- Likely cause: the lookup of 045e0a76 (`internal/shims/results_cache.go:100`, `Caches.lookup(req.Key,
  toolkitVersion(req.Version), req.RestoreKeys)`) matches the key or a restore-key prefix together with the version.
  The restore key `deno-cache-Windows-X64` is a prefix of the saved key, so the prefix matches. The version does
  not match: `@actions/cache` makes it from the absolute cache paths, and these differ per job in lci. I did not
  check whether the lci `actions/cache` shim (ADR 0082) has the same problem. Possible fixes: give the version a path that is the same for all jobs (for example, map the job's
  `RUNNER_TEMP` and workspace prefixes to fixed names before the hash), or let a lookup with another version match
  when only the path prefix differs.
- Repro: `git clone -b fx/zi-min-toolkit-cache https://github.com/sankalphs/lci-difftest && cd lci-difftest`,
  then `lci run --json --os-policy strict --no-cache`. Read the `restore` job and the `Post Run denoland/setup-deno@v2` log.
- Severity: medium. Toolkit-cache actions that cache a path under `RUNNER_TEMP` (or another per-job path) never
  restore across jobs. setup-deno's post step then fails a job that passed in 5b2d0a9 and on GitHub. A path that is the same in
  every job (for example under the home directory) should not be affected; I did not test that. `Swatinem/rust-cache`
  (`zj-min-rust-cache`) and `ux-min-acturl` match GitHub.

## Fixtures

No new fixture branches. Local variants and scratch (all deleted at the end):

| what | branch / source | windows | linux | GitHub reference |
|---|---|---|---|---|
| all fixtures of the issues | fx/<fixture> (out/<fixture>/meta.json sha) | tp_tool.py batches 1-6 | same | out/<fixture>/gh.json |
| tp-ykeys | local clone of fx/y-keys minus `k-inh-req-none.yml` (commit cdcdc632, not pushed) | `TP_URL` | `TP_URL_WSL` | y-keys gh.json minus that file |
| PR replays #75-#77 | `refs/pull/{9,10,11}/head` + recorded merge shas (PRs closed, branches deleted) | `--event-file` recorded payload; head branch for #75 | `--event-file` | out/k-min-*--pr/gh.json |
| #113 / #160 | scratch repo `%TEMP%\tp-scr\ev` (rd.yml `repository_dispatch: types [q-rd]`, sch.yml 2 crons) | `--event-file`, `--event repository_dispatch`, `--event schedule` | - | issue bodies (run 47666543697 for #113) |
| #44 | b-min-remote-cache action entry, marker and action.yml cut short (`%TEMP%\tp-scr\tp44.sh`) | - | tp44.sh | issue body |

## Comment candidates

- **#161** main 4b225af1: see finding 1. The toolkit cache is now served, but a setup-deno cache under
  `$RUNNER_TEMP` saved in job `save` misses in job `restore` (cache version differs by the per-job RUNNER_TEMP).
  The restore job's post step fails, so the job is a failure (5b2d0a9: success). Both OSes.
- **#36** main 4b225af1: `vh-min-callout` job `skipout`, case `skip_all`. A call whose callee jobs are all skipped
  gives outputs `{}`. GitHub gives `{ "lit": "literal", "o": "x-" }`. Both OSes, same as 5b2d0a9. The `objout` and
  `outerr` cases of that fixture are fixed.
- **#55** main 4b225af1: `yn-min-java` setup-java `java-package: bogus` still passes on both OSes. GitHub fails.
  The Linux leg lists a `failure:version-mismatch` gap. The Windows leg lists no gap, so the difference is silent there.
- **#59** main 4b225af1: `yz-min-ctxloc` `loc_<os>` is still `true|true|true` on both OSes. GitHub gives
  `false|false|true`. It was already commented for d3dfd14b. It is not fixed on 4b225af1.
- **#70** (low) main 4b225af1: the call with a wrong input type is now refused at load and the error names
  `caller.yml`, but it gives line 4 (the job line). GitHub gives line 8 (the `with:` value).
- **#71** main 4b225af1: `i-reuse-callmatrix2`. The strategy part is fixed (`1|true`). In a callee job with no
  matrix, `toJSON(matrix)` is `{}`. GitHub gives `null` (`inner_1`, `inner_2`, `inner_3`, both OSes).
- **#89** main 4b225af1: `n-min-wd-empty`. `empty_ctx` is fixed. `working-directory: ${{ '' }}` (`empty_lit`) still
  gives `job-default` on both OSes. GitHub gives `workspace-root`.
- **#104** main 4b225af1:
  - `yw-ifx1`: `ifx14.yml` (`if: ${{ '' }}`) is fixed.
  - `ifx12.yml` (`if: ' '`) and `ifx13.yml` (`if: ${{ ' ' }}`) are still refused at load: `Failed to parse:
    unexpected end of input while parsing variable access, ... (column 13)`. GitHub runs job `j` (success), both OSes.
  - `ul-min-empty`: a composite step `if: ~` (`cif`) still fails on both OSes. GitHub runs it as `success()`.
- **#129** (low) main 4b225af1: `y-keys` `k-conc-cip-num.yml` (workflow `concurrency.cancel-in-progress: ${{ 1 }}`).
  GitHub fails the run with no jobs. lci now detects it and gives GitHub's text (`concurrency: cancel-in-progress
  gives the number "1", not a Boolean; GitHub fails it: Unexpected value '1'`), but it marks both jobs
  `skipped skip:if-false`, not failed, and the file is not in `invalid_workflows`. WSL run, `out/tp-main-v2/tp-ykeys`.
- **#121** (low) main 4b225af1: `yh-min-depth` leg `inf` (`--isolate`). The checkout step fails on both GitHub and
  lci (outcome `failure`). After it, GitHub gives `shallow=false`; lci gives an empty value (no repository). Both OSes.
  The `twotags` part (main: no tags, GitHub `T-ahead T-head T-light`) is already commented on 4b225af1.

## Notes

- **#74, not a confirmed regression.** `h-min-startb` control `sb4`: a plain `Start-Process` pwsh child
  (new console, sleeps 40 s, then appends `done`). In 1 of 8 main runs it gave `sb4=started`. GitHub, 5b2d0a9
  and the other 7 main runs gave `started+done` (`out/tp-main[-r2..r8]/h-min-startb`). The check step sleeps
  50 s, so a pwsh start that takes more than about 10 s under low commit memory also gives this result. The run
  logs were pruned from the state, so the cause is not known. Candidate area if it comes back: 4604a094
  (`proctree.KillDescendants` after the 5 s WaitDelay, ADR 0140). The #74 body cases sb1-sb3 are fixed.
- **#49 / y-keys.** On main, `y-keys` stops the whole run with `config.workflow_invalid`:
  `k-inh-req-none.yml:13: job call: secret Y_NEEDED is required, but not provided while calling`. GitHub fails
  only that file (`startup_failure`). This is open #639 (a call refused at plan time stops the whole run). #49
  itself is fixed (`e-min-invalid-other`, `xa-min-jobname-expr`). To check #129 and #131, I ran a local clone
  without that file (`tp-ykeys`).
- **Possible new issue (low, not filed): `snapshot:` on a standard runner.** `y-keys` files `k-snap-str`,
  `k-snap-if`, `k-snap-expr`, `k-snap-map` and `k-snap-num` (job `snapshot: y-img` and other forms on
  `ubuntu-latest`): GitHub `startup_failure`, no jobs. main runs `green` and `red`. The GitHub record has no error
  text. A likely cause is that image snapshots need a larger runner. Not in #129, which covers only `snapshot.version`.
- **Possible new issue (low, not filed): key order of a dispatch's inputs.** `xp-min-boolsp` `bsp-true`:
  `toJSON(inputs)` and `toJSON(github.event.inputs)` give `case` then `b` on GitHub, `b` then `case` on lci (sorted).
  5b2d0a9 is the same. #65 covered the `X.*` filter order, not this.
- **Version gaps by design (ADR 0041/0006).** The cases below now pass with a `failure:version-mismatch` gap
  where GitHub fails the step. With `--strict` they fail. I count them as fixed:
  - #50 `f-min-py-v5-files` `v5_comment` and `v5_pipfile`, and `yn-min-go-vfile` `v5_tool_versions` (Windows, host go);
  - #55 unreadable files;
  - #141 `za-min-prerelease` `go-compact-rc` (`1.22rc1`): Windows passes on host go 1.27.4 with the gap.
    Linux fails as on GitHub (no host go).
- **#77.** The checkout of `ref: ${{ github.head_ref }}` in a PR replay still keeps the merge tree
  (`is_head_sha=no`, `base_txt=base v2`, job failure). It is no longer silent: a notice and the gap
  `unsupported:checkout-ref` (fix 5ad17dbf). I count it as fixed (gap).
- **PR replays #75-#77.** The PRs are closed and their branches are deleted. `lci run --pr N` now reads action
  `closed` and skips the workflow (`types` filter), which is correct. So I replayed the recorded synchronize
  payload (`--event-file`) from a clone built from `refs/pull/N/head` and the merge sha (still fetchable by sha).
  For #75 I also ran on the head branch (not detached): success, `app=v2`.
- **#134 comment (`yu-min-exprmem2`).** The 5120 and 5376 KiB legs match. GitHub cancelled the 4096 and 4864 legs
  (the `if:` that reads 4 MiB hangs until the timeout), so they are not compared.
- **#137.** `v-min-total` matches. `v-min-sizes` Linux row `t1100000`: the GitHub run was cancelled, so it is not compared.
- **#132.** The debug markers of `y-runenv` match. These diffs remain, outside #132 and not checked against other issues:
  - names unset in lci: `GITHUB_ACTOR`, `GITHUB_ACTOR_ID`, `GITHUB_REPOSITORY_ID`, `GITHUB_REPOSITORY_OWNER_ID`,
    `GITHUB_RETENTION_DAYS`, `GITHUB_TRIGGERING_ACTOR`, `ACTIONS_ORCHESTRATION_ID` and
    `ACTIONS_RUNNER_ACTION_ARCHIVE_CACHE` (run and JS steps);
  - the id-token request variables;
  - a `_github_home` entry in `RUNNER_TEMP`;
  - Windows `temp_in_runner_workspace_parent`.
  The fixture prints only names and set/empty/unset states.
- **Finding 1 on Linux** (`out/tp-main-v2/zi-min-toolkit-cache`): the same cause. The versions are `e77a27c2...`
  and `a4b31d74...`, the search paths are `/tmp/lci-2436219209/denodir` and `/tmp/lci-3511373534/denodir`, and the
  post steps log `Path Validation Error`.
- **Swatinem/rust-cache now runs fully** (`zj-min-rust-cache`, post step success) with the real HOME. Its post step
  can prune `~/.cargo`. On both hosts `~/.cargo/registry`, `registry/src`, `registry/cache` and `bin` have no
  modification time from the run day (2026-12-09). Only the top directories were checked, not their contents.
- **#143 not checked.** `zb-min-mixedgit` writes into `%ProgramFiles%\Git`, which the brief forbids. Fix commit
  4c2c6961 is read only from the source.
- **#36 `xk-min-calloutskip`** has no GitHub record (`noout`) and was not run.
- **Host and environment diffs (not lci):**
  - #53: WSL has no go.
  - #56: the host Temurin is 21.0.13.1.
  - #57: main logs a notice because the host pip cache exists.
  - #114: `~/.m2/toolchains.xml` existed before the runs (dated 2026-12-06/07) on both hosts.
  - #82: the GitHub record has no Windows markers, so only Linux is compared.
- **#44** was checked with `tp44.sh` in WSL. With the marker and `action.yml` of a remote-action entry cut short,
  main plans the step as run and fetches the entry again.

## Checked and matching

Main 4b225af1, both OSes unless the line says otherwise. Each line gives the fixture(s) that match GitHub.

- #32 c-min-mask-encoded; comment case yj-min-annot-pct
- #33 c-min-action-local, c-min-action-composite-id
- #34 c-min-max-parallel; comment case wa-min-stratwith2
- #35 c-min-defaults-merge
- #37 c-min-failed-outputs
- #38 c-min-matrix-object-name
- #39 c-min-skipped-matrix-name
- #40 a-min-gotoolchain-v5
- #41 a-min-uv-cache
- #42 b-min-java-dist
- #43 b-min-java-v4-files
- #44 b-min-remote-cache entry cut short: refetched (WSL, tp44.sh)
- #46 e-min-ignore-neg
- #47 e-min-only-neg
- #48 e-min-create
- #49 e-min-invalid-other, xa-min-jobname-expr (see Notes for y-keys / #639)
- #50 (fixed, gap) f-min-py-v5-files v5_empty and parts A, C; v5_comment/v5_pipfile, yn-min-go-vfile as version gaps (Notes)
- #51, #52 f-min-py-location, #53 (Linux: WSL has no go), #54 f-min-py-twice
- #56 (has_build; Linux shape = host Temurin), #57 f-min-py-pipcache-post (host notice), #58 d-min-headref-unset
- #60 d-min-negzero, d-min-yaml-negzero; #61 d-min-stdin
- #62 i-min-node20; #63 i-min-action-path; #64 i-min-node-in-composite-ap
- #65 i-min-needs-star-order, xd-min-jsonorder2, xz-min-flatten
- #66 i-min-skipped-call
- #67 g-min-co-ref-sha, g-min-co-ref-sha-iso (`--isolate`)
- #68 g-min-hosted-imageos (`--hosted`)
- #69 g-min-co-config (`--isolate`)
- #72 h-min exit codes (cmd raw -1 dropped by the harness; pwsh -5 and Linux signal match)
- #73 h-min-setsid-leak
- #74 body cases sb1-sb3 (h-min-startb; sb4 in Notes)
- #75 k-min-pr-headtree (`--event-file`, detached and on the head branch)
- #76 k-min-pr-event (before, after, after_is_head, has_before)
- #77 (fixed, gap) k-min-headref-checkout: now a gap and a notice (Notes)
- #78 j-min-mx-loose2, j-min-mx-loose-match; #79 j-min-mx-allexcluded; #80 j-min-mx-empty-name, j-min-mx-dyn-include-order
- #81 j-min-fromjson-lenient; #82 j-min-lit-hexneg, j-min-num-literals (Linux); #83 j-min-job-timeout-frac
- #84 j-min-coe-nonbool
- #85 l-min-art-samename; #86 l-min-cache-keycase(-save); #87 l-min-cache-crossos
- #88 n-min-shellcase, zg-min-exefixup
- #90, #91 n-min-wd-root
- #92 m-min-idxwild; #93 m-min-tojson-esc; #94 m-min-jobctx (visibility: Ruled out)
- #95 m-min-matrixnull
- #96 o-min-matcher markers and annotations (only diff: Node 20 deprecation warning = open #99)
- #97 o-min-stop-empty marker
- #98 o-min-empty-annot annotations
- #100 p-min-outerr; vh-min-callout objout/outerr
- #101 p-min-conc-case, p-min-conc-wait (`--parallel 4`, out/tp-main-p4; 5b2d0a9 still cancels long_case, out/tp-base-p4)
- #102 p-min-tmo0; #103 r-min-seconddoc
- #104 (partly) matching parts: r-min-ifnull, r-min-tmoinf, r-min-tmonull; yw-ifx1 ifx14
- #105 r-min-exprshell, r-min-exprneeds, r-min-exprkey; #106 r-min-coe; #107 r-min-tags; #108 r-min-emptyrun
- #109 q-min-dispatch num-0, num-def, num-inf, num-007, num-abc; xp-min-tmo (job fails before steps)
- #110 q-min-dispatch empty-def, empty-given, noin, s-only, req-empty (refused = GitHub HTTP 422)
- #111 q-min-dispatch yes-def; xp-min-boolsp bsp-def (refused = GitHub 422), bsp-true value
- #112 q-rd-null
- #113 repository_dispatch: `--event-file` with client_payload and `--event repository_dispatch` (Windows)
- #114 s-min-maven-settings; #115 s-min-sigpipe; #116 t-min-py-ft-prerel; #117 t-min-go-output-switch
- #118 u-min-ts; #119 u-min-ff, u-min-force, u-min-new; #120 u-min-iso-d0; #121 (partly) matching part: u-min-iso-ftags
- #122 w-min-badutf8, w-min-utf16; #123 w-min-nul-env; #124 w-min-prepend
- #125, #126 x-min-wr workflow_run replays (local, GitHub id, chain, event file; Windows and Linux)
- #128 y-min-case
- #129 tp-ykeys: models, environment, snapshot.version, secrets case match (k-conc-cip-num: Comment candidates)
- #130 y-min-ghaction
- #131 tp-ykeys k-inh-req: the run fails; lci fails the `call` row and skips `inner`, GitHub fails `inner`
- #132 y-runenv debug markers (`--hosted`)
- #133 v-xfn48 (Linux: the 5b2d0a9 record has no Linux result because the run never ended; main ends with `fn=z`); #134 v-xlen21k, wm-min-big, yu-min-exprmem2 (5120/5376); #135 v-mxinc257; #136 v-call11
- #137 v-min-total; #138 v-names
- #141 (fixed, gap) za-min-prerelease (Linux; Windows as a gap); #142 za-min-prerelease
- #144 zb-min-codepage; also run from a real console with `chcp 437`: cmd, pwsh and bash see 65001, UTF-8 output intact
- #145 zc-min-slot-git; #146 zc-min-co-remote-branch; #147 zc-min-co-filter
- #148 zd-min-crlf; #149 zd-min-refs; #150 zd-min-notfound; #151 ze-min-node-lockroot
- #152 ze-min-py-poetry, xt-min-py-pipcache-off
- #153 zh-min-art-merge; #154 zh-min-art-badinput; #155 zh-min-art-dotdot; #156 zh-min-cache-primary
- #157 zf-min-cronspace; #158 zf-min-types; #159 zf-min-pushshape
- #160 schedule: `--event schedule` and a `{"schedule": ...}` payload (Windows)
- #161 (regression) matching parts: zj-min-rust-cache, ux-min-acturl (zi-min-toolkit-cache: finding 1)
- #162 zk-min-concurrency, zk-min-usesempty, zk-min-emptyval, zk-min-containerempty, zk-min-includeempty, zr-min-svcnoimage, xv-min-nullconc
- #163 zk-min-runsonempty; #164 zk-min-maxpar; #165 zk-min-shellbogus, zk-min-shellperl

## Ruled out

- #94 `github.repository_visibility` is empty without `--hosted` and a token: by design (ADR 0085, API only).
- #97 exit code `[1]` vs `[]` on the stop-commands step: harness artifact, the same on 5b2d0a9.
- The `call` umbrella rows, the needs-skipped rows of other-OS legs and other-OS fail-fast `cancelled` rows
  (v-call11, zk-min-shellbogus, j-min-*): harness artifacts of `--os-policy strict`.
- Fixtures where every workflow file is invalid (zf-min-pushshape, zk-min-includeempty, zr-min-svcnoimage,
  xv-min-nullconc): lci refuses the run with `config.workflow_invalid` or `config.expression_invalid`; GitHub fails
  each file with no jobs. Same result.
- `v-mxinc257` (#135): lci shows a failed `m` row; GitHub fails the strategy and makes no check run.
- First runs of p-min-conc-case/-wait used `--parallel 1` (tp_tool stripped the fixture's `--parallel 4`). They
  were run again with `--parallel 4` (`out/tp-main-p4`, `out/tp-base-p4`).
