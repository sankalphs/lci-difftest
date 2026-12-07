#!/usr/bin/env python3
"""XM: generate fixtures for the on.push filter fuzz (branches, tags, paths, on: shapes).

  python findings/xm_gen.py            writes fixtures/xm-fuzz (+ xm.json) and fixtures/xm-many

Each workflow has one job (ubuntu-latest) that prints DIFF::wf.<id>=ran. The id is the file stem.
xm.json lists the measured refs; every ref gets a fresh commit (parent = base commit A) with its ops.
Run them with findings/xm_tool.py.
"""
import json, os, shutil, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

JOB = '''jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::wf.{id}=ran"
'''


def q(s):
    return json.dumps(s, ensure_ascii=False)


def lst(key, items):
    return f'    {key}: [{", ".join(q(i) for i in items)}]\n'


# id -> the text under `on:\n  push:\n` (filter lines), or ('raw', full on: block)
CASES = {}


def push(id_, body):
    CASES[id_] = '  push:\n' + body


def raw(id_, on_block):
    CASES[id_] = on_block


# ---- control and calibration
raw('ctl', '  push:\n')
push('cal_docs', lst('paths', ['Docs/**']))             # zl: match on fx/xm-p
push('cal_nothere', lst('paths', ['nothere/**']))       # zl: no match
push('cal_bangcls', lst('paths', ['chars/[!ab].txt']))  # zl: GitHub refuses (#171)

# ---- branches
B = {
    'b_star': ['fx/xm-*'], 'b_dstar': ['fx/xm-**'], 'b_upper': ['FX/XM-*'], 'b_lcase': ['fx/xm-case'],
    'b_refs': ['refs/heads/fx/xm-b1'], 'b_lslash': ['/fx/xm-b1'], 'b_tslash': ['fx/xm-a/'],
    'b_dotslash': ['./fx/xm-b1'], 'b_lspace': [' fx/xm-b1'], 'b_tspace': ['fx/xm-b1 '],
    'b_emoplus': ['fx/xm-😀+'], 'b_emoq': ['fx/xm-😀?x'], 'b_emolit': ['fx/xm-😀😀'],
    'b_starplus': ['fx/xm-*+'], 'b_starq': ['fx/xm-*?'], 'b_dstarplus': ['fx/xm-**+'],
    'b_pp': ['fx/xm-b++1'], 'b_pq': ['fx/xm-b+?1'], 'b_qp': ['fx/xm-b?+1'], 'b_qq': ['fx/xm-b1??'],
    'b_posix': ['fx/xm-[[:alpha:]]1'], 'b_dcls': [r'fx/xm-b[\d]'], 'b_paren': ['fx/xm-(b)1'],
    'b_pipe': ['fx/xm-zzz|fx/xm-b1'], 'b_brace': ['fx/xm-b{1,2}1'], 'b_dot': ['fx/xm-.1'],
    'b_escd': [r'fx/xm-b\d'], 'b_escx': [r'fx/xm-b\x31'], 'b_escw': [r'fx/xm-\w1'],
    'b_dollar': ['fx/xm-b1$'], 'b_caret': ['^fx/xm-b1'],
    'b_negfirst': ['!fx/xm-b1', 'fx/xm-*'], 'b_negdbl': ['fx/xm-*', '!!fx/xm-b1'],
    'b_negsp': ['fx/xm-*', '! fx/xm-b1'], 'b_neglast': ['fx/xm-*', '!fx/xm-b1', 'fx/xm-b*'],
    'b_spesc': [r'fx/xm-a\+b.c@d#e'], 'b_spraw': ['fx/xm-a+b.c@d#e'],
    'b_slstar': ['fx/xm-a/*'], 'b_fxstar': ['fx/*'], 'b_uni': ['fx/xm-é'],
    'b_uninfd': [unicodedata.normalize('NFD', 'fx/xm-é')], 'b_dstaradj': ['fx/**b1'], 'b_trip': ['fx/***'],
    'b_qfirst': ['?fx/xm-b1'], 'b_plfirst': ['+fx/xm-b1'],
}
for k, v in B.items():
    push(k, lst('branches', v))
push('b_ignb', lst('branches-ignore', ['fx/xm-b*']))
push('b_scalar', '    branches: fx/xm-*\n')
push('b_null', '    branches: ~\n')
push('b_int', '    branches: [1, "fx/**"]\n')
push('b_bool', '    branches: [true, "fx/**"]\n')
push('b_folded', '    branches:\n      - >\n        fx/xm-b1\n')
push('b_nested', '    branches: [["fx/**"]]\n')
push('b_ignnull', '    branches-ignore: ~\n')
push('b_cls', lst('branches', ['fx/xm-[a-c]1']))
push('b_bangcls', lst('branches', ['fx/xm-[!a]1']))
push('b_caretcls', lst('branches', ['fx/xm-[^a]1']))
push('b_tslash2', lst('branches', ['fx/xm-b1/']))
push('bb_both', lst('branches', ['fx/**']) + lst('branches-ignore', ['nomatch']))
push('tt_both', lst('tags', ['xm-*']) + lst('tags-ignore', ['nomatch']))
push('pp_both', lst('paths', ['**']) + lst('paths-ignore', ['nothere/**']))
push('s_types', '    types: [created]\n')
push('s_typesbr', '    types: [created]\n' + lst('branches', ['nomatch']))
push('t_lslash', lst('tags', ['/xm-V9']))
push('t_onlyneg', lst('tags', ['!nomatch']))
push('t_ignonlyneg', lst('tags-ignore', ['!nomatch']))
push('p_onlyneg', lst('paths', ['!nothere/**']))
push('pi_onlyneg', lst('paths-ignore', ['!Docs/**']))
push('p_plain', lst('paths', ['n/**']))

# ---- tags (tag pushes: xm-v1.2.3 annotated, xm-rel/v2, xm-V9, xm-é)
T = {
    't_star': ['xm-*'], 't_dstar': ['xm-**'], 't_semver': ['xm-v[0-9]+.[0-9]+.[0-9]+'], 't_lower': ['xm-v*'],
    't_upper': ['XM-*'], 't_refs': ['refs/tags/xm-v1.2.3'], 't_neg': ['xm-*', '!xm-v*'],
    't_negfirst': ['!xm-v1.2.3', 'xm-*'], 't_slash': ['xm-rel/*'], 't_uni': ['xm-é'], 't_escd': [r'xm-v\d.*'],
    't_starplus': ['xm-*+'], 't_paren': ['xm-(v)1.2.3'], 't_dot': ['xm-v1.2.3', 'xm-V.'],
}
for k, v in T.items():
    push(k, lst('tags', v))
push('t_ign', lst('tags-ignore', ['xm-v*']))
push('t_ignneg', lst('tags-ignore', ['xm-*', '!xm-v*']))
push('t_brtags', lst('branches', ['nomatch']) + lst('tags', ['xm-*']))
push('t_brigntags', lst('branches-ignore', ['**']) + lst('tags', ['xm-*']))
push('t_bronly', lst('branches', ['**']))
push('t_brignonly', lst('branches-ignore', ['nomatch']))
push('t_paths', lst('paths', ['nothere/**']))
push('t_tagspaths', lst('tags', ['xm-*']) + lst('paths', ['nothere/**']))
push('t_null', '    tags: ~\n')
push('t_empty', '    tags: []\n')
push('t_bothign', lst('branches-ignore', ['**']) + lst('tags-ignore', ['nomatch']))
push('t_brpaths', lst('branches', ['fx/**']) + lst('paths', ['Docs/**']))
push('t_ignnull', '    tags-ignore: ~\n')

# ---- on: shapes
raw('s_list', None)
raw('s_null', '  push:\n')
raw('s_empty', '  push: {}\n')
raw('s_pushpr', None)
raw('s_alltags', '  push:\n' + lst('branches', ['**']) + lst('tags', ['**']))
raw('s_prfilter', '  push:\n' + lst('branches', ['**']) + '  pull_request:\n' + lst('branches', ['nomatch']))

# ---- paths (fx/xm-p changes the files below; other branch refs change only n/<ref>.txt)
P = {
    'p_lc': ['docs/**'], 'p_lslash': ['/Docs/**'], 'p_dotfiles': ['**/.*'], 'p_parenlit': ['p/x(1).txt'],
    'p_parengrp': ['q/x(1).txt'], 'p_escd': [r'r/b\d.txt'], 'p_escw': [r'r/\w1.txt'], 'p_escx': [r'r/b\x31.txt'],
    'p_pipe': ['zzz|r/b1.txt'], 'p_brace': ['r/b{1}1.txt'], 'p_dollar': ['r/b1.txt$'], 'p_posix': ['r/[[:alpha:]]1.txt'],
    'p_adstarb': ['s/a**/b.txt'], 'p_dsds': ['u/**/**/f.txt'], 'p_trip': ['v/***'], 'p_dstarslash': ['w/**/'],
    'p_rootdstar': ['/**'], 'p_lspace': [' Docs/Readme.md'], 'p_starplus': ['x/a*+.txt'],
    'p_negfirst': ['!Docs/Readme.md', 'Docs/**'], 'p_negdbl': ['Docs/**', '!!Docs/Readme.md'],
    'p_emoplus': ['e/😀+.txt'], 'p_emoq': ['e/😀?x.txt'], 'p_dotdir': ['.hidden/**'], 'p_dotslash': ['./Docs/**'],
    'p_spaces': ['a b/c d.txt'], 'p_uni': ['ünï/é.txt'],
}
for k, v in P.items():
    push(k, lst('paths', v))
push('p_num', '    paths: [1.10]\n')
push('p_hex', '    paths: [0x10]\n')
push('p_bool', '    paths: [true]\n')
push('p_exp', '    paths: [1e3]\n')
push('p_oct', '    paths: [010]\n')
push('p_folded', '    paths:\n      - >\n        Docs/Readme.md\n')
push('p_nested', '    paths: [["Docs/**"]]\n')
push('p_null', '    paths: ~\n')
push('p_ignnull', '    paths-ignore: ~\n')
push('pi_negfirst', lst('paths-ignore', ['!Docs/**', '**']))

P_FILES = ['Docs/Readme.md', '.hidden/x.txt', 'src/.env', 'a b/c d.txt', 'ünï/é.txt', 'src/x+y.txt',
           'p/x(1).txt', 'q/x1.txt', 'r/b1.txt', 's/ab.txt', 'u/f.txt', 'v/a/b.txt', 'w/a.txt', 'x/aa.txt',
           'e/😀😀.txt', 'e/x.txt', '1.10', '0x10', 'true', '1e3', '010']

BRANCHES = ['fx/xm-b1', 'fx/xm-a/b', 'fx/xm-Case', 'fx/xm-é', 'fx/xm-😀😀', 'fx/xm-x', 'fx/xm-a+b.c@d#e', 'fx/xm-p']
TAGS = [('xm-v1.2.3', True), ('xm-rel/v2', False), ('xm-V9', False), ('xm-é', False)]


def wf_text(id_, on):
    if id_ == 'ctl':
        on_txt = 'on: push\n'
    elif id_ == 's_list':
        on_txt = 'on: [push]\n'
    elif id_ == 's_pushpr':
        on_txt = 'on: [push, pull_request]\n'
    else:
        on_txt = 'on:\n' + on
    return f'name: {id_}\n' + on_txt + JOB.format(id=id_)


def write_fixture(name, cases, spec):
    d = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    for id_, on in cases.items():
        with open(os.path.join(d, '.github', 'workflows', id_ + '.yml'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(wf_text(id_, on))
    with open(os.path.join(d, 'README.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# {name}\n\nXM on.push filter fuzz. Generated by findings/xm_gen.py.\n')
    with open(os.path.join(d, 'xm.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(spec, f, ensure_ascii=False, indent=1)
    print(name, len(cases), 'workflows')


def main():
    refs = []
    for i, b in enumerate(BRANCHES):
        ops = [['w', f'n/{i}.txt', b + '\n']]
        if b == 'fx/xm-p':
            ops += [['w', p, p + '\n'] for p in P_FILES]
        refs.append({'kind': 'branch', 'ref': b, 'ops': ops})
    refs.append({'kind': 'branch', 'ref': 'fx/xm-e1', 'empty_commits': 1})
    refs.append({'kind': 'branch', 'ref': 'fx/xm-ff', 'ff': True, 'ops': [['w', 'n/ff.txt', 'ff\n'], ['w', 'Docs/Readme.md', 'd\n']]})
    refs.append({'kind': 'branch', 'ref': 'fx/xm-ffe', 'ff': True, 'empty_commits': 1})
    for i, (t, ann) in enumerate(TAGS):
        refs.append({'kind': 'tag', 'ref': t, 'annotated': ann, 'ops': [['w', f'n/t{i}.txt', t + '\n']]})
    write_fixture('xm-fuzz', CASES, {'base': 'fx/xm-base', 'refs': refs})
    many = {
        'ctl': '  push:\n',
        'm_paths': '  push:\n' + lst('paths', ['nothere/**']),
        'm_ign': '  push:\n' + lst('paths-ignore', ['**']),
    }
    mrefs = []
    for n in (1000, 1001):
        mrefs.append({'kind': 'branch', 'ref': f'fx/xm-mn{n}', 'empty_commits': n})            # new branch
        mrefs.append({'kind': 'branch', 'ref': f'fx/xm-mf{n}', 'empty_commits': n, 'ff': True})  # base pushed first
    write_fixture('xm-many', many, {'base': 'fx/xm-mbase', 'refs': mrefs})


if __name__ == '__main__':
    main()
