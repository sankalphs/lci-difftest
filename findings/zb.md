# Findings: prefix zb (PR #139 on Windows: Git bash without its launcher, setup-python pip launchers in Go)

lci version (Windows and WSL): `lci 0.0.0-dev+5b2d0a9 (5b2d0a9df5d29ff15b44fcfcb9d2f125b6fd0efc, 2026-12-06T21:12:29Z, go1.27.4, windows/amd64, ldflags)`

## 1. Git bash without its launcher: a Git root with `ucrt64` and also `mingw64\bin` gets MSYSTEM=MINGW64 and the mingw64 PATH (the launcher sets UCRT64)

OS: windows

Git for Windows 2.56 (the Git of windows-latest, `git version 2.56.1.windows.1`) is a UCRT64 build: its root has `ucrt64`, not `mingw64`, and its launcher `bin\bash.exe` sets `MSYSTEM=UCRT64` and puts `<root>\ucrt64\bin` first in PATH.
lci's `skipGitLauncher` always sets `MSYSTEM=MINGW64` and puts `<root>\mingw64\bin` first. `gitLauncherRoot` accepts a root when `mingw64\bin` exists, and does not look for `ucrt64`. On a pure UCRT64 install the launcher is kept (correct; see Observations). But when the root also has a `mingw64\bin` directory, lci skips the launcher with the wrong MSYSTEM and PATH. Then `git`, `curl`, `openssl` and the other mingw tools come from another place (here: an empty `mingw64\bin`, so `git` came from the host's other Git on the Windows PATH). The launcher of the same root still sets UCRT64.

How a real install gets both directories is NOT verified: the test made `mingw64\bin` with `mkdir`. It is not checked whether an in-place upgrade from a MINGW64 Git (2.55) to a UCRT64 Git (2.56) leaves `mingw64\bin` behind. Severity depends on that.

WARNING: `fixtures/zb-min-mixedgit` makes `%ProgramFiles%\Git\mingw64\bin` in the Git of the machine that runs it. On a host with Git 2.56+ (UCRT64) a local run plants this bug in the host's Git for good (remove the empty directory after). On this host (Git 2.55, MINGW64) the directory exists already.

Minimal workflow (`fixtures/zb-min-mixedgit`):

```yaml
name: zb-min-mixedgit
on: push
jobs:
  mixed:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - name: leave a mingw64\bin directory next to ucrt64 (as an old install can)
        if: runner.os == 'Windows'
        shell: pwsh
        run: |
          New-Item -ItemType Directory -Force "$env:ProgramFiles\Git\mingw64\bin" | Out-Null
          Write-Output "DIFF::has_mingw64=$(Test-Path "$env:ProgramFiles\Git\mingw64\bin")"
      - name: bash step
        shell: bash
        run: |
          echo "DIFF::msystem=${MSYSTEM-unset}"
          echo "DIFF::path_head=$(printf '%s' "$PATH" | tr ':' '\n' | head -n 2 | tr '\n' ' ')"
          case "$(command -v git)" in /ucrt64/*) c=ucrt64 ;; /mingw64/*) c=mingw64 ;; *) c=other ;; esac
          echo "DIFF::git_class=$c"
```

Steps to reproduce (the host Git of this machine is 2.55 MINGW64, so the harness alone does not show it; use a portable Git 2.56.1, extract only, no install):

```sh
gh release download v2.56.1.windows.1 -R git-for-windows/git -p 'PortableGit-2.56.1-64-bit.7z.exe'
./PortableGit-2.56.1-64-bit.7z.exe -o"C:\tmp\pg" -y
mkdir -p /c/tmp/pg/mingw64/bin                      # the leftover directory
# a repo with a windows-latest job, one `shell: bash` step that prints $MSYSTEM and the first PATH entries
LCI_BASH='C:\tmp\pg\bin\bash.exe' lci run && lci logs probe --tail 0
/c/tmp/pg/bin/bash.exe --noprofile --norc -c 'echo $MSYSTEM'   # the launcher itself, same root
```

Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47704867074, windows-latest with `mingw64\bin` added): `msystem=UCRT64`, `path_head=/ucrt64/bin /usr/bin`, `git_class=ucrt64`. The launcher run by hand on the portable root with `mingw64\bin` also prints `MSYSTEM=UCRT64`, PATH `<PG>/ucrt64/bin <PG>/usr/bin`.

Actual (lci, LCI_BASH = the portable 2.56.1 `bin\bash.exe` with `mingw64\bin` added):

```
DIFF::msystem=MINGW64
DIFF::path_head=<PG>/mingw64/bin <PG>/usr/bin
DIFF::git=/c/Program Files/Git/mingw64/bin/git     <- another Git
DIFF::parent=lci.exe                                <- launcher skipped
```

Without the `mingw64\bin` directory the same lci run prints `UCRT64`, `<PG>/ucrt64/bin`, parent `bash.exe` (launcher kept), as GitHub does.

Likely cause: `internal/executor/gitbash_windows.go:51` (`MSYSTEM` hard-coded `MINGW64`), `:61` (PATH prefix hard-coded `mingw64\bin`), `:195-198` (the layout check needs `mingw64\bin` but does not refuse a root with `ucrt64`). The launcher has its MSYSTEM built in: the 2.56.1 `bin\bash.exe` holds the UTF-16 string `UCRT64`, the 2.55 one holds `MINGW64`. Taking MSYSTEM and the `<msystem>\bin` directory from the launcher binary (or keeping the launcher when `ucrt64` exists) would match.

Duplicate check: `gh issue list --state all --search` "MSYSTEM", "UCRT64", "git bash launcher", "mingw64" on sankalphs/lci and Sathvikar01/lci: no matches. findings/h.md notes MSYSTEM UCRT64 vs MINGW64 only as the host Git version (environment), which is still true for that diff.

## 2. Windows steps run with the console code page of the lci host (437 on an en-US host); GitHub runs them with 65001 (UTF-8), so pwsh garbles UTF-8 output of native programs

OS: windows

A step on windows-latest sees code page 65001 in cmd (`chcp`), pwsh (`[Console]::OutputEncoding`/`InputEncoding`) and Git bash (`chcp.com`). lci passes on the code page of the console it runs in: 437 when started from a normal en-US console. Visible effect: pwsh decodes the output of a native program with `[Console]::OutputEncoding`, so `$s = python -c "...write UTF-8..."` (or git, node, any tool that writes UTF-8) gives the right string on GitHub and mojibake in lci. Under the harness the value even changed between steps of one run (65001 in some, 437 in others, zb-gitbash), and the harness run of zb-min-codepage happened to get 65001 (MATCH): the harness console is shared with other programs (probably the WSL leg's `wsl.exe`, which sets UTF-8 on the console while it runs). So the result depends on the host console, not on the workflow.

Minimal workflow (`fixtures/zb-min-codepage`):

```yaml
name: zb-min-codepage
on: push
jobs:
  cp:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - name: cmd
        if: runner.os == 'Windows'
        shell: cmd
        run: |
          for /f "tokens=2 delims=:" %%a in ('chcp') do echo DIFF::cmd_cp=%%a
          echo DIFF::cmd_uni=h€llo ✓
      - name: pwsh
        shell: pwsh
        run: |
          if ($IsWindows) {
            Write-Output "DIFF::pwsh_out_cp=$([Console]::OutputEncoding.CodePage)"
            Write-Output "DIFF::pwsh_in_cp=$([Console]::InputEncoding.CodePage)"
          }
          $s = python -c "import sys; sys.stdout.buffer.write('h€llo ✓'.encode('utf-8'))"
          Write-Output "DIFF::pwsh_native_utf8_ok=$($s -eq "h$([char]0x20ac)llo $([char]0x2713)")"
      - name: bash
        if: runner.os == 'Windows'
        shell: bash
        run: echo "DIFF::bash_cp=$(chcp.com | tr -dc '0-9')"
```

Steps to reproduce (from a console with the default code page; `chcp` prints 437):

```sh
git clone -b fx/zb-min-codepage https://github.com/sankalphs/lci-difftest.git cp && cd cp
chcp.com          # Active code page: 437
lci run --no-cache
lci logs cp --leg 1 --step 2 --tail 0
```

Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47705580191): `cmd_cp= 65001`, `pwsh_out_cp=65001`, `pwsh_in_cp=65001`, `pwsh_native_utf8_ok=True`, `bash_cp=65001`.

Actual (lci by hand from a 437 console): `cmd_cp= 437`, `pwsh_out_cp=437`, `pwsh_in_cp=437`, `pwsh_native_utf8_ok=False`, `bash_cp=437`. (`cmd_uni` prints the same UTF-8 bytes on both.) The by-hand runs of zb-gitbash in a clean environment also gave 437 in every step.

Likely cause: lci never sets a console code page for steps: no `SetConsoleOutputCP`/`SetConsoleCP`/`chcp` anywhere in the source; steps inherit lci's console (`internal/executor/local.go`, the process start near `skipGitLauncher` at line 208). It is not verified whether the GitHub runner or the windows image sets 65001. A possible fix: give Windows steps a console with code page 65001 (or document it). Not caused by PR #139 (the launcher legs 0 and 1 both show it).

Duplicate check: `gh issue list --state all --search` "code page", "chcp", "65001", "console encoding", "OutputEncoding" on sankalphs/lci and Sathvikar01/lci: no match (only #3, unrelated). No ADR mentions a code page.

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| zb-gitbash | 110 marker diffs, all environment (host Git 2.55 MINGW64 vs 2.56.1 UCRT64, host PATH, SHLVL/SHELL, pipx, chcp) (see below); launcher legs 0/1 equal except parent process and `chcp` | 7 diffs, `ulimit_n` 65536 vs 10240 (WSL limit, environment) |
| zb-pip | 9 diffs: `pipx` missing (image), `where.python` (venv, ADR 0076), `scripts_exes` has `pipx.exe` on GitHub (image), `--user` fails (ADR 0076) | 2 diffs: `--user` fails (ADR 0076) |
| zb-gitlayout | 5 diffs: host Git 2.55 MINGW64 vs GitHub Git 2.56.1 UCRT64 (environment) | MATCH |
| zb-min-mixedgit | 3 diffs (MSYSTEM, PATH, git): the host Git is MINGW64, so the diff here is environment; finding 1 reproduced by hand with a portable 2.56.1 | 1 diff, `path_head` (host PATH, environment) |
| zb-min-codepage | MATCH in the harness (its console was at 65001 then); by hand from a 437 console 5 diffs (finding 2) | MATCH |

GitHub runs: zb-gitbash https://github.com/sankalphs/lci-difftest/actions/runs/47704072587, zb-pip https://github.com/sankalphs/lci-difftest/actions/runs/47704077631, zb-gitlayout https://github.com/sankalphs/lci-difftest/actions/runs/47704503991, zb-min-mixedgit https://github.com/sankalphs/lci-difftest/actions/runs/47704867074, zb-min-codepage https://github.com/sankalphs/lci-difftest/actions/runs/47705580191.

## Launcher vs no launcher (LCI_GIT_BASH_LAUNCHER)

zb-gitbash has a matrix `launcher: ['0', '1']` with `env: LCI_GIT_BASH_LAUNCHER: ${{ matrix.launcher }}` (harmless on GitHub). Probes in `shell: bash`, `shell: sh`, `shell: bash -e {0}` and `shell: bash --login -e {0}`: PATH order and duplicates, `which` classes of git/curl/perl/python/node/pipx/sed/awk/tar/gpg/ssh/openssl/cygpath/iconv/file, MSYSTEM, HOME, EXEPATH, PLINK_PROTOCOL, SHELL, TERM, LANG/locale, TMP/TEMP/TMPDIR, OSTYPE, `uname -s/-o/-m`, SHLVL, login shell, `/etc/profile` aliases, MSYS path conversion of arguments and env vars (default, `MSYS_NO_PATHCONV`, `MSYS2_ARG_CONV_EXCL`), `PWD`/`pwd -W`, unicode, `$-`/`set -o`, stdin, `ulimit -n`, the PATH/HOME/MSYSTEM/EXEPATH a Windows child sees, the list of env names.

The harness runs lci from Git bash, so HOME, MSYSTEM, EXEPATH, SHLVL, SHELL and the Git PATH entries were already in the environment. So lci was also run by hand on a clone of `fx/zb-gitbash` (host Git 2.55, MINGW64):

| environment | leg 0 (no launcher) vs leg 1 (launcher) |
|---|---|
| harness (Git bash env) | equal except the parent process and `chcp` (console noise, finding 2) |
| GitHub-like: HOME, MSYSTEM, EXEPATH, PLINK_PROTOCOL, SHLVL, SHELL, TERM, LANG, LC_ALL, MINGW_*/MSYSTEM_* removed, PATH = registry PATH, USERPROFILE/HOMEDRIVE/HOMEPATH kept | equal (230 markers, same env names) except the parent process (`lci.exe` vs `Gitinash.exe`, by design) |
| `Start-Process -UseNewEnvironment` (also no USERPROFILE/HOMEDRIVE/HOMEPATH) | equal on all 227 markers (the parent-process probe gave `no` in both legs there; HOME came out empty in both, as the launcher does with no USERPROFILE) |

In the GitHub-like run, SHLVL=1, SHELL=/usr/bin/bash, HOME = USERPROFILE, EXEPATH, PLINK_PROTOCOL=ssh match GitHub: the harness diffs SHLVL=2 and SHELL=/bin/bash.exe came from the harness environment. Left versus GitHub: MSYSTEM/PATH/`which` (host Git MINGW64 vs UCRT64), PATH length/duplicates (host PATH), pipx (image), chcp (finding 2). All host-independent values also match GitHub, plus `trap EXIT`, background jobs, `( exit 300 )` = 44, `bash -c 'exit 300'` = 44, SIGTERM = 143, `exit 300` step = exit code 44 (`bug` job), pipefail, `defaults.run.shell: bash` (values checked present on both sides).

## setup-python pip launchers (Windows)

All match GitHub: `pip`/`pip3`/`pip3.12 --version` shape and python tag, `python -m pip`, the same pip version for `pip` and `python -m pip`, `where pip*` in `sys.prefix\Scripts`, `pip`/`pip3.12` from pwsh and cmd, a console entry point (`cowsay==6.1`) by bare name from bash, pwsh and cmd, `pip show/list/freeze/check`, `python -m pip install pip==24.3.1` then `pip`/`pip3`/`pip3.12` report 24.3.1 and still install, `python -m pip install -U pip` then `pip` = `python -m pip`, a later job sees neither the pin nor the packages, setup-python 3.11 then 3.13 in one job: `pip3.13` runs 3.13. (`pip3.11` matched only by chance: lci's venv has only `pip3.13` after the second setup-python (#54, shared venv), and the host's own Python 3.11 on PATH answered.) lci's shared pip templates (`toolcache\_lci\pip\*`) kept their pip versions after the pin and upgrade steps (checked before and after the run).

The Go writer ran: with a `TMP`/`TEMP` that has a space (`...\sp ace	mp dir`; RUNNER_TEMP is `%TEMP%\lci-<n>`, the venv is `RUNNER_TEMP\_lci\pythonenv`), the venv's `pip.exe` holds the template's zip archive (entry date equal to the template's, 2026-12-06 16:18:10; `pyvenv.py`'s ScriptMaker would make a new one) and the shebang `#!"...\sp ace	mp dir\lci-...\_lci\pythonenv\Scripts\python.exe"` (quoted). `pip`, `pip3`, `pip3.12 --version` and `pip install cowsay` + `cowsay` by bare name work from that path. The code (`internal/shims/setup.go:1443`) uses the Go writer on every Windows leg, also right after a new template; it falls back to `pyvenv.py` only when `writeVenvPip` fails.

## Observations (not findings)

- On a pure UCRT64 Git (2.56+, the Git of windows-latest) lci keeps the launcher (`gitLauncherRoot` needs `mingw64\bin`), so ADR 0124's speed-up does not apply there. Behavior is correct (checked with a portable 2.56.1: `UCRT64`, launcher parent). Enhancement at most.
- `chcp`: see finding 2.
- `SHLVL=2` and `SHELL=/bin/bash.exe` in lci: from the harness's Git bash environment; a GitHub-like environment gives SHLVL=1, SHELL=/usr/bin/bash as on GitHub.
- Entry points with spaces in the path: tested by hand with a TMP/TEMP that has a space (see the pip section); a fixture cannot do it, the venv is under the host TEMP.
- `pip install --user` fails in lci (venv): ADR 0076 documents it (`LCI_PYTHON_VENV=0`).
