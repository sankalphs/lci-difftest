"""Generate the zg-* fixtures (Windows script shells: pwsh, powershell, cmd, custom templates)."""
import os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = os.path.join(ROOT, 'findings', 'zg_files')

WIN = "runner.os == 'Windows'"
LIN = "runner.os == 'Linux'"


def ind(text, n):
    pad = ' ' * n
    return '\n'.join(pad + l if l else '' for l in text.strip('\n').split('\n'))


def step(sid, shell, body, cond=None, coe=True, env=None):
    s = f"      - id: {sid}\n"
    if cond:
        s += f"        if: {cond}\n"
    if coe:
        s += "        continue-on-error: true\n"
    if shell:
        q = shell.replace("'", "''")
        s += f"        shell: '{q}'\n"
    if env:
        s += "        env:\n" + ''.join(f"          {k}: '{v}'\n" for k, v in env.items())
    s += "        run: |\n" + ind(body, 10) + "\n"
    return s


def outcomes(ids):
    body = '\n'.join(f'echo "DIFF::o_{i}=${{{{ steps.{i}.outcome }}}}"' for i in ids)
    return ("      - name: outcomes\n        if: always()\n        shell: bash\n        run: |\n"
            + ind(body, 10) + "\n")


def job(name, steps, ids, oses=("ubuntu-latest", "windows-latest")):
    return (f"  {name}:\n    timeout-minutes: 8\n    strategy:\n      fail-fast: false\n      matrix:\n"
            f"        os: [{', '.join(oses)}]\n    runs-on: ${{{{ matrix.os }}}}\n    steps:\n"
            "      - uses: actions/checkout@v4\n" + ''.join(steps) + outcomes(ids))


RED = """  red:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: pwsh
        run: |
          Write-Output "DIFF::red_before=1"
          exit 7
"""


def write(name, wf, extra_files=()):
    d = os.path.join(ROOT, 'fixtures', name)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    os.makedirs(os.path.join(d, 'tools'))
    for f in ('h.ps1', 'cp.ps1'):
        shutil.copy(os.path.join(FILES, f), os.path.join(d, 'tools', f))
    for rel, text in extra_files:
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8', newline='\n').write(text)
    open(os.path.join(d, '.github', 'workflows', 'ci.yml'), 'w', encoding='utf-8', newline='\n').write(wf)
    open(os.path.join(d, 'README.md'), 'w').write(f'# {name}\n')


NAT3 = "pwsh -NoProfile -Command 'exit 3'"
STDERR = "if ($IsLinux) { sh -c 'echo zgerr >&2' } else { cmd /c \"echo zgerr 1>&2\" }"
UNI = 'é中😀'


def ps_probes(k):
    """PowerShell probes; k is the key prefix (p = pwsh, s = powershell 5.1)."""
    return [
        (f'{k}_mid', f'{NAT3}\nGet-Date | Out-Null\nWrite-Output "DIFF::{k}_mid_after=$LASTEXITCODE"'),
        (f'{k}_last', f'Write-Output "DIFF::{k}_last_before=1"\n{NAT3}'),
        (f'{k}_we', f'Write-Error "zg"\nWrite-Output "DIFF::{k}_we_after=1"'),
        (f'{k}_throw', f'throw "zg"\nWrite-Output "DIFF::{k}_throw_after=1"'),
        (f'{k}_exit3', f'exit 3\nWrite-Output "DIFF::{k}_exit3_after=1"'),
        (f'{k}_neap', f'$PSNativeCommandUseErrorActionPreference = $true\n{NAT3}\nWrite-Output "DIFF::{k}_neap_after=$LASTEXITCODE"'),
        (f'{k}_stderr', f'{STDERR}\nWrite-Output "DIFF::{k}_stderr_after=$LASTEXITCODE"'),
        (f'{k}_stderr_redir', f'$o = {STDERR} 2>&1\nWrite-Output "DIFF::{k}_stderr_redir_t=$(@($o)[0].GetType().Name)"'),
        (f'{k}_stderr_null', f'{STDERR} 2>$null\nWrite-Output "DIFF::{k}_stderr_null_after=$LASTEXITCODE"'),
        (f'{k}_trap', f'trap {{ Write-Output "DIFF::{k}_trap_hit=1" }}\nthrow "t"\nWrite-Output "DIFF::{k}_trap_after=1"'),
        (f'{k}_eapc', f"$ErrorActionPreference = 'Continue'\nGet-Item ./nosuch_zg\nWrite-Output \"DIFF::{k}_eapc_after=$?\""),
        (f'{k}_eapc_last', f"$ErrorActionPreference = 'Continue'\nWrite-Output \"DIFF::{k}_eapc_last_before=1\"\nGet-Item ./nosuch_zg"),
        (f'{k}_eapc_nat', f"$ErrorActionPreference = 'Continue'\n{NAT3}\nWrite-Output \"DIFF::{k}_eapc_nat_after=$LASTEXITCODE\""),
        (f'{k}_strict', f'Set-StrictMode -Version Latest\n$x = $zgUndefined\nWrite-Output "DIFF::{k}_strict_after=1"'),
        (f'{k}_lec0', f'$global:LASTEXITCODE = 0\n{NAT3}\n$global:LASTEXITCODE = 0\nWrite-Output "DIFF::{k}_lec0_after=1"'),
        (f'{k}_exitfn', f'function f {{ exit 4 }}\nf\nWrite-Output "DIFF::{k}_exitfn_after=1"'),
        (f'{k}_info', '\n'.join([
            f'Write-Output "DIFF::{k}_major=$($PSVersionTable.PSVersion.Major)"',
            f'Write-Output "DIFF::{k}_host=$($host.Name)"',
            f'Write-Output "DIFF::{k}_eap=$ErrorActionPreference"',
            f'Write-Output "DIFF::{k}_neapv=$PSNativeCommandUseErrorActionPreference"',
            f'Write-Output "DIFF::{k}_inv=$($MyInvocation.InvocationName)|$($MyInvocation.CommandOrigin)"',
            f'Write-Output "DIFF::{k}_redir=$([Console]::IsOutputRedirected)|$([Console]::IsErrorRedirected)"',
            f'Write-Output "DIFF::{k}_interactive=$([Environment]::UserInteractive)"',
            f'Write-Output "DIFF::{k}_lang=$($ExecutionContext.SessionState.LanguageMode)"',
            f'Write-Output "DIFF::{k}_cp=$([Console]::OutputEncoding.CodePage)|$([Console]::InputEncoding.CodePage)|$($OutputEncoding.CodePage)"',
            f'Write-Output "DIFF::{k}_lec_start=$(Test-Path variable:\\LASTEXITCODE)"',
            f'Write-Output "DIFF::{k}_scope=$((Get-Variable -Name ErrorActionPreference -Scope 0 -ErrorAction SilentlyContinue) -ne $null)"',
            f'Write-Output "DIFF::{k}_execpol=$(Get-ExecutionPolicy)"' if k == 's' else '',
            f'& "$env:GITHUB_WORKSPACE/tools/h.ps1" $PSCommandPath {k}_self',
        ])),
        (f'{k}_uni', '\n'.join([
            f"$s = '{UNI}'",
            f'Write-Output "DIFF::{k}_uni_units=$(($s.ToCharArray() | ForEach-Object {{ [int]$_ }}) -join \',\')"',
            f'Write-Output "DIFF::{k}_uni_raw=$s"',
            f'pwsh -NoProfile -File "$env:GITHUB_WORKSPACE/tools/cp.ps1" {k}_uni_arg $s',
            f'$s | pwsh -NoProfile -File "$env:GITHUB_WORKSPACE/tools/cp.ps1" {k}_uni_pipe',
            f'$n = pwsh -NoProfile -Command "[char]0xE9 + [char]0x4E2D"',
            f'Write-Output "DIFF::{k}_uni_capture=$(($n.ToCharArray() | ForEach-Object {{ [int]$_ }}) -join \',\')"',
        ])),
    ]


def gen_pwsh():
    steps, ids = [], []
    for sid, body in ps_probes('p'):
        steps.append(step(sid, 'pwsh', body)); ids.append(sid)
    for sid, body in ps_probes('s'):
        steps.append(step(sid, 'powershell', body, cond=WIN)); ids.append(sid)
    wf = "name: zg-pwsh\non: push\njobs:\n" + job('ps', steps, ids) + RED
    write('zg-pwsh', wf)


def gen_cmd():
    C = 'cmd'
    probes = [
        ('c_errlast', 'cmd /c exit 3\necho DIFF::c_errlast_after=%ERRORLEVEL%'),
        ('c_errok', 'cmd /c exit 3\nver >nul\necho DIFF::c_errok_after=%ERRORLEVEL%'),
        ('c_exitb4', 'echo DIFF::c_exitb4_before=1\nexit /b 4\necho DIFF::c_exitb4_after=1'),
        ('c_exit4', 'echo DIFF::c_exit4_before=1\nexit 4\necho DIFF::c_exit4_after=1'),
        ('c_exitb_noarg', 'cmd /c exit 6\nexit /b'),
        ('c_mid', 'dir nosuch_zg_dir >nul 2>&1\necho DIFF::c_mid_after=%ERRORLEVEL%'),
        ('c_bang', 'set V=1\necho DIFF::c_bang=!V!\nsetlocal EnableDelayedExpansion\necho DIFF::c_bang2=!V!\nendlocal'),
        ('c_pct', 'echo DIFF::c_pct2=100%%\necho DIFF::c_pct1=50%\nfor %%i in (a b) do echo DIFF::c_for_%%i=1\necho DIFF::c_substr=%COMSPEC:~-7%\necho DIFF::c_undef=[%ZG_UNDEFINED%]'),
        ('c_ext', 'set /a N=2+3\necho.\necho DIFF::c_seta=%N%\nif defined COMSPEC echo DIFF::c_ifdef=1\nif /i "A"=="a" echo DIFF::c_ifi=1\necho DIFF::c_cmdext=%CMDEXTVERSION%'),
        ('c_echo', 'prompt DIFF::c_echoed$Q\nrem off_line\necho on\nrem on_line\n@echo off\nrem after_line\necho DIFF::c_echo_end=1'),
        ('c_call', 'call :sub a "b c"\necho DIFF::c_call_el=%ERRORLEVEL%\ngoto :eof\n:sub\necho DIFF::c_sub_args=[%*] n1=%~1 n2=%~2\nexit /b 6'),
        ('c_goto_eof_top', 'echo DIFF::c_goto_before=1\ngoto :eof\necho DIFF::c_goto_after=1'),
        ('c_caret', 'echo DIFF::c_caret=a ^\nb'),
        ('c_setlocal', 'setlocal\nset ZGL=1\nendlocal\necho DIFF::c_setlocal=[%ZGL%]'),
        ('c_paren', '(\n  echo DIFF::c_paren=1\n  exit /b 5\n)\necho DIFF::c_paren_after=1'),
        ('c_args', 'echo DIFF::c_args=[%*]\necho DIFF::c_x0=%~x0'),
        ('c_info', 'for /f "tokens=2 delims=:" %%c in (\'chcp\') do echo DIFF::c_chcp=%%c\nset "ZG_CL=%CMDCMDLINE%"\npwsh -NoProfile -File "%GITHUB_WORKSPACE%\\tools\\h.ps1" "%~f0" c_self'),
        ('c_uni', f'echo DIFF::c_uni_raw={UNI}\nset "S={UNI}"\npwsh -NoProfile -File "%GITHUB_WORKSPACE%\\tools\\cp.ps1" c_uni_arg "%S%"\necho %S%| pwsh -NoProfile -File "%GITHUB_WORKSPACE%\\tools\\cp.ps1" c_uni_pipe'),
        ('c_errlvl_var', 'set ERRORLEVEL=9\ncmd /c exit 2\necho DIFF::c_errlvl_var=%ERRORLEVEL%\nset ERRORLEVEL=\nver >nul'),
    ]
    steps = [step(i, C, b) for i, b in probes]
    ids = [i for i, _ in probes]
    wf = "name: zg-cmd\non: push\njobs:\n" + job('cm', steps, ids, oses=('windows-latest',)) + """  ok:
    runs-on: windows-latest
    steps:
      - shell: cmd
        run: echo DIFF::ok=1
  bad:
    runs-on: windows-latest
    steps:
      - shell: cmd
        run: |
          echo DIFF::bad_before=1
          cmd /c exit 9
"""
    write('zg-cmd', wf)


def gen_custom():
    H = '& "$env:GITHUB_WORKSPACE/tools/h.ps1" $PSCommandPath '
    first_cmd = lambda key: f'/D /V:ON /C "set /p L=<{{0}}& echo DIFF::{key}=!L!"'
    first_ps = lambda key: (f"-NoProfile -Command \"'DIFF::{key}_first=' + (Get-Content -LiteralPath '{{0}}' -TotalCount 1); "
                            f"'DIFF::{key}_ext=' + [IO.Path]::GetExtension('{{0}}')\"")
    iex = "-NoProfile -Command \"Invoke-Expression (Get-Content -Raw -LiteralPath '{0}')\""
    w = [
        # the three templates from the task
        ('u_pwshfile', 'pwsh -NoLogo -NonInteractive -File {0}', None,
         f'{H}u_pwshfile\n{NAT3}\nWrite-Output "DIFF::u_pwshfile_after=$LASTEXITCODE"'),
        ('u_pwshfile_throw', 'pwsh -NoLogo -NonInteractive -File {0}', None, 'throw "zg"\nWrite-Output "DIFF::u_pwshfile_throw_after=1"'),
        ('u_pwshfile_we', 'pwsh -NoLogo -NonInteractive -File {0}', None, 'Write-Error "zg"\nWrite-Output "DIFF::u_pwshfile_we_after=1"'),
        ('u_cmdc', 'cmd /c {0}', WIN,
         'echo DIFF::u_cmdc_x0=%~x0\nset "ZG_CL=%CMDCMDLINE%"\npwsh -NoProfile -File "%GITHUB_WORKSPACE%\\tools\\h.ps1" "%~f0" u_cmdc\ncmd /c exit 3\necho DIFF::u_cmdc_after=%ERRORLEVEL%'),
        ('u_cmdc_exitb', 'cmd /c {0}', WIN, 'exit /b 4\necho DIFF::u_cmdc_exitb_after=1'),
        ('u_cmdc_goto', 'cmd /c {0}', WIN, 'call :sub\ngoto :eof\n:sub\nexit /b 5'),
        ('u_cmdc_ok_last', 'cmd /c {0}', WIN, 'cmd /c exit 3\nver >nul'),
        ('u_ps51file', 'powershell -ExecutionPolicy Bypass -File {0}', WIN,
         f'{H}u_ps51file\n$s = \'{UNI}\'\nWrite-Output "DIFF::u_ps51file_units=$(($s.ToCharArray() | ForEach-Object {{ [int]$_ }}) -join \',\')"\n{NAT3}\nWrite-Output "DIFF::u_ps51file_after=$LASTEXITCODE"'),
        ('u_ps51file_throw', 'powershell -ExecutionPolicy Bypass -File {0}', WIN, 'throw "zg"\nWrite-Output "DIFF::u_ps51file_throw_after=1"'),
        ('u_pwshcmd', 'pwsh -NoProfile -Command "& \'{0}\'"', None, f'{H}u_pwshcmd\n{NAT3}\nWrite-Output "DIFF::u_pwshcmd_after=$LASTEXITCODE"'),
        # program names that are not exactly pwsh/powershell/cmd
        ('u_pwshexe', 'pwsh.exe ' + first_ps('u_pwshexe'), WIN, 'Write-Output zg'),
        ('u_pwshexe_iex', 'pwsh.exe ' + iex, WIN, f'{NAT3}\nWrite-Output "DIFF::u_pwshexe_iex_after=$LASTEXITCODE"'),
        ('u_psexe', 'powershell.exe ' + first_ps('u_psexe'), WIN, 'Write-Output zg'),
        ('u_pspath', 'C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe ' + first_ps('u_pspath'), WIN, 'Write-Output zg'),
        ('u_cmdexe', 'cmd.exe ' + first_cmd('u_cmdexe_first'), WIN, 'echo zg'),
        ('u_cmdpath', 'C:\\Windows\\System32\\cmd.exe ' + first_cmd('u_cmdpath_first'), WIN, 'echo zg'),
        ('u_cmdexe_call', 'cmd.exe /D /E:ON /V:OFF /S /C "CALL "{0}""', WIN, 'echo DIFF::u_cmdexe_call_ran=1'),
        ('u_pwsh_first', 'pwsh ' + first_ps('u_pwsh_first'), None, 'Write-Output zg'),
        ('u_cmd_first', 'cmd ' + first_cmd('u_cmd_first_first'), WIN, 'echo zg'),
        ('u_lxpath', '/tmp/zgpw/pwsh ' + first_ps('u_lxpath'), LIN, 'Write-Output zg'),
        ('u_lxpath_iex', '/tmp/zgpw/pwsh ' + iex, LIN, f'{NAT3}\nWrite-Output "DIFF::u_lxpath_iex_after=$LASTEXITCODE"'),
    ]
    steps = ["      - name: link pwsh\n        if: runner.os == 'Linux'\n        run: mkdir -p /tmp/zgpw && ln -sf \"$(command -v pwsh)\" /tmp/zgpw/pwsh\n"]
    ids = []
    for sid, sh, cond, body in w:
        steps.append(step(sid, sh, body, cond=cond)); ids.append(sid)
    wf = "name: zg-custom\non: push\njobs:\n" + job('cu', steps, ids) + RED
    write('zg-custom', wf)


def gen_enc():
    H = '& "$env:GITHUB_WORKSPACE/tools/h.ps1" $PSCommandPath '
    probes = [
        ('e_pwsh', 'pwsh', None, f'{H}e_pwsh'),
        ('e_ps51', 'powershell', WIN, f'{H}e_ps51'),
        ('e_cmd', 'cmd', WIN, 'set "ZG_CL=%CMDCMDLINE%"\npwsh -NoProfile -File "%GITHUB_WORKSPACE%\\tools\\h.ps1" "%~f0" e_cmd'),
        ('e_bash', 'bash', None,
         'p="$0"\nif command -v cygpath >/dev/null; then p="$(cygpath -w "$0")"; fi\nZG_NOCL=1 pwsh -NoProfile -File "$GITHUB_WORKSPACE/tools/h.ps1" "$p" e_bash\n'
         'v=abc\necho "DIFF::e_bash_v=$(printf %s "$v" | od -An -tx1 | tr -d " ")"\n'
         'cat > "$RUNNER_TEMP/zg_here.txt" <<EOF\nline1\nEOF\necho "DIFF::e_bash_here=$(od -An -tx1 "$RUNNER_TEMP/zg_here.txt" | tr -d " \\n")"'),
        ('e_sh', 'sh', None,
         'p="$0"\nif command -v cygpath >/dev/null; then p="$(cygpath -w "$0")"; fi\nZG_NOCL=1 pwsh -NoProfile -File "$GITHUB_WORKSPACE/tools/h.ps1" "$p" e_sh'),
        ('e_py', 'python', None,
         'import hashlib, os\nb = open(__file__, "rb").read()\n'
         'print("DIFF::e_py_sha=" + hashlib.sha256(b).hexdigest())\n'
         'print("DIFF::e_py_bytes=len=%d cr=%d lf=%d ext=%s" % (len(b), b.count(b"\\r"), b.count(b"\\n"), os.path.splitext(__file__)[1]))\n'
         f's = "{UNI}"\nprint("DIFF::e_py_units=" + ",".join(str(ord(c)) for c in s))'),
        ('e_pwsh_uni', 'pwsh', None, f'{H}e_pwsh_uni\n$s = \'{UNI}\'\nWrite-Output "DIFF::e_pwsh_uni_units=$(($s.ToCharArray() | ForEach-Object {{ [int]$_ }}) -join \',\')"'),
        ('e_ps51_uni', 'powershell', WIN, f'{H}e_ps51_uni\n$s = \'{UNI}\'\nWrite-Output "DIFF::e_ps51_uni_units=$(($s.ToCharArray() | ForEach-Object {{ [int]$_ }}) -join \',\')"'),
        ('e_cmd_uni', 'cmd', WIN, f'set "ZG_NOCL=1"\npwsh -NoProfile -File "%GITHUB_WORKSPACE%\\tools\\h.ps1" "%~f0" e_cmd_uni\nrem {UNI}'),
        ('e_trail', 'pwsh', None, f'{H}e_trail\nWrite-Output "DIFF::e_trail=1"   \n\n\n'),
    ]
    steps, ids = [], []
    for sid, sh, cond, body in probes:
        steps.append(step(sid, sh, body, cond=cond)); ids.append(sid)
    # a run: with no trailing newline (>- folded, strip) and one with keep (|+)
    steps.append("      - id: e_strip\n        continue-on-error: true\n        shell: pwsh\n        run: >-\n"
                 "          & \"$env:GITHUB_WORKSPACE/tools/h.ps1\" $PSCommandPath e_strip\n")
    steps.append("      - id: e_keep\n        continue-on-error: true\n        shell: pwsh\n        run: |+\n"
                 "          & \"$env:GITHUB_WORKSPACE/tools/h.ps1\" $PSCommandPath e_keep\n\n\n"
                 "      - id: e_cmd_strip\n        if: runner.os == 'Windows'\n        continue-on-error: true\n        shell: cmd\n        run: >-\n"
                 "          pwsh -NoProfile -File \"%GITHUB_WORKSPACE%\\tools\\h.ps1\" \"%~f0\" e_cmd_strip\n")
    ids += ['e_strip', 'e_keep', 'e_cmd_strip']
    wf = "name: zg-enc\non: push\njobs:\n" + job('en', steps, ids) + RED
    write('zg-enc', wf)


if __name__ == '__main__':
    gen_pwsh(); gen_cmd(); gen_custom(); gen_enc()
    print('ok')
