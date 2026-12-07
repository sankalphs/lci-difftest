"""XL: differential fuzz of LOCAL actions (uses: ./.github/actions/<x>): metadata and inputs.

  python findings/xl_gen.py <round>       write fixtures/xl-fuzz<round>

One workflow file per topic (cases are steps with continue-on-error, so one failing case does not
hide the others) and one file per case that may refuse the file (GitHub or lci).
Markers: DIFF::<case>.<what>=<value>. Values are JSON (ASCII) so spaces and empty strings show.
  <case>.inputs  toJSON(inputs) of a composite (sorted keys)      <case>.ienv  INPUT_* env (sorted)
  <case>.o       outcome/conclusion of the case step              <case>.<k>   other values
Compare: python findings/xl_tool.py (local/wsl/gh/cmp).
"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

XL_PY = r'''import os, json, sys
c = os.environ.get('XL', 'nocase')
def P(k, v): print('DIFF::%s.%s=%s' % (c, k, v), flush=True)
what = sys.argv[1]
if what == 'inputs':
    P('inputs', json.dumps(json.loads(os.environ['J']), sort_keys=True))
    P('ienv', json.dumps({k: v for k, v in sorted(os.environ.items()) if k.upper().startswith('INPUT_')}))
elif what == 'val':
    v = os.environ.get('V')
    P(sys.argv[2], json.dumps(v))
elif what == 'cwd':
    P(sys.argv[2], json.dumps(os.path.basename(os.getcwd())))
elif what == 'envs':
    for k in sys.argv[2:]:
        P('env_' + k, json.dumps(os.environ.get(k)))
'''

DUMP_JS = r'''const c = process.env.XL || 'nocase';
const esc = s => s.replace(/[\u007f-\uffff]/g, ch => '\\u' + ch.charCodeAt(0).toString(16).padStart(4, '0'));
const o = {};
for (const k of Object.keys(process.env).sort()) if (/^INPUT_/i.test(k)) o[k] = process.env[k];
console.log(`DIFF::${c}.ienv=${esc(JSON.stringify(o))}`);
console.log(`DIFF::${c}.ran_%PHASE%=yes`);
'''

OSES = '[ubuntu-latest, windows-latest]'


def q(s):
    return json.dumps(s, ensure_ascii=False)


class Fx:
    def __init__(self, name):
        self.dir = os.path.join(ROOT, 'fixtures', name)
        if os.path.exists(self.dir):
            shutil.rmtree(self.dir)
        os.makedirs(self.dir)
        self.w('xl.py', XL_PY)
        self.w('sub/keep.txt', 'x\n')

    def w(self, rel, text):
        p = os.path.join(self.dir, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)

    def action(self, name, yml, js=None):
        """js: {file: phase} node scripts in the action dir."""
        self.w(f'.github/actions/{name}/action.yml', yml)
        for f, phase in (js or {}).items():
            self.w(f'.github/actions/{name}/{f}', DUMP_JS.replace('%PHASE%', phase))

    def workflow(self, file, steps, cases, env='', oses=OSES, extra_jobs=''):
        """steps: yaml text of the case steps (indented 6). cases: step ids whose outcome to print."""
        outs = '\n'.join(f'          echo "DIFF::{c}.o=${{{{ steps.{c}.outcome }}}}/${{{{ steps.{c}.conclusion }}}}"'
                         for c in cases)
        text = f'''name: {file}
on: push
jobs:
  t:
    strategy: {{ fail-fast: false, matrix: {{ os: {oses} }} }}
    runs-on: ${{{{ matrix.os }}}}
    env: {{ XE: job-env{env} }}
    steps:
      - uses: actions/checkout@v4
{steps.rstrip()}
      - if: always()
        shell: bash
        run: |
{outs if outs else '          echo none'}
{extra_jobs}'''
        self.w(f'.github/workflows/{file}.yml', text)


def step(case, uses, with_=None, env=None, extra=''):
    L = [f'      - id: {case}', f'        uses: {uses}', '        continue-on-error: true', '        if: always()']
    e = {'XL': case}
    e.update(env or {})
    L.append('        env: { ' + ', '.join(f'{k}: {q(v)}' for k, v in e.items()) + ' }')
    if extra:
        L += ['        ' + x for x in extra.strip('\n').split('\n')]
    if with_ is not None:
        L.append('        with:')
        for k, v in with_:
            L.append(f'          {k}: {v}')
    return '\n'.join(L) + '\n'


# composite step that prints toJSON(inputs) and INPUT_* env
CDUMP = '''    - shell: bash
      env: { J: "${{ toJSON(inputs) }}" }
      run: python "$GITHUB_WORKSPACE/xl.py" inputs
'''

INPUTS_DECL = '''inputs:
  foo: { description: d }
  My-Input: { description: d }
  my.input: { description: d }
  my input: { description: d }
  2digit: { description: d }
  Ünï: { description: d }
  CamelCase: { description: d, default: cd }
  dnum: { description: d, default: 1.50 }
  dbool: { description: d, default: True }
  dnull: { description: d, default: ~ }
  dhex: { description: d, default: 0x1F }
  dmulti:
    description: d
    default: |
      a
      b
  dref: { description: d, default: "${{ github.ref }}" }
  dreq: { description: d, required: true }
  dempty: { description: d, default: "" }
'''


def node_action(fx, name, decl, using='node24', extra_runs='', files=None):
    fx.action(name, f'''name: {name}
description: d
{decl}runs:
  using: {using}
  main: index.js
{extra_runs}''', files or {'index.js': 'main'})


def comp_action(fx, name, decl, steps=CDUMP, extra=''):
    fx.action(name, f'''name: {name}
description: d
{decl}{extra}runs:
  using: composite
  steps:
{steps}''')


WITH_CASES = {
    'none': None,
    'case': [('FOO', 'a'), ('my-input', 'b'), ('MY.INPUT', 'c'), ('CAMELCASE', 'e'), ('ünï', 'u')],
    'space': [('My Input', 'd'), ('2DIGIT', 'g')],
    'undecl': [('zzz', 'e'), ('Zzz2', 'f'), ('with key', 'g'), ('a-b.c', 'h')],
    'types': [('foo', '1.50'), ('My-Input', 'True'), ('my.input', '~'), ('my input', '0x1F'), ('dempty', "''"),
              ('CamelCase', '1e3'), ('2digit', '010'), ('dnum', '""'), ('dbool', '')],
    'types2': [('My-Input', 'yes'), ('my.input', 'NULL'), ('my input', '+1'),
               ('CamelCase', '-.5'), ('dnum', 'FALSE'), ('dbool', '"True"')],
    'multi': [('foo', '|\n            l1\n            l2\n'), ('My-Input', '>-\n            f1\n            f2')],
    'expr': [('foo', "${{ 1.50 }}"), ('My-Input', '${{ true }}'), ('my.input', '${{ null }}'),
             ('my input', "'${{ 0x1F }}'"), ('2digit', "\"${{ '' }}\""), ('dempty', '"a${{ null }}b"'),
             ('CamelCase', "${{ 1e3 }}"), ('dnum', "${{ -0.0 == 0 }}"), ('dbool', "${{ inputs.foo }}")],
    'req': [('dreq', 'given')],
}


def gen_inputs(fx):
    node_action(fx, 'nin', INPUTS_DECL)
    comp_action(fx, 'cin', INPUTS_DECL)
    steps, cases = '', []
    for k, w in WITH_CASES.items():
        for kind in ('n', 'c'):
            cid = f'{kind}_{k}'
            steps += step(cid, f'./.github/actions/{kind}in', w)
            cases.append(cid)
    fx.workflow('inputs', steps, cases)


DEFAULT_EXPRS = {
    'ref': 'github.ref', 'jobenv': 'env.XE', 'stepenv': 'env.XS', 'otherin': 'inputs.other',
    'otherdef': 'inputs.odef', 'runner': 'runner.os', 'matrix': 'matrix.os', 'job': 'job.status',
    'strategy': 'strategy.job-total', 'steps': 'steps.pre.outputs.v', 'vars': "vars.NOPE || 'novars'",
    'secrets': "secrets.GITHUB_TOKEN != ''", 'needs': 'toJSON(needs)', 'hash': "hashFiles('xl.py') != ''",
    'success': 'success()', 'always': 'always()', 'apath': "github.action_path != ''",
    'evname': "format('{0}-{1}', github.event_name, github.ref_type)", 'envjob': 'env.XL',
}


def gen_defaults(fx):
    steps, cases = '', []
    steps += '''      - id: pre
        shell: bash
        run: echo "v=prev" >> "$GITHUB_OUTPUT"
'''
    for k, e in DEFAULT_EXPRS.items():
        decl = f'''inputs:
  other: {{ description: d }}
  odef: {{ description: d, default: odefv }}
  d: {{ description: d, default: "${{{{ {e} }}}}" }}
'''
        node_action(fx, f'nd_{k}', decl)
        comp_action(fx, f'cd_{k}', decl)
        for kind in ('n', 'c'):
            cid = f'{kind}d_{k}'
            steps += step(cid, f'./.github/actions/{cid}', [('other', 'given')], env={'XS': 'step-env'})
            cases.append(cid)
    fx.workflow('defaults', steps, cases)


def gen_composite(fx):
    # if: with inputs (string 'false' is truthy)
    comp_action(fx, 'c_if', 'inputs:\n  flag: { description: d }\n', '''    - if: inputs.flag == 'true'
      shell: bash
      run: echo "DIFF::$XL.cmp=yes"
    - if: ${{ inputs.flag }}
      shell: bash
      run: echo "DIFF::$XL.truthy=yes"
    - if: inputs.flag
      shell: bash
      run: echo "DIFF::$XL.bare=yes"
    - if: inputs.FLAG == 'TRUE'
      shell: bash
      run: echo "DIFF::$XL.ci=yes"
''')
    # env layering
    comp_action(fx, 'c_env', '', '''    - shell: bash
      env: { A: inner, XEXPR: "${{ env.A }}-${{ env.B }}-${{ env.XE }}" }
      run: python "$GITHUB_WORKSPACE/xl.py" envs A B XE XEXPR
    - shell: bash
      run: |
        echo "GE=from-composite" >> "$GITHUB_ENV"
        python "$GITHUB_WORKSPACE/xl.py" envs A B
    - shell: bash
      env: { XL: "${{ env.XL }}-2" }
      run: python "$GITHUB_WORKSPACE/xl.py" envs GE A
''')
    # working-directory
    comp_action(fx, 'c_wd', '', '''    - shell: bash
      working-directory: sub
      run: python "$GITHUB_WORKSPACE/xl.py" cwd sub
    - shell: bash
      working-directory: ${{ github.action_path }}
      run: python "$GITHUB_WORKSPACE/xl.py" cwd apath
    - shell: bash
      run: python "$GITHUB_WORKSPACE/xl.py" cwd none
''')
    # continue-on-error inside composite
    comp_action(fx, 'c_coe', '', '''    - id: bad
      shell: bash
      continue-on-error: true
      run: exit 3
    - shell: bash
      env: { V: "${{ steps.bad.outcome }}/${{ steps.bad.conclusion }}/${{ job.status }}/${{ success() }}" }
      run: python "$GITHUB_WORKSPACE/xl.py" val after
''')
    comp_action(fx, 'c_coe_expr', 'inputs:\n  coe: { description: d, default: "true" }\n', '''    - id: bad
      shell: bash
      continue-on-error: ${{ inputs.coe == 'true' }}
      run: exit 3
    - shell: bash
      env: { V: "${{ steps.bad.outcome }}/${{ steps.bad.conclusion }}" }
      run: python "$GITHUB_WORKSPACE/xl.py" val after
''')
    # nesting 3 deep + relative uses + action_path
    comp_action(fx, 'c_n1', 'inputs:\n  v: { description: d }\n', '''    - uses: ./.github/actions/c_n2
      with: { v: "${{ inputs.v }}-1" }
    - shell: bash
      env: { V: "${{ github.action_path }}" }
      run: python -c "import os,json;v=os.environ['V'].replace(chr(92),'/');print('DIFF::'+os.environ['XL']+'.ap1='+json.dumps(v.split('/')[-1]))"
''')
    comp_action(fx, 'c_n2', 'inputs:\n  v: { description: d }\n', '''    - uses: ./.github/actions/c_n3
      with: { v: "${{ inputs.v }}-2" }
''')
    comp_action(fx, 'c_n3', 'inputs:\n  v: { description: d }\n', '''    - shell: bash
      env: { V: "${{ inputs.v }}-3|${{ toJSON(inputs) }}" }
      run: python "$GITHUB_WORKSPACE/xl.py" val deep
    - shell: bash
      run: python -c "import os,json;v=os.environ.get('GITHUB_ACTION_PATH','').replace(chr(92),'/');print('DIFF::'+os.environ['XL']+'.gap3='+json.dumps(v.split('/')[-1]))"
''')
    # step outputs / composite outputs
    comp_action(fx, 'c_out', '', '''    - id: s
      shell: bash
      run: |
        echo "a=1" >> "$GITHUB_OUTPUT"
        echo "B=2" >> "$GITHUB_OUTPUT"
''', extra='''outputs:
  x: { description: d, value: "${{ steps.s.outputs.a }}" }
  Y: { description: d, value: "${{ steps.s.outputs.b }}" }
  z: { description: d, value: "${{ steps.s.outputs.B }}-${{ steps.s.outcome }}" }
''')
    # contexts in composite
    comp_action(fx, 'c_ctx', '', '''    - shell: bash
      env: { V: "${{ matrix.os != '' }}|${{ strategy.job-total }}|${{ job.status }}|${{ runner.os != '' }}|${{ github.event_name }}" }
      run: python "$GITHUB_WORKSPACE/xl.py" val ctx
''')
    # name expression and shell expression
    comp_action(fx, 'c_shell', 'inputs:\n  sh: { description: d, default: bash }\n', '''    - shell: ${{ inputs.sh }}
      run: python "$GITHUB_WORKSPACE/xl.py" val shellexpr
''')
    # failing composite step then always() and failure()
    comp_action(fx, 'c_fail', '', '''    - shell: bash
      run: exit 4
    - if: always()
      shell: bash
      env: { V: "${{ job.status }}/${{ success() }}/${{ failure() }}" }
      run: python "$GITHUB_WORKSPACE/xl.py" val alw
    - if: failure()
      shell: bash
      run: echo "DIFF::$XL.fail=yes"
    - shell: bash
      run: echo "DIFF::$XL.next=yes"
''')
    steps = ''
    cases = []
    for cid, w, env in [('c_if_t', [('flag', 'true')], None), ('c_if_f', [('flag', 'false')], None),
                        ('c_if_e', [('flag', "''")], None), ('c_if_U', [('flag', 'TRUE')], None),
                        ('c_env', None, {'A': 'caller', 'B': 'caller'}), ('c_wd', None, None),
                        ('c_coe', None, None), ('c_coe_expr', None, None), ('c_n1', [('v', 'x')], None),
                        ('c_out', None, None), ('c_ctx', None, None), ('c_shell', None, None),
                        ('c_fail', None, None)]:
        uses = './.github/actions/' + (cid[:4] if cid.startswith('c_if') else cid)
        steps += step(cid, uses, w, env)
        cases.append(cid)
    steps += '''      - if: always()
        shell: bash
        env:
          V: "${{ steps.c_out.outputs.x }}|${{ steps.c_out.outputs.Y }}|${{ steps.c_out.outputs.y }}|${{ steps.c_out.outputs.z }}|${{ env.GE }}"
        run: echo "DIFF::outs=$V"
'''
    fx.workflow('composite', steps, cases)


def gen_meta(fx):
    """One file per metadata case (a bad action.yml may refuse the file)."""
    meta = {}
    # action.yml and action.yaml both present
    fx.action('m_both', 'name: yml\ndescription: d\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::$XL.which=yml"\n')
    fx.w('.github/actions/m_both/action.yaml', 'name: yaml\ndescription: d\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::$XL.which=yaml"\n')
    meta['m_both'] = None
    fx.w('.github/actions/m_yaml/action.yaml', 'name: yaml\ndescription: d\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::$XL.which=yaml"\n')
    meta['m_yaml'] = None
    RUNC = 'runs:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::$XL.ran=yes"\n'
    fx.action('m_unknown', 'name: u\ndescription: d\nfoo: bar\n' + RUNC)
    fx.action('m_unknown_in', 'name: u\ndescription: d\ninputs:\n  a: { description: d, foo: bar }\n' + RUNC)
    fx.action('m_unknown_runs', 'name: u\ndescription: d\nruns:\n  using: composite\n  foo: bar\n  steps:\n    - shell: bash\n      run: echo "DIFF::$XL.ran=yes"\n')
    fx.action('m_noname', RUNC)
    fx.action('m_nodesc', 'name: n\n' + RUNC)
    fx.action('m_COMPOSITE', 'name: n\ndescription: d\nruns:\n  using: Composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::$XL.ran=yes"\n')
    fx.action('m_branding', 'name: n\ndescription: d\nauthor: me\nbranding: { icon: zap, color: purple }\n' + RUNC)
    fx.action('m_brand_bad', 'name: n\ndescription: d\nbranding: { icon: nosuchicon, color: nosuchcolor }\n' + RUNC)
    fx.action('m_inputs_null', 'name: n\ndescription: d\ninputs:\n  a:\n' + RUNC)
    fx.action('m_inputs_list', 'name: n\ndescription: d\ninputs: [a, b]\n' + RUNC)
    fx.action('m_default_obj', 'name: n\ndescription: d\ninputs:\n  a: { description: d, default: { x: 1 } }\n' + RUNC)
    fx.action('m_dupinput', 'name: n\ndescription: d\ninputs:\n  foo: { description: d, default: lo }\n  Foo: { description: d, default: up }\n'
              + 'runs:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::$XL.foo=${{ inputs.foo }}"\n')
    fx.action('m_req_str', 'name: n\ndescription: d\ninputs:\n  a: { description: d, required: "yes" }\n' + RUNC)
    fx.action('m_outnoval', 'name: n\ndescription: d\noutputs:\n  x: { description: d }\n' + RUNC)
    fx.action('m_noshell', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - run: echo "DIFF::$XL.ran=yes"\n')
    fx.action('m_noshell_iff', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - if: false\n      run: echo "DIFF::$XL.ran=yes"\n    - shell: bash\n      run: echo "DIFF::$XL.second=yes"\n')
    fx.action('m_steps_empty', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps: []\n')
    fx.action('m_timeout', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      timeout-minutes: 5\n      run: echo "DIFF::$XL.ran=yes"\n')
    fx.action('m_secrets', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      env: { V: "${{ secrets.GITHUB_TOKEN != \'\' }}" }\n      run: echo "DIFF::$XL.ran=$V"\n')
    fx.action('m_needs', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      env: { V: "${{ toJSON(needs) }}" }\n      run: echo "DIFF::$XL.ran=$V"\n')
    fx.action('m_vars', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      env: { V: "${{ vars.NOPE || \'none\' }}" }\n      run: echo "DIFF::$XL.ran=$V"\n')
    fx.action('m_inputs_default_inputs', 'name: n\ndescription: d\ninputs:\n  a: { description: d, default: "${{ inputs.b }}" }\n  b: { description: d, default: bdef }\n'
              + 'runs:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::$XL.a=${{ inputs.a }}"\n')
    fx.action('m_cuses_step_with', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - uses: ./.github/actions/m_noname\n      with: { zz: 1 }\n')
    fx.action('m_cuses_id_dup', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - id: a\n      shell: bash\n      run: echo "DIFF::$XL.a1=yes"\n    - id: A\n      shell: bash\n      run: echo "DIFF::$XL.a2=yes"\n')
    fx.action('m_cstep_name_expr', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - name: n-${{ inputs.nope }}\n      shell: bash\n      run: echo "DIFF::$XL.ran=yes"\n')
    fx.action('m_cstep_wd_expr', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      working-directory: ${{ inputs.nope }}\n      run: python "$GITHUB_WORKSPACE/xl.py" cwd wd\n')
    fx.action('m_cstep_env_in_uses', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - uses: ./.github/actions/nleaf\n      env: { XL: m_cstep_env_in_uses }\n      with: { a: "${{ github.action_path != \'\' }}" }\n')
    for k in list(fx_actions(fx)):
        if k.startswith('m_') and k not in meta:
            meta[k] = None
    # node metadata
    node_action(fx, 'nleaf', 'inputs:\n  a: { description: d }\n')
    for k, using in [('Node24', 'Node24'), ('NODE24', 'NODE24'), ('node18', 'node18'), ('node', 'node'),
                     ('nodeX', ' node24 ')]:
        fx.action('mn_using_' + k, f'name: n\ndescription: d\nruns:\n  using: "{using}"\n  main: index.js\n', {'index.js': 'main'})
        meta['mn_using_' + k] = None
    fx.action('mn_dist', 'name: n\ndescription: d\nruns:\n  using: node24\n  main: ./dist/x.js\n', {'dist/x.js': 'main'})
    fx.action('mn_dotdot', 'name: n\ndescription: d\nruns:\n  using: node24\n  main: ../nleaf/index.js\n')
    fx.action('mn_missing', 'name: n\ndescription: d\nruns:\n  using: node24\n  main: nope.js\n')
    fx.action('mn_nomain', 'name: n\ndescription: d\nruns:\n  using: node24\n')
    fx.action('mn_pre', 'name: n\ndescription: d\nruns:\n  using: node24\n  pre: pre.js\n  main: index.js\n  post: post.js\n',
              {'pre.js': 'pre', 'index.js': 'main', 'post.js': 'post'})
    for k, cond in [('pif_linux', "runner.os == 'Linux'"), ('pif_fail', 'failure()'), ('pif_always', 'always()'),
                    ('pif_success', 'success()'), ('pif_false', 'false'), ('pif_bad', 'inputs.nope.x == 1'),
                    ('pif_input', "inputs.a == 'yes'"), ('pif_env', "env.XL != ''")]:
        fx.action('mn_' + k, f'name: n\ndescription: d\ninputs:\n  a: {{ description: d, default: "yes" }}\nruns:\n  using: node24\n  main: index.js\n  post: post.js\n  post-if: "{cond}"\n',
                  {'index.js': 'main', 'post.js': 'post'})
    fx.action('mn_depr', 'name: n\ndescription: d\ninputs:\n  old: { description: d, deprecationMessage: "use new" }\n  new: { description: d }\nruns:\n  using: node24\n  main: index.js\n')
    fx.action('mn_post_only', 'name: n\ndescription: d\nruns:\n  using: node24\n  main: index.js\n  post: post.js\n  post-if: failure()\n',
              {'index.js': 'main', 'post.js': 'post'})
    for k in list(fx_actions(fx)):
        if k.startswith('mn_') and k not in meta:
            meta[k] = None
    special_with = {'mn_depr': [('old', 'x')], 'm_dupinput': None}
    for k in sorted(meta):
        steps = step(k, f'./.github/actions/{k}', special_with.get(k))
        fx.workflow('meta_' + k, steps, [k])
    # failure() post-if after a failed job
    steps = step('mn_pif_fail_f', './.github/actions/mn_pif_fail') + '''      - shell: bash
        run: exit 1
'''
    fx.workflow('meta_post_after_fail', steps, ['mn_pif_fail_f'])
    # if: false around a broken action (no shell) - GitHub never loads it
    steps = step('m_noshell_skipped', './.github/actions/m_noshell').replace('if: always()', 'if: false')
    fx.workflow('meta_noshell_skipped', steps, ['m_noshell_skipped'])


def fx_actions(fx):
    return os.listdir(os.path.join(fx.dir, '.github', 'actions'))


def gen_with_load(fx):
    """with: values that GitHub may refuse at load: one file each."""
    node_action(fx, 'wl', 'inputs:\n  a: { description: d }\n  A2: { description: d }\n')
    for k, w in [('obj', [('a', '{ x: 1 }')]), ('arr', [('a', '[1, 2]')]), ('dup', [('a', 'lo'), ('A', 'up')]),
                 ('arrexpr', [('a', "${{ fromJSON('[1]') }}")]), ('objexpr', [('a', '${{ github.event.repository.owner }}')]),
                 ('exprkey', [('${{ github.ref }}', 'x')]), ('emptykey', [('""', 'x')]),
                 ('lit_0o17', [('a', '0o17')]), ('lit_0b11', [('a', '0b11')]), ('lit_1_000', [('a', '1_000')]),
                 ('lit_inf', [('a', '.inf')]), ('lit_nan', [('a', '.NaN')]), ('lit_date', [('a', '2001-12-14')]),
                 ('nullwith', 'NULLWITH'), ('emptywith', 'EMPTYWITH')]:
        cid = 'wl_' + k
        if w == 'NULLWITH':
            s = step(cid, './.github/actions/wl') + '        with:\n'
        elif w == 'EMPTYWITH':
            s = step(cid, './.github/actions/wl') + '        with: {}\n'
        else:
            s = step(cid, './.github/actions/wl', w)
        fx.workflow('with_' + k, s, [cid])

PAPY = 'python -c "import os,json,sys;v=os.environ.get(sys.argv[1],\'\').replace(chr(92),\'/\');print(\'DIFF::\'+os.environ[\'XL\']+\'.\'+sys.argv[2]+\'=\'+json.dumps(v.rstrip(\'/\').split(\'/\')[-1]))"'


def gen_round2(fx):
    # relative uses: inside a composite: ./ is the workspace, not the action dir
    fx.action('r_rel', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - uses: ./c_leaf\n')
    leaf = 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::$XL.which=%s"\n'
    fx.w('c_leaf/action.yml', leaf % 'root')
    fx.w('.github/actions/r_rel/c_leaf/action.yml', leaf % 'actiondir')
    # GITHUB_ACTION_PATH / github.action_path at level 1, nested, and after the nested call
    fx.action('r_gap', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n'
              f'    - shell: bash\n      run: {PAPY} GITHUB_ACTION_PATH gap_l1\n'
              '    - uses: ./.github/actions/r_gap2\n'
              f'    - shell: bash\n      run: {PAPY} GITHUB_ACTION_PATH gap_after\n'
              '    - shell: bash\n      env: { AP: "${{ github.action_path }}" }\n'
              f'      run: {PAPY} AP ap_after\n')
    fx.action('r_gap2', 'name: n\ndescription: d\nruns:\n  using: composite\n  steps:\n'
              f'    - shell: bash\n      run: {PAPY} GITHUB_ACTION_PATH gap_l2\n'
              '    - shell: bash\n      env: { AP: "${{ github.action_path }}" }\n'
              f'      run: {PAPY} AP ap_l2\n')
    # outputs without value, read by the caller
    fx.action('r_outnoval', 'name: n\ndescription: d\noutputs:\n  x: { description: d }\nruns:\n  using: composite\n  steps:\n'
              '    - shell: bash\n      run: echo "x=fromstep" >> "$GITHUB_OUTPUT"\n')
    # node action writes an output that is not declared / declared
    node_action(fx, 'r_nout', 'outputs:\n  dec: { description: d }\n', files={'index.js': 'main'})
    fx.w('.github/actions/r_nout/index.js', 'const fs=require("fs");fs.appendFileSync(process.env.GITHUB_OUTPUT,"dec=1"+String.fromCharCode(10)+"undec=2"+String.fromCharCode(10));console.log("DIFF::"+process.env.XL+".ran_main=yes");\n')
    steps = ''
    for cid in ('r_rel', 'r_gap', 'r_outnoval', 'r_nout'):
        steps += step(cid, './.github/actions/' + cid)
    steps += """      - if: always()
        shell: bash
        env: { V: "${{ steps.r_outnoval.outputs.x }}|${{ steps.r_nout.outputs.dec }}|${{ steps.r_nout.outputs.undec }}|${{ toJSON(steps.r_outnoval.outputs) }}" }
        run: echo "DIFF::r2outs=$V"
"""
    fx.workflow('round2', steps, ['r_rel', 'r_gap', 'r_outnoval', 'r_nout'])
    # absolute runs.main (ubuntu only)
    fx.action('r_absmain', 'name: n\ndescription: d\nruns:\n  using: node24\n  main: /tmp/xlabs/x.js\n')
    steps = """      - shell: bash
        run: mkdir -p /tmp/xlabs && cp .github/actions/nleaf/index.js /tmp/xlabs/x.js
""" + step('r_absmain', './.github/actions/r_absmain')
    fx.workflow('round2_absmain', steps, ['r_absmain'], oses='[ubuntu-latest]')
    # docker action (ubuntu only): lci without docker should report a gap, not pass
    fx.action('r_docker', 'name: n\ndescription: d\ninputs:\n  my input: { description: d, default: dd }\nruns:\n  using: docker\n  image: Dockerfile\n')
    fx.w('.github/actions/r_docker/Dockerfile', 'FROM alpine:3.20\nENTRYPOINT ["sh", "-c", "echo DIFF::r_docker.ienv=$INPUT_MY_INPUT"]\n')
    fx.workflow('round2_docker', step('r_docker', './.github/actions/r_docker'), ['r_docker'], oses='[ubuntu-latest]')


def main(rnd):
    fx = Fx(f'xl-fuzz{rnd}')
    if int(rnd) >= 2:  # round 2: composite topics (fixed ids) + new cases only
        node_action(fx, 'nleaf', 'inputs:' + chr(10) + '  a: { description: d }' + chr(10))
        gen_composite(fx)
        gen_round2(fx)
    else:
        gen_inputs(fx)
        gen_defaults(fx)
        gen_composite(fx)
        gen_meta(fx)
        gen_with_load(fx)
    n = len(os.listdir(os.path.join(fx.dir, '.github', 'workflows')))
    print(fx.dir, n, 'workflows', len(fx_actions(fx)), 'actions')


if __name__ == '__main__':
    main(sys.argv[1])
