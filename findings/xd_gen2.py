"""XD round 2: random expression trees (fixtures/xd-fuzz2).

  python findings/xd_gen2.py          writes fixtures/xd-fuzz2 and findings/xd_cases2.json

T*: fully parenthesized random trees (compare, &&, ||, !, contains/startsWith/endsWith/format/join),
    call nesting <= 2 inside the toJSON wrapper. hashFiles is not used (that class is reduced apart).
U*: unparenthesized compare chains of 3 operands (associativity / precedence class).
"""
import json, os, random, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xd_gen as g  # noqa: E402

D = 'fromJSON(env.DOC)'
ATOMS = ["''", "'a'", "'A'", "'0'", "'1'", "'1.0'", "' 1 '", "'abc'", "'ABC'", "'true'", "'null'", "'0x10'",
         "'1e3'", "'.5'", "'_'", "'Z'", "'z'", "'Array'", "'Object'", "'Hello'", "'ell'", "'-'",
         '0', '1', '-1', '1.5', '0.1', '16', '1000', '2', 'true', 'false', 'null', '1e21', '-0.0',
         "fromJSON('[]')", "fromJSON('{}')", "fromJSON('[1,\"a\",null]')", "fromJSON('[\"A\",\"b\"]')",
         f'{D}.n', f'{D}.s', f'{D}.z', f'{D}.t', f'{D}.arr', f'{D}.missing', f'{D}.f', f'{D}.arr[1]',
         f'{D}.objs.*.name', f'{D}.objs.*.v', f'{D}.obj', f'{D}.fl[2]', 'vars.NOPE', 'env.EMPTY', 'env.DOC2']
OPS = ['==', '!=', '<', '>', '<=', '>=']


def tree(r, depth, calls):
    if depth == 0 or r.random() < 0.25:
        return r.choice(ATOMS)
    k = r.random()
    sub = lambda c=calls: tree(r, depth - 1, c)  # noqa: E731
    if k < 0.35:
        return f'({sub()} {r.choice(OPS)} {sub()})'
    if k < 0.6:
        return f"({sub()} {r.choice(['&&', '||'])} {sub()})"
    if k < 0.7:
        return f'!{sub()}' if r.random() < 0.5 else f'!({sub()})'
    if calls >= 2:
        return f'({sub()} {r.choice(OPS)} {sub()})'
    c = calls + 1
    f = r.choice(['contains', 'startsWith', 'endsWith', 'format', 'join', 'join1', 'tojson'])
    if f == 'format':
        return f"format('{{0}}|{{1}}', {sub(c)}, {sub(c)})"
    if f == 'join':
        return f'join({sub(c)}, {sub(c)})'
    if f == 'join1':
        return f'join({sub(c)})'
    if f == 'tojson':
        return f'toJSON({sub(c)})'
    return f'{f}({sub(c)}, {sub(c)})'


def main():
    r = random.Random(7202612)
    cases = {}
    seen = set()
    while len(cases) < 480:
        e = tree(r, r.randint(2, 4), 0)
        if e in seen or e in ATOMS:
            continue
        seen.add(e)
        cases[f'T{len(cases):03d}'] = ('safe', e)
    simple = ['0', '1', '2', '3', 'true', 'false', 'null', "'a'", "'b'", "''", "'1'"]
    n = 0
    while n < 72:
        a, b, c = (r.choice(simple) for _ in range(3))
        e = f'{a} {r.choice(OPS)} {b} {r.choice(OPS)} {c}'
        if e in seen:
            continue
        seen.add(e)
        cases[f'U{n:03d}'] = ('safe', e)
        n += 1
    fz = os.path.join(g.ROOT, 'fixtures', 'xd-fuzz2')
    shutil.rmtree(fz, ignore_errors=True)
    items = list(cases.items())
    files = {'t1': items[:240], 't2': items[240:480], 'u': items[480:]}
    for fname, sel in files.items():
        lines = g.head(fname)
        g.job(lines, fname)
        for i in range(0, len(sel), 12):
            chunk = sel[i:i + 12]
            g.step(lines, [g.env_entry(c, k, e) for c, (k, e) in chunk], f'{chunk[0][0]}-{chunk[-1][0]}')
        g.write(os.path.join(fz, '.github', 'workflows', fname + '.yml'), lines)
    with open(os.path.join(g.ROOT, 'findings', 'xd_cases2.json'), 'w', encoding='utf-8') as f:
        json.dump(cases, f, ensure_ascii=False, indent=0)
    print('cases', len(cases))


if __name__ == '__main__':
    main()
