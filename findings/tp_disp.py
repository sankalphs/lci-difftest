#!/usr/bin/env python3
"""TP: rerun recorded workflow_dispatch cases (harness/q_dispatch.py) with lci main only; GitHub runs are not repeated.

Usage: python findings/tp_disp.py <fixture> <cases.json> [label ...]
Needs out/<fixture>--<label>/gh.json (recorded GitHub run). Runs findings/tp_tool.py win, then wsl, per case
with `--event workflow_dispatch --workflow <wf> --inputs @<file>`; results in out/tp-main/<fixture>--<label>/.
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMP = os.environ.get('TEMP') or os.environ.get('TMP')
fx, cases_file, labels = sys.argv[1], sys.argv[2], sys.argv[3:]
cases = json.load(open(cases_file, encoding='utf-8'))
idir = os.path.join(TEMP, 'tp-scr', 'inputs')
os.makedirs(idir, exist_ok=True)
for c in cases:
    if labels and c['label'] not in labels:
        continue
    pseudo = f"{fx}--{c['label']}"
    if not os.path.exists(os.path.join(ROOT, 'out', pseudo, 'gh.json')):
        print('NO GH RECORD', pseudo, flush=True)
        continue
    inputs = dict(c.get('inputs', {}))
    if not c.get('no_case') and not c.get('omit_case'):
        inputs.setdefault('case', c['label'])
    f = os.path.join(idir, pseudo + '.json')
    json.dump(inputs, open(f, 'w', encoding='utf-8'))
    wslf = '/mnt/' + f[0].lower() + f[2:].replace('\\', '/')
    for side, path in (('win', f), ('wsl', wslf)):
        extra = ['--event', 'workflow_dispatch', '--workflow', c['workflow']]
        if inputs:
            extra += ['--inputs', '@' + path]
        extra += c.get('lci_args', [])
        subprocess.run([sys.executable, os.path.join(ROOT, 'findings', 'tp_tool.py'), side, pseudo, '--'] + extra,
                       cwd=ROOT)
