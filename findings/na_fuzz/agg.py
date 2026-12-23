"""Fixture na-agg: thousands of numbers, number texts, letter pairs and characters in few long expressions, on the runner (step env) and on the server (matrix)."""
import json, os, random, shutil, struct, sys, unicodedata
D = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(D)); sys.path.insert(0, D)
from wf import Y
r = random.Random(77); q = lambda s: "'" + s.replace("'", "''") + "'"
def num():
    k = r.random()
    if k < .3:
        while True:
            x = struct.unpack('d', struct.pack('Q', r.getrandbits(64)))[0]
            if x == x and abs(x) not in (float('inf'),): return repr(x)
    if k < .45: return repr(r.uniform(-1, 1) * 10 ** r.randint(-8, 22))
    if k < .6: return '%d.%s5' % (r.randint(0, 10 ** r.randint(1, 13)), ''.join(r.choice('0123456789') for _ in range(r.randint(0, 6))))
    if k < .7: d = r.randint(1, 14); return str(r.randint(10 ** (d - 1), 10 ** d - 1)) + '.' + ''.join(r.choice('0123456789') for _ in range(15 - d)) + r.choice(['5', '50', '4999999999', '5000000001', '45', '95'])
    if k < .85: return str(r.choice([-1, 1]) * r.randint(10 ** r.randint(8, 30), 10 ** 31))
    if k < .92: return '%d%s%s%d' % (r.randint(1, 99), r.choice('eE'), r.choice(['', '+', '-']), r.randint(0, 300))
    return str(r.randint(2 ** 53 - 5, 2 ** 53 + 5) * 2 ** r.randint(0, 11) + r.randint(-3, 3))
def chunks(items, sep, limit=20000, m=10 ** 9):
    out, cur, n = [], [], 0
    for x in items:
        if n + len(x) + len(sep) > limit or len(cur) >= m: out.append(cur); cur, n = [], 0
        cur.append(x); n += len(x) + len(sep)
    return out + [cur]
def fmt(args): return 'format(' + ', '.join([q(' '.join('{%d}' % i for i in range(len(args))))] + args) + ')'
E = {}; T = {}
def add(k, mk, items, sep=',', **kw):
    for i, c in enumerate(chunks(items, sep, **kw)): E['%s%02d' % (k, i)] = mk([x for x in c]); T['%s%02d' % (k, i)] = c
jl = lambda c: 'toJSON(fromJSON(' + q('[' + ','.join(c) + ']') + '))'
add('num', jl, [num() for _ in range(6000)])
add('lit', fmt, [num() for _ in range(1500)], m=250)
def ntext():
    k = r.random(); b = ''.join(r.choice('0123456789') for _ in range(r.randint(1, 4)))
    if k < .2: b = r.choice(['', '+', '-', '--', '+-', '- ']) + b
    elif k < .35: b = r.choice(['', '-', '+']) + r.choice(['0x', '0X', '0o', '0O', '0b', '0', '00', '0x0', '0o0', 'x', '&h', '#']) + ''.join(r.choice('0123456789abcdefABCDEFgG') for _ in range(r.randint(0, 9)))
    elif k < .6: b = r.choice(['', '-', '+']) + r.choice(['', b]) + r.choice(['.', ',', '_', ' ', "'"]) + r.choice(['', b]) + r.choice(['', '', 'e', 'E', 'e+', 'e-', 'd', 'f', 'e1.5', 'e' + b[:2], 'E-' + b[:2]]) + r.choice(['', '', '1'])
    elif k < .7: b = r.choice(['Infinity', '-Infinity', '+Infinity', 'infinity', 'INF', 'inf', '-inf', 'NaN', 'nan', '+NaN', '-NaN', '∞', '-∞', 'null', 'true', '(5)', '5-', '5+', '$5', '5%', '٣', '５', '5\u0660', '1e400', '-1e400', '1e-400', '²', '½', '0x', '0o', '-0', '+0', '-0.0', '1e', '.', '-', '+', 'e5', '.e5'])
    w = lambda: r.choice(['', '', '', ' ', '\t', '\u00a0', '\u3000', '\u200b', '\u2003', '\u1680', '\u180e', '\u202f', '\u205f', '\ufeff', '\u0085', '\u2028', '\n', '\r', '\x0b', '\x0c', '\x1f', '\x00'])
    return w() + b + w()
def tcase(t):
    import subprocess
    s = 'fromJSON(' + q(json.dumps(t)) + ')'
    return s
texts = list(dict.fromkeys(ntext() for _ in range(1500)))
def tmk(c): return 'format(' + ', '.join([q(' '.join('{%d}' % i for i in range(len(c))))] + c) + ')'
import re
def val(t):
    try: return repr(float(t.strip().replace('_', 'x')))
    except Exception: return None
args = []
for t in texts:
    s = tcase(t); v = val(t)
    args += [s + ' == 0', s + ' > 0', s + ' < 0'] + ([s + ' == ' + v] if v and v not in ('inf', '-inf', 'nan') and float(v) != 0 else [s + ' <= 31'])
add('txt', tmk, args, sep=', {123}', m=252)
pairs = []
for o in range(0x80, 0x10000):
    if 0xD800 <= o < 0xE000: continue
    c = chr(o)
    for p in {c.upper(), c.lower(), c.title(), c.casefold(), unicodedata.normalize('NFKC', c)} | ({chr(o ^ 1)} if unicodedata.category(c)[0] == 'L' and (o < 0x590 or 0x1e00 <= o < 0x2000 or 0x2c00 <= o < 0x2e00 or 0xa640 <= o < 0xa800) else set()):
        if len(p) == 1 and p != c and ord(p) != 0: pairs.append((c, p))
print(len(pairs), 'pairs')
add('eq', fmt, [q(a) + '==' + q(b) for a, b in pairs], m=250); add('sw', fmt, ['startsWith(%s, %s)' % (q(a), q(b)) for a, b in pairs], m=250)
add('co', fmt, ['contains(%s, %s)' % (q(a), q(b)) for a, b in pairs], m=250)
let = [chr(o) for o in range(0x20, 0x10000) if not 0xD800 <= o < 0xE000 and unicodedata.category(chr(o)) not in ('Cn', 'Cc', 'Co', 'Cs', 'Zl', 'Zp', 'Cf')]
cased = [c for c in let if c.upper() != c or c.lower() != c] + list('abzABZ_[`{~@^Aa')
add('lt', fmt, ['%s<%s' % (q(r.choice(cased)), q(r.choice(cased if r.random() < .8 else let))) for _ in range(2000)], m=250)
add('esc', lambda c: 'toJSON(fromJSON(' + q('"' + ''.join(c) + '"') + '))', ['\\u%04x' % o for o in list(range(1, 0x3100)) + list(range(0xa640, 0xac00)) + list(range(0xe000, 0xe100)) + list(range(0xf900, 0x10000)) ], sep='', limit=20400)
name = sys.argv[1] if len(sys.argv) > 1 else 'na-agg'
F = ROOT + '/fixtures/' + name; shutil.rmtree(F, ignore_errors=True); os.makedirs(F + '/.github/workflows')
json.dump({}, open(F + '/table.json', 'w')); json.dump({k: v for k, v in T.items()}, open(os.environ['NA'] + '/agg_table.json', 'w'))
PR = """        run: |
          import os, json, hashlib
          for k, v in sorted(os.environ.items()):
              if k[:2] == 'V_': print('DIFF::' + k + '=' + ascii(v))
"""
def wf(ks, kind):
    if kind == 'r':
        s = 'on: push\njobs:\n  r:\n    runs-on: ubuntu-latest\n    steps:\n'
        for i in range(0, len(ks), 6): s += '      - shell: python\n        if: always()\n        env:\n' + ''.join('          V_r%s: %s\n' % (k, Y('${{ %s }}' % E[k])) for k in ks[i:i + 6]) + PR
    else:
        s = 'on: push\njobs:\n'
        for i in range(0, len(ks), 6):
            s += '  s%d:\n    runs-on: ubuntu-latest\n    name: s%d\n    strategy: {matrix: {include: [{i: 1, ' % (i, i) + ', '.join('%s: %s' % (k, Y('${{ %s }}' % E[k])) for k in ks[i:i + 6]) + '}]}}\n    steps:\n      - shell: python\n        env:\n' + ''.join('          V_s%s: ${{ matrix.%s }}\n' % (k, k) for k in ks[i:i + 6]) + PR
    return s
groups = [[k for k in E if k[:-2] in g] for g in (('num', 'lit', 'txt'), ('eq', 'sw'), ('co', 'lt', 'esc'))]
for i, g in enumerate(groups):
    for kind in 'rs':
        if '--' + kind in sys.argv or not any(a in ('--r', '--s') for a in sys.argv): 
            t = wf(g, kind); open(F + '/.github/workflows/%s%d.yml' % (kind, i), 'w').write(t); print(kind, i, len(g), len(t.encode()))
