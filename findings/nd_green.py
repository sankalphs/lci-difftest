#!/usr/bin/env python3
"""nd_green.py <fixture> <R|P>: does result reuse let a new break pass?
The projects have planted bugs in every job, so commit C of nd_run.py is red in any case. Here a local commit first takes
out the steps that fail (until the run is green), the green commit runs twice, then a commit breaks a step that passed.
Expected: 0, 0, 1 and 1 with --no-cache. No push."""
import glob, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yaml, nd_run as N, difftest as D, linux_host as L
BREAK = {'nd-cfnk8s': {'docker/Dockerfile.ok': ['RUN echo hi', 'RUN sudo echo hi']}, 'nd-ml': {'data/train.csv': ['x,z,y\n', 'q,z,y\n']},
         'nd-gen': {'proto/shop/v1/order.proto': ['syntax =', 'syntx =']}, 'nd-i18n': {'tools/tty.py': ['import ', 'imprt ']}}
class Y(yaml.SafeLoader): pass
Y.yaml_implicit_resolvers = {c: [(t, r) for t, r in v if t != 'tag:yaml.org,2002:bool'] for c, v in yaml.SafeLoader.yaml_implicit_resolvers.items()}
Y.add_implicit_resolver('tag:yaml.org,2002:bool', re.compile('^(true|false)$'), list('tf'))
n, mode = sys.argv[1:3]; env = L.clean_env(); m = D.meta(n)
w = os.path.join(env['DIFFTEST_WORK'], 'green-%s-%s-%d' % (n, mode, os.getpid()), 'r')  # a new path each time (#1030); shutil.rmtree(os.path.dirname(w), ignore_errors=True)
subprocess.run(['git', 'clone', '-q', '-b', m['branch'], D.URL, w], check=True, env=env)
g = lambda *a: subprocess.run(['git', '-C', w, *a], check=True, env=env, capture_output=True)
g('branch', '--unset-upstream'); g('update-ref', '-d', 'refs/remotes/origin/' + m['branch'])
def run(lab, *a):
    p = subprocess.run([os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict', *N.MODES[mode], *a], cwd=w, env=env, capture_output=True, text=True, timeout=900)
    r = N.parse(p); g('reset', '-q', '--hard'); g('clean', '-fdq')
    print(n, mode, lab, 'exit', r['exit'], r['error'] or '', 'cached', [k for k, v in r['jobs'].items() if 'cached' in v['reason'] or 'dupl' in v['reason']],
          'red', {k: [s[0][:60] for s in v['steps'] if s[1] == 'failure'] for k, v in r['jobs'].items() if v['conclusion'] == 'failure'}, flush=True)
    return r
f = glob.glob(w + '/.github/workflows/*.yml'); assert len(f) == 1; f = f[0]
for i in range(6):
    r = run('strip%d' % i, '--no-cache')
    if r['exit'] == 0: break
    y = yaml.load(open(f), Y); changed = 0
    for jid, j in y['jobs'].items():
        bad = set()
        for k, v in r['jobs'].items():
            name = k.split('/', 1)[1]
            if name == jid or name.startswith(jid + ' ('):
                bad |= {q for q, s in enumerate(v['steps'][:len(j['steps'])]) if s[1] == 'failure' and j['steps'][q].get('continue-on-error') is not True}
        j['steps'] = [s for q, s in enumerate(j['steps']) if q not in bad]; changed += len(bad)
    assert changed, 'nothing to take out'
    yaml.dump(y, open(f, 'w'), sort_keys=False, width=10000); g('commit', '-qam', 'strip')
else: sys.exit('not green')
run('green'); run('green again'); N.edit(w, BREAK[n]); g('commit', '-qam', 'break'); run('break'); run('break --no-cache', '--no-cache')
