#!/usr/bin/env python3
"""YI: generate the closed-PR fixtures from fixtures/yi-merge (ctl.yml, t_merged.yml written by hand).
Adds filter workflows and zl.json; copies the workflows to yi-squash, yi-rebase, yi-close.
Usage: python findings/yi_gen.py"""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures')
SRC = os.path.join(FX, 'yi-merge')

FILTERS = {
    't_default': '  pull_request:\n',
    'p_src': '  pull_request:\n    types: [closed]\n    paths: [\'src/**\']\n',
    'p_b': '  pull_request:\n    types: [closed]\n    paths: [\'b/**\']\n',
    'br_base': '  pull_request:\n    types: [closed]\n    branches: [\'fx/yi-*-base\']\n',
    'br_main': '  pull_request:\n    types: [closed]\n    branches: [main]\n',
}
JOB = '''jobs:
  j:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::action=${{ github.event.action }}"
          echo "DIFF::wf=%s"
'''

wf = os.path.join(SRC, '.github', 'workflows')
for name, on in FILTERS.items():
    with open(os.path.join(wf, name + '.yml'), 'w', newline='\n') as f:
        f.write(f'name: {name}\non:\n{on}' + JOB % name)

# A: base files; B1: base moves (b/ only); H1, H2: head commits (src/ only).
spec = {
    'commits': [
        {'id': 'A', 'parents': [], 'src': True, 'msg': 'A base', 'ops': [['w', 'b/base.txt', 'a\n'], ['w', 'README.md', 'yi\n']]},
        {'id': 'B1', 'parents': ['A'], 'msg': 'B1 base moves', 'date': '2026-03-04T06:00:00+00:00', 'ops': [['w', 'b/base.txt', 'b1\n']]},
        {'id': 'H1', 'parents': ['A'], 'msg': 'H1 head one', 'date': '2026-03-04T07:00:00+00:00', 'ops': [['w', 'src/h1.txt', 'h1\n']]},
        {'id': 'H2', 'parents': ['H1'], 'msg': 'H2 head two', 'date': '2026-03-04T08:00:00+00:00', 'ops': [['w', 'src/h2.txt', 'h2\n']]},
    ],
    'base': 'B1', 'head': 'H2', 'label': 'yi-lbl',
}
steps = {'yi-merge': [['merge', 'merge']], 'yi-squash': [['merge', 'squash']], 'yi-rebase': [['merge', 'rebase']],
         'yi-close': [['close']]}
for name, st in steps.items():
    d = os.path.join(FX, name)
    if name != 'yi-merge':
        shutil.rmtree(os.path.join(d, '.github'), ignore_errors=True)
        shutil.copytree(os.path.join(SRC, '.github'), os.path.join(d, '.github'))
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'zl.json'), 'w', newline='\n') as f:
        json.dump(dict(spec, steps=st), f, indent=1)
print('ok')
