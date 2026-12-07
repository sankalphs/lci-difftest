#!/usr/bin/env python3
"""XO generator: artifact fuzz fixtures (upload-artifact@v4 / download-artifact@v4).

python findings/xo_gen.py            -> writes fixtures/xo-up, xo-names, xo-dl
Each fixture: .github/workflows/art.yml, mk.py (test tree), man.py (manifest), outs.py (step outputs).
"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures')

MK = r'''import os, random, sys
LINUX = sys.platform.startswith('linux')
OLD = 978307200  # 2001-01-01
def w(p, data):
    d = os.path.dirname(p)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(p, 'wb') as f:
        f.write(data if isinstance(data, bytes) else data.encode())
def txt(p, n=3):
    w(p, ''.join(f'{p} line {i}\n' for i in range(n)))
for p in ['t/a.txt', 't/b.log', 't/k.txt', 't/x1.txt', 't/x[1].txt', 't/a[b.txt', 't/sp ace.txt',
          't/ünï.txt', 't/dir.txt/inner.txt', 't/sub/c.txt', 't/sub/c.log', 't/sub/deep/d.txt',
          't/sub/.inner.txt', 't/.hid/h.txt', 't/.dot.txt', 't2/e.txt', 't2/sub/f.txt', 't/A2.TXT']:
    txt(p)
w('t/zero.txt', b'')
w('t/crlf.txt', b'one\r\ntwo\r\nlone\rcr\n')
w('t/bin.dat', bytes(range(256)) * 4)
w('t/exec.sh', '#!/bin/sh\necho hi\n')
os.chmod('t/exec.sh', 0o755)
txt('t/old.txt')
os.utime('t/old.txt', (OLD, OLD))
os.makedirs('t/empty', exist_ok=True)
os.makedirs('t/sub/emptysub', exist_ok=True)
if LINUX:
    for p in ['tw/bs\\name.txt', 'tw/tab\tname.txt', 'tw/trail.', 'tw/ lead.txt', 'tw/sp\\ ace.txt', 'tw/ok.txt']:
        txt(p)
    for p in ['tl/a.txt', 'tl/sub/c.txt']:
        txt(p)
    os.symlink('a.txt', 'tl/lnk')
    os.symlink('sub', 'tl/lnkdir')
    os.symlink('nowhere', 'tl/broken')
if 'big' in sys.argv:
    rnd = random.Random(7)
    block = bytearray(rnd.randbytes(1 << 20))
    os.makedirs('big', exist_ok=True)
    with open('big/big.bin', 'wb') as f:
        for i in range(50):
            block[:4] = i.to_bytes(4, 'little')
            f.write(block)
print('mk done')
'''

MAN = r'''import hashlib, os, re, stat, sys
osn = os.environ.get('RUNNER_OS', '')
other = {'Linux': 'Windows', 'Windows': 'Linux'}.get(osn, '#')
def esc(s):
    return ''.join(c if re.match(r'[A-Za-z0-9.\-]', c) else ''.join('_x%02X' % b for b in c.encode()) for c in s)
case, top = sys.argv[1], sys.argv[2]
if not os.path.lexists(top):
    print(f'DIFF::m.{case}._=missing'); sys.exit(0)
if not os.path.isdir(top):
    print(f'DIFF::m.{case}._=notdir'); sys.exit(0)
n = 0
ents = []
for d, dirs, files in os.walk(top):
    dirs.sort()
    for x in dirs + files:
        ents.append(os.path.join(d, x))
for p in sorted(ents, key=lambda p: os.path.relpath(p, top).replace(os.sep, '/')):
    rel = os.path.relpath(p, top).replace(os.sep, '/')
    if '-' + other in rel:
        continue
    rel = rel.replace('-' + osn, '-OS')
    st = os.lstat(p)
    if stat.S_ISLNK(st.st_mode):
        v = 'L'
    elif stat.S_ISDIR(st.st_mode):
        v = 'D'
    else:
        n += 1
        h = hashlib.sha256(open(p, 'rb').read()).hexdigest()[:10]
        mode = oct(st.st_mode & 0o777) if osn == 'Linux' else '-'
        mt = 'old' if st.st_mtime < 1.1e9 else 'new'
        v = f'F:{st.st_size}:{h}:{mode}:{mt}'
    print(f'DIFF::m.{case}.{esc(rel)}={v}')
print(f'DIFF::m.{case}._n={n}')
'''

OUTS = r'''import json, os, re
steps = json.loads(os.environ['STEPS'])
ws = os.environ.get('GITHUB_WORKSPACE', '').replace('\\', '/')
home = (os.environ.get('USERPROFILE') if os.name == 'nt' else os.environ.get('HOME', '')).replace('\\', '/')
def norm_path(v):
    v = v.replace('\\', '/')
    if ws and v.lower().startswith(ws.lower()):
        return 'WS' + v[len(ws):]
    if home and v.lower().startswith(home.lower()):
        return 'HOME' + v[len(home):]
    return 'abs:' + os.path.basename(v)
for sid in sorted(steps):
    s = steps[sid]
    parts = [s.get('outcome', '?')]
    for k, v in sorted((s.get('outputs') or {}).items()):
        if k == 'artifact-id':
            v = 'digits' if v.isdigit() else repr(v)
        elif k == 'artifact-url':
            v = 'gh' if re.match(r'^https://github\.com/[^/]+/[^/]+/actions/runs/\d+/artifacts/\d+$', v) else 'other'
        elif k == 'artifact-digest':
            v = 'hex64' if re.match(r'^[0-9a-f]{64}$', v) else repr(v)
        elif k == 'download-path':
            v = norm_path(v)
        parts.append(f'{k}={v}')
    print(f'DIFF::s.{sid}=' + '|'.join(parts))
'''


def yq(s):
    """YAML double-quoted scalar."""
    return json.dumps(s, ensure_ascii=True)


def step_up(sid, path, name=None, extra=None, uses='actions/upload-artifact@v4'):
    lines = [f'      - id: {sid}', f'        uses: {uses}', '        continue-on-error: true', '        with:']
    if name is None:
        name = f'xo-{sid}-${{{{ runner.os }}}}'
    if name is not False:
        lines.append(f'          name: {yq(name)}')
    has_ret = extra and 'retention-days' in extra
    if not has_ret:
        lines.append('          retention-days: 1')
    for k, v in (extra or {}).items():
        lines.append(f'          {k}: {yq(v)}')
    if '\n' in path or path.startswith(('!', '*', '[', '{', '#', '"', "'", '&', '?', '|', '>', '%', '@')) or ': ' in path or path.endswith(':') or ' #' in path:
        lines.append('          path: |')
        for l in path.split('\n'):
            lines.append('            ' + l if l else '')
    else:
        lines.append(f'          path: {path}')
    return '\n'.join(lines)


DL_USES = 'actions/download-artifact@v4'


def step_dl(sid, with_):
    lines = [f'      - id: {sid}', f'        uses: {DL_USES}', '        continue-on-error: true']
    if with_:
        lines.append('        with:')
        for k, v in with_.items():
            lines.append(f'          {k}: {yq(v)}')
    return '\n'.join(lines)


HEAD = '''name: {name}
on: push
jobs:
'''

JOB = '''  {job}:
{needs}    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    env:
      PYTHONIOENCODING: utf-8
    steps:
      - uses: actions/checkout@v4
{steps}
      - if: always()
        run: python outs.py
        env:
          STEPS: ${{{{ toJSON(steps) }}}}
'''


def job(name, steps, needs=None):
    n = f'    needs: {needs}\n    if: always()\n' if needs else ''
    return JOB.format(job=name, needs=n, steps='\n'.join(steps))


def run(cmd, sid=None, cont=True):
    s = f'      - run: {cmd}'
    if cont:
        s += '\n        continue-on-error: true'
    return s


def write(name, wf, mk_args=''):
    d = os.path.join(FX, name)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    with open(os.path.join(d, '.github', 'workflows', 'art.yml'), 'w', newline='\n') as f:
        f.write(wf)
    for fn, src in (('mk.py', MK), ('man.py', MAN), ('outs.py', OUTS)):
        with open(os.path.join(d, fn), 'w', newline='\n', encoding='utf-8') as f:
            f.write(src)
    print('wrote', name)


# ---------------------------------------------------------------- xo-up
UP_CASES = [
    ('p01', 't/a.txt', {}),
    ('p02', 't', {}),
    ('p03', 't/a.txt\nt/sub/c.txt', {}),
    ('p04', 't/sub\nt2/sub', {}),
    ('p05', 't/**/*.txt', {}),
    ('p06', 't/**\n!t/sub/**', {}),
    ('p07', '!t/sub/**\nt/**', {}),
    ('p08', 't/**\n!t/sub/**\nt/sub/deep/**', {}),
    ('p09', 't', {'include-hidden-files': 'true'}),
    ('p10', 't/*/', {}),
    ('p11', 't/**\n!t/*/', {}),
    ('p12', 't/a[b.txt', {}),
    ('p13', 't/x[1].txt', {}),
    ('p14', 't/[ab].txt', {}),
    ('p15', 't/[!a]*.txt', {}),
    ('p16', 't/[[:alpha:]].txt', {}),
    ('p17', 't/*.txt/', {}),
    ('p18', 't/a.txt/', {}),
    ('p19', 't/**.txt', {}),
    ('p20', 't/+(a|k).txt', {}),
    ('p22', '${{ github.workspace }}/t/sub', {}),
    ('p23', 'nope/**', {'if-no-files-found': 'error'}),
    ('p24', 'nope/**', {'if-no-files-found': 'ignore'}),
    ('p25', 't/empty', {}),
    ('p26', 't/zero.txt', {}),
    ('p27', 't/a.txt\n# comment\n\nt/k.txt', {}),
    ('p28', 't/sp\\ ace.txt', {}),
    ('p29', 't/\\a.txt', {}),
    ('p30', 't/A.TXT', {}),
    ('p31', 't/**/', {}),
    ('p32', 't/sub/', {}),
    ('p33', '**/deep/*.txt', {}),
    ('p34', 't/*', {}),
    ('p37', 't/**/*.{txt,log}', {}),
    ('p38', 't/?.txt', {}),
    ('p39', 't/a.txt\nt/a.txt', {}),
    ('p40', 't/sub/c.txt\n${{ github.workspace }}/t/sub/c.txt', {}),
    ('p41', 'tl/lnk\ntl/lnkdir', {}),
    ('p71', 'tw', {}),
    ('p72', 'tl', {}),
    ('p42', 't/***.txt', {}),
    ('p43', 't/**/**/*.txt', {}),
    ('p44', 't/sub/**/', {}),
    ('p45', '!t/a.txt', {}),
    ('p46', 't/a.txt\n!t/a.txt', {}),
    ('p48', 't/[a-c].txt', {}),
    ('p49', 't/[^a].txt', {}),
    ('p50', 't/*.TXT', {}),
    ('p53', 't/sub/*/', {}),
    ('p54', 't/sub/**/*/', {}),
    ('p55', 't/**/deep', {}),
    ('p56', 't/**/deep/', {}),
    ('p57', 't/dir.txt', {}),
    ('p58', 't/*.txt\n!t/*.txt/', {}),
    ('p59', 't/[]].txt', {}),
    ('p60', 'big', {'compression-level': '0'}),
    ('p61', 't/a.txt', {'compression-level': '9'}),
    ('p62', 't/a.txt', {'retention-days': '91'}),
    ('p63', 'tw/ lead.txt', {}),
    ('p64', 't/x?1?.txt', {}),
    ('p65', 't/*\n!t/**/*.log', {}),
    ('p66', 't/sub/deep/d.txt\nt2/e.txt', {}),
    ('p67', 't/sub/deep/d.txt\nt/sub/c.txt', {}),
    ('p68', 't/.hid', {'include-hidden-files': 'true'}),
    ('p69', 't/**/.*', {'include-hidden-files': 'true'}),
    ('p70', 't/**/.*', {}),
]


def gen_up():
    steps = [run('python mk.py big', cont=False)]
    for cid, path, extra in UP_CASES:
        steps.append(step_up(cid, path, extra=extra))
    up = job('up', steps)
    dsteps = [step_dl('dl', {'pattern': 'xo-p*-${{ runner.os }}', 'path': 'dl'}),
              run('python man.py all dl', cont=False)]
    down = job('down', dsteps, needs='up')
    write('xo-up', HEAD.format(name='xo-up') + up + down, 'big')


# ---------------------------------------------------------------- xo-names
OS = '${{ runner.os }}'
NAME_CASES = [
    # (id, name or False for omitted, path, extra)
    ('n01', '', 't/a.txt', {}),
    ('n02', ' ', 't/k.txt', {}),
    ('n03', None, 't/a.txt', {'if-no-files-found': ''}),
    ('n04', None, 't', {'include-hidden-files': ''}),
    ('n05', None, 't/a.txt', {'overwrite': ''}),
    ('n06', None, 't/a.txt', {'retention-days': ''}),
    ('n07', None, 't/a.txt', {'compression-level': ''}),
    ('n08', f'xo-n08\tx-{OS}', 't/a.txt', {}),
    ('n09', f'xo-n09\x01x-{OS}', 't/a.txt', {}),
    ('n10', '.', 't/a.txt', {}),
    ('n11', '..', 't/a.txt', {}),
    ('n12a', f'xo-Case-{OS}', 't/a.txt', {}),
    ('n12b', f'xo-case-{OS}', 't/k.txt', {}),
    ('n17', f'xo-n17-{OS}﻿', 't/a.txt', {}),
    ('n18', f'xo-n18 x-{OS}', 't/a.txt', {}),
    ('n19', f"xo-n19 #&;=+'![]{{}}~$@,^()`-{OS}", 't/a.txt', {}),
    ('n20', f'xo-n20\x7fx-{OS}', 't/a.txt', {}),
    ('n21', f'xo-n21\x1fx-{OS}', 't/a.txt', {}),
    ('n22', f'xo-n22-{OS}', 't/a.txt', {'overwrite': 'yes'}),
    ('n23', f'xo-n23-{OS}', 't/a.txt', {'include-hidden-files': 'True'}),
    ('n24', f'xo-n24 x-{OS}', 't/a.txt', {}),
    ('n25', f'xo-n25 -{OS} ', 't/a.txt', {}),
]


def gen_names():
    steps = [run('python mk.py', cont=False)]
    for cid, name, path, extra in NAME_CASES:
        steps.append(step_up(cid, path, name=name, extra=extra))
    up = job('up', steps)
    d = []
    for cid, name, path, extra in NAME_CASES:
        nm = name if name is not None else f'xo-{cid}-{OS}'
        if cid in ('n01', 'n02'):
            nm = 'artifact'
        d.append(step_dl('d' + cid, {'name': nm, 'path': f'dn/{cid}'}))
    d.append(step_dl('dn12c', {'name': f'XO-CASE-{OS}', 'path': 'dn/n12c'}))
    d.append(step_dl('dn17b', {'name': f'xo-n17-{OS}﻿', 'path': 'dn/n17b'}))
    d.append(step_dl('dn25b', {'name': f'xo-n25 -{OS}', 'path': 'dn/n25b'}))
    # explicit empty inputs on download
    d.append(step_dl('dmm', {'name': f'xo-n05-{OS}', 'merge-multiple': '', 'path': 'dn/mm'}))
    d.append(step_dl('dpat', {'pattern': f'xo-*{OS}*', 'path': 'dn/pat'}))
    d.append(run('python man.py dn dn', cont=False))
    down = job('down', d, needs='up')
    write('xo-names', HEAD.format(name='xo-names') + up + down)


# ---------------------------------------------------------------- xo-dl
DL_NAMES = ['alpha', 'Alpha2', 'beta.v1', '.dot', 'x[1]', 'x1', 'a b', 'a+b', '(paren)', '{brace}',
            'ü', 'a!b', '#hash', 'ab', 'abc']
DL_PATTERNS = [
    'xo-dl-*', '*', 'xo-dl-?lpha*', 'xo-dl-[ab]*', 'xo-dl-[!a]*', 'xo-dl-[^a]*', 'xo-dl-[[:alpha:]]*',
    'xo-dl-[[:upper:]]*', 'xo-dl-{alpha,beta}*', 'xo-dl-{a..c}*', 'xo-dl-+(alpha|beta)*', 'xo-dl-@(alpha)*',
    'xo-dl-!(alpha)*', 'xo-dl-*(a)lpha*', '!xo-dl-alpha*', '!!xo-dl-alpha*', 'xo-dl-x[1]*', 'xo-dl-x\\[1\\]*',
    'XO-DL-*', 'xo-dl-**', '**', '.*', 'xo-dl-a\\ b*', 'xo-dl-\\(paren\\)*', 'xo-dl-a?b*', 'xo-dl-#*', '#xo*',
    'xo-dl-[a-z][a-z]-*', 'xo-dl-ü*', 'xo-dl-*.v1*', '*-dl-*', 'xo-dl-[]]*', 'xo-dl-[a-]*',
    'xo-dl-?(a)b*', 'xo-dl-ab?(c)-*', 'xo-dl-a*(b)-*', 'xo-dl-[!]a]*', 'xo-dl-{,a}b-*', 'xo-dl-{ab}*',
    'xo-dl-{a,b}{,c}-*', 'xo-dl-\\*', 'xo-dl-(paren)*', 'xo-dl-[(]*', '?o-dl-a*', 'xo-dl-.*', 'xo-dl-[.]*',
    'xo-dl-{a,{b,c}}*', 'xo-dl-[a-c]?-*', 'xo-dl-+(a|b)-*', 'xo-dl-*\\-*', '+(xo)-dl-ab-*', 'xo-dl-[[:digit:]x]*',
    'xo-dl-*+*', 'xo-dl-a+b*', 'xo-dl-[[]*', 'xo-dl-[x]*', '*.dot*', '.xo*',
]


def gen_dl():
    steps = [run('python mk.py', cont=False)]
    steps.append(step_up('ut', 't/sub', name=f'xo-dl-tree-{OS}'))
    for i, n in enumerate(DL_NAMES):
        nm = (f'.xo-dl-dot-{OS}' if n == '.dot' else f'xo-dl-{n}-{OS}')
        steps.append(step_up(f'u{i:02d}', 't/a.txt', name=nm))
    up = job('up', steps)
    d = []
    for i, p in enumerate(DL_PATTERNS):
        d.append(step_dl(f'q{i:02d}', {'pattern': p, 'path': f'pd/q{i:02d}'}))
    # other download shapes
    d.append(run('python -c "open(\'existfile\',\'w\').write(\'x\')"', cont=False))
    d.append(step_dl('x01', {'name': f'xo-dl-alpha-{OS}', 'path': 'existfile'}))
    d.append(run('python -c "import os; os.makedirs(\'ex2\', exist_ok=True); open(\'ex2/a.txt\',\'w\').write(\'old\'); open(\'ex2/keep.txt\',\'w\').write(\'k\'); os.chmod(\'ex2/a.txt\', 0o755)"', cont=False))
    d.append(step_dl('x02', {'name': f'xo-dl-alpha-{OS}', 'path': 'ex2'}))
    d.append(run('python -c "import os; os.makedirs(\'ex3\', exist_ok=True); open(\'ex3/deep\',\'w\').write(\'file\')"', cont=False))
    d.append(step_dl('x03', {'name': f'xo-dl-tree-{OS}', 'path': 'ex3'}))
    d.append(step_dl('x04', {'name': f'xo-dl-nope-{OS}', 'path': 'pd/x04'}))
    d.append(step_dl('x05', {'name': f'xo-dl-ab-{OS}', 'pattern': 'xo-dl-abc*', 'path': 'pd/x05'}))
    d.append(step_dl('x06', {'name': f'xo-dl-ab-{OS}', 'merge-multiple': 'true', 'path': 'pd/x06'}))
    d.append(step_dl('x07', {'pattern': f'xo-dl-a*-{OS}', 'merge-multiple': 'true', 'path': 'pd/x07'}))
    d.append(step_dl('x08', {'pattern': 'xo-dl-zzz*', 'path': 'pd/x08'}))
    d.append(step_dl('x09', {'name': f'xo-dl-ab-{OS}', 'path': 'pd/x09/../x09b/./'}))
    d.append(step_dl('x10', {'name': f'xo-dl-ab-{OS}', 'path': 'pd/x10', 'merge-multiple': 'TRUE'}))
    d.append(step_dl('x11', {'name': f'xo-dl-ab-{OS}', 'path': 'pd/x11', 'merge-multiple': 'yes'}))
    d.append(step_dl('x12', {'pattern': f'xo-dl-ab*-{OS}', 'path': 'pd/x12', 'merge-multiple': 'False'}))
    d.append(run('python man.py pd pd', cont=False))
    d.append(run('python man.py ex2 ex2', cont=False))
    d.append(run('python man.py ex3 ex3', cont=False))
    d.append(run('python man.py x09b pd/x09b', cont=False))
    down = job('down', d, needs='up')
    write('xo-dl', HEAD.format(name='xo-dl') + up + down)


def min_fixture(fx, ups, dls=None, man=True):
    """ups: (id, path, name, extra); dls: extra download steps (id, with)."""
    steps = [run('python mk.py', cont=False)]
    for cid, path, name, extra in ups:
        steps.append(step_up(cid, path, name=name, extra=extra))
    d = []
    for cid, path, name, extra in ups:
        nm = name if name is not None else f'xo-{cid}-{OS}'
        if nm in ('', ' '):
            nm = 'artifact'
        d.append(step_dl('d' + cid, {'name': nm, 'path': f'dl/{cid}'}))
    for cid, w in dls or []:
        d.append(step_dl(cid, w))
    d.append(run('python man.py dl dl', cont=False))
    write(fx, HEAD.format(name=fx) + job('up', steps) + job('down', d, needs='up'))


def gen_min():
    min_fixture('xo-min-trailsep', [('s1', 't/*/', None, {}), ('s2', 't/a.txt/', None, {}),
                                    ('s3', 't/**\n!t/*/', None, {})])
    min_fixture('xo-min-bracket', [('b1', 't/a[b.txt', None, {}), ('b2', 't/a|b.txt', None, {}),
                                   ('b3', 't/a<b.txt', None, {})])
    min_fixture('xo-min-bsesc', [('e1', 't/sp\\ ace.txt', None, {}), ('e2', 't/\\a.txt', None, {})])
    min_fixture('xo-min-emptyin', [('m1', 't/a.txt', '', {}), ('m2', 't/a.txt', None, {'if-no-files-found': ''}),
                                   ('m3', 't/a.txt', None, {'include-hidden-files': ''}),
                                   ('m4', 't/a.txt', None, {'overwrite': ''})],
                [('dmm', {'name': f'xo-m2-{OS}', 'merge-multiple': '', 'path': 'dl/mm'})])
    min_fixture('xo-min-namewin', [('w1', 't/a.txt', f'xo-w1\tx-{OS}', {}), ('w2', 't/a.txt', f'xo-Case-{OS}', {}),
                                   ('w3', 't/k.txt', f'xo-case-{OS}', {}), ('w4', 't/a.txt', '.', {})])
    min_fixture('xo-min-dlposix', [('a1', 't/a.txt', f'xo-dl-alpha-{OS}', {}), ('a2', 't/k.txt', f'xo-dl-beta-{OS}', {})],
                [('p1', {'pattern': 'xo-dl-[[:alpha:]]*', 'path': 'dl/p1'}),
                 ('p2', {'pattern': 'xo-dl-!(alpha)*', 'path': 'dl/p2'})])
    min_fixture('xo-min-zipname', [('z1', 'tw', None, {})])


def gen_raw():
    global DL_USES
    up7 = 'actions/upload-artifact@v7'
    ups = [('r1', 't/a.txt', None, {'archive': 'false'}),
           ('r2', 't/*.txt', None, {'archive': 'false'}),
           ('r3', 't/sub/c.txt', None, {'archive': 'false'}),
           ('r4', 't/zero.txt', None, {'archive': 'false'}),
           ('r5', 't/k.txt', None, {'archive': 'no'}),
           ('r6', 't/sub/deep', None, {'archive': 'false'}),
           ('r7', 't/x[1].txt', None, {'archive': 'false'}),
           ('r8', 't/a.txt', None, {'archive': 'false'}),
           ('r9', 't/crlf.txt', None, {'archive': 'false', 'name': 'ignored-name'}),
           ('r10', 't/old.txt', None, {}),
           ('r11', 't/.dot.txt', None, {'archive': 'false'})]
    steps = [run('python mk.py', cont=False)]
    for cid, path, name, extra in ups:
        extra = dict(extra)
        nm = extra.pop('name', None)
        if nm is None and extra.get('archive') == 'false':
            nm = False  # name ignored by the action; omit it
        s = step_up(cid, path, name=nm if nm is not None else f'xo-{cid}-{OS}', extra=extra, uses=up7)
        steps.append(s)
    DL_USES = 'actions/download-artifact@v8'
    d = []
    for n in ['a.txt', 'c.txt', 'zero.txt', 'd.txt', 'x1.txt', 'crlf.txt', '.dot.txt']:
        d.append(step_dl('d_' + n.replace('.', '_'), {'name': n, 'path': 'dl/' + n.replace('.', '_')}))
    d.append(step_dl('dall', {'path': 'dl/all', 'pattern': '*.txt'}))
    d.append(step_dl('dr10', {'name': f'xo-r10-{OS}', 'path': 'dl/r10'}))
    d.append(run('python man.py dl dl', cont=False))
    DL_USES = 'actions/download-artifact@v4'
    write('xo-raw', HEAD.format(name='xo-raw') + job('up', steps) + job('down', d, needs='up'))


CACHE_CASES = [('c1', 't/*/'), ('c2', 't/sp\\ ace.txt'), ('c3', 't/a[b.txt'), ('c4', 't/a.txt/'), ('c5', 't/**\n!t/*/')]


def gen_cache():
    steps = [run('python mk.py', cont=False)]
    for cid, path in CACHE_CASES:
        lines = [f'      - id: {cid}', '        uses: actions/cache/save@v4', '        continue-on-error: true', '        with:',
                 f'          key: xo-{cid}-${{{{ runner.os }}}}-${{{{ github.sha }}}}', '          path: |']
        lines += ['            ' + l for l in path.split('\n')]
        steps.append('\n'.join(lines))
    d = [run('python -c "import shutil; shutil.rmtree(\'t\', ignore_errors=True)"', cont=False)]
    for cid, path in CACHE_CASES:
        lines = [f'      - id: r{cid}', '        uses: actions/cache/restore@v4', '        continue-on-error: true', '        with:',
                 f'          key: xo-{cid}-${{{{ runner.os }}}}-${{{{ github.sha }}}}', '          path: |']
        lines += ['            ' + l for l in path.split('\n')]
        d.append('\n'.join(lines))
        d.append(run(f'python man.py {cid} t', cont=False))
        d.append(run('python -c "import shutil; shutil.rmtree(\'t\', ignore_errors=True)"', cont=False))
    write('xo-cachepath', HEAD.format(name='xo-cachepath') + job('up', steps) + job('down', d, needs='up'))


def gen_posix2():
    ups = [('a1', 't/a.txt', f'xoalpha-{OS}', {}), ('a2', 't/k.txt', f'xo1-{OS}', {}), ('a3', 't/x1.txt', f'xo-1-{OS}', {})]
    for i, ch in enumerate(['/', '\\', ':', '"', '<', '|', '*', '?']):
        ups.append((f'b{i}', 't/a.txt', f'xo{ch}n{i}-{OS}', {}))
    dls = [('p1', {'pattern': 'xo[[:alpha:]]*', 'path': 'dl/p1'}),
           ('p2', {'pattern': 'xo[[:digit:]]*', 'path': 'dl/p2'}),
           ('p3', {'pattern': 'xo-[[:digit:]]*', 'path': 'dl/p3'}),
           ('p4', {'pattern': 'xo[[:punct:]][[:digit:]]*', 'path': 'dl/p4'}),
           ('p5', {'pattern': 'xo[[:alpha:]]*.zip', 'path': 'dl/p5'}),
           ('p6', {'pattern': 'xo-[0-9]*', 'path': 'dl/p6'}),
           ('p7', {'pattern': '!(xoalpha)*', 'path': 'dl/p7'}),
           ('p8', {'pattern': '!(xoalpha)', 'path': 'dl/p8'})]
    global DL_USES
    min_fixture('xo-min-dlposix2', ups, dls)
    DL_USES = 'actions/download-artifact@v8'
    min_fixture('xo-min-dlposix28', ups[:3], dls)
    DL_USES = 'actions/download-artifact@v4'


def gen_min8():
    global DL_USES
    DL_USES = 'actions/download-artifact@v8'
    min_fixture('xo-min-dlposix8', [('a1', 't/a.txt', f'xo-dl-alpha-{OS}', {}), ('a2', 't/k.txt', f'xo-dl-beta-{OS}', {}),
                                    ('a3', 't/x1.txt', f'xo-dl-1-{OS}', {})],
                [('p1', {'pattern': 'xo-dl-[[:alpha:]]*', 'path': 'dl/p1'}),
                 ('p2', {'pattern': 'xo-dl-!(alpha)*', 'path': 'dl/p2'}),
                 ('p3', {'pattern': 'xo-dl-[[:digit:]]*', 'path': 'dl/p3'}),
                 ('p4', {'pattern': 'xo-dl-[[:upper:]]*', 'path': 'dl/p4'})])
    DL_USES = 'actions/download-artifact@v4'


if __name__ == '__main__':
    which = sys.argv[1:] or ['up', 'names', 'dl']
    for w in which:
        globals()['gen_' + w]()
