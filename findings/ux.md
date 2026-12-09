# UX: special environment variable names (GITHUB_ENV, env:, composite env:)

lci build: 5b2d0a9 (`lci 0.0.0-dev+5b2d0a9`, Windows and WSL). Area: names the runner treats specially, read by
`run:` steps, a local node24 action (`process.env`, main and post) and a local composite (caller step `env:`,
inner step `env:`, inner node action), and through expressions.

## 1. toolchains: local: a node action's node is looked up on the step PATH: a `node` on GITHUB_PATH runs the action script (false green); a step `env: PATH` fails it

- OS: fake node on GITHUB_PATH: both (Windows host and WSL). Step `env: PATH`: Windows only (WSL has no host node,
  so with `toolchains: local` every node action fails there; the `control` job shows it).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/48248169993 (`ux-min-nodepath`, with control
  job) and https://github.com/sankalphs/lci-difftest/actions/runs/48247210819 (`ux-nodepath`). Both fixtures have
  `.lci.yml` `toolchains: local`.
- Expected (GitHub): a node action always runs with the runner's own node (externals), whatever the step PATH is.
  - `fakenode`: an earlier step puts a dir on GITHUB_PATH with a fake `node` (sh script) and `node.cmd` that only print
    `DIFF::fakenode_ran=<args>`. The node action runs with the real node, prints its markers and sets output `nv=1`
    (`fk_outcome=success nv=1`).
  - `steppath`: the `uses: ./.github/actions/uxnode` step has `env: PATH: ${{ runner.temp }}/ux-step-PATH`. The
    action runs and the step passes; `process.env.PATH` is the step value.
  - `control` (no PATH change): passes.
- Actual (lci):
  - `fakenode` (Windows and WSL): the fake node runs the action. Main and post print
    `DIFF::fakenode_ran=<workspace>/.github/actions/uxnode/index.js` / `post.js`. The action code never runs. The step
    and post are green with no output (`fk_outcome=success nv=`). On WSL there is no host node at all, yet the job is
    green.
  - `steppath` (Windows; `control` passes there): the step fails with
    `##[error]node is not installed or not on PATH; node actions run with the local node`.
  - `control`: Windows passes; WSL fails (no node on the host: environment, not part of this finding).
- Minimal fixture (`fixtures/ux-min-nodepath`, `.lci.yml`: `toolchains: local`; `control` job not shown):

```yaml
jobs:
  fakenode:
    runs-on: ${{ matrix.os }}   # ubuntu-latest, windows-latest
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - run: |
          d="$RUNNER_TEMP/ux-ge-fakenode"; mkdir -p "$d"
          printf '#!/bin/sh\necho "DIFF::fakenode_ran=$*"\nexit 0\n' > "$d/node"; chmod +x "$d/node"
          printf '@echo DIFF::fakenode_ran=%%*\r\n@exit /b 0\r\n' > "$d/node.cmd"
          echo "$d" >> "$GITHUB_PATH"
      - id: n
        uses: ./.github/actions/uxnode      # runs.using: node24, writes nv=1 to GITHUB_OUTPUT
        with: {prefix: fk, names: UXNONE}
      - if: always()
        run: echo "DIFF::fk_outcome=${{ steps.n.outcome }} nv=${{ steps.n.outputs.nv }}"
  steppath:
    steps:
      - uses: actions/checkout@v4
      - id: n
        uses: ./.github/actions/uxnode
        env:
          PATH: ${{ runner.temp }}/ux-step-PATH
        with: {prefix: sp, names: UXNONE}
```

- Repro: `python harness/difftest.py all ux-min-nodepath`.
- Scope: with the default `toolchains: download` the node comes from the tool cache and the step PATH is not read
  (`ux-names`: node actions after GITHUB_PATH and step `path:` changes match). The lookup is reached with
  `toolchains: local` / `LCI_TOOLCHAINS=local`. Source reading only (not run): the same lookup runs in download mode
  when the node download fails (ADR 0043: "With `toolchains: local`, or when the download fails, it is the `node` on
  PATH"), and a `setup-node` or `node_modules/.bin` entry on GITHUB_PATH would then pick the node of the action.
- ADR: ADR 0043 says "the `node` on PATH" without saying whose PATH. Its reason for the rule is "as the GitHub runner
  uses its own bundled node, not the node of `setup-node` (Sathvikar01/lci#66, ADR 0073)". The step PATH (GITHUB_PATH entries,
  step `env: PATH`) is the PATH that setup-node changes, so the lookup goes against the ADR's own reason. The host
  PATH of lci would keep it. If the step PATH is meant, this is a design question, not a bug.
- Likely cause: `internal/runner/action.go` `actionNode` (5b2d0a9 ~line 448): `lr.ws.LookPath(ctx, "node", env)` with
  `env` = `processEnv` of the step (step `env: PATH`, GITHUB_PATH entries first). `shims.ProbeLocal` also runs the
  found `node --version` with the step env; a probe output that does not parse gives no mismatch note, so the fake
  node runs silently.
- Severity: low-medium (opt-in mode or offline fallback; false green in the fake-node case, false red in the
  step-PATH case).
- Duplicate check: `gh issue list --state all --search` "node action PATH", "toolchains local", "local node",
  "node is not installed", "fake node" on `sankalphs/lci` and `Sathvikar01/lci`: no match. Related, different:
  #330 and #568 (GITHUB_PATH entries in the shell lookup); Sathvikar01/lci#66 (run JavaScript actions with their
  action runtime instead of the job's node: the download-mode fix this falls back from).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| ux-names (6 jobs incl. planted failure: GITHUB_ENV / job / step / composite env of ~37 special names; run, node main/post, composite inner run and node; expressions; effects; TEMP/TMP/HOME/SHELL/PWD; lower-case `path`; MSYSTEM/EXEPATH/PLINK_PROTOCOL; NODE_OPTIONS levels) | diffs: known #58/xh-5, #130, #64, #161, host PWD; bash TMP (Ruled out) | diffs: known #58/xh-5, #130, #64, #161, #500 | 48246870379 |
| ux-nodepath | diffs (finding 1) | diffs (finding 1; `steppath` not valid on WSL: no host node) | 48247210819 |
| ux-min-nodepath (with `control` job) | diffs (finding 1: `fakenode`, `steppath`; `control` matches) | diffs (`fakenode` = finding 1; `control` and `steppath` fail: no host node in WSL) | 48248169993 |
| ux-min-acturl (ACTIONS_* service vars in a node action before/after GITHUB_ENV) | diffs (#161 comment) | diffs (#161 comment) | 48248175256 |
| ux-min-gbtmp (Windows bash TMP after GITHUB_ENV TMP=; rerun with 8.3 custom shell paths) | diff `bash_TMP`/`launcher_TMP`/`usr_TMP` (host environment, Ruled out) | `base_mount_tmp` (WSL tmpfs, host) | 48247215505, 48247494929 |

## Comment candidates

- **#500** (Linux PWD): a user `PWD` from step `env:` is replaced by lci. A python step and a local node action
  (main and post) with `env: PWD: ux-step-PWD` see `ux-step-PWD` on GitHub; lci gives the working directory
  (`py_steppwd`, `npwd_PWD`: GitHub `step`, lci `runner`). Cause: `internal/executor/local.go` `withPWD` drops every
  `PWD=` and appends its own (run 48246870379, job `tmp (ubuntu-latest)`).
- **#130** (GITHUB_ACTION unset for a local node action without id): side effect: a user `GITHUB_ACTION` from job
  `env:`, step `env:` or a composite inner step `env:` reaches the node action (main and post) in lci; GitHub replaces
  it with `__self`/`__self_N` (`njob_GITHUB_ACTION`, `nstep_GITHUB_ACTION`, `compcn_GITHUB_ACTION`: GitHub `runner`,
  lci `job`/`step`/`cenv`; run 48246870379, jobs `lvl`, `ge`).
- **#64** (node action in a composite: no GITHUB_ACTION_PATH): side effect: a user `GITHUB_ACTION_PATH` from the
  composite inner step `env:` reaches the inner node action in lci; GitHub replaces it with the composite's path
  (`compcn_GITHUB_ACTION_PATH`, `cstepcn_GITHUB_ACTION_PATH`: GitHub `runner`, lci `cenv`).
- **#161** (node actions get no toolkit services): side effect: user `ACTIONS_RUNTIME_URL`, `ACTIONS_CACHE_URL`,
  `ACTIONS_RESULTS_URL`, `ACTIONS_CACHE_SERVICE_V2` (GITHUB_ENV, job, step or composite inner env) reach a local node
  action in lci (dummy). GitHub replaces them in node actions with the runner values (URLs non-empty, ending in `/`;
  `ACTIONS_RUNTIME_TOKEN` also set), both before and after a GITHUB_ENV write (`ux-min-acturl`, run 48248175256:
  `base_*`/`ge_*` GitHub `other-slash`/`other`, lci `unset`/`dummy`). In run steps the user value wins on both
  (`run_*` match). `ACTIONS_ID_TOKEN_REQUEST_URL` (no `id-token` permission): the user value wins on both. (In
  `ux-names` the class `empty` for these URLs was the marker's trailing-`/` handling, not an empty value.)

## Notes

- Classes in markers: `ge`/`job`/`step`/`cenv` = the user dummy of that level, `runner` = another value, `empty`,
  `unset`. No values are printed.
- `GITHUB_ACTION_REPOSITORY` / `GITHUB_ACTION_REF` (GitHub `''` in run steps, local node actions and composite inner
  steps; lci keeps the user value) and `GITHUB_RETENTION_DAYS` (GitHub runner value): XH finding 5 / comment on #58.
- Windows `*_pwd` in node actions (GitHub unset, lci set): the harness starts lci from Git Bash, which exports PWD
  (host environment, as YD).
- Annotations (`ux-names` GitHub logs): `##[error]Can't store NODE_OPTIONS output parameter using '$GITHUB_ENV'
  command.` (8, step stays green) and the Node.js 20 deprecation warning for actions/checkout@v4: lci makes neither:
  #99 (both already listed there, VQ and earlier comments).
- Not run here, covered before: odd GITHUB_ENV names (empty, `=`, leading digit, space, Unicode, 250 chars: XH;
  `=x`: #462 / XH), `Foo` then `FOO` in GITHUB_ENV and case pairs across levels (UC `dupsame`/`duptwo`, YZ), two
  case-variant keys in one `env:` map (refused by both: XH `xh-load1`; literal-expression key: #569), Windows
  GITHUB_ENV `Path=`/`home=` spelling (XH, host env), the 32767-char value boundary (XH big values up to 65536).
  `RUNNER_DEBUG=1` with `@actions/core` `isDebug()` was not run (only a dummy RUNNER_DEBUG value: user value wins).
- Logs: `findings/out_ux_1.log` (ux-names report), `out_ux_2.log` (ux-nodepath), `out_ux_3.log` (ux-min-gbtmp),
  `out_ux_4.log` (ux-min-nodepath), `out_ux_5.log` (ux-min-acturl); paths normalised.

## Checked and matching

- Runner names through GITHUB_ENV in run steps, local node actions (main, post) and composite inner run steps: the
  runner value wins for GITHUB_SHA, GITHUB_WORKSPACE, GITHUB_ENV, GITHUB_OUTPUT, GITHUB_PATH, GITHUB_STATE,
  GITHUB_STEP_SUMMARY, GITHUB_EVENT_PATH, GITHUB_JOB, GITHUB_RUN_ID, GITHUB_ACTIONS, GITHUB_WORKFLOW_REF, GITHUB_API_URL,
  RUNNER_TEMP, RUNNER_TOOL_CACHE, RUNNER_OS, RUNNER_NAME, RUNNER_WORKSPACE, RUNNER_ENVIRONMENT; the user value wins for
  GITHUB_TOKEN, RUNNER_DEBUG, CI, ImageOS, ImageVersion, SHELL, ACTIONS_ID_TOKEN_REQUEST_URL, a plain name. Same at job
  and step level, and from a composite inner step `env:` (inner run step).
- Effects after the poisoning: `steps.o.outputs.v`, a node action's GITHUB_OUTPUT output, GITHUB_ENV, GITHUB_PATH
  (tool found), step summary: all go to the runner files; no file named like the dummy appears; the bash script is in
  RUNNER_TEMP.
- Expressions: `env.GITHUB_SHA == github.sha`, `env.RUNNER_TEMP == runner.temp`, `env.GITHUB_WORKSPACE ==
  github.workspace`, `github.action == env.GITHUB_ACTION`, `github.workflow_ref == env.GITHUB_WORKFLOW_REF` all false
  (env has the dummy); `env.CI`, `env.ImageOS`, `env.GITHUB_ACTION_PATH` give the dummy; `github.action_path == ''`
  and `runner.debug` empty: true.
- NODE_OPTIONS (`--max-http-header-size`, read as `http.maxHeaderSize` in a node action): job env 20000, step env
  30000, composite inner node step env 40000 apply, main and post; GITHUB_ENV `NODE_OPTIONS`, `node_options`,
  `Node_Options` are refused on both OSes (Linux too, any case); a composite inner run step sees its own env value.
- TEMP/TMP/TMPDIR/HOME/SHELL from GITHUB_ENV (dirs under RUNNER_TEMP): python `gettempdir()`, pwsh `GetTempPath()`,
  node `os.tmpdir()`/`os.homedir()`, bash `mktemp` use the user dirs on both; Linux bash sees all five.
- Lower-case step `env: path:` (run step and node action): Linux keeps `path` and `PATH` apart; Windows replaces PATH
  (node sees one key, first entry the dummy); bash still finds `ls`. GITHUB_ENV `path=` + GITHUB_PATH on Linux:
  separate variable, GITHUB_PATH entry first in PATH.
- Windows step `env:` MSYSTEM / EXEPATH: Git bash gets the launcher's values (user value loses) on GitHub and in lci
  (no launcher, PR #139); PLINK_PROTOCOL: user value on both.

## Ruled out

- Windows Git bash `TMP` after GITHUB_ENV `TMP=<RUNNER_TEMP>\ux-ge-TMP` (`ux-min-gbtmp`, runs 48247215505,
  48247494929): GitHub bash (default `shell: bash`, `C:\PROGRA~1\Git\bin\bash.exe` launcher and
  `...\usr\bin\bash.exe`) shows `TMP=/tmp`; lci shows the user dir in all three. python sees the user dir on both,
  TEMP is the user dir in bash on both, and both have `TMP=/tmp` before the write. Since GitHub's own launcher and
  no-launcher bash agree, the lci launcher skip (PR #139) is not the cause. Deciding test, outside lci: on this host
  `C:\Program Files\Git\bin\bash.exe` and `usr\bin\bash.exe` started from powershell with TMP set to a dummy dir
  both print the dummy dir, as lci does; so the host's Git bash itself gives the lci result. Guess at the cause: Git's `/etc/fstab` mounts `/tmp` as
  `usertemp`; the MSYS mount table lives in shared memory and is set by the first MSYS process of the session. On the
  host other Git Bash processes (the harness, the agent shell) keep the table with the host TEMP, so a step's new TMP
  is not `/tmp`; on GitHub each step's bash is the first MSYS process (not proven; host Git 2.55 vs GitHub 2.56.1
  also differ). Host environment: lci passes TMP unchanged (python and node match).
- Linux `base_mount_tmp` (`mount` shows `/tmp` in WSL, not on GitHub): WSL tmpfs, host.
- Windows `*_pwd` in node actions: harness Git Bash exports PWD (host, see Notes).

