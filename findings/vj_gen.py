#!/usr/bin/env python3
"""VJ fixture generator: local JavaScript actions (change during job, metadata types, timeouts, process)."""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures')
MATRIX = "    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }\n    runs-on: ${{ matrix.os }}\n"


def w(path, text, mode='w'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if isinstance(text, bytes):
        open(path, 'wb').write(text)
    else:
        open(path, 'w', newline='\n', encoding='utf-8').write(text)


def fresh(name):
    d = os.path.join(FX, name)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    w(os.path.join(d, 'difftest.json'), '{"lci_args": ["--parallel", "1"]}\n')
    return d


def js(tag, extra=''):
    return ("const e = process.env;\n"
            f"console.log('DIFF::{tag}.ran=1');\n"
            f"console.log('DIFF::{tag}.a=' + (e.INPUT_A === undefined ? 'unset' : JSON.stringify(e.INPUT_A)));\n"
            + extra)


# ---------------------------------------------------------------- vj-change
def gen_change():
    d = fresh('vj-change')
    a = os.path.join(d, '.github', 'actions')
    node = "name: x\ndescription: x\nruns:\n  using: {using}\n  main: index.js\n"
    # plan-time unknown using, fixed by an earlier step
    w(f'{a}/fixu/action.yml', node.format(using='node99'))
    w(f'{a}/fixu/index.js', "console.log('DIFF::fu.main=ran')\n")
    # plan-time invalid YAML, fixed by an earlier step
    w(f'{a}/fixy/action.yml', "name: [unclosed\nruns: {using: node24, main: index.js\n")
    w(f'{a}/fixy/index.js', "console.log('DIFF::fy.main=ran')\n")
    # plan-time docker action (action.yml), rewritten to node24
    w(f'{a}/fixd/action.yml', "name: x\ndescription: x\nruns:\n  using: docker\n  image: Dockerfile\n")
    w(f'{a}/fixd/Dockerfile', "FROM alpine:3.20\n")
    w(f'{a}/fixd/index.js', "console.log('DIFF::fd.main=ran')\n")
    # plan-time Dockerfile only (no action.yml), action.yml added
    w(f'{a}/fixdf/Dockerfile', "FROM alpine:3.20\n")
    w(f'{a}/fixdf/index.js', "console.log('DIFF::fdf.main=ran')\n")
    # node -> composite
    w(f'{a}/fixc/action.yml', node.format(using='node24'))
    w(f'{a}/fixc/index.js', "console.log('DIFF::fc.kind=node')\n")
    # composite -> node
    w(f'{a}/fixn/action.yml', "name: x\ndescription: x\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo 'DIFF::fn.kind=composite'\n")
    w(f'{a}/fixn/index.js', "console.log('DIFF::fn.kind=node')\n")
    # main rewrites its own post: field
    w(f'{a}/rwp/action.yml', "name: x\ndescription: x\nruns:\n  using: node24\n  main: m.js\n  post: p1.js\n")
    w(f'{a}/rwp/m.js', "const fs=require('fs'),p=require('path').join(__dirname,'action.yml');\n"
      "fs.writeFileSync(p, fs.readFileSync(p,'utf8').replace('p1.js','p2.js'));\nconsole.log('DIFF::rwp.main=ran');\n")
    w(f'{a}/rwp/p1.js', "console.log('DIFF::rwp.post=p1')\n")
    w(f'{a}/rwp/p2.js', "console.log('DIFF::rwp.post=p2')\n")
    # main deletes action.yml: post still runs?
    w(f'{a}/gone/action.yml', "name: x\ndescription: x\nruns:\n  using: node24\n  main: m.js\n  post: p.js\n")
    w(f'{a}/gone/m.js', "require('fs').unlinkSync(require('path').join(__dirname,'action.yml'));\nconsole.log('DIFF::gone.main=ran');\n")
    w(f'{a}/gone/p.js', "console.log('DIFF::gone.post=ran')\n")
    # action rewritten between uses: post added, then removed
    w(f'{a}/twice/action.yml', "name: x\ndescription: x\ninputs:\n  n: {description: n}\nruns:\n  using: node24\n  main: m.js\n")
    w(f'{a}/twice/m.js', "console.log('DIFF::tw.main' + process.env.INPUT_N + '=ran')\n")
    w(f'{a}/twice/p.js', "console.log('DIFF::tw.post' + process.env.INPUT_N + '=ran')\n")
    # main changes main script and post script content between uses
    w(f'{a}/body/action.yml', "name: x\ndescription: x\ninputs:\n  n: {description: n}\nruns:\n  using: node24\n  main: m.js\n  post: p.js\n")
    w(f'{a}/body/m.js', "console.log('DIFF::body.main' + process.env.INPUT_N + '=v1')\n")
    w(f'{a}/body/p.js', "console.log('DIFF::body.post' + process.env.INPUT_N + '=v1')\n")
    # main deletes its post script
    w(f'{a}/delp/action.yml', "name: x\ndescription: x\nruns:\n  using: node24\n  main: m.js\n  post: p.js\n")
    w(f'{a}/delp/m.js', "require('fs').unlinkSync(require('path').join(__dirname,'p.js'));\nconsole.log('DIFF::delp.main=ran');\n")
    w(f'{a}/delp/p.js', "console.log('DIFF::delp.post=ran')\n")
    nodeyml = "name: x\\ndescription: x\\nruns:\\n  using: node24\\n  main: index.js\\n"
    wf = f"""name: change
on: push
defaults: {{ run: {{ shell: bash }} }}
jobs:
  chg:
{MATRIX}    steps:
      - uses: actions/checkout@v4
      - run: |
          mkdir -p gen1
          printf 'name: g\\ndescription: g\\nruns:\\n  using: node24\\n  main: m.js\\n  post: p.js\\n' > gen1/action.yml
          echo "console.log('DIFF::g1.main=ran')" > gen1/m.js
          echo "console.log('DIFF::g1.post=ran')" > gen1/p.js
      - {{ id: g1, continue-on-error: true, uses: ./gen1 }}
      - run: sed -i 's/node99/node24/' .github/actions/fixu/action.yml
      - {{ id: fu, continue-on-error: true, uses: ./.github/actions/fixu }}
      - run: |
          printf '{nodeyml}' > .github/actions/fixy/action.yml
      - {{ id: fy, continue-on-error: true, uses: ./.github/actions/fixy }}
      - run: |
          printf '{nodeyml}' > .github/actions/fixd/action.yml
      - {{ id: fd, continue-on-error: true, uses: ./.github/actions/fixd }}
      - run: |
          printf '{nodeyml}' > .github/actions/fixdf/action.yml
      - {{ id: fdf, continue-on-error: true, uses: ./.github/actions/fixdf }}
      - run: |
          printf "name: x\\ndescription: x\\nruns:\\n  using: composite\\n  steps:\\n    - shell: bash\\n      run: echo 'DIFF::fc.kind=composite'\\n" > .github/actions/fixc/action.yml
      - {{ id: fc, continue-on-error: true, uses: ./.github/actions/fixc }}
      - run: |
          printf '{nodeyml}' > .github/actions/fixn/action.yml
      - {{ id: fn, continue-on-error: true, uses: ./.github/actions/fixn }}
      - {{ id: rwp, continue-on-error: true, uses: ./.github/actions/rwp }}
      - {{ id: gone, continue-on-error: true, uses: ./.github/actions/gone }}
      - {{ id: tw1, continue-on-error: true, uses: ./.github/actions/twice, with: {{ n: '1' }} }}
      - run: |
          printf '  post: p.js\\n' >> .github/actions/twice/action.yml
      - {{ id: tw2, continue-on-error: true, uses: ./.github/actions/twice, with: {{ n: '2' }} }}
      - run: sed -i '/post:/d' .github/actions/twice/action.yml
      - {{ id: tw3, continue-on-error: true, uses: ./.github/actions/twice, with: {{ n: '3' }} }}
      - {{ id: b1, continue-on-error: true, uses: ./.github/actions/body, with: {{ n: '1' }} }}
      - run: |
          sed -i 's/v1/v2/' .github/actions/body/m.js .github/actions/body/p.js
      - {{ id: b2, continue-on-error: true, uses: ./.github/actions/body, with: {{ n: '2' }} }}
      - if: always()
        run: |
          for s in g1:${{{{ steps.g1.outcome }}}} fu:${{{{ steps.fu.outcome }}}} fy:${{{{ steps.fy.outcome }}}} fd:${{{{ steps.fd.outcome }}}} \\
                   fdf:${{{{ steps.fdf.outcome }}}} fc:${{{{ steps.fc.outcome }}}} fn:${{{{ steps.fn.outcome }}}} rwp:${{{{ steps.rwp.outcome }}}} \\
                   gone:${{{{ steps.gone.outcome }}}} tw1:${{{{ steps.tw1.outcome }}}} tw2:${{{{ steps.tw2.outcome }}}} tw3:${{{{ steps.tw3.outcome }}}} \\
                   b1:${{{{ steps.b1.outcome }}}} b2:${{{{ steps.b2.outcome }}}}; do
            echo "DIFF::o.${{s%%:*}}=${{s#*:}}"
          done
  delp:
{MATRIX}    steps:
      - uses: actions/checkout@v4
      - id: d
        uses: ./.github/actions/delp
      - run: echo "DIFF::delp.after=${{{{ steps.d.outcome }}}}"
        shell: bash
"""
    w(f'{d}/.github/workflows/change.yml', wf)


# ---------------------------------------------------------------- vj-meta
META1 = {
    # case: (action.yml text or bytes, note)
    'in_seq': "name: x\ndescription: x\ninputs: [a, b]\nruns: {using: node24, main: index.js}\n",
    'in_null': "name: x\ndescription: x\ninputs: ~\nruns: {using: node24, main: index.js}\n",
    'in_scalar': "name: x\ndescription: x\ninputs:\n  a: hello\nruns: {using: node24, main: index.js}\n",
    'in_nulldef': "name: x\ndescription: x\ninputs:\n  a: ~\nruns: {using: node24, main: index.js}\n",
    'out_seq': "name: x\ndescription: x\noutputs: [x]\nruns: {using: node24, main: index.js}\n",
    'out_null': "name: x\ndescription: x\noutputs: ~\nruns: {using: node24, main: index.js}\n",
    'out_scalar': "name: x\ndescription: x\noutputs:\n  x: hello\nruns: {using: node24, main: index.js}\n",
    'def_map': "name: x\ndescription: x\ninputs:\n  a: {description: d, default: {k: 1}}\nruns: {using: node24, main: index.js}\n",
    'def_seq': "name: x\ndescription: x\ninputs:\n  a: {description: d, default: [1, 2]}\nruns: {using: node24, main: index.js}\n",
    'def_null': "name: x\ndescription: x\ninputs:\n  a: {description: d, default: ~}\nruns: {using: node24, main: index.js}\n",
    'def_bool': "name: x\ndescription: x\ninputs:\n  a: {description: d, default: yes}\nruns: {using: node24, main: index.js}\n",
    'req_maybe': "name: x\ndescription: x\ninputs:\n  a: {description: d, required: maybe, default: v}\nruns: {using: node24, main: index.js}\n",
    'req_str': "name: x\ndescription: x\ninputs:\n  a: {description: d, required: 'true', default: v}\nruns: {using: node24, main: index.js}\n",
    'req_map': "name: x\ndescription: x\ninputs:\n  a: {description: d, required: {x: 1}, default: v}\nruns: {using: node24, main: index.js}\n",
    'desc_map': "name: x\ndescription: x\ninputs:\n  a: {description: {k: v}, default: v}\nruns: {using: node24, main: index.js}\n",
    'in_unk': "name: x\ndescription: x\ninputs:\n  a: {description: d, default: v, color: red}\nruns: {using: node24, main: index.js}\n",
    'name_map': "name: {k: v}\ndescription: x\nruns: {using: node24, main: index.js}\n",
    'name_num': "name: 42\ndescription: 7\nruns: {using: node24, main: index.js}\n",
    'def_key_case': "name: x\ndescription: x\ninputs:\n  a: {description: d, Default: v}\nruns: {using: node24, main: index.js}\n",
}
META2 = {
    'node_steps': "name: x\ndescription: x\nruns:\n  using: node24\n  main: index.js\n  steps: []\n",
    'node_image': "name: x\ndescription: x\nruns:\n  using: node24\n  main: index.js\n  image: Dockerfile\n",
    'node_args': "name: x\ndescription: x\nruns:\n  using: node24\n  main: index.js\n  args: [a]\n",
    'node_env': "name: x\ndescription: x\nruns:\n  using: node24\n  main: index.js\n  env: {K: v}\n",
    'runs_unk': "name: x\ndescription: x\nruns:\n  using: node24\n  main: index.js\n  color: red\n",
    'runs_scalar': "name: x\ndescription: x\nruns: node24\n",
    'runs_seq': "name: x\ndescription: x\nruns: [node24]\n",
    'no_runs': "name: x\ndescription: x\n",
    'using_num': "name: x\ndescription: x\nruns: {using: 24, main: index.js}\n",
    'main_num': "name: x\ndescription: x\nruns: {using: node24, main: 123}\n",
    'main_expr': "name: x\ndescription: x\nruns: {using: node24, main: \"${{ 'index.js' }}\"}\n",
    'main_seq': "name: x\ndescription: x\nruns: {using: node24, main: [index.js]}\n",
    'post_expr': "name: x\ndescription: x\nruns: {using: node24, main: index.js, post: \"${{ 'index.js' }}\"}\n",
    'key_Runs': "name: x\ndescription: x\nRuns: {using: node24, main: index.js}\n",
    'key_Using': "name: x\ndescription: x\nruns: {Using: node24, Main: index.js}\n",
    'key_Inputs': "name: x\ndescription: x\nInputs:\n  a: {description: d, default: v}\nruns: {using: node24, main: index.js}\n",
    'dup_main': "name: x\ndescription: x\nruns:\n  using: node24\n  main: nosuch.js\n  main: index.js\n",
    'dup_in_case': "name: x\ndescription: x\ninputs:\n  a: {description: d, default: v1}\n  A: {description: d, default: v2}\nruns: {using: node24, main: index.js}\n",
    'anchor': "name: x\ndescription: x\ninputs:\n  a: {description: &d dd, default: *d}\nruns: {using: node24, main: index.js}\n",
    'anchor_map': "name: x\ndescription: x\ninputs:\n  b: &in {description: d, default: v}\n  a: *in\nruns: {using: node24, main: index.js}\n",
    'merge': "name: x\ndescription: x\ninputs:\n  b: &in {description: d, default: v}\n  a: {<<: *in}\nruns: {using: node24, main: index.js}\n",
    'tag_str': "name: x\ndescription: x\ninputs:\n  a: {description: d, default: !!str 010}\nruns: {using: node24, main: index.js}\n",
    'two_docs': "name: x\ndescription: x\nruns: {using: node24, main: index.js}\n---\nname: y\n",
    'empty': "",
    'comment_only': "# nothing\n",
    'bom': "﻿name: x\ndescription: x\ninputs:\n  a: {description: d, default: v}\nruns: {using: node24, main: index.js}\n",
    'utf16': ("﻿name: x\ndescription: x\ninputs:\n  a: {description: d, default: v}\nruns: {using: node24, main: index.js}\n").encode('utf-16-le'),
    'tabs': "name: x\ndescription: x\ninputs:\n  a: {description: d,\tdefault: v}\nruns: {using: node24, main: index.js}\n",
    'null_using': "name: x\ndescription: x\nruns: {using: ~, main: index.js}\n",
}


def gen_meta():
    d = fresh('vj-meta')
    a = os.path.join(d, '.github', 'actions')
    for group, cases in (('meta1', META1), ('meta2', META2)):
        steps = []
        for case, text in cases.items():
            w(f'{a}/{case}/action.yml', text)
            w(f'{a}/{case}/index.js', js(case))
            if case == 'main_num':
                w(f'{a}/{case}/123', js(case))
            steps.append(f"      - {{ id: {case}, continue-on-error: true, uses: ./.github/actions/{case} }}\n")
        outs = ' '.join(f'{c}:${{{{ steps.{c}.outcome }}}}' for c in cases)
        wf = (f"name: {group}\non: push\ndefaults: {{ run: {{ shell: bash }} }}\njobs:\n  {group}:\n{MATRIX}    steps:\n"
              "      - uses: actions/checkout@v4\n" + ''.join(steps) +
              "      - if: always()\n        run: |\n"
              f"          for s in {outs}; do echo \"DIFF::o.${{s%%:*}}=${{s#*:}}\"; done\n")
        w(f'{d}/.github/workflows/{group}.yml', wf)


# ---------------------------------------------------------------- vj-time
def gen_time():
    d = fresh('vj-time')
    a = os.path.join(d, '.github', 'actions')
    for cond in ('always', 'success', 'failure', 'cancelled', 'default'):
        pif = '' if cond == 'default' else f"  post-if: {cond}()\n"
        w(f'{a}/p_{cond}/action.yml', f"name: x\ndescription: x\ninputs:\n  t: {{description: t}}\nruns:\n  using: node24\n  main: m.js\n  post: p.js\n{pif}")
        w(f'{a}/p_{cond}/m.js', "")
        w(f'{a}/p_{cond}/p.js', f"console.log('DIFF::' + process.env.INPUT_T + '.post_{cond}=ran')\n")
    w(f'{a}/slow/action.yml', "name: x\ndescription: x\ninputs:\n  t: {description: t}\nruns:\n  using: node24\n  main: m.js\n  post: p.js\n")
    w(f'{a}/slow/m.js', "console.log('DIFF::' + process.env.INPUT_T + '.slow_start=1');\nsetTimeout(() => console.log('DIFF::' + process.env.INPUT_T + '.slow_end=1'), 100000);\n")
    w(f'{a}/slow/p.js', "console.log('DIFF::' + process.env.INPUT_T + '.slow_post=ran')\n")
    pre = ''.join(f"      - {{ uses: ./.github/actions/p_{c}, with: {{ t: TAG }} }}\n" for c in ('always', 'success', 'failure', 'cancelled', 'default'))
    wf = f"""name: time
on: push
defaults: {{ run: {{ shell: bash }} }}
jobs:
  steptimeout:
{MATRIX}    steps:
      - uses: actions/checkout@v4
{pre.replace('TAG', 'st')}      - id: s
        timeout-minutes: 1
        uses: ./.github/actions/slow
        with: {{ t: st }}
      - if: always()
        run: echo "DIFF::st.outcome=${{{{ steps.s.outcome }}}}/${{{{ steps.s.conclusion }}}}/${{{{ job.status }}}}"
  jobtimeout:
{MATRIX}    timeout-minutes: 1
    steps:
      - uses: actions/checkout@v4
{pre.replace('TAG', 'jt')}      - uses: ./.github/actions/slow
        with: {{ t: jt }}
      - if: always()
        run: echo "DIFF::jt.after=${{{{ job.status }}}}"
"""
    w(f'{d}/.github/workflows/time.yml', wf)


# ---------------------------------------------------------------- vj-proc
def gen_proc():
    d = fresh('vj-proc')
    a = os.path.join(d, '.github', 'actions')
    w(f'{a}/pr/action.yml', "name: x\ndescription: x\nruns:\n  using: node24\n  main: m.js\n  post: p.js\n  post-if: github.action == 'pp'\n")
    w(f'{a}/pr/m.js', r"""const fs = require('fs'), path = require('path'), os = require('os'), cp = require('child_process');
const e = process.env;
const P = (k, v) => console.log('DIFF::' + e.GITHUB_ACTION + '.' + k.slice(2) + '=' + v);
P('m.GITHUB_ACTION', e.GITHUB_ACTION);
const sep = process.platform === 'win32' ? ';' : ':';
const norm = s => process.platform === 'win32' ? s.toLowerCase().replace(/[\\/]+$/, '') : s.replace(/\/+$/, '');
const execDir = norm(path.dirname(process.execPath));
P('m.path_has_execdir', (e.PATH || e.Path || '').split(sep).some(p => norm(p) === execDir));
P('m.platform', process.platform);
P('m.arch', process.arch);
P('m.release', process.release.name);
P('m.has_send', typeof process.send);
P('m.node_channel', e.NODE_CHANNEL_FD === undefined ? 'unset' : 'set');
P('m.wdenv', e.PWD === undefined ? 'none' : (norm(e.PWD) === norm(process.cwd()) ? 'same' : 'differs'));
P('m.tmpdir_is_runner_temp', norm(os.tmpdir()) === norm(e.RUNNER_TEMP || ''));
P('m.stdin_tty', String(process.stdin.isTTY));
let kind = 'err';
try {
  const st = fs.fstatSync(0);
  kind = st.isFIFO() ? 'fifo' : st.isCharacterDevice() ? 'chr' : st.isFile() ? 'file' : st.isSocket() ? 'socket' : 'other';
} catch (x) { kind = 'err:' + x.code; }
P('m.stdin_kind', kind);
const r = cp.spawnSync(process.execPath, ['-e', "let n=0;process.stdin.on('data',d=>n+=d.length);process.stdin.on('end',()=>{console.log('eof:'+n)});process.stdin.on('error',x=>console.log('error:'+x.code))"], { stdio: ['inherit', 'pipe', 'pipe'], timeout: 5000, encoding: 'utf8' });
P('m.stdin_read', r.error ? ('spawn:' + r.error.code) : (r.stdout.trim() || ('none:' + r.status)));
fs.appendFileSync(e.GITHUB_STATE, 'k=v\n');
""")
    w(f'{a}/pr/p.js', "const e=process.env;console.log('DIFF::post.' + e.GITHUB_ACTION + '.state=' + e.STATE_k);\n")
    wf = f"""name: proc
on: push
jobs:
  proc:
{MATRIX}    steps:
      - uses: actions/checkout@v4
      - id: pp
        uses: ./.github/actions/pr
      - id: other
        uses: ./.github/actions/pr
      - shell: bash
        run: |
          echo "DIFF::run.stdin_kind=$(stat -L -c %F /proc/self/fd/0 2>/dev/null || echo na)"
          if [ -t 0 ]; then echo "DIFF::run.stdin_tty=true"; else echo "DIFF::run.stdin_tty=false"; fi
"""
    w(f'{d}/.github/workflows/proc.yml', wf)
    # Windows legs print stdin kinds that differ by design (#61); keep them visible.


# ---------------------------------------------------------------- minimal fixtures
def minimal(name, cases, wfname, step_env=None):
    d = fresh(name)
    a = os.path.join(d, '.github', 'actions')
    steps = []
    for case, (text, files) in cases.items():
        w(f'{a}/{case}/action.yml', text)
        for fn in files:
            w(f'{a}/{case}/{fn}', js(case))
        env = f", env: {step_env}" if step_env else ''
        steps.append(f"      - {{ id: {case}, continue-on-error: true, uses: ./.github/actions/{case}{env} }}\n")
    outs = ' '.join(f'{c}:${{{{ steps.{c}.outcome }}}}' for c in cases)
    wf = (f"name: {wfname}\non: push\ndefaults: {{ run: {{ shell: bash }} }}\njobs:\n  t:\n{MATRIX}    steps:\n"
          "      - uses: actions/checkout@v4\n" + ''.join(steps) +
          "      - if: always()\n        run: |\n"
          f"          for s in {outs}; do echo \"DIFF::o.${{s%%:*}}=${{s#*:}}\"; done\n")
    w(f'{d}/.github/workflows/{wfname}.yml', wf)


def gen_mininmeta():
    head = "name: x\ndescription: x\ninputs:\n  a:\n"
    run = "runs: {using: node24, main: index.js}\n"
    minimal('vj-min-inmeta', {
        'req_maybe': (head + "    description: d\n    required: maybe\n    default: v\n" + run, ['index.js']),
        'req_str': (head + "    description: d\n    required: 'true'\n    default: v\n" + run, ['index.js']),
        'desc_map': (head + "    description: {k: v}\n    default: v\n" + run, ['index.js']),
        'def_case': (head + "    description: d\n    Default: v\n" + run, ['index.js']),
        'def_upper': (head + "    description: d\n    DEFAULT: v\n" + run, ['index.js']),
    }, 'inmeta')


def gen_minmainexpr():
    def act(main, post=None, inputs=''):
        p = f"  post: \"{post}\"\n" if post else ''
        return f"name: x\ndescription: x\n{inputs}runs:\n  using: node24\n  main: \"{main}\"\n{p}"
    inp = "inputs:\n  entry: {description: e, default: index.js}\n"
    minimal('vj-min-mainexpr', {
        'lit': (act("${{ 'index.js' }}"), ['index.js']),
        'fmt': (act("${{ format('{0}.js', 'index') }}"), ['index.js']),
        'inp': (act("${{ inputs.entry }}", inputs=inp), ['index.js']),
        'ev': (act("${{ github.event_name }}.js"), ['push.js']),
        'ros': (act("${{ runner.os }}.js"), ['Linux.js', 'Windows.js']),
        'envx': (act("${{ env.VJ_MAIN }}"), ['index.js']),
        'pst': (act("index.js", post="${{ 'post.js' }}"), ['index.js', 'post.js']),
    }, 'mainexpr', step_env="{ VJ_MAIN: index.js }")


def gen_minpostreload():
    d = fresh('vj-min-postreload')
    a = os.path.join(d, '.github', 'actions')
    rw = ("const fs=require('fs'),p=require('path').join(__dirname,'action.yml');\n"
          "fs.writeFileSync(p, fs.readFileSync(p,'utf8').replace(FROM, TO));\n")
    # main switches post: p1.js -> p2.js
    w(f'{a}/rwp/action.yml', "name: x\ndescription: x\nruns:\n  using: node24\n  main: m.js\n  post: p1.js\n")
    w(f'{a}/rwp/m.js', rw.replace('FROM', "'p1.js'").replace('TO', "'p2.js'"))
    w(f'{a}/rwp/p1.js', "console.log('DIFF::rwp.post=p1')\n")
    w(f'{a}/rwp/p2.js', "console.log('DIFF::rwp.post=p2')\n")
    # main switches post-if: always() -> 'false'
    w(f'{a}/pif/action.yml', "name: x\ndescription: x\nruns:\n  using: node24\n  main: m.js\n  post: p.js\n  post-if: always()\n")
    w(f'{a}/pif/m.js', rw.replace('FROM', "'always()'").replace('TO', "'false'"))
    w(f'{a}/pif/p.js', "console.log('DIFF::pif.post=ran')\n")
    # main changes an input default d1 -> d2
    w(f'{a}/def/action.yml', "name: x\ndescription: x\ninputs:\n  x: {description: x, default: d1}\nruns:\n  using: node24\n  main: m.js\n  post: p.js\n")
    w(f'{a}/def/m.js', "console.log('DIFF::def.main=' + process.env.INPUT_X);\n" + rw.replace('FROM', "'d1'").replace('TO', "'d2'"))
    w(f'{a}/def/p.js', "console.log('DIFF::def.post=' + process.env.INPUT_X)\n")
    # main removes post:
    w(f'{a}/nop/action.yml', "name: x\ndescription: x\nruns:\n  using: node24\n  main: m.js\n  post: p.js\n")
    w(f'{a}/nop/m.js', rw.replace('FROM', "'  post: p.js\\n'").replace('TO', "''"))
    w(f'{a}/nop/p.js', "console.log('DIFF::nop.post=ran')\n")
    wf = f"""name: postreload
on: push
jobs:
  t:
{MATRIX}    steps:
      - uses: actions/checkout@v4
      - {{ id: rwp, uses: ./.github/actions/rwp }}
      - {{ id: pif, uses: ./.github/actions/pif }}
      - {{ id: def, uses: ./.github/actions/def }}
      - {{ id: nop, uses: ./.github/actions/nop }}
      - run: echo "DIFF::mains=done"
"""
    w(f'{d}/.github/workflows/postreload.yml', wf)


def gen_minplanrecheck():
    d = fresh('vj-min-planrecheck')
    a = os.path.join(d, '.github', 'actions')
    w(f'{a}/fixu/action.yml', "name: x\ndescription: x\nruns:\n  using: node99\n  main: index.js\n")
    w(f'{a}/fixu/index.js', "console.log('DIFF::fu.main=ran')\n")
    w(f'{a}/fixd/action.yml', "name: x\ndescription: x\nruns:\n  using: docker\n  image: Dockerfile\n")
    w(f'{a}/fixd/Dockerfile', "FROM alpine:3.20\n")
    w(f'{a}/fixd/index.js', "console.log('DIFF::fd.main=ran')\n")
    wf = f"""name: planrecheck
on: push
jobs:
  t:
{MATRIX}    steps:
      - uses: actions/checkout@v4
      - name: make both actions node24 actions
        shell: bash
        run: |
          sed -i 's/node99/node24/' .github/actions/fixu/action.yml
          printf 'name: x\\ndescription: x\\nruns:\\n  using: node24\\n  main: index.js\\n' > .github/actions/fixd/action.yml
      - uses: ./.github/actions/fixu
      - uses: ./.github/actions/fixd
"""
    w(f'{d}/.github/workflows/planrecheck.yml', wf)


def gen_minpwdmask():
    d = fresh('vj-min-pwdmask')
    lines = ['pwd=unset', 'pwd=abc', 'PWD=abc', 'password=abc', 'Password=abc', 'passwd=abc', 'pass=abc',
             'pwd:abc', 'pwd = abc', 'xpwd=abc', 'secret=abc', 'token=abc', 'apikey=abc', 'ctl=abc']
    w(f'{d}/.github/actions/n/action.yml', "name: x\ndescription: x\nruns: {using: node24, main: index.js}\n")
    w(f'{d}/.github/actions/n/index.js', ''.join(f"console.log('DIFF::n{i}.' + {l!r});\n" for i, l in enumerate(lines)))
    run = ''.join(f"          echo 'DIFF::r{i}.{l}'\n" for i, l in enumerate(lines))
    wf = f"""name: pwdmask
on: push
jobs:
  t:
{MATRIX}    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/n
      - shell: bash
        run: |
{run}"""
    w(f'{d}/.github/workflows/pwdmask.yml', wf)


if __name__ == '__main__':
    which = sys.argv[1:] or ['change', 'meta', 'time', 'proc']
    for n in which:
        globals()['gen_' + n]()
        print('generated vj-' + n)
