#!/usr/bin/env python3
"""TA: generate fixtures/ta-refs (one workflow file per uses: case). Needs findings/ta_refs.json (ta_pub.py)."""
import json, os, shutil, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, 'findings', 'ta_refs.json'), encoding='utf-8'))
S, ODD = R['shas'], R['odd']
REPO = 'sankalphs/lci-difftest'


def cases():
    n = lambda ref, repo=REPO: f'{repo}/n@{ref}'
    c = {
        'c_branch': n('fx/ta-lib'), 'c_ann': n('fxtag-ta-ann'), 'c_lw': n('fxtag-ta-lw'), 'c_sha': n(S['A']),
        'v_tilde': n('fx/ta-lib2~1'), 'v_caret': n('fx/ta-lib2^'), 'v_annpeel': n('fxtag-ta-ann^{}'),
        'v_anncommit': n('fxtag-ta-ann^{commit}'), 'v_lwpeel': n('fxtag-ta-lw^{}'), 'v_head': n('HEAD'),
        'v_shatilde': n(S['B'] + '~1'), 'v_tree': n('fxtag-ta-tree'), 'v_treesha': n(S['TREE']),
        'v_slash': n('fx/ta-lib/'),
        'o_unitag': n('fxtag-ta-ü'), 'o_nfd': n(unicodedata.normalize('NFD', ODD['o_uni'])),
        'e_case': n('fx/ta-lib', 'Sankalphs/LCI-Difftest'), 'e_upsha': n(S['A'].upper()),
    }
    c.update({k: n(v) for k, v in ODD.items()})
    for k, d in [('p_ctl', 'c'), ('p_dir', 'dirtest'), ('p_space', 'sp ace'), ('p_uni', 'ünï'),
                 ('p_pct', 'pct%41'), ('p_hash', 'hash#x'), ('p_sym', 'symyml')]:
        c[k] = f'{REPO}/{d}@fx/ta-lib'
    return c


def sq(s):
    return "'" + s.replace("'", "''") + "'"


def wf(name, uses):
    return f"""name: {name}
on: push
jobs:
  {name}:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - id: a
        uses: {sq(uses)}
        with:
          tag: {name}
      - if: always()
        shell: bash
        run: echo "DIFF::{name}.outcome=${{{{ steps.a.outcome }}}}"
"""


def gen(fixture, only=None):
    d = os.path.join(ROOT, 'fixtures', fixture)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    for k, u in cases().items():
        if only and k not in only:
            continue
        with open(os.path.join(d, '.github', 'workflows', k + '.yml'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(wf(k, u))
    open(os.path.join(d, '.lci.yml'), 'w', newline='\n').write('remote_actions: true\n')
    open(os.path.join(d, 'difftest.json'), 'w', newline='\n').write('{"lci_args": ["--parallel", "1"]}\n')
    open(os.path.join(d, 'README.md'), 'w', newline='\n').write('TA: remote action ref resolution (findings/ta_gen.py)\n')


if __name__ == '__main__':
    gen(sys.argv[1], sys.argv[2:] or None)
