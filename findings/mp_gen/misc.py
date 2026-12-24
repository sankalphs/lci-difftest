import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
CO = '- uses: actions/checkout@v5\n'
F = {}


def st(t):
    return 'steps:\n' + '\n'.join('  ' + l for l in (CO + t).strip('\n').split('\n'))


F['odd/action.yml'] = '''name: x
inputs:
  a: { default: da }
  b: { description: none }
  "with space": { default: 1 }
  dash-ed: { default: 2 }
  dot.ted: { default: 3 }
  under_score: { default: 4 }
  UPPER: { default: 5 }
  "ünïß": { default: 6 }
  "tab\\there": { default: 8 }
  "123": { default: 9 }
  "$x": { default: 11 }
  " lead": { default: 12 }
  "two  spaces": { default: 13 }
  date: { default: 2024-01-02 }
  big: { default: 12345678901234567890 }
  exp: { default: 1e3 }
  oct: { default: 0o17 }
  tru: { default: True }
  yes: { default: yes }
  nul: { default: ~ }
  flt: { default: 1.10 }
  multi: { default: "l1\\nl2\\n" }
  fold: { default: "{{ x }} $ {{" }
runs: { using: node24, main: index.js }
'''
F['odd/index.js'] = "const e = process.env; console.log('DIFF::' + e.K + '.v=' + JSON.stringify(Object.keys(e).filter(k => /^INPUT_/.test(k)).sort().map(k => k + ':' + e[k])))\nconsole.log('DIFF::' + e.K + '.s=' + Object.keys(e).filter(k => /^STATE_/.test(k)).map(k => k + ':' + e[k]))\n"
F['trap/action.yml'] = "name: trap\ninputs: { exit: {} }\nruns: { using: node24, main: main.js, post: post.js }\n"
F['trap/main.js'] = '''const fs = require('fs'), t0 = Date.now()
fs.appendFileSync(process.env.GITHUB_STATE, 'pid=1\\n')
for (const s of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(s, () => { console.log(`DIFF::${process.env.K}.${s}=got`); fs.appendFileSync(process.env.GITHUB_OUTPUT, `${s}=1\\n`); if (process.env.INPUT_EXIT === s) { console.log(`DIFF::${process.env.K}.cleanup=done`); process.exit(0) } })
process.on('exit', c => console.log(`DIFF::${process.env.K}.exit=${c}`))
setInterval(() => {}, 1000)
'''
F['trap/post.js'] = "console.log(`DIFF::${process.env.K}.post=${process.env.STATE_pid}`)\n"
F['trapcomp/action.yml'] = 'name: tc\nruns:\n  using: composite\n  steps:\n    - uses: ./trap\n    - if: always()\n      run: echo "DIFF::$K.compalways=ran"\n      shell: bash\n'
J = {}
J['inputs'] = 'env: { INPUT_JOBLEVEL: j, INPUT_A: fromjob, STATE_X: fromenv }\n' + st('''- uses: ./odd
  env: { K: o1 }
- uses: ./odd
  env: { K: o2, INPUT_A: stepenv, INPUT_UNDECLARED: u, STATE_Y: y }
  with: { b: 2024-05-06, "WITH SPACE": " w ", Dash-ed: "x\\n", dot.ted: "", upper: ~, "ÜNÏß": z, exp: 1e3, flt: 1.10, big: 12345678901234567890, tru: TRUE, date: 2001-12-14t21:59:43.10-05:00, oct: 0o17, "two  spaces": "%0A%25::x::", multi: "\\t" }
- run: echo "INPUT_A=genv" >> $GITHUB_ENV; echo "INPUT_NEW=genv" >> $GITHUB_ENV
- uses: ./odd
  env: { K: o3 }
''')
for i, u, w in (('t1', 'trap', '  with: { exit: SIGINT }\n'), ('t2', 'trap', ''), ('t3', 'trapcomp', '')):
    J[i] = st(f"- uses: ./{u}\n  id: {i}\n  timeout-minutes: 1\n  continue-on-error: true\n  env: {{ K: {i} }}\n{w}" + '- env: { S: "${{ toJSON(steps) }}" }\n  run: echo "DIFF::%s=$(jq -cS .%s <<<"$S")"\n' % (i, i))
# failing composite with later node action: which posts run
F['n/action.yml'] = "name: n\ninputs: { n: {} }\nruns: { using: node24, main: m.js, post: p.js }\n"; F['n/m.js'] = "if (process.env.INPUT_N.includes('fail')) process.exitCode = 1\n"; F['n/p.js'] = "console.log(`DIFF::post.${process.env.INPUT_N}=ran`)\n"
F['cf/action.yml'] = '''name: cf
runs:
  using: composite
  steps:
    - uses: ./n
      with: { n: c-a }
    - uses: ./n
      with: { n: c-fail }
    - uses: ./n
      with: { n: c-notreached }
    - if: failure()
      uses: ./n
      with: { n: c-onfail }
    - if: always()
      uses: ./cf2
'''
F['cf2/action.yml'] = 'name: cf2\nruns:\n  using: composite\n  steps:\n    - uses: ./n\n      with: { n: c2-a }\n    - run: exit 1\n      shell: bash\n    - uses: ./n\n      with: { n: c2-b }\n'
J['compfail'] = st('- uses: ./cf\n- uses: ./n\n  with: { n: job-notreached }\n- uses: ./n\n  if: always()\n  with: { n: job-always }\n')
# paths of the action given with a symlinked folder, checkout path
J['copath'] = '''steps:
  - uses: actions/checkout@v5
    with: { path: action }
  - uses: ./action/odd
    env: { K: p1 }
  - uses: ./action/cp
    id: cp
  - run: echo "DIFF::cp=${{ steps.cp.outputs.p }}"; ls | tr '\\n' ' ' | sed 's/^/DIFF::ls=/'
'''
F['cp/action.yml'] = 'name: cp\noutputs: { p: { value: "${{ steps.x.outputs.p }}" } }\nruns:\n  using: composite\n  steps:\n    - id: x\n      run: echo "p=${GITHUB_ACTION_PATH#$GITHUB_WORKSPACE} $(ls $GITHUB_ACTION_PATH)" >> $GITHUB_OUTPUT\n      shell: bash\n'
J['copath2'] = 'steps:\n  - uses: actions/checkout@v5\n    with: { path: action }\n  - uses: ./action/cf2\n'
# second checkout cleans what the action needs
J['reco'] = st('- uses: ./n\n  with: { n: r1 }\n- run: echo x > n/new.txt; echo "console.log(\'DIFF::changed=yes\')" > n/p.js\n- uses: actions/checkout@v5\n- uses: ./n\n  with: { n: r2 }\n')
J['reco2'] = st('- uses: ./n\n  with: { n: r1 }\n- uses: actions/checkout@v5\n  with: { sparse-checkout: cp }\n')
F['.github/workflows/ci.yml'] = wf('ci', J)
write('mp-misc2', F, {'lci_args': ['--isolate', '--parallel', '4']})
