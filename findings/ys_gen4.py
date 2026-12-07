"""Generate fixtures/ys-min-prepost (finding 2 repro, copy of ys-rpre2 with its own refs) and
fixtures/ys-min-deeppost3 (finding 1 at depth 3: which composite scope does GitHub use?)."""
import os, shutil

BASE = 'D:/Coding/lci-difftest/fixtures/'

# ys-min-prepost: copy ys-rpre2 and rewrite the refs and names
src, dst = BASE + 'ys-rpre2', BASE + 'ys-min-prepost'
shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(src, dst)
os.rename(dst + '/.github/workflows/ys-rpre2.yml', dst + '/.github/workflows/ys-min-prepost.yml')
for root, _, files in os.walk(dst):
    for f in files:
        p = os.path.join(root, f)
        t = open(p, encoding='utf-8').read()
        n = t.replace('fx/ys-rpre2', 'fx/ys-min-prepost').replace('name: ys-rpre2', 'name: ys-min-prepost')
        if n != t:
            open(p, 'w', encoding='utf-8', newline='\n').write(n)

# ys-min-deeppost3: top -> mid -> inner -> node actions
src, dst = BASE + 'ys-min-deeppost', BASE + 'ys-min-deeppost3'
shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(src, dst)
os.remove(dst + '/.github/workflows/ys-min-deeppost.yml')
shutil.rmtree(dst + '/.github/actions/outer')


def w(rel, text):
    p = os.path.join(dst, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', newline='\n').write(text)


w('.github/actions/top/action.yml', """name: top
description: d
inputs:
  pre: {description: p, default: TOP}
  flag: {description: f, default: 'yes'}
runs:
  using: composite
  steps:
    - uses: ./.github/actions/mid
      with: {pre: MID, flag: 'no'}
""")
w('.github/actions/mid/action.yml', """name: mid
description: d
inputs:
  pre: {description: p, required: true}
  flag: {description: f, default: 'no'}
runs:
  using: composite
  steps:
    - uses: ./.github/actions/inner
      with: {pre: deep, flag: '${{ inputs.flag }}'}
""")
w('.github/workflows/ys-min-deeppost3.yml', """name: ys-min-deeppost3
on: push
jobs:
  depth3:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/top
        continue-on-error: true
""")
print('ok')
