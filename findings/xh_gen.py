"""XH: differential fuzz of environment variables and PATH (lci vs GitHub).

  python findings/xh_gen.py <round>     write fixtures/xh-fuzz<round> and fixtures/xh-load<round>

Readers print DIFF::<id>=<enc>. enc: `unset`, or json.dumps(value) (ASCII, quotes show spaces),
or len<N>_<sha10> for values over 100 chars. Reserved-name cases print a class:
user (the value the case set) / unset / empty / other (a runner value).
xh-fuzz<round>: one workflow file per topic; poison cases (PATH, HOME, file-command vars,
huge values, env-file parse errors) get a job each.
xh-load<round>: one workflow file per load-risky case (compare per file: findings/xd_files.py).
"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OSES = ['ubuntu-latest', 'windows-latest']

PRE = r'''import os, json, hashlib, sys
def E(v):
    if v is None: return 'unset'
    if len(v) > 100: return 'len%d_%s' % (len(v), hashlib.sha256(v.encode('utf-8', 'surrogatepass')).hexdigest()[:10])
    return json.dumps(v)
def P(k, v): print('DIFF::%s=%s' % (k, v), flush=True)
def G(n): return os.environ.get(n)
def J(t): return json.loads(t)
def C(v, user='xhuser'):
    if v is None: return 'unset'
    if v == user: return 'user'
    if v == '': return 'empty'
    return 'other'
'''


def q(s):
    return json.dumps(s, ensure_ascii=False).replace('\x7f', '\\u007f')


def ctx(e):
    """python expression: the value of the GitHub expression e, via toJSON."""
    return "J(r'''${{ toJSON(%s) }}''')" % e


def envref(name):
    if all(c.isalnum() or c == '_' for c in name) and not name[0].isdigit() and name.isascii():
        return 'env.' + name
    return "env['%s']" % name


class W:
    def __init__(self, name, env=None, extra=''):
        self.lines = [f'name: {name}', 'on: push']
        if extra:
            self.lines += extra.rstrip('\n').split('\n')
        if env:
            self.lines.append('env:')
            for k, v in env.items():
                self.lines.append(f'  {q(k)}: {v if isinstance(v, Raw) else q(v)}')
        self.lines.append('jobs:')

    def job(self, jid, steps, env=None, extra='', oses=OSES):
        L = self.lines
        L.append(f'  {jid}:')
        L.append('    strategy: { fail-fast: false, matrix: { os: [%s] } }' % ', '.join(oses))
        L.append('    runs-on: ${{ matrix.os }}')
        if extra:
            L += ['    ' + x for x in extra.rstrip('\n').split('\n')]
        if env:
            L.append('    env:')
            for k, v in env.items():
                L.append(f'      {q(k)}: {v if isinstance(v, Raw) else q(v)}')
        L.append('    steps:')
        for s in steps:
            L += ['      ' + x for x in s.rstrip('\n').split('\n')]

    def write(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(self.lines) + '\n')


class Raw(str):
    pass


def block(text, indent=4):
    pad = ' ' * indent
    return '\n'.join(pad + l if l else '' for l in text.rstrip('\n').split('\n'))


def step(run, shell='python', env=None, extra='', name=None):
    out = []
    if name:
        out.append(f'- name: {q(name)}')
        out.append(f'  shell: {shell}')
    else:
        out.append(f'- shell: {shell}')
    if extra:
        out += ['  ' + x for x in extra.rstrip('\n').split('\n')]
    if env:
        out.append('  env:')
        for k, v in env.items():
            out.append(f'    {q(k)}: {v if isinstance(v, Raw) else q(v)}')
    body = (PRE + run) if shell == 'python' else run
    out.append('  run: |')
    out.append(block(body, 4))
    return '\n'.join(out)


def write_file(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


# ---------------------------------------------------------------- precedence
LEVELS = 'WJGS'


def combos():
    out = []
    for m in range(1, 16):
        c = ''.join(LEVELS[i] for i in range(4) if m & (1 << i))
        out.append(c)
    return out


def gen_prec(fx):
    cs = combos()
    wenv = {f'P_{c}': 'w' for c in cs if 'W' in c}
    wenv['WREF'] = 'wref'
    w = W('prec', env=wenv)
    jenv = {f'P_{c}': 'j' for c in cs if 'J' in c}
    # job env that reads workflow env and its own level
    jenv['WD'] = 'wd_j'
    jenv['WD2'] = 'wd_j'
    outputs = '\n'.join(f'  o_{c}: ${{{{ env.P_{c} }}}}' for c in cs)
    outputs += '\n  o_late: ${{ env.LATE }}\n  o_cg: ${{ env.CG }}'
    extra = 'outputs:\n' + outputs
    ge = '\n'.join(f"f.write('P_{c}=g\\n')" for c in cs if 'G' in c)
    s1 = step(f"""for d in ('wd_j', 'wd_g', 'wd_s', 'wd_w'):
    os.makedirs(d, exist_ok=True)
with open(os.environ['GITHUB_ENV'], 'a') as f:
{block(ge + chr(10) + "f.write('WD2=wd_g\\n')", 4)}
for c in {cs!r}:
    P('a_' + c, E(G('P_' + c)))
""", name='ge')
    senv = {f'P_{c}': 's' for c in cs if 'S' in c}
    senv.update({f'E_{c}': Raw(f'${{{{ env.P_{c} }}}}') for c in cs})
    senv['SSELF'] = 'ss'
    senv['SREF'] = Raw('${{ env.SSELF }}')
    rd = '\n'.join(f"P('p_{c}', E(G('P_{c}')))\nP('r_{c}', E({ctx('env.P_' + c)}))\nP('e_{c}', E(G('E_{c}')))" for c in cs)
    rd += "\nfor k in ('SREF', 'SSELF'):\n    P('ref_' + k, E(G(k)))\n"
    s2 = step(rd, env=senv, name='rd ${{ env.P_WJGS }} ${{ env.P_S }} ${{ env.P_G }}', extra='id: rd')
    nx = '\n'.join(f"P('n_{c}', E(G('P_{c}')))\nP('m_{c}', E({ctx('env.P_' + c)}))" for c in cs)
    s3 = step(nx, name='nx ${{ env.P_WJGS }} ${{ env.P_S }}')
    ifs = []
    for c, val in [('S', 's'), ('GS', 'g'), ('GS', 's'), ('JG', 'g'), ('JG', 'j'), ('WJ', 'j'), ('WJGS', 'g'), ('WJGS', 's')]:
        ifs.append(step(f"P('if_{c}_{val}', 'ran')", env={f'P_{c}': 's'} if 'S' in c else None,
                        extra=f"if: env.P_{c} == '{val}'"))
    comp = step  # placeholder
    uses = '\n'.join([
        '- uses: ./.github/actions/xhc',
        '  id: comp',
        '  with:',
        '    v: ${{ env.P_GS }}',
        '    vs: ${{ env.P_S }}',
        '    vj: ${{ env.P_JG }}',
        '  env:',
        '    P_GS: s',
        '    P_S: s',
        '    P_WJGS: s',
        '    CS: caller',
    ])
    after = step("""for k in ('CG', 'P_W', 'P_GS', 'P_WJGS', 'CS', 'CSTEP'):
    P('after_' + k, E(G(k)))
P('afterc_CG', E(%s))
P('afterc_P_W', E(%s))
P('comp_out', E(%s))
""" % (ctx('env.CG'), ctx('env.P_W'), ctx('steps.comp.outputs.o')), name='after composite')
    wd1 = step("P('wd_s', E(os.path.relpath(os.getcwd(), os.environ['GITHUB_WORKSPACE'])))",
               env={'WD': 'wd_s'}, extra='working-directory: ${{ env.WD }}')
    wd2 = step("P('wd_g', E(os.path.relpath(os.getcwd(), os.environ['GITHUB_WORKSPACE'])))",
               extra='working-directory: ${{ env.WD2 }}')
    coe = step("sys.exit(3)", env={'COE': 'true'}, extra="id: coe\ncontinue-on-error: ${{ env.COE == 'true' }}")
    coe2 = step("P('coe_outcome', '${{ steps.coe.outcome }}')\nP('coe_conclusion', '${{ steps.coe.conclusion }}')",
                extra='if: always()')
    tmo = step("P('tmo', E(%s))" % ctx('env.TMO'), env={'TMO': '1'}, extra='id: tmo\ncontinue-on-error: true\ntimeout-minutes: ${{ fromJSON(env.TMO) }}')
    tmo2 = step("P('tmo_outcome', '${{ steps.tmo.outcome }}')", extra='if: always()')
    post = '\n'.join(['- uses: ./.github/actions/xhp', '  env:', '    PS: s'])
    late = step("""import pathlib
d = os.path.join(os.environ['RUNNER_TEMP'], 'xhp_late')
os.makedirs(d, exist_ok=True)
with open(os.environ['GITHUB_ENV'], 'a') as f:
    f.write('LATE=late\\nP_W=late\\n')
with open(os.environ['GITHUB_PATH'], 'a') as f:
    f.write(d + '\\n')
""", name='late')
    last = step("P('last_late', E(G('LATE')))\nP('last_P_W', E(G('P_W')))")
    w.job('prec', ['- uses: actions/checkout@v4', s1, s2, s3] + ifs + [uses, after, wd1, wd2, coe, coe2, post, late, last, tmo, tmo2],
          env=jenv, extra=extra)
    outs = '\n'.join(f"P('o_{c}', E(%s))" % ctx(f'needs.prec.outputs.o_{c}') for c in cs)
    outs += "\nP('o_late', E(%s))\nP('o_cg', E(%s))" % (ctx('needs.prec.outputs.o_late'), ctx('needs.prec.outputs.o_cg'))
    w.job('outs', [step(outs)], extra='needs: prec\nif: always()')
    # defaults.run with env
    d1 = step("""os.makedirs('sub', exist_ok=True)
with open(os.environ['GITHUB_ENV'], 'a') as f:
    f.write('DWD=sub\\n')
P('dwd1', E(os.path.relpath(os.getcwd(), os.environ['GITHUB_WORKSPACE'])))
""")
    d2 = step("P('dwd2', E(os.path.relpath(os.getcwd(), os.environ['GITHUB_WORKSPACE'])))")
    d3 = step("P('dwd3', E(os.path.relpath(os.getcwd(), os.environ['GITHUB_WORKSPACE'])))", env={'DWD': 'sub'})
    w.job('dflt', [d1, d2, d3], env={'DWD': '.'}, extra='defaults:\n  run:\n    working-directory: ${{ env.DWD }}')
    sh1 = ['- run: |', "    print('DIFF::dsh1=py')", "    import os", "    open(os.environ['GITHUB_ENV'], 'a').write('SH=bash\\n')",
           '- id: s2', '  continue-on-error: true', '  run: echo DIFF::dsh2=bash',
           '- id: s3', '  continue-on-error: true', '  env:', '    SH: bash', '  run: echo DIFF::dsh3=bash',
           '- if: always()', '  shell: bash',
           '  run: echo "DIFF::dsh_out=${{ steps.s2.outcome }}-${{ steps.s3.outcome }}"']
    w.job('dfsh', ['\n'.join(sh1)], env={'SH': 'python'}, extra='defaults:\n  run:\n    shell: ${{ env.SH }}')
    w.write(os.path.join(fx, '.github', 'workflows', 'prec.yml'))
    # composite action
    act = f"""name: xhc
description: env levels inside a composite
inputs:
  v: {{ description: v }}
  vs: {{ description: vs }}
  vj: {{ description: vj }}
outputs:
  o: {{ description: o, value: "${{{{ env.CG }}}}" }}
runs:
  using: composite
  steps:
{block(step(f'''P('cin_v', E({ctx('inputs.v')}))
P('cin_vs', E({ctx('inputs.vs')}))
P('cin_vj', E({ctx('inputs.vj')}))
for k in ('P_GS', 'P_S', 'P_WJGS', 'P_JGS', 'CS', 'CSTEP', 'P_W'):
    P('c1_' + k, E(G(k)))
P('c1c_P_GS', E({ctx('env.P_GS')}))
P('c1c_P_JGS', E({ctx('env.P_JGS')}))
P('c1c_CS', E({ctx('env.CS')}))
P('c1c_CSTEP', E({ctx('env.CSTEP')}))
with open(os.environ['GITHUB_ENV'], 'a') as f:
    f.write('CG=c1\\nP_W=cg\\nP_GS=cg\\nCS=cg\\n')
''', env={'P_JGS': 'c', 'CSTEP': 'c', 'CREF': Raw('${{ env.CS }}')}), 4)}
{block(step(f'''for k in ('CG', 'P_W', 'P_GS', 'CS', 'CSTEP', 'CREF'):
    P('c2_' + k, E(G(k)))
P('c2c_CG', E({ctx('env.CG')}))
P('c2c_P_GS', E({ctx('env.P_GS')}))
P('c2c_CS', E({ctx('env.CS')}))
'''), 4)}
"""
    write_file(os.path.join(fx, '.github', 'actions', 'xhc', 'action.yml'), act)
    write_file(os.path.join(fx, '.github', 'actions', 'xhp', 'action.yml'), """name: xhp
description: env in main and post
runs:
  using: node20
  main: main.js
  post: post.js
""")
    js = """const tag = process.argv[2] || '%s';
const p = (k, v) => console.log('DIFF::' + tag + '_' + k + '=' + (v === undefined ? 'unset' : JSON.stringify(v)));
for (const k of ['PS', 'LATE', 'P_W', 'P_WJGS', 'CG']) p(k, process.env[k]);
const sep = process.platform === 'win32' ? ';' : ':';
const path = process.env.PATH || process.env.Path || '';
p('path', path.split(sep).filter(e => e.includes('xhp')).map(e => e.split(/[\\\\/]/).pop()).join('|'));
"""
    write_file(os.path.join(fx, '.github', 'actions', 'xhp', 'main.js'), js % 'jsmain')
    write_file(os.path.join(fx, '.github', 'actions', 'xhp', 'post.js'), js % 'jspost')


# ---------------------------------------------------------------- reserved names
SAFE = ['GITHUB_SHA', 'GITHUB_REF', 'GITHUB_REF_NAME', 'GITHUB_REPOSITORY', 'GITHUB_RUN_ID', 'GITHUB_RUN_NUMBER',
        'GITHUB_RUN_ATTEMPT', 'GITHUB_SERVER_URL', 'GITHUB_API_URL', 'GITHUB_GRAPHQL_URL', 'GITHUB_EVENT_NAME',
        'GITHUB_EVENT_PATH', 'GITHUB_WORKFLOW', 'GITHUB_WORKFLOW_REF', 'GITHUB_WORKFLOW_SHA', 'GITHUB_JOB',
        'GITHUB_ACTION', 'GITHUB_ACTION_PATH', 'GITHUB_ACTION_REPOSITORY', 'GITHUB_ACTION_REF', 'GITHUB_ACTOR',
        'GITHUB_ACTOR_ID', 'GITHUB_TRIGGERING_ACTOR', 'GITHUB_REPOSITORY_OWNER', 'GITHUB_REPOSITORY_ID',
        'GITHUB_REPOSITORY_OWNER_ID', 'GITHUB_HEAD_REF', 'GITHUB_BASE_REF', 'GITHUB_REF_TYPE', 'GITHUB_REF_PROTECTED',
        'GITHUB_RETENTION_DAYS', 'GITHUB_TOKEN', 'GITHUB_ACTIONS', 'GITHUB_WORKSPACE', 'GITHUB_XHFOO',
        'RUNNER_OS', 'RUNNER_ARCH', 'RUNNER_NAME', 'RUNNER_ENVIRONMENT', 'RUNNER_DEBUG', 'RUNNER_WORKSPACE',
        'RUNNER_TEMP', 'RUNNER_TOOL_CACHE', 'RUNNER_XHFOO', 'CI', 'ImageOS', 'ImageVersion',
        'ACTIONS_STEP_DEBUG', 'ACTIONS_RUNNER_DEBUG', 'ACTIONS_RUNTIME_URL', 'ACTIONS_RUNTIME_TOKEN',
        'ACTIONS_CACHE_URL', 'ACTIONS_RESULTS_URL', 'ACTIONS_ID_TOKEN_REQUEST_URL', 'ACTIONS_ID_TOKEN_REQUEST_TOKEN',
        'ACTIONS_ORCHESTRATION_ID', 'LCI_RUN_ID', 'AGENT_TOOLSDIRECTORY', 'GITHUB_STEP_SUMMARY_X', 'INPUT_XH',
        'STATE_XH']
POISON = ['PATH', 'HOME', 'GITHUB_ENV', 'GITHUB_PATH', 'GITHUB_OUTPUT', 'GITHUB_STATE', 'GITHUB_STEP_SUMMARY',
          'NODE_OPTIONS', 'TEMP', 'TMP', 'TMPDIR', 'USERPROFILE', 'ComSpec', 'PATHEXT', 'SHELL', 'LANG',
          'PSModulePath']
GROUPS = [('safe', SAFE), ('ppath', ['PATH']), ('pext', ['PATHEXT']), ('pcomspec', ['ComSpec']),
          ('phome', ['HOME', 'USERPROFILE', 'TEMP', 'TMP', 'TMPDIR', 'SHELL', 'LANG', 'PSModulePath']),
          ('pfile', ['GITHUB_ENV', 'GITHUB_PATH', 'GITHUB_OUTPUT', 'GITHUB_STATE', 'GITHUB_STEP_SUMMARY', 'NODE_OPTIONS'])]


def mk(n):
    return ''.join(c if c.isalnum() or c in '_' else '_' for c in n)


def reader_rsv(tag, names, ctxs=True):
    lines = [f"for n in {names!r}:\n    P('{tag}p_' + n.replace('-', '_'), C(G(n)))"]
    if ctxs:
        for n in names:
            lines.append(f"P('{tag}c_{mk(n)}', C({ctx(envref(n))}))")
    return '\n'.join(lines)


def gen_rsv(fx):
    for part, names in GROUPS:
        # workflow level: one file per part
        w = W(f'rsvw-{part}', env={n: 'xhuser' for n in names})
        w.job('rw', [step(reader_rsv('w', names), name='read'),
                     step(f"P('w_after', 'ran')", name='after')])
        w.write(os.path.join(fx, '.github', 'workflows', f'rsvw-{part}.yml'))
    w = W('rsv')
    for part, names in GROUPS:
        # job level
        w.job(f'rj_{part}', [step(reader_rsv('j', names), name='read'), step("P('j_after', 'ran')")],
              env={n: 'xhuser' for n in names})
        # step level, then a step without env
        w.job(f'rs_{part}', [step(reader_rsv('s', names), env={n: 'xhuser' for n in names}, name='read'),
                             step(reader_rsv('t', names, ctxs=False), name='read2')])
        # GITHUB_ENV level
        wr = "with open(os.environ['GITHUB_ENV'], 'a') as f:\n" + '\n'.join(
            f"    f.write('{n}=xhuser\\n')" for n in names)
        w.job(f'rg_{part}', [step(wr, name='write', extra='id: wr'),
                             step(reader_rsv('g', names), name='read', extra='if: always()'),
                             step("""o = os.environ.get('GITHUB_OUTPUT')
P('g_outpath', C(o))
open(o, 'a').write('k=v\\n')
""", extra='id: wo\nif: always()\ncontinue-on-error: true'),
                             step(f"P('g_wo', E({ctx('steps.wo.outputs.k')}))\nP('g_wr_outcome', '${{{{ steps.wr.outcome }}}}')",
                                  extra='if: always()')])
    # lower-case / mixed-case spellings of reserved names via GITHUB_ENV (Windows: same var)
    mixed = ['github_job', 'Runner_Os', 'ci', 'Github_Workspace', 'node_options', 'Path', 'home', 'github_env']
    wr = "with open(os.environ['GITHUB_ENV'], 'a') as f:\n" + '\n'.join(f"    f.write('{n}=xhuser\\n')" for n in mixed)
    rd = '\n'.join(f"P('mx_{mk(n)}', C(G('{n}')))\nP('mxc_{mk(n)}', C({ctx(envref(n))}))" for n in mixed)
    rd += "\nimport sys\nif sys.platform == 'win32':\n    import nt\n    env = nt.environ\nelse:\n    env = os.environ\n"
    rd += f"for n in {mixed!r}:\n    hits = sorted(k for k in env if k.upper() == n.upper())\n    P('mxn_' + n, '|'.join(hits))\n"
    w.job('rmix', [step(wr, name='write', extra='id: wr'), step(rd, extra='if: always()'),
                   step("P('mx_wr', '${{ steps.wr.outcome }}')", extra='if: always()')])
    w.write(os.path.join(fx, '.github', 'workflows', 'rsv.yml'))


# ---------------------------------------------------------------- values
VALUES = ['', ' ', '  lead', 'trail  ', ' both ', 'a=b', '=', '==x', 'x=', 'a\nb', 'a\n\nb\n', '\nlead-nl', '%PATH%',
          '%%', '100%', '%x', '!PATH!', 'a!b', '^', '&|<>', '"q"', "'s'", '$HOME', '${HOME}', '`echo x`', '$(echo x)',
          '\\', 'C:\\x\\', 'tab\there', 'caf\u00e9', '\u65e5\u672c', '\U0001F600', '#hash', 'x # y', '~', '*', '?',
          'a;b', 'a:b', '-', '--x', 'null', 'true', '0', '1.0', '${{ text', '}}', '\\n', 'a\\tb', '\x7f']


def gen_vals(fx):
    w = W('vals')
    idx = list(range(len(VALUES)))
    jenv, senv = {}, {}
    for i, v in enumerate(VALUES):
        if '${{' in v:
            continue
        jenv[f'XVJ_{i:02d}'] = v
        senv[f'XVS_{i:02d}'] = v
    # GITHUB_ENV writes: plain form when one line, heredoc otherwise
    ge = []
    for i, v in enumerate(VALUES):
        if '\n' in v:
            ge.append(f"f.write('XVG_{i:02d}<<XHEOF\\n' + {v!r} + '\\nXHEOF\\n')")
        else:
            ge.append(f"f.write('XVG_{i:02d}=' + {v!r} + '\\n')".replace('${{', '$\\x7b{'))
    wr = "with open(os.environ['GITHUB_ENV'], 'a', encoding='utf-8', newline='') as f:\n" + block('\n'.join(ge), 4)
    names = [f'XV{l}_{i:02d}' for l in 'JSG' for i in idx]
    rd = f"for n in {names!r}:\n    P('p' + n[2:], E(G(n)))\n"
    rd += '\n'.join(f"P('c{n[2:]}', E({ctx('env.' + n)}))" for n in names)
    # reader script for other shells
    rscript = PRE + f"import sys\nfor n in {names!r}:\n    P(sys.argv[1] + n[2:], E(G(n)))\n"
    mkr = f"open(os.path.join(os.environ['RUNNER_TEMP'], 'xhr.py'), 'w').write({rscript!r})\n"
    bash = 'python "$RUNNER_TEMP/xhr.py" b\n'
    # native bash: length and hex of a few
    for i, v in enumerate(VALUES):
        bash += f'printf "DIFF::bh{i:02d}=%s\\n" "$(printf %s "${{XVS_{i:02d}-unset}}" | od -An -tx1 | tr -d " \\n")"\n'
    pw = '& python "$env:RUNNER_TEMP/xhr.py" w\n'
    for i, v in enumerate(VALUES):
        pw += (f'$v = [Environment]::GetEnvironmentVariable("XVS_{i:02d}"); if ($null -eq $v) {{ "DIFF::wh{i:02d}=unset" }} '
               f'else {{ "DIFF::wh{i:02d}=" + (([Text.Encoding]::UTF8.GetBytes($v) | % {{ $_.ToString("x2") }}) -join "") }}\n')
    cmd = 'python "%RUNNER_TEMP%\\xhr.py" c\n'
    for i, v in enumerate(VALUES):
        if v.isascii() and not any(c in v for c in '&|<>^"\n\r\t\x7f()'):
            cmd += f'echo DIFF::cv{i:02d}=[%XVS_{i:02d}%]\n'
    steps = [step(wr + '\n' + mkr, name='write'),
             step(rd, env=senv, name='read'),
             step(bash, shell='bash', env=senv, name='bash'),
             step(pw, shell='pwsh', env=senv, name='pwsh')]
    w.job('vals', steps, env=jenv)
    w.job('valscmd', [step(mkr, name='mk'), step(cmd, shell='cmd', env=senv, name='cmd')],
          oses=['windows-latest'])
    # heredoc forms in GITHUB_ENV, each a job (a parse error fails the step)
    HD = {
        'hd_plain': 'H<<EOF\nv1\nEOF\n',
        'hd_empty': 'H<<EOF\nEOF\n',
        'hd_blankline': 'H<<EOF\n\nEOF\n',
        'hd_eqdelim': 'H<<A=B\nv\nA=B\n',
        'hd_spdelim': 'H<< EOF\nv\n EOF\n',
        'hd_spname': 'H <<EOF\nv\nEOF\n',
        'hd_trailsp': 'H<<EOF \nv\nEOF \n',
        'hd_crlf': 'H<<EOF\r\nv1\r\nv2\r\nEOF\r\n',
        'hd_crlf_delim_lf': 'H<<EOF\nv1\r\nEOF\r\n',
        'hd_lastline': 'H<<EOF\nv\nEOF',
        'hd_nested': 'H<<EOF\nX<<EOF2\nEOF2\nEOF\n',
        'hd_delim_in_value': 'H<<EOF\nEOFx\nxEOF\nEOF\n',
        'hd_ghadelim': 'H<<ghadelimiter_0123\nv\nghadelimiter_0123\n',
        'hd_unicode': 'H<<\u00e9\nv\n\u00e9\n',
        'hd_two': 'H<<A\n1\nA\nH<<B\n2\nB\n',
        'hd_eq_first': 'H=a<<b\n',
        'hd_lt_first': 'H<<a=b\nv\na=b\n',
        'eq_spname': 'H =v\n',
        'eq_leadsp': ' H=v\n',
        'eq_tabname': 'H\t=v\n',
        'eq_crval': 'H=v\r\n',
        'eq_cr_only': 'H=a\rb\n',
        'eq_noeol': 'H=v',
        'eq_dup': 'H=1\nH=2\n',
        'eq_empty_then': 'H=\n',
        'bad_noeq': 'H\n',
        'bad_emptyname': '=v\n',
        'bad_hd_noclose': 'H<<EOF\nv\n',
        'bad_hd_nodelim': 'H<<\nv\n\n',
        'bad_after_good': 'H=ok\nbad line\nH2=after\n',
        'ws_only_line': 'H=1\n   \nH2=2\n',
    }
    for k, text in HD.items():
        wr = (f"open(os.environ['GITHUB_ENV'], 'a', encoding='utf-8', newline='').write({text!r})\n")
        w.job(k.replace('_', '-'), [step(wr, extra='id: wr\ncontinue-on-error: true', name='write'),
                                    step(f"""import sys
if sys.platform == 'win32':
    import nt
    env = nt.environ
else:
    env = os.environ
hits = sorted(k for k in env if k.strip().upper() in ('H', 'H2', 'X') or k.upper().startswith('H '))
P('{k}_names', json.dumps(hits))
for n in hits:
    P('{k}_v' + str(hits.index(n)), E(env[n]))
P('{k}_ctx', E({ctx("env.H")}))
P('{k}_wr', '${{{{ steps.wr.outcome }}}}')
""", extra='if: always()', name='read')])
    w.write(os.path.join(fx, '.github', 'workflows', 'vals.yml'))


# ---------------------------------------------------------------- big values
def gen_big(fx):
    w = W('big')
    for n in (8191, 32000, 32766, 32767, 32768, 65536, 140000):
        wr = f"open(os.environ['GITHUB_ENV'], 'a').write('XBIG=' + 'x' * {n} + '\\n')\n"
        rd = f"P('big{n}_len', len(G('XBIG') or ''))\nP('big{n}_ctx', len({ctx('env.XBIG')} or ''))"
        w.job(f'big{n}', [step(wr, name='write', extra='id: wr'),
                          step(rd, name='read', extra='id: rd\nif: always()'),
                          step(f'echo "DIFF::big{n}_bash=${{#XBIG}}"', shell='bash', extra='id: rb\nif: always()'),
                          step(f"P('big{n}_out', '${{{{ steps.wr.outcome }}}}-${{{{ steps.rd.outcome }}}}-${{{{ steps.rb.outcome }}}}')",
                               extra='if: always()')])
    big = 'y' * 33000
    w.job('bigstep', [step("P('bigs_len', len(G('XBS') or ''))", env={'XBS': big}, extra='id: rd'),
                      step("P('bigs_out', '${{ steps.rd.outcome }}')", extra='if: always()')])
    longname = 'XHL' + 'N' * 2000
    w.job('bigname', [step(f"open(os.environ['GITHUB_ENV'], 'a').write('{longname}=v\\n')", extra='id: wr'),
                      step(f"P('bign_v', E(G('{longname}')))", extra='id: rd\nif: always()'),
                      step("P('bign_out', '${{ steps.wr.outcome }}-${{ steps.rd.outcome }}')", extra='if: always()')])
    w.write(os.path.join(fx, '.github', 'workflows', 'big.yml'))


# ---------------------------------------------------------------- unset / empty / null
def gen_unset(fx):
    w = W('unset', env={'UW': 'w'})
    names = ['U1', 'U2', 'U3', 'U4', 'U5', 'U6', 'U7', 'U8', 'U9', 'UW', 'UJ', 'N1', 'N2', 'N3', 'N4', 'N5']
    jenv = {f'U{i}': 'j' for i in range(1, 10)}
    jenv['UW'] = Raw('~')
    jenv['UJ'] = Raw('')
    senv = {'U1': '', 'U2': Raw('~'), 'U3': Raw(''), 'U4': Raw('null'), 'U5': Raw("${{ null }}"),
            'U6': Raw("${{ '' }}"), 'N1': '', 'N2': Raw('~'), 'N3': Raw(''), 'N4': Raw("${{ null }}"),
            'N5': Raw("${{ fromJSON('null') }}")}
    wr = "open(os.environ['GITHUB_ENV'], 'a').write('U7=\\nU8<<EOF\\nEOF\\nU9=x\\n')"
    rd = f"for n in {names!r}:\n    P('p_' + n, E(G(n)))\n" + '\n'.join(f"P('c_{n}', E({ctx('env.' + n)}))" for n in names)
    bash = ''.join(f'echo "DIFF::b_{n}=${{{n}+set}}${{{n}-unset}}"\n' for n in names)
    pw = ''.join(f'"DIFF::w_{n}=" + (Test-Path Env:{n}) + "/" + ($null -eq [Environment]::GetEnvironmentVariable("{n}"))\n' for n in names)
    cmd = ''.join(f'if defined {n} (echo DIFF::k_{n}=def) else (echo DIFF::k_{n}=undef)\n' for n in names)
    rd9 = "open(os.environ['GITHUB_ENV'], 'a').write('U9=\\n')"
    w.job('unset', [step(wr, name='write'),
                    step(rd, env=senv, name='read'),
                    step(bash, shell='bash', env=senv, name='bash'),
                    step(pw, shell='pwsh', env=senv, name='pwsh'),
                    step(rd9, name='reset U9'),
                    step("P('u9_after', E(G('U9')))\nP('u9c_after', E(%s))" % ctx('env.U9'))], env=jenv)
    w.job('unsetcmd', [step(cmd, shell='cmd', env=senv, name='cmd')], env=jenv, oses=['windows-latest'])
    w.write(os.path.join(fx, '.github', 'workflows', 'unset.yml'))


# ---------------------------------------------------------------- names
def gen_names(fx):
    w = W('names')
    odd = ['XHN-A', 'XHN.A', '1XHN', '_XHN', 'XHN\u00c9', 'XHN\u540d', 'XHN A', 'XHN+A', 'XHN:A', 'XHN@A', 'XHN/A',
           'XHN' + 'L' * 250]
    senv = {n: 's' for n in odd}
    senv.update({'xhn_c1': 's', 'XHN_C3': 's', 'Xhn_C4': 's'})
    jenv = {'XHN_C1': 'j', 'xhn_c2': 'j', 'XHN_C3': 'j', 'XHN_C5': 'j'}
    ge = ['XHNG-A', 'XHNG.A', '1XHNG', 'XHNG\u00c9', 'XHNG A', 'xhn_c2', 'Xhn_C5']
    wr = "with open(os.environ['GITHUB_ENV'], 'a', encoding='utf-8') as f:\n" + '\n'.join(
        f"    f.write({n + '=g' + chr(10)!r})" for n in ge)
    dump = r"""import sys
if sys.platform == 'win32':
    import nt
    env = nt.environ
else:
    env = os.environ
def key(n):
    return ''.join(c if (c.isascii() and (c.isalnum() or c in '_.-')) else 'x%x' % ord(c) for c in n)[:60]
hits = sorted(k for k in env if 'XHN' in k.upper())
P(TAG + 'count', len(hits))
for k in hits:
    P(TAG + 'n_' + key(k), E(env[k]))
"""
    ctxs = '\n'.join(f"P('c_{i:02d}', E({ctx(envref(n))}))"
                     for i, n in enumerate(odd + ge + ['XHN_C1', 'xhn_c1', 'xhn_c2', 'XHN_C2', 'XHN_C3', 'XHN_C4', 'XHN_C5']))
    rscript = PRE + "import sys\nTAG = sys.argv[1]\n" + dump
    mkr = f"open(os.path.join(os.environ['RUNNER_TEMP'], 'xhr.py'), 'w', encoding='utf-8').write({rscript!r})\n"
    steps = [step(wr + '\n' + mkr, name='write'),
             step("TAG = 'p'\n" + dump + ctxs, env=senv, name='read'),
             step('python "$RUNNER_TEMP/xhr.py" b', shell='bash', env=senv, name='bash'),
             step('& python "$env:RUNNER_TEMP/xhr.py" w', shell='pwsh', env=senv, name='pwsh')]
    w.job('names', steps, env=jenv)
    w.job('namescmd', [step(mkr, name='mk'), step('python "%RUNNER_TEMP%\\xhr.py" k', shell='cmd', env=senv)],
          env=jenv, oses=['windows-latest'])
    w.write(os.path.join(fx, '.github', 'workflows', 'names.yml'))


# ---------------------------------------------------------------- GITHUB_PATH
PATHRD = r"""import sys
sep = ';' if sys.platform == 'win32' else ':'
raw = os.environ.get('PATH')
parts = (raw or '').split(sep)
def short(e):
    t = os.environ.get('RUNNER_TEMP', '#')
    e2 = e.replace(t, 'T').replace(t.replace('\\', '/'), 'T')
    return e2
P(TAG + 'xhp', E('|'.join(short(e) for e in parts if 'xhp' in e.lower())))
P(TAG + 'n', len(parts))
P(TAG + 'empty_entries', sum(1 for e in parts if e == ''))
"""


def gen_path(fx):
    w = W('path')
    T = "os.environ['RUNNER_TEMP']"
    s1 = step(f"""T = {T}
for d in ('xhp_a', 'xhp_b', 'xhp_c', 'xhp_d', 'xhp_e', 'xhp sp', 'xhp_case', 'xhp_tr'):
    os.makedirs(os.path.join(T, d), exist_ok=True)
with open(os.environ['GITHUB_PATH'], 'a') as f:
    f.write(os.path.join(T, 'xhp_a') + '\\n')
    f.write(os.path.join(T, 'xhp_b') + '\\n')
    f.write(os.path.join(T, 'xhp_c') + '\\n')
open(os.path.join(T, 'xhr.py'), 'w').write(PRE_TEXT + 'import sys\\nTAG = sys.argv[1]\\n' + PATHRD_TEXT)
""".replace('PRE_TEXT', repr(PRE)).replace('PATHRD_TEXT', repr(PATHRD)), name='abc')
    r = lambda tag, **kw: step(f"TAG = '{tag}'\n" + PATHRD, **kw)
    s2 = step(f"""T = {T}
with open(os.environ['GITHUB_PATH'], 'a') as f:
    f.write(os.path.join(T, 'xhp_d') + '\\n')
""", name='d')
    s3 = step(f"""T = {T}
with open(os.environ['GITHUB_PATH'], 'a') as f:
    f.write(os.path.join(T, 'xhp_e') + '\\n')
    f.write(os.path.join(T, 'xhp_a') + '\\n')
""", name='e+a')
    odd = step(f"""T = {T}
with open(os.environ['GITHUB_PATH'], 'a', newline='') as f:
    f.write('xhp_rel\\n')
    f.write(os.path.join(T, 'xhp_none') + '\\n')
    f.write(os.path.join(T, 'xhp sp') + '\\n')
    f.write(os.path.join(T, 'xhp_tr') + '  \\n')
    f.write('   \\n')
    f.write('\\n')
    f.write(os.path.join(T, 'xhp_crlf') + '\\r\\n')
    f.write(os.path.join(T, 'xhp_case') + '\\n')
    f.write(os.path.join(T, 'XHP_CASE') + '\\n')
    f.write(os.path.join(T, 'xhp_b') + os.sep + '\\n')
    f.write(os.path.join(T, 'xhp_s1') + ';' + os.path.join(T, 'xhp_s2') + '\\n')
    f.write(os.path.join(T, 'xhp_cr') + '\\r' + os.path.join(T, 'xhp_cr2') + '\\n')
    f.write(os.path.join(T, 'xhp_last'))
""", name='odd')
    steps = [s1, r('r1_'), s2, s3, r('r3_'), odd, r('r4_'),
             step('python "$RUNNER_TEMP/xhr.py" b4_', shell='bash'),
             step('& python "$env:RUNNER_TEMP/xhr.py" w4_', shell='pwsh'),
             r('ov_', env={'PATH': 'xhp_user'}),
             r('ovl_', env={'Path': 'xhp_user'}),
             step("TAG = 'ctx_'\nP('ctx_path', 'null' if %s is None else 'set')" % ctx('env.PATH'))]
    jenv = None
    w.job('gpath', steps, extra='outputs:\n  p: ${{ env.PATH }}')
    w.job('gpath2', [step("TAG = 'nj_'\n" + PATHRD + "\nP('nj_out', E(%s))" % ctx('needs.gpath.outputs.p'))],
          extra='needs: gpath')
    # step env PATH from GITHUB_ENV + entries, job env PATH
    pe = step(f"""T = {T}
os.makedirs(os.path.join(T, 'xhp_j'), exist_ok=True)
open(os.environ['GITHUB_PATH'], 'a').write(os.path.join(T, 'xhp_j') + '\\n')
""")
    w.job('jobpath', [pe, step("TAG = 'jp_'\n" + PATHRD), step("TAG = 'jps_'\n" + PATHRD, env={'PATH': 'xhp_step'})],
          env={'PATH': 'xhp_job'})
    gp = step(f"""T = {T}
open(os.environ['GITHUB_PATH'], 'a').write(os.path.join(T, 'xhp_g1') + '\\n')
open(os.environ['GITHUB_ENV'], 'a').write('PATH=xhp_genv\\n')
""")
    w.job('envpath', [gp, step("TAG = 'ep_'\n" + PATHRD),
                      step("TAG = 'epc_'\n" + PATHRD + "\nP('epc_ctx', E(%s))" % ctx('env.PATH'))])
    # composite and post
    cp = '\n'.join(['- uses: ./.github/actions/xhpc', '- shell: python', '  run: |',
                    block("TAG = 'ca_'\n" + PRE + PATHRD, 4)])
    w.job('comppath', ['- uses: actions/checkout@v4', cp, '- uses: ./.github/actions/xhp',
                       step(f"""T = {T}
open(os.environ['GITHUB_PATH'], 'a').write(os.path.join(T, 'xhp_late') + '\\n')
""")])
    w.write(os.path.join(fx, '.github', 'workflows', 'path.yml'))
    write_file(os.path.join(fx, '.github', 'actions', 'xhpc', 'action.yml'), f"""name: xhpc
description: GITHUB_PATH in a composite
runs:
  using: composite
  steps:
{block(step(f'''T = {T}
os.makedirs(os.path.join(T, 'xhp_c1'), exist_ok=True)
open(os.environ['GITHUB_PATH'], 'a').write(os.path.join(T, 'xhp_c1') + '\\n')
'''), 4)}
{block(step("TAG = 'c2_'" + chr(10) + PATHRD), 4)}
""")


# ---------------------------------------------------------------- load-risky cases
LOAD = {
    'wfenvref': ("env:\n  A: x\n  B: ${{ env.A }}\n", '', ''),
    'jobifenv': ('', "if: env.X == ''\n", ''),
    'stepenvexpr': ('', '', "env: ${{ fromJSON('{\"XA\":\"1\"}') }}\n"),
    'jobenvexpr': ('', "env: ${{ fromJSON('{\"XA\":\"1\"}') }}\n", ''),
    'wfenvexpr': ("env: ${{ fromJSON('{\"XA\":\"1\"}') }}\n", '', ''),
    'emptykey': ('', 'env:\n  "": x\n', ''),
    'spacekey': ('', 'env:\n  "X A": x\n', ''),
    'eqkey': ('', 'env:\n  "X=A": x\n', ''),
    'seqval': ('', 'env:\n  XA: [1, 2]\n', ''),
    'mapvalwf': ('env:\n  XA: {a: 1}\n', '', ''),
    'casedupjob': ('', 'env:\n  foo: a\n  FOO: b\n', ''),
    'casedupstep': ('', '', 'env:\n  foo: a\n  FOO: b\n'),
    'nulljobenv': ('', 'env: ~\n', ''),
    'emptyjobenv': ('', 'env: {}\n', ''),
    'seqjobenv': ('', 'env: []\n', ''),
    'strjobenv': ('', "env: ''\n", ''),
    'nullstepenv': ('', '', 'env: ~\n'),
    'wfdefaultsenv': ("defaults:\n  run:\n    working-directory: ${{ env.XA }}\n", '', ''),
    'jobdefaultsshell': ('', "env:\n  SH: bash\ndefaults:\n  run:\n    shell: ${{ env.SH }}\n", ''),
    'selfref': ('', 'env:\n  XA: ${{ env.XA }}x\n', ''),
    'dashkey': ('', 'env:\n  "-": x\n', ''),
    'longkey': ('', 'env:\n  X%s: x\n' % ('K' * 1000), ''),
    'nulkeyesc': ('', 'env:\n  "X\\tA": x\n', ''),
    'runsonenv': ('env:\n  RO: ubuntu-latest\n', '', ''),
    'concenv': ('', "concurrency: ${{ env.X }}-g\n", ''),
    'jobnameenv': ('', "name: n-${{ env.X }}\n", ''),
    'stepenvsecretsctx': ('', '', 'env:\n  XA: ${{ runner.os }}-${{ job.status }}-${{ steps.x.outcome }}\n'),
    'wfenvrunner': ('env:\n  XA: ${{ runner.os }}\n', '', ''),
    'wfenvjob': ('env:\n  XA: ${{ job.status }}\n', '', ''),
    'wfenvmatrix': ('env:\n  XA: ${{ matrix.os }}\n', '', ''),
    'jobenvsteps': ('', 'env:\n  XA: ${{ steps.x.outcome }}\n', ''),
    'jobenvrunner': ('', 'env:\n  XA: ${{ runner.os }}\n', ''),
    'jobenvjob': ('', 'env:\n  XA: ${{ job.status }}\n', ''),
    'jobenvenvbad': ('', 'env:\n  XA: ${{ env }}\n', ''),
    'jobenvwf': ('env:\n  WA: w\n', 'env:\n  XA: ${{ env.WA }}\n', ''),
    'jobenvsame': ('', 'env:\n  B: b\n  XA: ${{ env.B }}\n', ''),
}


def gen_load(fx):
    for k, (wf, job, st) in LOAD.items():
        L = [f'name: {k}', 'on: push']
        if wf:
            L += wf.rstrip('\n').split('\n')
        L += ['jobs:', '  j:', '    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }',
              '    runs-on: ${{ matrix.os }}']
        if k == 'runsonenv':
            L[-1] = '    runs-on: ${{ env.RO }}'
        if job:
            L += ['    ' + x for x in job.rstrip('\n').split('\n')]
        L += ['    steps:', '      - shell: python']
        if st:
            L += ['        ' + x for x in st.rstrip('\n').split('\n')]
        body = PRE + f"""P('{k}_ran', 'yes')
for n in ('XA', 'B', 'X A', 'X=A', 'foo', 'FOO', '-', 'X\\tA'):
    v = G(n)
    if v is not None:
        P('{k}_v_' + ''.join(c if c.isalnum() else '_' for c in n), E(v))
P('{k}_ctx', E(%s))
""" % ctx('env.XA')
        L += ['        run: |', block(body, 10)]
        write_file(os.path.join(fx, '.github', 'workflows', f'{k}.yml'), '\n'.join(L) + '\n')


def main(rnd):
    fx = os.path.join(ROOT, 'fixtures', f'xh-fuzz{rnd}')
    shutil.rmtree(fx, ignore_errors=True)
    gen_prec(fx)
    if rnd == '1':
        gen_rsv(fx)
        gen_vals(fx)
        gen_big(fx)
        gen_unset(fx)
        gen_names(fx)
    gen_path(fx)
    write_file(os.path.join(fx, 'README.md'), 'xh env fuzz fixture (generated by findings/xh_gen.py)\n')
    if rnd != '1':
        return
    lf = os.path.join(ROOT, 'fixtures', f'xh-load{rnd}')
    shutil.rmtree(lf, ignore_errors=True)
    gen_load(lf)
    write_file(os.path.join(lf, 'README.md'), 'xh env load cases (one file each)\n')


if __name__ == '__main__':
    main(sys.argv[1])
