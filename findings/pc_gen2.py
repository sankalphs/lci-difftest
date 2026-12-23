#!/usr/bin/env python3
"""Generator of the fixtures/pc-* wave 2 (more lockfile cases, action.yml reader) and the minimal fixtures pc-min-*."""
import subprocess
from pc_gen import *  # noqa: F401,F403
names.clear()
F, G = S['F'], S['G']
REPO3, REPO4 = f'{R}@fx/pc-lib3', f'{R}@fx/pc-lib4'


def tag(repo, t):
    o = subprocess.run(['git', 'ls-remote', 'https://github.com/' + repo, 'refs/tags/' + t, 'refs/tags/' + t + '^{}'], capture_output=True, text=True).stdout.split()
    return o[-2]


CO = lambda t, sha: dep('actions/checkout@' + t, sha, oid=44036562, rid=197814629)
COUT = '      - {id: co, uses: "actions/checkout@v4"}\n      - run: echo "DIFF::co.out=${{ steps.co.outputs.ref }}|$([ -n "${{ steps.co.outputs.commit }}" ] && echo yes || echo no)"\n'
COJ = 'on: push\njobs:\n  co:\n    runs-on: ubuntu-latest\n    steps:\n' + COUT
v417 = tag('actions/checkout', 'v4.1.7')
write('pc-min-lkshim', {W + 'locked.yml': COJ, W + 'unlocked.yml': COJ, W + 'actions.lock': lock({W + 'locked.yml': ['actions/checkout@v4']}, [CO('v4', v417)])})
CTX = wf(job('ctx', f'{R}/ctx@fx/pc-lib4'), job('node', f'{R}/node@fx/pc-lib4', '-'))
write('pc-lkctx', {W + 'locked.yml': CTX, W + 'unlocked.yml': CTX, W + 'actions.lock': lock({W + 'locked.yml': [REPO4]}, [dep(REPO4, F)])})
# no remote_actions: a shim without a pin inside a local composite
SH = 'name: l\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: "echo DIFF::l.in1=1"}\n    - uses: actions/checkout@v5\n    - {shell: bash, run: "echo DIFF::l.in2=1"}\n'
write('pc-lknora', {'.lci.yml': '{}\n', 'acts/l/action.yml': SH, W + 'l.yml': wf(job('l', './acts/l', '-', pre=co)), W + 's.yml': wf(job('s', '$/acts/l', '-')),
                    W + 'actions.lock': lock({W + 'l.yml': ['actions/checkout@v4'], W + 's.yml': []}, [CO('v4', v417)])})

# ---- action.yml reader sweep: one job, one local action per case ----
HEAD = 'name: x\nruns:\n  using: composite\n  steps:\n'
OK = '    - {shell: bash, run: "echo in"}\n'
ar = {
    'ctl': HEAD + OK, 'flowcolon': HEAD + '    - {shell: bash, run: echo a:b}\n', 'flowurl': HEAD + '    - shell: bash\n      run: echo\n      env: {U: http://x.y/z}\n',
    'flowurlq': HEAD + '    - shell: bash\n      run: echo\n      env: {U: "http://x.y/z"}\n', 'flowseq': 'name: x\nbranding: [a:b]\n' + HEAD[8:] + OK, 'flowtime': HEAD + '    - shell: bash\n      run: echo\n      env: {U: 10:30}\n',
    'flowtrail': HEAD + '    - shell: bash\n      run: echo\n      env: {U: a:}\n', 'flowq': HEAD + '    - shell: bash\n      run: echo\n      env: {U: a?b}\n', 'blockq': HEAD + '    - shell: bash\n      run: echo\n      env:\n        U: a?b\n',
    'jsonstyle': '{"name":"x","runs":{"using":"composite","steps":[{"shell":"bash","run":"echo a:b"}]}}\n', 'jsonnos': '{"name":"x","runs":{"using":"composite","steps":[{"shell":"bash","run":echo}]}}\n',
    'tabws': HEAD + '    - shell: bash\t\n      run: echo\t# c\n', 'tabsep': HEAD + '    - shell:\tbash\n      run: echo\n', 'yamldir': '%YAML 1.2\n---\n' + HEAD + OK, 'yamldir11': '%YAML 1.1\n---\n' + HEAD + OK, 'yamldir3': '%YAML 1.3\n---\n' + HEAD + OK,
    'docstart': '---\n' + HEAD + OK, 'docend': HEAD + OK + '...\n', 'trailcomma': HEAD + '    - {shell: bash, run: echo, }\n', 'dblcomma': HEAD + '    - {shell: bash,, run: echo}\n',
    'escslash': HEAD + '    - {shell: bash, run: "echo a\\/b"}\n', 'escbad': HEAD + '    - {shell: bash, run: "echo a\\qb"}\n', 'escx': HEAD + '    - {shell: bash, run: "echo \\x41\\u0042"}\n', 'qmarkkey': '? name\n: x\n' + HEAD[8:] + OK,
    'flowml': HEAD + '    - {shell: bash,\n   run: echo}\n', 'blockind': HEAD + '    - shell: bash\n      run: |2\n          echo hi\n', 'blockplus': HEAD + '    - shell: bash\n      run: >+\n        echo hi\n\n', 'colonval': HEAD + '    - shell: bash\n      run: echo a: b\n',
    'percent': 'name: x\ndescription: %y\n' + HEAD[8:] + OK, 'at': 'name: @x\n' + HEAD[8:] + OK, 'backtick': 'name: `x`\n' + HEAD[8:] + OK, 'dash': 'name: -x\n' + HEAD[8:] + OK, 'hash': 'name: a#b\n' + HEAD[8:] + OK, 'bang': 'name: !x\n' + HEAD[8:] + OK,
    'star': 'name: *x\n' + HEAD[8:] + OK, 'unterm': 'name: "x\n' + HEAD[8:] + OK, 'mlquote': 'name: "x\n  y"\n' + HEAD[8:] + OK, 'mlquote0': 'name: "x\ny"\n' + HEAD[8:] + OK, 'mlplain': 'name: x\n  y\n' + HEAD[8:] + OK,
    'nodash': 'name: x\nruns:\n  using: composite\n  steps:\n  - {shell: bash, run: echo}\n', 'seqkey': HEAD + '    - {shell: bash, run: echo, env: {[a]: b}}\n', 'nul': b'name: "a\\0b"\n' + (HEAD[8:] + OK).encode(),
    'ctrl': b'name: "a\x07b"\n' + (HEAD[8:] + OK).encode(), 'del': b'name: "a\x7fb"\n' + (HEAD[8:] + OK).encode(), 'nbspind': ('name: x\u00a0\n' + HEAD[8:] + OK).encode(), 'emoji': ('name: \U0001F600\n' + HEAD[8:] + OK).encode(), 'bommid': ('name: a\ufeffb\n' + HEAD[8:] + OK).encode(),
    'longkey': HEAD + '    - shell: bash\n      run: echo\n      env:\n        ' + 'K' * 1030 + ': v\n', 'longflow': HEAD + '    - {shell: bash, run: echo, env: {' + 'K' * 1030 + ': v}}\n', 'emptyflow': HEAD + '    - {shell: bash, run: echo, env: {}}\n',
    'cmtend': HEAD + OK + '#', 'cmtind': HEAD + '  # c\n' + OK + '      # d\n', 'keysp': 'name : x\n' + HEAD[8:] + OK, 'quotkey': '"name": x\n' + "'runs':\n" + HEAD[14:] + OK,
}
st = 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n'
for k in ar:
    st += f'      - {{id: {k}, uses: ./r/{k}, continue-on-error: true}}\n'
st += '      - if: always()\n        shell: bash\n        run: |\n' + ''.join(f'          echo "DIFF::{k}=${{{{ steps.{k}.outcome }}}}"\n' for k in ar)
write('pc-aread', {W + 'a.yml': st, **{f'r/{k}/action.yml': v for k, v in ar.items()}})

# ---- minimal fixtures ----
write('pc-min-badaction', {W + 'bad.yml': wf(job('bad', L3('badyml'), '-'), job('badiff', L3('badyml'), '-', tail='        if: false\n'), job('nomaincoe', L3('nomain'), '-', tail='        continue-on-error: true\n'))})
LN = 'name: l\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: "echo DIFF::l.in1=1"}\n    - uses: ' + L3('node99') + '\n      if: false\n'
write('pc-min-nestbad', {W + 'nest.yml': wf(job('remote', L3('n-iff-node99'), '-'), job('rembad', L3('n-iff-badyml'), '-'), job('local', './acts/l', '-', pre=co)), 'acts/l/action.yml': LN})
FA = 'name: x\ninputs:\n  url: {default: "http://localhost"}\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: echo DIFF::url=http://example.com}\n'
write('pc-min-flowaction', {W + 'flow.yml': wf(job('local', './acts/f', '-', pre=co), job('remote', L3('flowcolon'), '-')), 'acts/f/action.yml': FA})
SM = 'name: say\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: "echo DIFF::say=commit"}\n'
write('pc-min-selfws', {W + 'self.yml': wf(job('nocheckout', '$/acts/say', '-'), job('edited', '$/acts/say', '-', pre=co + '      - run: sed -i s/=commit/=edited/ acts/say/action.yml\n'),
                                          job('removed', '$/acts/say', '-', pre=co + '      - run: rm -rf acts\n')), 'acts/say/action.yml': SM, 'difftest.json': '{"lci_args": ["--isolate"]}\n'})
write('pc-min-selfsetup', {W + 'self.yml': wf(job('iff', '$/acts/nope', '-', pre=co, tail='        if: false\n'), job('coe', '$/acts/nope', '-', pre=co, tail='        continue-on-error: true\n'),
                                             job('bad', '$/acts/bad', '-', pre=co, tail='        continue-on-error: true\n')), 'acts/bad/action.yml': acts['acts/bad/action.yml']})
write('pc-min-selfpre', {W + 'self.yml': wf(job('pre', '$/acts/node', '-', pre=co)), **{k: v for k, v in acts.items() if '/node/' in k}})
write('pc-min-selfcomp', {W + 'self.yml': wf(job('local', './acts/outer', '-', pre=co), job('remote', f'{R}/selfd@fx/pc-lib1')), 'acts/say/action.yml': SM,
                          'acts/outer/action.yml': 'name: outer\nruns:\n  using: composite\n  steps:\n    - uses: $/acts/say\n'})
write('pc-min-selfcall', {W + 'call.yml': f'on: push\njobs:\n  r:\n    uses: {R}/.github/workflows/pc-called-self.yml@fx/pc-lib2\n'})
write('pc-min-selfat', {W + 'at.yml': wf(job('at', '$/acts/say@main', '-', pre=co, tail='        if: false\n')), W + 'ok.yml': wf(job('ok', '$/acts/say', '-', pre=co)), 'acts/say/action.yml': SM})
write('pc-min-lkunlisted', {W + 'direct.yml': wf(job('direct', SAY)), W + 'nested.yml': wf(job('nested', NEST2)), W + 'stale.yml': wf(job('stale', SAY)), W + 'ok.yml': wf(job('ok', SAY)),
                            W + 'actions.lock': lock({W + 'direct.yml': [], W + 'nested.yml': [REPO1], W + 'stale.yml': [REPO1, 'actions/cache@v1'], W + 'ok.yml': [REPO1]}, [dep(REPO1, A), dep(REPO2, C)])})
NOID = dep(REPO1, A).replace(f'        owner_id: {OID}\n        repo_id: {RID}\n', '')
write('pc-min-lkform', {W + 'noids.yml': wf(job('noids', SAY)), W + 'refdiff.yml': wf(job('refdiff', f'{R}/say@fx/pc-lib2')), W + 'extra.yml': wf(job('extra', L3('ok'), '-')), W + 'ok.yml': wf(job('ok', f'{R}/ctx@fx/pc-lib4')),
                        W + 'actions.lock': lock({W + 'noids.yml': [REPO1], W + 'refdiff.yml': [REPO2], W + 'extra.yml': [REPO3], W + 'ok.yml': [REPO4]},
                                                 [NOID, dep(REPO2, C, ref='main'), dep(REPO3, S['E'], extra="        digest: 'x'\n"), dep(REPO4, F)])})
write('pc-min-lknosha', {W + 'nosha.yml': wf(job('nosha', SAY)), W + 'upper.yml': wf(job('upper', f'{R}/say@fx/pc-lib2')), W + 'plain.yml': wf(job('plain', f'{R}/say@' + '0123456789' * 4)),
                         W + 'actions.lock': lock({W + 'nosha.yml': [REPO1], W + 'upper.yml': [REPO2]}, [dep(REPO1, '0123456789' * 4), dep(REPO2, C.upper())])})
write('pc-min-lkdot', {W + 'dot.yml': wf(job('dot', SAY)), W + 'on.yml': wf(job('on1', SAY)), W + 'actions.lock': lock({'./' + W + 'dot.yml': [REPO1], W + 'on.yml': [REPO1]}, [dep(REPO1, A)])})
print(' '.join(names))
