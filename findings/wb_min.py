#!/usr/bin/env python3
"""WB minimal fixtures: lci sequences. Usage: wb_min.py <work> [extra lci args...] (Windows: --os-policy all)."""
import os, subprocess, sys

T = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wb_tool.py')
work, extra = sys.argv[1], sys.argv[2:]
DISP = ['--event', 'workflow_dispatch', '--inputs', '{"dry_run":false}']


def run(fx, label, args, fresh=False):
    cmd = [sys.executable, T, 'lci', work, fx, label] + (['--fresh'] if fresh else []) + ['--'] + extra + args
    subprocess.run(cmd)
    sys.stdout.flush()


run('wb-min-inputs', 'd1', DISP, fresh=True)
run('wb-min-inputs', 'd2-rerun', ['--rerun', 'last'])
run('wb-min-inputs', 'd3', DISP)
run('wb-min-inputs', 'd4-failed', ['--failed'])
run('wb-min-inputs', 'd5', DISP)
run('wb-min-inputs', 'd6-rerun-failed', ['--rerun', 'last', '--failed'])
for fx in ('wb-min-legs', 'wb-min-coe', 'wb-min-dep2'):
    run(fx, 'a1', [], fresh=True)
    run(fx, 'a2-rerun-failed', ['--rerun', 'last', '--failed'])
