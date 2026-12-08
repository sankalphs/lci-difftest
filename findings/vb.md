# VB findings: .NET with actions/setup-dotnet (real JS action, v4/v5)

lci: Windows and WSL `lci` at 5b2d0a9. setup-dotnet runs as a remote action (`.lci.yml` `remote_actions: true`).
Every job keeps installs out of `~`: a first step writes `DOTNET_INSTALL_DIR`, `NUGET_PACKAGES`,
`NUGET_HTTP_CACHE_PATH`, `NUGET_PLUGINS_CACHE_PATH`, `DOTNET_CLI_HOME` under `$RUNNER_TEMP` to `GITHUB_ENV`; the
workflow `env:` sets `DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=false`, `DOTNET_GENERATE_ASPNET_CERTIFICATE=false`,
telemetry/nologo off.

Earlier coverage, not repeated: ws (version forms, global.json rollForward, DOTNET_ROOT, --list-sdks,
TreatWarningsAsErrors, nuget.config of source-url -> #427 comment), yl (build/test/run rc, csc matcher -> #96),
xt/ze (lock files, format, cache -> #161/#57).

No new bugs. One comment candidate (#209, host side effect of .NET first-run, seen on this host before my runs).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| vb-dotnet (run 1, my fixture error: `runner.temp` in workflow `env:`) | same refusal (lci `config.workflow_invalid`, GitHub startup failure) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48031592547 |
| vb-dotnet | MATCH (59 markers); exit-code list: errs only (harness artifact, Ruled out) | MATCH (64 markers); exit codes: errs (artifact) + 134/137 missing (#72, fixed after 5b2d0a9) | https://github.com/sankalphs/lci-difftest/actions/runs/48031793323 |

Logs: `findings/out_vb_1.log`, `findings/out_vb_2.log`. Annotations: `python findings/o_annot_cmp.py vb-dotnet`.

## Comment candidates

- **#209** (steps change global user state; enhancement): .NET first-run inside an lci leg changes the Windows
  user profile for good, outside HOME. Seen on this host before my runs (read-only check, 2026-12-08):
  - HKCU `Environment\Path` holds `C:\Users\sanka\AppData\Local\Temp\lci-3118789347/wscli\.dotnet\tools`. This is
    `$DOTNET_CLI_HOME/.dotnet/tools` of an earlier ws-dotnet leg (`DOTNET_CLI_HOME=$RUNNER_TEMP/wscli`). The dotnet
    first-run adds the global tools folder to the persistent user PATH. lci removed RUNNER_TEMP; the PATH entry stays
    and points to a deleted folder.
  - ws-dotnet set `DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1` and the PATH entry still appeared (the variable does not
    stop the tools-path step).
  - Unknown cause (observation only, not part of the comment): `Cert:\CurrentUser\My` holds 13 "ASP.NET Core HTTPS
    development certificate" entries with NotBefore 2026-12-08 13:57:25-13:57:26 local (1 older from 2026-02-28).
    13 in 2 seconds does not fit "one per first-run"; I did not find which run made them.
  - On GitHub each job gets a new VM, so this is harmless there. In lci each job with a fresh CLI home repeats it.
    A workflow that follows the usual pattern (`DOTNET_CLI_HOME` or `DOTNET_INSTALL_DIR` in `runner.temp`, without
    `DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=false` / `DOTNET_GENERATE_ASPNET_CERTIFICATE=false`) causes it. lci gives no note.
  - My runs set both variables: HKCU Path and the CurrentUser My/Root certificate lists were byte-equal before and
    after (baseline files in my scratchpad). I did not reproduce the effect and did not remove the entries
    (user registry/cert store; not mine). The orchestrator or the user should decide on removal.

## Notes

- Downloads (each leg's RUNNER_TEMP, removed by lci at job end, checked): Windows SDK 8.0.x + LTS runtime 10.0
  (setup-dotnet installs the LTS runtime first); Linux the same + SDK 9.0.x + runtime 10.0 in a second install dir +
  net8.0 ref/apphost packs from nuget.org. Estimate about 0.75 GB in total. GitHub-side downloads are not counted.
- The `errs` job downloads nothing: every case throws before the install script or installs no version.
- Build servers: after `dotnet build` (node reuse and shared compilation on), VBCSCompiler from the install dir is
  alive in the next step on all sides (`vbcs_after_build=yes`); no MSBuild node (`node_after_build=no`; the CLI does not
  reuse nodes here). The last step leaves VBCSCompiler running at job end. After the lci runs: no VBCSCompiler/MSBuild
  process on either host and no RUNNER_TEMP of my legs left (Windows `%TEMP%\lci-*` none newer than 60 min; WSL
  `/tmp/lci-*` none). So the yl "unconfirmed observation" (RUNNER_TEMP left while servers exit) did not reproduce (1 run).

- Not tested: `workloads`, `dotnet test`, `dotnet format` (yl/xt/ze cover them), `cache: true` (#161/#57),
  the default install dir (`/usr/share/dotnet`, `%ProgramFiles%\dotnet`; not run on GitHub either), the two-dir
  case on Windows (download budget), x86 installs, `dotnet-quality: preview/daily`.

## Left behind

- Branch `fx/vb-dotnet` (sankalphs/lci-difftest), `out/vb-dotnet/`, `findings/out_vb_1.log`, `findings/out_vb_2.log`,
  `fixtures/vb-dotnet/` (the orchestrator commits).
- Windows `%TEMP%\VBCSCompiler\AnalyzerAssemblyLoader\5fd468fe...` (4.1 MB in `%TEMP%\VBCSCompiler`, written 15:13,
  during my Windows leg): Roslyn analyzer shadow copies in the shared OS temp (#429 design). Probably mine; not
  removed, because another child may run dotnet. Also 10 empty GUID dirs in `%TEMP%` from 15:13-15:22 (owner unknown).
- No new lci tool-cache entry (setup-dotnet does not use the tool cache). Action cache: `actions/setup-dotnet`
  26b0ec14 (v5; Windows 7.6 MB, WSL 7.7 MB) and 67a3573c (v4; 8.3/8.4 MB) existed before my runs.
- Removed: Windows clones `%TEMP%\vb-work`, WSL `~/difftest-work/fx_vb-dotnet-*`. No `lci-slots` entries (no
  `--isolate`). No RUNNER_TEMP of my legs, no `/tmp` .NET files on WSL, no writes in `~/.dotnet`, `~/.nuget`,
  `%APPDATA%\NuGet`, `%LOCALAPPDATA%\NuGet` during my runs. HKCU Path and the certificate stores are unchanged.
- lci state (run logs) for my clones stays in each host's lci state dir (not edited, by the rules).
- `%TEMP%\lci-*` (414 dirs, not mine): the globs `lci-*/*/dotnet.exe`, `lci-*/wsdn*`, `lci-*/yldotnet*`,
  `lci-*/dotnet` found no SDK remains, so there is no new evidence for the yl leftover.

## Checked and matching

- `errs` (both OSes, job `defaults.run.working-directory: sub`, no SDK download), step outcomes and error texts
  (annotations equal): v5 `dotnet-quality: nightly`, `architecture: mips`, v4 missing `global-json-file`,
  `rollForward` with short version `8.0` (path relative to the workspace, so the node action cwd is the workspace, not
  `sub`), BOM + `//` comment + trailing commas in global.json (JSON5 parse, same "not valid" error),
  `dotnet-channel: '8.0'` without `latest` (success, warning, no output), `cache: notabool` (failure),
  `source-url` without `NUGET_AUTH_TOKEN` (failure), `source-url` + `config-file: cfg/nuget.config` + `owner` with a
  dummy token: `../nuget.config` written with the same keys, `Username` = owner, one `ClearTextPassword`, repo file
  unchanged; Linux matches too (ws checked Windows only). The step removes the file at once.
- `sdk` (both OSes), setup-dotnet@v5 `8.0.x`:
  - first `dotnet` on PATH is the install dir in bash, sh (Linux), pwsh, powershell 5.1 and cmd (Windows);
    `dotnet --version` major 8 in each; `DOTNET_ROOT` = `DOTNET_INSTALL_DIR`; `--list-sdks` majors.
  - net8.0 apphost probe: stdin/stdout/stderr redirected, `ReadLine` null, `KeyAvailable` throws
    InvalidOperationException, runtime from `DOTNET_ROOT`, cwd = workspace, RID, `CI`/`GITHUB_ACTIONS`, no
    `DOTNET_HOST_PATH`, `Console.OutputEncoding` utf-8 (also on Windows), final partial line without newline kept,
    `dotnet run -- exit 7` rc 7.
  - exit cases: return 3/256/1000, `Environment.Exit(-1)`, unhandled exception, `FailFast`, self `Kill()` via pwsh;
    unhandled exception and `Kill()` via bash `exec`; `dotnet run` exit 5; compile error. Step outcomes match on both
    OSes (256 passes on Linux only, both sides). Limits: the pwsh template turns every failing code into 1 (GitHub
    and lci both log 1), so raw codes 3/1000/-1/crash codes were not compared through pwsh. On Windows the bash
    `exec` steps fail with 127 on both sides (`app` without `.exe`), so they test nothing there. Raw codes compared:
    Linux 134/137 via `exec` (Ruled out, #72), `dotnet run` 5, compile error 1, apphost 150. Windows lists equal:
    `[1,1,1,1,1,1,1,127,127,5,1]`. The harness drops lci code -1.
  - local composite action wrapping setup-dotnet@v5: `dotnet-version` output through composite outputs,
    `DOTNET_ROOT` inside and after.
  - Linux: second setup-dotnet@v4 `9.0.x` with step `env: DOTNET_INSTALL_DIR: .../dotnet2`: the second install
    replaces `DOTNET_ROOT` (dotnet2) and is prepended to PATH (`dotnet2 dotnet`); `--list-sdks` shows only 9;
    `DOTNET_INSTALL_DIR` returns to the job value; output major 9. Planted runtime bug: the net8.0 apphost under the
    9.0-only `DOTNET_ROOT` fails (exit 150, framework missing) on both sides.

## Ruled out

- Linux `exec app throw` / `exec app kill` (SIGABRT, SIGKILL): GitHub 134/137, lci 5b2d0a9 gives no exit code
  (outcome failure matches). This is #72 (closed); the fix 75d8b26e is not in 5b2d0a9.
- `errs` exit-code list (GitHub [], lci [1 x 8]): GitHub prints no "Process completed with exit code" line for a
  failed node action; the harness reads lci's `exit_code` of the node process. Outcomes and error texts match.
  Harness artifact, not a behavior diff.
- csc problem-matcher annotations (CS0029 error, CS0168 warnings on `bad/Bad.cs`, `warn/Warn.cs`): GitHub 6-7, lci 0.
  #96 (open). Node 20 deprecation warning only on GitHub: #99/#62.
- `cache: true`: not run (#161/#57, ze/xt).
