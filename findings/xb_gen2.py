"""Wave 2 fixtures for xb."""
import os, subprocess, sys

ROOT = 'D:/Coding/lci-difftest/fixtures'
R = 'sankalphs/lci-difftest/.github/workflows/'
PLAIN = '''  plain:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::plain=ok"
'''


def fx(name, files):
    for p, c in files.items():
        f = os.path.join(ROOT, name, p)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, 'w', newline='\n') as h:
            h.write(c)


LCI = {'.lci.yml': 'remote_actions: true\n'}

# moved ref: same workflow as xb-refs, published after xb-host moved c1 -> c3
subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'xb_gen.py'), 'moved'], check=True)

fx('xb-min-refheads', dict(LCI, **{'.github/workflows/main.yml': f'''name: xb-min-refheads
on: push
jobs:
  rh:
    uses: {R}xb-flat.yml@refs/heads/xb-same
    with:
      os: ubuntu-latest
      tag: rh
{PLAIN}'''}))

fx('xb-min-tojson-missing', {'.github/workflows/main.yml': '''name: xb-min-tojson-missing
on: push
jobs:
  t:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo 'DIFF::gh_nosuch=${{ toJSON(github.nosuch) }}'
          echo 'DIFF::gh_jwsha=${{ toJSON(github.job_workflow_sha) }}'
          echo 'DIFF::gh_nosuch_null=${{ github.nosuch == null }}'
          echo "DIFF::gh_nosuch_fmt=[${{ format('{0}', github.nosuch) }}]"
          echo 'DIFF::runner_nosuch=${{ toJSON(runner.nosuch) }}'
          echo 'DIFF::job_nosuch=${{ toJSON(job.nosuch) }}'
          echo 'DIFF::strategy_nosuch=${{ toJSON(strategy.nosuch) }}'
          echo 'DIFF::event_nosuch=${{ toJSON(github.event.nosuch) }}'
          echo 'DIFF::gh_nosuch_obj=${{ toJSON(github.nosuch.deeper) }}'
'''})

PERM_CALLED = '''name: xb-perm
on: workflow_call
jobs:
  wu:
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - run: echo "DIFF::perm_called=ran"
  ww:
    runs-on: windows-latest
    permissions:
      contents: write
    steps:
      - run: echo "DIFF::perm_called=ran"
'''
fx('xb-min-perm', {'.github/workflows/xb-perm.yml': PERM_CALLED, '.github/workflows/main.yml': '''name: xb-min-perm
on: push
jobs:
  call:
    permissions:
      contents: read
    uses: ./.github/workflows/xb-perm.yml
  plain:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::plain=ok"
'''})

fx('xb-min-remote-calls', dict(LCI, **{'.github/workflows/main.yml': f'''name: xb-min-remote-calls
on: push
jobs:
  pre:
    runs-on: ubuntu-latest
    outputs:
      seven: ${{{{ steps.p.outputs.seven }}}}
    steps:
      - id: p
        run: echo "seven=7" >> "$GITHUB_OUTPUT"
  str:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    uses: {R}xb-types.yml@xb-host
    with:
      os: ${{{{ matrix.os }}}}
      tag: str_${{{{ matrix.os }}}}
      s: ${{{{ 3 }}}}
  sec:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    uses: {R}xb-types.yml@xb-host
    with:
      os: ${{{{ matrix.os }}}}
      tag: sec_${{{{ matrix.os }}}}
    secrets:
      s1: ${{{{ secrets.GITHUB_TOKEN }}}}
  badnum:
    needs: pre
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    uses: {R}xb-types.yml@xb-host
    with:
      os: ${{{{ matrix.os }}}}
      tag: badnum_${{{{ matrix.os }}}}
      n: ${{{{ needs.pre.outputs.seven }}}}
{PLAIN}'''}))
