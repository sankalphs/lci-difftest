#!/usr/bin/env python3
"""Write the xu-* fixtures (run from D:\\Coding\\lci-difftest)."""
import json, os, shutil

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

OK = """name: ok
on: push
jobs:
  ok:
""" + MX + """    steps:
      - run: echo "DIFF::ok=ran"
        shell: bash
"""

# ---- LFS -------------------------------------------------------------------
LFS_WF = """name: lfs
on: push
jobs:
"""
for job, extra in (('nolfs', ''), ('withlfs', '\n        with:\n          lfs: true')):
    LFS_WF += f"""  {job}:
""" + MX + f"""    steps:
      - uses: actions/checkout@v4{extra}
      - name: show
        shell: bash
        run: |
          echo "DIFF::{job}_sha=$(sha256sum data/blob.txt | cut -c1-16)"
          echo "DIFF::{job}_size=$(wc -c < data/blob.txt | tr -d ' ')"
          echo "DIFF::{job}_head=$(head -c 24 data/blob.txt | tr -c 'a-z0-9' '_')"
          echo "DIFF::{job}_plain=$(cat plain.txt)"
          echo "DIFF::{job}_status=$(git status --porcelain | wc -l | tr -d ' ')"
      - name: test reads the real content
        shell: bash
        run: grep -q '^real lfs content' data/blob.txt
"""
for fx, args in (('xu-lfs', []), ('xu-lfs-iso', ['--isolate'])):
    shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
    put(fx, '.github/workflows/lfs.yml', LFS_WF)
    put(fx, 'plain.txt', 'plain\n')
    jput(fx, 'xu.json', {'lfs': {'data/blob.txt': 'real lfs content for ' + fx + '\n'}})
    if args:
        jput(fx, 'difftest.json', {'lci_args': args})

# ---- discovery: symlinked workflow file ------------------------------------
fx = 'xu-disc-link'
shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
put(fx, '.github/workflows/ok.yml', OK)
put(fx, 'wf/linked.yml', OK.replace('name: ok', 'name: linked').replace('  ok:', '  linked:')
    .replace('DIFF::ok=ran', 'DIFF::linked=ran'))
jput(fx, 'difftest.json', {'symlinks': {'.github/workflows/link.yml': '../../wf/linked.yml',
                                        '.github/workflows/dangling.yml': 'nothere.yml'}})

# ---- discovery: workflows dir in another case ------------------------------
fx = 'xu-disc-case'
shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
put(fx, '.github/workflows/ok.yml', OK)
WRONG = OK.replace('name: ok', 'name: wrongcase').replace('  ok:', '  wrongcase:') \
          .replace('DIFF::ok=ran', 'DIFF::wrongcase=ran')
jput(fx, 'xu.json', {'extra': {'.github/Workflows/wrongcase.yml': WRONG,
                               '.GitHub/workflows/wrongcase2.yml': WRONG.replace('wrongcase', 'wrongcase2')}})

# ---- discovery: empty / comment-only / non-mapping files --------------------
fx = 'xu-disc-bad'
shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
put(fx, '.github/workflows/ok.yml', OK)
put(fx, '.github/workflows/empty.yml', '')
put(fx, '.github/workflows/blank.yml', '\n\n   \n')
put(fx, '.github/workflows/comments.yml', '# only a comment\n# another\n')
put(fx, '.github/workflows/list.yml', '- a\n- b\n')
put(fx, '.github/workflows/scalar.yml', 'hello\n')
put(fx, '.github/workflows/null.yml', '~\n')
put(fx, '.github/workflows/docstart.yml', '---\n')

# ---- discovery: 60 workflow files -------------------------------------------
fx = 'xu-disc-many'
shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
for i in range(1, 61):
    put(fx, f'.github/workflows/w{i:02d}.yml', f"""name: w{i:02d}
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::w{i:02d}=ran"
""")

# ---- names NTFS refuses (Linux compare) and case twins ----------------------
NAMES_WF = """name: names
on: push
jobs:
  names:
""" + MX + """    steps:
      - uses: actions/checkout@v4
      - name: list
        shell: bash
        run: |
          echo "DIFF::files=$(find n -type f | LC_ALL=C sort | tr '\\n' '|')"
          echo "DIFF::content=$(find n -type f | LC_ALL=C sort | xargs -d '\\n' cat | tr '\\n' '|')"
          echo "DIFF::status=$(git status --porcelain | LC_ALL=C sort | tr '\\n' '|')"
      - name: planted failure
        shell: bash
        run: test "$(find n -type f | wc -l)" -eq 99
"""
fx = 'xu-names-bad'
shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
put(fx, '.github/workflows/names.yml', NAMES_WF)
put(fx, 'n/ok.txt', 'ok\n')
jput(fx, 'xu.json', {'extra': {'n/aux.txt': 'aux\n', 'n/a:b.txt': 'colon\n', 'n/dot.': 'dot\n',
                               'n/space ': 'space\n', 'n/nul.txt': 'nul\n', 'n/q?.txt': 'q\n'}})
for fx, args in (('xu-names-case', []), ('xu-names-case-iso', ['--isolate'])):
    shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
    put(fx, '.github/workflows/names.yml', NAMES_WF)
    put(fx, 'n/ok.txt', 'ok\n')
    jput(fx, 'xu.json', {'extra': {'n/A.txt': 'upper\n', 'n/a.txt': 'lower\n',
                                   'n/D/x.txt': 'dirupper\n', 'n/d/y.txt': 'dirlower\n'}})
    if args:
        jput(fx, 'difftest.json', {'lci_args': args})

# ---- checkout misc: persist-credentials, gitattributes encodings -----------
MISC_WF = """name: misc
on: push
jobs:
  misc:
""" + MX + """    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false
      - name: attrs
        shell: bash
        run: |
          echo "DIFF::u16_sha=$(sha256sum enc/u16.txt | cut -c1-16)"
          echo "DIFF::u16_size=$(wc -c < enc/u16.txt | tr -d ' ')"
          echo "DIFF::ident=$(head -1 enc/ident.txt | tr -c 'A-Za-z0-9:$ ' '_')"
          echo "DIFF::crlf_size=$(wc -c < enc/crlf.txt | tr -d ' ')"
          echo "DIFF::status=$(git status --porcelain | wc -l | tr -d ' ')"
          echo "DIFF::extraheader=$(git config --get-all http.https://github.com/.extraheader | wc -l | tr -d ' ')"
      - name: push dry-run without persisted credentials
        id: dry
        continue-on-error: true
        shell: bash
        env:
          GIT_TERMINAL_PROMPT: '0'
          GCM_INTERACTIVE: never
          GIT_ASKPASS: ''
        run: git push --dry-run origin HEAD:refs/heads/xu-dry-never-pushed
      - shell: bash
        run: echo "DIFF::dry=${{ steps.dry.outcome }}"
"""
for fx, args in (('xu-co-misc', []), ('xu-co-misc-iso', ['--isolate'])):
    shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
    put(fx, '.github/workflows/misc.yml', MISC_WF)
    put(fx, '.gitattributes', '* text=auto eol=lf\nenc/u16.txt text working-tree-encoding=UTF-16LE-BOM eol=crlf\n'
                              'enc/ident.txt ident\nenc/crlf.txt text eol=crlf\n')
    os.makedirs(os.path.join(ROOT, fx, 'enc'), exist_ok=True)
    with open(os.path.join(ROOT, fx, 'enc', 'u16.txt'), 'wb') as f:  # work-tree form: UTF-16LE BOM, CRLF
        f.write('﻿line one\r\nline two ü\r\n'.encode('utf-16-le'))
    put(fx, 'enc/ident.txt', '$Id$\nbody\n')
    put(fx, 'enc/crlf.txt', 'a\nb\n')
    if args:
        jput(fx, 'difftest.json', {'lci_args': args})
print('ok')

# ---- minimal fixtures --------------------------------------------------------
fx = 'xu-min-wflink'
shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
put(fx, '.github/workflows/ok.yml', OK)
put(fx, 'wf/linked.yml', OK.replace('name: ok', 'name: linked').replace('  ok:', '  linked:')
    .replace('DIFF::ok=ran', 'DIFF::linked=ran'))
jput(fx, 'difftest.json', {'symlinks': {'.github/workflows/link.yml': '../../wf/linked.yml'}})

fx = 'xu-min-wfcase'
shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
put(fx, '.github/workflows/ok.yml', OK)
jput(fx, 'xu.json', {'extra': {'.github/Workflows/wrongcase.yml': WRONG}})

MIN_LFS = """name: lfs
on: push
jobs:
  nolfs:
""" + MX + """    steps:
      - uses: actions/checkout@v4
      - name: show
        shell: bash
        run: echo "DIFF::head=$(head -c 24 data/blob.txt | tr -c 'a-z0-9' '_')"
      - name: test reads the real content
        shell: bash
        run: grep -q '^real lfs content' data/blob.txt
"""
for fx, args in (('xu-min-lfs', []), ('xu-min-lfs-iso', ['--isolate'])):
    shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
    put(fx, '.github/workflows/lfs.yml', MIN_LFS)
    jput(fx, 'xu.json', {'lfs': {'data/blob.txt': 'real lfs content for ' + fx + '\n'}})
    if args:
        jput(fx, 'difftest.json', {'lci_args': args})
print('min ok')
