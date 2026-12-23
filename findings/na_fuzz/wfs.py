"""Build fixtures/<name>: random expressions in the places that GitHub's server evaluates. wfs.py <fixture> <seed> <per place> [skip regex]"""
import json, os, re, shutil, sys
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
import ctx, gen, cmp
from wf import Y, yv, PRINT, LIT, prim
ROOT = os.path.dirname(os.path.dirname(D))
BAD = r'inputs|vars|github\.event\.repository|needs\.\*|\bneeds(?![.\[])|-0|hash|\\u|\.\*$|\[\*\]$|\uffff'
def pick(seed, n, skip, ok, **kw):
    cs = [c for c in gen.cases(seed, n * 8, True, **kw) if not re.search(BAD, c['e'], re.I) and len(c['e']) < 300 and not (skip and re.search(skip, c['e'], re.S))]
    ds = {c['id'] for c, a, b in cmp.diffs(cs, True)}; r = cmp.run(cs, True)['js']; out = []
    for c in cs:
        o = r[c['id']]
        if not o.get('err') and c['id'] not in ds and '\x00' not in o['v'] and ok(c['e'], o['v']): out.append((c['e'], o['v']))
        if len(out) == n: break
    return out
def build(name, seed, n, skip=None):
    F = ROOT + '/fixtures/' + name; shutil.rmtree(F, ignore_errors=True); os.makedirs(F + '/.github/workflows'); T = {}
    def P(p, k, m, ok):
        es = pick(seed * 100 + k, m, skip, ok, uni=True)
        for j, (e, v) in enumerate(es): T['%s%04d' % (p, j)] = e
        return es
    nn = lambda e, v: 'needs' not in e and prim(e, v)
    m = P('m', 1, n, lambda e, v: True); w = P('w', 2, n, prim); u = P('u', 3, n // 2, prim); a = P('n', 4, 25, lambda e, v: prim(e, v) and '\n' not in v and len(v) < 60 and v.strip() == v and len(v) > 2)
    i = P('i', 5, 60, lambda e, v: not re.match(LIT, e)); g = P('g', 6, 60, nn)
    src = "  sk: {if: false, runs-on: ubuntu-latest, steps: [{run: echo x}]}\n  src:\n    runs-on: ubuntu-latest\n    outputs:\n" + ''.join('      %s: %s\n' % (x, Y(v)) for x, v in ctx.OUT) + "    steps: [{run: echo x}]\n"
    J = "    needs: [sk, src]\n    if: always()\n    runs-on: ubuntu-latest\n"
    s = "on: push\nenv:\n" + ''.join('  V_g%04d: %s\n' % (y, Y('${{ toJSON(%s) }}' % e if y % 2 else '${{ %s }}' % e)) for y, (e, _) in enumerate(g)) + "jobs:\n" + src
    s += "  genv:\n    runs-on: ubuntu-latest\n    steps:\n      - shell: python\n" + PRINT
    for x in range(0, len(m), 100):
        s += "  mx%d:\n%s    name: mx%d\n    strategy: {matrix: {include: [{q: 1, " % (x, J, x) + ', '.join('v%04d: %s' % (y, Y('${{ %s }}' % e if y % 2 else '${{ toJSON(%s) }}' % e)) for y, (e, _) in enumerate(m[x:x + 100], x)) + '}]}}\n    steps:\n      - shell: python\n        env:\n' + ''.join('          V_m%04d: ${{ toJSON(matrix.v%04d) }}\n' % (y, y) for y in range(x, min(x + 100, len(m)))) + PRINT
    s += "  call:\n    needs: [sk, src]\n    if: always()\n    uses: ./.github/workflows/c.yml\n    with:\n" + ''.join('      w%04d: %s\n' % (y, Y('${{ %s }}' % e if y % 3 else 'a ${{ %s }}' % e)) for y, (e, _) in enumerate(w))
    s += "  callp:\n    needs: call\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n      - shell: python\n        env:\n" + ''.join('          V_u%04d: ${{ needs.call.outputs.u%04d }}\n' % (y, y) for y in range(len(u))) + PRINT
    for y, (e, _) in enumerate(a): s += "  n%d:\n%s    name: %s\n    steps: [{run: echo x}]\n" % (y, J, Y('n%d ${{ %s }}.' % (y, e)))
    for y, (e, _) in enumerate(i): s += "  i%04d:\n    needs: [sk, src]\n    if: %s\n    runs-on: ubuntu-latest\n    steps: [{run: echo x}]\n" % (y, Y(('always() && (%s)' if y % 2 else '${{ always() && (%s) }}') % e))
    s += "  sum:\n    needs: [%s]\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n      - shell: python\n        env:\n" % ', '.join('i%04d' % y for y in range(len(i))) + ''.join('          V_i%04d: ${{ needs.i%04d.result }}\n' % (y, y) for y in range(len(i))) + PRINT
    open(F + '/.github/workflows/main.yml', 'w').write(s)
    c = "on:\n  workflow_call:\n    inputs:\n" + ''.join('      w%04d: {type: string}\n' % y for y in range(len(w))) + "    outputs:\n" + ''.join('      u%04d: {value: %s}\n' % (y, Y('${{ %s }}' % re.sub(r'\bneeds\b', 'jobs', e))) for y, (e, _) in enumerate(u)) + "jobs:\n" + src
    c += "  p:\n    runs-on: ubuntu-latest\n    steps:\n      - shell: python\n        env:\n" + ''.join('          V_w%04d: ${{ inputs.w%04d }}\n' % (y, y) for y in range(len(w))) + PRINT
    open(F + '/.github/workflows/c.yml', 'w').write(c); json.dump(T, open(F + '/table.json', 'w'), ensure_ascii=False, indent=0); print(name, len(T), len(s), len(c))
if __name__ == '__main__': build(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else None)
