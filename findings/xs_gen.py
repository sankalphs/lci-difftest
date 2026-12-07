#!/usr/bin/env python3
"""XS generator: hashFiles() differential fuzz.

python findings/xs_gen.py   -> writes fixtures/xs-fuzz1, xs-big, xs-ctx
Each case prints DIFF::<case>=<hashFiles value>. Safe cases share a step (chunk); risky cases
(may fail on one side) get their own continue-on-error step and an outcome marker o_<case>.
Each file's content is its own path + newline, so a hash can be decoded with xs_dec.py.
"""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures')
FUZZ = 'xs-fuzz2'  # xs-fuzz1 = first publish (no always() on case steps)


class E(str):
    """An expression argument (not quoted)."""


def lit(s):
    return "'" + s.replace("'", "''") + "'"


def arg(a):
    return a if isinstance(a, E) else lit(a)


def jx(s):
    """fromJSON of a JSON string: lets a pattern hold control/odd characters."""
    return E('fromJSON(' + lit(json.dumps(s)) + ')')


PR = r'''import os
for k in sorted(os.environ):
    if k.upper().startswith('XS_'):
        print('DIFF::' + k[3:].lower() + '=' + os.environ[k])
'''

MK = r'''import os, sys
WIN = os.name == 'nt'
made = []
def w(p, data=None):
    d = os.path.dirname(p)
    if d:
        os.makedirs(d, exist_ok=True)
    try:
        with open(p, 'wb') as f:
            f.write((p + '\n').encode() if data is None else data)
        made.append(p)
    except OSError as e:
        print('mk skip', ascii(p), e)
# plain tree
for p in ['t/a.txt', 't/b.txt', 't/c.log', 't/A2.TXT', 't/.hid.txt', 't/.hd/f.txt', 't/sub/c.txt',
          't/sub/d/e.txt', 't/sub/.git/g.txt', 't/z.md']:
    w(p)
w('t/empty.txt', b'')
os.makedirs('t/emptydir', exist_ok=True)
# odd names (valid on both OSes)
for n in ['sp ace.txt', 'ünï.txt', '#h.txt', '{a,b}.txt', 'a,b.txt', '[x].txt', 'x.txt', 'a[b.txt', '!b.txt',
          '!.txt', '@(x).txt', '(p).txt', '~t.txt', '$d.txt', '_.txt', '[z-a].txt', '[]', 'z.txt', 'a]b.txt']:
    w('n/' + n)
# astral (non-BMP) names
for n in ['\U0001F600.txt', 'a.txt', 'ab.txt', '\u00e9.txt', '\U0001F600\U0001F600.txt']:
    w('u/' + n)
# case folding (no ASCII twin, so NTFS has no collision)
for n in ['\u212a.txt', '\u0130.txt', '\u03c2.txt', '\u00b5.txt', '\u1e9e.txt']:
    w('f/' + n)
for n in ['\u00df.txt', 'ss.txt']:
    w('g/' + n)
# order: names that sort differently by bytes, NTFS upcase and UTF-16 units
for n in ['z.txt', '\ue000.txt', '\U0001F600.txt', '\uff41.txt', '\u00ff.txt', 'B.txt', 'a_.txt', 'aB.txt',
          '\u0131.txt', '\u017f.txt', '\u01c5.txt', '\u00b5x.txt', '\u0101.txt', 'Y.txt']:
    w('o/' + n)
print('DIFF::ls.o=' + ascii(os.listdir('o')))
# ranges
for n in ['_.txt', '^.txt', 'q.txt', '-.txt', ']x.txt', '!.txt']:
    w('r/' + n)
# links: l/ld -> real (dir link; junction on Windows), l/lf -> real/c.txt (Linux)
for p in ['real/c.txt', 'real/sub/d.txt']:
    w(p)
os.makedirs('l', exist_ok=True)
w('l/plain.txt')
if WIN:
    import _winapi
    _winapi.CreateJunction(os.path.abspath('real'), os.path.abspath('l/ld'))
else:
    os.symlink('../real', 'l/ld')
    os.symlink('../real/c.txt', 'l/lf')
# Linux-only names
if not WIN:
    for n in ['bs\\n.txt', 'nl\nx.txt', 'tr\\', 'st*r.txt', 'q?.txt', 'a.txt']:
        w('w/' + n)
    w('c/x.txt')
    w('c/X.txt')
# a real directory named ~ in the workspace
w('~/a.txt')
# a file outside the workspace (RUNNER_TEMP)
rt = os.environ.get('RUNNER_TEMP')
if rt:
    os.makedirs(os.path.join(rt, 't'), exist_ok=True)
    open(os.path.join(rt, 't', 'a.txt'), 'wb').write(b't/a.txt\n')
print('mk done', len(made))
'''

# ---- cases: (id, [args], risky) ----
C = []


def c(cid, *args, risky=False):
    C.append((cid, list(args), risky))


WS = 'github.workspace'
# basics
c('b01', 't/a.txt'); c('b02', 't/*'); c('b03', 't/**'); c('b04', 't/**/*.txt'); c('b05', 't/?.txt')
c('b06', 't/[ab].txt'); c('b07', 't/[!a].txt'); c('b08', 't/[^a].txt'); c('b09', 't/a[b.txt')
c('b10', 't/sub/'); c('b11', 't/*/'); c('b12', 't/**/'); c('b13', './t/a.txt'); c('b14', 't//a.txt')
c('b15', 't/sub'); c('b16', 't/a.txt/**'); c('b17', 't/*.txt/**'); c('b18', 't/**.txt'); c('b19', 't/a**')
c('b20', 't/**a.txt'); c('b21', 't/***'); c('b22', 't/.hid.txt'); c('b23', 't/*hid*'); c('b24', 't/?hid.txt')
c('b25', 't/.hd'); c('b26', 't/sub/.git/**'); c('b27', 't/empty.txt'); c('b28', 't/emptydir'); c('b29', 't/emptydir/**')
c('b30', 't/A2.TXT'); c('b31', 't/a2.txt'); c('b32', 'T/A.TXT'); c('b33', 't/*.TXT'); c('b34', 't/sub/d/e.txt/')
c('b35', 't/**/*'); c('b36', 't/*/**'); c('b37', 't/**/**/e.txt'); c('b38', 't/sub/**/'); c('b39', 't/*/*/')
c('b40', 't/.*'); c('b41', 't/**/.*'); c('b42', 't/[.]hid.txt'); c('b43', 't/sub/d/'); c('b44', 't/ a.txt')
# negation and order of several arguments
c('g01', 't/*.txt', '!t/a.txt'); c('g02', '!t/a.txt', 't/*.txt'); c('g03', 't/*.txt', '!t/a.txt', 't/a.txt')
c('g04', '!!t/a.txt'); c('g05', 't/a.txt', '! t/a.txt'); c('g06', 't/**', '!t/sub/'); c('g07', 't/**', '!t/sub')
c('g08', 't/**', '!t/sub/**', 't/sub/d/e.txt'); c('g09', 't/*.txt', '!t/a.txt/'); c('g10', 't/sub/**', '!**/.git')
c('g11', '!t/a.txt'); c('g12', 't/a.txt', '!t/*', 't/b.txt'); c('g13', 't/**/', '!t/sub/'); c('g14', 't/*.txt', '!T/A.TXT')
c('g15', 't/**', '!t/**/'); c('g16', 't/**', '!t/*/'); c('g17', 't/**', '!**'); c('g18', 't/**', '!*')
c('g19', 't/**', '!t/sub/**', 't/sub/'); c('g20', 't/sub/', '!t/sub/d/', 't/sub/d/e.txt')
c('g21', '*/', '!.git', '!.github', '!p'); c('g22', '**/', '!.git/**', '!.github/**', '!p/**')
c('g23', '*', '!.git', '!.github', '!p', '!*.py', '!*.json', '!.gitattributes'); c('g24', '!.git', '**/*.txt'); c('g25', '**/*.txt', '!p')
# search paths and order
c('s01', 't/b.txt', 't/a.txt'); c('s02', 't/a.txt', 't/b.txt'); c('s03', 't/sub/c.txt', 't/*.txt')
c('s04', 't/*.txt', 't/sub/c.txt'); c('s05', 't/b.txt', 't/a.txt', 't/b.txt'); c('s06', 't/sub/d/e.txt', 't/sub/**')
c('s07', 't/sub/**', 't/**'); c('s08', 'n/x.txt', 'n/[x].txt'); c('s09', 't/sub/c.txt', 't/[s]ub/d/e.txt')
c('s10', 't/a.txt', 't/b.txt', 't/c.log', 't/sub/c.txt', 't/sub/d/e.txt', 't/.hid.txt', 'n/x.txt', 'n/z.txt',
  't/empty.txt', 't/A2.TXT', 'r/q.txt', 'o/z.txt')
c('s11', *['t/b.txt', 't/a.txt'] * 6, '!t/a.txt', 't/sub/**', '!t/sub/d', 'n/_.txt', 'r/_.txt', 'o/B.txt',
  't/.hd/f.txt', 'real/c.txt')
c('s12', 't/s*/c.txt', 't/sub/d/e.txt'); c('s13', 'T/SUB/c.txt', 't/sub/d/e.txt')
# several patterns in one argument
c('m01', jx('t/a.txt\nt/b.txt')); c('m02', jx('t/a.txt\r\nt/b.txt')); c('m03', jx('#t/a.txt\nt/b.txt'))
c('m04', jx('  \n t/a.txt \n')); c('m05', jx('t/*.txt\n!t/a.txt')); c('m06', E('env.PATS'))
c('m07', jx('t/a.txt\rt/b.txt')); c('m08', ''); c('m09', ' '); c('m10', '#t/a.txt'); c('m11', jx('\tt/a.txt'))
c('m12', jx('t/b.txt\n\n\nt/a.txt\n')); c('m13', jx('t/a.txt\n#!t/a.txt')); c('m14', jx('t/a.txt\n !t/a.txt'))
c('m15', jx('t/a.txt\v')); c('m16', jx('t/a.txt\f'))
# whitespace trimming (JS trim vs Go TrimSpace)
c('u01', jx('\ufefft/a.txt')); c('u02', jx('t/a.txt\u0085')); c('u03', jx('\u00a0t/a.txt')); c('u04', jx('t/a.txt\u3000'))
c('u05', jx('t/a.txt\u2028')); c('u06', jx('\u180et/a.txt')); c('u07', jx('\u200bt/a.txt')); c('u08', jx('t/a.txt\u202f'))
c('u09', jx('!\ufefft/a.txt'))
# astral names
c('a01', 'u/?.txt'); c('a02', 'u/??.txt'); c('a03', 'u/[\U0001F600].txt'); c('a04', 'u/[!a].txt'); c('a05', 'u/*')
c('a06', 'u/\U0001F600.txt'); c('a07', 'u/[\U0001F600]*'); c('a08', 'u/????.txt'); c('a09', 'u/[!\U0001F600].txt')
c('a10', 'u/*\U0001F600*'); c('a11', 'u/?\U0001F600.txt')
# case folding (differs on Windows only)
c('f01', 'f/k.txt'); c('f02', 'f/i.txt'); c('f03', 'f/\u03c3.txt'); c('f04', 'f/\u03bc.txt'); c('f05', 'f/\u00df.txt')
c('f06', 'f/*'); c('f07', 'f/[kz].txt'); c('f08', 'f/[\u03c3z].txt'); c('f09', 'g/\u00df.txt', 'g/ss.txt')
c('f10', 'g/ss.txt', 'g/\u00df.txt'); c('f11', 'g/*'); c('f12', 'f/\u212a.TXT'); c('f13', 'f/*k*')
c('f14', 'f/[\u03c3]*'); c('f15', 'g/SS.txt', 'g/\u00df.txt')
# order
c('o01', 'o/*'); c('o02', 'o/**'); c('o03', 'o/*.txt', '!o/[a-z]*'); c('o04', 'o/[!a-zA-Z]*')
# ranges and odd classes
c('r01', 'r/[A-z].txt'); c('r02', 'r/[Z-a].txt'); c('r03', 'n/[z-a].txt', risky=True); c('r04', 'r/[a-].txt', risky=True)
c('r05', 'r/[-a].txt'); c('r06', 'r/[!].txt', risky=True); c('r07', 'r/[^].txt', risky=True)
c('r08', 'r/[[:punct:]].txt', risky=True); c('r09', 'r/[]x].txt'); c('r10', 'r/[!-].txt', risky=True)
c('r11', 'r/[]-a].txt', risky=True); c('r12', 'r/[\\]]x.txt', risky=True); c('r13', 'r/[!]]x.txt')
c('r14', 'r/[q-q].txt'); c('r15', 'r/[^-^].txt', risky=True); c('r16', 'r/[a-c-e].txt', risky=True)
c('r17', 'r/[_-_].txt'); c('r18', 'r/[]].txt'); c('r19', 'n/[]'); c('r20', 'n/[[]]')
# names
c('n01', 'n/sp ace.txt'); c('n02', 'n/ünï.txt'); c('n03', 'n/#h.txt'); c('n04', 'n/{a,b}.txt'); c('n05', 'n/a,b.txt')
c('n06', 'n/[x].txt'); c('n07', 'n/[[]x].txt'); c('n08', 'n/a[b.txt'); c('n09', 'n/!b.txt'); c('n10', 'n/@(x).txt')
c('n11', 'n/(p).txt'); c('n12', 'n/~t.txt'); c('n13', 'n/$d.txt'); c('n14', 'n/*'); c('n15', 'n/[[]*'); c('n16', 'n/*[*')
c('n17', 'n/a]b.txt'); c('n18', 'n/[a]]b.txt'); c('n19', 'n/!(b).txt'); c('n20', 'n/+(x).txt'); c('n21', 'n/*(x).txt')
c('n22', 'n/[[]z-a].txt'); c('n23', 'n/[!x].txt')
# backslash: escape on Linux, separator on Windows
c('e01', 'n/\\[x\\].txt'); c('e02', 't/\\a.txt'); c('e03', 't\\a.txt'); c('e04', 'w/bs\\\\n.txt'); c('e05', 'w/*')
c('e06', 'w/st\\*r.txt'); c('e07', 'w/tr\\\\'); c('e08', 't/a.txt\\', risky=True); c('e09', 'w/tr\\', risky=True)
c('e10', 'n/a\\[b.txt'); c('e11', 't\\sub\\c.txt'); c('e12', 't/[\\a].txt', risky=True); c('e13', 'w/q\\?.txt')
c('e14', 't/sub\\', risky=True); c('e15', '\\t/a.txt'); c('e16', 'n/\\!b.txt'); c('e17', '\\!t/a.txt')
# . and .. segments
c('d01', 't/[.][.]/a.txt', risky=True); c('d02', 't/[.]/a.txt', risky=True); c('d03', 't/\\.\\./a.txt', risky=True)
c('d04', 't/sub/../a.txt', risky=True); c('d05', 't/./a.txt', risky=True); c('d06', './t'); c('d07', 't/.', risky=True)
c('d08', '../x/a.txt', risky=True); c('d09', '.\\t\\a.txt'); c('d10', 't/[.]hd/f.txt'); c('d11', '!t/../x', 't/a.txt', risky=True)
c('d12', 't/.?/a.txt', risky=False); c('d13', '..', risky=True); c('d14', 't/...')
# absolute paths
c('x01', E(f"format('{{0}}/t/a.txt', {WS})")); c('x02', E(f"format('{{0}}\\t\\a.txt', {WS})"))
c('x03', E(f"format('{{0}}/t/*.txt', {WS})")); c('x04', E(f"format('{{0}}/t', {WS})")); c('x05', '/t/a.txt')
c('x06', E("format('{0}/t/a.txt', runner.temp)")); c('x07', 't/*.txt', E(f"format('!{{0}}/t/a.txt', {WS})"))
c('x08', E(f"format('{{0}}//t//a.txt', {WS})")); c('x09', E(f"format('{{0}}/t/', {WS})"))
# ~
c('h01', '~/a.txt'); c('h02', '!~/a.txt', '~/a.txt'); c('h03', E("format('~/{0}/t/a.txt', steps.home.outputs.rel)"))
c('h04', 'x~/a.txt'); c('h05', '~a.txt'); c('h06', E("format('~/{0}/~/a.txt', steps.home.outputs.rel)"))
# links (l/ld is a link to real/; junction on Windows)
c('l01', 'l/ld/c.txt'); c('l02', 'l/ld/*.txt'); c('l03', 'l/ld/**'); c('l04', 'l/*'); c('l05', 'l/**')
c('l06', '--follow-symbolic-links', 'l/**'); c('l07', '--follow-symbolic-links', 'l/ld/c.txt'); c('l08', 'l/ld/sub/d.txt')
c('l09', 'l/lf'); c('l10', 'l/ld'); c('l11', 'l/ld/'); c('l12', 'l/ld/sub'); c('l13', 'l/l[d]/c.txt')
c('l14', 'l/*/c.txt'); c('l15', 'l/ld/s*/d.txt'); c('l16', 'l/ld/c.txt', 'l/plain.txt')
# options and argument types
c('p01', '--follow-symbolic-links'); c('p02', 't/a.txt', '--follow-symbolic-links'); c('p03', '--FOLLOW-SYMBOLIC-LINKS', 't/a.txt')
c('p04', '--x', 't/a.txt', risky=True); c('p05', '-', 't/a.txt'); c('p06', 't/a.txt', ''); c('p07', E('null'), 't/a.txt')
c('p08', ' --follow-symbolic-links', 't/a.txt'); c('p09', '--follow-symbolic-links ', 't/a.txt', risky=True)
c('p10', jx('t/a.txt\u0000'), risky=True); c('p11', '--follow-symbolic-links', '--follow-symbolic-links', 't/a.txt')
# Windows path forms
c('w01', 't/a.txt.'); c('w02', 't./a.txt'); c('w03', 't/a.txt::$DATA', risky=True); c('w04', 'T/A.TXT ')
c('w05', 't/A.TXT', 't/a.txt'); c('w06', 't/sub/C.TXT', 't/SUB/D/E.TXT'); c('w07', 'T/*', '!t/A.TXT')
# Linux case-only twins
c('c01', 'c/x.txt'); c('c02', 'c/*'); c('c03', 'c/[xX].txt'); c('c04', 'c/X.txt'); c('c05', 'c/X.txt', 'c/x.txt')

# Linux unreadable directory (made after all other cases, then restored)
PERM = [('q01', ['p/ok.txt'], False), ('q02', ['p/**'], True), ('q03', ['p/perm/x.txt'], True),
        ('q04', ['p/*.txt'], True), ('q05', ['p/*/'], True), ('q06', ['p/perm'], True), ('q07', ['p/**/ok.txt'], True)]


def expr(args):
    return '${{ hashFiles(' + ', '.join(arg(a) for a in args) + ') }}'


def yq(s):
    return json.dumps(s, ensure_ascii=False)


def steps_for(cases, chunk=8, prefix=''):
    out, risky_ids = [], []
    safe = [x for x in cases if not x[2]]
    for i in range(0, len(safe), chunk):
        part = safe[i:i + chunk]
        sid = f'k{prefix}{i // chunk:02d}'
        out.append(f'      - name: chunk {part[0][0]}..{part[-1][0]}\n        id: {sid}\n        if: always()\n        continue-on-error: true\n        env:')
        for cid, args, _ in part:
            out.append(f'          XS_{cid.upper()}: {yq(expr(args))}')
        out.append('        run: python pr.py')
        risky_ids.append(sid)
    for cid, args, _ in [x for x in cases if x[2]]:
        out.append(f'      - name: risky {cid}\n        id: {cid}\n        if: always()\n        continue-on-error: true\n        env:')
        out.append(f'          XS_{cid.upper()}: {yq(expr(args))}')
        out.append('        run: python pr.py')
        risky_ids.append(cid)
    return out, risky_ids


def outcomes(ids, name):
    s = [f'      - name: outcomes {name}\n        if: always()\n        env:']
    for i in ids:
        s.append(f'          XS_O_{i.upper()}: ${{{{ steps.{i}.outcome }}}}')
    s.append('        run: python pr.py')
    return s


def write(name, files):
    d = os.path.join(FX, name)
    if os.path.exists(d):
        shutil.rmtree(d)
    for p, text in files.items():
        fp = os.path.join(d, p)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)


HEAD = '''on: push
jobs:
  {job}:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
'''


def fuzz1():
    lines = [HEAD.format(job='hash').rstrip('\n')]
    lines.append('''      - name: mk
        run: python mk.py
      - name: home
        id: home
        shell: python
        run: |
          import os
          h = os.path.realpath(os.path.expanduser('~'))
          ws = os.path.realpath(os.environ['GITHUB_WORKSPACE'])
          try:
              rel = os.path.relpath(ws, h).replace(os.sep, '/')
          except ValueError:
              rel = '..'
          under = not rel.startswith('..') and not os.path.isabs(rel)
          print('DIFF::home.under=' + str(under and os.name != 'nt'))
          with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
              f.write('rel=' + (rel if under and os.name != 'nt' else 'NOTUNDER') + '\\n')''')
    st, ids = steps_for(C)
    lines += st
    # unreadable dir (Linux only)
    lines.append('''      - name: perm make
        if: always() && runner.os == 'Linux'
        run: |
          mkdir -p p/perm && echo p/ok.txt > p/ok.txt && echo p/perm/x.txt > p/perm/x.txt && chmod 000 p/perm''')
    pst, pids = steps_for(PERM, prefix='q')
    pst = [s.replace('        if: always()', "        if: always() && runner.os == 'Linux'", 1) for s in pst]
    lines += pst
    lines.append('''      - name: perm restore
        if: always() && runner.os == 'Linux'
        run: chmod -R 755 p || true''')
    lines += outcomes(ids + pids, 'all')
    lines.append('''  ok:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ok=1"
  planted:
    runs-on: ubuntu-latest
    steps:
      - run: exit 3''')
    wf = '\n'.join(lines) + '\n'
    write(FUZZ, {'.github/workflows/h.yml': wf, 'mk.py': MK, 'pr.py': PR,
                       'difftest.json': json.dumps({'ignore_markers': []}) + '\n'})
    # PATS env for m06
    p = os.path.join(FX, FUZZ, '.github/workflows/h.yml')
    t = open(p, encoding='utf-8').read().replace(
        "    defaults:\n", "    env:\n      PATS: |\n        t/b.txt\n        # comment\n        t/a.txt\n        !t/x.txt\n    defaults:\n", 1)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)
    print(FUZZ, len(C) + len(PERM), 'cases')


MKBIG = r'''import hashlib, os, time
t0 = time.time()
os.makedirs('big', exist_ok=True)
blk = b''.join(hashlib.sha256(i.to_bytes(4, 'little')).digest() for i in range(32768))  # 1 MiB
with open('big/f.bin', 'wb') as f:
    for i in range(100):
        f.write(i.to_bytes(4, 'little') + blk[4:])
os.makedirs('k5/sub', exist_ok=True)
names = []
for i in range(5000):
    n = ['f%04d.txt', 'F%04d_x.txt', '_%04d.txt', 'f%04d-y.txt', 'g%04d.TXT'][i % 5] % i
    p = ('k5/sub/' if i % 11 == 0 else 'k5/') + n
    with open(p, 'wb') as f:
        f.write((p + '\n').encode())
print('mk big done', round(time.time() - t0) // 30)
'''


def big():
    cases = [('z01', ['big/f.bin']), ('z02', ['k5/**']), ('z03', ['k5/*.txt']), ('z04', ['k5/[fF]*']),
             ('z05', ['**/*.bin']), ('z06', ['k5/**', '!k5/f0*']), ('z07', ['k5/sub/*', 'k5/*']),
             ('z08', ['k5/*_x.txt']), ('z09', ['k5/**/*.TXT']), ('z10', ['big/**', 'k5/**'])]
    lines = [HEAD.format(job='big').rstrip('\n'), '      - run: python mk.py']
    st, ids = steps_for([(a, b, False) for a, b in cases], chunk=10)
    lines += st
    lines.append('''  planted:
    runs-on: ubuntu-latest
    steps:
      - run: exit 4''')
    write('xs-big', {'.github/workflows/big.yml': '\n'.join(lines) + '\n', 'mk.py': MKBIG, 'pr.py': PR})


CTX = r'''on: push
jobs:
  ctx:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - name: if before the file exists
        if: hashFiles('gen/x.txt') != ''
        run: echo "DIFF::if0=ran"
      - run: mkdir -p gen t && printf 'gen/x.txt\n' > gen/x.txt && printf 't/a.txt\n' > t/a.txt && printf 't/b.txt\n' > t/b.txt
      - name: if after the file exists
        if: hashFiles('gen/x.txt') != ''
        run: echo "DIFF::if1=ran"
      - name: if truthy string
        if: hashFiles('t/a.txt')
        run: echo "DIFF::if2=ran"
      - name: if empty
        if: hashFiles('t/none.txt')
        run: echo "DIFF::if3=ran"
      - name: if with negation only
        if: hashFiles('!t/a.txt') == ''
        run: echo "DIFF::if4=ran"
      - name: h1
        env:
          XS_CH1: ${{ hashFiles('gen/x.txt') }}
        run: python pr.py
      - run: printf 'changed\n' > gen/x.txt
      - name: h2
        env:
          XS_CH2: ${{ hashFiles('gen/x.txt') }}
        run: python pr.py
      - name: wd
        working-directory: t
        env:
          XS_WD1: ${{ hashFiles('a.txt') }}
          XS_WD2: ${{ hashFiles('t/a.txt') }}
        run: python ../pr.py
      - name: comp
        uses: ./.github/actions/ec
        with:
          v: ${{ hashFiles('t/*.txt') }}
      - name: cache
        id: c1
        uses: actions/cache@v4
        with:
          path: t/a.txt
          key: xs-ctx-${{ runner.os }}-${{ github.sha }}-${{ hashFiles('t/**', 'gen/**') }}
      - name: restore lookup
        id: r1
        uses: actions/cache/restore@v4
        with:
          path: t/a.txt
          key: xs-ctx-${{ runner.os }}-${{ github.sha }}-${{ hashFiles('t/**', 'gen/**') }}
          restore-keys: xs-ctx-${{ runner.os }}-${{ github.sha }}-
          lookup-only: true
      - name: save
        id: s1
        uses: actions/cache/save@v4
        with:
          path: t/b.txt
          key: xs-ctxs-${{ runner.os }}-${{ github.sha }}-${{ hashFiles('t/b.txt') }}
      - name: outs
        env:
          XS_C1_HIT: ${{ steps.c1.outputs.cache-hit }}
          XS_R1_HIT: ${{ steps.r1.outputs.cache-hit }}
          XS_R1_PK: ${{ steps.r1.outputs.cache-primary-key }}
          XS_R1_MK: ${{ steps.r1.outputs.cache-matched-key }}
          XS_KEYHASH: ${{ hashFiles('t/**', 'gen/**') }}
        run: python pr.py
  later:
    needs: ctx
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - run: mkdir -p t && printf 't/b.txt\n' > t/b.txt
        shell: bash
      - name: restore saved
        id: r2
        uses: actions/cache/restore@v4
        with:
          path: t/b.txt
          key: xs-ctxs-${{ runner.os }}-${{ github.sha }}-${{ hashFiles('t/b.txt') }}
      - name: restore prefix
        id: r3
        uses: actions/cache/restore@v4
        with:
          path: t/a.txt
          key: xs-ctx-${{ runner.os }}-${{ github.sha }}-nomatch
          restore-keys: |
            xs-ctx-${{ runner.os }}-${{ github.sha }}-
      - name: outs
        env:
          XS_R2_HIT: ${{ steps.r2.outputs.cache-hit }}
          XS_R2_MK: ${{ steps.r2.outputs.cache-matched-key }}
          XS_R3_HIT: ${{ steps.r3.outputs.cache-hit }}
          XS_R3_MK_SET: ${{ steps.r3.outputs.cache-matched-key != '' }}
          XS_R3_FILE: ${{ hashFiles('t/a.txt') }}
        run: python pr.py
  planted:
    runs-on: ubuntu-latest
    steps:
      - run: exit 5
'''

ACT = r'''name: ec
inputs:
  v:
    required: true
runs:
  using: composite
  steps:
    - shell: bash
      env:
        XS_COMP_IN: ${{ inputs.v }}
        XS_COMP_IN2: ${{ hashFiles('t/a.txt') }}
      run: python pr.py
'''


def ctx():
    write('xs-ctx', {'.github/workflows/ctx.yml': CTX, '.github/actions/ec/action.yml': ACT, 'pr.py': PR})



def minfx(name, mk, cases, extra=''):
    """One step per case: (id, [args]) or (id, [args], 'Linux'|'Windows')."""
    lines = [HEAD.format(job='m').rstrip('\n'), '      - run: python mk.py']
    for cs in cases:
        cid, args = cs[0], cs[1]
        cond = 'always()' + (f" && runner.os == '{cs[2]}'" if len(cs) > 2 else '')
        lines.append(f'      - name: {cid}\n        id: {cid}\n        if: {cond}\n        continue-on-error: true\n        env:\n'
                     f'          XS_{cid.upper()}: {yq(expr(args))}\n        run: python pr.py')
    lines.append(extra.rstrip('\n')) if extra else None
    lines += outcomes([cs[0] for cs in cases], 'all')
    lines.append("  planted:\n    runs-on: ubuntu-latest\n    steps:\n      - run: exit 6")
    write(name, {'.github/workflows/m.yml': '\n'.join(lines) + '\n', 'mk.py': mk, 'pr.py': PR})


MKHEAD = """import os
WIN = os.name == 'nt'
def w(p):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    open(p, 'wb').write((p + '\\n').encode())
"""


def mins():
    minfx('xs-min-astral', MKHEAD + "for n in ['\U0001F600.txt', 'a.txt', 'ab.txt', '\U0001F600\U0001F600.txt']:\n    w('u/' + n)\n",
          [('a01', ['u/?.txt']), ('a02', ['u/??.txt']), ('a03', ['u/[\U0001F600].txt']), ('a04', ['u/[!a].txt']),
           ('a05', ['u/????.txt']), ('a06', ['u/\U0001F600.txt'])])
    minfx('xs-min-tilde', MKHEAD + "w('~/a.txt')\nw('t/a.txt')\n",
          [('h01', ['~/a.txt']), ('h02', ['~/a.txt', 't/a.txt']), ('h03', ['**/a.txt'])])
    minfx('xs-min-linkpfx', MKHEAD + """w('real/c.txt')
w('real/sub/d.txt')
os.makedirs('l', exist_ok=True)
if WIN:
    import _winapi
    _winapi.CreateJunction(os.path.abspath('real'), os.path.abspath('l/ld'))
else:
    os.symlink('../real', 'l/ld')
""", [('l01', ['l/ld/c.txt']), ('l02', ['l/ld/sub/d.txt']), ('l03', ['l/ld/sub']), ('l04', ['l/ld/*.txt']),
      ('l05', ['--follow-symbolic-links', 'l/**']), ('l06', ['--follow-symbolic-links', 'l/ld/c.txt'])])
    minfx('xs-min-perm', MKHEAD + """w('p/ok.txt')
w('p/perm/x.txt')
if not WIN:
    os.chmod('p/perm', 0)
""", [('q01', ['p/ok.txt'], 'Linux'), ('q02', ['p/**'], 'Linux'), ('q03', ['p/perm/x.txt'], 'Linux'),
      ('q04', ['**/ok.txt'], 'Linux')],
          extra="      - name: restore\n        if: always() && runner.os == 'Linux'\n        run: chmod -R 755 p")
    minfx('xs-min-badclass', MKHEAD + """for n in ['!.txt', '^.txt', 'a.txt', ']x.txt', 'q.txt', '_.txt', '-.txt']:
    w('r/' + n)
if not WIN:
    w('w/tr\\\\')
""", [('r01', ['r/[!].txt']), ('r02', ['r/[^].txt']), ('r03', ['r/[!]]x.txt']), ('r04', ['r/[A-z].txt']),
      ('r05', ['r/[Z-a].txt']), ('r06', ['r/[-a].txt']), ('r07', ['r/[]x].txt']), ('r08', ['r/[q-q].txt']),
      ('r09', ['r/[_-_].txt']), ('e01', ['w/tr\\\\'], 'Linux'), ('e02', ['w/tr\\'], 'Linux'),
      ('e03', ['r/a.txt\\'], 'Linux')])
    minfx('xs-min-rootdir', MKHEAD + "w('top.txt')\nw('d/f.txt')\n",
          [('g01', ['**/', '!.git', '!.github']), ('g02', ['**/', '!**/.git/**', '!.github/**', '!*.py']),
           ('g03', ['d/**/']), ('g04', ['top.txt', '!**/'])])
    minfx('xs-min-trim', MKHEAD + "w('t/a.txt')\nw('t/b.txt')\n",
          [('u01', [jx('﻿t/a.txt')]), ('u02', [jx('t/a.txt\u0085')]), ('m01', [jx('t/a.txt\rt/b.txt')]),
           ('p01', [jx('t/a.txt\u0000')]), ('p02', [jx('t/a.txt\u0000t/b.txt')])])
    minfx('xs-min-dots', MKHEAD + "w('t/a.txt')\n",
          [('d01', ['t/[.][.]/a.txt']), ('d02', ['t/[.]/a.txt']), ('d03', ['t/\\.\\./a.txt'], 'Linux'), ('d04', ['t/sub/../a.txt'])])
    minfx('xs-min-winfold', MKHEAD + """for n in ['\u212a.txt', '\u0130.txt', '\u1e9e.txt']:
    w('f/' + n)
for n in ['\u00df.txt', 'ss.txt']:
    w('g/' + n)
for n in ['z.txt', '\u0131.txt', '\U0001F600.txt', '\ue000.txt']:
    w('o/' + n)
w('t/a.txt')
""", [('f01', ['f/k.txt']), ('f02', ['f/i.txt']), ('f03', ['f/ß.txt']), ('f04', ['g/ß.txt', 'g/ss.txt']),
      ('o01', ['o/*']), ('w01', ['t/a.txt::$DATA'])])


if __name__ == '__main__':
    fuzz1()
    big()
    ctx()
    mins()
