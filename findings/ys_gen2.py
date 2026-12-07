"""Generate fixtures/ys-life2 (remote pre: timing, pre-if, pre failure, pre STATE; composite outputs; post order in
nested composites) and fixtures/ys-min-deeppost (depth-2 composite posts)."""
import os, shutil, textwrap

BASE = 'D:/Coding/lci-difftest/fixtures/'


def writer(fx):
    def w(rel, text):
        p = os.path.join(BASE, fx, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', newline='\n') as f:
            f.write(textwrap.dedent(text).lstrip('\n'))
    return w


LIB = r"""
// Shared node action body. phase: pre, main or post.
const fs = require('fs'), path = require('path');
function bump() {
  const e = process.env;
  const f = path.join(e.RUNNER_TEMP, `ys_order_${e.GITHUB_JOB}_${e.GITHUB_RUN_ID}_${e.RUNNER_OS}`);
  let n = 0;
  try { n = parseInt(fs.readFileSync(f, 'utf8'), 10) || 0; } catch (_) {}
  n++;
  fs.writeFileSync(f, String(n));
  return n;
}
module.exports = function (phase) {
  const e = process.env;
  const tag = e.INPUT_TAG || 'none';
  const out = (k, v) => console.log(`DIFF::${phase}_${tag}${k}=${v}`);
  out('', 'ran');
  out('_n', bump());
  out('_state', ['STATE_who', 'STATE_p'].map((n) => (n in e ? e[n] : 'unset')).join('|'));
  if (e.GITHUB_STATE && phase !== 'post') {
    fs.appendFileSync(e.GITHUB_STATE, `who=${phase}-${tag}\n` + (phase === 'pre' ? 'p=1\n' : ''));
  }
  if (e.GITHUB_OUTPUT) fs.appendFileSync(e.GITHUB_OUTPUT, `k_${phase}=${tag}\nk=${phase}\n`);
  if ((e.INPUT_FAIL || '') === phase) { console.log(`failing ${phase} ${tag}`); process.exit(1); }
};
"""

STD_INPUTS = """
inputs:
  tag: {description: t, default: ''}
  fail: {description: f, default: ''}
"""


def node_action(w, name, pre=True, post=True, extra=''):
    runs = '  using: node24\n'
    if pre:
        runs += '  pre: pre.js\n'
    runs += '  main: main.js\n'
    if post:
        runs += '  post: post.js\n'
    runs += extra
    w(f'.github/actions/{name}/action.yml',
      f'name: {name}\ndescription: d\n' + textwrap.dedent(STD_INPUTS).lstrip('\n') + 'runs:\n' + runs)
    for ph in (['pre'] if pre else []) + ['main'] + (['post'] if post else []):
        w(f'.github/actions/{name}/{ph}.js', f"require('../../lib/l.js')('{ph}');\n")


MATRIX = """
strategy:
  fail-fast: false
  matrix:
    os: [ubuntu-latest, windows-latest]
runs-on: ${{ matrix.os }}
"""
M = textwrap.indent(MATRIX.strip('\n'), '    ')


def life2():
    fx = 'ys-life2'
    shutil.rmtree(BASE + fx, ignore_errors=True)
    w = writer(fx)
    R = 'sankalphs/lci-difftest/.github/actions/{}@fx/ys-life2'
    w('.github/lib/l.js', LIB)
    node_action(w, 'full')
    node_action(w, 'ps', pre=False, extra='  post-if: success()\n')
    node_action(w, 'prerun', extra="  pre-if: runner.os == 'Linux'\n")
    node_action(w, 'pregh', extra="  pre-if: github.event_name == 'push' && success()\n")
    node_action(w, 'prefl', extra="  pre-if: failure()\n")
    node_action(w, 'prest', extra="  pre-if: success()\n  post-if: success()\n")
    node_action(w, 'prejenv', extra="  pre-if: env.JOBP == 'yes'\n")
    node_action(w, 'presenv', extra="  pre-if: env.STEPP == 'yes'\n")
    node_action(w, 'prejst', extra="  pre-if: job.status == 'success'\n")
    node_action(w, 'premx', extra="  pre-if: matrix.os == 'ubuntu-latest'\n")

    # remote action whose pre writes odd STATE values
    w('.github/actions/st/action.yml', """
    name: st
    description: d
    inputs:
      tag: {description: t, default: ''}
    runs:
      using: node24
      pre: pre.js
      main: main.js
      post: post.js
    """)
    dump = r"""
    const e = process.env;
    const tag = e.INPUT_TAG;
    const safe = (k) => k.replace(/[^A-Za-z0-9_.-]/g, '.');
    const keys = Object.keys(e).filter((k) => k.toUpperCase().startsWith('STATE_')).sort();
    console.log(`DIFF::${PH}_${tag}_keys=${keys.map(safe).join(',')}`);
    for (const k of keys) console.log(`DIFF::${PH}_${tag}_v_${safe(k)}=${JSON.stringify(e[k])}`);
    """
    w('.github/actions/st/pre.js', "const PH = 'pre';\n" + textwrap.dedent(dump) + r"""
const fs = require('fs');
fs.appendFileSync(e.GITHUB_STATE, [
  `plain=p-${tag}`, 'my-dash=d', 'Mixed.Case=m', 'eq=a=b', 'empty=', 'sp ace=s', 'trail=  v  ',
  'ml<<EOF_X', 'line1', '', 'line3', 'EOF_X', 'dup=first', 'dup=second', ''].join('\n'));
console.log(`::save-state name=cmdst::viacmd-${tag}`);
""")
    w('.github/actions/st/main.js', "const PH = 'main';\n" + textwrap.dedent(dump) + r"""
require('fs').appendFileSync(e.GITHUB_STATE, `frommain=m-${tag}\ndup=main\nplain=main-${tag}\n`);
""")
    w('.github/actions/st/post.js', "const PH = 'post';\n" + textwrap.dedent(dump))

    # local composite with outputs
    w('.github/actions/cc/action.yml', """
    name: cc
    description: d
    inputs:
      x: {description: x, default: dx}
    outputs:
      o1: {description: o, value: '${{ steps.s1.outputs.v }}'}
      o2: {description: o, value: '${{ steps.s1.outputs.v }}-${{ inputs.x }}-${{ steps.nope.outputs.v }}'}
      o3: {description: o, value: '${{ steps.n.outputs.k }}|${{ steps.n.outputs.k_main }}|${{ steps.n.outputs.k_post }}'}
      o4: {description: o, value: '${{ steps.skipped.outcome }}|${{ steps.bad.outcome }}|${{ steps.bad.conclusion }}'}
      o5: {description: o, value: '${{ env.CE }}|${{ env.JOBE }}|${{ env.CALLE }}'}
      o6: {description: o, value: '${{ steps.late.outputs.v }}'}
    runs:
      using: composite
      steps:
        - id: s1
          shell: bash
          run: echo "v=one" >> "$GITHUB_OUTPUT"
        - id: n
          uses: ./.github/actions/ps
          with: {tag: cn}
          env: {CE: fromstep}
        - id: skipped
          if: inputs.x == 'never'
          shell: bash
          run: echo no
        - id: bad
          continue-on-error: true
          shell: bash
          run: exit 3
        - if: failure()
          shell: bash
          run: echo "DIFF::cc_failure_step=ran"
        - if: success()
          shell: bash
          run: echo "DIFF::cc_success_step=ran"
        - shell: bash
          working-directory: sub
          run: echo "DIFF::cc_wd=$(basename "$PWD")"
        - shell: bash
          env: {CE: stepenv}
          run: echo "DIFF::cc_env=$CE|$JOBE|$CALLE"
        - shell: bash
          run: echo "CE=fromenvfile" >> "$GITHUB_ENV"
        - id: late
          shell: bash
          run: echo "DIFF::cc_ce_after=$CE" && echo "v=$CE" >> "$GITHUB_OUTPUT"
    """)
    w('sub/.keep', '')
    w('.github/actions/cfx/action.yml', """
    name: cfx
    description: d
    outputs:
      o: {description: o, value: '${{ steps.a.outputs.v }}|${{ steps.b.outcome }}|${{ steps.c.outcome }}|${{ steps.n.outputs.k }}'}
    runs:
      using: composite
      steps:
        - id: a
          shell: bash
          run: echo "v=a" >> "$GITHUB_OUTPUT"
        - id: n
          uses: ./.github/actions/ps
          with: {tag: fxn}
        - id: b
          shell: bash
          run: exit 2
        - id: c
          shell: bash
          run: echo "DIFF::cfx_c=ran"
        - if: always()
          shell: bash
          run: echo "DIFF::cfx_always=ran"
        - if: failure()
          uses: ./.github/actions/ps
          with: {tag: fxf}
    """)
    # local nested composites (post order)
    w('.github/actions/nout/action.yml', """
    name: nout
    description: d
    runs:
      using: composite
      steps:
        - uses: ./.github/actions/ps
          with: {tag: n1}
        - uses: ./.github/actions/nin
        - uses: ./.github/actions/ps
          with: {tag: n4}
    """)
    w('.github/actions/nin/action.yml', """
    name: nin
    description: d
    runs:
      using: composite
      steps:
        - uses: ./.github/actions/ps
          with: {tag: n2}
        - uses: ./.github/actions/ps
          with: {tag: n3}
    """)
    # remote nested composites with pre actions (pre order and post order)
    w('.github/actions/rout/action.yml', f"""
    name: rout
    description: d
    runs:
      using: composite
      steps:
        - uses: {R.format('full')}
          with: {{tag: r1}}
        - uses: {R.format('rin')}
        - uses: ./.github/actions/ps
          with: {{tag: r4}}
    """)
    w('.github/actions/rin/action.yml', f"""
    name: rin
    description: d
    runs:
      using: composite
      steps:
        - uses: {R.format('full')}
          with: {{tag: r2}}
        - uses: {R.format('full')}
          with: {{tag: r3}}
    """)
    w('.lci.yml', 'remote_actions: true\n')
    w('difftest.json', '{"lci_args": ["--parallel", "1"]}\n')

    def r(name):
        return R.format(name)

    w('.github/workflows/ys-life2.yml', f"""
name: ys-life2
on: push
defaults:
  run:
    shell: bash
jobs:
  ord:
{M}
    env: {{JOBP: 'yes'}}
    steps:
      - uses: actions/checkout@v4
      - id: a
        uses: {r('full')}
        with: {{tag: a}}
      - id: b
        uses: {r('full')}
        continue-on-error: true
        with: {{tag: b, fail: main}}
      - id: c
        if: steps.b.outcome == 'success'
        uses: {r('full')}
        with: {{tag: c}}
      - id: d
        uses: ./.github/actions/ps
        with: {{tag: d}}
      - id: e
        uses: {r('prerun')}
        with: {{tag: e}}
      - id: f
        uses: {r('pregh')}
        with: {{tag: f}}
      - id: g
        uses: {r('prefl')}
        with: {{tag: g}}
      - id: h
        uses: {r('prejenv')}
        with: {{tag: h}}
      - id: i
        uses: {r('presenv')}
        env: {{STEPP: 'yes'}}
        with: {{tag: i}}
      - id: j
        uses: {r('prejst')}
        with: {{tag: j}}
      - id: k
        uses: {r('premx')}
        with: {{tag: k}}
      - run: echo "DIFF::ord_outcomes=${{{{ steps.a.outcome }}}},${{{{ steps.b.outcome }}}},${{{{ steps.c.outcome }}}},${{{{ steps.d.outcome }}}}|${{{{ steps.a.outputs.k }}}}|${{{{ steps.a.outputs.k_pre }}}}|${{{{ steps.c.outputs.k_pre }}}}"
  prefail:
{M}
    steps:
      - uses: actions/checkout@v4
      - uses: {r('full')}
        with: {{tag: p1}}
      - uses: {r('full')}
        with: {{tag: p2, fail: pre}}
      - uses: {r('prest')}
        with: {{tag: p3}}
      - uses: {r('prefl')}
        with: {{tag: p4}}
      - uses: ./.github/actions/ps
        with: {{tag: p5}}
      - run: echo "DIFF::prefail_after=ran"
      - if: always()
        run: echo "DIFF::prefail_always=ran"
  prefailcoe:
{M}
    steps:
      - uses: actions/checkout@v4
      - uses: {r('full')}
        continue-on-error: true
        with: {{tag: c2, fail: pre}}
      - uses: {r('prest')}
        with: {{tag: c3}}
      - run: echo "DIFF::prefailcoe_after=ran"
  rstate:
{M}
    steps:
      - uses: {r('st')}
        with: {{tag: s1}}
      - uses: {r('st')}
        with: {{tag: s2}}
      - run: echo "DIFF::rstate_run=${{STATE_plain-unset}}|${{STATE_cmdst-unset}}"
  comp:
{M}
    env: {{JOBE: je}}
    steps:
      - uses: actions/checkout@v4
      - id: c
        uses: ./.github/actions/cc
        env: {{CALLE: ce}}
        with: {{x: given}}
      - run: |
          echo "DIFF::comp_o1=${{{{ steps.c.outputs.o1 }}}}"
          echo "DIFF::comp_o2=${{{{ steps.c.outputs.o2 }}}}"
          echo "DIFF::comp_o3=${{{{ steps.c.outputs.o3 }}}}"
          echo "DIFF::comp_o4=${{{{ steps.c.outputs.o4 }}}}"
          echo "DIFF::comp_o5=${{{{ steps.c.outputs.o5 }}}}"
          echo "DIFF::comp_o6=${{{{ steps.c.outputs.o6 }}}}"
          echo "DIFF::comp_outcome=${{{{ steps.c.outcome }}}}"
          echo "DIFF::comp_env_after=${{CE-unset}}"
      - id: f
        uses: ./.github/actions/cfx
        continue-on-error: true
      - if: always()
        run: echo "DIFF::cfx_out=${{{{ steps.f.outputs.o }}}}|${{{{ steps.f.outcome }}}}|${{{{ steps.f.conclusion }}}}"
  nest:
{M}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/ps
        with: {{tag: n0}}
      - uses: ./.github/actions/nout
      - uses: ./.github/actions/ps
        with: {{tag: n5}}
  rnest:
{M}
    steps:
      - uses: actions/checkout@v4
      - uses: {r('full')}
        with: {{tag: r0}}
      - uses: {r('rout')}
      - uses: {r('full')}
        with: {{tag: r5}}
""")


def deeppost():
    fx = 'ys-min-deeppost'
    shutil.rmtree(BASE + fx, ignore_errors=True)
    w = writer(fx)
    w('.github/lib/l.js', r"""
    const e = process.env;
    module.exports = (phase) => console.log(`DIFF::${phase}_${e.INPUT_TAG || 'none'}=${e.INPUT_FLAG || ''}`);
    """)
    for name, pif in [('nplain', None), ('nif', "inputs.flag == 'yes'"), ('nboom', "steps.boom.outcome == 'failure'")]:
        yml = f"""
        name: {name}
        description: d
        inputs:
          tag: {{description: t, default: ''}}
        runs:
          using: node24
          main: main.js
          post: post.js
        """
        yml = textwrap.dedent(yml)
        if pif:
            yml += f"  post-if: {pif}\n"
        w(f'.github/actions/{name}/action.yml', yml)
        for ph in ('main', 'post'):
            w(f'.github/actions/{name}/{ph}.js', f"require('../../lib/l.js')('{ph}');\n")
    w('.github/actions/inner/action.yml', """
    name: inner
    description: d
    inputs:
      pre: {description: p, required: true}
      flag: {description: f, default: 'no'}
    runs:
      using: composite
      steps:
        - uses: ./.github/actions/nplain
          with: {tag: '${{ inputs.pre }}_plain'}
        - uses: ./.github/actions/nif
          with: {tag: '${{ inputs.pre }}_if'}
        - uses: ./.github/actions/nboom
          with: {tag: '${{ inputs.pre }}_boom'}
        - id: boom
          shell: bash
          run: exit 1
    """)
    w('.github/actions/outer/action.yml', """
    name: outer
    description: d
    inputs:
      flag: {description: f, default: 'no'}
    runs:
      using: composite
      steps:
        - uses: ./.github/actions/inner
          with: {pre: deep, flag: '${{ inputs.flag }}'}
    """)
    w('difftest.json', '{"lci_args": ["--parallel", "1"]}\n')
    w('.github/workflows/ys-min-deeppost.yml', f"""
name: ys-min-deeppost
on: push
jobs:
  depth1:
{M}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/inner
        continue-on-error: true
        with: {{pre: one, flag: 'yes'}}
  depth2:
{M}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/outer
        continue-on-error: true
        with: {{flag: 'yes'}}
""")


life2()
deeppost()
print('ok')
