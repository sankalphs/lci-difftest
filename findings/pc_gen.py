#!/usr/bin/env python3
"""Generator of the fixtures/pc-* wave 1. Usage: pc_gen.py"""
import json, os, shutil, textwrap
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(ROOT, 'findings', 'pc_refs.json')))
R = 'sankalphs/lci-difftest'
OID, RID = 140191187, 1485655976
W = '.github/workflows/'


def write(fx, files):
    base = os.path.join(ROOT, 'fixtures', fx)
    shutil.rmtree(base, ignore_errors=True)
    files.setdefault('.lci.yml', 'remote_actions: true\n')
    files.setdefault('README.md', f'Fixture {fx} (round PC, findings/pc.md). Libraries: findings/pc_pub.py.\n')
    for p, c in files.items():
        q = os.path.join(base, p)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        open(q, 'wb').write(c if isinstance(c, bytes) else c.encode())
    names.append(fx)


names = []


def step(uses, k, tail=''):
    return f'      - id: x\n        uses: {uses}\n        with: {{k: {k}}}\n{tail}'


def job(jid, uses, k=None, tail='', pre='', head=''):
    k = k or jid
    s = f'  {jid}:\n    runs-on: ubuntu-latest\n{head}    steps:\n      - run: echo "DIFF::{jid}.before=1"\n{pre}'
    if k == '-':
        s += f'      - id: x\n        uses: {uses}\n{tail}'
    else:
        s += step(uses, k, tail)
    s += f'      - run: echo "DIFF::{jid}.after=1"\n'
    s += f'      - if: always()\n        run: echo "DIFF::{jid}.always=${{{{ steps.x.outcome }}}}/${{{{ steps.x.conclusion }}}}/${{{{ job.status }}}}"\n'
    return s


def wf(*jobs, on='push'):
    return f'on: {on}\njobs:\n' + ''.join(jobs)


SAY = f'{R}/say@fx/pc-lib1'


def dep(key, sha, ref=None, extra='', oid=OID, rid=RID, pre='sha1-'):
    ref = ref or key.split('@', 1)[1]
    return f"    '{key}':\n        ref: '{ref}'\n        commit: '{pre}{sha}'\n        owner_id: {oid}\n        repo_id: {rid}\n{extra}"


def lock(wfs, deps, ver="'v0.0.3'", head='', tail=''):
    s = head + f'version: {ver}\nworkflows:\n'
    for p, ds in wfs.items():
        s += f"    '{p}':" + (' []\n' if not ds else '\n' + ''.join(f"        - '{x}'\n" for x in ds))
    s += 'dependencies:' + ('\n' + ''.join(deps) if deps else ' {}\n') + tail
    return s


# ---- 1. load failures ----
L3 = lambda x: f'{R}/{x}@fx/pc-lib3'
simple = ['badyml', 'empty', 'scalar', 'seq', 'noruns', 'nousing', 'emptyusing', 'nomain', 'nosteps', 'emptysteps', 'noshell', 'badexpr', 'rootkey',
          'runskey', 'stepkey', 'dupkey', 'flowcolon', 'missmain', 'misspost', 'misspre', 'prefail', 'postfail', 'node99', 'ok']
write('pc-load1', {W + 'l1.yml': wf(*[job(x, L3(x), '-') for x in simple])})
nested = ['badyml', 'missmain', 'node99', 'noruns', 'badexpr', 'empty', 'noshell', 'nosteps', 'misspre', 'prefail', 'iff-badyml', 'iff-node99']
js = [job('n-' + x, L3('n-' + x), '-') for x in nested]
for x in ('badyml', 'missmain', 'node99', 'badexpr', 'misspre', 'prefail'):
    js.append(job('iff-' + x, L3(x), '-', tail='        if: false\n'))
    js.append(job('coe-' + x, L3(x), '-', tail='        continue-on-error: true\n'))
for x in ('n-badyml', 'n-node99'):
    js.append(job('coe-' + x, L3(x), '-', tail='        continue-on-error: true\n'))
js.append('  downstream:\n    needs: [iff-badyml, coe-badyml]\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n'
          '      - run: echo "DIFF::down=${{ needs.iff-badyml.result }}/${{ needs.coe-badyml.result }}"\n')
write('pc-load2', {W + 'l2.yml': wf(*js)})
# local composites whose inner remote actions do not load
loc = {}
js = []
for x in ('badyml', 'missmain', 'node99', 'noruns', 'badexpr', 'empty', 'misspre', 'prefail', 'n-badyml', 'n-node99'):
    for v, t in (('', ''), ('-iff', '      if: false\n')):
        loc[f'acts/l-{x}{v}/action.yml'] = ('name: l\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: \'echo "DIFF::' + f'l-{x}{v}' +
                                          f'.in1=1"\'}}\n    - uses: {L3(x)}\n{t}    - {{shell: bash, if: always(), run: \'echo "DIFF::l-{x}{v}.in2=1"\'}}\n')
        js.append(job(f'l-{x}{v}', f'./acts/l-{x}{v}', '-', pre='      - uses: actions/checkout@v4\n'))
write('pc-load3', {W + 'l3.yml': wf(*js), **loc})

# ---- 2. $/ refs ----
SAYL = 'name: say\ninputs:\n  k: {default: say}\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      env: {P: "${{ github.action_path }}"}\n      run: |\n' \
       '        echo "DIFF::${{ inputs.k }}=VER"\n' \
       '        echo "DIFF::${{ inputs.k }}.repo=${{ github.action_repository }}|$GITHUB_ACTION_REPOSITORY"\n' \
       '        echo "DIFF::${{ inputs.k }}.refset=$([ -n "$GITHUB_ACTION_REF" ] && echo yes || echo no)"\n' \
       '        echo "DIFF::${{ inputs.k }}.inws=$(case "$P" in "$GITHUB_WORKSPACE"*) echo yes;; *) echo no;; esac)"\n' \
       '        echo "DIFF::${{ inputs.k }}.files=$(ls "$P" | tr "\\n" ",")"\n'
acts = {
    'acts/say/action.yml': SAYL.replace('VER', 'commit'), 'acts/say/data.txt': 'x\n',
    'acts/sib/action.yml': 'name: sib\ninputs:\n  k: {default: sib}\nruns:\n  using: composite\n  steps:\n    - uses: $/acts/say\n      with: {k: "${{ inputs.k }}.in"}\n'
                           '    - {shell: bash, run: \'echo "DIFF::${{ inputs.k }}.end=1"\'}\n',
    'acts/node/action.yml': 'name: node\nruns:\n  using: node24\n  pre: pre.js\n  main: main.js\n  post: post.js\n',
    'acts/node/pre.js': "require('fs').appendFileSync(process.env.GITHUB_ENV, 'PC_PRE=ran\\n'); console.log('pre');\n",
    'acts/node/main.js': "console.log('DIFF::node.pre=' + process.env.PC_PRE); console.log('DIFF::node.action=' + process.env.GITHUB_ACTION);\n",
    'acts/node/post.js': "console.log('post');\n",
    'acts/bad/action.yml': 'name: x\nruns:\n  using: composite\n  steps: [\n',
    'action.yml': SAYL.replace('VER', 'root'),
}
co = '      - uses: actions/checkout@v4\n'
steps1 = wf(
    job('nocheckout', '$/acts/say'),
    job('checkout', '$/acts/say', pre=co),
    job('modified', '$/acts/say', pre=co + '      - run: sed -i s/=commit/=modified/ acts/say/action.yml && touch acts/say/new.txt\n'),
    job('removed', '$/acts/say', pre=co + '      - run: rm -rf acts\n'),
    job('dotslash', './acts/say', pre=co + '      - run: sed -i s/=commit/=modified/ acts/say/action.yml\n'),
    job('sib', '$/acts/sib', pre=co),
    job('sibl', './acts/sib', pre=co),
    job('node', '$/acts/node', '-', pre=co),
    job('nodel', './acts/node', '-', pre=co),
    job('nodeiff', '$/acts/node', '-', pre=co, tail='        if: false\n').replace('DIFF::nodeiff.after=1', 'DIFF::nodeiff.pre=$PC_PRE'),
    job('noname', '$/acts/node', '-', pre=co).replace('      - id: x\n        uses', '      - uses'),
    job('mtx', '$/acts/say', pre=co, head='    strategy:\n      matrix:\n        n: [1, 2]\n'),
)
fails = wf(
    job('missing', '$/acts/nope', '-', pre=co),
    job('missiff', '$/acts/nope', '-', pre=co, tail='        if: false\n'),
    job('misscoe', '$/acts/nope', '-', pre=co, tail='        continue-on-error: true\n'),
    job('bad', '$/acts/bad', '-', pre=co),
    job('dotmiss', './acts/nope', '-', pre=co),
)
one = {}
for n, u in {'root': '$/', 'rootdot': '$/.', 'dollar': '$', 'atref': '$/acts/say@main', 'atbranch': '$/acts/say@fx/pc-self', 'dotdot': '$/acts/../acts/say', 'updir': '$/../say',
             'dslash': '$//acts/say', 'trail': '$/acts/say/', 'bslash': '"$\\\\acts\\\\say"', 'case': '$/ACTS/say', 'dotseg': '$/./acts/say',
             'file': '$/acts/say/action.yml', 'wfstep': '$/.github/workflows/callee.yml', 'blank': '" $/acts/say "', 'nosl': '$acts/say'}.items():
    one[W + f'f-{n}.yml'] = wf(job('f-' + n, u, pre=co))
CALLEE = '''on:
  workflow_call:
    inputs:
      n: {type: string, default: '0'}
    outputs:
      o: {value: "${{ jobs.c.outputs.o }}"}
jobs:
  c:
    runs-on: ubuntu-latest
    outputs: {o: "${{ steps.o.outputs.o }}"}
    steps:
      - uses: $/acts/say
        with: {k: callee}
      - id: o
        run: echo "o=got-${{ inputs.n }}" >> "$GITHUB_OUTPUT"
'''
MID = 'on: workflow_call\njobs:\n  m:\n    uses: $/.github/workflows/callee.yml\n    with: {n: mid}\n  sh:\n    needs: m\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::mid.o=${{ needs.m.outputs.o }}"\n'
calls = f'''on: push
jobs:
  c1:
    uses: $/.github/workflows/callee.yml
    with: {{n: one}}
  c2:
    uses: $/.github/workflows/mid.yml
  c3:
    strategy: {{matrix: {{n: [a, b]}}}}
    uses: $/.github/workflows/callee.yml
    with: {{n: "${{{{ matrix.n }}}}"}}
  c4:
    if: false
    uses: $/.github/workflows/callee.yml
  end:
    needs: [c1, c2, c3]
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::end=${{{{ needs.c1.outputs.o }}}}/${{{{ needs.c2.result }}}}/${{{{ needs.c3.result }}}}"
'''
for n, u in {'atref': '$/.github/workflows/callee.yml@main', 'dotdot': '$/.github/workflows/../workflows/callee.yml', 'dir': '$/callee.yml', 'miss': '$/.github/workflows/nope.yml',
             'dslash': '$//.github/workflows/callee.yml', 'case': '$/.github/Workflows/callee.yml', 'blank': '" $/.github/workflows/callee.yml "', 'dot': '$/./.github/workflows/callee.yml'}.items():
    one[W + f'c-{n}.yml'] = f'on: push\njobs:\n  cc:\n    uses: {u}\n  plain:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::c-{n}.plain=1"\n'
remself = wf(job('rselfd', f'{R}/selfd@fx/pc-lib1', pre=co), job('rselfl', f'{R}/selfl@fx/pc-lib1', pre=co), job('rnest', f'{R}/nest@fx/pc-lib2', pre=co))
CI = {W + 'callee.yml': CALLEE, W + 'mid.yml': MID, W + 'calls.yml': calls}
for n, f in {'self': 'pc-called-self', 'lock': 'pc-called-lock', 'nolock': 'pc-called-nolock', 'nopin': 'pc-called-nopin'}.items():
    CI[W + f'r-{n}.yml'] = f"on: push\njobs:\n  r:\n    uses: {R}/.github/workflows/{f}.yml@fx/pc-lib2\n"
write('pc-calls', {**CI, **acts})
write('pc-selfi', {W + 'steps.yml': steps1, 'difftest.json': '{"lci_args": ["--isolate"]}\n', **acts})
J = lambda body: 'on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n' + body
E = '    steps:\n      - run: "echo DIFF::v=$A"\n'
fl = {
    'matrix': J('    strategy:\n      matrix:\n        image: [node:22, debian:12]\n    steps:\n      - run: "echo DIFF::v=${{ matrix.image }}"\n'),
    'envmap': J('    env: {A: a:b}\n' + E), 'url': J('    env: {A: http://example.com/x}\n' + E), 'time': J('    env: {A: 10:30}\n' + E),
    'trail': J('    env: {A: a:}\n' + E), 'dbl': J('    env: {A: "x", B: a::b}\n' + E), 'quoted': J('    env: {A: "a:b"}\n' + E),
    'block': J('    env:\n      A: a:b\n' + E), 'run': J('    steps:\n      - {run: echo DIFF::v=1}\n'), 'uses': J('    steps:\n      - {uses: docker://alpine:3.20}\n').replace('  j:\n', '  j:\n    if: false\n'),
    'branches': 'on: {push: {branches: [a:b, "**"]}}\njobs:\n  j:\n    runs-on: ubuntu-latest\n' + E,
    'ports': J('    if: false\n    services: {r: {image: "redis:7", ports: [6379:6379]}}\n' + E), 'question': J('    env: {A: a?b}\n' + E), 'comma': J('    env: {A: a:,B: c}\n' + E),
    'jsonk': J('    env: {"A":"x"}\n' + E), 'jsonp': J('    env: {"A":x}\n' + E), 'nospace': J('    env: {A:x}\n' + E), 'with': J('    steps:\n      - uses: actions/checkout@v4\n        with: {repository: "", ref: a:b}\n').replace('  j:\n', '  j:\n    if: false\n'),
}
write('pc-flow', {W + k + '.yml': v for k, v in fl.items()})
write('pc-self', {W + 'steps.yml': steps1, W + 'fails.yml': fails, W + 'callee.yml': CALLEE, W + 'remself.yml': remself, **acts, **one})

# ---- 3. lockfile semantics: many workflows, one well-formed lockfile ----
A, B, C, D = S['A'], S['B'], S['C'], S['D']
SAY2 = f'{R}/say@fx/pc-lib2'
NEST, NEST2 = f'{R}/nest@fx/pc-lib1', f'{R}/nest2@fx/pc-lib1'
REPO1, REPO2 = f'{R}@fx/pc-lib1', f'{R}@fx/pc-lib2'
sem = {
    'base': (wf(job('base', f'{R}@fx/pc-lib1'), job('base2', SAY)), [REPO1]),
    'calc': (wf('  calc:\n    runs-on: ubuntu-latest\n    steps:\n' + f'      - uses: {R}/calc@fx/pc-lib1\n        with: {{nums: "1,2,3,10", want: "2.5"}}\n'
                '      - run: "echo DIFF::calc.after=1"\n'), [REPO1]),
    'lint': (wf(f'  lint:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - uses: {R}/pylint@fx/pc-lib1\n        with: {{path: src}}\n'), [REPO1, 'actions/checkout@v4']),
    'case-uses': (wf(job('caseuses', SAY.replace('sankalphs/lci-difftest', 'Sankalphs/LCI-DiffTest'))), [REPO1]),
    'trans': (wf(job('trans', NEST)), [REPO1]),
    'trans2': (wf(job('trans2', NEST2)), [REPO1, REPO2]),
    'trans2-unlisted': (wf(job('trans2u', NEST2)), [REPO1]),
    'direct-unlisted': (wf(job('directu', SAY)), []),
    'main-unpinned': (wf(job('mainun', f'{R}/say@fx/yr-lib')), [REPO1]),
    'iff-unpinned': (wf(job('iffun', f'{R}/info@fx/yr-lib', tail='        if: false\n')), [REPO1]),
    'jobiff-unpinned': (wf(job('jobiffun', f'{R}/info@fx/yr-lib', head='    if: false\n'), job('jobiffok', SAY)), [REPO1]),
    'shaA': (wf(job('shaa', f'{R}/say@{B}')), [REPO1]),
    'shim-unpinned': (wf(job('shimun', 'actions/setup-node@v4', '-')), []),
    'local-ok': (wf(job('localok', './acts/lok', pre=co)), [REPO1, 'actions/checkout@v4']),
    'local-unpinned': (wf(job('localun', './acts/lun', pre=co)), [REPO1, 'actions/checkout@v4']),
    'local-unpinned-iff': (wf(job('localuniff', './acts/luniff', pre=co)), [REPO1, 'actions/checkout@v4']),
    'self-ok': (wf(job('selfok', '$/acts/lok')), [REPO1]),
    'self-unpinned': (wf(job('selfun', '$/acts/lun')), [REPO1]),
    'dupuse': (wf(job('dup', SAY, pre=f'      - uses: {R}/say@{B}\n        with: {{k: dup.sha}}\n').replace(f'@{B}', '@fx/pc-lib2')), [REPO1, REPO2]),
    'stale-list': (wf(job('stalelist', SAY)), [REPO1, 'actions/cache@v1']),
    'calls-on': ("on: push\njobs:\n  a:\n    uses: ./.github/workflows/callee-on.yml\n  b:\n    uses: ./.github/workflows/callee-off.yml\n  c:\n    needs: a\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo DIFF::callson.end=1\n", []),
    'call-nopin': ("on: push\njobs:\n  a:\n    uses: ./.github/workflows/callee-nopin.yml\n  p:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo DIFF::callnopin.plain=1\n", []),
    'callee-on': (wf(job('callee_on', SAY), on='workflow_call'), [REPO1]),
    'callee-nopin': (wf(job('callee_nopin', SAY), on='workflow_call'), []),
    'rem-lock': (f"on: push\njobs:\n  r:\n    uses: {R}/.github/workflows/pc-called-lock.yml@fx/pc-lib2\n", []),
    'rem-nolock': (f"on: push\njobs:\n  r:\n    uses: {R}/.github/workflows/pc-called-nolock.yml@fx/pc-lib2\n", []),
}
unl = {
    'u-off': wf(job('uoff', SAY)),
    'u-callee': "on: push\njobs:\n  a:\n    uses: ./.github/workflows/callee-on.yml\n  b:\n    uses: ./.github/workflows/callee-off.yml\n",
    'u-remlock': f"on: push\njobs:\n  r:\n    uses: {R}/.github/workflows/pc-called-lock.yml@fx/pc-lib2\n",
    'u-remnopin': f"on: push\njobs:\n  r:\n    uses: {R}/.github/workflows/pc-called-nopin.yml@fx/pc-lib2\n  p:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo DIFF::remnopin.plain=1\n",
    'callee-off': wf(job('callee_off', SAY), on='workflow_call'),
}
CO4 = '34e114876b0b11c390a56381ad16ebd13914f8d5'
LC = lambda u, t='': f'name: l\ninputs:\n  k: {{default: l}}\nruns:\n  using: composite\n  steps:\n    - {{shell: bash, run: \'echo "DIFF::${{{{ inputs.k }}}}.in1=1"\'}}\n    - uses: {u}\n      with: {{k: "${{{{ inputs.k }}}}.r"}}\n{t}    - {{shell: bash, if: always(), run: \'echo "DIFF::${{{{ inputs.k }}}}.in2=1"\'}}\n'
lf = {'acts/lok/action.yml': LC(SAY), 'acts/lun/action.yml': LC(f'{R}/say@fx/pc-lib2'.replace('say@', 'nest@')), 'acts/luniff/action.yml': LC(f'{R}/nest@fx/pc-lib2', '      if: false\n')}
SRC = {'src/stats.py': 'import os\nimport math\n\n\ndef mean(xs):\n    return math.fsum(xs) / len(xs)\n'}  # planted: unused import os
import subprocess
CO4 = subprocess.run(['git', 'ls-remote', 'https://github.com/actions/checkout', 'refs/tags/v4'], capture_output=True, text=True).stdout.split()[0]
# repo ids are filled from the API values of actions/*
AO = 44036562
CO = dep('actions/checkout@v4', CO4, oid=AO, rid=197814629)
semfiles = {W + n + '.yml': t for n, (t, _) in sem.items()}
semfiles.update({W + n + '.yml': t for n, t in unl.items()})


def semwrite(fx, keep=None, drop=(), deps=None):
    fs = {p: t for p, t in semfiles.items() if (keep is None or p[len(W):-4] in keep)}
    ls = {W + n + '.yml': d for n, (_, d) in sem.items() if (keep is None or n in keep)}
    write(fx, {**fs, **lf, **SRC, W + 'actions.lock': lock(ls, deps or [dep(REPO1, A), dep(REPO2, C), CO])})


semwrite('pc-sem')

# ---- 4. one lockfile variant per fixture ----
BASE = {W + 'on.yml': [REPO1]}
good = lock(BASE, [dep(REPO1, A)])
V = {
    'v2': lock(BASE, [dep(REPO1, A)], ver="'v0.0.2'"), 'v1': lock(BASE, [dep(REPO1, A)], ver="'v0.0.1'"), 'v4': lock(BASE, [dep(REPO1, A)], ver="'v0.0.4'"),
    'v10': lock(BASE, [dep(REPO1, A)], ver="'v0.1.0'"), 'v100': lock(BASE, [dep(REPO1, A)], ver="'v1.0.0'"), 'vplain': lock(BASE, [dep(REPO1, A)], ver="v0.0.3"),
    'vnov': lock(BASE, [dep(REPO1, A)], ver="'0.0.3'"), 'vnum': lock(BASE, [dep(REPO1, A)], ver="1"), 'vnone': good.replace("version: 'v0.0.3'\n", ''),
    'vup': lock(BASE, [dep(REPO1, A)], ver="'V0.0.3'"), 'vsp': lock(BASE, [dep(REPO1, A)], ver="' v0.0.3 '"), 'vjunk': lock(BASE, [dep(REPO1, A)], ver="'v0.x'"),
    'empty': '', 'comment': '# nothing\n', 'badyaml': good + '  : [\n', 'scalar': 'hello\n', 'seq': '- a\n',
    'json': json.dumps({'version': 'v0.0.3', 'workflows': {W + 'on.yml': [REPO1]}, 'dependencies': {REPO1: {'ref': 'fx/pc-lib1', 'commit': 'sha1-' + A, 'owner_id': OID, 'repo_id': RID}}}),
    'crlfbom': b'\xef\xbb\xbf' + good.replace('\n', '\r\n').encode(),
    'dupdep': lock(BASE, [dep(REPO1, B), dep(REPO1, A)]),
    'dupcase': lock(BASE, [dep(REPO1.replace('sankalphs', 'Sankalphs'), B), dep(REPO1, A)]),
    'extratop': good + 'zzz: 1\n', 'extradep': lock(BASE, [dep(REPO1, A, extra="        integrity: 'sha256-abc'\n        digest: x\n")]),
    'noids': good.replace(f'        owner_id: {OID}\n        repo_id: {RID}\n', ''), 'noref': good.replace("        ref: 'fx/pc-lib1'\n", ''),
    'nocommit': good.replace(f"        commit: 'sha1-{A}'\n", ''), 'noprefix': lock(BASE, [dep(REPO1, A, pre='')]), 'upsha': lock(BASE, [dep(REPO1, A.upper())]),
    'uppre': lock(BASE, [dep(REPO1, A, pre='SHA1-')]), 'short': lock(BASE, [dep(REPO1, A[:10])]),
    'nosha': lock(BASE, [dep(REPO1, '0123456789' * 4)]), 'othersha': lock(BASE, [dep(REPO1, CO4)]), 'unreach': lock(BASE, [dep(REPO1, C)]),
    'wrongids': lock(BASE, [dep(REPO1, A, oid=1, rid=2)]), 'strids': good.replace(str(OID), f"'{OID}'").replace(str(RID), f"'{RID}'"), 'badids': good.replace(str(OID), 'abc'),
    'nolist': lock({W + 'on.yml': []}, [dep(REPO1, A)]), 'listnodep': lock(BASE, []),
    'keycase': lock({W + 'on.yml': [REPO1.replace('sankalphs', 'SankalpHS')]}, [dep(REPO1.replace('sankalphs', 'SankalpHS'), A)]),
    'refcase': lock({W + 'on.yml': [REPO1.replace('fx/pc', 'FX/pc')]}, [dep(REPO1.replace('fx/pc', 'FX/pc'), A)]),
    'subkey': lock({W + 'on.yml': [SAY]}, [dep(SAY, A)]),
    'subrootkey': lock({W + 'on.yml': [SAY, REPO1]}, [dep(SAY, A), dep(REPO1, B)]),
    'pathdot': lock({'./' + W + 'on.yml': [REPO1]}, [dep(REPO1, A)]), 'pathshort': lock({'on.yml': [REPO1]}, [dep(REPO1, A)]),
    'pathcase': lock({W + 'ON.yml': [REPO1]}, [dep(REPO1, A)]), 'pathslash': lock({'/' + W + 'on.yml': [REPO1]}, [dep(REPO1, A)]),
    'stalewf': lock({**BASE, W + 'gone.yml': [REPO1]}, [dep(REPO1, A)]), 'refdiff': lock(BASE, [dep(REPO1, A, ref='main')]),
    'staledep': lock(BASE, [dep(REPO1, A), dep('actions/cache@v1', '1' * 40)]),
    'wfnull': good.replace(f"on.yml':\n        - '{REPO1}'\n", "on.yml': ~\n"), 'depsnull': good.split('dependencies:')[0] + 'dependencies:\n', 'nodeps': good.split('dependencies:')[0],
    'nowfs': "version: 'v0.0.3'\ndependencies:\n" + dep(REPO1, A), 'wfsnull': "version: 'v0.0.3'\nworkflows:\ndependencies:\n" + dep(REPO1, A),
    'wfsseq': f"version: 'v0.0.3'\nworkflows:\n    - '{W}on.yml'\ndependencies:\n" + dep(REPO1, A), 'anchor': good.replace("commit: '", "commit: &c '"),
    'twodocs': good + '---\nversion: v9\n', 'upkeys': good.replace('version:', 'Version:').replace('workflows:', 'Workflows:'), 'sha256': lock(BASE, [dep(REPO1, 'a' * 64, pre='sha256-')]),
}
ON = wf(job('lk', SAY, tail=''), job('plain', SAY).replace(step(SAY, 'plain'), '      - run: "true"\n'))
OFF = wf(job('off', SAY))
if __name__ == '__main__':
    for n, t in V.items():
        write('pc-lk-' + n, {W + 'on.yml': ON, W + 'off.yml': OFF, W + 'actions.lock': t})
    print(' '.join(names))
