"""TJ: run the Windows lci leg with registry-spelled env names (Path, ComSpec, SystemRoot, windir, ...).

Git Bash upper-cases these names; this checks whether lci or the parent shell decides the spelling.
python findings/tj_mixenv.py <fixture> <out.json>
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'harness'))
import difftest as H  # noqa: E402

SPELL = {'PATH': 'Path', 'COMSPEC': 'ComSpec', 'SYSTEMROOT': 'SystemRoot', 'WINDIR': 'windir',
         'PROGRAMFILES': 'ProgramFiles', 'PROGRAMDATA': 'ProgramData'}
name, out = sys.argv[1], sys.argv[2]
tmp = tempfile.gettempdir()
env = {SPELL.get(k.upper(), k): v for k, v in os.environ.items()}
env.pop('HOME', None)
env.update({'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576',
            'LCI_STATE_DIR': os.path.join(tmp, 'tj-state'), 'LCI_ACTIONS_DIR': os.path.join(tmp, 'tj-actions'),
            'DIFFTEST_WORK': os.path.join(tmp, 'tj-work')})
m = H.meta(name)
subprocess.run([sys.executable, os.path.join(H.ROOT, 'harness', 'local.py'), H.URL, m['branch'], m['sha'], out]
               + H.cfg(name).get('lci_args', []), check=True, env=env)
