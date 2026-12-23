"""Fixture na-json: random JSON-like texts for fromJSON on the runner, one step each. jtext.py <fixture> <seed> <jobs> <per job>"""
import json, os, random, shutil, sys
D = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(D)); sys.path.insert(0, D)
from wf import Y
name, seed, J, N = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); r = random.Random(seed)
TOK = ['{', '}', '[', ']', ',', ':', '"a"', "'b'", 'a', '$a', '_x', 'a-b', '1', '-1', '0', '-0', '0x1F', '0X1f', '-0x1', '010', '08', '1e5', '1E+2', '.5', '-.5', '5.', '+1', '1.0', '1_0', 'NaN', '-NaN', 'Infinity', '-Infinity', '+Infinity', 'undefined', 'null', 'NULL', 'true', 'True', 'false', 'nul', 'truex', '/*c*/', '//c\n', '/*', '/', '#c', ';', '(', ')', '\\', 'new Date(1)', 'new', ' ', '\t', '\n', '\r', '\u00a0', '\ufeff', '\u2028', '"\\u0041"', '"\\u00zz"', '"\\u00"', '"\\x41"', '"\\a"', '"\\\'"', "'\\\"'", '"\\\n"', '"\n"', '"\t"', '"', "'", '"é😀"', '"\\ud83d"', '"\\ud83d\\ude00"', '1e400', '-1e400', '1e-400', '99999999999999999999', '1d', '1f', '1L', '0b1', '0o7', '1e', '1e+', '--1', '1-2', '1/2', '2024-01-02', '"2024-01-02T03:04:05Z"', '1,2', '=', '!', '%', '&', '@', '`x`', '...', 'é', '٣']
V = ['1', '"a"', 'null', 'true', '-1.5', '[1]', '{"k":1}', '[]', '{}', '"x y"', '{"a":{"b":[1,2]}}', '[{"a":1},{"b":2}]', '1e3']
def gen(d=2):
    if d == 0 or r.random() < .3: return r.choice(V)
    if r.random() < .5: return '[' + ','.join(gen(d - 1) for _ in range(r.randint(0, 3))) + ']'
    return '{' + ','.join(r.choice(['"a"', '"B"', '"x y"', '""']) + ':' + gen(d - 1) for _ in range(r.randint(0, 3))) + '}'
def text():
    k = r.random()
    if k < .3: return ''.join(r.choice(TOK) for _ in range(r.randint(1, 4)))
    if k < .45: return '[' + ''.join(r.choice(TOK) for _ in range(r.randint(1, 3))) + ']'
    if k < .6: return '{' + r.choice(TOK) + ':' + r.choice(TOK) + r.choice(['', ',', ',"z":1', 'x', ' 1']) + '}'
    s = gen(); n = r.randint(1, 2)
    for _ in range(n):
        i = r.randint(0, len(s)); m = r.random()
        s = s[:i] + r.choice(TOK) + s[i:] if m < .5 else s[:i] + s[i + 1:] if m < .8 else s[:i] + r.choice(TOK) + s[i + 1:]
    return s
seen = []
while len(seen) < J * N:
    t = text()
    if t not in seen and t.strip() and '\x00' not in t: seen.append(t)
F = ROOT + '/fixtures/' + name; shutil.rmtree(F, ignore_errors=True); os.makedirs(F + '/.github/workflows')
q = lambda s: "'" + s.replace("'", "''") + "'"
w = 'on: push\njobs:\n'; T = {}
for j in range(J):
    w += '  j%d:\n    runs-on: ubuntu-latest\n    steps:\n' % j
    for i in range(N):
        t = seen[j * N + i]; k = 'j%d_%03d' % (j, i); T[k] = t
        w += '      - {if: always(), env: {V: %s}, run: "echo \\"DIFF::%s=$(printf %%s \\"$V\\" | tr \'\\\\n\' \'~\')\\""}\n' % (Y('${{ toJSON(fromJSON(%s)) }}' % q(t)), k)
open(F + '/.github/workflows/main.yml', 'w').write(w); json.dump(T, open(F + '/table.json', 'w')); print(len(w))
