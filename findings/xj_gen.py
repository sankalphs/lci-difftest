"""XJ: differential fuzz of workflow commands and file commands other than GITHUB_ENV/GITHUB_PATH.

  python findings/xj_gen.py <round>     write fixtures/xj-fuzz<round>

Workflows (each a matrix over ubuntu-latest + windows-latest):
  out.yml     GITHUB_OUTPUT bytes (one python step per case, continue-on-error), then a reader.
  cmd.yml     ::set-output / stop-commands / command parsing (stdout bytes per case), then a reader.
  mask.yml    ::add-mask:: cases; DIFF lines that GitHub and lci mask in the log.
  annot.yml   annotation commands (compare with findings/o_annot_cmp.py).
  state.yml   node action pre/main/post save-state + GITHUB_STATE; composite outputs mapping.
  jobout.yml  job outputs from missing/failed/skipped steps; a dependent job reads them.
  late.yml    commands printed by a child after the step's process exits.
Reader: XJT_<id> = toJSON(...) (parsed, keys sorted, ASCII), XJS_<id> = string (json.dumps), XJR_<id> raw.
"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OSES = ['ubuntu-latest', 'windows-latest']

READER = r'''import os, json
for k in sorted(os.environ):
    v = os.environ[k]
    if k.startswith('XJT_'):
        try:
            d = json.loads(v)
            v = json.dumps(d, sort_keys=True, ensure_ascii=True) if isinstance(d, dict) else json.dumps(d, ensure_ascii=True)
        except Exception as e:
            v = 'BADJSON ' + json.dumps(v, ensure_ascii=True)
    elif k.startswith('XJS_'):
        v = json.dumps(v, ensure_ascii=True)
    elif not k.startswith('XJR_'):
        continue
    print('DIFF::%s=%s' % (k[4:], v), flush=True)
'''


def ind(text, n):
    return '\n'.join((' ' * n + l) if l else '' for l in text.split('\n'))


def pystep(sid, code, coe=True, name=None, extra=None):
    out = []
    out.append(f'      - name: {name or sid}')
    if sid:
        out.append(f'        id: {sid}')
    if coe:
        out.append('        continue-on-error: true')
    for e in extra or []:
        out.append('        ' + e)
    out.append('        shell: python')
    out.append('        run: |')
    out.append(ind(code.rstrip('\n'), 10))
    return '\n'.join(out)


def reader(env, name='read', cond='always()'):
    out = [f'      - name: {name}', f'        if: {cond}', '        shell: python', '        env:']
    for k, v in env.items():
        out.append(f'          {k}: {json.dumps(v, ensure_ascii=False)}')
    out.append('        run: |')
    out.append(ind(READER.rstrip('\n'), 10))
    return '\n'.join(out)


def workflow(name, jobs):
    head = f'name: {name}\non: push\njobs:\n'
    return head + '\n'.join(jobs) + '\n'


def job(jid, steps, extra=''):
    lines = [f'  {jid}:', '    strategy:', '      fail-fast: false', '      matrix:',
             f'        os: [{", ".join(OSES)}]', '    runs-on: ${{ matrix.os }}']
    if extra:
        lines.append(extra.rstrip('\n'))
    lines.append('    steps:')
    return '\n'.join(lines) + '\n' + '\n'.join(steps)


def wout(b):
    return "import os\nopen(os.environ['GITHUB_OUTPUT'], 'ab').write(%r)\n" % (b,)


def wstdout(b, err=False):
    s = 'stderr' if err else 'stdout'
    return "import sys\nsys.%s.buffer.write(%r)\nsys.%s.buffer.flush()\n" % (s, b, s)


U = lambda s: s.encode('utf-8')

# ---------------------------------------------------------------- GITHUB_OUTPUT
OUT = [
    # (bytes, [names to read by name])
    (b'a=1\n', ['a', 'A']),
    (b'a=\n', ['a']),
    (b'a==b\n', ['a']),
    (b'a=b=c\n', ['a']),
    (b'=v\n', []),
    (b'zz=0\n=v\nyy=1\n', []),
    (b' a=1\n', [' a', 'a']),
    (b'a =1\n', ['a ', 'a']),
    (b'A=1\na=2\n', ['a', 'A']),
    (b'a=1\nA=2\n', ['a', 'A']),
    (b'a=1\na=2\n', ['a']),
    (b'a-b=1\n', ['a-b']),
    (b'a.b=1\n', ['a.b']),
    (b'a b=1\n', ['a b']),
    (U('é=1\n'), ['é', 'É']),
    (U('日本=1\n'), ['日本']),
    (U('ß=1\nẞ=2\n'), ['ß', 'ẞ']),
    (U('k=1\nK=2\n'), ['k', 'K', 'K']),
    (U('i=1\nı=2\n'), ['i', 'I', 'ı']),
    (U('i=1\nİ=2\n'), ['i', 'I', 'İ']),
    (U('s=1\nſ=2\n'), ['s', 'S', 'ſ']),
    (U('σ=1\nς=2\n'), ['σ', 'Σ', 'ς']),
    (U('µ=1\nμ=2\n'), ['µ', 'Μ', 'μ']),
    (U('ǅ=1\nǄ=2\n'), ['Ǆ', 'ǅ', 'ǆ']),
    (U('å=1\nÅ=2\n'), ['å', 'Å', 'Å']),
    (U('\U00010428=1\n\U00010400=2\n'), ['\U00010428', '\U00010400']),
    (b'a<<EOF\nx\nEOF\n', ['a']),
    (b'a<<EOF\nx\ny\nEOF\n', ['a']),
    (b'a<<EOF\nEOF\n', ['a']),
    (b'a<<EOF\n\nEOF\n', ['a']),
    (b'a<<EOF\n\n\nEOF\n', ['a']),
    (b'a<<EOF\r\nx\r\nEOF\r\n', ['a']),
    (b'a<<EOF\nx\r\ny\nEOF\n', ['a']),
    (b'a=1\r\n', ['a']),
    (b'a=1\r\r\n', ['a']),
    (b'a=1\rb=2\n', ['a', 'b']),
    (b'a<<EOF\nx\nEOF', ['a']),
    (b'b=0\na<<EOF\nx\n', ['a', 'b']),
    (b'b=0\na<<EOF\nx', ['a', 'b']),
    (b'a<<EOF\nx\nEOF \n', ['a']),
    (b'a<<EOF \nx\nEOF \n', ['a']),
    (b'a<<EOF\nEOFx\nEOF\n', ['a']),
    (b'a<<EOF\nx\nEOF\nb=2\n', ['a', 'b']),
    (b'a<<=\nx\n=\n', ['a']),
    (b'a=b<<c\n', ['a']),
    (b'a<<b=c\nv\nb=c\n', ['a']),
    (b'<<EOF\nx\nEOF\n', []),
    (b'a<<\nx\n', ['a']),
    (b'a\n', ['a']),
    (b'   \n', []),
    (b'\t\n', []),
    (b'a=1\n\nb=2\n', ['a', 'b']),
    (b'\xef\xbb\xbfa=1\n', ['a']),
    (b'a=1\n\xef\xbb\xbfb=2\n', ['b']),
    (b'a=x%0Ay%25\n', ['a']),
    (b'a<<EOF\n  x  \nEOF\n', ['a']),
    (b'a<<EOF<<F\nx\nEOF<<F\n', ['a']),
    (b'a<<EOF\nx\nEOF\na<<EOF\ny\nEOF\n', ['a']),
    (b'a<<EOF\nx\nEOF\r\n', ['a']),
    (b'a<<EOF\nb<<F\nF\nEOF\n', ['a', 'b']),
    (b'\r\na=1\n', ['a']),
    (b'\n\n\n', []),
    (b'', []),
    (b'a=1', ['a']),
    (U('a= x\u0085y\n'), ['a']),
    (U(' a=1\n'), [' a', 'a']),
    (b'a\tb=1\n', ['a\tb']),
    (b'$a=1\n', ['$a']),
    (b'a:b=1\n', ['a:b']),
    (b'1=1\n', ['1']),
    (b'_=1\n', ['_']),
    (b'a[0]=1\n', ['a[0]']),
    (b"a'b=1\n", []),
]


def gen_out():
    steps, env = [], {}
    for i, (b, names) in enumerate(OUT):
        sid = 'f%03d' % i
        steps.append(pystep(sid, wout(b)))
        env['XJT_F%03d' % i] = '${{ toJSON(steps.%s.outputs) }}' % sid
        env['XJR_F%03dOC' % i] = '${{ steps.%s.outcome }}' % sid
        for j, n in enumerate(names):
            env['XJS_F%03dN%d' % (i, j)] = "${{ steps.%s.outputs['%s'] }}" % (sid, n.replace("'", "''"))
    # big values (compare by expressions)
    bigs = [('g0', r"b'v=' + b'x' * (900 * 1024) + b'XJEND\n'"),
            ('g1', r"b'v=' + b'x' * (1024 * 1024 + 16) + b'XJEND\n'"),
            ('g2', r"b'v<<EOF\n' + (b'y' * 1023 + b'\n') * 1600 + b'XJEND\nEOF\n'"),
            ('g3', r"b'v=' + b'x' * (600 * 1024) + b'XJEND\nw=' + b'z' * (600 * 1024) + b'XJEND\n'")]
    for sid, e in bigs:
        steps.append(pystep(sid, "import os\nopen(os.environ['GITHUB_OUTPUT'], 'ab').write(%s)\n" % e))
        u = sid.upper()
        env['XJR_%sOC' % u] = '${{ steps.%s.outcome }}' % sid
        env['XJR_%sEND' % u] = "${{ endsWith(steps.%s.outputs.v, 'XJEND') }}" % sid
        env['XJR_%sW' % u] = "${{ endsWith(steps.%s.outputs.w, 'XJEND') }}" % sid
        env['XJR_%sLEN0' % u] = "${{ steps.%s.outputs.v == '' }}" % sid
    # set by ::set-output and by the file in one step: which wins
    steps.append(pystep('both', "import os, sys\nprint('::set-output name=a::cmd', flush=True)\n"
                        "open(os.environ['GITHUB_OUTPUT'], 'a').write('a=file\\nb=file\\n')\nprint('::set-output name=B::cmd', flush=True)\n"))
    env['XJT_BOTH'] = '${{ toJSON(steps.both.outputs) }}'
    # a step that writes outputs and then fails
    steps.append(pystep('fail', "import os, sys\nopen(os.environ['GITHUB_OUTPUT'], 'a').write('a=1\\n')\nprint('::set-output name=c::2', flush=True)\nsys.exit(3)\n"))
    env['XJT_FAIL'] = '${{ toJSON(steps.fail.outputs) }}'
    env['XJR_FAILOC'] = '${{ steps.fail.outcome }}/${{ steps.fail.conclusion }}'
    # skipped step
    steps.append(pystep('skp', wout(b'a=1\n'), extra=['if: false']))
    env['XJT_SKP'] = '${{ toJSON(steps.skp.outputs) }}'
    env['XJS_SKPA'] = '${{ steps.skp.outputs.a }}'
    env['XJT_NOSTEP'] = '${{ toJSON(steps.nostep.outputs) }}'
    env['XJS_NOSTEP'] = '${{ steps.nostep.outputs.a }}'
    # GITHUB_OUTPUT removed / replaced by the step
    steps.append(pystep('rm', "import os\nopen(os.environ['GITHUB_OUTPUT'], 'a').write('a=1\\n')\nos.remove(os.environ['GITHUB_OUTPUT'])\n"))
    env['XJT_RM'] = '${{ toJSON(steps.rm.outputs) }}'
    env['XJR_RMOC'] = '${{ steps.rm.outcome }}'
    steps.append(pystep('dir', "import os\np=os.environ['GITHUB_OUTPUT']\nos.remove(p)\nos.mkdir(p)\n"))
    env['XJR_DIROC'] = '${{ steps.dir.outcome }}'
    # same file path in two steps? (path differs per step)
    steps.append(pystep('p1', "import os\nprint('DIFF::p1_exists=%s' % os.path.exists(os.environ['GITHUB_OUTPUT']))\n"
                        "print('DIFF::p1_size=%d' % os.path.getsize(os.environ['GITHUB_OUTPUT']))\n"
                        "print('DIFF::p1_summary_size=%d' % os.path.getsize(os.environ['GITHUB_STEP_SUMMARY']))\n"
                        "print('DIFF::p1_state_set=%s' % ('GITHUB_STATE' in os.environ))\n"))
    steps.append(reader(env))
    return workflow('xj-out', [job('outfile', steps)])


# ---------------------------------------------------------------- commands
CMD = [
    # (stdout bytes, names to read)
    (b'::set-output name=a::1\n', ['a']),
    (b'::set-output name=A::1\n::set-output name=a::2\n', ['a', 'A']),
    (b'::set-output name==x::v\n', ['x', '=x']),
    (b'::set-output name===x::v\n', ['x', '==x']),
    (b'::set-output name=a=b::v\n', ['a=b']),
    (b'::set-output name=,name=a::v\n', ['a']),
    (b'::set-output name=a,name=b::v\n', ['a', 'b']),
    (b'::set-output name=a,name=::v\n', ['a']),
    (b'::set-output  name=a::v\n', ['a']),
    (b'::set-output name= a::v\n', [' a', 'a']),
    (b'::set-output name=a ::v\n', ['a', 'a ']),
    (b'::set-output name=a%2Cb::v\n', ['a,b']),
    (b'::set-output name=a%3Ab::v\n', ['a:b']),
    (b'::set-output name=a%0Ab::v\n', []),
    (b'::set-output name=a%25b::v\n', ['a%b']),
    (b'::set-output name=a::x::y\n', ['a']),
    (b'::set-output name=a::\n', ['a']),
    (b'::set-output name=a\n', ['a']),
    (b'::SET-OUTPUT name=a::v\n', ['a']),
    (U('::ſet-output name=a::v\n'), ['a']),
    (U('::set-output name=a::v\n'), ['a']),
    (b'::set-output nAme=a::v\n', ['a']),
    (U('::set-output nɑme=a::v\n'), ['a']),
    (b'  ::set-output name=a::v\n', ['a']),
    (b'\t::set-output name=a::v\n', ['a']),
    (U(' ::set-output name=a::v\n'), ['a']),
    (U('　::set-output name=a::v\n'), ['a']),
    (U(' ::set-output name=a::v\n'), ['a']),
    (U('\u0085::set-output name=a::v\n'), ['a']),
    (U('​::set-output name=a::v\n'), ['a']),
    (U('﻿::set-output name=a::v\n'), ['a']),
    (U('᠎::set-output name=a::v\n'), ['a']),
    (b'\x1c::set-output name=a::v\n', ['a']),
    (b'\x0b::set-output name=a::v\n', ['a']),
    (b'::set-output name=a::v\r\n', ['a']),
    (b'::set-output name=a::x\ry\n', ['a']),
    (b'progress 10%\r::set-output name=a::v\n', ['a']),
    (b'::set-output name=a::x\r\r\n', ['a']),
    (b'::set-output name=a::x%0Dy\n', ['a']),
    (b'::set-output name=a::x%0Ay\n', ['a']),
    (b'::set-output name=a::x%0ay\n', ['a']),
    (b'::set-output name=a::%250A\n', ['a']),
    (b'::set-output name=a::%%0A0A\n', ['a']),
    (b'::set-output\tname=a::v\n', ['a']),
    (b'::set-output name=a,::v\n', ['a']),
    (b'::set-output ,,name=a,,::v\n', ['a']),
    (b'::set-output name=a=::v\n', ['a=']),
    (b'::set-output =a::v\n', ['a']),
    (b'##[set-output name=a]v\n', ['a']),
    (b'##[set-output name=a;name=b]v\n', ['a', 'b']),
    (b'xx ##[set-output name=a]v\n', ['a']),
    (b'::set-output name=a::1\n::set-output name=a::\n', ['a']),
    (b'::set-output name=a::v', ['a']),
    (b'::echo::on\n::set-output name=a::1\n::echo::off\n::set-output name=b::2\n', ['a', 'b']),
    (b'::echo::bogus\n::set-output name=a::1\n', ['a']),
    (b'::debug::x\n::group::g\n::group::h\n::set-output name=a::1\n::endgroup::\n::endgroup::\n::endgroup::\n', ['a']),
    (b'::save-state name=s::1\n::set-output name=a::1\n', ['a']),
    (b'::save-state::1\n::set-output name=a::1\n', ['a']),
    (b'::set-output::1\n::set-output name=a::1\n', ['a']),
]


STOP = [
    (b'::stop-commands::xjtok77\n::set-output name=a::1\n::xjtok77::\n::set-output name=b::2\n', ['a', 'b']),
    (b'::stop-commands::XjTok78\n::set-output name=a::1\n::xjtok78::\n::set-output name=b::2\n', ['a', 'b']),
    (U('::stop-commands::Ktok79\n::set-output name=a::1\n::ktok79::\n::set-output name=b::2\n::Ktok79::\n'), ['a', 'b']),
    (U('::stop-commands::ıtok80\n::set-output name=a::1\n::itok80::\n::set-output name=b::2\n::ıtok80::\n'), ['a', 'b']),
    (U('::stop-commands::ſtok81\n::set-output name=a::1\n::stok81::\n::set-output name=b::2\n::ſtok81::\n'), ['a', 'b']),
    (U('::stop-commands::ßtok82\n::set-output name=a::1\n::ẞtok82::\n::set-output name=b::2\n::ßtok82::\n'), ['a', 'b']),
    (b'::stop-commands::xj tok83\n::set-output name=a::1\n::xj tok83::\n::set-output name=b::2\n::xj::\n::set-output name=c::3\n', ['a', 'b', 'c']),
    (b'::stop-commands::xjtok84\n::xjtok84 a=1::\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::xjtok85\n  ::xjtok85::\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::xjtok86\n##[xjtok86]\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::xjtok87\n::XJTOK87::\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands name=x::xjtok88\n::xjtok88::\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::xjtok89\n::stop-commands::other89\n::xjtok89::\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::set-output\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::error\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::group\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::endgroup\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::add-matcher\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::Pause-Logging\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::save-state\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::set-env\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::warning\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::echo\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::issue\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::internal-set-repo-path\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::add-path\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::remove-matcher\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::debug\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::notice\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::set-secret\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::add-mask\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::  \n::set-output name=b::2\n', ['b']),
    (b'::stop-commands:: xjtok90\n::xjtok90::\n::set-output name=b::2\n', ['b']),
    (b'::stop-commands::xjtok91 \n::xjtok91::\n::set-output name=b::2\n', ['b']),
]


def gen_cmd():
    steps, env = [], {}
    for i, (b, names) in enumerate(CMD):
        sid = 'c%03d' % i
        steps.append(pystep(sid, wstdout(b'::set-output name=zz0::1\n' + b + (b'::set-output name=zz9::1\n' if b.endswith(b'\n') else b''))))
        env['XJT_C%03d' % i] = '${{ toJSON(steps.%s.outputs) }}' % sid
        env['XJR_C%03dOC' % i] = '${{ steps.%s.outcome }}' % sid
        for j, n in enumerate(names):
            env['XJS_C%03dN%d' % (i, j)] = "${{ steps.%s.outputs['%s'] }}" % (sid, n.replace("'", "''"))
    # stderr, split writes, child, background child (waited), very long
    steps.append(pystep('se', wstdout(b'::set-output name=a::err\n', err=True)))
    steps.append(pystep('sp', "import sys, time\nw = sys.stdout.buffer\nw.write(b'::set-out'); w.flush(); time.sleep(0.5)\n"
                        "w.write(b'put name=a::v'); w.flush(); time.sleep(0.5)\nw.write(b'al\\n'); w.flush()\n"
                        "w.write(b'::set-output name=b::1\\n::set-'); w.flush(); time.sleep(0.5)\nw.write(b'output name=c::2\\n'); w.flush()\n"))
    steps.append(pystep('ch', "import subprocess, sys\nsubprocess.run([sys.executable, '-c', \"import sys; sys.stdout.write('::set-output name=a::child\\\\n')\"], check=True)\n"
                        "subprocess.run([sys.executable, '-c', \"import sys; sys.stderr.write('::set-output name=b::childerr\\\\n')\"], check=True)\n"))
    steps.append(pystep('bg', "import subprocess, sys\np = subprocess.Popen([sys.executable, '-c', \"import time, sys; time.sleep(1); sys.stdout.write('::set-output name=a::bg\\\\n'); sys.stdout.flush()\"])\n"
                        "print('parent', flush=True)\np.wait()\n"))
    steps.append(pystep('bgsh', "echo start\n( sleep 1; echo '::set-output name=a::bgsh' ) &\nwait\n").replace('shell: python', 'shell: bash'))
    steps.append(pystep('lg0', "import sys\nsys.stdout.buffer.write(b'::set-output name=v::' + b'x' * (900 * 1024) + b'XJEND\\n')\n"))
    steps.append(pystep('lg1', "import sys\nsys.stdout.buffer.write(b'::set-output name=v::' + b'x' * (1024 * 1024 + 16) + b'XJEND\\n')\n"))
    steps.append(pystep('lg2', "import sys\nsys.stdout.buffer.write(b'::set-output name=v::' + b'x' * (3 * 1024 * 1024) + b'XJEND\\n')\n"))
    steps.append(pystep('lg3', "import sys\nsys.stdout.buffer.write(b'::set-output name=v::' + b'x' * (100 * 1024) + b'XJEND\\n::set-output name=w::after\\n')\n"))
    steps.append(pystep('lg4', "import sys\nsys.stdout.buffer.write(b'y' * (200 * 1024) + b'::set-output name=v::1\\n::set-output name=w::after\\n')\n"))
    for s in ('se', 'sp', 'ch', 'bg', 'bgsh', 'lg4'):
        env['XJT_%s' % s.upper()] = '${{ toJSON(steps.%s.outputs) }}' % s
    for s in ('lg0', 'lg1', 'lg2', 'lg3'):
        env['XJS_%sW' % s.upper()] = '${{ steps.%s.outputs.w }}' % s
        env['XJR_%sEND' % s.upper()] = "${{ endsWith(steps.%s.outputs.v, 'XJEND') }}" % s
        env['XJR_%sOC' % s.upper()] = '${{ steps.%s.outcome }}' % s
    steps.append(reader(env))
    return workflow('xj-cmd', [job('cmds', steps)])


def gen_stop():
    jobs = []
    for i, (b, _n) in enumerate(STOP):
        steps = [pystep('s1', wstdout(b'::set-output name=zz0::1\n' + b + b'::set-output name=zz9::1\n')),
                 pystep('s2', wstdout(b'::set-output name=n::2\n')),
                 reader({'XJT_S%02d' % i: '${{ toJSON(steps.s1.outputs) }}', 'XJR_S%02dOC' % i: '${{ steps.s1.outcome }}',
                         'XJT_S%02dNEXT' % i: '${{ toJSON(steps.s2.outputs) }}'})]
        jobs.append(job('stop%02d' % i, steps))
    # stop state across steps (resumed in a later step)
    steps = [pystep('t1', wstdout(b'::stop-commands::xjtok99\n')), pystep('t2', wstdout(b'::set-output name=a::1\n')),
             pystep('t3', wstdout(b'::xjtok99::\n::set-output name=b::2\n')),
             reader({'XJT_T2': '${{ toJSON(steps.t2.outputs) }}', 'XJT_T3': '${{ toJSON(steps.t3.outputs) }}'})]
    jobs.append(job('stopx', steps))
    return workflow('xj-stop', jobs)


# ---------------------------------------------------------------- masks
def gen_mask():
    lines = []
    M = [  # (mask command bytes, DIFF lines printed after)
        (b'::add-mask::xjAdj1\n', ['adj=xjAdj1xjAdj1', 'adj3=xjAdj1xjAdj1xjAdj1', 'sep=xjAdj1 xjAdj1', 'one=pre-xjAdj1-post']),
        (b'::add-mask::xjPa2\n::add-mask::xjQb2\n', ['touch=xjPa2xjQb2', 'touchr=xjQb2xjPa2', 'gap=xjPa2-xjQb2']),
        (b'::add-mask::abcxj3de\n::add-mask::xj3defgh\n', ['ovl=abcxj3defgh', 'sub=abcxj3de']),
        (b'::add-mask::xjL1line%0AxjL2line\n', ['ml1=xjL1line', 'ml2=xjL2line', 'mljoin=xjL1line+xjL2line']),
        (b'::add-mask::xjR1line%0D%0AxjR2line\n', ['crl1=xjR1line', 'crl2=xjR2line']),
        (b'::add-mask::a.b*c+(xj4)\n', ['re1=a.b*c+(xj4)', 're2=aXbbc+(xj4)', 're3=a.bbbc+xj4']),
        (b'::add-mask::xj5%25pct\n', ['pct1=xj5%pct', 'pct2=xj5%25pct']),
        (b'::add-mask x=1::xj6prop\n', ['prop=xj6prop']),
        (b'::add-mask::xj7val::tail\n', ['col1=xj7val::tail', 'col2=xj7val']),
        (U('::add-masK::xj8kelvin\n'), ['kel=xj8kelvin']),
        (U('::add-maſk::xj9longs\n'), ['longs=xj9longs']),
        (U('::ADD-MASK::xj10up\n'), ['up=xj10up']),
        (b'::add-mask::xj11\r\n', ['cr=xj11']),
        (b'::add-mask::xj12a\rxj12b\n', ['cra=xj12a', 'crb=xj12b']),
        (b'##[add-mask]xj13legacy\n', ['legacy=xj13legacy']),
        (b'##[add-mask]xj14%3Bsemi\n', ['legsemi1=xj14;semi', 'legsemi2=xj14%3Bsemi']),
        (b'::add-mask::xj15%3Acolon\n', ['dcol1=xj15:colon', 'dcol2=xj15%3Acolon']),
        (U('::add-mask::xj16é\n'), ['nfc=xj16é', 'nfd=xj16é', 'upper=XJ16É']),
        (b'::add-mask::XJ17CASE\n', ['lower=xj17case', 'same=XJ17CASE']),
        (b'::add-mask::xj18 \n', ['trail=xj18 x', 'notrail=xj18x']),
        (b'::add-mask:: xj19\n', ['lead=a xj19', 'nolead=axj19']),
        (b'::add-mask::"xj20q"\n', ['q1="xj20q"', 'q2=xj20q']),
        (b'::stop-commands::xjtok21mask\n::xjtok21mask::\n', ['tok=xjtok21mask']),
        (b'::stop-commands::xjtk22\n::xjtk22::\n', ['tok6=xjtk22']),
        (U('::stop-commands::\U0001f600\U0001f600\U0001f600x\n::\U0001f600\U0001f600\U0001f600x::\n'), ['tokemoji=\U0001f600\U0001f600\U0001f600x']),
        (b'::add-mask::xj23\n', ['split=xj' + '23']),
    ]
    steps = []
    for i, (b, outs) in enumerate(M):
        body = b + b''.join(U('DIFF::M%02d_%s\n' % (i, o)) for o in outs)
        steps.append(pystep('m%02d' % i, wstdout(body)))
    # split mask across writes after masking
    steps.append(pystep('msplit', "import sys, time\nw = sys.stdout.buffer\nw.write(b'::add-mask::xj30split\\n'); w.flush()\n"
                        "w.write(b'DIFF::MS_a=xj30'); w.flush(); time.sleep(0.5); w.write(b'split\\n'); w.flush()\n"))
    # mask from stderr, then stdout line
    steps.append(pystep('merr', "import sys\nsys.stderr.write('::add-mask::xj31err\\n'); sys.stderr.flush()\nprint('DIFF::ME_a=xj31err', flush=True)\n"))
    # masked value read back through outputs and expressions in a later step
    steps.append(pystep('mout', "import os\nprint('::add-mask::xj32out', flush=True)\nopen(os.environ['GITHUB_OUTPUT'],'a').write('v=xj32out\\nw=pre-xj32out-post\\n')\n"))
    steps.append('''      - name: mread
        shell: bash
        env:
          V: ${{ steps.mout.outputs.v }}
          W: ${{ steps.mout.outputs.w }}
        run: |
          echo "DIFF::MO_v=$V"
          echo "DIFF::MO_w=$W"
          echo "DIFF::MO_vlen=${#V}"
          echo "DIFF::MO_expr=${{ steps.mout.outputs.v }}"
          echo "DIFF::MO_fmt=${{ format('{0}{0}', steps.mout.outputs.v) }}"''')
    jobs = [job('masks', steps, extra='    outputs:\n      mo: ${{ steps.mout.outputs.v }}\n      mw: ${{ steps.mout.outputs.w }}\n      mn: plain')]
    jobs.append('''  mneed:
    needs: masks
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::MN_mo=${{ needs.masks.outputs.mo }}"
          echo "DIFF::MN_mw=${{ needs.masks.outputs.mw }}"
          echo "DIFF::MN_mn=${{ needs.masks.outputs.mn }}"
          echo "DIFF::MN_raw=xj32out"''')
    # short masks in their own job (they mask many later lines)
    short = [
        ('mshort', b'::add-mask::Q\n', ['s1=aQb', 's2=QQ', 's3=q']),
        ('mshort2', b'::add-mask::ZZ\n', ['s1=aZZb', 's2=ZZZ', 's3=ZZZZ', 's4=Z']),
        ('mblank', b'::add-mask::   \n::add-mask::\n', ['b1=a   b', 'b2=ab']),
    ]
    for jid, b, outs in short:
        body = b + b''.join(U('DIFF::%s_%s\n' % (jid.upper(), o)) for o in outs)
        jobs.append(job(jid, [pystep('s', wstdout(body))]))
    return workflow('xj-mask', jobs)


# ---------------------------------------------------------------- annotations
ANN = [
    b'::error title==T1::xj-a01',
    b'::warning file==src/a.txt,line=2::xj-a02',
    b'::notice line==3::xj-a03',
    U('::error fıle=src/a.txt,line=1::xj-a04'),
    U('::error tıtle=T5::xj-a05'),
    U('::notıce::xj-a06'),
    U('::NOTİCE::xj-a07'),
    U('::warnıng::xj-a08'),
    U('::Knotice::xj-a09'),
    b'::error file=src/a.txt,line=1,line=::xj-a10',
    b'::error file=src/a.txt,line= 2 ::xj-a11',
    b'::error file=src/a.txt,line=+2::xj-a12',
    b'::error file=src/a.txt,line=02::xj-a13',
    b'::error file=src/a.txt,line=99999999999::xj-a14',
    b'::error file=src/a.txt,line=2147483648::xj-a15',
    b'::error file=src/a.txt,line=2147483647::xj-a16',
    b'::error file=src/a.txt,line=1_0::xj-a17',
    b'::error file=src/a.txt,line=\xd9\xa3::xj-a18',
    b'::error file=src/a.txt,line=1,col= 3::xj-a19',
    b'::error file=src/a.txt,line=0::xj-a20',
    b'::notice file=src/a.txt,line=1\xc2\xa0::xj-a21',
    b'::error::xj-a22\rtail',
    b'::warning::xj-a23 %0D%0A x',
    b'::warning title=a\rb::xj-a24',
    b'::error file=./src/a.txt,line=1::xj-a25',
    b'::error file=src\\a.txt,line=1::xj-a26',
    b'::error file=src//a.txt,line=1::xj-a27',
    b'::error file=SRC/A.TXT,line=1::xj-a28',
    b'::error file=src/nope.txt,line=1::xj-a29',
    b'::error file=../outside.txt,line=1::xj-a30',
    b'::error file= src/a.txt,line=1::xj-a31',
    b'::error file=src/a.txt ,line=1::xj-a32',
    b'::notice title=,file=,line=::xj-a33',
    b'::notice title=%::xj-a34',
    b'::notice title=%2::xj-a35',
    b'::notice title=%2c%3a::xj-a36',
    b'::notice title=a%2C,b::xj-a37',
    b'::notice xtitle=x,title=y,TITLE=z::xj-a38',
    b'::notice   ::xj-a39',
    b'::notice ,::xj-a40',
    b'::notice =::xj-a41',
    b'::notice title::xj-a42',
    b'##[warning file=src/a.txt;line=2]xj-a43',
    b'##[warning title=a%3Bb;line=2]xj-a44',
    b'##[notice]xj-a45',
    b'##[notice title=x]xj-a46 ::notice::inner',
    b'::error file=src/a.txt,endLine=3::xj-a47',
    b'::error file=src/a.txt,col=3::xj-a48',
    b'::error file=src/a.txt,line=1,endLine=1,col=5,endColumn=2::xj-a49',
    b'::error file=src/a.txt,line=3,endLine=1::xj-a50',
    b'::error file=src/a.txt,line=1,endLine=2,col=1::xj-a51',
    b'::warning::' + b'L' * 70000 + b'xj-a52',
    b'::warning title=' + b'T' * 1000 + b'::xj-a53',
    b'::notice::xj-a54 \xf0\x9f\x98\x80 \xe2\x80\xae x',
]


def gen_annot():
    jobs = []
    per_job = 18
    for jn in range((len(ANN) + per_job - 1) // per_job):
        chunk = ANN[jn * per_job:(jn + 1) * per_job]
        steps = ['      - uses: actions/checkout@v4']
        for k in range(0, len(chunk), 3):
            body = b''.join(c + b'\n' for c in chunk[k:k + 3])
            steps.append(pystep(None, wstdout(body), coe=False, name='a%d_%d' % (jn, k)))
        steps.append(pystep(None, "print('DIFF::annot%d=done')\n" % jn, coe=False, name='done'))
        jobs.append(job('annot%d' % jn, steps))
    return workflow('xj-annot', jobs)


# ---------------------------------------------------------------- state / composite
STATE_ACTION = '''name: xj-state
description: pre/main/post state
inputs:
  tag:
    description: tag
    default: d
runs:
  using: node24
  pre: pre.js
  main: main.js
  post: post.js
'''
PRE_JS = r'''const fs = require('fs');
process.stdout.write('::save-state name=fromPre::p1\n');
fs.appendFileSync(process.env.GITHUB_STATE, 'fromPreFile=pf\n');
console.log('DIFF::pre_state_env=' + JSON.stringify(Object.keys(process.env).filter(k => k.toUpperCase().startsWith('STATE_')).sort()));
'''
MAIN_JS = r'''const fs = require('fs');
const st = Object.keys(process.env).filter(k => k.toUpperCase().startsWith('STATE_')).sort();
console.log('DIFF::main_state=' + JSON.stringify(st.map(k => [k, process.env[k]])));
process.stdout.write('::save-state name=Mixed::cmd1\n');
fs.appendFileSync(process.env.GITHUB_STATE, 'mixed=file2\nmulti<<EOF\nl1\nl2\nEOF\nempty=\nfromPre=over\nwith space=s\n');
process.stdout.write('::save-state name=late::cmdlate\n');
process.stdout.write('::save-state name=late::cmdlate2\n');
process.stdout.write('::save-state::noname\n');
process.stdout.write('::set-output name=o::' + (process.env['INPUT_TAG'] || '') + '\n');
'''
POST_JS = r'''const st = Object.keys(process.env).filter(k => k.toUpperCase().startsWith('STATE_')).sort();
console.log('DIFF::post_state=' + JSON.stringify(st.map(k => [k, process.env[k]])));
console.log('DIFF::post_input=' + (process.env['INPUT_TAG'] || ''));
'''
COMP_ACTION = '''name: xj-comp
description: composite outputs
inputs:
  i:
    description: i
    default: dflt
outputs:
  o1:
    description: o1
    value: ${{ steps.in.outputs.x }}
  o2:
    description: o2
    value: ${{ steps.missing.outputs.x }}
  o3:
    description: o3
    value: ${{ steps.in.outputs.X }}
  o4:
    description: o4
    value: literal
  o5:
    description: o5
    value: ${{ steps.skip.outputs.x }}
  O6:
    description: O6
    value: six
  o7:
    description: o7
    value: ${{ inputs.i }}
  o8:
    description: o8
    value: ${{ toJSON(steps.in.outputs) }}
  o9:
    description: o9
    value: ${{ steps.bad.outputs.x }}-${{ steps.bad.outcome }}-${{ steps.bad.conclusion }}
  o11:
    description: o11
    value: ${{ 3 }}
  o12:
    description: o12
    value: ${{ steps.nid.outputs.x }}
  o13:
    description: o13
    value: ${{ steps.in.outputs['y-z'] }}
runs:
  using: composite
  steps:
    - id: in
      shell: bash
      run: |
        echo "x=inner" >> "$GITHUB_OUTPUT"
        echo "y-z=yz" >> "$GITHUB_OUTPUT"
        echo "notmapped=1" >> "$GITHUB_OUTPUT"
        echo "::set-output name=cmdout::c"
    - id: skip
      if: false
      shell: bash
      run: echo "x=s" >> "$GITHUB_OUTPUT"
    - id: bad
      continue-on-error: true
      shell: bash
      run: |
        echo "x=badval" >> "$GITHUB_OUTPUT"
        exit 4
    - shell: bash
      run: echo "x=noid" >> "$GITHUB_OUTPUT"
'''


def gen_state(d):
    a = os.path.join(d, '.github', 'actions', 'st')
    os.makedirs(a, exist_ok=True)
    for n, t in (('action.yml', STATE_ACTION), ('pre.js', PRE_JS), ('main.js', MAIN_JS), ('post.js', POST_JS)):
        open(os.path.join(a, n), 'w', newline='\n').write(t)
    c = os.path.join(d, '.github', 'actions', 'comp')
    os.makedirs(c, exist_ok=True)
    open(os.path.join(c, 'action.yml'), 'w', newline='\n').write(COMP_ACTION)
    env = {'XJT_ST': '${{ toJSON(steps.st.outputs) }}', 'XJT_COMP': '${{ toJSON(steps.comp.outputs) }}',
           'XJS_COMPO6': '${{ steps.comp.outputs.o6 }}', 'XJS_COMPO1U': '${{ steps.comp.outputs.O1 }}',
           'XJS_COMPNM': '${{ steps.comp.outputs.notmapped }}', 'XJS_COMPCMD': '${{ steps.comp.outputs.cmdout }}',
           'XJR_COMPOC': '${{ steps.comp.outcome }}', 'XJR_STOC': '${{ steps.st.outcome }}'}
    steps = ['      - uses: actions/checkout@v4',
             '      - id: st\n        continue-on-error: true\n        uses: ./.github/actions/st\n        with:\n          tag: t1',
             '      - id: comp\n        if: always()\n        uses: ./.github/actions/comp\n        with:\n          i: given',
             reader(env)]
    return workflow('xj-state', [job('state', steps)])


# ---------------------------------------------------------------- job outputs
def gen_jobout():
    src = [pystep('ok', wout(b'v=ok\nV2=up\nj<<E\nl1\nl2\nE\n'), coe=False),
           pystep('bad', "import os, sys\nopen(os.environ['GITHUB_OUTPUT'],'a').write('v=badval\\n')\nsys.exit(2)\n"),
           pystep('sk', wout(b'v=s\n'), coe=False, extra=['if: false'])]
    outs = {'a': '${{ steps.ok.outputs.v }}', 'miss': '${{ steps.nope.outputs.v }}', 'fail': '${{ steps.bad.outputs.v }}',
            'skip': '${{ steps.sk.outputs.v }}', 'upper': '${{ steps.ok.outputs.V }}', 'v2': '${{ steps.ok.outputs.v2 }}',
            'lit': 'plain', 'num': '${{ 1 }}', 'bool': '${{ true }}', 'json': '${{ toJSON(steps.ok.outputs) }}',
            'multi': '${{ steps.ok.outputs.j }}', 'Mixed': 'mixedcase', 'empty': "''",
            'oc': '${{ steps.bad.outcome }}-${{ steps.sk.outcome }}', 'a-b': 'dash', 'nul': '${{ null }}'}
    extra = '    outputs:\n' + '\n'.join(f'      {k}: {v}' for k, v in outs.items())
    j1 = job('src', src, extra=extra)
    env = {'XJT_ALL': '${{ toJSON(needs.src.outputs) }}', 'XJS_MIXED': '${{ needs.src.outputs.mixed }}',
           'XJS_AB': "${{ needs.src.outputs['a-b'] }}", 'XJS_A': '${{ needs.src.outputs.A }}',
           'XJR_RES': '${{ needs.src.result }}', 'XJS_NONE': '${{ needs.src.outputs.none }}'}
    j2 = job('use', [reader(env)], extra='    needs: src')
    # failing job: outputs set before a failing step (planted red)
    f1 = job('red', [pystep('w', wout(b'v=before\n'), coe=False), pystep(None, 'import sys\nsys.exit(1)\n', coe=False, name='planted')],
             extra='    outputs:\n      v: ${{ steps.w.outputs.v }}')
    f2 = job('afterred', [reader({'XJT_RED': '${{ toJSON(needs.red.outputs) }}', 'XJR_REDRES': '${{ needs.red.result }}'})],
             extra='    needs: red\n    if: always()')
    o1 = job('objsrc', [pystep('ok', wout(b'v=ok\n'), coe=False)],
             extra="    outputs:\n      obj: ${{ steps.ok.outputs }}\n      arr: ${{ fromJSON('[1,2]') }}\n      s: fine")
    o2 = job('objuse', [reader({'XJT_OBJ': '${{ toJSON(needs.objsrc.outputs) }}', 'XJR_OBJRES': '${{ needs.objsrc.result }}'})],
             extra='    needs: objsrc\n    if: always()')
    return workflow('xj-jobout', [j1, j2, f1, f2]), workflow('xj-jobobj', [o1, o2])


def gen_late():
    s1 = pystep('lt', "import subprocess, sys\nsubprocess.Popen([sys.executable, '-c', \"import time, sys; time.sleep(3); "
                "sys.stdout.write('::set-output name=late::v\\\\nDIFF::late_child=printed\\\\n'); sys.stdout.flush()\"])\n"
                "print('DIFF::late_parent=exit', flush=True)\n")
    s2 = pystep(None, 'import time\ntime.sleep(6)\n', coe=False, name='wait')
    r = reader({'XJT_LT': '${{ toJSON(steps.lt.outputs) }}', 'XJR_LTOC': '${{ steps.lt.outcome }}'})
    return workflow('xj-late', [job('late', [s1, s2, r])])


def gen_summary():
    sz = ("import os\np = os.environ['GITHUB_STEP_SUMMARY']\n"
          "print('DIFF::%s_size=%d' % (os.environ['XJN'], os.path.getsize(p) if os.path.exists(p) else -1), flush=True)\n")
    body = {'u1': "open(p, 'a').write('# one\\n')\n",
            'u2': "open(p, 'a').write('# two\\n')\nimport sys\nsys.exit(5)\n",
            'u3': "open(p, 'wb').write(b'x' * (1024 * 1024 + 1))\n",
            'u4': "os.remove(p)\n",
            'u5': "os.remove(p)\nos.mkdir(p)\n",
            'u6': "open(p, 'wb').write(b'\\xff\\xfe\\x00bad')\n"}
    steps = [pystep(k, sz + v, extra=['env:', '  XJN: ' + k]) for k, v in body.items()]
    steps.append(reader({'XJR_U': ' '.join('${{ steps.%s.outcome }}' % k for k in body)}))
    return workflow('xj-summary', [job('summary', steps)])


def main(rnd):
    d = os.path.join(ROOT, 'fixtures', 'xj-fuzz%s' % rnd)
    if os.path.exists(d):
        shutil.rmtree(d)
    wf = os.path.join(d, '.github', 'workflows')
    os.makedirs(wf)
    os.makedirs(os.path.join(d, 'src'))
    open(os.path.join(d, 'src', 'a.txt'), 'w', newline='\n').write('line1\nline2\nline3\n')
    open(os.path.join(d, 'README.md'), 'w', newline='\n').write('xj fuzz fixture: workflow and file commands\n')
    files = {'out.yml': gen_out(), 'cmd.yml': gen_cmd(), 'mask.yml': gen_mask(), 'annot.yml': gen_annot(),
             'state.yml': gen_state(d), 'late.yml': gen_late(), 'stop.yml': gen_stop(), 'summary.yml': gen_summary()}
    files['jobout.yml'], files['jobobj.yml'] = gen_jobout()
    for n, t in files.items():
        open(os.path.join(wf, n), 'w', encoding='utf-8', newline='\n').write(t)
    print('wrote', d, {n: len(t) for n, t in files.items()})


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '1')
