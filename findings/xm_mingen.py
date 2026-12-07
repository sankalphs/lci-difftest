#!/usr/bin/env python3
"""XM: minimal fixtures for the on.push filter findings (run with findings/xm_tool.py all <fixture>).

  python findings/xm_mingen.py     writes fixtures/xm-min-null, xm-min-pat, xm-min-bad
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xm_gen as g  # noqa: E402

lst = g.lst


def fx(name, cases, refs):
    g.write_fixture(name, cases, {'base': f'fx/{name}-base', 'refs': refs})


def main():
    # 1. null / empty filter values, types on push
    null = {'ctl': '  push:\n'}
    for k in ('branches', 'branches-ignore', 'tags', 'tags-ignore', 'paths', 'paths-ignore'):
        null['n_' + k.replace('-ignore', 'ign')] = f'  push:\n    {k}: ~\n'
    for k in ('tags', 'paths', 'paths-ignore', 'tags-ignore', 'branches-ignore'):
        null['e_' + k.replace('-ignore', 'ign')] = f'  push:\n    {k}: []\n'
    null['s_types'] = '  push:\n    types: [created]\n'
    fx('xm-min-null', null, [
        {'kind': 'branch', 'ref': 'fx/xm-min-null-b1', 'ops': [['w', 'n/x.txt', 'x\n']]},
        {'kind': 'tag', 'ref': 'xm-min-null-v1', 'ops': [['w', 'n/t.txt', 't\n']]},
    ])

    # 2. pattern semantics: \ escapes, .*, trailing /, YAML numbers
    files = ['r/b1.txt', 'n/x.txt', 'w/a.txt', '1.10', '0x10', '1e3', '010']
    pat = {'ctl': '  push:\n'}
    P = {
        'pe_w': [r'r/\w1.txt'], 'pe_x': [r'r/b\x31.txt'], 'pe_D': [r'r/\D1.txt'],
        'pe_s': [r'r/b\s1.txt'], 'pe_dlit': [r'r/b\\d.txt'],
        'pd_dstar': ['**/.*'], 'pd_root': ['.*'], 'pd_n': ['n/.*'], 'pd_zz': ['zz/.*'], 'pd_lit': ['**/.x'],
        'pd_ctl': ['n/x.*'], 'pd_mid': ['n.*'],
        'pt_dstar': ['w/**/'], 'pt_star': ['w/*/'], 'pt_dir': ['w/'], 'pt_all': ['**/'],
    }
    for k, v in P.items():
        pat[k] = '  push:\n' + lst('paths', v)
    for k, v in (('pn_num', '1.10'), ('pn_hex', '0x10'), ('pn_exp', '1e3'), ('pn_oct', '010')):
        pat[k] = f'  push:\n    paths: [{v}]\n'
    B = {'be_d': [r'fx/xm-min-pat-b\d'], 'be_w': [r'fx/xm-min-pat-\w1'], 'be_x': [r'fx/xm-min-pat-b\x31'],
         'bd_dot': ['fx/xm-min-.*'], 'bd_ctl': ['fx/xm-min-pat-b1']}
    for k, v in B.items():
        pat[k] = '  push:\n' + lst('branches', v)
    pat['te_d'] = '  push:\n' + lst('tags', [r'xm-min-pat-v\d'])
    pat['td_dot'] = '  push:\n' + lst('tags', ['xm-min-.*'])
    fx('xm-min-pat', pat, [
        {'kind': 'branch', 'ref': 'fx/xm-min-pat-b1', 'ops': [['w', f, f + '\n'] for f in files]},
        {'kind': 'tag', 'ref': 'xm-min-pat-v1', 'ops': [['w', 'n/t.txt', 't\n']]},
    ])

    # 3. patterns GitHub refuses; lists with only ! patterns
    bad = {'ctl': '  push:\n'}
    BB = {'trip': 'fx/xm-min-***', 'starplus': 'fx/xm-min-*+', 'dstarplus': 'fx/xm-min-**+', 'pp': 'fx/xm-min-bad-b++1',
          'pq': 'fx/xm-min-bad-b+?1', 'qp': 'fx/xm-min-bad-b?+1', 'starq': 'fx/xm-min-*?', 'posix': 'fx/xm-min-bad-[[:alpha:]]1',
          'dcls': r'fx/xm-min-bad-b[\d]'}
    for k, v in BB.items():
        bad['bb_' + k] = '  push:\n' + lst('branches', [v])
    bad['bp_trip'] = '  push:\n' + lst('paths', ['n/***'])
    bad['bp_starplus'] = '  push:\n' + lst('paths', ['n/x*+.txt'])
    bad['bp_posix'] = '  push:\n' + lst('paths', ['n/[[:alpha:]].txt'])
    bad['bp_bangcls'] = '  push:\n' + lst('paths', ['n/[!a].txt'])
    bad['bt_starplus'] = '  push:\n' + lst('tags', ['xm-min-*+'])
    bad['on_paths'] = '  push:\n' + lst('paths', ['!nothere/**'])
    bad['on_tags'] = '  push:\n' + lst('tags', ['!nomatch'])
    bad['on_tagsign'] = '  push:\n' + lst('tags-ignore', ['xm-min-*', '!xm-min-bad-v*'])
    fx('xm-min-bad', bad, [
        {'kind': 'branch', 'ref': 'fx/xm-min-bad-b1', 'ops': [['w', 'n/x.txt', 'x\n']]},
        {'kind': 'tag', 'ref': 'xm-min-bad-v1', 'ops': [['w', 'n/t.txt', 't\n']]},
    ])


def many():
    # 4. pushes with more than 1000 commits (ff: the base commit is on the branch first)
    cases = {'ctl': '  push:\n', 'm_paths': '  push:\n' + lst('paths', ['nothere/**']),
             'm_ign': '  push:\n' + lst('paths-ignore', ['**']), 'm_first': '  push:\n' + lst('paths', ['n/0.txt'])}
    fx('xm-min-many', cases, [
        {'kind': 'branch', 'ref': 'fx/xm-min-many-c1001', 'empty_commits': 1001, 'chain_files': True, 'ff': True},
        {'kind': 'branch', 'ref': 'fx/xm-min-many-e3000', 'empty_commits': 3000, 'ff': True},
    ])


def dstar():
    # 5. **/ without a / boundary: does GitHub's **/b1.txt match r/xb1.txt?
    files = ['r/xb1.txt', 'd/sub/main.js', 'k/a.txt']
    P = {'ds_suffix': ['**/b1.txt'], 'ds_mid': ['r/**/b1.txt'], 'ds_ctl': ['**/xb1.txt'], 'ds_sub': ['d/**/main.js'],
         'ds_ain': ['**/ain.js'], 'ds_trail': ['k/**/'], 'ds_trail2': ['zz/**/'], 'ds_pre': ['d/su**/main.js'],
         'ds_noslash': ['**b1.txt'], 'ds_dot': ['**/.txt'], 'ds_root': ['**/a.txt']}
    cases = {'ctl': '  push:\n'}
    for k, v in P.items():
        cases[k] = '  push:\n' + lst('paths', v)
    cases['dsb_suffix'] = '  push:\n' + lst('branches', ['**/b1'])
    cases['dsb_ctl'] = '  push:\n' + lst('branches', ['**/xm-min-ds-b1'])
    fx('xm-min-ds', cases, [
        {'kind': 'branch', 'ref': 'fx/xm-min-ds-b1', 'ops': [['w', f, f + '\n'] for f in files]},
    ])


if __name__ == '__main__' and sys.argv[1:] == ['many']:
    many()
    dstar()
elif __name__ == '__main__':
    main()
