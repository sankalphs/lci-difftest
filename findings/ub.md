# UB: regression sweep of lci main (sankalphs/lci main d3dfd14b)

Build: `lci 0.0.0-20261209014555-d3dfd14b6d96` (main d3dfd14b6d964b7983b1bf682056e871a704357d, after batch PRs #542 and #545),
Windows build and a cross-compiled linux/amd64 build (CGO_ENABLED=0) in WSL. Private `LCI_STATE_DIR`, `LCI_TOOL_CACHE`,
`LCI_ACTIONS_DIR` under `%TEMP%\ub-state` and `/tmp/ub-state`. All runs `--os-policy strict --no-cache --parallel 1`.
Baseline: the existing out/<fixture>/ results (5b2d0a9 or older); any changed diff is rerun with the installed 5b2d0a9
(`--base`, out/ub-base/<fixture>/) before it counts.

Tool: `python findings/ub_tool.py [--base] both|win|wsl <fixture>...` writes out/ub-main/<fixture>/ (or out/ub-base/);
`python findings/ub_tool.py cmp <fixture>...` compares with the existing GitHub result (out/<fixture>/gh.json) and the old
report. Candidate map: `findings/ub_map.py` (closed issue -> fixture), `findings/ub_pick.py`.

## 1. (main only) `::add-mask::` written to stderr often applies after the next stdout line: the secret leaks into the step log (5b2d0a9 masks it)

- OS: Linux in the minimal fixture (python step); Windows only in the larger fixture `yj-amask` (bash). lci version:
  `lci 0.0.0-20261209014555-d3dfd14b6d96 (d3dfd14b6d96..., go1.27.4)`. Not on 5b2d0a9. Severity: medium (a value that the
  step registers as a secret is printed in clear in the step log; the run stays green). Intermittent (a race).
- Minimal workflow (`fixtures/ub-min-stderrmask/.github/workflows/mask.yml`, leaking step only):
  ```yaml
  on: push
  jobs:
    m:
      runs-on: ubuntu-latest
      steps:
        - shell: python
          run: |
            import sys
            sys.stderr.write("::add-mask::ub-py-sec\n"); sys.stderr.flush()
            print("DIFF::py=[ub-py-sec]", flush=True)
  ```
- Regression of the #308 fix (batch PR #542): main reads stdout and stderr as two streams
  (`internal/runner/output.go` `stderrWriter`/`lineStream`, `internal/executor/executor.go` `Process.Stderr`,
  `internal/runner/step.go:519` and `action.go:742` pass `Stderr: out.Stderr()`). The two copy goroutines race, so a
  stdout line that the process writes after the `::add-mask::` line on stderr is often masked before the mask exists.
  ADR 0033 (line 22) now says "The order of lines across the two streams is not fixed, on GitHub too", but GitHub masked
  every case below.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/48213010438, fixture `ub-min-stderrmask`):
  every `DIFF::` value is `[***]` on both OS legs: bash (5 loops), bash with `sleep 2`, python, pwsh, later step. Same in
  the rerun (attempt 2, jobs 147995171389 and 147995171639): all `[***]`.
- Actual (lci main, `python findings/ub_repeat.py ub-min-stderrmask 4`): Linux `DIFF::py=[ub-py-sec]` (python
  `sys.stderr.write("::add-mask::ub-py-sec\n"); sys.stderr.flush(); print("DIFF::py=[ub-py-sec]")`) in 4 of 5 runs. The
  installed 5b2d0a9 (one shared pipe): masked in 5 of 5 runs. In this fixture the bash loop (5 cases), bash with
  `sleep 2` and pwsh never leaked, and the Windows leg never leaked (0 of 5).
- Larger fixture `yj-amask` (GitHub run in out/yj-amask, matched on 5b2d0a9): bash
  `echo "::add-mask::yj-am-err-2" >&2; echo "DIFF::am_err=[yj-am-err-2]"` leaks on main in 3 of 4 Windows runs and 4 of 4
  Linux runs; a node action's `process.stderr.write('::add-mask::yj-node-err-12\n'); console.log(...)` leaked once
  on Linux (`nd_err`). 5b2d0a9: 0 of 4 runs.
- Repro: clone branch `fx/ub-min-stderrmask` of sankalphs/lci-difftest, run `lci run --json --os-policy strict --no-cache`
  with lci main in WSL, read the step log of `python stderr add-mask, then stdout`.
- Minimal fixture: `fixtures/ub-min-stderrmask` (branch fx/ub-min-stderrmask).
- Duplicate check: `gh issue list -R sankalphs/lci --state all --search "add-mask stderr"`: only #308 (the cause, closed)
  and #515. Not #553/#554.

## Fixtures

Result codes: FIXED = the issue's diff is gone on main; SAME = no change against the old report; harness = the remaining
diff is a harness artifact (reusable-call row `call` only in lci, job-name forms of open #38).

| fixture | issue | windows (main) | linux (main) | result |
|---|---|---|---|---|
| xr-min-signedhex | #284 | file refused (GitHub: file invalid) | same | FIXED |
| xr-min-cp1252 | #285 | MATCH | MATCH | FIXED |
| xr-min-nullkey | #281 (#282 not in this fixture: not checked) | file refused (GitHub: file invalid) | same | FIXED |
| xr-min-mergekey | #286 | MATCH | job name `t (1, {"k":"a"})` vs `t (1, a)` (open #38) | FIXED |
| xv-min-concgroup | #291 | job fails (GitHub: run fails) | same | FIXED |
| xv-min-runname | #292 | file refused (GitHub startup_failure) | same | FIXED |
| vk-min-neginf | #517 | MATCH | MATCH | FIXED |
| xv-min-permexpr | #294 | MATCH | MATCH | FIXED |
| h-min-setsid-leak | #73 | MATCH (ubuntu only) | MATCH | FIXED |
| xv-min-concqueue | #295 | MATCH | MATCH | FIXED |
| wy-min-pyspec | #486 | step green + new `failure:version-mismatch` gap (5b2d0a9: no gap) | same | still green; comment candidate |
| xv-min-litexpr | #293 | file refused (GitHub: file invalid) | same | FIXED |
| xl-min-emptykey | #247 | file refused (GitHub: file invalid) | same | FIXED |
| xl-min-absmain | #250 | MATCH (ubuntu only) | MATCH | FIXED |
| ym-min-unseccase | #360 | MATCH | exit code GitHub=[] lci=[1] (same as old) | FIXED (Windows issue) |
| zq-min-call-with-twice | #182 | harness | harness | FIXED |
| wt-min-rdscalar | #473 | MATCH | MATCH | FIXED |
| zp-min-call-secret-map | #173 | harness | harness | FIXED |
| yc-min-save-empty | #323 | MATCH | MATCH | FIXED |
| i-min-node20 | #62 | MATCH | MATCH | FIXED |
| wt-min-wrnull | #472 | files refused (GitHub: invalid) | same | FIXED |
| vh-min-ghtoken | #506 | file refused (GitHub: invalid) | same | FIXED |
| yg-min-maindir | #334 | MATCH | MATCH | FIXED |
| xj-min-maskadj | #240 | MATCH | MATCH | FIXED |
| vg-min-pwd | #500 | MATCH (ubuntu only) | MATCH | FIXED |
| p-min-tmo0 | #102 | MATCH | MATCH | FIXED |
| xr-min-aliascanon | #283 | MATCH (ubuntu only) | job name `t ([16,1.5,true,1000], a)` (open #38), markers match | FIXED |
| zr-min-ctrmatrix | #180 | MATCH (ubuntu only) | per-leg unsupported now; leg name `a ()` vs `a` (open #80) | FIXED |
| f-min-node-json-number | #51 | MATCH | MATCH | FIXED |
| zk-min-svcimage | #166 | MATCH | services leg unsupported (ADR 0002) | FIXED |
| zr-min-ctrwin | #179 | container/services unsupported (ADR 0002) | same | SAME (design) |
| yr-min-export | #377 | MATCH | MATCH | FIXED |
| yj-min-cp437 | #346 | MATCH | (windows only) | FIXED |
| xv-min-envlen | #296 | MATCH | MATCH | FIXED |
| y-min-case | #128 | MATCH | MATCH | FIXED |
| yb-min-reqdef | #317 | main.yml refused (GitHub startup_failure); ctl.yml not run (open #49) | same | FIXED |
| xl-min-inputcase | #248 | MATCH | MATCH | FIXED |
| zr-min-needsgap | #178 | needs-unsupported gap (ADR 0002) | same | SAME (design) |
| j-min-coe-nonbool | #84 | coe legs not run, `after` matches (GitHub creates no coe job) | same | FIXED |
| xl-min-outnoval | #249 | MATCH | MATCH | FIXED |
| yy-min-cmdline | #408 | MATCH | (windows only) | FIXED |
| zk-min-shellbogus | #165 | MATCH | leg `a` failure vs GitHub cancelled (fail-fast by the other-OS leg, `--os-policy strict`) | FIXED |
| xw-min-iferr | #298 | MATCH | MATCH | FIXED |
| s-min-sigpipe | #115 | (ubuntu only) | MATCH | FIXED |
| vc-min-comp-exitcode | #494 | MATCH | MATCH | FIXED |
| vk-min-actanchor | #518 | job failure vs GitHub cancelled (fail-fast by the other-OS leg) | MATCH | FIXED |
| wd-min-pathculture | #431 | MATCH | MATCH | FIXED |
| ww-min-stopempty | #480 | MATCH | MATCH | FIXED |
| yz-min-ctxloc | #414 (#59 comment) | `loc_Windows` GitHub=`false\|false\|true` lci=`true\|true\|true` | same (Linux) | #414 FIXED; #59 comment still broken |
| xq-min-token | #272 | not run: branch fx/xq-min-token is gone | - | - |
| yb-min-baduses | #318 | malformed uses: refused (GitHub fails those files); other files not run (open #49) | same | FIXED |
| vj-min-inmeta | #507 #508 | MATCH | MATCH | FIXED |
| vj-min-mainexpr | #509 | MATCH | MATCH | FIXED |
| vj-min-postreload | #510 | MATCH | MATCH | FIXED |
| vj-min-planrecheck | #511 | MATCH | MATCH | FIXED |
| vj-min-pwdmask | #512 | MATCH | MATCH | FIXED |
| vl-min-rx | #515 | MATCH | MATCH | FIXED |
| vk-min-creol | #516 | MATCH | MATCH | FIXED |
| vk-min-bignum | #519 | MATCH | MATCH | FIXED |
| vo-min-idxcmp | #522 | MATCH | GitHub API has no steps for the job (harness) | FIXED |
| vo-min-nestidx | #523 | MATCH | GitHub API has no steps (harness) | FIXED |
| vn-min-concval | #524 | invalid-group jobs fail/skip without steps (GitHub creates no job) | same | FIXED |
| vn-min-wfcase | #525 | MATCH | MATCH | FIXED |
| vp-min-opkind2 | #526 | GitHub API steps missing (harness) | same | FIXED |
| vp-min-lazy2 | #527 | GitHub API steps missing (harness) | same | FIXED |
| vp-min-struct2 | #528 #529 | GitHub API steps missing (harness) | MATCH | FIXED |
| vr-min-ghwhole | #530 | GitHub API steps missing (harness) | same | FIXED |
| vr-min-jobstar | #531 | MATCH | MATCH | FIXED |
| vr-min-stepscancel | #532 | MATCH | GitHub job log empty (not comparable) | FIXED (Windows) |
| vr-min-compcancel | #533 | GitHub API step conclusions null (harness) | same | FIXED |
| vs-min-outctx | #536 | MATCH | MATCH | FIXED |
| vs-min-envwith | #537 | MATCH | MATCH | FIXED |
| vi-min-depupload | #520 | MATCH (ubuntu only) | MATCH | FIXED |
| ub-min-stderrmask | new (finding 1) | MATCH | `py` leaks in 4 of 5 main runs; 5b2d0a9 MATCH | REGRESSION |

Controls (matched on 5b2d0a9; run on main): wc-legenv, wh-nodedef, vc-min-art-hardlink, wj-run3, vs-misc, vc-min-envv,
wp-coeonly, wo-env, q-shape, wp-jobs, xa-min-stepname, h-cmd, yg-rt2, yj-short, h-pwsh-exit, yv-modes, vg-life2: all
MATCH on both OS. yj-amask: `am_err` (both OS) and `nd_err` (Linux) leak on main, MATCH with 5b2d0a9 (finding 1).

## Comment candidates

- **#59** (closed 2026-12-07) still broken on main d3dfd14b for `github.event_path` (the YZ follow-up comment on #59):
  in a job `env:` and a step `env:` GitHub has `github.event_path` null; main gives the event file path. Fixture
  `yz-min-ctxloc`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47974007552: marker `loc_<os>` =
  `$JEP|$SEP|${{ github.event_path != '' }}` is `false|false|true` on GitHub, `true|true|true` on main (Windows and WSL).
  Same on 5b2d0a9. `run:` matches. (#414 in the same fixture, marker `rd`, is fixed on main.) Duplicate search
  `event_path` (sankalphs/lci, Sathvikar01/lci): only #59, #413, #414.
- **#486** (closed) still green on main d3dfd14b; maybe by design. Fixture `wy-min-pyspec`, GitHub run in
  out/wy-min-pyspec: `python-version: '!=3.12'`, `'>=3.11,<3.13'` and `latest` fail setup-python on GitHub. Main: the step
  logs a warning and passes, the job passes, `lci run` exits 0 (`ok`), and the run now reports gap
  `version:actions/setup-python` `failure:version-mismatch` (5b2d0a9: no gap). It fails only with `--strict` (ADR 0006);
  ADR 0041 line 13 names `!=`/comma as a mismatch. The orchestrator decides whether a gap closes a false green.

## Notes

- Totals: 73 closed-issue fixtures picked, 72 run (xq-min-token branch gone), covering about 80 closed issues; all show
  their issue fixed on main except the #59 follow-up and #486 (both comment candidates). #542 and #545 are PRs. 18 controls: 17 MATCH, 1
  regression (yj-amask, finding 1). Plus the new minimal fixture ub-min-stderrmask.
- Excluded on purpose: multi-commit fixtures (meta key `u`), `--isolate`/`--hosted`/`--pr`/`--event-file`/`--secret`
  fixtures (lci-slots lives in the shared OS temp dir), vm-nodefork2/vm-noderun/vm-race, vv-subssh, fixtures that read tags.
  So #538-#541 (isolate) and #45/#534/#535 (tool cache) are not checked here.
- Linux binary: cross-compiled on Windows (`CGO_ENABLED=0 GOOS=linux`), because `git clone` of sankalphs/lci hung in WSL.
  The WSL Go 1.27.4 tarball (about 75 MB) was downloaded to /tmp/ub-go and deleted again. The WSL VM restarted once
  (tmpfs /tmp wiped); the tool copies the binary again per leg.
- `yj-amask` `am_pw_lat` (pwsh, non-ASCII secret, Windows) is flaky on both builds (5b2d0a9: 2 of 3 runs, main: 1 of 3);
  `yj-min-cp437` (#346) matches on main. Not a regression.
- Harness artifacts seen on main (not bugs): reusable-call row `call` only in lci; GitHub API with no steps or null step
  conclusions for some jobs; fail-fast cancellation by the other-OS leg under `--os-policy strict`.
- `ym-min-unseccase` Linux: the refused `::set-env::` step gives exit code 1 in lci; GitHub logs no "Process completed with exit
  code" line. Same on the old build; markers match. Harness exit-code artifact, not filed.

## Checked and matching

Controls on main d3dfd14b, both OS, MATCH: wc-legenv, wh-nodedef, vc-min-art-hardlink, wj-run3, vs-misc, vc-min-envv,
wp-coeonly, wo-env, q-shape, wp-jobs, xa-min-stepname, h-cmd, yg-rt2, yj-short, h-pwsh-exit, yv-modes, vg-life2.
Closed issues fixed on main (see the Fixtures table): #51 #62 #73 #84 #102 #115 #128 #165 #166 #173 #180
#182 #240 #247 #248 #249 #250 #281 #283 #284 #285 #286 #291 #292 #293 #294 #295 #296 #298 #317 #318 #323 #334
#346 #360 #377 #408 #414 #431 #472 #473 #480 #494 #500 #506-#512 #515-#520 #522-#533 #536 #537.

## Ruled out

- #178/#179 (`zr-min-needsgap`, `zr-min-ctrwin`): remaining diffs are unsupported containers/services (ADR 0002), with gaps.
- Job names `t (1, {"k":"a"})`, `t ([16,1.5,true,1000], a)`, `a ()`: open #38 / #80, not regressions.
- yb-min-reqdef / yb-min-baduses: valid files not run because one file is refused: open #49.
