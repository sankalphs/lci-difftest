"""Generate fixtures/ys-min-nestpost (post order of nested local composites) and fixtures/ys-rpre2
(pre hooks of node actions inside a remote composite that is skipped, or whose inner step is skipped)."""
import os, shutil, textwrap, importlib.util

spec = importlib.util.spec_from_file_location('g2', 'D:/Coding/lci-difftest/findings/ys_gen2.py')
# reuse helpers without running the generators: exec only the top part
src = open('D:/Coding/lci-difftest/findings/ys_gen2.py').read().split('\ndef life2():')[0]
g = {}
exec(src, g)
writer, node_action, LIB, M, BASE = g['writer'], g['node_action'], g['LIB'], g['M'], g['BASE']


def comp(w, name, steps):
    body = ''.join(f'    - uses: ./.github/actions/{s}\n' if not s.startswith('ps:') else
                   f'    - uses: ./.github/actions/ps\n      with: {{tag: {s[3:]}}}\n' for s in steps)
    w(f'.github/actions/{name}/action.yml', f'name: {name}\ndescription: d\nruns:\n  using: composite\n  steps:\n' + body)


def nestpost():
    fx = 'ys-min-nestpost'
    shutil.rmtree(BASE + fx, ignore_errors=True)
    w = writer(fx)
    w('.github/lib/l.js', LIB)
    node_action(w, 'ps', pre=False)
    comp(w, 'a_out', ['ps:a1', 'a_in', 'ps:a4'])
    comp(w, 'a_in', ['ps:a2', 'ps:a3'])
    comp(w, 'b_out', ['b_in', 'ps:b3'])
    comp(w, 'b_in', ['ps:b1', 'ps:b2'])
    comp(w, 'c1', ['ps:c1', 'c2', 'ps:c6'])
    comp(w, 'c2', ['ps:c2', 'c3', 'ps:c5'])
    comp(w, 'c3', ['ps:c3', 'ps:c4'])
    w('difftest.json', '{"lci_args": ["--parallel", "1"]}\n')
    jobs = ''
    for j, top in [('a', 'a_out'), ('b', 'b_out'), ('c', 'c1')]:
        jobs += f"""
  {j}:
{M}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/{top}
"""
    w('.github/workflows/ys-min-nestpost.yml', 'name: ys-min-nestpost\non: push\njobs:' + jobs)


def rpre2():
    fx = 'ys-rpre2'
    shutil.rmtree(BASE + fx, ignore_errors=True)
    w = writer(fx)
    R = 'sankalphs/lci-difftest/.github/actions/{}@fx/ys-rpre2'
    w('.github/lib/l.js', LIB)
    node_action(w, 'full')
    w('.github/actions/rif/action.yml', f"""
    name: rif
    description: d
    inputs:
      go: {{description: g, default: 'no'}}
    runs:
      using: composite
      steps:
        - if: inputs.go == 'yes'
          uses: {R.format('full')}
          with: {{tag: x1}}
        - uses: {R.format('full')}
          with: {{tag: x2}}
    """)
    w('.github/actions/rc/action.yml', f"""
    name: rc
    description: d
    runs:
      using: composite
      steps:
        - uses: {R.format('full')}
          with: {{tag: y1}}
    """)
    w('.lci.yml', 'remote_actions: true\n')
    w('difftest.json', '{"lci_args": ["--parallel", "1"]}\n')
    w('.github/workflows/ys-rpre2.yml', f"""
name: ys-rpre2
on: push
defaults:
  run:
    shell: bash
jobs:
  innerif:
{M}
    steps:
      - uses: {R.format('rif')}
        with: {{go: 'no'}}
      - run: echo "DIFF::innerif_done=yes"
  skipcomp:
{M}
    steps:
      - id: z
        run: echo "v=1" >> "$GITHUB_OUTPUT"
      - id: s
        if: steps.z.outputs.v == '2'
        uses: {R.format('rc')}
      - run: echo "DIFF::skipcomp_outcome=${{{{ steps.s.outcome }}}}"
  failcomp:
{M}
    steps:
      - run: exit 1
      - uses: {R.format('rc')}
      - if: always()
        run: echo "DIFF::failcomp_always=ran"
""")


nestpost()
rpre2()
print('ok')
