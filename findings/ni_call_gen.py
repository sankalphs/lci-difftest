#!/usr/bin/env python3
"""Random nested reusable-workflow calls: ni_call_gen.py <seed> <fixture> [max jobs]

Up to 4 levels, needs, if:, outputs and inputs through each level, a matrix on a call only when the called workflow is flat
(ADR 0086). Each job prints its needs, inputs and matrix as a DIFF:: marker. Job names are equal to the job ids.
"""
import json, os, random, shutil, sys
seed, fx = int(sys.argv[1]), sys.argv[2]
MAXJ = int(sys.argv[3]) if len(sys.argv) > 3 else 45
R = random.Random(seed)
B = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fixtures', fx) + '/.github/workflows/'
assert fx.startswith('ni-')
shutil.rmtree(os.path.dirname(os.path.dirname(B[:-1])), ignore_errors=True); os.makedirs(B)
n = {'wf': 0, 'jobs': 0}
q = json.dumps
def cond(needs, called):
    c = [None] * 5 + ['always()', '!cancelled()', 'failure()', 'success() || failure()', '!failure()', '${{ always() && true }}', "github.event_name == 'push'"]
    if needs:
        d = R.choice(needs)
        c += [f"needs.{d}.result == 'success'", f"always() && needs.{d}.result != 'success'", f"always() && needs.{d}.outputs.o != ''", f"needs.{d}.outputs.o == 'v'",
              "always() && contains(needs.*.result, 'failure')", "always() && !contains(needs.*.result, 'skipped')", f"!cancelled() && needs.{d}.outputs.p == 'true'"]
    if called: c += ['inputs.b', '!inputs.b', "inputs.s == 'x'", 'inputs.n > 2', "always() && inputs.s != ''"]
    return R.choice(c)
def workflow(depth, flat):
    called = depth > 0
    name = 'top' if not called else f'w{n["wf"]}'
    if called: n['wf'] += 1
    k = R.randint(2, 3) if called else 5
    out, done = [], []
    for i in range(k):
        jid = 'abcdefgh'[i]
        needs = R.sample(done, min(len(done), R.choice([0, 1, 1, 2])))
        L = [f'  {jid}:']
        if needs: L.append(f'    needs: [{", ".join(needs)}]')
        c = cond(needs, called)
        if c: L.append(f'    if: {q(c)}')
        if not flat and depth < 4 and n['jobs'] < MAXJ and R.random() < (.75 if depth == 0 else .5):
            mat = R.random() < .3
            sub, io = workflow(depth + 1, mat)
            if mat: L += ['    strategy: {fail-fast: %s, max-parallel: 1, matrix: {v: [1, 2, 3]}}' % R.choice(['false', 'true'])]
            L.append(f'    uses: ./.github/workflows/{sub}.yml')
            W = {}
            pick = lambda *a: R.choice([x for x in a if x])
            nd = R.choice(needs) if needs else None
            if R.random() < .7: W['s'] = pick('x', '${{ inputs.s }}y' if called else 'z', f'${{{{ needs.{nd}.outputs.o }}}}' if nd else None, 'm${{ matrix.v }}' if mat else None)
            if R.random() < .7: W['n'] = pick('1', '3', '${{ inputs.n }}' if called else '5', '${{ matrix.v }}' if mat else None)
            if R.random() < .7: W['b'] = pick('true', '${{ !inputs.b }}' if called else 'false', f"${{{{ needs.{nd}.result == 'success' }}}}" if nd else None, '${{ matrix.v == 2 }}' if mat else None)
            if W: L += ['    with:'] + [f'      {a}: {b if a != "s" and "$" not in b else q(b)}' for a, b in W.items()]
        else:
            n['jobs'] += 1
            coe = R.random() < .12; mat = (not flat) and R.random() < .2
            L += ['    runs-on: ubuntu-latest']
            if coe: L.append('    continue-on-error: ' + R.choice(['true', '${{ inputs.b }}' if called else 'true']))
            if mat: L.append('    strategy: {fail-fast: false, max-parallel: 1, matrix: {k: [p, q]}}')
            o = R.choice(['v', '${{ inputs.s }}' if called else 'v', '${{ steps.s.outputs.z }}', f'${{{{ needs.{needs[0]}.outputs.o }}}}+' if needs else 'u'])
            L += ['    outputs:', f'      o: {q(o)}', "      p: \"${{ steps.s.outcome == 'success' }}\"", '    steps:',
                  '      - id: s', '        env:', '          N: ${{ toJSON(needs) }}', '          I: ${{ toJSON(inputs) }}', '        run: |',
                  '          echo "z=z%d" >> $GITHUB_OUTPUT' % R.randint(0, 9),
                  '          echo "DIFF::j=$(jq -Sc . <<<"$N")|$(jq -Sc . <<<"$I")|${{ github.job }}|${{ matrix.k }}|${{ strategy.job-index }}"']
            if R.random() < .2: L.append('          exit ' + ("${{ matrix.k == 'p' && 1 || 0 }}" if mat else str(R.randint(1, 9))))
        out += L; done.append(jid)
    head = f'name: {fx}\non: push\n'
    if called:
        a, b = R.choice(done), R.choice(done)
        head = f'''on:
  workflow_call:
    inputs:
      s: {{type: string, default: ds{depth}}}
      n: {{type: number, default: {depth}}}
      b: {{type: boolean, default: {R.choice(['true', 'false'])}}}
    outputs:
      o: {{value: '${{{{ jobs.{a}.outputs.o }}}}'}}
      p: {{value: '${{{{ jobs.{b}.outputs.p }}}}'}}
      r: {{value: '{"${{ jobs." + b + ".result }}" if not flat else "flat"}'}}
'''
    open(B + name + '.yml', 'w').write(head + 'jobs:\n' + '\n'.join(out) + '\n' + (f'''  zz:
    needs: [{", ".join(done)}]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - env: {{N: '${{{{ toJSON(needs) }}}}'}}
        run: echo "DIFF::end=$(jq -Sc . <<<"$N")"
''' if not called else ''))
    return name, None
workflow(0, False)
print(fx, n)
