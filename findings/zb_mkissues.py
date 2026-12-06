"""Build issues-zb.json from the child ZB findings (findings/zb.md)."""
import json

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'

git_body = f"""## Problem

Git for Windows 2.56 (the Git of windows-latest, `2.56.1.windows.1`) is a UCRT64 build. Its root has `ucrt64`, and its launcher `bin\\bash.exe` sets `MSYSTEM=UCRT64` with `<root>\\ucrt64\\bin` first in PATH.

lci now starts Git bash without its launcher (PR #139, ADR 0124). `skipGitLauncher` always sets `MSYSTEM=MINGW64` and puts `<root>\\mingw64\\bin` first. `gitLauncherRoot` accepts a root when `mingw64\\bin` exists and does not look for `ucrt64`. On a pure UCRT64 root the launcher is kept (correct, but without the ADR 0124 speed-up). When a root has `ucrt64` AND a `mingw64\\bin` directory, lci skips the launcher with the wrong MSYSTEM and PATH, and `git`, `curl`, `openssl` come from another place.

Steps (this host has Git 2.55 MINGW64, so use a portable Git 2.56.1; extract only):

```sh
gh release download v2.56.1.windows.1 -R git-for-windows/git -p 'PortableGit-2.56.1-64-bit.7z.exe'
./PortableGit-2.56.1-64-bit.7z.exe -o"C:\\tmp\\pg" -y
mkdir -p /c/tmp/pg/mingw64/bin                      # a leftover directory
# a repo with a windows-latest job and one `shell: bash` step:
#   echo "DIFF::msystem=${{MSYSTEM-unset}}"; echo "DIFF::path_head=$(printf '%s' "$PATH" | tr ':' '\\n' | head -n 2 | tr '\\n' ' ')"; echo "DIFF::git=$(command -v git)"
LCI_BASH='C:\\tmp\\pg\\bin\\bash.exe' lci run && lci logs probe --tail 0
/c/tmp/pg/bin/bash.exe --noprofile --norc -c 'echo $MSYSTEM'   # the launcher of the same root: UCRT64
```

- Expected (GitHub, {R}47704867074, windows-latest with `mingw64\\bin` added): `msystem=UCRT64`, `path_head=/ucrt64/bin /usr/bin`, git from `/ucrt64/bin`.
- Actual (lci): `msystem=MINGW64`, `path_head=<PG>/mingw64/bin <PG>/usr/bin`, `git=/c/Program Files/Git/mingw64/bin/git` (another Git), parent process `lci.exe` (launcher skipped). Without the `mingw64\\bin` directory lci keeps the launcher and matches.

Not verified: whether an in-place upgrade from a MINGW64 Git (2.55) to 2.56 leaves `mingw64\\bin` behind. Severity depends on that. When a host moves to a UCRT64 Git, the no-launcher path is also never used.

Likely cause: `internal/executor/gitbash_windows.go:51` (`MSYSTEM` fixed to `MINGW64`), `:61` (PATH prefix fixed to `mingw64\\bin`), `:195-198` (the layout check needs `mingw64\\bin` and does not refuse a root with `ucrt64`). The launcher has its MSYSTEM built in (the 2.56.1 `bin\\bash.exe` holds the UTF-16 string `UCRT64`). Fix idea: pick `ucrt64` when it exists (MSYSTEM `UCRT64`, `<root>\\ucrt64\\bin`), else `mingw64`. This also gives UCRT64 hosts the speed-up.

Warning: do not run the harness on `zb-min-mixedgit` on a host with Git 2.56+. Its first step makes `%ProgramFiles%\\Git\\mingw64\\bin` in the host Git, which plants this condition."""

cp_body = f"""## Problem

On windows-latest, steps see console code page 65001 (UTF-8) in cmd (`chcp`), pwsh (`[Console]::OutputEncoding` / `InputEncoding`) and Git bash (`chcp.com`). lci steps inherit the code page of the console lci runs in: 437 from a normal en-US console. pwsh decodes the output of native programs with `[Console]::OutputEncoding`, so UTF-8 output of python, git, node, ... is right on GitHub and garbled in lci.

```yaml
jobs:
  cp:
    strategy: {{ fail-fast: false, matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - if: runner.os == 'Windows'
        shell: cmd
        run: |
          for /f "tokens=2 delims=:" %%a in ('chcp') do echo DIFF::cmd_cp=%%a
      - shell: pwsh
        run: |
          if ($IsWindows) {{
            Write-Output "DIFF::pwsh_out_cp=$([Console]::OutputEncoding.CodePage)"
            Write-Output "DIFF::pwsh_in_cp=$([Console]::InputEncoding.CodePage)"
          }}
          $s = python -c "import sys; sys.stdout.buffer.write('h€llo ✓'.encode('utf-8'))"
          Write-Output "DIFF::pwsh_native_utf8_ok=$($s -eq "h$([char]0x20ac)llo $([char]0x2713)")"
      - if: runner.os == 'Windows'
        shell: bash
        run: echo "DIFF::bash_cp=$(chcp.com | tr -dc '0-9')"
```

Steps: from a console where `chcp` prints 437, run `lci run --no-cache` in a clone of this workflow, then `lci logs cp --leg 1 --step 2 --tail 0`.

- Expected (GitHub, {R}47705580191): `cmd_cp= 65001`, `pwsh_out_cp=65001`, `pwsh_in_cp=65001`, `pwsh_native_utf8_ok=True`, `bash_cp=65001`.
- Actual (lci, Windows): `437` everywhere and `pwsh_native_utf8_ok=False`. Under a shared console the value even changed from step to step in one run (another program, e.g. `wsl.exe`, set 65001 on the console for a time), so the result depends on the host console, not on the workflow.

Likely cause: lci never sets a console code page for steps (no `SetConsoleOutputCP` / `SetConsoleCP` / `chcp` in the source); steps inherit lci's console (`internal/executor/local.go`). Fix idea: start Windows steps with code page 65001 (for example a new console or pseudo console set to 65001, or `SetConsoleCP`/`SetConsoleOutputCP` around the step and back after it), or document the difference. Not caused by PR #139.

Note: the harness fixture `zb-min-codepage` can MATCH by chance under the harness (shared console); run lci by hand from a 437 console."""

issues = [
    {'key': 'zb1-gitbash-ucrt64-mingw64', 'fx': 'zb-min-mixedgit',
     'title': 'Git bash without launcher: a Git root with ucrt64 and a mingw64\\bin gets MSYSTEM=MINGW64 and the mingw64 PATH (launcher sets UCRT64)',
     'body': git_body},
    {'key': 'zb2-windows-codepage', 'fx': 'zb-min-codepage',
     'title': 'Windows steps inherit the host console code page (437); GitHub steps run with 65001, so pwsh garbles UTF-8 output of native programs',
     'body': cp_body},
]
json.dump(issues, open('issues-zb.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues))
