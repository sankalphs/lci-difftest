#!/usr/bin/env python3
"""ml_modes.py <mode> <fixture>...: run a published fixture with lci. Modes: default, isolate, old. Writes out/<fixture>/ml-<mode>.json"""
import os, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R + '/harness')
import linux_host as L
D = L.D
mode = sys.argv[1]
for n in sys.argv[2:]:
    m = D.meta(n)
    env = L.clean_env()
    env.update(LCI=R + '/findings/ml_lci.sh', MLS=os.environ['MLS'], TMPDIR=os.environ['TMPDIR'], DIFFTEST_WORK=os.environ['MLS'] + '/work/' + mode,
               ML_ARGS={'isolate': '--isolate', 'hosted': '--hosted', 'par': '--parallel 3'}.get(mode, '') + ' ' + ' '.join(D.cfg(n).get('lci_args', [])))
    if mode == 'old':
        env['ML_LCI'] = os.environ['ML_OLD_LCI']  # path of the 5b2d0a9 build
    subprocess.run([sys.executable, R + '/harness/local.py', D.URL, m['branch'], m['sha'], os.path.join(D.out_dir(n), 'ml-%s.json' % mode)], env=env)
    print('done', mode, n, flush=True)
