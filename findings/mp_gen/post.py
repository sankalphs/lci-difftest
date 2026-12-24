import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
# A dependency-free action script. PHASE is main or post.
JS = r'''const fs = require('fs'), path = require('path')
const phase = path.basename(__filename, '.js'), e = process.env
const n = (e.INPUT_NAME || 'none')
console.log(`DIFF::${n}.${phase}.state=${e.STATE_S || ''}|${Object.keys(e).filter(k => /^STATE_/.test(k)).sort()}`)
console.log(`DIFF::${n}.${phase}.status=${e.INPUT_STATUS}|${e.E1 || ''}|${e.LATE || ''}|${e.INPUT_REST || ''}`)
fs.appendFileSync('order.txt', `${n}.${phase} `)
console.log(`DIFF::order.${n}.${phase}=` + fs.readFileSync('order.txt', 'utf8').trim())
if (phase === 'main') { fs.appendFileSync(e.GITHUB_STATE, `S=state of ${n}\n`); console.log(`::save-state name=old::${n}`); fs.appendFileSync(e.GITHUB_OUTPUT, `out=${n}\n`) }
else { fs.appendFileSync(e.GITHUB_ENV, `LATE=${n}\n`); fs.appendFileSync(e.GITHUB_OUTPUT, `out=post-${n}\n`); fs.appendFileSync(e.GITHUB_STATE, `S=changed\n`); fs.appendFileSync(e.GITHUB_STEP_SUMMARY, `post ${n}\n`) }
if ((e.INPUT_FAIL || '').split(',').includes(phase)) { console.log(`::error::${n} fails in ${phase}`); process.exitCode = 1 }
'''
YML = '''name: {n}
description: d
inputs:
  name: {{ default: unnamed }}
  status: {{ default: '${{{{ job.status }}}}' }}
  fail: {{ default: '' }}
  rest: {{ default: '${{{{ github.ref_type }}}}' }}
outputs: {{ out: {{ description: x }} }}
runs:
  using: node24
  main: dist/main.js
  post: dist/post.js
{extra}'''


def act(n, extra=''):
    return {f'{n}/action.yml': YML.format(n=n, extra=extra), f'{n}/dist/main.js': JS, f'{n}/dist/post.js': JS}


CO = '- uses: actions/checkout@v5\n'
F = {}
F.update(act('act')); F.update(act('iffail', "  post-if: failure()\n")); F.update(act('ifok', "  post-if: success()\n"))
F.update(act('ifenv', "  post-if: env.WANT == 'yes'\n")); F.update(act('ifsteps', "  post-if: steps.x.outcome == 'failure' || steps.p.outputs.out == 'p'\n"))
F.update(act('ifin', "  post-if: inputs.name == 'in1'\n")); F.update(act('ifcancel', "  post-if: '!cancelled()'\n")); F.update(act('ifhash', "  post-if: hashFiles('act/action.yml') != ''\n"))
F.update(act('ifrunner', "  post-if: runner.os == 'Linux' && github.event_name == 'push' && job.status == 'failure'\n")); F.update(act('iffalse', "  post-if: 'false'\n"))
F.update(act('ifbool', "  post-if: false\n")); F.update(act('ifmatrix', "  post-if: matrix.v == 1 && strategy.job-total == 2\n"))
F.update(act('pre', "  pre: dist/pre.js\n  pre-if: always()\n")); F['pre/dist/pre.js'] = JS
F.update(act('prebad', "  pre: dist/missing.js\n"))
F.update(act('iferr', "  post-if: fromJSON('x').y\n")); F.update(act('ifsecret', "  post-if: secrets.X == ''\n"))
F['nopost/action.yml'] = YML.format(n='nopost', extra='').replace('dist/post.js', 'dist/gone.js'); F['nopost/dist/main.js'] = JS
F['comp/action.yml'] = '''name: comp
description: d
inputs: { name: { default: c }, fail: { default: '' }, status: { default: '${{ job.status }}' } }
outputs: { out: { description: o, value: '${{ steps.a.outputs.out }}-${{ steps.b.outputs.out }}' } }
runs:
  using: composite
  steps:
    - uses: ./act
      id: a
      with: { name: '${{ inputs.name }}-a', status: '${{ inputs.status }}' }
    - uses: ./iffail
      id: b
      env: { E1: '${{ steps.a.outputs.out }}' }
      with: { name: '${{ inputs.name }}-b', fail: '${{ inputs.fail }}' }
    - uses: ./act
      if: always()
      with: { name: '${{ inputs.name }}-c' }
    - run: echo "LATE=from-comp" >> $GITHUB_ENV
      if: always()
      shell: bash
'''
J = {}
J['order'] = 'steps:\n  ' + CO + '''  - uses: ./act
    id: p
    with: { name: p }
  - uses: ./act
    id: q
    env: { E1: one }
    with: { name: q, status: 'x${{ job.status }}' }
  - uses: ./act
    with: { name: r, fail: post }
  - uses: ./act
    continue-on-error: true
    with: { name: s, fail: 'main,post' }
  - uses: ./iffail
    with: { name: f1 }
  - uses: ./ifok
    with: { name: f2 }
  - uses: ./act
    if: false
    with: { name: never }
  - run: echo "DIFF::outs=${{ steps.p.outputs.out }} ${{ steps.q.outputs.out }}"; echo LATE=main >> $GITHUB_ENV
'''
J['ifs'] = '''strategy: { fail-fast: false, matrix: { v: [1, 2] } }
steps:
  ''' + CO + ''.join(f'  - uses: ./{a}\n    id: {i}\n    with: {{ name: {i} }}\n' for a, i in [('act', 'p'), ('ifenv', 'e1'), ('ifsteps', 's1'), ('ifin', 'in1'), ('ifin', 'in2'), ('ifcancel', 'c1'), ('ifhash', 'h1'), ('ifrunner', 'r1'), ('iffalse', 'f1'), ('ifbool', 'f2'), ('ifmatrix', 'm1'), ('iffail', 'ff'), ('ifok', 'fo')]) + '''  - id: x
    run: echo WANT=yes >> $GITHUB_ENV; exit $(( ${{ matrix.v }} - 1 ))
'''
J['pres'] = 'steps:\n  ' + CO + '  - uses: ./pre\n    with: { name: pre1 }\n  - uses: ./prebad\n    with: { name: pre2 }\n'
J['nopost'] = 'steps:\n  ' + CO + '  - uses: ./act\n    with: { name: n1 }\n  - uses: ./nopost\n    with: { name: n2 }\n  - run: echo "DIFF::reached=1"\n'
J['iferr'] = 'steps:\n  ' + CO + '  - uses: ./iferr\n    with: { name: n1 }\n  - run: echo "DIFF::reached=1"\n'
J['ifsecret'] = 'steps:\n  ' + CO + '  - uses: ./ifsecret\n    with: { name: n1 }\n  - run: echo "DIFF::reached=1"\n'
for k, body in {
    'gone': 'mv act act2', 'gonedist': 'mv act/dist act/d2', 'gonescript': 'mv act/dist/post.js act/dist/p.js', 'renamed': 'mv act/action.yml act/action.yaml',
    'nowpost': "sed -i 's/post: .*/post: dist\\/other.js/' act/action.yml; echo 'console.log(\"DIFF::other=ran\")' > act/dist/other.js",
    'orphan': 'git checkout -q --orphan gh-pages && git rm -rfq . && ls'}.items():
    J['w-' + k] = 'steps:\n  ' + CO + f'''  - uses: ./act
    with: {{ name: a }}
  - uses: ./comp
    with: {{ name: b }}
  - run: |
      {body}
'''
J['compgone'] = 'steps:\n  ' + CO + '  - uses: ./comp\n    id: c\n    with: { name: b }\n  - run: echo "DIFF::o=${{ steps.c.outputs.out }}"; mv comp comp2\n'
J['comp'] = 'steps:\n  ' + CO + '''  - uses: ./comp
    id: c1
    env: { E1: caller }
    with: { name: c1 }
  - uses: ./act
    with: { name: between }
  - uses: ./comp
    id: c2
    continue-on-error: true
    with: { name: c2, fail: 'main,post' }
  - run: echo "DIFF::outs=${{ steps.c1.outputs.out }}|${{ steps.c2.outputs.out }}|${{ steps.c2.outcome }}|${{ steps.c2.conclusion }}"
  - uses: ./comp
    with: { name: c3, fail: post }
'''
F['.github/workflows/ci.yml'] = wf('ci', J)
if __name__ == '__main__':
    write('mp-post2', F, {'lci_args': ['--isolate']})
