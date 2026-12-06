#!/usr/bin/env python3
"""Generate fixture x-wr (workflow_run upstreams + downstreams) and the main copy.

Usage: x_gen.py            writes fixtures/x-wr
The downstream files (xdn-*.yml) must also be on main of the difftest repo for GitHub.
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures', 'x-wr')
WF = os.path.join(FX, '.github', 'workflows')

MATRIX = """    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
"""


def up(name_line, run_name, jobs):
    head = (name_line + '\n' if name_line else '') + (f'run-name: "{run_name}"\n' if run_name else '')
    return head + 'on: push\njobs:\n' + jobs


def pyjob(jid, test, extra=''):
    return (f'  {jid}:\n' + extra + MATRIX +
            '    steps:\n      - uses: actions/checkout@v4\n'
            f'      - run: python -m unittest -v {test}\n')


UPS = {
    'xup-ci.yml': up('name: x-up red', 'x-up red on ${{ github.ref_name }}',
                     pyjob('pass', 'test_ok') + pyjob('fail', 'test_bug')),
    'xup-green.yml': up('name: x-up green', '',
                        pyjob('pass', 'test_ok') + pyjob('coe', 'test_bug', '    continue-on-error: true\n') +
                        pyjob('skip', 'test_ok', '    if: false\n')),
    'xup-skip.yml': up('name: x-up skipped', '', pyjob('never', 'test_ok', '    if: false\n')),
    'xup-noname.yml': up('', '', pyjob('pass', 'test_ok')),
}

INFO = r"""  info:
""" + MATRIX + r"""    defaults:
      run:
        shell: bash
    steps:
      - env:
          ACTION: ${{ github.event.action }}
          CONC: ${{ toJSON(github.event.workflow_run.conclusion) }}
          STATUS: ${{ github.event.workflow_run.status }}
          EVENT: ${{ github.event.workflow_run.event }}
          HB: ${{ github.event.workflow_run.head_branch }}
          HS: ${{ github.event.workflow_run.head_sha }}
          NAME: ${{ github.event.workflow_run.name }}
          WPATH: ${{ github.event.workflow_run.path }}
          TITLE: ${{ github.event.workflow_run.display_title }}
          ATTEMPT: ${{ github.event.workflow_run.run_attempt }}
          HCID: ${{ github.event.workflow_run.head_commit.id }}
          HCMSG: ${{ github.event.workflow_run.head_commit.message }}
          PRS: ${{ toJSON(github.event.workflow_run.pull_requests) }}
          REPO: ${{ github.event.workflow_run.repository.full_name }}
          HREPO: ${{ github.event.workflow_run.head_repository.full_name }}
          HASWFID: ${{ github.event.workflow_run.workflow_id != null }}
          EVWFNAME: ${{ github.event.workflow.name }}
          EVWFPATH: ${{ github.event.workflow.path }}
          EVREPO: ${{ github.event.repository.full_name }}
          REF: ${{ github.ref }}
          REFNAME: ${{ github.ref_name }}
          REFTYPE: ${{ github.ref_type }}
          EVNAME: ${{ github.event_name }}
          WFNAME: ${{ github.workflow }}
          ISSUCC: ${{ github.event.workflow_run.conclusion == 'success' }}
        run: |
          for k in ACTION CONC STATUS EVENT HB HS NAME WPATH TITLE ATTEMPT HCID HCMSG PRS REPO HREPO HASWFID \
                   EVWFNAME EVWFPATH EVREPO REF REFNAME REFTYPE EVNAME WFNAME ISSUCC; do
            echo "DIFF::$k=${!k}"
          done
          echo "DIFF::env_ref=$GITHUB_REF"
          echo "DIFF::env_ref_name=$GITHUB_REF_NAME"
          echo "DIFF::env_event=$GITHUB_EVENT_NAME"
          echo "DIFF::env_workflow=$GITHUB_WORKFLOW"
          python -c 'import json,os;e=json.load(open(os.environ["GITHUB_EVENT_PATH"],encoding="utf-8"));w=e.get("workflow_run") or {};print("DIFF::ev_keys="+",".join(sorted(e)));print("DIFF::wr_keys="+",".join(sorted(w)));print("DIFF::wf_keys="+",".join(sorted(e.get("workflow") or {})));print("DIFF::wr_conc_type="+type(w.get("conclusion")).__name__);print("DIFF::wr_id_type="+type(w.get("id")).__name__);print("EVENTJSON::"+json.dumps(e,separators=(",",":")))'
"""


def gate(jid, cond):
    return (f'  {jid}:\n    if: {cond}\n' + MATRIX +
            f'    steps:\n      - run: echo "DIFF::gate={jid}"\n')


GATES = (gate('on-success', "github.event.workflow_run.conclusion == 'success'") +
         gate('on-failure', "github.event.workflow_run.conclusion == 'failure'") +
         gate('on-other', "github.event.workflow_run.conclusion != 'success' && github.event.workflow_run.conclusion != 'failure'"))


def down(name, trigger):
    return (f'name: {name}\nrun-name: "xdn ${{{{ github.event.workflow_run.name }}}} | ${{{{ github.event.action }}}}"\n'
            f'on:\n  workflow_run:\n{trigger}jobs:\n' + INFO + GATES)


DOWNS = {
    'xdn-all.yml': down('x-dn all', '    workflows: ["x-up red", "x-up green", "x-up skipped"]\n    types: [completed]\n'),
    'xdn-np.yml': down('x-dn np', '    workflows: [".github/workflows/xup-noname.yml"]\n'),
    'xdn-nf.yml': down('x-dn nf', '    workflows: ["xup-noname", "xup-noname.yml"]\n'),
    'xdn-case.yml': down('x-dn case', '    workflows: ["X-UP RED"]\n'),
    'xdn-glob.yml': down('x-dn glob', '    workflows: ["x-up g*"]\n    branches: ["fx/x-**"]\n'),
    'xdn-req.yml': down('x-dn req', '    workflows: ["x-up green"]\n    types: [requested]\n'),
    'xdn-ign.yml': down('x-dn ign', '    workflows: ["x-up red"]\n    branches-ignore: ["fx/**"]\n'),
    'xdn-br.yml': down('x-dn br', '    workflows: ["x-up red"]\n    branches: [main]\n'),
    'xdn-none.yml': down('x-dn none', '    workflows: ["x-up nope"]\n'),
    'xdn-chain.yml': down('x-dn chain', '    workflows: ["x-dn all"]\n    branches: [main]\n'),
}

CODE = {
    'calc.py': 'def add(a, b):\n    return a - b  # planted bug\n\n\ndef mul(a, b):\n    return a * b\n',
    'test_ok.py': 'import unittest\nfrom calc import mul\n\n\nclass T(unittest.TestCase):\n'
                  '    def test_mul(self):\n        self.assertEqual(mul(3, 4), 12)\n\n\nif __name__ == "__main__":\n    unittest.main()\n',
    'test_bug.py': 'import unittest\nfrom calc import add\n\n\nclass T(unittest.TestCase):\n'
                   '    def test_add(self):\n        self.assertEqual(add(2, 2), 4)\n\n\nif __name__ == "__main__":\n    unittest.main()\n',
}


MIN_INFO = r"""  info:
""" + MATRIX + r"""    defaults:
      run:
        shell: bash
    steps:
      - env:
          NAME: ${{ github.event.workflow_run.name }}
          EVWFNAME: ${{ github.event.workflow.name }}
          HB: ${{ github.event.workflow_run.head_branch }}
          EVENT: ${{ github.event.workflow_run.event }}
          CONC: ${{ github.event.workflow_run.conclusion }}
          PRSEMPTY: ${{ toJSON(github.event.workflow_run.pull_requests) == '[]' }}
        run: |
          for k in NAME EVWFNAME HB EVENT CONC PRSEMPTY; do echo "DIFF::$k=${!k}"; done
          python -c 'import json,os;e=json.load(open(os.environ["GITHUB_EVENT_PATH"],encoding="utf-8"));print("EVENTJSON::"+json.dumps(e,separators=(",",":")))'
"""


def min_down(name, trigger):
    return (f'name: {name}\nrun-name: "xdn ${{{{ github.event.workflow_run.name }}}} | ${{{{ github.event.action }}}}"\n'
            f'on:\n  workflow_run:\n{trigger}    types: [completed]\njobs:\n' + MIN_INFO)


MIN_UPS = {
    'xup-a.yml': up('name: x-min a', '', pyjob('pass', 'test_ok')),
    'xup-b.yml': up('name: x-min b', 'x-min b run', pyjob('fail', 'test_bug')),
}
MIN_DOWNS = {
    'xdn-a.yml': min_down('x-dn a', '    workflows: ["X-MIN A"]\n'),
    'xdn-ab.yml': min_down('x-dn ab', '    workflows: ["x-min b"]\n'),
    'xdn-br.yml': min_down('x-dn br', '    workflows: ["x-min a"]\n    branches: ["FX/**"]\n'),
    'xdn-chain.yml': min_down('x-dn chain', '    workflows: ["x-dn ab"]\n    branches: [main]\n'),
}


def main():
    global FX, WF, UPS, DOWNS
    if sys.argv[1:] == ['min']:
        FX = os.path.join(ROOT, 'fixtures', 'x-min-wr')
        WF = os.path.join(FX, '.github', 'workflows')
        UPS, DOWNS = MIN_UPS, MIN_DOWNS
    os.makedirs(WF, exist_ok=True)
    for d, files in ((WF, UPS), (WF, DOWNS), (FX, CODE)):
        for n, t in files.items():
            open(os.path.join(d, n), 'w', newline='\n', encoding='utf-8').write(t)
    print('wrote', len(UPS) + len(DOWNS) + len(CODE), 'files')


if __name__ == '__main__':
    main()
