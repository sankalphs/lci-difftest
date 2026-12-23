#!/usr/bin/env python3
"""NX: random workflows around one matrix call or nested call.   nx_gen.py <seed> <fixture> [files]
Each job prints its needs (results and outputs) and typed inputs as DIFF:: markers. Leg k of a matrix call sleeps 7*k seconds
in each job, so that the leg that ends last is known. No concurrency:, no fail-fast (known differences #1194 to #1197); a caller if:
that the plan can decide is not put above a nested call with a skipped job (#1194)."""
import json, os, random, shutil, sys
seed, fx, N = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 12
assert fx.startswith('nx-')
R, q = random.Random(seed), json.dumps
B = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fixtures', fx, '.github', 'workflows')
os.makedirs(B, exist_ok=True)
for f in os.listdir(B): os.remove(os.path.join(B, f))
open(os.path.join(B, '..', '..', 'difftest.json'), 'w').write('{"lci_args": ["--parallel", "8"]}\n')
PRINT = '''echo "DIFF::n=$(echo "$N" | python3 -c 'import json,sys; print(json.dumps({k:[v["result"],{a:b for a,b in sorted(v["outputs"].items())}] for k,v in sorted((json.load(sys.stdin) or {}).items())}))')"'''


def cond(needs, ins, call):
    c = [None] * 4 + ['always()', '!cancelled()', 'success() || failure()', '!failure()', 'failure()', 'always() && !failure()', "${{ always() || failure() }}"]
    if needs:
        d = R.choice(needs)
        c += [f"needs.{d}.result == 'success'", f"always() && needs.{d}.result == 'skipped'", f"always() && needs.{d}.outputs.o != ''", f"!cancelled() && needs.{d}.result != 'failure'",
              "always() && !contains(needs.*.result, 'failure')", "failure() && contains(needs.*.result, 'skipped')", f"always() && startsWith(needs.{d}.outputs.o, 'j')",
              f"needs.{d}.outputs.o && always()"]
    if ins:
        c += ['inputs.b', '!inputs.b', 'inputs.n >= 1', "inputs.s == 'v1'", "always() && inputs.n != 1", "inputs.s != 'v0' && !cancelled()", 'inputs.b && failure()']
    return R.choice(c)


def job(i, prev, ins, lines, leaf_matrix):
    needs = R.sample(prev, min(len(prev), R.choice([0, 1, 1, 1, 2, 3])))
    out = [f'  {i}:']
    if needs: out.append(f'    needs: {q(needs)}')
    c = cond(needs, ins, False)
    if c: out.append(f'    if: {q(c)}')
    if leaf_matrix and R.random() < .25:
        out.append('    strategy: {fail-fast: false, matrix: {z: [0, 1]}}')
        z = '${{ matrix.z }}'
    else: z = ''
    kind = R.choice(['ok'] * 5 + ['fail', 'fail', 'coe', 'legfail'])
    if kind == 'coe': out.append('    continue-on-error: ' + (R.choice(['true', '"${{ inputs.b }}"']) if ins else 'true'))
    if R.random() < .3: out.append('    timeout-minutes: 9')
    ex = {'ok': 'true', 'fail': 'exit 1', 'coe': 'exit 1', 'legfail': "exit ${{ inputs.n == 1 && 1 || 0 }}" if ins else ('exit ${{ matrix.z }}' if z else 'true')}[kind]
    o = R.choice([f'j{i}' + ('-${{ inputs.s }}' if ins else '') + z, f'j{i}' + z, '${{ inputs.b && 1 || null }}' if ins else 'c', "${{ needs.%s.outputs.o }}+" % needs[0] if needs else 'k'])
    out += ['    runs-on: ubuntu-latest', '    outputs: {o: "${{ steps.s.outputs.o }}"}', '    env: {N: "${{ toJSON(needs) }}"' + (', I: "${{ toJSON(inputs.s) }} ${{ toJSON(inputs.b) }} ${{ toJSON(inputs.n) }}"' if ins else '') + '}',
            '    steps:', '      - run: |', '          ' + PRINT]
    if ins: out += ['          echo "DIFF::i=$I"', '          sleep ${{ inputs.w }}']
    if z: out.append(f'          sleep $(( {z} * 7 ))')
    out += [f'      - {{id: s, run: {q("echo " + q("o=" + o) + " >> $GITHUB_OUTPUT")}}}', f'      - {{run: {q(ex)}}}']
    lines += out


def outputs(ids):
    a, b = R.choice(ids), R.choice(ids)
    return ['    outputs:', f'      o: {{value: "${{{{ jobs.{a}.outputs.o }}}}"}}', f'      r: {{value: "${{{{ jobs.{a}.result }}}} ${{{{ jobs.{b}.result }}}} ${{{{ join(jobs.*.result) }}}}"}}',
            f'      f: {{value: "${{{{ jobs.{b}.outputs.o || inputs.s }}}}"}}', '      s: {value: "${{ inputs.s }}"}']


INS = '    inputs: {s: {type: string, default: v9}, b: {type: boolean, default: false}, n: {type: number, default: 0}, w: {type: number, default: 0}}'


def callee(path, depth, leaf_matrix):
    lines, ids = ['jobs:'], []
    nested = False
    for k in range(R.randint(2, 4)):
        i = 'abcdef'[k]
        if depth and R.random() < .5:
            nested = True
            sub = f'{path}{i}.yml'
            mx = R.random() < .4
            callee(f'{path}{i}', 0 if mx else depth - 1, not mx)
            call(i, sub, ids, True, mx, lines)
        else: job(i, ids, True, lines, leaf_matrix)
        ids.append(i)
    open(f'{B}/{path}.yml', 'w').write('\n'.join(['on:', '  workflow_call:', INS] + outputs(ids) + lines) + '\n')


def call(i, sub, prev, ins, mx, lines):
    needs = R.sample(prev, min(len(prev), R.choice([0, 1, 1, 2])))
    lines.append(f'  {i}:')
    if needs: lines.append(f'    needs: {q(needs)}')
    c = cond(needs, ins, True) if needs else None
    if c: lines.append(f'    if: {q(c)}')
    if mx: lines.append('    strategy: {fail-fast: false, matrix: {include: [{s: v0, b: true, n: 0, w: 0}, {s: v1, b: false, n: 1, w: 8}, {s: v2, b: true, n: 2, w: 16}]}}')
    lines.append(f'    uses: ./.github/workflows/{sub}')
    if mx: lines.append('    with: {s: "${{ matrix.s }}", b: "${{ matrix.b }}", n: "${{ matrix.n }}", w: "${{ matrix.w }}"}')
    elif needs: lines.append('    with: {s: "%s", b: %s}' % (R.choice(['x-${{ needs.%s.outputs.o }}' % needs[0], '${{ needs.%s.result }}' % needs[0]]), q(R.choice(["${{ needs.%s.result == 'success' }}" % needs[0], '${{ failure() }}' if False else '${{ !!needs.%s.outputs.o }}' % needs[0]]))))


for w in range(N):
    name, lines, ids = f'w{w:02d}', ['on: push', 'jobs:'], []
    for k in range(R.randint(3, 5)):
        i = 'pqrst'[k]
        if k and R.random() < .6 or k == 1:
            mx = R.random() < .45
            sub = f'_{name}{i}'
            callee(sub, 0 if mx else 2, not mx)
            call(i, sub + '.yml', ids, False, mx, lines)
        else: job(i, ids, False, lines, True)
        ids.append(i)
    lines += ['  rep:', f'    needs: {q(ids)}', '    if: always()', '    runs-on: ubuntu-latest', '    env: {N: "${{ toJSON(needs) }}"}', '    steps:', '      - run: |', '          ' + PRINT]
    open(f'{B}/{name}.yml', 'w').write('\n'.join([f'name: {name}'] + lines) + '\n')
