"""Generate fixtures/xb-* for the remote reusable workflow probes."""
import os, sys

ROOT = 'D:/Coding/lci-difftest/fixtures'
C1 = '3688cf2a3bfaa8b8fc8354855a8f17c66fbf1a50'
R = 'sankalphs/lci-difftest/.github/workflows/'

ACTION_X = '''name: xb-x
description: difftest local action, caller copy
inputs:
  tag:
    required: true
runs:
  using: composite
  steps:
    - shell: bash
      run: |
        echo "DIFF::${{ inputs.tag }}_ax=caller"
        p=$(printf '%s' "$GITHUB_ACTION_PATH" | tr '\\\\' '/' | tr 'A-Z' 'a-z')
        w=$(printf '%s' "$GITHUB_WORKSPACE" | tr '\\\\' '/' | tr 'A-Z' 'a-z')
        case "$p" in "$w"/*) echo "DIFF::${{ inputs.tag }}_ax_in_ws=yes";; *) echo "DIFF::${{ inputs.tag }}_ax_in_ws=no";; esac
'''

LEAF = '''name: xb-leaf-caller-copy
on:
  workflow_call:
    inputs:
      os: {type: string, required: true}
      tag: {type: string, required: true}
jobs:
  leaf:
    runs-on: ${{ inputs.os }}
    steps:
      - shell: bash
        run: echo "DIFF::${{ inputs.tag }}_leaf_from=caller"
'''

PLAIN = '''  plain:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::plain=ok"
'''


def fx(name, wf, extra=None, common=True):
    d = os.path.join(ROOT, name)
    files = {'.lci.yml': 'remote_actions: true\n', '.github/workflows/main.yml': wf}
    if common:
        files['who.txt'] = 'caller\n'
        files['.github/actions/x/action.yml'] = ACTION_X
        files['.github/workflows/xb-leaf.yml'] = LEAF
    files.update(extra or {})
    for p, c in files.items():
        f = os.path.join(d, p)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, 'w', newline='\n') as h:
            h.write(c)


def call_job(jid, uses, os_='ubuntu-latest', tag=None, extra=''):
    return f'''  {jid}:
    uses: {uses}
    with:
      os: {os_}
      tag: {tag or jid}
{extra}'''


def main():
    fx('xb-ctx', f'''name: xb-ctx-caller
on: push
jobs:
  br_u:
    uses: {R}xb-ctx.yml@xb-host
    permissions:
      contents: read
    with:
      os: ubuntu-latest
      tag: bru
      s: j-${{{{ github.job }}}}
      n: 3
      b: true
    secrets: inherit
  br_w:
    uses: {R}xb-ctx.yml@xb-host
    with:
      os: windows-latest
      tag: brw
      s: ${{{{ 7 }}}}
    secrets:
      s1: literal-secret-xb
  out:
    needs: [br_u, br_w]
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "DIFF::out_u=${{{{ needs.br_u.outputs.out1 }}}}"
          echo "DIFF::out_w=${{{{ needs.br_w.outputs.out1 }}}}"
          echo "DIFF::res_u=${{{{ needs.br_u.result }}}}"
{PLAIN}''', {'.github/actions/calleronly/action.yml': 'name: co\ndescription: c\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::calleronly=ran"\n'})

    jobs = ''.join([
        call_job('tg', R + 'xb-flat.yml@xb-t1'),
        call_job('fs', R + 'xb-flat.yml@' + C1, 'windows-latest'),
        call_job('bh', R + 'xb-flat.yml@xb-host'),
        call_job('same', R + 'xb-flat.yml@xb-same'),
        call_job('annot', R + 'xb-flat.yml@xb-at2', 'windows-latest'),
        f'''  mx:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    uses: {R}xb-flat.yml@xb-t1
    with:
      os: ${{{{ matrix.os }}}}
      tag: mx_${{{{ matrix.os }}}}
''',
    ])
    report = '''  report:
    needs: [tg, fs, bh, same, annot, mx]
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "DIFF::o_tg=${{ needs.tg.outputs.ver }}"
          echo "DIFF::o_fs=${{ needs.fs.outputs.ver }}"
          echo "DIFF::o_bh=${{ needs.bh.outputs.ver }}"
          echo "DIFF::o_same=${{ needs.same.outputs.ver }}"
          echo "DIFF::o_annot=${{ needs.annot.outputs.ver }}"
          echo "DIFF::o_mx=${{ needs.mx.outputs.ver }}"
'''
    refs = 'name: xb-refs\non: push\njobs:\n' + jobs + report + PLAIN
    fx('xb-refs', refs, common=False)
    if len(sys.argv) > 1 and sys.argv[1] == 'moved':
        fx('xb-refs-moved', refs.replace('name: xb-refs', 'name: xb-refs-moved'), common=False)
        return

    fx('xb-refs-full', 'name: xb-refs-full\non: push\njobs:\n'
       + call_job('rh', R + 'xb-flat.yml@refs/heads/xb-same')
       + call_job('rt', R + 'xb-flat.yml@refs/tags/xb-same', 'windows-latest') + PLAIN, common=False)

    fx('xb-gap-matrix', f'''name: xb-gap-matrix
on: push
jobs:
  mc:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    uses: {R}xb-ctx.yml@xb-host
    with:
      os: ${{{{ matrix.os }}}}
      tag: mc_${{{{ matrix.os }}}}
{PLAIN}''')

    def err(name, uses, extra='', files=None):
        fx(name, f'name: {name}\non: push\njobs:\n' + call_job('call', uses, extra=extra) + PLAIN,
           files, common=False)

    err('xb-err-short', R + 'xb-flat.yml@' + C1[:7])
    err('xb-err-noref', R + 'xb-flat.yml@xb-nosuchref')
    err('xb-err-missing', R + 'xb-nofile.yml@xb-host')
    fx('xb-err-yaml', 'name: xb-err-yaml\non: push\njobs:\n  call:\n    uses: ' + R + 'xb-bad.yml@xb-host\n' + PLAIN, common=False)
    fx('xb-err-notcall', 'name: xb-err-notcall\non: push\njobs:\n  call:\n    uses: ' + R + 'xb-noncall.yml@xb-host\n' + PLAIN, common=False)
    perm = 'name: {n}\non: push\njobs:\n  call:\n    permissions:\n      contents: read\n    uses: {u}\n' + PLAIN
    fx('xb-err-perm', perm.format(n='xb-err-perm', u=R + 'xb-perm.yml@xb-host'), common=False)
    fx('xb-err-perm-local', perm.format(n='xb-err-perm-local', u='./.github/workflows/xb-perm.yml'),
       {'.github/workflows/xb-perm.yml': 'name: xb-perm\non: workflow_call\njobs:\n  w:\n    runs-on: ubuntu-latest\n    permissions:\n      contents: write\n    steps:\n      - run: echo "DIFF::perm_called=ran"\n'},
       common=False)


main()
