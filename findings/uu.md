# UU: `shell: bash` on Windows runners (Git Bash / MSYS2) and path handling

lci build: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL). Host Git for Windows 2.55.0.windows.3 (MINGW64 layout, launcher skipped by lci, ADR 0124); GitHub windows-latest Git 2.56.1 (UCRT64 layout, launcher).

## 1. (low, Windows) Git bash without launcher: a HOME of 253 to 258 characters loses `HOME\bin` on PATH; Git's launcher (host 2.55 and GitHub 2.56.1) adds it

- OS: windows, only where lci skips the launcher (a 64-bit Git root without `ucrt64`, ADR 0124; ADR 0124 documents no HOME-length exception, so this is a bug, not a gap). lci 5b2d0a9; on main 4e2d132b the HOME code is unchanged (5b2d0a9..HEAD only adds the #143 ucrt64 check).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48244994094 (fixture `uu-min-longhome2`), first seen in run 48244056514 (`uu-launch`, markers `h253_p`, `hl_p`).
- Expected (GitHub, Git 2.56.1 launcher): with `HOME` of 253 or 258 characters, PATH entry 3 in a bash step is `<HOME>/bin` (`home-bin-added`); a tool in `$HOME/bin` runs (`hometool=found`).
- Actual (lci, launcher skipped, ADR 0124): `home-bin-missing`; the tool in `$HOME/bin` is `command not found` (`hometool=missing`).
- Control on the same host: the same step with `LCI_GIT_BASH_LAUNCHER: '1'` (lci keeps the real launcher) gives `home-bin-added` (marker `h253_launcher`, equal to GitHub). The host Git 2.55 launcher run by hand (`findings/uu_longhome.sh` (`env HOME=C:\aaa… "%ProgramFiles%\Git\bin\bash.exe" --noprofile --norc -c 'echo "$PATH"'`)) adds `HOME\bin` for every length up to 258. From 259 the 2.55 launcher writes a garbage entry (`P,/bin`); GitHub's 2.56.1 adds `HOME\bin` also for 300 characters. So only 253 to 258 is lci's own difference; 259+ also differs from the host launcher, but that launcher is broken there.
- Minimal workflow (windows-latest):

  ```yaml
  jobs:
    longhome:
      runs-on: windows-latest
      defaults: {run: {shell: bash}}
      steps:
        - env:
            HOME: 'C:\aaaa…a'   # 253 characters in all
          run: echo "DIFF::h253=$(echo "$PATH" | tr ':' '\n' | sed -n 3p | grep -q '/aaaaaaaaaa*/bin$' && echo home-bin-added || echo home-bin-missing)"
  ```

  The fixture also sets a 255-character HOME under `runner.temp` with GITHUB_ENV, puts a script `uuhometool` in `$HOME/bin` and runs it.
- Repro: `python harness/difftest.py all uu-min-longhome2`.
- Likely cause: `internal/executor/gitbash_windows.go:64` `skipGitLauncher`: `if len(utf16.Encode([]rune(home)))+1+6 < windows.MAX_PATH` drops `HOME\bin` from 253 characters. The real git-wrapper keeps it to 258 (2.55) or always (2.56.1). `gitbash_windows_test.go` checks HOME set/unset/empty and the PATH prefix with short HOME values only (lines 127-176).
- Severity: low. A HOME over 252 characters is rare (deep profile or a job `env: HOME:`).
- Duplicate check: none (`launcher`, `HOME` in sankalphs/lci and Sathvikar01/lci titles; #143 is the ucrt64 root).

## 2. (low, Windows) Git bash without launcher, HOME unset: an empty HOMEPATH or USERPROFILE counts as unset; the launcher uses it (HOME = %HOMEDRIVE%, or an empty HOME)

- OS: windows, only where lci skips the launcher (a 64-bit Git root without `ucrt64`, ADR 0124) and HOME is not in the step env (lci started from PowerShell or cmd, as on a runner). lci 5b2d0a9; HOME code unchanged on main 4e2d132b.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48245445414 (fixture `uu-min-homepath`), first seen in run 48245241210 (`uu-homepath`, markers `hp_empty`, `hd_only`, `up_empty`).
- Expected (GitHub, launcher): step `env: {HOMEDRIVE: 'C:\Windows', HOMEPATH: ''}` gives bash `HOME` = `C:\Windows` (`%HOMEDRIVE%%HOMEPATH%`, a directory). Step `env: {HOMEDRIVE: 'C:', HOMEPATH: '\uu-none', USERPROFILE: ''}` gives an empty HOME (MSYS then shows `<cwd>/=`).
- Actual (lci, launcher skipped): first case HOME = `%USERPROFILE%`; second case HOME is not set by lci, and MSYS makes `/c/uu-none` itself.
- Control on the same host: the same steps with `LCI_GIT_BASH_LAUNCHER: '1'` give `C:\Windows` and the empty HOME, equal to GitHub (markers `hp_empty_launcher`, `up_empty_launcher`). The harness ran lci from PowerShell with HOME, MSYSTEM, EXEPATH and PLINK_PROTOCOL removed (otherwise the inherited HOME hides the case).
- Minimal workflow (windows-latest):

  ```yaml
  jobs:
    homepath:
      runs-on: windows-latest
      defaults: {run: {shell: bash}}
      steps:
        - env:
            HOMEDRIVE: 'C:\Windows'
            HOMEPATH: ''
          run: echo "DIFF::hp_empty=$(h=$(cygpath -w "$HOME"); [ "$h" = "$USERPROFILE" ] && echo userprofile || echo "$h")"
  ```

- Repro: from PowerShell, `Remove-Item Env:HOME; python harness/difftest.py all uu-min-homepath`.
- Likely cause: `internal/executor/gitbash_windows.go:106` `launcherHome`: `if hp := get("HOMEPATH"); hp != ""` skips an empty but set HOMEPATH. The launcher control shows git-wrapper treats an empty HOMEPATH as set (inferred: its `GetEnvironmentVariable(..., NULL, 0)` test is non-zero for an empty value). Also line 56: `if home := launcherHome(get); home != ""` does not set an empty USERPROFILE as HOME, as git-wrapper does. `Getenv` cannot tell empty from unset; use a lookup that can.
- Severity: low (empty HOMEPATH/USERPROFILE in a step env is rare; a session without HOMEPATH is the unset case, which matches).
- Duplicate check: none (`launcher`, `HOME`, `HOMEPATH` searched in sankalphs/lci and Sathvikar01/lci).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| uu-probe1 | diffs: host only (ucrt64 vs mingw64 PATH/curl, curl version, jq/make missing); `pwd`/`PWD` masked on GitHub (#512) | diffs: host only (PATH, jq, no node in WSL); `pwd` masked (#512) |
| uu-launch | diffs: long HOME (finding 1); PLINK_PROTOCOL/EXEPATH in pwsh (host env: harness started from Git Bash); HOME '' gives `\bin` on the current drive (D: on GitHub, C: here: same rule) | host PATH only |
| uu-min-longhome (deleted: printed a raw PATH entry; replaced by uu-min-longhome2; branch fx/uu-min-longhome stays) | finding 1 (+ host-env pwsh vars; HOME length is MSYS `/tmp` mount artifact) | MATCH |
| uu-min-longhome2 | finding 1 (`h253`, `h258`, `hometool`); `h253_launcher` MATCH | MATCH |
| uu-probe2 | 1 diff: `HOME` set in pwsh (host env) | MATCH |
| uu-homepath (host HOME removed) | finding 2 (`hp_empty`, `hd_only`, `up_empty`) | MATCH |
| uu-min-homepath (host HOME removed) | finding 2; launcher-kept steps MATCH | MATCH |
| uu-launch2 (host HOME removed, matrix launcher 0/1) | 1 diff in both legs: step `env: home:` (host Git 2.55, ruled out) | MATCH |
| uu-min-homecase (host HOME removed) | `home:`/`Home:` keys: bash HOME differs in both legs (host Git 2.55, ruled out) | MATCH |
| uu-tilde | MATCH | node missing in WSL only (exit 127, `n_*` markers) |

Totals: 10 fixtures, Windows 2 findings, Linux all MATCH apart from host PATH/tools. WSL ran for every fixture.

## Comment candidates

- none.

## Notes

- To see launcher emulation cases, lci must start without HOME (as from PowerShell/cmd or on a runner). The harness inherits the agent's Git Bash env (HOME, MSYSTEM, EXEPATH, PLINK_PROTOCOL); run it from PowerShell with `Remove-Item Env:HOME,Env:MSYSTEM,Env:EXEPATH,Env:PLINK_PROTOCOL` first. With that env, pwsh steps see no HOME/MSYSTEM/EXEPATH/PLINK_PROTOCOL, as on GitHub.
- `LCI_GIT_BASH_LAUNCHER: '1'` in the job env is a good control: it runs the real launcher on the same host.
- Git 2.55 launcher writes a garbage PATH entry for a HOME of 259+ characters (`P,/bin`); Git 2.56.1 does not.
- An unquoted `working-directory: ~` is YAML null: the step runs in the workspace on GitHub and lci.
- Not compared: `uname -s`, `$BASH_VERSION`, the exact `$MSYSTEM` (host Git 2.55 vs GitHub 2.56.1 differ by design of the images).
- Markers with keys `pwd`/`PWD` are masked on GitHub (#512): use other key names.

## Checked and matching

- uu-probe1 (run 48243556417): `command -v bash`, `$BASH`, `$-` (ehB), pipefail, login shell, `pwd`/`pwd -W` = workspace, path forms of GITHUB_WORKSPACE/RUNNER_TEMP/RUNNER_TOOL_CACHE/GITHUB_ENV/PATH/OUTPUT/STATE/STEP_SUMMARY/EVENT_PATH/RUNNER_WORKSPACE (backslash), TEMP/TMP/HOME (posix after MSYS conversion).
- MSYS argument conversion (node argv: `/usr/bin`, `--prefix=/tmp`, `a:/b`, `/c/Windows`, `//server/x`, `-I/usr/include`, `x=/etc`, `foo:/bar`, `/c/a:/d/b`, `/dev/null`), `MSYS_NO_PATHCONV=1`, `MSYS2_ARG_CONV_EXCL`, env value conversion, `cmd //c`, `cygpath -w/-u/-m`, python argv.
- File commands from bash: GITHUB_PATH `$RUNNER_TEMP/uufk` (mixed separators) and `/c/uu/bin`; GITHUB_ENV `/tmp/a`, `$(pwd)`, `$RUNNER_TEMP/x`, `/c/a:/d/b`, CRLF value (CR dropped on Windows, kept on Linux), GITHUB_OUTPUT CRLF value; read back in bash, pwsh, cmd and node: all equal. Git's `mingw64|ucrt64\bin` stays before GITHUB_PATH entries in bash (fake `curl` shadowed), equal.
- Script line ends: `bash`, `sh`, `bash --noprofile --norc -eo pipefail {0}`, `bash.exe {0}`, `sh.exe -e {0}` all get LF (`${#x}` = 3); CRLF `.sh` from `.gitattributes eol=crlf` run with `bash ./crlf.sh`: equal.
- `shell: sh` and `sh.exe`: MSYSTEM set, Git bin dirs first, `$-` = ehB: equal.
- working-directory `sub/dir`, `sub\dir`, `./sub/../sub/dir/`, `${{ github.workspace }}/sub/dir`, `${{ runner.temp }}`, `sub//dir`, `SUB/Dir` (Windows: works on both; Linux: fails on both), pwsh `sub/dir`. (An unquoted `~` is YAML null: no working-directory; see uu-tilde for `'~'`.): outcomes and `pwd`/`pwd -W` equal.
- uu-probe2 (run 48245001448): `pwd`/`$PWD` (keys renamed) = workspace; drive letter upper case; working-directory from a step output: `/d/...` posix form fails on both (rooted, no drive, #90 rule), `D:/...` mixed form works, `~/sub` and `~\sub` fail on both (no `~` folder there), `.` works, pwsh with the posix form fails on both. Path forms of 11 runner variables and `Get-Location` / `%CD%` in pwsh and cmd: backslash, equal. Files written by pwsh 7 (`>`, `Out-File -Encoding unicode/utf8BOM`, `Set-Content`) and Windows PowerShell 5.1 (`>`, `Set-Content` cp1252, `Out-File`, `-Encoding utf8`), bytes and `read -r` length in bash: equal.
- uu-launch2 (run 48245706468, launcher 0 and 1): step `env: PATH: ''`, relative HOME, HOME with `;`, HOMEDRIVE `C:\` + relative HOMEPATH, HOMEPATH = System32 with `/`, with `\.`, SysWOW64, changed SystemRoot, lower-case `msystem`/`plink_protocol` keys: equal.
- uu-homepath (run 48245241210): HOMEPATH Windows / System32 (any case, trailing `\` kept) / missing / a file, USERPROFILE override: equal.
- uu-tilde (run 48246967428): a workspace folder named `~`: `working-directory: '~'`, `'~/sub'`, `'~\sub'` (Windows), pwsh `'~/sub'` run in that folder (no home expansion) on both; GITHUB_ENV values `/c/uu/x`, `/c/a:/d/b`, `C:/uu/x`, `C:\uu\x` printed raw in bash, pwsh, cmd and node from bash (MSYS converts `/c/uu/x` and the list for node): equal.
- uu-launch (run 48244056514): HOME missing dir / drive root `C:\` / posix `/c/x` / forward slashes `C:/x/` in step env, `PLINK_PROTOCOL: ''` kept, `MSYSTEM` overridden, `EXEPATH` overridden, step `env: PATH` and `env: Path` (case) override, HOME from GITHUB_ENV: equal.

## Ruled out

- `/ucrt64` vs `/mingw64` PATH entries, MSYSTEM: host Git 2.55 vs GitHub 2.56.1 (environment; #143 covers a ucrt64 root).
- `jq`, `make` missing in Git bash on the host; `node` missing in WSL: host environment.
- `pwd=`/`PWD=` markers masked on GitHub: `pwd=` masking (#512).
- PLINK_PROTOCOL / EXEPATH / MSYSTEM / HOME set in pwsh steps: inherited from the harness's Git Bash env (ADR 0032 pass-through); gone when the harness runs from PowerShell without them.
- Step `env: home:` / `Home:` (other case, no HOME): GitHub bash HOME = that value, lci HOME = %USERPROFILE% also with the real launcher kept; the host Git 2.55 launcher started from pwsh without lci gives the same as lci (`findings/uu_homecase.ps1`). Both sides pass both keys (`HOME|home`). Host Git/MSYS version, not lci (run 48245928757).
- `home_len` 255 vs 226 in uu-min-longhome: MSYS shows a HOME under the host %TEMP% as `/tmp/...`.
