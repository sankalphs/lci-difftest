#!/usr/bin/env python3
"""TO: #571 and #572 with lci MAIN, no push (runs on Windows python or WSL python3).

Usage: to_ud.py <root> <out_prefix> 571|572
  The caller sets LCI (binary), LCI_STATE_DIR, LCI_TOOL_CACHE. Actions dirs are <root>/act-571, <root>/act-572 (fresh).
571: run fx/ud-min-offline online (saves the ref), then again with git refusing https (UD_GITCFG
     protocol.https.allow=never), --no-cache both. The ref did not move, so the output is the same either way;
     the check is whether lci reports the failed ls-remote (warning / error / not ok) or silently uses the saved sha.
572: findings/ud_race.py with delay 6 (two concurrent runs, one shared actions dir).
"""
import os, shutil, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
root, out, which = sys.argv[1:4]
os.makedirs(root, exist_ok=True)
py = sys.executable
local = os.path.join(here, 'ud_local.py')
if which == '571':
    act = os.path.join(root, 'act-571')
    shutil.rmtree(act, ignore_errors=True)
    args = ['--parallel', '1', '--no-cache']
    subprocess.run([py, local, os.path.join(root, 'off'), 'fx/ud-min-offline', out + '-571-online.json', act, '--fresh'] + args)
    env = dict(os.environ, UD_GITCFG='protocol.https.allow=never')
    subprocess.run([py, local, os.path.join(root, 'off'), 'fx/ud-min-offline', out + '-571-refused.json', act] + args, env=env)
else:
    act = os.path.join(root, 'act-572')
    shutil.rmtree(act, ignore_errors=True)
    subprocess.run([py, os.path.join(here, 'ud_race.py'), root, act, out + '-572-', '6'])
print('done', which)
