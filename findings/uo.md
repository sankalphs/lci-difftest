# UO: regression sweep of lci main 4e2d132b (open issues #543-#584 + old MATCH fixtures)

Build: `lci 0.0.0-20261209030153-4e2d132b9d88` = sankalphs/lci main 4e2d132b9d88151fc4c059b7190f707b757056b1 (after
batch PRs #542, #545, #577). Built from a detached worktree; Windows binary and a `CGO_ENABLED=0 GOOS=linux` build.
Every leg writes `<side>.version` beside its result (all legs: 4e2d132b). Private `LCI_STATE_DIR`, `LCI_TOOL_CACHE`,
`LCI_ACTIONS_DIR`: `%TEMP%\uo-state` (Windows), `/var/tmp/uo-state` (WSL, disk, not the tmpfs `/tmp`); node 24 seeded by copy.
All runs `--parallel 1`, one lci run at a time. No new GitHub runs: each result is compared with the GitHub run already
in `out/<fixture>/` (the run named in the issue).

Drivers: `findings/uo_tool.py` (ub_tool copy: plain fixtures, `--yv` for gitlink fixtures), `uo_vz.py` (VZ multi-commit),
`uo_ua.py` (UA persistent clone), `uo_ud.py` (#571/#572), `uo_vx.sh` (#543/#544, local bare origin, no push),
`uo_ui.py` (#579 stored summaries), `uo_err.py` / `uo_grep.py` (failure text / step-log lines of a private-state run),
`uo_twice.sh` + `uo_twice.py` (npm ci reuse across two runs), `uo_wsl.sh` (WSL env for the main build). Results:
`out/uo-main/` (`-r2`, `-r3` repeats), `out/uo-base/` (installed 5b2d0a9), `out/uo-vz/`, `out/uo-ua/`, `out/uo-vx/`, `out/uo-ud/`;
logs `findings/out_uo_1.log` .. `out_uo_5.log`.

Result: 40 open campaign issues checked. 1 FIXED (#572), 1 FIXED but likely by an older commit (#548), 3 PARTLY (#547, #569,
#576), 3 not reproducible on main because npm-ci reuse no longer happens (#555, #556, #557; see finding 1), 32 STILL.
20 old MATCH fixtures: 2 differ. wv-shells matches GitHub on 5b2d0a9 and differs on main (ADR 0138 design; see Ruled
out and the #45 comment candidate). xj-min-echo is the #241 fix (Notes). One lci regression that is not a GitHub mismatch
(finding 1).

## Issues

Status: STILL = the issue's diff lines are the same on main; FIXED = the issue's markers/conclusions equal GitHub now;
PARTLY = some cases fixed, some still differ. "old" = the result at 5b2d0a9 in `out/<fixture>/report.md`.

| issue | fixture (OS run) | status on main 4e2d132b | evidence (main) |
|---|---|---|---|
| #543 | vx-min-prtypes (both; local repo, `lci plan --event pull_request`) | STILL | `pr_te`, `pr_tn` `skip:filter` `no-match`: `types: local pull_request activity synchronize is not selected` (`out/uo-vx/*-543-plan.json`) |
| #544 | vx-min-upstream (both; local bare origin, scenario upm) | STILL | upstream `origin/fx/vx-upm9-base`: `diff_base` = that, `p_a` run, `p_c` `no-match`; control with upstream `origin/fx/vx-upm9`: `ctl`, `p_c` (GitHub's set) |
| #546 | vy-min-matrixmap (both) | STILL | `outputs: *m` still source text: `b.VY_OUT_P` GitHub `"16"` lci `"0x10"`, `b.VY_OUT_Q` `"1.5"`/`"1.50"`; leg names now match, so `env: *m` markers of leg `a` also show: `a.VY_P` `0x10`, `VY_Q` `1.50`, `VY_R` `True`, `VY_S` `1e3`, `VY_IX` `0x11`, `VY_IY` `TRUE` |
| #547 | vy-min-anchorcomment (both) | PARTLY | alias of the anchor fixed (`VY_B`, `VY_IY` = GitHub); the anchored node itself still source text: `VY_A` `0x10`, `VY_C` `1.50`, `VY_IX` `0x11` |
| #548 | vy-min-unibreak (both) | FIXED | MATCH on both (old: `VY_A` `0x10`, `VY_B` `1.50`, `VY_C` `TRUE`); likely 994b6c79 (yaml.v3 line breaks, Fixes #516) |
| #549 | vy-min-trim (both) | STILL | `config.workflow_invalid` `ci.yml:18: The identifier ' sid ' is invalid` |
| #550 | vy-min-laterdoc (both) | STILL | `config.workflow_invalid` `ci.yml:16: did not find expected ',' or ']'` |
| #551 | vy-min-ltaction, vy-min-ltwf (both) | STILL | ltaction: job `a` failure (GitHub success); ltwf: `ci.yml:10: Unexpected value '<<'`, now listed as "1 invalid workflow file(s)" beside the run (693febe5) instead of stopping it |
| #552 | vy-min-actcp1252 (both) | STILL | job `a` failure, `after` marker missing (GitHub success) |
| #553 | vy-min-calleecp1252 (both) | STILL | jobs `a`, `a / c` run green; GitHub refuses the run (0 jobs) |
| #554 | vy-min-actsigned (both) | STILL | job `a` failure, `sg` missing (GitHub `-0x10,-0`); 5b2d0a9 matched |
| #555 | vz-hk (both, `uo_vz.py`) | NOT REPRODUCIBLE (masked) | c2 runs npm ci (no reuse), markers = GitHub. Reuse never happens on main (finding 1); `internal/runner/reuse.go` has no change since 5b2d0a9, so the key gap stays |
| #556 | vz-hksnap (both, `--isolate`) | NOT REPRODUCIBLE (masked) | Linux: a new snapshot id every run (`b89a67ed`, `838fd429`, `542ac7bc`), so no restore; Windows: reuse off (finding 1) |
| #557 | vz-nest (both, `--isolate`) | NOT REPRODUCIBLE (masked) | c2 `reused=[]` on both hosts; no diff lines in any run (old c1/c2 had `nested_dir`, c2 `nest_a` `x@1.0.0`) |
| #558 | vz-keys2 (Linux) | STILL (Linux) / masked (Windows) | Linux `reused=[4, 9, 14, 17, 23]` (one run), `ws_ls` GitHub `0` lci `1`, `ws_x` `missing`; Windows: `npm ci is not reused: cannot find the version of npm at ...\_lci\node\22.23.5-x64\npm.cmd` |
| #559 | vz-keys2 (Linux) | STILL (Linux) / masked (Windows) | `ign_post` GitHub `ran` lci `missing`, `ign2_outcome` GitHub `failure` lci `success` |
| #560 | vz-keys2 (Linux) | STILL (Linux) / masked (Windows) | `rc_d` GitHub `d@1.0.0` lci `missing` |
| #561 | vz-keys2 (Linux) | STILL (Linux) / masked (Windows) | `sh_py` GitHub `failure` lci `success` |
| #562 | ua-min-dup-pip, ua-min-dup-pip2 (Windows) | STILL | `pipinst ... [iniconfig]` `failure:duplicate` (GitHub success); `pipver ... 25.0` `success:duplicate` (GitHub failure) |
| #563 | ua-min-tc-cd (both) | STILL | commit 2: `cdsub` `success:cached` (GitHub failure, exit 1) |
| #564 | ua-min-tc-env (Windows; printenv both) | STILL | extra runs `a`..`d` (changed host env): same diff lines as 5b2d0a9 (task cache hit) |
| #565 | ua-min-venv (both) | STILL | `distutils_from` GitHub `setuptools` lci `stdlib`, `distutils_werror` `fail` |
| #566 | ua-min-venv job `syssite` (Windows) | STILL | `syssite_six`, `syssite_requests` GitHub `missing` lci `importable` |
| #567 | uc-min-compcase, uc-min-compcase2 (Windows) | STILL | compcase 8 diffs as before; compcase2 `n2_expr` GitHub `job` lci `mid` |
| #568 | uc-min-pathquote (Windows) | STILL | `pq_outcomes` GitHub `success-failure-failure-success` lci `success-success-success-success`, `pq_python` `fake` |
| #569 | uc-ckey (both) + local `lci plan` | PARTLY | same-case pair (`UCK1` + `${{ 'UCK1' }}`) now refused at load (`mapping key "UCK1" already defined at line 8`, as GitHub); case-variant pairs (`UCK3` + `${{ 'uck3' }}`, `${{ 'uck4' }}` + `UCK4`) alone: `lci plan` OK (GitHub refuses any case) |
| #570 | ub-min-stderrmask (both, 3 runs) | STILL | Linux leaks in 3/3 runs (`py=[ub-py-sec]`; run 3 also `bash1`..`bash5`); Windows `bash2`..`bash5` leak in 1/3 |
| #571 | ud-min-offline (both, `uo_ud.py`, no push) | STILL | run 1 online (`sha 6e405a3`, `cached: false`); run 2 with `protocol.https.allow=never`: `cached: true, offline: true`, `ok: true`, exit 0, `warnings: []` |
| #572 | ud-min-mut (both, `ud_race.py`, B 6 s after A) | FIXED | A `mut_gone=no`, B `cached: true` (no re-download), B `mut_pre=no`; the shared entry has no `gen.txt`. eca4d1a2 "run each fetched action from a copy per leg" (batch #577) |
| #573 | ue-dwholestrat (both) | STILL | `wholestrat.yml:14: cannot unmarshal !!str ... into model.Strategy` |
| #574 | ue-min-stratleg (Linux) | STILL | `ffstr (1)`, `ffstr (2)` `skipped skip:if-false` (job failure) |
| #575 | ue-min-callmat (Linux) | STILL | `call / inner` fails: `fromJSON(needs.gen.outputs.xs)`: `Invalid JSON: Unexpected end` (needs empty); now `call` is `failure`, not `skip:if-false` |
| #576 | ue-min-emptykey, ue-min-emptykeys (Linux) | PARTLY | static `""` key now refused (`emptykeys.yml:7: Unexpected value ''`, as GitHub); run-time matrix with `""` key still green: `after` `r_ek` GitHub `failure` lci `success` |
| #578 | ug-min-gopathbin (both) | STILL | `list_v5`/`relative_v5`/`under_file_v5` GitHub `failure` lci `success` |
| #579 | ui-min-maskml (both; `uo_ui.py`) | STILL | stored summary `\| *** \|` (one `***`); GitHub `\| ***` + line break + `*** \|` |
| #580 | uf-min-emptyvf (both) | STILL | `nodever_v6`, `nvmrc_v4` GitHub `success/v20.18.0` lci `failure/` |
| #581 | uf-min-pkgfields (both) | STILL | `engines_str`, `devengines_str_v4/v6` GitHub `success/v20.18.0` lci `failure/` |
| #582 | uf-min-devengines (both) | STILL | `runtime_null`, `version_number` GitHub `failure/` lci `success/v20.18.0` |
| #583 | uf-min-cachefail (both) | STILL | `node` GitHub `v20.18.0` lci host `v24.22.3`, `out` empty, python `loc_set` `no` |
| #584 | uk-gl-none (both, `--yv`) | STILL | `subtrue`, `subrec` success (GitHub failure): `true_co`/`rec_co` `success` |

## 1. (lci regression, not a GitHub mismatch) reuse: [npm-ci] and [npm-ci-snapshot] never apply after setup-node from the lci tool cache (7344c279): Linux key holds the per-run NPM_CONFIG_PREFIX, Windows cannot find npm's version

- OS: both (different causes). lci: main 4e2d132b. Not on 5b2d0a9. Severity: medium for users of ADR 0071/0100 (the
  npm ci reuse feature is silently off on Linux, off with a notice on Windows); no false green or red (npm ci runs as on
  GitHub). Found because #555-#557 no longer reproduce.
- Repro (Linux, deterministic): fresh clone of `fx/vz-hk`, fresh `LCI_STATE_DIR`; run
  `lci run --json --os-policy strict --parallel 1`, change an unrelated tracked file (`.gitignore`), run again
  (`findings/uo_twice_fresh.sh` with `findings/uo_wsl.sh`; log `findings/out_uo_6.log`). Minimal setup:

  ```yaml
  # .lci.yml
  reuse: [npm-ci]
  # .github/workflows/ci.yml (any package.json + package-lock.json)
  on: push
  jobs:
    hook:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/checkout@v4
        - uses: actions/setup-node@v4
          with: { node-version: 22 }
        - run: npm ci
  ```

  - main 4e2d132b: run 1 executes (`cached 0`), run 2 executes the leg again (`cached 0`), `reused: []`, no reuse note.
  - 5b2d0a9 (installed, fresh private state dir, same steps): run 2 `reused: [{job: ci.yml/hook, step: 3, kind: npm-ci}]`,
    note `lci: npm ci did not run; node_modules in . is the result of an npm ci with the same inputs`.
  - `--isolate` `reuse: [npm-ci-snapshot]` (vz-hksnap): every run says `no npm ci snapshot <id> yet` with a new id
    (`b89a67ed3240`, `838fd429935a`, `542ac7bc856a`), so no snapshot is ever restored.
  - Within one run the key is stable: vz-keys2 (5 npm ci steps in one leg) still reuses on Linux.
- Repro (Windows): any vz fixture: every npm ci step logs
  `##[notice]npm ci is not reused: cannot find the version of npm at %TEMP%\lci-<n>\_lci\node\22.23.5-x64\npm.cmd`.
- Cause (code reading at 4e2d132b): 7344c279 "give a tool cache node a global prefix of the leg" (ADR 0138) sets
  `NPM_CONFIG_PREFIX=<RUNNER_TEMP>/_lci/node/<version>-<arch>` (`internal/shims/toolchain.go:583`) and puts launchers there
  before the node dir on PATH.
  - Linux: `internal/runner/reuse.go:133` puts every `npm_config_*` variable in the key; RUNNER_TEMP is a new random dir
    per run, so the key changes on every run.
  - Windows: the launcher is a written `npm.cmd` (not a symlink), so `toolID` (`reuse.go:410-430`) walks up from the
    prefix dir, finds no npm `package.json`, and returns "cannot find the version of npm".
  - Fix idea: leave `npm_config_prefix` out of the key when it is lci's own prefix (or key it by node version), and in
    `toolID` follow the launcher to the npm script (or look beside the node that the prefix belongs to).
- Effect on the issues: #555, #556, #557 (cross-run reuse) do not reproduce on main; `reuse.go` has no change since
  5b2d0a9, so their key gaps come back when reuse works again, and they still apply to a host node (no setup-node).
  #558-#561 (one run) still reproduce on Linux, not on Windows.
- Duplicate check: `gh issue list -R sankalphs/lci --state all --search` "NPM_CONFIG_PREFIX", "cannot find the version of
  npm", "npm ci reused prefix", "npm-ci reuse setup-node": only #45 (the cause of 7344c279), #555, #558, #99. Sathvikar01/lci:
  Sathvikar01/lci#634 (closed; npmCI and npm_config_prefix, another bug).

## Comment candidates

- **#45** (ADR 0138 side effect, for the record): on main 4e2d132b `npm` is no longer beside `node` after setup-node from the
  tool cache. wv-shells `pwsh_npm_same_dir`: GitHub `y`, 5b2d0a9 `y`, main `n` (launchers in the per-leg prefix, 7344c279).
- **#546** still present on main 4e2d132b: `outputs: *m` still gives the source text (`b.VY_OUT_P` `0x10`, GitHub `16`;
  `b.VY_OUT_Q` `1.50`, GitHub `1.5`). With the leg-name fix the `a` leg now pairs with GitHub, so `env: *m` markers also
  show (`0x10`, `1.50`, `True`, `1e3`, `0x11`, `TRUE`).
- **#547** still present on main 4e2d132b for the anchored node (`VY_A` `0x10`, `VY_C` `1.50`, `VY_IX` `0x11`); the aliases
  (`VY_B`, `VY_IY`) match GitHub.
- **#548** fixed on main 4e2d132b (vy-min-unibreak MATCH on both OS); likely 994b6c79 (YAML line breaks as yaml.v3, Fixes #516).
- **#551** still present on main 4e2d132b; vy-min-ltwf is now reported as "1 invalid workflow file(s)" beside the run (693febe5)
  instead of stopping it, the `<<` error is the same.
- **#553**, **#554** still present on main 4e2d132b (both OS).
- **#555**, **#556**, **#557** do not reproduce on main 4e2d132b because npm ci reuse no longer hits (finding 1); not fixed in
  `reuse.go`.
- **#558**-**#561** still present on main 4e2d132b on Linux; on Windows reuse is off (finding 1), so they do not show there.
- **#569** partly fixed on main 4e2d132b: `UCK1` + `"${{ 'UCK1' }}"` is now refused at load (`mapping key "UCK1" already
  defined at line 8`, as GitHub); case variants still load and run: `UCK3` + `"${{ 'uck3' }}"`, `"${{ 'uck4' }}"` + `UCK4`
  (local `lci plan`: OK).
- **#570** still present on main 4e2d132b: Linux leaked in 3 of 3 runs (`py`; run 3 also the bash loop `bash1`..`bash5`),
  Windows leaked `bash2`..`bash5` in 1 of 3 runs. Bash cases also leak now (a race on a loaded host; 3 runs do not show
  a build change).
- **#571** still present on main 4e2d132b (now run, not only read): `protocol.https.allow=never` gives `offline: true`,
  `ok: true`, `warnings: []`, on both OS.
- **#572** fixed on main by eca4d1a2 (batch #577): with B 6 s after A, A `mut_gone=no`, B `cached: true`, both OS.
- **#575** still present on main 4e2d132b; the call job is now `failure` (was `skip:if-false` on Linux):
  `fromJSON(needs.gen.outputs.xs)`: `Invalid JSON: Unexpected end when reading JSON. Position 0.`
- **#576** partly fixed on main 4e2d132b: the static `""` key is refused at load (`emptykeys.yml:7: Unexpected value ''`), as
  GitHub; the run-time matrix case (ue-min-emptykey) still runs green (`r_ek` GitHub `failure`, lci `success`).

## Regression check: old MATCH fixtures

20 fixtures that matched GitHub on both OS in earlier rounds, picked toward code changed after d3dfd14b (posts and
cancel, step stop signals, problem matchers and annotations, shells and PATH, matrix, per-leg git config, composite posts,
setup-node prefix, workflow commands, contexts):

| fixture | windows (main) | linux (main) | note |
|---|---|---|---|
| vn-cancelpost | MATCH | MATCH | |
| vg-min-jobctl | n/a (ubuntu-only) | MATCH | |
| wp-jobs | n/a (ubuntu-only) | MATCH | 33 jobs |
| yw-coe3 | MATCH | MATCH | |
| xs-ctx | MATCH | MATCH | |
| yc-summary | MATCH | MATCH | |
| ym-src | MATCH | MATCH | |
| ym-min-annmask | MATCH | MATCH | |
| xj-min-echo | 1 diff | 1 diff | #241 fix (752c762d): see Notes |
| xn-proc1 | MATCH | MATCH | |
| wv-shells | 1 diff | 1 diff | ADR 0138 design: see Ruled out |
| wc-legenv | MATCH | MATCH | |
| v-mxiff | MATCH | MATCH | |
| wo-env | MATCH | MATCH | |
| wu-eol | MATCH | MATCH | |
| vs-misc | MATCH | MATCH | |
| xl-min-deprmsg | MATCH | MATCH | |
| wn-app | MATCH | MATCH | |
| wv-node-auto | MATCH | MATCH | |
| j-mx-ff | MATCH | MATCH | |

One GitHub mismatch that is new on main: wv-shells (5b2d0a9 today matches GitHub). It follows ADR 0138 by design (Ruled
out); the orchestrator decides whether to file it (comment candidate **#45**).

## Notes

- xj-min-echo: step `e1` (`::echo::bogus`) is now `failure:continue-on-error` (GitHub fails it: "Invalid echo command value"),
  the #241 fix 752c762d. The harness now lists `failing exit codes GitHub=[] lci=[1]`: lci's result has `exit_code: 1` for
  a step whose process exited 0 and that a command failed. GitHub prints no "Process completed with exit code". Low; not filed.
- The ue issues (#573-#576) were compared on the Linux legs only (the fixtures are ubuntu-only; the Windows `--os-policy host`
  reruns of findings/ue.md were not repeated).
- #543 and #544 were run in local repositories with a local bare `origin` (no push to GitHub). For #543 the base branch is
  unknown with plain `--event pull_request`; the `types:` note is the issue's cause.
- #571: `fx/ud-mv` was not moved (no force-push), so both runs execute the same commit; the check is the silent
  `offline: true` with `ok: true` and no warning after a local git failure.
- WSL private dirs were on `/var/tmp` (disk), not the tmpfs `/tmp`, to save memory; the binary was in `/tmp/uo-bin`.
- Free commit memory stayed above 3.8 GB at each check; no waits.
- Not fully private: one `lci plan` of the main build ran in the `vy-min-ltwf` clone without the private `LCI_STATE_DIR`
  (plan reads only; it may have touched the default state dir). The `--base wv-shells` runs used the installed 5b2d0a9
  with its default state dirs on both hosts (`%LOCALAPPDATA%\lci`, `~/.local/state/lci`-style defaults).
- Finding 1 was first seen with a reused state dir (run 1 was a leg-cache hit); `out_uo_6.log` repeats it with a fresh
  state dir and a fresh clone, as the 5b2d0a9 control did. Same result.

## Ruled out

- wv-shells `pwsh_npm_same_dir`: GitHub `y`, main `n` (5b2d0a9 today: `y`). main puts npm/npx/corepack launchers in a per-leg
  prefix before the node dir (7344c279, ADR 0138, which says `npm prefix -g` / `npm root -g` differ from GitHub). Design.
- vy-min-matrixmap / ue-min-callmat "gone" lines (leg names, `call` row): leg-naming fixes (a44a92bd, a4b98947, 25f26c28);
  the issue markers are compared above (#546: `b.VY_OUT_P/Q` are still there).
- uc-ckey "gone" `computed` row: the file is now refused at load (the #569 partial fix).
