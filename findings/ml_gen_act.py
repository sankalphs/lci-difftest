#!/usr/bin/env python3
"""Fixture ml-act1: docker:// steps and docker actions: args, entrypoint, image, env and input values and names, build folders."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ml_gen_svc import wf, write
from ml_gen_exec import VALS, NAMES, DK, st, job, venv, co
PY = 'python:3.12-alpine'
SHOW = '''import json, os, sys
k = sys.argv[1]
print("DIFF::%s=%s" % (k, json.dumps([a if len(a) < 500 else "len%d" % len(a) for a in sys.argv[2:]], ensure_ascii=False)))
if k.startswith("env"):
    N = @N@
    print("DIFF::%s_v=%s" % (k, json.dumps({a: (b if len(b) < 500 else "len%d" % len(b)) for a, b in sorted(os.environ.items()) if a.startswith(("V_", "INPUT_")) or a in N}, ensure_ascii=False)))
'''.replace('@N@', json.dumps(list(NAMES) + ['FOO', 'x']))
S = '/github/workspace/show.py'
ARGS = {'two': 'a b', 'dq': '"a b"', 'sq': "'a b'", 'dol': '$HOME ${X} `id` ~ *', 'nl': 'a\nb', 'nlend': 'a b\n', 'tab': 'a\tb', 'emp': '"" x ""', 'bs': 'C:\\d\\', 'bsq': '\\"a\\"', 'bsbsq': '"C:\\d\\\\" x', 'uni': 'größe 日本', 'trail': 'a   ', 'open': '"a b', 'dqdq': '""q r"" s',
        'mid': 'a"b c"d', 'punct': 'a,b;c&d|e>f <g (h)', 'dash': '-x --y=1', 'long': 'z' * 60000, 'dqd': '"a""b"', 'json': '{"a": "b c"}', 'jsonq': '"{\\"a\\": \\"b c\\"}"', 'hash': 'a # b', 'nul': '${{ null }}', 'boo': '${{ true }} ${{ 1.0 }}'}
ENTRY = {'q': '"python3"', 'lead': ' python3', 'trail': 'python3 ', 'mid': 'pyth"on"3', 'abs': '/usr/local/bin/python3', 'two': 'python3 -E', 'emp': '', 'nl': 'python3\n', 'dol': '$HOME', 'nul': '${{ null }}', 'list': '["python3"]'}
IMAGE = {'q': 'docker://"python:3.12-alpine"', 'lead': 'docker:// python:3.12-alpine', 'plat': 'docker://--platform linux/amd64 python:3.12-alpine', 'lib': 'docker://docker.io/library/python:3.12-alpine', 'argsimg': 'docker://python:3.12-alpine -c'}


def act(entry='python3', args=None, inputs=None, image='docker://' + PY, **k):
    r = {'using': 'docker', 'image': image}
    if entry is not None: r['entrypoint'] = entry
    if args is not None: r['args'] = args
    r.update(k)
    d = {'name': 'a', 'description': 'd', 'runs': r}
    if inputs is not None: d['inputs'] = inputs
    return json.dumps(d, ensure_ascii=False, indent=1)


F = {'show.py': SHOW}
jobs = {}
jobs['args'] = job(None, [co] + [st('a_' + k, {'uses': 'docker://' + PY, 'with': {'entrypoint': 'python3', 'args': '%s a_%s %s' % (S, k, v)}}) for k, v in ARGS.items()])
jobs['entry'] = job(None, [co] + [st('e_' + k, {'uses': 'docker://' + PY, 'with': {'entrypoint': v, 'args': '%s e_%s x' % (S, k)}}) for k, v in ENTRY.items()])
for k, v in IMAGE.items():
    jobs['i_' + k] = job(None, [co, st('s', {'uses': v, 'with': {'entrypoint': 'python3', 'args': '%s i_%s x' % (S, k)}})])
W = {'my key': '1', 'a"b': '2', 'a=b': '3', 'x-y': '4', 'x.y': '5', 'größe': '6', 'a\\': '7', 'num': 1.50, 'boo': True, 'nul': None, 'nl': 'a\nb', 'dol': '$HOME', 'a\tb': '8', '-e': '9'}
jobs['env'] = job(None, [co, st('env1', {'uses': 'docker://' + PY, 'env': venv, 'with': {'entrypoint': 'python3', 'args': S + ' env1'}}),
                         st('env2', {'uses': 'docker://' + PY, 'env': NAMES, 'with': {'entrypoint': 'python3', 'args': S + ' env2'}}),
                         st('env3', {'uses': 'docker://' + PY, 'with': dict(W, entrypoint='python3', args=S + ' env3')}),
                         st('env4', {'uses': './in', 'with': W}),
                         st('env5', {'uses': './renv'}),
                         st('env6', {'uses': './in', 'with': {'X': '${{ github.workspace }}', 'Y': 'a:${{ github.workspace }}', 'my key': 'upper'}})])
F['in/action.yml'] = act(args=[S, 'env4', '${{ inputs.num }}', '${{ inputs.def }}'], inputs=dict({k: {'description': 'd'} for k in W}, **{'def': {'description': 'd', 'default': 1.50}, 'defb': {'description': 'd', 'default': True}, 'defn': {'description': 'd', 'default': None}, 'defe': {'description': 'd', 'default': ''}, 'defq': {'description': 'd', 'default': 'a"b\\'}}))
F['renv/action.yml'] = act(args=[S, 'env5'], env=dict(venv, **NAMES))
jobs['cli'] = job(None, [st(k, {'uses': 'docker://alpine:3.20', 'env': v, 'with': {'args': 'echo DIFF::%s=ran' % k}}) for k, v in DK.items()]
                  + [st('genv', {'run': 'echo DOCKER_HOST=tcp://127.0.0.1:1 >> "$GITHUB_ENV"'}), st('genv2', {'uses': 'docker://alpine:3.20', 'with': {'args': 'echo DIFF::genv2=ran'}})])
jobs['lst'] = job(None, [co] + [st('l_' + k, {'uses': './lst', 'with': {'k': 'l_' + k, 'x': v}}) for k, v in list(VALS.items()) + [('jesc', '{"a":"say \\"hi\\" x"}'), ('tojson', '${{ toJSON(\'say "hi" x\') }}'), ('tojson2', '${{ toJSON(toJSON(\'a b\')) }}'), ('win', 'C:\\a b\\"c d"')]])
F['lst/action.yml'] = act(args=[S, '${{ inputs.k }}', '${{ inputs.x }}', 'END', 'e f'], inputs={'k': {'description': 'd'}, 'x': {'description': 'd'}})
ty = {'num': 1.50, 'boo': True, 'nul': None, 'hex': 0x10, 'xn': '${{ null }}', 'xb': '${{ true }}', 'xf': '${{ 1.0 }}'}
F['typ/action.yml'] = act(args=[S, 'typ'] + list(ty.values()) + ['END'])
F['anull/action.yml'] = act(entry=None, args=None, image='docker://alpine:3.20')
ent = {'q': '"python3"', 'lead': ' python3', 'two': 'python3 -E', 'mid': 'pyth"on"3', 'emp': ''}
for k, v in ent.items(): F['ent_%s/action.yml' % k] = act(entry=v, args=[S, 'n_' + k, 'x'])
F['pp/action.yml'] = json.dumps({'name': 'a', 'description': 'd', 'runs': {'using': 'docker', 'image': 'docker://' + PY, 'pre-entrypoint': '"python3"', 'entrypoint': 'python3', 'post-entrypoint': ' python3', 'args': [S, 'pp', 'x']}})
jobs['meta'] = job(None, [co, st('typ', {'uses': './typ'})] + [st('n_' + k, {'uses': './ent_' + k}) for k in ent] + [st('pp', {'uses': './pp'}), st('entw', {'uses': './in2', 'with': {'args': S + ' entw "a b" \'c d\'', 'entrypoint': '"python3"'}})])
F['in2/action.yml'] = act(entry=None, inputs={'args': {'description': 'd'}, 'entrypoint': {'description': 'd'}})
DF = 'FROM alpine:3.20\nCOPY m.txt /m.txt\nCMD ["cat", "/m.txt"]\n'
B = {'sp': ('my act', 'Dockerfile'), 'q': ('q"act', 'Dockerfile'), 'sq': ("q'act", 'Dockerfile'), 'dol': ('$HOME act', 'Dockerfile'), 'uni': ('größe', 'Dockerfile'), 'bs': ('b\\act', 'Dockerfile'), 'dot': ('dotd', './Dockerfile'), 'dash': ('-act', 'Dockerfile'), 'UP': ('UpAct', 'Dockerfile'), 'sub': ('subd', 'Dockerfile.my x'), 'trail': ('trl', 'Dockerfile ')}
bs = [co]
for k, (d, f) in B.items():
    F['%s/%s' % (d, f.strip().lstrip('./'))] = DF
    F['%s/m.txt' % d] = 'DIFF::b_%s=ran\n' % k
    F['%s/action.yml' % d] = act(entry=None, image=f)
    bs.append(st('b_' + k, {'uses': './' + d}))
jobs['build'] = job(None, bs)
F['.github/workflows/w.yml'] = wf(jobs)
if __name__ == '__main__':
    write('ml-act1', F)
