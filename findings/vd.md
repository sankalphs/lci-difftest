# VD findings: Deno projects (denoland/setup-deno v1/v2) and custom shells

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL same commit 5b2d0a9. Runs with `--parallel 1` (difftest.json `lci_args`).
`.lci.yml` in every fixture: `remote_actions: true` (setup-deno is a real remote JS action, node24).
Host safety: every job sets `DENO_DIR=$RUNNER_TEMP/deno-dir` and `DENO_INSTALL_ROOT=$RUNNER_TEMP/deno-bin` through
GITHUB_ENV in its first step (the `runner` context is not available in job-level `env:`).

Status: done (3 waves, 6 fixtures, 1 finding (design question), 2 comment candidates).

## 1. (design question) Shared tool cache: setup-deno `deno-binary-name` finds a cached `deno` from an earlier job or run and never installs the renamed binary; the next step fails (false red)

- OS: both. lci 5b2d0a9 (Windows and WSL).
- Design context: ADR 0030 ("`RUNNER_TOOL_CACHE` is `<user cache dir>/lci/toolcache` and is kept") and ADR 0073 (one
  global tool cache, "downloaded once per machine"). No ADR says what remote JS actions that call `tc.find` see. Close
  to #45 (same root: one persistent `RUNNER_TOOL_CACHE` for all jobs, runs and repositories); #45 and its WC comment
  are about files a step writes, this is a remote action that reads the cache and takes another code path. The
  orchestrator may file it as a comment on #45 instead.
- Minimal fixture: `fixtures/vd-min-warmname` (branch fx/vd-min-warmname), self-contained (job `first` fills the
  cache in the same lci run), `.lci.yml` `remote_actions: true`:

```yaml
on: push
jobs:
  first:
    runs-on: ubuntu-latest   # matrix ubuntu/windows in the fixture
    defaults: { run: { shell: bash } }
    steps:
      - run: |
          echo "DENO_DIR=$RUNNER_TEMP/deno-dir" >> "$GITHUB_ENV"
          echo "DENO_INSTALL_ROOT=$RUNNER_TEMP/deno-bin" >> "$GITHUB_ENV"
      - uses: denoland/setup-deno@v2
        with: { deno-version: 2.1.4 }
  renamed:
    needs: first
    runs-on: ubuntu-latest
    defaults: { run: { shell: bash } }
    steps:
      - run: |
          echo "DENO_DIR=$RUNNER_TEMP/deno-dir" >> "$GITHUB_ENV"
          echo "DENO_INSTALL_ROOT=$RUNNER_TEMP/deno-bin" >> "$GITHUB_ENV"
      - uses: denoland/setup-deno@v2
        with: { deno-version: 2.1.4, deno-binary-name: deno_alt }
      - run: deno_alt --version
```

- Reproduce: `python harness/difftest.py all vd-min-warmname`, or in a clone of fx/vd-min-warmname:
  `lci run --json --no-cache --parallel 1`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/48076427595): job `renamed` passes on both
  OSes. Each job is a fresh VM: setup-deno downloads 2.1.4, renames the binary, caches it as
  `deno_alt/2.1.4/x64/deno_alt` and adds that to PATH.
- Actual (lci, Windows and WSL, exit 1): `renamed` fails at `deno_alt --version` (exit 127). setup-deno calls
  `tc.find("deno", "2.1.4")`, finds the entry of job `first` (or of any earlier run of any repository), and only adds
  `deno/2.1.4/x64` to PATH: `deno` is on PATH, `deno_alt` is not. Also seen in vd-misc `warmname` (cache warm from an
  earlier run; run https://github.com/sankalphs/lci-difftest/actions/runs/48075388939): `warm_alt.exe_rel` GitHub
  `deno_alt/2.1.4/x64/deno_alt`, lci `missing`; `warm_plain.exe_rel` GitHub `missing`, lci `deno/2.1.4/x64/deno`.
- Same root, seen by zi (ruled out there as action behavior): with a warm cache setup-deno does not add
  `DENO_INSTALL_ROOT` (default `~/.deno/bin`) to PATH. On GitHub-hosted runners neither case can happen; in lci the
  result of a job depends on what earlier jobs and other repositories put in the tool cache.
- Severity: low/medium (false red; only for actions that take a different path after `tc.find` hits). Options: an
  empty per-run tool-cache view for remote actions (or under `--hosted`), or a documented limit in ADR 0073.
- Likely cause: `internal/runner/env.go:257` sets `RUNNER_TOOL_CACHE` to the global tool cache for every leg.
- Duplicate check: "binary-name", "tool cache persist", "RUNNER_TOOL_CACHE shared", "toolcache warm" on sankalphs/lci and
  Sathvikar01/lci: only #45 (above).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| vd-ver (setup-deno v2 forms: `v2.x`, `~2.1`, `rc` + `deno-binary-name`, canary hash, `canary`, `lts`, `latest`, `''`, blanks, range, `v2.1.x`, YAML `2.10`, invalid/none/missing file, version + file both, `.dvmrc`, `.tool-versions`, 4 setup steps in one job, v1, `cache-hash`) | MATCH (only harness exit-code artifact, see Notes) | MATCH (same) | https://github.com/sankalphs/lci-difftest/actions/runs/48035784570 |
| vd-cli (deno task/check/run/test exit codes, permissions with and without `--no-prompt`, `Deno.exit(265)`, isTerminal, CI/NO_COLOR, pwsh/cmd/python steps) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48035792736 |
| vd-shell (custom shells `deno run -A {0}` + args, TS without ext, `--ext=ts`, `--allow-read={0} {0}`, `deno test/fmt/lint {0}`, node/python/pwsh `-File` templates, deno shell before setup, job and workflow `defaults.run.shell` templates) | MATCH | node.* markers only (WSL has no node: environment) | https://github.com/sankalphs/lci-difftest/actions/runs/48035802326, https://github.com/sankalphs/lci-difftest/actions/runs/48035802457 |
| vd-misc (warm tool cache + `deno-binary-name`, custom shell program from `deno install -g` (Linux script, Windows `vdsh.cmd`, `vdsh.cmd {0}`, `deno.exe run {0}`), `deno-version-file` relative/absolute/`./sub/../`, setup-deno in a local composite (outputs), in a local reusable workflow (job output), matrix `deno: [2.10, '2.1.4', v2.1.x]`, hashFiles of deno files) | 1 diff: finding 1 (`warmname`) | 1 diff: finding 1 | https://github.com/sankalphs/lci-difftest/actions/runs/48075388939 |
| vd-min-warmname (finding 1) | diff: finding 1 | diff: finding 1 | https://github.com/sankalphs/lci-difftest/actions/runs/48076427595 |
| vd-shell2 (per-step keys: deno-generated `vdsh` / `vdsh.cmd` as shell program with args `x1 "y 2"`, `"q&r" s^t "u v" w%VDNOPE%x`, `""`, `"{0}" k\"l m`; tty markers per shell bash/pwsh/custom; `spaces.yml`: deno from a GITHUB_PATH dir with a space, `C:\Program Files\PowerShell\pwsh.exe -File {0}` unquoted and quoted, powershell.exe full path `-File {0}`, Linux `/tmp/vd sp/deno` unquoted, quoted, backslash-escaped) | exit code form only (`-196608` vs `4294770688`, #72) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48076437353, https://github.com/sankalphs/lci-difftest/actions/runs/48076437414 |

## Comment candidates

- **#99** (low) A custom shell program that is not found (`shell: deno run -A {0}` before setup-deno): GitHub adds an
  error annotation `deno: command not found` (vd-shell, both OSes, job logs 147372137585 / 147372137686, line
  `##[error]deno: command not found`). lci fails the step the same way (outcome failure) but makes no annotation; the
  text is only in `result.json` `error` (`shell deno: deno is not on PATH: program not found (run: lci doctor --json)`).
- **#161** setup-deno posts with `cache` NOT enabled: lci adds one `Caching is not available. Caching is skipped.` warning
  per setup-deno step (10 in vd-ver `forms`); already in #161. `cache-hash` without `cache: true`: `cache-hit` output is
  `false` on both (restoreCache catches the service error), so the output matches; the extra
  `Failed to restore: getCacheEntry failed: Cache Service Url not found` warning is #161.

## Notes

- Harness artifact: vd-ver `forms` lists lci exit codes `[1, 1, 1]` and GitHub `[]`. These are the three failed
  setup-deno steps under `continue-on-error` (`foo`, `9.9.9`, missing file). GitHub logs no "Process completed with exit
  code" line for a JS action, so the GitHub list is empty. Outcomes match (`f.bad/none/nofile=failure`).
- Downloads on the hosts (setup-deno writes into lci's `RUNNER_TOOL_CACHE`): deno 2.9.8, 2.1.14, 2.0.0-rc.10 (as
  `deno_rc`), canary 5b0eb7fb (same hash as `canary` latest at run time).

## Checked and matching

- setup-deno v2 outputs `deno-version`/`release-channel` for every form above; `deno --version` and the tool-cache
  path of the `deno` on PATH after 4 setup steps in one job (newest first); `DENO_INSTALL_ROOT` position in PATH
  (cold tool cache: Linux 1, Windows 4); `deno install -g` exit code; installed tool not on PATH on both (deno puts it
  in `$DENO_INSTALL_ROOT/bin`, the action adds `$DENO_INSTALL_ROOT`); renamed binary (`deno-binary-name`) as a custom
  shell program found through the action's `addPath`.
- setup-deno v1 (node20) outputs incl. `is-canary`.
- Post steps: one `Post Run denoland/setup-deno@v2` per setup step (10), all success, also after failed mains.
- deno exit codes: task (ok 0, `exit 3`, missing command 127, `&&` 4, `||` 6, sub-process 42, dependency 3, unknown
  task 1), check (1/0), run (type error without check 0, with `--check` 1), permission denied 1 (no hang, also with
  `--no-prompt`), `Deno.exit(265)` = 9 from bash (Windows too), 265 from python on Windows, uncaught throw/reject 1,
  missing file 1, test pass/fail. Deno sees stdin/stdout/stderr not a TTY, `stdin.read` = null, `CI=true`.
- Custom shells: script file has no extension for `deno`/`node`, `.py` for `python {0} ...`, `.ps1` for
  `pwsh -NoLogo -File {0}`; extra args (`a1 "b 2" '' c\d` -> 4 args); CRLF in the script on Windows, LF on Linux, no
  BOM; extensionless TS runs (deno 2.1.4); `deno test/fmt/lint {0}` outcomes; working-directory; pwsh `-File` fix-ups
  (`$ErrorActionPreference=Stop`, exit 6 from `$LASTEXITCODE`); job `defaults.run.shell: deno run -A {0}` with
  `working-directory: sub` and a `shell: bash` override; workflow-level `defaults.run.shell` template with extra args,
  permission failures under it.

- vd-misc + vd-shell2: a `.cmd` file (from `deno install -g`, found through GITHUB_PATH + PATHEXT) and `vdsh.cmd {0}`
  as custom shell programs on Windows, a deno-generated sh script on Linux, `deno.exe run -A {0}` (Windows runs, Linux
  fails): outcomes and, per step (vd-shell2, one key per step), argc, args and extension match: `x1|y 2`,
  `q&r|st|u v|w%VDNOPE%x` on Windows (cmd removes `^`) and `q&r|s^t|...` on Linux, `""` = one empty arg, `"{0}" k\"l m`
  = `k"l|m`. (vd-misc printed one key for three steps; only the last step was compared there.)
- vd-shell2 `spaces.yml`: deno copied into a GITHUB_PATH dir with a space runs as a custom shell program and from bash
  (both OSes); a `shell:` program path with a space fails on both, quoted or not (`C:\Program Files\...\pwsh.exe`,
  `"/tmp/vd sp/deno"`, `/tmp/vd\ sp/deno`); `powershell.exe -NoProfile -File {0}` by full path fails on both (no
  `.ps1` extension for a full-path program; exit `-196608`, lci prints it unsigned, #72).
- tty per shell (vd-shell2): deno sees stdin/stdout/stderr not a TTY and `stdin.read` = null under bash, pwsh and a
  custom deno shell, both OSes. `deno-version-file` relative, absolute
  (`${{ github.workspace }}/...`) and with `./sub/../`; setup-deno inside a local composite (composite outputs, PATH
  for the later job steps); setup-deno in a local reusable workflow with a job output; matrix value `2.10` -> `2.1` ->
  2.1.14; hashFiles of `**/deno.json`, `**/*.ts` with a `!` pattern, no `deno.lock` (''), `sub/.dvmrc`.
- Annotations (o_annot_cmp.py, all 4 fixtures): only the Node.js 20 deprecation warning (#99), the `Caching is not
  available` warnings (#161) and the missing-shell error (comment candidate #99 above). The vd-misc Linux `cmdshell`
  job also has GitHub-only `vdsh.cmd: command not found` / `deno.exe: command not found` errors (same #99 candidate).

## Ruled out

- vd-shell Linux `node.*` markers: WSL has no node (environment, BRIEF).
- Warm lci tool cache (2.1.4 cached since zi): setup-deno takes `tc.find` and does not add `DENO_INSTALL_ROOT` to PATH
  (zi already ruled this out as action behavior). PATH/install-root markers were taken only in cold jobs.

## Left behind

- Fixtures `fixtures/vd-ver`, `vd-cli`, `vd-shell`, `vd-misc`, `vd-min-warmname`, `vd-shell2` (uncommitted, for the
  orchestrator) and their fx/vd-* branches on sankalphs/lci-difftest. Logs findings/out_vd_1.log, out_vd_2.log, out_vd_3.log.
- lci action cache, both hosts: new `denoland/setup-deno/11b63cf76cfcafb4e43f97b6cad24d8e8438f62d` (the v1 tag;
  6.9 MB Windows, 7.5 MB WSL) and its `refs` entries. The v2 copy (22d081ff) was there before.
- Removed: tool-cache entries deno 2.9.8, 2.1.14, 0.0.0-5b0eb7fb..., deno_rc 2.0.0-rc.10 on both hosts (about 500 MB
  Windows, 580 MB WSL); `deno/2.1.4` was there before (zi) and stays. GitHub caches
  `deno-cache-{Linux,Windows}-X64-cache-vd-6cdb94c0...` (250 + 238 bytes) deleted. Work clones in
  %TEMP%\lci-difftest-work and WSL ~/difftest-work deleted. No --isolate runs, so no lci-slots entries.
- Home check after all runs: no `~/.deno` on either host; `%LOCALAPPDATA%\deno` (2026-12-07) and WSL `~/.cache/deno`
  (2026-12-06) are older than these runs (zi) and got no new files. RUNNER_TEMP dirs (deno-dir, deno-bin, vdsh,
  `vd sp`) are gone (lci removes them per leg); WSL `/tmp/vd sp` removed by the fixture.
