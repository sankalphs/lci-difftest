#!/usr/bin/env python3
"""UD: two lci processes share one LCI_ACTIONS_DIR. A runs a remote action that writes into its own
directory and then watches its files for 15 s; B starts <delay> s later and fetches the same ref.
Usage: ud_race.py <work_root> <actions_dir> <out_prefix> [delay]  (Windows python or WSL python3)
"""
import os, subprocess, sys, time

here = os.path.dirname(os.path.abspath(__file__))
root, actions, out = sys.argv[1:4]
delay = float(sys.argv[4]) if len(sys.argv) > 4 else 4
py = sys.executable
cmd = lambda w, o: [py, os.path.join(here, 'ud_local.py'), os.path.join(root, w), 'fx/ud-min-mut', o, actions,
                    '--fresh', '--parallel', '1', '--no-cache']
a = subprocess.Popen(cmd('ra', out + 'A.json'))
time.sleep(delay)
b = subprocess.Popen(cmd('rb', out + 'B.json'))
a.wait(); b.wait()
print('done')
