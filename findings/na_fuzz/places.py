"""Fixture na-places: contexts as input (matrix scalars, typed call inputs, odd output names, strategy/job/runner/github.event) and the job level places."""
import json, os, shutil, sys
D = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(D)); sys.path.insert(0, D)
from wf import Y, PRINT
F = ROOT + '/fixtures/na-places'; shutil.rmtree(F, ignore_errors=True); os.makedirs(F + '/.github/workflows'); T = {}
OPS = ["{x}", "toJSON({x})", "{x} == 1", "{x} == true", "{x} == ''", "{x} == null", "format('<{{0}}>', {x})", "contains({x}, '1')", "contains(fromJSON('[1,true,null,\"x\",0.5]'), {x})", "{x} && 'T' || 'F'", "startsWith({x}, '0')", "{x} < 2", "{x} >= '1'", "join({x}, '-')", "{x} == '1.10'", "!{x}", "toJSON({x} || 'dflt')", "toJSON({x}.a)", "toJSON({x}[0])", "toJSON({x}.*)"]
def env(pre, xs, skip=()):
    s = ''
    for i, x in enumerate(xs):
        for j, o in enumerate(OPS):
            k = '%s%02d_%02d' % (pre, i, j); e = o.format(x=x)
            if k in skip: continue
            T[k] = e; s += '          V_%s: %s\n' % (k, Y('${{ %s }}' % (e if j else 'toJSON(format(\'{0}\', %s))' % x)))
    return s
SC = ['1', '1.0', '1.10', '01', '0x1F', '0o17', '1_000', '1e3', '-0', '+1', '.5', '5.', 'true', 'True', 'yes', 'on', '~', 'null', 'Null', "''", '"1.10"', "'true'", '!!str 1.10', '2024-01-02', '2024-01-02T03:04:05Z', '12:30:45', '.inf', '-.INF', '.nan', '[1, 1.10, x]', '{a: 1.0, A2: ~}', '9007199254740993', '1e400', '"\\u00e9\\t\\n"', '|-\n          a\n          b', '1.', '=', '<<x', '!!float 1', '[]', '{}', '[[1], {a: [2]}]', 'NO', '0777', '- 1' and "'- 1'"]
w = 'on: push\njobs:\n'
for a in range(0, len(SC), 12):
    w += '  mx%d:\n    runs-on: ubuntu-latest\n    strategy:\n     matrix:\n      include:\n      - z: z\n' % a + ''.join('        s%d: %s\n' % (i, SC[i]) for i in range(a, min(a + 12, len(SC)))) + '    name: mx%d\n    steps:\n      - shell: python\n        env:\n' % a + env('m%d' % (a // 12), ['matrix.s%d' % i for i in range(a, min(a + 12, len(SC)))]) + PRINT
open(F + '/.github/workflows/matrix.yml', 'w').write(w)
# matrix from a job output, odd names
JS = '{"include":[{"i":1,"f":1.10,"s":"1.10","b":true,"n":null,"e":"","a":[1,{"a":2}],"o":{"a":{"b":1}},"Up":"x","x-y":"d","_u":1e3,"big":12345678901234567890,"neg":-0.0,"uni":"\\u00e9\\ud83d\\ude00","1":"digit"}]}'
w = "on: push\njobs:\n  src:\n    runs-on: ubuntu-latest\n    outputs: {m: '${{ steps.g.outputs.m }}', _o: u, o-x: d, UP: up, multi: '${{ steps.g.outputs.multi }}'}\n    steps:\n      - id: g\n        shell: python\n        run: |\n          import os\n          with open(os.environ['GITHUB_OUTPUT'], 'a') as f:\n              f.write('m=' + r'''" + JS + "''' + '\\n')\n              f.write('multi<<E\\n 1 \\n\\n2\\nE\\n')\n"
w += "  t:\n    needs: src\n    name: t\n    strategy: {matrix: '${{ fromJSON(needs.src.outputs.m) }}'}\n    runs-on: ubuntu-latest\n    steps:\n      - id: odd_-x\n        shell: python\n        run: |\n          import os\n          with open(os.environ['GITHUB_OUTPUT'], 'a') as f:\n              for l in ['a.b=1', 'a b=2', '1x=3', 'K=4', 'k=5', 'x-y=6', '\\u00e9=7', ' lead= 8 ', 'emp=', 'eq==9=', \"q'q=10\", 'a/b=11', '*=12', 'true=13', '[0]=14']: f.write(l + '\\n')\n      - shell: python\n        env:\n"
odd = ["steps.odd_-x.outputs['a.b']", "steps.odd_-x.outputs['a b']", "steps.odd_-x.outputs['1x']", 'steps.odd_-x.outputs.K', 'steps.ODD_-X.outputs.k', 'steps.odd_-x.outputs.x-y', "steps.odd_-x.outputs['\u00e9']", "steps.odd_-x.outputs['\u00c9']", "steps.odd_-x.outputs[' lead']", 'steps.odd_-x.outputs.lead', 'steps.odd_-x.outputs.eq', "steps.odd_-x.outputs['q''q']", "steps.odd_-x.outputs['*']", 'steps.odd_-x.outputs.true', "steps.odd_-x.outputs['[0]']", 'needs.src.outputs.multi', 'needs.src.outputs._o', 'needs.src.outputs.O-X', 'needs.src.outputs.up']
w += env('j', ['matrix.' + x for x in 'i f s b n e a o Up up x-y _u big neg uni'.split()] + ["matrix['1']", 'matrix[1]']) + PRINT + '      - shell: python\n        env:\n' + env('o', odd) + PRINT
ctxs = ['strategy.fail-fast', 'strategy.job-index', 'strategy.job-total', 'strategy.max-parallel', 'job.status', 'runner.os', 'runner.arch', 'github.event.forced', 'github.event.created', 'github.event.head_commit.message', 'github.event.commits', 'github.event.pull_request.number', 'github.ref_type', 'github.run_attempt', 'github.event.base_ref', 'github.actor.x', 'vars.NOPE', 'secrets.NOPE', 'job.container.id', 'job.services.x.ports', 'github.head_ref', 'github.ref_protected']
w += '      - shell: python\n        env:\n' + env('c', ctxs) + PRINT
open(F + '/.github/workflows/needs.yml', 'w').write(w)
# typed call inputs
ty = [('string', v) for v in ('1', '1.10', 'true', "''", "'${{ 1.50 }}'", "'${{ true }}'", "'${{ null }}'", "'${{ github.ref != 1 }}'")] + [('number', v) for v in ('1', '1.10', '1e3', "'${{ 1.50 }}'", "'${{ fromJSON(''7'') }}'", '-0.5')] + [('boolean', v) for v in ('true', 'false', "'${{ 1 == 1 }}'", "'${{ github.ref == 1 }}'")]
c = 'on:\n  workflow_call:\n    inputs:\n' + ''.join('      i%d: {type: %s}\n' % (i, t) for i, (t, _) in enumerate(ty)) + "      ds: {type: string}\n      dn: {type: number}\n      db: {type: boolean}\n      es: {type: string, default: '${{ github.event_name }}-${{ 1.50 }}'}\n      en: {type: number, default: '${{ 5 }}'}\n      eb: {type: boolean, default: '${{ 1 == 1 }}'}\n    outputs: {o: {value: '${{ toJSON(inputs) }}'}}\njobs:\n  p:\n    runs-on: ubuntu-latest\n    steps:\n      - shell: python\n        env:\n"
c += env('i', ['inputs.i%d' % i for i in range(len(ty))] + ['inputs.ds', 'inputs.dn', 'inputs.db', 'inputs.es', 'inputs.en', 'inputs.eb']) + PRINT
for i, n in enumerate(['inputs.i%d' % i for i in range(len(ty))] + ['inputs.ds', 'inputs.dn', 'inputs.db', 'inputs.en', 'inputs.eb']): c += "  f%d: {if: '${{ %s }}', runs-on: ubuntu-latest, steps: [{run: 'echo \"DIFF::V_ft%d=ran\"'}]}\n" % (i, n, i)
open(F + '/.github/workflows/typed.yml', 'w').write(c); open(F + '/.github/workflows/call.yml', 'w').write('on: push\njobs:\n  c:\n    uses: ./.github/workflows/typed.yml\n    with:\n' + ''.join('      i%d: %s\n' % (i, v) for i, (_, v) in enumerate(ty)))
# job level places
w = """run-name: "r ${{ join(github.event.commits.*.id, '') == github.sha && format('{0}|{1}', 1.50, true) || fromJSON('[1]')[0] }}"
on: push
concurrency: {group: "g-${{ github.run_id }}-${{ toJSON(1.50) }}-${{ null }}", cancel-in-progress: "${{ github.ref == 'x' }}"}
jobs:
  a:
    runs-on: "${{ fromJSON('[\\"ubuntu-latest\\"]')[github.ref == 'x' && 1 || 0] }}"
    timeout-minutes: "${{ fromJSON('{\\"push\\":5.5}')[github.event_name] || 1 }}"
    continue-on-error: "${{ contains(fromJSON('[\\"push\\"]'), github.event_name) }}"
    container:
      image: "${{ format('{0}:{1}', 'alpine', fromJSON('{\\"v\\":\\"3.20\\"}').v) }}"
      env: {A: "${{ 1.50 }}", B: "${{ true && '' }}", C: "${{ toJSON(fromJSON('[1.10]')) }}", D: "${{ null }}", E: 1.50, F: 0x1F, G: True}
      options: "${{ github.ref != 'x' && '--env H=opt' || '' }}"
    defaults: {run: {shell: "${{ github.ref != 'x' && 'sh' || 'nope' }}"}}
    steps:
      - {name: "${{ 1.50 }} ${{ null }}|${{ true }}", run: 'for k in A B C D E F G H; do eval "v=\\$$k"; echo "DIFF::V_ct_$k=[$(echo $v)]"; done'}
      - run: exit 3
  b:
    needs: a
    if: always()
    runs-on: {labels: "${{ matrix.r }}"}
    strategy: {fail-fast: "${{ github.ref == 'x' }}", max-parallel: "${{ fromJSON('2') }}", matrix: {r: ["${{ (github.ref != 'x' && 'ubuntu-latest') || 'nope' }}"], n: ["${{ 1.50 }}", "${{ fromJSON('1.50') }}", 1.50, "${{ '1.50' }}"], exclude: [{n: "${{ 'none' }}"}]}}
    steps: [{run: 'echo "DIFF::V_b_${{ strategy.job-index }}=${{ needs.a.result }} ${{ toJSON(matrix.n) }} ${{ strategy.fail-fast }} ${{ strategy.max-parallel }} ${{ strategy.job-total }}"'}]
"""
open(F + '/.github/workflows/job.yml', 'w').write(w)
open(F + '/.github/workflows/excl.yml', 'w').write('''on: push
jobs:
  e:
    runs-on: "${{ matrix.r }}"
    strategy: {matrix: {r: [ubuntu-latest], n: [1.5], exclude: [{n: "${{ '1.50' }}"}]}}
    steps: [{run: 'echo "DIFF::V_e=ran"'}]
  f:
    needs: e
    if: always()
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::V_f=${{ needs.e.result }}"'}]
''')
json.dump(T, open(F + '/table.json', 'w'), ensure_ascii=False)
