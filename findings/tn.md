# TN findings: fixes on main 4b225af1 for the closed issues #481-#560

lci: main `lci 0.0.0-20261209074303-4b225af1925b (4b225af1...)`, built from a detached worktree under `%TEMP%`
(Windows `lci.exe`, WSL `lci-linux`). Before = installed `lci 5b2d0a9` (Windows and WSL); for #553 and #554 the
before is main 19bae3c2, as in the issues.

Method:
- Scope: the issues #481-#560 of sankalphs/lci that this campaign filed and that were closed as completed.
- Driver `findings/tn_tool.py` (a copy of `uo_tool.py`): it runs each fixture with the main build on Windows and in
  WSL. Each run has private `LCI_STATE_DIR`, `LCI_TOOL_CACHE` and `LCI_ACTIONS_DIR` (`%TEMP%\tn-state`,
  `/var/tmp/tn-state`) and uses `--parallel 1`. Results: `out/tn-main/<fx>/`. GitHub = the recorded runs
  (`out/<fx>/gh.json`). Before = the old report `out/<fx>/report.md` (5b2d0a9).
- Logs: `findings/out_tn_b1.log` .. `out_tn_b4.log`, `out_tn_c2.log`, `out_tn_c3.log`, `out_tn_race.log`.
- Result: 72 issues in scope. 67 match GitHub, 2 partly fixed (#536, #549), 1 regression (#491: fixed on Linux, but its
  fixture now fails on Windows, finding 1, from the #192 fix eca4d1a2),
  1 not verifiable (#557, masked by the open #595), 1 design (#499, ruled out). One more regression of main is
  finding 2 (from the #141 fix, seen in the #482/#483 fixture wx-v7-native).

## 1. (Windows) A second `uses:` of the same action in other letter case fails the job: "copy the action for the job: mkdir ...: Cannot create a file when that file already exists"

- OS: Windows. Linux matches GitHub.
- lci: main 4b225af1. 5b2d0a9 runs the job (regression of main).
- Fixture: `fixtures/wz-min-runnum` (job `usescase`), GitHub run: see #491.

```yaml
steps:
  - uses: Actions/GitHub-Script@v8
    with: {script: "core.info('c1')"}
  - uses: actions/github-script@v8
    with: {script: "core.info('c2')"}
```

- Expected (GitHub): both steps pass, job success.
- Actual (main, Windows): the second step fails:
  `##[error]copy the action for the job: mkdir %TEMP%\tn-state\actions\_legs\leg-<n>\actions\github-script\<sha>\files: Cannot create a file when that file already exists.`
  The job fails. On 5b2d0a9 the job passes (the c2 marker is printed).
- Likely cause: `internal/runner/actioncopy.go:44` (`actionRoot`, commit eca4d1a2, the #192 fix) keys
  `lr.actions.roots` by the path as written, so the key is case-sensitive. NTFS is not. The second spelling copies
  into the existing leg copy (`copyTree`), which fails; `os.RemoveAll(dst)` at line 63 then also deletes the first copy.
- Repro: `python findings/tn_tool.py win wz-min-runnum` (main build), or any workflow with two spellings of one action.
- Severity: medium (false red on Windows; GitHub action names are case-insensitive).
- Duplicate check: none on sankalphs/lci or Sathvikar01/lci.

## 2. setup-go v7: a Go-form pre-release without the go prefix (`go-version: 1.22rc1`, go.mod `go 1.22rc1`) matches no version; GitHub v7 installs 1.22rc1

- OS: both. lci: main 4b225af1. 5b2d0a9 matches GitHub here (regression of main).
- Fixture: `fixtures/wx-v7-native` (jobs `v7forms`, `vfile` leg `v7`). GitHub run:
  https://github.com/sankalphs/lci-difftest/actions/runs/48023038555 (setup-go `v7` = v7.1.0; the run fails at
  its planted step only).

```yaml
- id: d
  uses: actions/setup-go@v7
  with: {go-version: 1.22rc1, cache: false}
# vfile, v7 leg: go-version-file: vf/rc/go.mod   (the file has: go 1.22rc1)
```

| marker | GitHub (setup-go@v7) | 5b2d0a9 | main 4b225af1 Windows | main 4b225af1 Linux |
|---|---|---|---|---|
| v7forms `d` (`go-version: 1.22rc1`) | success/1.22rc1 | success/1.22rc1 | success/1.24.0 + warning | success/1.24.0 + warning |
| vfile `v7_rc` (go.mod `go 1.22rc1`) | success/1.22rc1 | success/1.22rc1 | success/1.27.4 (host go) | step fails |
| vfile `v7_tc`, `v7_tcrc` | 1.22.12, 1.21.13 | match | match | 1.23.4, step fails (follow-on) |

- Actual (main): `##[warning]requested go 1.22rc1 (go-version), found 1.24.0 at ...\tools\go\1.24.0\...; setup-go
  cannot read "1.22rc1" as SemVer (use 1.22.0-rc.1)` and `##[notice]lci could not get go 1.22rc1 into the tool cache:
  no go release for <os>/amd64 matches 1.22rc1`. The tool cache holds go 1.22rc1 at that time (steps `e`
  `go1.22rc1` and `f` `1.22.0-rc.1` install it and match GitHub). On Linux the `v7_rc` step fails with
  `go is not installed or not on PATH (requested 1.22rc1)` because this WSL host has no go on PATH; a host with a go
  gets the wrong version, as on Windows.
- Likely follow-on (Linux, from reading the code): the failed `rc7` step does not export `GOTOOLCHAIN=local` (`internal/shims/setup.go:1037`), so
  the later v7 steps read the `toolchain` line of go.mod: `v7_tc` 1.23.4 (GitHub 1.22.12), `v7_tcrc` fails
  (`toolchain go1.22rc1`). With a passing `rc7` these match, as on Windows.
- Likely cause: `internal/shims/version.go:306`: the `goFormPreRE` rule (commit 54443827, the #141 fix) returns
  "cannot read as SemVer" for `1.22rc1` with every setup-go major. #141 is about setup-go@v5, which refuses this form.
  `goNativeRequest` (`internal/shims/setup.go:437`) converts only the `go`-prefixed form for v7.1+, and commit 25885bb4
  (#483) passes `1.22rc1` from go.mod to the same rule.
- Repro: `python findings/tn_tool.py both wx-v7-native` (main build), then `python findings/tn_tool.py cmp wx-v7-native`.
  Checked on a cold and a warm private tool cache (`--tag warm`): the same result.
- Severity: medium (setup-go@v7 with a Go-form rc request: wrong go with a warning, or a false red).
- Duplicate check: none (searched `1.22rc1`, `setup-go v7 rc`, `Go-native rc`); #141 (closed) is v5 only.

## Fixtures

- `fixtures/tn-vmseed`: seeds node 22.23.5 into the private `-vm` tool cache (setup-node), for vm-nodefork2/vm-noderun.
- `fixtures/tn-reuse`: two `npm ci` steps after setup-node in one job, `reuse: [npm-ci]`; local only (no GitHub run).
  Shows that npm ci reuse inside one run still works on main (Linux).
- Drivers: `findings/tn_tool.py` (env `TN_SUFFIX`, `TN_FORCE`, `TN_PARALLEL`, `TN_SEED_WIN`, `TN_SEED_WSL`),
  `tn_vz.py` (multi-commit reuse; `TN_VZ_BASE=1` = 5b2d0a9, added but not run), `tn_vx.sh` + `tn_vxsum.py` (#543/#544 local bare repo),
  `tn_local.sh` (a fixture in a local scratch repo; `TN_CACHE=1` drops `--no-cache`), `tn_reuse.sh`, `tn_wsl_misc.sh`,
  `tn_wlog.sh`, `tn_wruns.sh`, `tn_wgrep.sh`, `tn_chain*.sh`.

## Comment candidates

- **#536** (checked on main 4b225af1): `vs-min-outctx` matches. In `vs-min-outctx2` the nested outputs now match,
  but at job level a composite output sees `github.action_path` as `''`, not null: `toJSON(github.action_path) == 'null'`
  GitHub true, main false; `== '""'` GitHub false, main true (both OS). Cause:
  `internal/runner/action.go:481` copies `saveCtx.Github.ActionPath`, a Go string (`''` at job level).
- **#549** (checked on main 4b225af1): `id: " sid "`, `id: |` and `needs: "a "` are now accepted (with the `uses:`
  blank removed the fixture gives `b.VY_IX="v"`, `b.VY_IY="w"`, as GitHub). The fixture still fails:
  `uses: "./.github/actions/show "` (trailing blank, local action) gives `Can't find 'action.yml', 'action.yaml' or 'Dockerfile' under './.github/actions/show '`; GitHub runs it
  (`b.VY_IX=v`, `b.VY_IY=w`). On 5b2d0a9 the file was refused at load, so this step never ran; 5b2d0a9 with
  the id blanks removed fails with the same `uses:` error. #378 covers remote `uses:` only.
- **#557** (checked on main 4b225af1): not verifiable. `vz-nest` matches GitHub on both OS, but npm ci reuse never
  applies across runs, so the fixed path does not run: Windows `##[notice]npm ci is not reused: cannot find the version
  of npm at %TEMP%\lci-<n>\_lci\node\22.24.0-x64\npm.cmd`; Linux has no notice, and `npm ci` runs (`added 3 packages`).
  This is the open #595. 5b2d0a9 reused at commit 2 and gave `x@1.0.0`. Fix 89b4612d has unit tests only.
- **#595** (checked on main 4b225af1): more evidence. vz-nest (two commits, `--isolate`) and vz-keys2 never reuse on
  Windows (the notice above: the per-leg `npm.cmd` launcher). On Linux, reuse across runs never hits (no notice), but
  reuse inside one run still hits (`fixtures/tn-reuse`: `lci: npm ci did not run; node_modules in . is the result of an
  npm ci with the same inputs`), as the per-run `npm_config_prefix` in the key (`internal/runner/reuse.go:162`) predicts.

## Notes

- Many reports show `steps differ` where the recorded GitHub job has an empty step list or `None` step results
  (#522, #523, #526-#530, #533). The markers match in all of them.
- #518: the GitHub Windows leg was cancelled by fail-fast; main fails `anch` on Windows with the same text as the
  GitHub Linux leg.
- #519: two legs with the same name; the harness pairs them in another order. The values match.
- #525: run with `--parallel 1`, so the overlap of the two workflows is not tested.
- #558-#560 (vz-keys2): on Windows no npm ci is reused (#595), so the Windows match does not test the fixes. On
  Linux reuse inside one run works (`fixtures/tn-reuse`), and vz-keys2 matches GitHub with no wrong reuse
  (5b2d0a9 reused 5 steps there), so the fixes are checked on Linux.
- #535: run with `TN_PARALLEL=2` (`--parallel 2`) on a cold private tool cache (`tn-state-race`). 5b2d0a9 failed the
  Linux leg `a` (zig not found); main matches on both OS. One run only; a race can pass by chance.
- #534: the Linux vm legs ran twice. The first run had no seed (WSL `/tmp/tn-bin` was cleared) and is not used.
- #538: the submodule now comes over HTTPS on both OS and the version markers match. The submodule's local git config
  still has small diffs: GitHub has `gc.auto` (and `http.https://github.com/.extraheader` with persist-credentials);
  Windows lci has `core.symlinks`. #69 (closed) covers `gc.auto`; the extraheader is the token, which lci does not write.
- #557: a two-commit `--isolate` copy of vz-nest without setup-node (host node, which avoids #595) could verify the
  fix. Not run (time).
- Not run (optional extras of chain 1, stopped for time): wz-gs2, vj-change, vl-rx, vk-fuzz1/2, vo-gen2/3, vp-gen1b,
  vr-gen1, vr-jif, vr-cancel2, vn-conc, vn-wfcase, vy-fuzz2, vf-cache, vd-misc, vg-proc2. The minimal fixtures of
  those issues ran and match.
- wy-pyspec `orr` (`3.12 || 3.13`): main gave 3.12 on a cold cache, 3.13 (= GitHub) on a warm rerun: cache state.
- wx-gomod (#483): on Linux `tab`/`lead` fail with `go is not installed or not on PATH`: this WSL host has no go on
  PATH. GitHub uses the image go. lci reads "no version" from the file, as GitHub.

## Checked and matching

All on main 4b225af1, both OS unless noted. The before build (5b2d0a9; 19bae3c2 for #553/#554) differed in each,
except where noted.

- #481 (ww-min-unreg): A stop token that is a command name (accepted with the flag) unregisters that command after...
- #482 (wx-min-gonative, wx-v5-gonative, wx-inputs): setup-go: versions with a `go` prefix pass in lci; GitHub v5/v6 fail every `go...` version,...
- #483 (wx-min-v6rc, wx-gomod, wx-gomod2): setup-go reads the go line of go.mod more loosely than the action: `go 1.22rc1` on v5/v6, a...
- #484 (wx-baseurl (cold and warm cache)): setup-go go-download-base-url / GO_DOWNLOAD_BASE_URL: lci uses the cached go; GitHub install...
- #485 (wv-node-pnpm, wv-node-cache2): setup-node `cache:` error texts differ from the action: lower case, no final `.`, generic te...
- #486 (wy-min-pyspec, wy-pyspec (warm), wy-pyfile): setup-python `python-version` input: `!=3.12`, `>=3.11,<3.13` (comma), `latest`, `stable` pa...
- #487 (wy-min-pipmajor, wy-pipmajor): setup-python shim applies `pip-version` / `pip-install` to majors that do not have them (v5:...
- #488 (wy-min-uvfile, wy-uvfile): setup-uv v10: `version-file: .tool-versions` with a `python` line does not set `UV_PYTHON` (...
- #489 (wy-min-uvfile, wy-uvfile): setup-uv `version-file` with uv pinned as a dependency (pyproject `dependencies`, `requireme...
- #490 (wz-min-runnum): A skipped run: step without id does not take a `__run` name: later run steps get a lower GIT...
- #492 (vc-min-cache-hardlink): actions/cache restore writes through hard links: a file outside the cache path gets the cach...
- #493 (vc-min-cache-savelink): actions/cache save drops hard links inside the cache path: restored names are separate files
- #494 (vc-min-comp-exitcode): A failed step inside a composite action loses its exit code (failures[].exit_code -1, no "ex...
- #500 (vg-min-pwd (Linux)): Linux: lci sets PWD for every step shell; GitHub gives python, pwsh and custom shells no PWD...
- #501 (vf-min-cache-emptydir): actions/cache restore fails when an empty directory is where the entry has a file; GitHub (t...
- #502 (vf-min-cache-modes (Linux)): actions/cache restore ignores the umask: group/other write bits come back; GitHub's tar (non...
- #503 (vf-min-cache-mtime): actions/cache rounds mtimes to the nearest second; GitHub keeps sub-second mtimes, so `make`...
- #504 (vf-min-win-names (Windows)): actions/cache save leaves out a directory junction; GitHub's tar stores it as a link and restor
- #505 (vf-min-win-names (Windows)): Names that end in a dot or a space: actions/cache save and upload-artifact fail; GitHub saves, 
- #506 (vh-min-ghtoken): A called workflow that declares a secret named `GITHUB_TOKEN` (any case) runs in lci; GitHub...
- #507 (vj-min-inmeta): action.yml input `required: 'true'` (quoted), `required: maybe` or a mapping `description:`...
- #508 (vj-min-inmeta): action.yml input `Default:` / `DEFAULT:` (key in another case) is ignored by lci; GitHub use...
- #509 (vj-min-mainexpr): A literal-only expression in `runs.main` / `runs.post` (`main: "${{ 'index.js' }}"`): GitHub...
- #510 (vj-min-postreload): Post of a local node action: GitHub reads action.yml again when the post runs; lci uses the...
- #511 (vj-min-planrecheck): Local action classified at plan time: an earlier step that rewrites an unknown-`using` or do...
- #512 (vj-min-pwdmask): GitHub masks `pwd=<value>` and `password=<value>` in step logs (any case) without a secret;...
- #513 (vj-meta): action.yml with a YAML tag (`default: !!str 010`): GitHub's action reader refuses every tag...
- #515 (vl-min-rx): GitHub masks credential patterns without a secret (URL `user:pass@`, `ghp_`/`gho_`/`ghs_`/`g...
- #516 (vk-min-creol): A workflow or action.yml with CR-only (or mixed CR/LF) line ends keeps the source text of ty...
- #517 (vk-min-neginf): `if: -.inf` (a YAML float, not an expression) makes lci refuse the workflow; GitHub reads th...
- #518 (vk-min-actanchor): A YAML anchor anywhere in a local action.yml runs in lci; GitHub cannot load the action ("An...
- #519 (vk-min-bignum): A matrix number keeps its full double value in step expressions; on GitHub a step sees the n...
- #520 (vi-min-depupload2): Remote JavaScript actions get no artifact service: `@actions/artifact` uploads fail with "Un...
- #522 (vo-min-idxcmp): A comparison inside an index or a `.*` receiver is decided by act's rules: `fromJSON('[10,20...
- #523 (vo-min-nestidx): An index inside an index, or a `.*` receiver, that needs another lci rewrite is evaluated wi...
- #524 (vn-min-concval (two runs)): A concurrency group that evaluates to `''` runs green in lci with no gap; GitHub fails the j...
- #525 (vn-min-wfcase): Workflow-level concurrency groups that differ only in case cancel each other in lci; on GitH...
- #526 (vp-min-opkind2): The receiver of an index is typed by plain act: `('_' < 'a' && fromJSON('{"1":"o"}') // from...
- #527 (vp-min-lazy2): A `format()` that GitHub never evaluates turns off lci's index rewrites around it: `fromJSON...
- #528 (vp-min-struct2): `job` and `steps.<id>` are still falsy where a rewrite reads them before `structTruthy`: `fr...
- #529 (vp-min-struct2): `structTruthy` does not wrap a context in parentheses with a property after it: `(steps).st...
- #530 (vr-min-ghwhole): `githubWhole` copies the github context: `github['event'] == github.event` is false (GitHub...
- #531 (vr-min-jobstar): `job.*` outside a composite action is not flattened: `contains(job.*, 'success')` is false a...
- #532 (vr-min-stepscancel): `stepsCancelled` misses computed and filter reads: after a job timeout `steps[env.ID].outcom...
- #533 (vr-min-compcancel): A composite action that starts after the job timeout (`if: always()`) skips its inner steps...
- #534 (vm-nodefork2, vm-noderun (seeded node 22.23.5)): A setup action that uses @actions/tool-cache (buildjet/setup-node) overwrites lci's node/<v>...
- #535 (vm-race; Linux, one run; Windows matched before too; `--parallel 2`, private state `-race`): Parallel legs share one RUNNER_TOOL_CACHE: two legs that install the same tool on a cold cac...
- #537 (vs-min-envwith): Step if: and env: read github.action_repository/action_ref of the step itself (or ''); GitHu...
- #538 (vv-subssh): --isolate: checkout `submodules:` fetches a `git@github.com:` submodule over SSH; actions/ch...
- #539 (vv-min-hang (61 s, was 200 s)): --isolate: job timeout-minutes does not stop the checkout shim's git: lci kills only the dir...
- #540 (vv-min-lock): --isolate: a second actions/checkout fails on a stale .git/index.lock or .git/shallow.lock;...
- #541 (vv-min-lock): --isolate: checkout fails when preparing the existing clone fails (unmerged index, clean: fa...
- #543 (vx-min-prtypes + local bare-repo repro (Windows, WSL; 5b2d0a9 shows the bug)): `pull_request` with `types: []` or `types: ~`: GitHub runs the workflow for opened and synch...
- #544 (vx-min-upstream + local bare-repo repro (Windows, WSL; 5b2d0a9 shows the bug)): Branch whose upstream has another name (`git checkout -b feat origin/main`): push paths diff...
- #546 (vy-min-matrixmap): A mapping anchored in `strategy.matrix` and used by alias as `env:`/`with:`/`outputs:` keeps...
- #547 (vy-min-anchorcomment): An anchor followed by a comment, with the value on the next line (`X: &a # c` + `0x10`), kee...
- #548 (vy-min-unibreak): A raw LS, PS or NEL (U+2028, U+2029, U+0085) inside a quoted scalar shifts lci's line count:...
- #550 (vy-min-laterdoc): A later YAML document with a syntax error or an unknown alias makes lci refuse the workflow;...
- #551 (vy-min-ltwf): `<<` keys outside `env:`/matrix are refused (step `with:`, job `outputs:`, call `with:`, `wo...
- #552 (vy-min-actcp1252): A local action.yml that is not valid UTF-8 fails the step in lci; GitHub's action reader rep...
- #553 (vy-min-calleecp1252): (main only) A called workflow with a non-UTF-8 byte runs on main (Windows-1252); GitHub refu...
- #554 (vy-min-actsigned): (main only) action.yml typed with workflow rules: composite env `-0x10` fails the step and `...
- #555 (vz-hk (two commits)): reuse: [npm-ci] skips npm ci when only an input of a dependency install script changed (env,...
- #556 (vz-hksnap (three commits)): --isolate npm-ci-snapshot restores a dependency install script's output after a repo file it...
- #558 (vz-keys2; Linux only, Windows masked by #595): reuse: [npm-ci]: npm ci in a workspace folder installs only that workspace, but has the key...
- #559 (vz-keys2; Linux only, Windows masked by #595): reuse: [npm-ci]: a git-ignored package.json is not in the key: a changed root script or depe...
- #560 (vz-keys2; Linux only, Windows masked by #595): reuse: [npm-ci]: ${VAR} in .npmrc is read with the file text only: npm ci with another value...

## Ruled out

- #499 (`vd-min-warmname`): still differs as on 5b2d0a9; closed as design (commit 46f0042d, ADR 0073 shared tool cache).
- vz-nest / vz-keys2 reuse that never applies on main: the open #595 (not a new finding).
- wx-v7-native Linux `v7_tc`/`v7_tcrc`: follow-on of finding 2, not a separate bug.
- `NPM_CONFIG_PREFIX` in step env (wv-node-pnpm): ADR 0138 per-leg npm prefix (the #45 fix), design.
- setup-* requests that the action cannot read (#482 `go1.24.4` on v5/v6, wx-inputs `1.24.04`/`1.24.4.1`/`Go1.24.4`,
  #486, #488/#489 on Linux): the step passes with the host tool, a warning and the gap `failure:version-mismatch`
  (fails under `--strict`). ADR 0041 documents this.
