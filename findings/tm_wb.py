#!/usr/bin/env python3
"""TM: WB sequences (#416-#423) with the lci on PATH (main build: PATH and LCI_* dirs set by the caller).
Usage: tm_wb.py <work> [extra lci args...]   (Windows: --os-policy all, as WB did)
Copies findings/wb_min.py + wb_wsl1.sh + wb_wsl2.sh sequences. Never runs lci push."""
import os, subprocess, sys

T = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wb_tool.py')
work, extra = sys.argv[1], sys.argv[2:]
only = os.environ.get('TM_ONLY', '')
DISP = ['--event', 'workflow_dispatch', '--inputs', '{"dry_run":false}']


def run(fx, label, args, fresh=False, ref=None):
    cmd = [sys.executable, T, 'lci', work, fx, label] + (['--fresh'] if fresh else []) + (['--ref', ref] if ref else []) + ['--'] + extra + args
    sys.stdout.flush()
    subprocess.run(cmd)
    sys.stdout.flush()


def want(g):
    return not only or g in only.split(',')


if want('inputs'):  # 416
    run('wb-min-inputs', 'd1', DISP, fresh=True)
    run('wb-min-inputs', 'd2-rerun', ['--rerun', 'last'])
    run('wb-min-inputs', 'd3', DISP)
    run('wb-min-inputs', 'd4-failed', ['--failed'])
    run('wb-min-inputs', 'd5', DISP)
    run('wb-min-inputs', 'd6-rerun-failed', ['--rerun', 'last', '--failed'])
if want('legs'):  # 417 418 419
    for fx in ('wb-min-legs', 'wb-min-coe', 'wb-min-dep2'):
        run(fx, 'a1', [], fresh=True)
        run(fx, 'a2-rerun-failed', ['--rerun', 'last', '--failed'])
if want('disp'):  # 416 (required input), 420
    run('wb-disp', 'd1', ['--workflow', 'wb-disp.yml', '--event', 'workflow_dispatch', '--inputs', '{"req":"hello","dry_run":false}'], fresh=True)
    run('wb-disp', 'd2-failed', ['--rerun', 'last', '--failed'])
    run('wb-disp', 'e1', ['--workflow', 'wb-disp2.yml', '--event', 'workflow_dispatch', '--inputs', '{"dry_run":false,"note":"given"}'])
    run('wb-disp', 'e2-rerun-failed', ['--rerun', 'last', '--failed'])
    run('wb-disp', 'e3-full-wf', ['--rerun', 'last', '--workflow', 'wb-disp2.yml'])
    run('wb-disp', 'j1', ['--event', 'workflow_dispatch', '--job', 'wb-disp2.yml/release', '--inputs', '{"dry_run":false}'])
    run('wb-disp', 'j2-failed', ['--failed'])
if want('tag'):  # 421 422
    run('wb-tag', 't1moved', ['--tag', 'wb-t1', '--workflow', 'wb-tag-ctx.yml', '--job', 'ctx'], fresh=True, ref='wb-t1')
    run('wb-tag', 'disp-t5', ['--event', 'workflow_dispatch', '--workflow', 'wb-tag-disp.yml', '--inputs', '{"dry_run":false}'], ref='wb-t5')
    run('wb-tag', 'disp-t5tag', ['--event', 'workflow_dispatch', '--tag', 'wb-t5', '--workflow', 'wb-tag-disp.yml', '--inputs', '{"dry_run":false}'])
if want('runid'):  # 423
    run('wb-runid', 'a1', [], fresh=True)
    run('wb-runid', 'a2-failed', ['--rerun', 'last', '--failed'])
    run('wb-runid', 'a3-rerun', ['--rerun', 'last'])
