"""VX: write the workflows of fixtures/vx-push (one-job ubuntu echo workflows, one filter each)."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BR = "    branches: ['fx/vx-*', '!fx/vx-*-base']\n"

CTL = """name: ctl
on:
  push:\n""" + BR + """jobs:
  ctl:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          MSGS: ${{ join(github.event.commits.*.message, '|') }}
          IDS: ${{ join(github.event.commits.*.id, '|') }}
          DIS: ${{ join(github.event.commits.*.distinct, '|') }}
          HM: ${{ github.event.head_commit.message }}
        run: |
          echo "DIFF::created=${{ github.event.created }}"
          echo "DIFF::forced=${{ github.event.forced }}"
          echo "DIFF::deleted=${{ github.event.deleted }}"
          echo "DIFF::before=${{ github.event.before }}"
          echo "DIFF::after=${{ github.event.after }}"
          echo "DIFF::base_ref=${{ github.event.base_ref }}"
          echo "DIFF::ref=${{ github.event.ref }}"
          echo "DIFF::msgs=$MSGS"
          echo "DIFF::ids=$IDS"
          echo "DIFF::distinct=$DIS"
          echo "DIFF::head_msg=$HM"\n"""


def wf(name, filt):
    return f"""name: {name}
on:
  push:
{filt}jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        run: echo "DIFF::ran={name}"\n"""


FILES = {
    'ctl.yml': CTL,
    'p_a.yml': wf('p_a', BR + "    paths: ['a/**']\n"),
    'p_b.yml': wf('p_b', BR + "    paths: ['b/**']\n"),
    'p_c.yml': wf('p_c', BR + "    paths: ['c/**']\n"),
    'p_d.yml': wf('p_d', BR + "    paths: ['d/**']\n"),
    'pi_a.yml': wf('pi_a', BR + "    paths-ignore: ['a/**']\n"),
    'p_wf.yml': wf('p_wf', BR + "    paths: ['.github/workflows/**']\n"),
    'ti_a.yml': wf('ti_a', "    tags-ignore: ['fxtag-vx-none']\n    paths: ['a/**']\n"),
}


def prwf(name, filt):
    return f"""name: {name}
on:
  pull_request:
{filt}jobs:
  j:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - shell: bash
        run: echo "DIFF::ran={name}"\n"""


PRB = "    branches: ['fx/vx-prt*-base']\n"
PR_FILES = {
    'pr_ctl.yml': prwf('pr_ctl', PRB),
    'pr_te.yml': prwf('pr_te', PRB + "    types: []\n"),
    'pr_tn.yml': prwf('pr_tn', PRB + "    types: ~\n"),
    'pr_ts.yml': prwf('pr_ts', PRB + "    types: synchronize\n"),
    'pr_tdup.yml': prwf('pr_tdup', PRB + "    types: [synchronize, synchronize]\n"),
    'pr_c.yml': prwf('pr_c', PRB + "    paths: ['c/**']\n"),
    'pr_a.yml': prwf('pr_a', PRB + "    paths: ['a/**']\n"),
    'pr_b.yml': prwf('pr_b', PRB + "    paths: ['b/**']\n"),
    'pr_head.yml': prwf('pr_head', "    branches: ['fx/vx-prt?']\n"),
    'pr_wf.yml': prwf('pr_wf', PRB + "    paths: ['.github/workflows/**']\n"),
    'pr_z299.yml': prwf('pr_z299', PRB + "    paths: ['z/f299.txt']\n"),
    'pr_z300.yml': prwf('pr_z300', PRB + "    paths: ['z/f300.txt']\n"),
    'pr_zz.yml': prwf('pr_zz', PRB + "    paths: ['zz/**']\n"),
}


def prt(name='vx-prt1'):
    """PR fixture for harness/pr_k.py: base/ (workflows + a b c), head/ (a + 300 z files + zz), base2/ (c)."""
    d = os.path.join(ROOT, 'fixtures', name)
    wd = os.path.join(d, 'base', '.github', 'workflows')
    os.makedirs(wd, exist_ok=True)
    for n, t in PR_FILES.items():
        open(os.path.join(wd, n), 'w', encoding='utf-8', newline='\n').write(t)
    for x in 'abc':
        os.makedirs(os.path.join(d, 'base', x), exist_ok=True)
        open(os.path.join(d, 'base', x, x + '.txt'), 'w', newline='\n').write(x + '0\n')
    h = os.path.join(d, 'head')
    os.makedirs(os.path.join(h, 'a'), exist_ok=True)
    open(os.path.join(h, 'a', 'a.txt'), 'w', newline='\n').write('a1\n')
    os.makedirs(os.path.join(h, 'z'), exist_ok=True)
    for i in range(1, 301):
        open(os.path.join(h, 'z', f'f{i:03d}.txt'), 'w', newline='\n').write(f'{i}\n')
    os.makedirs(os.path.join(h, 'zz'), exist_ok=True)
    open(os.path.join(h, 'zz', 't.txt'), 'w', newline='\n').write('t\n')
    os.makedirs(os.path.join(d, 'base2', 'c'), exist_ok=True)
    open(os.path.join(d, 'base2', 'c', 'c.txt'), 'w', newline='\n').write('c1\n')
    open(os.path.join(d, 'difftest.json'), 'w', newline='\n').write('{"lci_args": ["--parallel", "1"]}\n')


def minimal():
    """fixtures/vx-min-prtypes (pr_k.py: F1) and fixtures/vx-min-upstream (vx_tool.py upm: F2)."""
    d = os.path.join(ROOT, 'fixtures', 'vx-min-prtypes')
    wd = os.path.join(d, 'base', '.github', 'workflows')
    os.makedirs(wd, exist_ok=True)
    pb = "    branches: ['fx/vx-min-prtypes*-base']\n"
    for n, f in (('pr_ctl', pb), ('pr_te', pb + "    types: []\n"), ('pr_tn', pb + "    types: ~\n")):
        open(os.path.join(wd, n + '.yml'), 'w', encoding='utf-8', newline='\n').write(prwf(n, f))
    os.makedirs(os.path.join(d, 'base', 'a'), exist_ok=True)
    open(os.path.join(d, 'base', 'a', 'a.txt'), 'w', newline='\n').write('a0\n')
    os.makedirs(os.path.join(d, 'head', 'a'), exist_ok=True)
    open(os.path.join(d, 'head', 'a', 'a.txt'), 'w', newline='\n').write('a1\n')
    open(os.path.join(d, 'difftest.json'), 'w', newline='\n').write('{"lci_args": ["--parallel", "1"]}\n')
    d = os.path.join(ROOT, 'fixtures', 'vx-min-upstream')
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd, exist_ok=True)
    for n in ('ctl.yml', 'p_a.yml', 'p_c.yml'):
        open(os.path.join(wd, n), 'w', encoding='utf-8', newline='\n').write(FILES[n])
    for x in 'ac':
        os.makedirs(os.path.join(d, x), exist_ok=True)
        open(os.path.join(d, x, x + '.txt'), 'w', newline='\n').write(x + '0\n')


def main():
    import sys
    if sys.argv[1:2] == ['prt']:
        return prt(*sys.argv[2:3])
    if sys.argv[1:2] == ['min']:
        return minimal()
    d = os.path.join(ROOT, 'fixtures', 'vx-push')
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd, exist_ok=True)
    for n, t in FILES.items():
        open(os.path.join(wd, n), 'w', encoding='utf-8', newline='\n').write(t)
    for x in 'abcd':
        os.makedirs(os.path.join(d, x), exist_ok=True)
        open(os.path.join(d, x, x + '.txt'), 'w', newline='\n').write(x + '0\n')
    open(os.path.join(d, 'README.md'), 'w', newline='\n').write('vx push filter fixture\n')


if __name__ == '__main__':
    main()
