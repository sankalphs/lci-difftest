"""Generate zf fixtures: one workflow file per case.

  python findings/zf_gen.py <fixture> <case-set>    case-set: cron | on

Each file: name = stem, one tiny ubuntu job that prints DIFF::ran_<stem>=yes.
"""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

JOB = """jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran_{stem}=yes"
"""

# cron cases: stem -> YAML text of the schedule entry (after "- ")
CRON = {
    'c01': "cron: '*/15 * * * *'",
    'c02': "cron: '0-30/5 9-17 * * MON-FRI'",
    'c03': "cron: '0 0 1,15 JAN,JUL *'",
    'c04': "cron: '@daily'",
    'c05': "cron: '0 0 * * * *'",
    'c06': "cron: '60 * * * *'",
    'c07': "cron: '* 24 * * *'",
    'c08': "cron: '0 0 32 * *'",
    'c09': "cron: '*/0 * * * *'",
    'c10': "cron: ''",
    'c11': "cron: ~",
    'c13': "cron: '0 0 * * *'\n      foo: bar",
    'c14': "cron: '0 0 * * 7'",
    'c15': "cron: '1.5 * * * *'",
    'c16': "cron: '0x10 * * * *'",
    'c17': "cron: '1e1 * * * *'",
    'c18': "cron: '+5 * * * *'",
    'c19': "cron: '5-1 * * * *'",
    'c20': "cron: '*/60 * * * *'",
    'c21': 'cron: "0\\t*\\t*\\t*\\t*"',
    'c22': "cron: ' 0 * * * *'",
    'c23': "cron: '0 * * * * '",
    'c24': "cron: '0 0 ? * *'",
    'c25': "cron: '0 0 L * *'",
    'c26': "cron: '0 0 * * mon-fri'",
    'c27': "cron: '0 0 * * MONDAY'",
    'c28': "cron: '5/15 * * * *'",
    'c29': "cron: '0 0 * JAN-DEC/2 *'",
    'c30': "cron: '0 0 0 * *'",
    'c31': "cron: '0 0 * 0 *'",
    'c32': "cron: '0 0 * * *'\n      timezone: Asia/Kolkata",
    'c33': "cron: '0 0 * * *'\n      timezone: Bogus/Zone",
    'c34': "cron: '00 * * * *'",
    'c35': "cron: '0 0 * * FRI-MON'",
    'c36': "cron: ',0 * * * *'",
    'c37': "cron: 5",
    'c41': "cron: '0 0 * * 1-5/0'",
    'c42': "cron: '*/1-5 * * * *'",
    'c44': "cron: '0,30 * * * *'",
    'c45': "cron: '0 0 31 2 *'",
    'c46': "cron: '-0 * * * *'",
    'c47': "cron: '0 0 * * 0-7'",
    'c48': "cron: '0007 * * * *'",
    'c49': "cron: '0 0 1-31/0 * *'",
    'c50': "cron: '0 0 * * SUN#2'",
    'c51': "cron: '0 0 * * 5L'",
    'c52': "cron: '0 0 15W * *'",
    'c53': "cron: '*/15 * * * * *'",
    'c54': "cron: '0 0 * * Mon'",
    'c55': "cron: '0 0 * jan *'",
    'c56': "cron: '0 0 * * 1,MON-WED'",
    'c57': "cron: '0 0 * * *'\n      timezone: UTC",
    'c58': "cron: '0 0 * * *'\n      timezone: '+05:30'",
    'c59': "cron: '0  0 * * *'",
    'c60': "cron: '0 0 * * 0x1'",
    'c61': "cron: ' '",
    'c62': "cron: '0 0 * * *'\n      timezone: america/new_york",
    'c63': "cron: '1-2-3 * * * *'",
    'c64': "cron: '0/0 * * * *'",
    'c65': "cron: '*/5/2 * * * *'",
    'c66': "cron: '0 0 * * 6-0'",
    'c67': "cron: '0 0 L-1 * *'",
    'c68': "cron: '0 0 * * *'\n      timezone: Etc/GMT+5",
}

# extra cron cases with a whole on: block
CRON_ON = {
    'c12': "on:\n  push:\n  schedule:\n    - cron: '0 0 * * *'\n    - cron: '30 12 * * 1'\n",
    'c38': "on:\n  push:\n  schedule: []\n",
    'c39': "on:\n  push:\n  schedule:\n    cron: '0 0 * * *'\n",
    'c40': "on: [push, schedule]\n",
    'c43': "on:\n  push:\n  schedule:\n",
    'c69': "on:\n  push:\n  schedule:\n    - cron: '0 0 * * *'\n    - cron: '0 0 * * *'\n",
    'c70': "on:\n  push:\n  schedule:\n    - {}\n",
    'c71': "on:\n  push:\n  schedule:\n    - cron: '${{ 1 }} * * * *'\n",
}

ON = {
    'e01': "on: bogus_event\n",
    'e02': "on: Push\n",
    'e03': "on: [push, bogus_event]\n",
    'e04': "on: [push, Pull_Request]\n",
    'e05': "on:\n  push:\n    types: [created]\n",
    'e06': "on:\n  push:\n  create:\n    types: [created]\n",
    'e07': "on:\n  push:\n  pull_request:\n    types: [opened, bogus]\n",
    'e08': "on:\n  push:\n    tags: ['v*']\n    tags-ignore: ['x*']\n",
    'e09': "on:\n  push:\n    paths: ['**']\n    paths-ignore: ['docs/**']\n",
    'e10': "on:\n",
    'e11': "on: {}\n",
    'e12': "on: []\n",
    'e13': "on:\n  push: ~\n",
    'e14': "on:\n  push:\n    branches: ''\n",
    'e15': "on:\n  push:\n  workflow_call:\n    inputs:\n      x:\n        type: strng\n",
    'e16': "on:\n  push:\n  workflow_call:\n    inputs:\n      x:\n        description: d\n",
    'e17': "on:\n  push:\n  workflow_call:\n    inputs:\n      x:\n        type: number\n        default: abc\n",
    'e18': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      'my input':\n        type: string\n",
    'e19': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      a.b:\n        type: string\n",
    'e20': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      1abc:\n        type: string\n",
    'e21': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      -x:\n        type: string\n",
    'e22': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      über:\n        type: string\n",
    'e23': "on:\n  push:\n  workflow_run:\n    types: [completed]\n",
    'e24': "on:\n  push:\n    branches: []\n",
    'e25': "on:\n  push:\n    unknownkey: x\n",
    'e26': "on:\n  push: [main]\n",
    'e27': "on:\n  push: main\n",
    'e28': "on: [push, push]\n",
    'e29': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      x:\n        type: choice\n",
    'e30': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      x:\n        type: choice\n        options: [a, b]\n        default: c\n",
    'e31': "on:\n  push:\n  check_run:\n    branches: [main]\n",
    'e32': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      x:\n        required: maybe\n",
    'e33': "on:\n  push:\n  workflow_call:\n    outputs:\n      o:\n        description: d\n",
    'e34': "on:\n  push:\n  workflow_call:\n    secrets:\n      s:\n        required: maybe\n",
    'e35': "on:\n  push:\n    paths: ['']\n",
    'e36': "on:\n  push:\n    branches: [~]\n",
    'e37': "on: 'push, pull_request'\n",
    'e38': "on:\n  push:\n    branches:\n      - a: b\n",
    'e39': "on:\n  push:\n  workflow_dispatch:\n    inputs: []\n",
    'e40': "on:\n  push:\n  workflow_call:\n    inputs:\n      x:\n        type: boolean\n        default: abc\n",
    'e41': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      x:\n        type: number\n        default: abc\n",
    'e42': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      x:\n        type: choice\n        options: []\n",
    'e43': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      x_-Y9:\n        type: string\n",
    'e44': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      _x:\n        type: string\n",
    'e45': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      x:\n        type: environment\n        default: 5\n",
    'e46': "on:\n  push:\n  workflow_call:\n    inputs:\n      a.b:\n        type: string\n",
    'e47': "on:\n  push:\n  workflow_call:\n    inputs:\n      x:\n        type: choice\n        options: [a]\n",
    'e48': "on:\n  push:\n  workflow_call:\n    inputs:\n      x:\n        type: string\n        default: ${{ github.ref }}\n",
    'e49': "on:\n  push:\n  workflow_call:\n    inputs:\n      x:\n        type: string\n        default: ${{ env.X }}\n",
    'e50': "on:\n  push:\n  pull_request:\n    types: Opened\n",
    'e51': "on:\n  push:\n  pull_request:\n    types: []\n",
    'e52': "on:\n  push:\n  workflow_run:\n    workflows: [a]\n    branches: [main]\n    branches-ignore: [x]\n",
    'e53': "on:\n  push:\n  pull_request:\n    tags: ['v*']\n",
    'e54': "on:\n  push:\n  release:\n    branches: [main]\n",
    'e55': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      x:\n        type: string\n        bogus: 1\n",
    'e56': "on:\n  push:\n  workflow_dispatch: []\n",
    'e57': "on:\n  push:\n  workflow_call: ~\n  workflow_dispatch: ~\n",
    'e58': "on:\n  push:\n  page_build:\n    types: [x]\n",
    'e59': "on:\n  push:\n  merge_group:\n    branches: [main]\n",
    'e60': "on:\n  push:\n  deployment_status:\n    types: [created]\n",
    'e61': "on:\n  push:\n  issues:\n    types: [opened, Opened]\n",
    'e62': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      X:\n        type: string\n      x:\n        type: string\n",
    'e63': "on:\n  push:\n  workflow_call:\n    inputs:\n      x:\n        type: string\n        required: maybe\n",
    'e64': "on:\n  ? push\n",
    'e65': "on:\n  push:\n    branches: main, dev\n",
    'e66': "on:\n  - push\n  - workflow_dispatch:\n",
    'e67': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      x:\n        type: string\n        default: [a]\n",
    'e68': "on:\n  push:\n  workflow_call:\n    outputs:\n      o:\n        value: ${{ jobs.j.outputs.x }}\n    inputs:\n      x:\n        type: number\n        default: '5'\n",
}


MIN_JOB = """jobs:
  ok:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - run: echo "DIFF::ran_{stem}=yes"
        shell: bash
  red:
    runs-on: ubuntu-latest
    steps:
      - run: exit 3
"""

MIN = {
    'zf-min-cronspace': {'m1': "on:\n  push:\n  schedule:\n    - cron: ' 0 * * * *'\n"},
    'zf-min-cronq': {'m1': "on:\n  push:\n  schedule:\n    - cron: '0 0 ? * *'\n"},
    'zf-min-cronstep60': {'m1': "on:\n  push:\n  schedule:\n    - cron: '*/60 * * * *'\n"},
    'zf-min-schedkey': {'m1': "on:\n  push:\n  schedule:\n    - cron: '0 0 * * *'\n      foo: bar\n"},
    'zf-min-cronnum': {'n1': "on:\n  push:\n  schedule:\n    - cron: '1e1 * * * *'\n",
                       'n2': "on:\n  push:\n  schedule:\n    - cron: '0x10 * * * *'\n",
                       'n3': "on:\n  push:\n  schedule:\n    - cron: '0 0 * * *'\n"},
    'zf-min-tz': {'t1': "on:\n  push:\n  schedule:\n    - cron: '0 0 * * *'\n      timezone: Bogus/Zone\n",
                  't2': "on:\n  push:\n  schedule:\n    - cron: '0 0 * * *'\n      timezone: america/new_york\n",
                  't3': "on:\n  push:\n  schedule:\n    - cron: '0 0 * * *'\n      timezone: Asia/Kolkata\n"},
    'zf-min-schedempty': {'s1': "on:\n  push:\n  schedule: []\n"},
    'zf-min-pushshape': {'p1': "on:\n  push: [main]\n", 'p2': "on:\n  push: main\n",
                         'p3': "on:\n  push:\n  workflow_dispatch: []\n"},
    'zf-min-branchesempty': {'b1': "on:\n  push:\n    branches: []\n"},
    'zf-min-eventcase': {'v1': "on: [push, Pull_Request]\n"},
    'zf-min-types': {'y1': "on:\n  push:\n  pull_request:\n    types: [opened, bogus]\n"},
    'zf-min-pushkey': {'k1': "on:\n  push:\n    unknownkey: x\n"},
    'zf-min-inputdef': {'d1': "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      n:\n        type: number\n        default: abc\n"},
}


def gen_min():
    for fx, files in MIN.items():
        d = os.path.join(ROOT, 'fixtures', fx)
        wd = os.path.join(d, '.github', 'workflows')
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(wd)
        for k, on in files.items():
            with open(os.path.join(wd, k + '.yml'), 'w', encoding='utf-8', newline='\n') as f:
                f.write(f"name: {k}\n" + on + MIN_JOB.format(stem=k))
        with open(os.path.join(d, 'README.md'), 'w', newline='\n') as f:
            f.write(f"zf minimal fixture {fx}.\n")


def main():
    if sys.argv[1] == 'min':
        return gen_min()
    fx, which = sys.argv[1], sys.argv[2]
    d = os.path.join(ROOT, 'fixtures', fx)
    wd = os.path.join(d, '.github', 'workflows')
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(wd)
    only = set(sys.argv[3].split(',')) if len(sys.argv) > 3 else None
    cases = {}
    if which == 'cron':
        for k, v in CRON.items():
            cases[k] = "on:\n  push:\n  schedule:\n    - " + v + "\n"
        cases.update(CRON_ON)
    else:
        cases.update(ON)
    for k, on in sorted(cases.items()):
        if only and k not in only:
            continue
        with open(os.path.join(wd, k + '.yml'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(f"name: {k}\n" + on + JOB.format(stem=k))
    with open(os.path.join(d, 'README.md'), 'w', newline='\n') as f:
        f.write(f"zf fixture {fx}: one workflow per case.\n")


if __name__ == '__main__':
    main()
