#!/usr/bin/env python3
"""YR: write consumer fixtures for the yr-lib remote-action library (see yr_pub.py).
Usage: python findings/yr_gen.py  -> fixtures/yr-use (several workflow files, one job per case).
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, 'findings', 'yr_refs.json')))
L = 'sankalphs/lci-difftest'
B = '@fx/yr-lib'

HEAD = 'on: push\njobs:\n'


def job(name, uses, tag=None, pre=None, extra=''):
    w = (f'  {name}:\n'
         '    strategy:\n      fail-fast: false\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
         '    runs-on: ${{ matrix.os }}\n    steps:\n')
    if pre:
        w += pre
    w += f'      - id: a\n        uses: {uses}\n'
    if tag:
        w += f'        with:\n          tag: {tag}\n'
    w += extra
    w += (f'      - if: always()\n        shell: bash\n'
          f'        run: echo "DIFF::{name}.outcome=${{{{ steps.a.outcome }}}}"\n')
    return w


CHECKOUT = '      - uses: actions/checkout@v4\n'
PLAIN = ('  plain:\n    strategy:\n      fail-fast: false\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
         '    runs-on: ${{ matrix.os }}\n    steps:\n      - run: echo "DIFF::plain=ok"\n        shell: bash\n')

WF = {
    'refs.yml': [
        job('t_branch', f'{L}/info{B}', 't_branch'),
        job('t_lt', f'{L}/info@yr-lt', 't_lt'),
        job('t_at', f'{L}/info@yr-at', 't_at'),
        job('t_at2', f'{L}/info@yr-at2', 't_at2'),
        job('t_sha', f'{L}/info@{R["A"]}', 't_sha'),
        job('t_root', f'{L}{B}'),
        job('t_dup', f'{L}/info@yr-dup', 't_dup'),
        job('t_pkgat', f'{L}/info@yr-pkg@1.0', 't_pkgat'),
        job('t_refcase', f'{L}/info@FX/YR-LIB', 't_refcase'),
        job('t_tagcase', f'{L}/info@YR-LT', 't_tagcase'),
        job('t_delsha', f'{L}/info@{R["D"]}', 't_delsha'),
        PLAIN,
    ],
    'meta.yml': [
        job('m_both', f'{L}/both{B}'),
        job('m_dockpre', f'{L}/dockpre{B}'),
        job('m_bom', f'{L}/bom{B}'),
        job('m_node', f'{L}/nodesub{B}', extra=(
            '        with:\n          who: consumer\n'
            '      - if: always()\n        shell: bash\n'
            '        run: echo "DIFF::m_node.padded=${{ steps.a.outputs.padded }}"\n'
            f'      - uses: {L}/nodeup{B}\n')),
        job('m_nested', f'{L}/nested{B}', pre=CHECKOUT),
        job('m_nestbad', f'{L}/nestbad{B}'),
        job('m_symdir', f'{L}/symdir{B}', 'm_symdir'),
        job('m_symf', f'{L}/symf{B}'),
        job('m_exp', f'{L}/exp@fx/yr-lib2'),
        job('m_lfs', f'{L}/lfs@fx/yr-lib3'),
        job('m_pathcase', f'{L}/LOWER{B}'),
        job('m_dotgit', f'{L}.git/info{B}', 'm_dotgit'),
    ],
    'paths.yml': [
        job('p_dot', f'{L}/./info{B}', 'p_dot'),
        job('p_dotdot', f'{L}/x/../info{B}', 'p_dotdot'),
        job('p_trail', f'{L}/info/{B}', 'p_trail'),
        job('p_dslash', f'{L}//info{B}', 'p_dslash'),
        job('p_empty', f'{L}/{B}'),
        job('p_bslash', f'{L}/x\\..\\info{B}', 'p_bslash'),
    ],
    'space.yml': [
        job('s_trail', f'"{L}/info{B} "', 's_trail'),
        job('s_lead', f'" {L}/info{B}"', 's_lead'),
    ],
    'noat.yml': [
        job('n_noat', f'{L}/info', 'n_noat'),
    ],
}


def split(jobs):
    """One workflow file per job (GitHub refuses a whole file for one bad uses:)."""
    out = {}
    for j in jobs:
        name = j.split(':', 1)[0].strip()
        out[name + '.yml'] = [j]
    return out


FIXTURES = {
    'yr-use': WF,
    'yr-refs': split(WF['refs.yml']),
    'yr-nest': {
        'nest.yml': [job('n_iff', f'{L}/nestiff@fx/yr-lib4'), job('n_git', f'{L}/nestgit@fx/yr-lib4'), PLAIN],
    },
    # minimal fixtures for findings
    'yr-min-dotgit': {'dotgit.yml': [job('dotgit', f'{L}.git/info{B}', 'dotgit'), PLAIN]},
    'yr-min-pkgat': {'pkgat.yml': [job('pkgat', f'{L}/info@yr-pkg@1.0', 'pkgat'), PLAIN]},
    'yr-min-pkgat2': {'pkgat.yml': [job('pkgat', f'{L}/info@yr-nope@1.0', 'pkgat'), PLAIN]},
    'yr-min-export':{'export.yml': [job('export', f'{L}/exp@fx/yr-lib2')]},
    'yr-min-lfs': {'lfs.yml': [job('lfs', f'{L}/lfs@fx/yr-lib3')]},
    'yr-min-spaces': {
        'trail.yml': [job('s_trail', f'"{L}/info{B} "', 's_trail')],
        'empty.yml': [job('p_empty', f'{L}/{B}')],
        'dslash.yml': [job('p_dslash', f'{L}//info{B}', 'p_dslash')],
    },
}


def main():
    for name, wf in FIXTURES.items():
        write(name, wf)


def write(name, WF):
    base = os.path.join(ROOT, 'fixtures', name)
    os.makedirs(os.path.join(base, '.github', 'workflows'), exist_ok=True)
    os.makedirs(os.path.join(base, 'yr-local'), exist_ok=True)
    for f, jobs in WF.items():
        name = 'name: yr-' + f[:-4] + '\n'
        open(os.path.join(base, '.github', 'workflows', f), 'w', newline='\n').write(name + HEAD + ''.join(jobs))
    open(os.path.join(base, '.lci.yml'), 'w', newline='\n').write('remote_actions: true\n')
    open(os.path.join(base, 'difftest.json'), 'w', newline='\n').write(json.dumps({'lci_args': ['--parallel', '1']}) + '\n')
    open(os.path.join(base, 'yr-local', 'action.yml'), 'w', newline='\n').write(
        'runs:\n  using: composite\n  steps:\n    - shell: bash\n      run: echo "DIFF::local=ran-from-consumer"\n')
    open(os.path.join(base, 'README.md'), 'w', newline='\n').write('yr-use: consumer of yr-lib remote actions\n')
    print('wrote', base)


if __name__ == '__main__':
    main()
