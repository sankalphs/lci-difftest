#!/usr/bin/env python3
"""Wave 2 xu-* fixtures: discovery names, checkout options (run from D:\\Coding\\lci-difftest)."""
import os, shutil, sys

import json

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fixtures')


def put(fx, rel, text):
    p = os.path.join(ROOT, fx, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def jput(fx, rel, obj):
    put(fx, rel, json.dumps(obj, indent=1, ensure_ascii=False) + '\n')


MX = """    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
"""

SUB_SHA = '37c9b66cf1bf4d00c6d3552bd52d57f228afddcf'  # main of sankalphs/lci-difftest


def wf(name, job, marker):
    return f"""name: {name}
on: push
jobs:
  {job}:
""" + MX + f"""    steps:
      - run: echo "DIFF::{marker}=ran"
        shell: bash
"""


# ---- discovery: names and places ------------------------------------------------
fx = 'xu-disc-names'
shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
for rel, m in (('ok.yml', 'ok'), ('sub/insub.yml', 'insub'), ('UP.YML', 'upper_ext'), ('mixed.Yaml', 'mixed_ext'),
               ('.hidden.yml', 'hidden'), ('sp ace.yml', 'space'), ('ünï.yml', 'nonascii'),
               ('a.yml.bak', 'bak'), ('noext', 'noext')):
    put(fx, '.github/workflows/' + rel, wf('n-' + m, 'j_' + m, m))

# ---- checkout options -------------------------------------------------------------
OPTS = """name: opts
on: push
jobs:
  tree:
""" + MX + """    defaults: { run: { shell: bash } }
    steps:
      - uses: actions/checkout@v4
      - name: tree
        run: |
          echo "DIFF::link_is_link=$(test -L lnk && echo yes || echo no)"
          echo "DIFF::link_text=$(cat lnk | tr -c 'A-Za-z0-9./' '_')"
          echo "DIFF::dirlink=$(test -d dlnk && echo dir || echo notdir)"
          echo "DIFF::exec_x=$(test -x tool.sh && echo yes || echo no)"
          echo "DIFF::modes=$(git ls-files -s tool.sh lnk plain.txt | cut -c1-6 | tr '\\n' ' ')"
          echo "DIFF::symlinks_cfg=$(git config --get core.symlinks || echo unset)"
          echo "DIFF::filemode_cfg=$(git config --get core.filemode || echo unset)"
          echo "DIFF::status=$(git status --porcelain | tr '\\n' '|')"
          echo "DIFF::export_ignored=$(test -f exp/skip.txt && echo present || echo absent)"
      - name: run the tool (planted exit 3)
        id: tool
        continue-on-error: true
        run: ./tool.sh
      - run: echo "DIFF::tool=${{ steps.tool.outcome }}"
  sparse:
""" + MX + """    defaults: { run: { shell: bash } }
    steps:
      - uses: actions/checkout@v4
        with:
          sparse-checkout: src
      - name: sparse
        run: |
          echo "DIFF::sp_src=$(test -f src/a.txt && echo yes || echo no)"
          echo "DIFF::sp_docs=$(test -f docs/d.txt && echo yes || echo no)"
          echo "DIFF::sp_root=$(test -f plain.txt && echo yes || echo no)"
          echo "DIFF::sp_list=$(git sparse-checkout list 2>&1 | tr '\\n' '|')"
          echo "DIFF::sp_cfg=$(git config --get core.sparseCheckout || echo unset)"
          echo "DIFF::sp_status=$(git status --porcelain | wc -l | tr -d ' ')"
      - name: docs must not be there (planted fail when they are)
        run: test ! -e docs/d.txt
  sparse_nocone:
""" + MX + """    defaults: { run: { shell: bash } }
    steps:
      - uses: actions/checkout@v4
        with:
          sparse-checkout: |
            docs/d.txt
          sparse-checkout-cone-mode: false
      - name: sparse no cone
        run: |
          echo "DIFF::nc_docs=$(test -f docs/d.txt && echo yes || echo no)"
          echo "DIFF::nc_root=$(test -f plain.txt && echo yes || echo no)"
          echo "DIFF::nc_src=$(test -f src/a.txt && echo yes || echo no)"
  twice:
""" + MX + """    defaults: { run: { shell: bash } }
    steps:
      - uses: actions/checkout@v4
      - name: dirty the tree
        run: |
          echo untracked > u.txt
          echo changed >> plain.txt
          mkdir -p newdir && echo n > newdir/n.txt
      - uses: actions/checkout@v4
      - name: after second checkout (clean true)
        run: |
          echo "DIFF::c1_untracked=$(test -f u.txt && echo yes || echo no)"
          echo "DIFF::c1_newdir=$(test -d newdir && echo yes || echo no)"
          echo "DIFF::c1_plain=$(tail -1 plain.txt)"
      - name: dirty again
        run: |
          echo untracked > u.txt
          echo changed >> plain.txt
      - uses: actions/checkout@v4
        with:
          clean: false
      - name: after third checkout (clean false)
        run: |
          echo "DIFF::c2_untracked=$(test -f u.txt && echo yes || echo no)"
          echo "DIFF::c2_plain=$(tail -1 plain.txt)"
  sub:
""" + MX + """    defaults: { run: { shell: bash } }
    steps:
      - uses: actions/checkout@v4
        with:
          submodules: true
      - name: submodule
        run: |
          echo "DIFF::sub_brief=$(test -f ext/BRIEF.md && echo yes || echo no)"
          echo "DIFF::sub_head=$(git -C ext rev-parse HEAD 2>/dev/null | cut -c1-12)"
          echo "DIFF::sub_status=$(git submodule status | cut -c1-13)"
      - name: needs the submodule (planted fail when missing)
        run: test -f ext/harness/difftest.py
"""
for fx, args in (('xu-co-opts', []), ('xu-co-opts-iso', ['--isolate'])):
    shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
    put(fx, '.github/workflows/opts.yml', OPTS)
    put(fx, 'plain.txt', 'plain\n')
    put(fx, 'target.txt', 'target body\n')
    put(fx, 'tool.sh', '#!/bin/sh\necho tool\nexit 3\n')
    put(fx, 'src/a.txt', 'a\n')
    put(fx, 'docs/d.txt', 'd\n')
    put(fx, 'exp/skip.txt', 'skip\n')
    put(fx, '.gitattributes', '* text=auto eol=lf\nexp/** export-ignore\n')
    put(fx, '.gitmodules', '[submodule "ext"]\n\tpath = ext\n\turl = https://github.com/sankalphs/lci-difftest.git\n')
    c = {'exec': ['tool.sh'], 'symlinks': {'lnk': 'target.txt', 'dlnk': 'src'}}
    if args:
        c['lci_args'] = args
    jput(fx, 'difftest.json', c)
    jput(fx, 'xu.json', {'gitlinks': {'ext': SUB_SHA}})
print('wave2 ok')
