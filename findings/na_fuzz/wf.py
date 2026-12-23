"""Build fixtures/<name> with random expressions in the places that the runner evaluates. wf.py <fixture> <seed> <per place> [skip regex]
The oracle only picks expressions that do not fail (a failing one would hide its step); GitHub gives the expected values."""
import json, os, re, shutil, sys
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
import ctx, gen, cmp
ROOT = os.path.dirname(os.path.dirname(D))
Y = lambda s: json.dumps(s, ensure_ascii=False).replace('\x7f', '\\x7f').replace('\u0085', '\\N').replace('\u2028', '\\L').replace('\u2029', '\\P').replace('\ufeff', '\\ufeff')
def yv(v): return Y(v) if isinstance(v, str) else json.dumps(v)
PRE = """    steps:
      - uses: actions/checkout@v4
      - {id: f, continue-on-error: true, run: exit 1}
      - id: st
        shell: python
        env: {O: %s}
        run: |
          import json, os
          with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
              for k, v in json.loads(os.environ['O']): f.write(k + '=' + v + '\\n')
      - {id: zz-3, if: false, run: echo x}
""" % Y(json.dumps(ctx.ST))
JOB = """  %s:
    needs: [sk, src]
    if: always()
    runs-on: ubuntu-latest
    strategy: {matrix: {include: [{%s}]}}
    name: %s
""" 
MXY = ', '.join(k + ': ' + yv(v) for k, v in ctx.MX)
ENVY = '    env:\n' + ''.join('      %s: %s\n' % (k, Y(v)) for k, v in ctx.ENV)
PRINT = """        run: |
          import os
          for k in sorted(os.environ):
              if k[:2] in ('V_', 'W_') or k[:4] == 'INPUT_V_': print('DIFF::' + k + '=' + ascii(os.environ[k]))
"""
BAD = r'\benv(?![.\[])|\benv\[?\*|\benv\.\*|\bjob(?!\.)|github\.event\.repository(?!\.(name|private|topics|fork)\b)|\\uffff'
def pick(seed, n, skip, ok=lambda e, v: True, **kw):
    cs = [c for c in gen.cases(seed, n * 6, **kw) if not re.search(BAD, c['e']) and '\uffff' not in c['e'] and '\x00' not in c['e'] and len(c['e']) < 260 and not (skip and re.search(skip, c['e'], re.S))]
    r = cmp.run(cs)['js']; out = []
    for c in cs:
        o = r[c['id']]
        if not o.get('err') and '\x00' not in o['v'] and '\\u0000' not in o['v'] and ok(c['e'], o['v']): out.append((c['e'], o['v']))
        if len(out) == n: break
    return out
LIT = r"^\W*'(?:[^']|'')*'\W*$"  # an if: that is one literal is read as its text (#104)
prim = lambda e, v: v[:2] == 's:' or v[:3] not in ('x:[', 'x:{')
def steps_env(p, es, ind='      ', per=25, wrap=True):
    s = ''
    for i in range(0, len(es), per):
        s += ind + '- shell: python\n' + ind + '  if: always()\n' + ind + '  env:\n'
        for j, (e, v) in enumerate(es[i:i + per], i):
            s += ind + '    V_%s%04d: %s\n' % (p, j, Y('${{ toJSON(%s) }}' % e))
            if prim(e, v) : s += ind + '    W_%s%04d: %s\n' % (p, j, Y('${{ %s }}' % e if j % 3 else 'a ${{ %s }}${{ %s }}' % (e, es[0][0])))
        s += PRINT.replace('        ', ind + '  ', 1).replace('\n          ', '\n' + ind + '    ')
    return s
def build(name, seed, n, skip=None):
    F = ROOT + '/fixtures/' + name; shutil.rmtree(F, ignore_errors=True); os.makedirs(F + '/.github/workflows'); os.makedirs(F + '/.github/actions/c')
    open(F + '/h.txt', 'w').write('na\n')
    table = {}
    def P(p, k, m=n, ok=prim, **kw):
        es = pick(seed * 100 + k, m, skip, ok, **kw)
        for j, (e, v) in enumerate(es): table['%s%04d' % (p, j)] = e
        return es
    nb = lambda e: 'needs' not in e
    a = P('a', 1, ok=lambda e, v: True); b = P('b', 2); c = P('c', 3); d = P('d', 4, m=n // 2, ok=lambda e, v: prim(e, v) and 'hash' not in e.lower()); i = P('i', 5, m=min(n, 150), ok=lambda e, v: not re.match(LIT, e) and 'hash' not in e.lower())
    j = P('j', 6, m=n // 2, ok=lambda e, v: prim(e, v) and not re.search(r'steps|hashFiles|\benv\b|runner|job', e))
    noj = lambda e, v: not re.search(r'needs|vars|inputs|steps|job', e)
    k = P('k', 7, ok=noj); o = P('o', 8, m=n // 2, ok=lambda e, v: 'hash' not in e.lower() and noj(e, v) and prim(e, v)); q = P('q', 9, m=60, ok=lambda e, v: not re.match(LIT, e) and noj(e, v) and 'hash' not in e.lower())
    open(F + '/.github/workflows/main.yml', 'w').write("on: push\njobs:\n  call:\n    uses: ./.github/workflows/callee.yml\n    with: {%s}\n" % ', '.join(x + ': ' + yv(v) for x, v in ctx.INP))
    ty = lambda v: 'boolean' if isinstance(v, bool) else 'number' if isinstance(v, (int, float)) else 'string'
    w = "on:\n  workflow_call:\n    inputs: {%s}\njobs:\n" % ', '.join('%s: {type: %s}' % (x, ty(v)) for x, v in ctx.INP)
    w += "  sk: {if: false, runs-on: ubuntu-latest, steps: [{run: echo x}]}\n  src:\n    runs-on: ubuntu-latest\n    outputs:\n" + ''.join('      %s: %s\n' % (x, Y(v)) for x, v in ctx.OUT) + "    steps: [{run: echo x}]\n"
    J = lambda id: JOB % (id, MXY, id) + ENVY
    w += J('envs') + PRE + steps_env('a', a)
    w += J('runs') + PRE
    for x in range(0, len(b), 25):
        w += "      - if: always()\n        run: |\n          cat > r.txt <<'NAEOF'\n" + ''.join('          @%04d=${{ toJSON(%s) }}|${{ %s }}\n' % (y, e.replace('\n', ' ').replace('\t', ' '), e.replace('\n', ' ').replace('\t', ' ')) for y, (e, _) in enumerate(b[x:x + 25], x)) + "          NAEOF\n          python3 -c 'import re;[print(\"DIFF::V_b\"+t[:4]+\"=\"+ascii(t[5:])) for t in re.split(r\"^@(?=\\d{4}=)\", open(\"r.txt\",encoding=\"utf-8\").read(), flags=re.M)[1:]]'\n"
    w += J('withs') + PRE
    for x in range(0, len(c), 25):
        w += "      - uses: ./.github/actions/p\n        if: always()\n        with:\n" + ''.join('          v_c%04d: %s\n' % (y, Y('${{ %s }}' % e if y % 2 else '${{ toJSON(%s) }}' % e)) for y, (e, _) in enumerate(c[x:x + 25], x))
    w += J('ifs') + PRE
    for y, (e, _) in enumerate(i): w += "      - {id: i%04d, if: %s, run: 'true'}\n" % (y, Y(('always() && (%s)' if y % 2 else '${{ always() && (%s) }}') % e if y % 4 < 2 else ('${{ %s }}' if y % 4 == 2 else '%s') % e if e.strip() else 'true'))
    w += "      - if: always()\n        shell: python\n        env:\n" + ''.join('          V_i%04d: ${{ steps.i%04d.outcome }}\n' % (y, y) for y in range(len(i))) + PRINT
    w += J('outs').replace('    env:\n', '    outputs:\n' + ''.join('      d%04d: %s\n' % (y, Y('${{ %s }}' % e if y % 2 else '${{ toJSON(%s) }}' % e)) for y, (e, _) in enumerate(d)) + '    env:\n', 1) + PRE
    w += "  outp:\n    needs: outs\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n      - shell: python\n        env:\n" + ''.join('          V_d%04d: ${{ needs.outs.outputs.d%04d }}\n' % (y, y) for y in range(len(d))) + PRINT
    jj = J('jenv').replace(ENVY, ENVY + ''.join('      V_j%04d: %s\n' % (y, Y('${{ %s }}' % e if y % 2 else '${{ toJSON(%s) }}' % e)) for y, (e, _) in enumerate(j)))
    w += jj + "    steps:\n      - shell: python\n" + PRINT
    w += J('comp') + PRE + "      - {id: c, if: always(), uses: ./.github/actions/c}\n      - if: always()\n        shell: python\n        env:\n" + ''.join('          V_o%04d: ${{ steps.c.outputs.o%04d }}\n' % (y, y) for y in range(len(o))) + PRINT
    open(F + '/.github/workflows/callee.yml', 'w').write(w)
    act = "name: c\noutputs:\n" + ''.join('  o%04d: {value: %s}\n' % (y, Y('${{ %s }}' % e if y % 2 else '${{ toJSON(%s) }}' % e)) for y, (e, _) in enumerate(o)) + "runs:\n  using: composite\n  steps:\n" + steps_env('k', k, '    ')
    for y, (e, _) in enumerate(q): act += "    - {id: q%04d, shell: bash, if: %s, run: 'true'}\n" % (y, Y(('%s' if y % 2 else '${{ %s }}') % e if e.strip() else 'true'))
    act += "    - if: always()\n      shell: python\n      env:\n" + ''.join('        V_q%04d: ${{ steps.q%04d.outcome }}\n' % (y, y) for y in range(len(q))) + PRINT.replace('\n  ', '\n').replace('        run', '      run', 1)
    open(F + '/.github/actions/c/action.yml', 'w').write(act)
    os.makedirs(F + '/.github/actions/p')
    open(F + '/.github/actions/p/action.yml', 'w').write("name: p\ninputs:\n" + ''.join('  v_c%04d: {}\n' % y for y in range(len(c))) + "runs:\n  using: composite\n  steps:\n    - shell: python\n      env: {I: '${{ toJSON(inputs) }}'}\n      run: |\n        import os, json\n        for k, v in sorted(json.loads(os.environ['I']).items()):\n            if v: print('DIFF::V_' + k[2:] + '=' + ascii(v))\n")
    json.dump(table, open(F + '/table.json', 'w'), ensure_ascii=False, indent=0)
    print(name, len(table), 'cases', {f: os.path.getsize(F + '/.github/' + f) for f in ('workflows/callee.yml', 'actions/c/action.yml')})
if __name__ == '__main__': build(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else None)
