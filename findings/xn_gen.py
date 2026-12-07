"""XN: differential fuzz of shell: and run: script handling (lci vs GitHub).

  python findings/xn_gen.py <round>     write fixtures/xn-fuzz<round>  (harness `all`)
                                        and fixtures/xn-tplw<round> / xn-tpll<round> (one file per
                                        load-risky template; run with findings/xk_tool.py)

Every case is one step with id, continue-on-error: true and a probe script. The last step
(if: always()) prints DIFF::o_<id>=<outcome>. Probes print DIFF::<id>_<key>=<value>.
Run values are JSON strings (valid YAML double-quoted scalars), so \\r and no final newline
are exact. Random cases use random.Random(<round> * 1000 + 7).
"""
import json, os, random, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNI = 'é中😀'

# ---------------------------------------------------------------- probes per family

def posix_file(c, sh=False):
    """Script file facts: extension, name length, backslash, sha of text without CR, CR count, dir."""
    s = f'''f="$0"
case "${{f##*[/\\\\]}}" in *.*) e=".${{f##*.}}";; *) e=none;; esac
echo "DIFF::{c}_ext=$e"
b="${{f##*[/\\\\]}}"; b="${{b%.*}}"; echo "DIFF::{c}_namelen=${{#b}}"
case "$f" in *\\\\*) echo "DIFF::{c}_bs=1";; *) echo "DIFF::{c}_bs=0";; esac
echo "DIFF::{c}_sum=$(tr -d '\\r' < "$f" | sha256sum | cut -c1-16)"
echo "DIFF::{c}_crs=$(tr -cd '\\r' < "$f" | wc -c | tr -d ' ')"
u=$(cygpath -u "$f" 2>/dev/null || printf %s "$f")
echo "DIFF::{c}_tmp=$([ "$(cd "$(dirname "$u")" && pwd -P)" = "$(cd "$RUNNER_TEMP" && pwd -P)" ] && echo y || echo n)"
echo "DIFF::{c}_cwd=$([ "$(pwd -P)" = "$(cd "$GITHUB_WORKSPACE" && pwd -P)" ] && echo ws || echo other)"
echo "DIFF::{c}_argc=$#"
'''
    if not sh:
        s += f'''echo "DIFF::{c}_src0=$([ "${{BASH_SOURCE[0]}}" = "$0" ] && echo same || echo "${{#BASH_SOURCE[@]}}")"
echo "DIFF::{c}_a1=$([ "${{1-}}" = "$0" ] && echo same || echo "${{1-unset}}")"
'''
    return s


def posix_env(c, sh=False):
    s = f'''echo "DIFF::{c}_flags=$-"
echo "DIFF::{c}_shlvl=${{SHLVL-unset}}"
echo "DIFF::{c}_SHELL=${{SHELL-unset}}"
echo "DIFF::{c}_BASH_ENV=${{BASH_ENV-unset}}"
echo "DIFF::{c}_ENV=${{ENV-unset}}"
echo "DIFF::{c}_umask=$(umask)"
echo "DIFF::{c}_TERM=${{TERM-unset}}"
echo "DIFF::{c}_ifs=$(printf %s "$IFS" | od -An -tx1 | tr -d ' \\n')"
echo "DIFF::{c}_stdin=$(if IFS= read -r x; then echo "line:$x"; else echo "eof:$x"; fi)"
echo "DIFF::{c}_PS4=${{PS4-unset}}"
echo "DIFF::{c}_POSIXLY_CORRECT=${{POSIXLY_CORRECT-unset}}"
'''
    if not sh:
        s += f'''echo "DIFF::{c}_shellopts=$SHELLOPTS"
echo "DIFF::{c}_bashopts=$BASHOPTS"
echo "DIFF::{c}_login=$(shopt -q login_shell && echo y || echo n)"
echo "DIFF::{c}_argv0=${{BASH_ARGV0-unset}}" | sed -E 's/=.*[/\\\\]/=/; s/=[0-9a-f-]{{36}}/=GUID/; s/=[^.]*\\./=NAME./'
echo "DIFF::{c}_bashver=${{BASH_VERSINFO[0]}}.${{BASH_VERSINFO[1]}}"
'''
    return s


def pwsh_probe(c):
    return f'''$f = $PSCommandPath
"DIFF::{c}_ext=$([IO.Path]::GetExtension($f))"
"DIFF::{c}_namelen=$([IO.Path]::GetFileNameWithoutExtension($f).Length)"
$raw = [IO.File]::ReadAllBytes($f)
"DIFF::{c}_crs=$(@($raw | Where-Object {{ $_ -eq 13 }}).Count)"
"DIFF::{c}_bom=$($raw[0] -eq 0xEF)"
$t = [Text.Encoding]::UTF8.GetBytes(([Text.Encoding]::UTF8.GetString($raw)).Replace("`r", ''))
"DIFF::{c}_sum=$(([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($t)) -replace '-','').Substring(0,16).ToLower())"
"DIFF::{c}_tmp=$([IO.Path]::GetDirectoryName((Resolve-Path -LiteralPath $f).Path) -eq (Resolve-Path -LiteralPath $env:RUNNER_TEMP).Path.TrimEnd('\\','/'))"
"DIFF::{c}_cwd=$(if ((Get-Location).Path -eq (Resolve-Path -LiteralPath $env:GITHUB_WORKSPACE).Path) {{ 'ws' }} else {{ 'other' }})"
"DIFF::{c}_ed=$($PSVersionTable.PSEdition)"
"DIFF::{c}_ev=$ErrorView"
"DIFF::{c}_nat=$PSNativeCommandUseErrorActionPreference"
"DIFF::{c}_eap=$ErrorActionPreference"
"DIFF::{c}_pp=$ProgressPreference"
"DIFF::{c}_ip=$InformationPreference"
"DIFF::{c}_vp=$VerbosePreference"
"DIFF::{c}_wp=$WarningPreference"
"DIFF::{c}_render=$(if ($PSStyle) {{ $PSStyle.OutputRendering }} else {{ 'none' }})"
"DIFF::{c}_redir=$([Console]::IsOutputRedirected)/$([Console]::IsErrorRedirected)/$([Console]::IsInputRedirected)"
"DIFF::{c}_host=$($Host.Name)"
"DIFF::{c}_ui=$([Environment]::UserInteractive)"
"DIFF::{c}_lang=$($ExecutionContext.SessionState.LanguageMode)"
"DIFF::{c}_oe=$($OutputEncoding.CodePage)"
"DIFF::{c}_TERM=$(if ($null -eq $env:TERM) {{ 'unset' }} else {{ $env:TERM }})"
"DIFF::{c}_NO_COLOR=$(if ($null -eq $env:NO_COLOR) {{ 'unset' }} else {{ $env:NO_COLOR }})"
"DIFF::{c}_argc=$($args.Count)"
"DIFF::{c}_inv=$(if ($MyInvocation.InvocationName -eq '.') {{ 'dot' }} elseif ($MyInvocation.InvocationName -eq '&') {{ 'amp' }} else {{ 'path' }})"
"DIFF::{c}_lec=$(if (Test-Path variable:LASTEXITCODE) {{ $LASTEXITCODE }} else {{ 'unset' }})"
"DIFF::{c}_strict=$(try {{ $null = $nosuchvar_xn.x; 'off' }} catch {{ 'on' }})"
"DIFF::{c}_psver=$($PSVersionTable.PSVersion.Major).$($PSVersionTable.PSVersion.Minor)"
'''


def py_probe(c):
    return f'''import sys, os, hashlib
P = lambda k, v: print("DIFF::{c}_" + k + "=" + str(v), flush=True)
f = __file__
P("ext", os.path.splitext(f)[1] or "none")
P("namelen", len(os.path.splitext(os.path.basename(f))[0]))
P("argv0eq", sys.argv[0] == f)
P("argv", sys.argv[1:])
b = open(f, "rb").read()
P("sum", hashlib.sha256(b.replace(b"\\r", b"")).hexdigest()[:16])
P("crs", b.count(b"\\r"))
P("bom", b[:3] == b"\\xef\\xbb\\xbf")
nc = lambda p: os.path.normcase(os.path.realpath(p))
P("tmp", nc(os.path.dirname(f)) == nc(os.environ["RUNNER_TEMP"]))
P("cwd", nc(os.getcwd()) == nc(os.environ["GITHUB_WORKSPACE"]))
P("enc", sys.stdout.encoding)
P("errenc", sys.stderr.encoding)
P("utf8", sys.flags.utf8_mode)
P("unbuf", sys.stdout.write_through)
P("lb", sys.stdout.line_buffering)
for k in ("PYTHONIOENCODING", "PYTHONUTF8", "PYTHONUNBUFFERED", "PYTHONDONTWRITEBYTECODE", "PYTHONHOME", "PYTHONPATH"):
    P(k, os.environ.get(k, "unset"))
P("stdin", repr(sys.stdin.read()) if sys.stdin else "none")
P("isatty", (sys.stdin.isatty() if sys.stdin else None, sys.stdout.isatty()))
P("pyver", "%d.%d" % sys.version_info[:2])
if os.name != "nt":
    P("umask", oct(os.umask(0o22)))
'''


def node_probe(c):
    return f'''const path = require("path"), fs = require("fs"), crypto = require("crypto");
const P = (k, v) => console.log("DIFF::{c}_" + k + "=" + v);
const f = process.argv[1];
P("ext", path.extname(f) || "none");
P("namelen", path.basename(f, path.extname(f)).length);
P("argc", process.argv.length);
const b = fs.readFileSync(f);
P("crs", b.filter(x => x === 13).length);
P("sum", crypto.createHash("sha256").update(Buffer.from(b.filter(x => x !== 13))).digest("hex").slice(0, 16));
P("tmp", path.dirname(fs.realpathSync(f)).toLowerCase() === fs.realpathSync(process.env.RUNNER_TEMP).toLowerCase());
P("tty", String(process.stdin.isTTY) + "/" + String(process.stdout.isTTY));
P("FORCE_COLOR", process.env.FORCE_COLOR === undefined ? "unset" : process.env.FORCE_COLOR);
'''


def perl_probe(c):
    return f'''my $f = $0;
my ($e) = $f =~ /(\\.[^.\\\\\\/]*)$/;
print "DIFF::{c}_ext=" . ($e // "none") . "\\n";
print "DIFF::{c}_argc=" . scalar(@ARGV) . "\\n";
open(my $h, "<:raw", $f) or die "open";
local $/; my $t = <$h>; close $h;
my $n = () = $t =~ /\\r/g;
print "DIFF::{c}_crs=$n\\n";
'''


def cmd_probe(c):
    return f'''echo DIFF::{c}_ext=%~x0
echo DIFF::{c}_size=%~z0
if /i "%~dp0"=="%RUNNER_TEMP%\\" (echo DIFF::{c}_tmp=y) else (echo DIFF::{c}_tmp=n)
if /i "%CD%"=="%GITHUB_WORKSPACE%" (echo DIFF::{c}_cwd=ws) else (echo DIFF::{c}_cwd=other)
echo DIFF::{c}_el0=%ERRORLEVEL%
echo DIFF::{c}_cmdext=%CMDEXTVERSION%
set XNA=1
echo DIFF::{c}_dx=!XNA!
echo DIFF::{c}_args=[%*]
'''


# ---------------------------------------------------------------- shells

# id, shell value (None = no shell:), family, os (A both, L linux, W windows)
SHELLS = [
    ('dl', None, 'bash', 'L'), ('dw', None, 'pwsh', 'W'),
    ('bash', 'bash', 'bash', 'A'), ('sh', 'sh', 'sh', 'A'),
    ('bT', 'bash {0}', 'bash', 'A'), ('bQ', 'bash "{0}"', 'bash', 'A'),
    ('bFull', 'bash --noprofile --norc -eo pipefail {0}', 'bash', 'A'),
    ('bFull2', 'bash --noprofile --norc -e -o pipefail {0}', 'bash', 'A'),
    ('bE', 'bash -e {0}', 'bash', 'A'), ('shE', 'sh -e {0}', 'sh', 'A'),
    ('b2', 'bash {0} {0}', 'bash', 'A'), ('bX', 'bash {0} extra "two words"', 'bash', 'A'),
    ('bSp', 'bash  -e   {0}', 'bash', 'A'), ('bLead', ' bash {0}', 'bash', 'A'),
    ('bin', '/bin/bash {0}', 'bash', 'L'), ('envb', '/usr/bin/env bash {0}', 'bash', 'L'),
    ('bSrc', 'bash -c "source {0}"', 'bash', 'L'), ('shDot', 'sh -c ". {0}"', 'sh', 'L'),
    ('bLogin', 'bash -l {0}', 'bash', 'L'),
    ('pwsh', 'pwsh', 'pwsh', 'A'), ('pT', 'pwsh -command ". \'{0}\'"', 'pwsh', 'A'),
    ('pF', 'pwsh -File {0}', 'pwsh', 'A'), ('pNP', 'pwsh -NoProfile -NonInteractive -command ". \'{0}\'"', 'pwsh', 'A'),
    ('pAmp', 'pwsh -command "& \'{0}\'"', 'pwsh', 'A'), ('pFa', 'pwsh -File {0} a1 "b 2"', 'pwsh', 'A'),
    ('ps', 'powershell', 'pwsh', 'W'), ('psT', 'powershell -command ". \'{0}\'"', 'pwsh', 'W'),
    ('psF', 'powershell -NoProfile -ExecutionPolicy Bypass -File {0}', 'pwsh', 'W'),
    ('cmd', 'cmd', 'cmd', 'W'), ('cC', 'cmd /c {0}', 'cmd', 'W'),
    ('cT', 'cmd /D /E:ON /V:OFF /S /C "CALL "{0}""', 'cmd', 'W'),
    ('cV', 'cmd /D /E:ON /V:ON /S /C "CALL "{0}" x1 y2"', 'cmd', 'W'),
    ('py', 'python', 'py', 'A'), ('pyT', 'python {0}', 'py', 'A'), ('pyU', 'python -u {0}', 'py', 'A'),
    ('pyA', 'python {0} a "b c"', 'py', 'A'), ('py3', 'python3 {0}', 'py', 'L'), ('pyX', 'python -X utf8 {0}', 'py', 'A'),
    ('node', 'node {0}', 'node', 'W'), ('perl', 'perl {0}', 'perl', 'A'), ('perlW', 'perl -w {0}', 'perl', 'L'),
]


def probe(fam, c):
    return {'bash': lambda: posix_file(c) + posix_env(c), 'sh': lambda: posix_file(c, True) + posix_env(c, True),
            'pwsh': lambda: pwsh_probe(c), 'py': lambda: py_probe(c), 'node': lambda: node_probe(c),
            'perl': lambda: perl_probe(c), 'cmd': lambda: cmd_probe(c)}[fam]()


# ---------------------------------------------------------------- script ops per family

def op(fam, kind, c, i, n=0):
    m = f'{c}_m{i}'
    t = {
        'bash': {'ok': 'true', 'false': 'false', 'pipe': 'false | true', 'exit': f'exit {n}', 'unset': 'echo "u:$XN_UNSET_VAR"',
                 'nf': 'nosuchcmd_xn', 'mark': f'echo "DIFF::{m}=$?"', 'git': 'git rev-parse -q --verify nosuchref_xn',
                 'sub': '(exit 4)', 'ret': 'return 6 2>/dev/null || true', 'setu': 'set -u'},
        'sh': {'ok': 'true', 'false': 'false', 'pipe': 'false | true', 'exit': f'exit {n}', 'unset': 'echo "u:$XN_UNSET_VAR"',
               'nf': 'nosuchcmd_xn', 'mark': f'echo "DIFF::{m}=$?"', 'git': 'git rev-parse -q --verify nosuchref_xn',
               'sub': '(exit 4)', 'ret': 'true', 'setu': 'set -u'},
        'pwsh': {'ok': 'Write-Output ok', 'false': 'Write-Error boom', 'pipe': 'Get-Item nosuch_xn -ErrorAction SilentlyContinue',
                 'exit': f'exit {n}', 'unset': 'Write-Output "u:$xn_unset_var"', 'nf': 'nosuchcmd_xn',
                 'mark': f'Write-Output "DIFF::{m}=$?"', 'git': 'git rev-parse -q --verify nosuchref_xn',
                 'sub': 'throw "thrown"', 'ret': 'return', 'setu': 'Set-StrictMode -Version Latest'},
        'cmd': {'ok': 'ver >nul', 'false': 'nosuchcmd_xn', 'pipe': 'type nosuch_xn 2>nul | sort',
                'exit': f'exit /b {n}', 'unset': 'echo u:%XN_UNSET_VAR%', 'nf': 'nosuchcmd_xn',
                'mark': f'echo DIFF::{m}=%ERRORLEVEL%', 'git': 'git rev-parse -q --verify nosuchref_xn',
                'sub': 'cmd /c exit 4', 'ret': 'goto :eof', 'setu': 'setlocal'},
        'py': {'ok': 'pass', 'false': 'import subprocess; subprocess.call(["git", "rev-parse", "-q", "--verify", "nosuchref_xn"])',
               'pipe': 'print("p", flush=True)', 'exit': f'import sys; sys.exit({n})', 'unset': 'import os; print("u:" + os.environ.get("XN_UNSET_VAR", ""))',
               'nf': 'nosuchname_xn', 'mark': f'print("DIFF::{m}=1", flush=True)', 'git': 'raise SystemExit("msg")',
               'sub': 'raise ValueError("v")', 'ret': 'import sys; sys.stdout.flush()', 'setu': 'import os'},
        'node': {'ok': '0;', 'false': 'process.exitCode = 5;', 'pipe': 'console.error("e");', 'exit': f'process.exit({n});',
                 'unset': 'console.log("u:" + (process.env.XN_UNSET_VAR || ""));', 'nf': 'nosuchname_xn();',
                 'mark': f'console.log("DIFF::{m}=" + (process.exitCode ?? "u"));', 'git': 'throw new Error("t");',
                 'sub': 'Promise.reject(new Error("r"));', 'ret': '0;', 'setu': '"use strict";'},
        'perl': {'ok': '1;', 'false': 'system("git rev-parse -q --verify nosuchref_xn");', 'pipe': 'print STDERR "e\\n";',
                 'exit': f'exit {n};', 'unset': 'print "u:" . ($ENV{XN_UNSET_VAR} // "") . "\\n";', 'nf': 'nosuchsub_xn();',
                 'mark': f'print "DIFF::{m}=" . ($? >> 8) . "\\n";', 'git': 'warn "w\\n";', 'sub': '$! = 0; die "d\\n";',
                 'ret': '1;', 'setu': 'use strict;'},
    }
    return t[fam][kind]


# ---------------------------------------------------------------- generator

def step(cid, shell, run, os_, extra=None):
    s = {'id': cid, 'name': cid, 'continue-on-error': True, 'timeout-minutes': 3}
    if os_ == 'L':
        s['if'] = "runner.os == 'Linux'"
    elif os_ == 'W':
        s['if'] = "runner.os == 'Windows'"
    if shell is not None:
        s['shell'] = shell
    if extra:
        s.update(extra)
    s['run'] = run
    return s


def emit_steps(steps):
    out = []
    for s in steps:
        out.append(f"      - id: {s['id']}")
        for k in ('name', 'if', 'shell', 'working-directory', 'continue-on-error', 'timeout-minutes'):
            if k in s:
                out.append(f'        {k}: {json.dumps(s[k], ensure_ascii=False)}')
        if 'env' in s:
            out.append('        env:')
            for k, v in s['env'].items():
                out.append(f'          {k}: {json.dumps(v, ensure_ascii=False)}')
        out.append(f"        run: {json.dumps(s['run'], ensure_ascii=False)}")
    return out


def report(steps):
    lines = [f"echo \"DIFF::o_{s['id']}=${{{{ steps.{s['id']}.outcome }}}}\"" for s in steps]
    return ['      - name: report', '        if: always()', '        shell: bash',
            '        run: ' + json.dumps('\n'.join(lines) + '\n')]


CHECKOUT = False


def workflow(name, steps, defaults=None, jobdefaults=None):
    y = [f'name: {name}', 'on: push']
    if defaults:
        y += ['defaults:', '  run:', f'    shell: {json.dumps(defaults)}']
    y += ['jobs:', '  c:', '    strategy:', '      fail-fast: false', '      matrix:',
          '        os: [ubuntu-latest, windows-latest]', '    runs-on: ${{ matrix.os }}']
    if jobdefaults:
        y += ['    defaults:', '      run:', f'        shell: {json.dumps(jobdefaults)}']
    y += ['    steps:']
    if CHECKOUT:  # round 2+: checkout first, so git exit codes match
        y += ['      - uses: actions/checkout@v4']
    y += emit_steps(steps) + report(steps)
    return '\n'.join(y) + '\n'


def gen(rnd):
    rng = random.Random(rnd * 1000 + 7)
    global CHECKOUT
    CHECKOUT = rnd >= 2
    fx = os.path.join(ROOT, 'fixtures', f'xn-fuzz{rnd}')
    shutil.rmtree(fx, ignore_errors=True)
    wd = os.path.join(fx, '.github', 'workflows')
    os.makedirs(wd)
    open(os.path.join(fx, '.gitattributes'), 'w', newline='\n').write('* -text\n')
    open(os.path.join(fx, 'README.md'), 'w', newline='\n').write('xn shell fuzz fixture\n')
    json.dump({'ignore_markers': [r'_(psver|pyver|bashver)$']}, open(os.path.join(fx, 'difftest.json'), 'w'))

    # A: probe every shell (script file + environment)
    a = [step(f'P{sid}', sh, probe(fam, f'P{sid}'), o) for sid, sh, fam, o in SHELLS]

    # Unicode and CR cases
    u = []
    u.append(step('Umk', 'python', f'import os\nos.makedirs("xn_u", exist_ok=True)\nopen(os.path.join("xn_u", "{UNI}.txt"), "w").close()\nos.makedirs("xn dir {UNI}", exist_ok=True)\n', 'A'))
    u.append(step('Uls', 'bash', 'echo "DIFF::Uls=$(ls xn_u | od -An -tx1 | tr -d \' \\n\')"', 'A'))
    u.append(step('Ups', 'pwsh', 'Write-Output ("DIFF::Ups=" + (([Text.Encoding]::UTF8.GetBytes(([IO.Directory]::GetFiles("xn_u") | Split-Path -Leaf)) | ForEach-Object { $_.ToString("x2") }) -join ""))', 'A'))
    u.append(step('Upy', 'python', 'import os\nprint("DIFF::Upy=" + os.listdir("xn_u")[0].encode("utf-8").hex())', 'A'))
    u.append(step('Und', 'node {0}', 'console.log("DIFF::Und=" + Buffer.from(require("fs").readdirSync("xn_u")[0]).toString("hex"))', 'W'))
    u.append(step('Upl', 'perl {0}', 'opendir(my $d, "xn_u"); my @f = grep { !/^\\./ } readdir($d); print "DIFF::Upl=" . unpack("H*", $f[0]) . "\\n";', 'L'))
    # literal non-ASCII in the script
    u.append(step('Lbash', 'bash', f'x=\'{UNI}\'; echo "DIFF::Lbash=$(printf %s "$x" | od -An -tx1 | tr -d \' \\n\')"', 'A'))
    u.append(step('Lsh', 'sh', f'x=\'{UNI}\'; echo "DIFF::Lsh=$(printf %s "$x" | od -An -tx1 | tr -d \' \\n\')"', 'A'))
    u.append(step('Lpwsh', 'pwsh', f'$x = \'{UNI}\'; Write-Output ("DIFF::Lpwsh=" + (([Text.Encoding]::UTF8.GetBytes($x) | ForEach-Object {{ $_.ToString("x2") }}) -join ""))', 'A'))
    u.append(step('Lps', 'powershell', f'$x = \'{UNI}\'; Write-Output ("DIFF::Lps=" + (([Text.Encoding]::UTF8.GetBytes($x) | ForEach-Object {{ $_.ToString("x2") }}) -join ""))', 'W'))
    u.append(step('Lpy', 'python', f'x = "{UNI}"\nprint("DIFF::Lpy=" + x.encode("utf-8").hex())', 'A'))
    u.append(step('Lnd', 'node {0}', f'console.log("DIFF::Lnd=" + Buffer.from("{UNI}").toString("hex"))', 'W'))
    u.append(step('Lpl', 'perl {0}', f'my $x = "{UNI}"; print "DIFF::Lpl=" . unpack("H*", $x) . "\\n";', 'A'))
    u.append(step('Lcmd', 'cmd', f'set "x={UNI}"\npython -c "import os; print(\'DIFF::Lcmd=\' + os.environ[\'x\'].encode(\'utf-8\').hex())"', 'W'))
    # non-ASCII value through env:
    for sid, sh, code, o in [
            ('Ebash', 'bash', 'echo "DIFF::Ebash=$(printf %s "$XNV" | od -An -tx1 | tr -d \' \\n\')"', 'A'),
            ('Epwsh', 'pwsh', 'Write-Output ("DIFF::Epwsh=" + (([Text.Encoding]::UTF8.GetBytes($env:XNV) | ForEach-Object { $_.ToString("x2") }) -join ""))', 'A'),
            ('Eps', 'powershell', 'Write-Output ("DIFF::Eps=" + (([Text.Encoding]::UTF8.GetBytes($env:XNV) | ForEach-Object { $_.ToString("x2") }) -join ""))', 'W'),
            ('Epy', 'python', 'import os\nprint("DIFF::Epy=" + os.environ["XNV"].encode("utf-8", "surrogateescape").hex())', 'A'),
            ('End', 'node {0}', 'console.log("DIFF::End=" + Buffer.from(process.env.XNV).toString("hex"))', 'W'),
            ('Epl', 'perl {0}', 'print "DIFF::Epl=" . unpack("H*", $ENV{XNV}) . "\\n";', 'L')]:
        u.append(step(sid, sh, code, o, {'env': {'XNV': UNI}}))
    # working-directory with a space and non-ASCII
    for sid, sh, code, o in [
            ('Wbash', 'bash', 'echo "DIFF::Wbash=$(basename "$PWD" | od -An -tx1 | tr -d \' \\n\')"', 'A'),
            ('Wpwsh', 'pwsh', 'Write-Output ("DIFF::Wpwsh=" + (([Text.Encoding]::UTF8.GetBytes((Split-Path -Leaf (Get-Location).Path)) | ForEach-Object { $_.ToString("x2") }) -join ""))', 'A'),
            ('Wpy', 'python', 'import os\nprint("DIFF::Wpy=" + os.path.basename(os.getcwd()).encode("utf-8").hex())', 'A'),
            ('Wcmd', 'cmd', 'if exist "..\\xn_u" (echo DIFF::Wcmd=y) else (echo DIFF::Wcmd=n)', 'W'),
            ('Wnd', 'node {0}', 'console.log("DIFF::Wnd=" + Buffer.from(require("path").basename(process.cwd())).toString("hex"))', 'W')]:
        u.append(step(sid, sh, code, o, {'working-directory': f'xn dir {UNI}'}))
    # CR in the script text (escaped \r in a double-quoted scalar), no final newline, final CRLF
    for sid, sh, code, o in [
            ('Cbash', 'bash', 'x=abc\r\necho "DIFF::Cbash=$(printf %s "$x" | od -An -tx1 | tr -d \' \\n\')"', 'A'),
            ('Csh', 'sh', 'x=abc\r\necho "DIFF::Csh=$(printf %s "$x" | od -An -tx1 | tr -d \' \\n\')"', 'A'),
            ('Cdl', None, 'x=abc\r\necho "DIFF::Cdl=$(printf %s "$x" | od -An -tx1 | tr -d \' \\n\')"', 'L'),
            ('CbT', 'bash {0}', 'x=abc\r\necho "DIFF::CbT=$(printf %s "$x" | od -An -tx1 | tr -d \' \\n\')"', 'A'),
            ('Cpwsh', 'pwsh', '$x = @"\r\nabc\r\n"@\r\nWrite-Output ("DIFF::Cpwsh=" + (([Text.Encoding]::UTF8.GetBytes($x) | ForEach-Object { $_.ToString("x2") }) -join ""))', 'A'),
            ('Cpy', 'python', 'x = """abc\r\n"""\r\nprint("DIFF::Cpy=" + x.encode().hex())', 'A'),
            ('Cpl', 'perl {0}', 'my $x = "abc\r\n";\r\nprint "DIFF::Cpl=" . unpack("H*", $x) . "\\n";', 'A'),
            ('Clone', 'bash', 'x=abc\recho "DIFF::Clone=$(printf %s "$x" | od -An -tx1 | tr -d \' \\n\')"', 'L'),
            ('Clp', 'python', 'x = "a"\rprint("DIFF::Clp=" + x.encode().hex())', 'A'),
            ('Ctrail', 'bash', 'echo "DIFF::Ctrail=$(tail -c 3 "$0" | od -An -tx1 | tr -d \' \\n\')"\n\n\n', 'L'),
            ('Cnone', 'bash', 'echo "DIFF::Cnone=$(tail -c 3 "$0" | od -An -tx1 | tr -d \' \\n\')"', 'L'),
            ('Cpwshend', 'pwsh', '# last line comment without newline `', 'A'),
            ('Cpwshhere', 'pwsh', '$h = @"\nx\n', 'A')]:
        u.append(step(sid, sh, code, o))
    # long scripts (~40 KiB)
    u.append(step('Bbash', 'bash', '\n'.join(f': line {i} ' + 'x' * 20 for i in range(1300)) + '\necho "DIFF::Bbash=$LINENO"', 'A'))
    u.append(step('Bpwsh', 'pwsh', '\n'.join(f'# line {i} ' + 'x' * 20 for i in range(1300)) + '\nWrite-Output "DIFF::Bpwsh=$($MyInvocation.ScriptLineNumber)"', 'A'))
    u.append(step('Bpy', 'python', '\n'.join(f'# line {i} ' + 'x' * 20 for i in range(1300)) + '\nimport inspect\nprint("DIFF::Bpy=%d" % inspect.currentframe().f_lineno)', 'A'))
    u.append(step('Bcmd', 'cmd', '\n'.join(f'rem line {i} ' + 'x' * 20 for i in range(1300)) + '\necho DIFF::Bcmd=done', 'W'))
    u.append(step('Bline', 'bash', 'x=' + 'y' * 40000 + '\necho "DIFF::Bline=${#x}"', 'A'))
    u.append(step('Bcline', 'cmd', 'set x=' + 'y' * 9000 + '\necho DIFF::Bcline=%ERRORLEVEL%', 'W'))

    # B: exit codes and failure semantics
    b = []
    for sid, sh, fam, o in [s for s in SHELLS if s[0] in ('dl', 'dw', 'bash', 'sh', 'bT', 'pwsh', 'pF', 'pAmp', 'ps', 'psF',
                                                           'cmd', 'cC', 'py', 'node', 'perl')]:
        for n in (0, 2, 255):
            b.append(step(f'X{sid}{n}', sh, op(fam, 'exit', f'X{sid}{n}', 0, n), o))
    sem = []  # (shell-id, ops)
    for sid, sh, fam, o in SHELLS:
        for ops in (['false', 'mark', 'ok'], ['pipe', 'mark'], ['git', 'mark', 'ok'], ['nf', 'mark'],
                    ['setu', 'unset', 'mark'], ['sub', 'mark', 'ok']):
            sem.append((sid, sh, fam, o, ops))
    rng.shuffle(sem)
    for k, (sid, sh, fam, o, ops) in enumerate(sem[:90]):
        cid = f'S{k:02d}{sid}'
        b.append(step(cid, sh, '\n'.join(op(fam, x, cid, i) for i, x in enumerate(ops)), o))
    kinds = ['ok', 'false', 'pipe', 'exit', 'unset', 'nf', 'mark', 'git', 'sub', 'ret', 'setu']
    for k in range(50):
        sid, sh, fam, o = rng.choice(SHELLS)
        cid = f'R{k:02d}{sid}'
        ops = [rng.choice(kinds) for _ in range(rng.randint(1, 4))] + ['mark']
        nl = rng.choice(['\n', '\r\n', '\n\n']) if rnd == 1 else rng.choice(['\n', '\n\n'])  # round 2+: LF only (finding 1)
        tail = rng.choice(['', '\n', ' \n'])
        b.append(step(cid, sh, nl.join(op(fam, x, cid, i, rng.choice([0, 1, 3, 7, 126, 128])) for i, x in enumerate(ops)) + tail, o))

    # C: defaults.run.shell levels
    c = [step('Dnone', None, 'false | true\necho "DIFF::Dnone=$-"', 'A'),
         step('Dsh', 'sh', 'echo "DIFF::Dsh=$-"', 'A'),
         step('Dpy', 'python', 'print("DIFF::Dpy=py")', 'A')]
    d = [step('Fnone', None, 'import sys\nprint("DIFF::Fnone=" + sys.argv[0][-3:])', 'A'),
         step('Fbash', 'bash', 'echo "DIFF::Fbash=$-"', 'A')]

    open(os.path.join(wd, 'probe.yml'), 'w', encoding='utf-8', newline='\n').write(workflow('probe', a))
    open(os.path.join(wd, 'text.yml'), 'w', encoding='utf-8', newline='\n').write(workflow('text', u))
    xs = [s for s in b if s['id'].startswith('X')]
    ss = [s for s in b if s['id'].startswith('S')]
    rs = [s for s in b if s['id'].startswith('R')]
    open(os.path.join(wd, 'xcode.yml'), 'w', encoding='utf-8', newline='\n').write(workflow('xcode', xs))
    open(os.path.join(wd, 'sem.yml'), 'w', encoding='utf-8', newline='\n').write(workflow('sem', ss))
    open(os.path.join(wd, 'rand.yml'), 'w', encoding='utf-8', newline='\n').write(workflow('rand', rs))
    open(os.path.join(wd, 'jobdef.yml'), 'w', encoding='utf-8', newline='\n').write(workflow('jobdef', c, jobdefaults='bash'))
    open(os.path.join(wd, 'wfdef.yml'), 'w', encoding='utf-8', newline='\n').write(workflow('wfdef', d, defaults='python'))
    # CRLF workflow file with block scalars
    crlf = f'''name: crlf
on: push
jobs:
  c:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - id: Kbash
        continue-on-error: true
        shell: bash
        run: |
          x="line1
          line2"
          echo "DIFF::Kbash=$(printf %s "$x" | od -An -tx1 | tr -d ' \\n')"
          echo "DIFF::Kbash_crs=$(tr -cd '\\r' < "$0" | wc -c | tr -d ' ')"
      - id: Kpwsh
        continue-on-error: true
        shell: pwsh
        run: |
          $x = "line1
          line2"
          Write-Output ("DIFF::Kpwsh=" + (([Text.Encoding]::UTF8.GetBytes($x) | ForEach-Object {{ $_.ToString("x2") }}) -join ""))
      - id: Kpy
        continue-on-error: true
        shell: python
        run: >
          print("DIFF::Kpy=" +
          "folded")
      - id: Kq
        continue-on-error: true
        shell: bash
        run: "echo \\"DIFF::Kq=$(printf %s 'a
          b' | od -An -tx1 | tr -d ' \\\\n')\\""
      - id: Kcmd
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: cmd
        run: |
          set X=1
          echo DIFF::Kcmd=%X%
      - name: report
        if: always()
        shell: bash
        run: |
          echo "DIFF::o_Kbash=${{{{ steps.Kbash.outcome }}}}"
          echo "DIFF::o_Kpwsh=${{{{ steps.Kpwsh.outcome }}}}"
          echo "DIFF::o_Kpy=${{{{ steps.Kpy.outcome }}}}"
          echo "DIFF::o_Kq=${{{{ steps.Kq.outcome }}}}"
          echo "DIFF::o_Kcmd=${{{{ steps.Kcmd.outcome }}}}"
'''
    open(os.path.join(wd, 'crlf.yml'), 'w', encoding='utf-8', newline='\r\n').write(crlf)
    print('wrote', fx, len(a), len(u), len(b), len(c), len(d))

    # load-risky templates: one file per case, one OS per fixture
    risky = [('t0', '{0}'), ('t0a', '{0} arg1'), ('tq', '"bash" {0}'), ('ttab', 'bash\t{0}'),
             ('tcs', '%ComSpec% /D /E:ON /V:OFF /S /C "CALL "{0}""'), ('tpad', 'bash {0,60}'),
             ('tfmt', 'bash {0:x}'), ('tbr', 'bash -c "echo {{0}}; . {0}"'), ('tsp2', 'bash {0}  '),
             ('tnl', 'bash\n{0}'), ('ttrail', 'bash -e {0} '), ('tbs', 'bash -e \\{0}'),
             ('tenv', 'env XN=1 bash {0}'), ('tpy', 'python -c "import sys; exec(open(sys.argv[1]).read())" {0}')]
    for osn, label in (('w', 'windows-latest'), ('l', 'ubuntu-latest')):
        tx = os.path.join(ROOT, 'fixtures', f'xn-tpl{osn}{rnd}')
        shutil.rmtree(tx, ignore_errors=True)
        twd = os.path.join(tx, '.github', 'workflows')
        os.makedirs(twd)
        open(os.path.join(tx, 'README.md'), 'w', newline='\n').write('xn risky templates\n')
        for tid, sh in risky:
            if osn == 'l' and tid == 'tbs':
                continue
            body = (f'echo "DIFF::{tid}_ran=yes"\necho "DIFF::{tid}_a=$#:${{1-}}"\n'
                    if tid != 'tpy' else f'print("DIFF::{tid}_ran=yes")\n')
            if tid == 'tcs':
                body = f'echo DIFF::{tid}_ran=yes\n'
            y = (f'name: {tid}\non: push\njobs:\n  {tid}:\n    runs-on: {label}\n    steps:\n'
                 f'      - id: s\n        continue-on-error: true\n        shell: {json.dumps(sh)}\n'
                 f'        run: {json.dumps(body)}\n'
                 f'      - if: always()\n        shell: bash\n        run: echo "DIFF::o_{tid}=${{{{ steps.s.outcome }}}}"\n')
            open(os.path.join(twd, f'{tid}.yml'), 'w', encoding='utf-8', newline='\n').write(y)
    print('wrote risky', len(risky))


PROC = [  # id, shell, os, script: process-level behavior (exit paths, stdio, exec, traps)
    ('trap', 'bash', 'A', 'trap \'echo "DIFF::trap_t=$?"; exit 5\' EXIT\ntrue'),
    ('trapE', 'bash', 'A', 'trap \'echo "DIFF::trapE_t=$?"\' EXIT\nfalse\necho no'),
    ('execpy', 'bash', 'A', 'exec python -c "import sys; sys.exit(3)"'),
    ('closeout', 'bash', 'A', 'echo "DIFF::closeout_a=1"\nexec 1>&- 2>&-\nsleep 2\nexit 0'),
    ('closeout4', 'bash', 'A', 'exec >/dev/null 2>&1\nexit 4'),
    ('notlast', 'bash', 'A', 'false && true'),
    ('bang', 'bash', 'A', '! true\necho "DIFF::bang_r=$?"'),
    ('x1000', 'bash', 'A', 'exit 1000'),
    ('catin', 'bash', 'A', 'echo "DIFF::catin=$(cat | wc -c | tr -d \' \')"'),
    ('readt', 'bash', 'A', 'if read -r -t 2 x; then echo "DIFF::readt=line"; else echo "DIFF::readt=$?"; fi'),
    ('shcat', 'sh', 'A', 'echo "DIFF::shcat=$(cat | wc -c | tr -d \' \')"'),
    ('pycat', 'python', 'A', 'import sys\nprint("DIFF::pycat=%d" % len(sys.stdin.read()))'),
    ('pwcat', 'pwsh', 'A', '$t = [Console]::In.ReadToEnd()\nWrite-Output "DIFF::pwcat=$($t.Length)"'),
    ('pwinput', 'pwsh', 'A', '$t = @($input).Count\nWrite-Output "DIFF::pwinput=$t"'),
    ('cmdset', 'cmd', 'W', 'set /p X=prompt\necho DIFF::cmdset=%ERRORLEVEL%[%X%]'),
    ('pwnat', 'pwsh', 'A', '$PSNativeCommandUseErrorActionPreference = $true\ngit rev-parse -q --verify nosuchref_xn\nWrite-Output "DIFF::pwnat=after"'),
    ('pwcont', 'pwsh', 'A', '$ErrorActionPreference = "Continue"\nWrite-Error boom\nWrite-Output "DIFF::pwcont=after"'),
    ('pwexit', 'pwsh', 'A', 'Write-Output "DIFF::pwexit=1"\n[Environment]::Exit(7)'),
    ('psexit', 'powershell', 'W', 'Write-Output "DIFF::psexit=1"\n[Environment]::Exit(7)'),
    ('pwshould', 'pwsh', 'A', '$host.SetShouldExit(9)\nWrite-Output "DIFF::pwshould=after"'),
    ('psshould', 'powershell', 'W', '$host.SetShouldExit(9)\nWrite-Output "DIFF::psshould=after"'),
    ('pwfin', 'pwsh', 'A', 'try { exit 3 } finally { Write-Output "DIFF::pwfin=fin" }'),
    ('pwlec', 'pwsh', 'A', 'git rev-parse -q --verify nosuchref_xn\n$global:LASTEXITCODE = 0'),
    ('pwlec4', 'pwsh', 'A', '$global:LASTEXITCODE = 4'),
    ('pwrm', 'pwsh', 'A', 'git rev-parse -q --verify nosuchref_xn\nRemove-Variable LASTEXITCODE -Scope Global'),
    ('pwret', 'pwsh', 'A', 'return 5'),
    ('pwclose', 'pwsh', 'A', 'Write-Output "DIFF::pwclose=1"\n[Console]::Out.Close()\nexit 0'),
    ('pwtrap', 'pwsh', 'A', 'trap { Write-Output "DIFF::pwtrap=trapped"; continue }\nthrow "x"\nWrite-Output "DIFF::pwtrap_after=1"'),
    ('pwstderr', 'pwsh', 'A', '[Console]::Error.WriteLine("to stderr")\nWrite-Output "DIFF::pwstderr=1"'),
    ('pswe', 'powershell', 'W', 'Write-Error boom -ErrorAction Continue\nWrite-Output "DIFF::pswe=after"'),
    ('cmdcolor', 'cmd', 'W', 'color 00'),
    ('cmdcall', 'cmd', 'W', 'nosuchcmd_xn 2>nul\n(call)'),
    ('cmdcallf', 'cmd', 'W', '(call )\n(call)'),
    ('cmdexit', 'cmd', 'W', 'nosuchcmd_xn 2>nul\nexit'),
    ('cmdgoto', 'cmd', 'W', 'call :f\necho DIFF::cmdgoto=%ERRORLEVEL%\ngoto :eof\n:f\nexit /b 6'),
    ('pyexit', 'python', 'A', 'import os, sys\nsys.stdout.flush()\nos._exit(3)'),
    ('pyNone', 'python', 'A', 'import sys\nsys.exit(None)'),
    ('pyTrue', 'python', 'A', 'import sys\nsys.exit(True)'),
    ('pyFloat', 'python', 'A', 'import sys\nsys.exit(3.5)'),
    ('pyclose', 'python', 'A', 'import sys\nprint("DIFF::pyclose=1", flush=True)\nsys.stdout.close()'),
    ('pyerrw', 'python', 'A', 'import sys\nsys.stderr.write("DIFF::pyerrw=1\\n")'),
    ('nodeTimer', 'node {0}', 'W', 'setTimeout(() => { console.log("DIFF::nodeTimer=late"); process.exitCode = 2 }, 1000)'),
    ('perlDie', 'perl {0}', 'A', '$! = 0; $? = 0; die "x\\n";'),
]


def gen_proc(rnd):
    fx = os.path.join(ROOT, 'fixtures', f'xn-proc{rnd}')
    shutil.rmtree(fx, ignore_errors=True)
    wd = os.path.join(fx, '.github', 'workflows')
    os.makedirs(wd)
    open(os.path.join(fx, 'README.md'), 'w', newline='\n').write('xn process-level shell cases\n')
    steps = [step(cid, sh, run, o) for cid, sh, o, run in PROC]
    y = workflow('proc', steps)
    y = y.replace('    steps:\n', '    steps:\n      - uses: actions/checkout@v4\n', 1)
    open(os.path.join(wd, 'proc.yml'), 'w', encoding='utf-8', newline='\n').write(y)
    print('wrote', fx, len(steps))


if __name__ == '__main__':
    if sys.argv[1] == 'proc':
        gen_proc(int(sys.argv[2]))
    else:
        gen(int(sys.argv[1]))
