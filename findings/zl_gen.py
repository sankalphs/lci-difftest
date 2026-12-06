#!/usr/bin/env python3
"""Generate the zl-* fixtures (path filters on real pushes). Run from D:\\Coding\\lci-difftest."""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NFC = 'caf\u00e9.txt'
NFD = 'cafe\u0301.txt'
SKIP = 'base [skip ci]'


def wf(name, on_push, branches_only=None):
    body = {'push': on_push}
    lines = [f'name: {name}', 'on:', '  push:']
    for k, v in on_push.items():
        lines.append(f'    {k}: {json.dumps(v, ensure_ascii=False)}')
    if not on_push:
        lines[-1] = '  push:'
    lines += ['jobs:', '  j:', '    strategy:', '      fail-fast: false', '      matrix:',
              '        os: [ubuntu-latest, windows-latest]', '    runs-on: ${{ matrix.os }}', '    steps:',
              f'      - run: echo "DIFF::wf_{name}=ran"', '        shell: bash', '']
    return '\n'.join(lines)


def ctl(extra=None):
    on = '  push:\n' + ''.join(f'    {k}: {json.dumps(v)}\n' for k, v in (extra or {}).items())
    return ('name: ctl\non:\n' + on +
            'jobs:\n  ok:\n    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
            '    runs-on: ${{ matrix.os }}\n    steps:\n      - run: echo "DIFF::ctl_ok=ran"\n        shell: bash\n'
            '  red:\n    strategy:\n      fail-fast: false\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
            '    runs-on: ${{ matrix.os }}\n    steps:\n      - run: exit 3\n        shell: bash\n')


def fixture(name, workflows, spec, extra_on=None):
    d = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    for n, on in workflows.items():
        on = dict(extra_on or {}, **on)
        with open(os.path.join(d, '.github', 'workflows', n + '.yml'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(wf(n, on))
    with open(os.path.join(d, '.github', 'workflows', 'ctl.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(ctl(extra_on))
    with open(os.path.join(d, 'README.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# {name}\n\nPath filter fixture. Commit graph: zl.json (harness/zl_pub.py).\n')
    json.dump(spec, open(os.path.join(d, 'zl.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def ff(ops_after, ops_base=(), extra=()):
    """A (fixture files) on fx/<name> first, then B.. pushed: a fast-forward with before = A."""
    commits = [{'id': 'A', 'parents': [], 'src': True, 'msg': SKIP, 'ops': list(ops_base)}]
    prev = 'A'
    for i, ops in enumerate(ops_after):
        cid = f'B{i + 1}'
        commits.append({'id': cid, 'parents': [prev], 'msg': f'change {i + 1}', 'ops': ops})
        prev = cid
    commits += list(extra)
    return {'commits': commits, 'pre': [['A', '{b}']], 'tip': prev, 'before': 'A'}


def P(*p):
    return {'paths': list(p)}


def PI(*p):
    return {'paths-ignore': list(p)}


def main():
    # 1. glob semantics: only nested files change (no root file).
    glob_files = ['docs/guide/intro.md', 'src/app/main.js', 'my dir/file one.txt', 'unicode/\u00e9.txt',
                  'nfc/' + NFC, 'nfd/' + NFD, 'case/Upper.TXT', 'brace/a.txt', 'q/b.txt', 'chars/c.txt',
                  'esc/a.txt', 'plus/aaa.txt', 'dir/sub/file.txt']
    g = {
        'g_star': P('*'), 'g_dstar': P('**'), 'g_rootjs': P('*.js'), 'g_dstarjs': P('**.js'),
        'g_dsjs': P('**/*.js'), 'g_srcjs': P('src/*.js'), 'g_srcdjs': P('src/**/*.js'),
        'g_docs': P('docs/**'), 'g_docs1': P('docs/*'), 'g_md': P('**/*.md'),
        'g_qmark': P('q/?.txt'), 'g_qmark2': P('q/bb?.txt'), 'g_qlead': P('?q/b.txt'),
        'g_cls': P('chars/[abc].txt'), 'g_clsneg': P('chars/[!ab].txt'), 'g_clscaret': P('chars/[^ab].txt'),
        'g_range': P('chars/[a-c].txt'), 'g_brace': P('brace/{a,b}.txt'), 'g_dotslash': P('./docs/**'),
        'g_trail': P('dir/'), 'g_bare': P('dir'), 'g_esc': P('esc/\\a.txt'), 'g_escdot': P('esc/a\\.txt'),
        'g_space': P('my dir/file one.txt'), 'g_uni': P('unicode/\u00e9.txt'), 'g_unicls': P('unicode/[\u00e9x].txt'),
        'g_nfc2nfd': P('nfd/' + NFC), 'g_nfd2nfc': P('nfc/' + NFD), 'g_case': P('CASE/**'),
        'g_case2': P('case/upper.txt'), 'g_neg1': P('docs/**', '!docs/guide/**'),
        'g_neg2': P('docs/**', '!docs/guide/**', 'docs/guide/*.md'), 'g_neg3': P('!docs/guide/**', 'docs/**'),
        'g_plus': P('plus/a+.txt'), 'g_mid': P('src/**/main.js'), 'g_mid2': P('src/app/**/main.js'),
        'g_lead': P('**/guide/**'), 'g_ignall': PI('**'), 'g_igndocs': PI('docs/**'), 'g_ignstar': PI('*'),
        'b_br': {'branches': ['fx/zl-glob'], 'paths': ['docs/**']},
        'b_brno': {'branches': ['nomatch'], 'paths': ['docs/**']},
        'b_tag': {'tags': ['v*'], 'paths': ['docs/**']},
        'b_brtagno': {'branches': ['fx/**'], 'tags': ['v*'], 'paths': ['nothere/**']},
        'b_brtag': {'branches': ['fx/**'], 'tags': ['v*'], 'paths': ['docs/**']},
        'b_ign': {'branches-ignore': ['nomatch'], 'paths-ignore': ['docs/**']},
    }
    fixture('zl-glob', g, ff([[['w', f, f + '\n'] for f in glob_files]], [['w', 'keep/k.txt', 'k\n']]))

    # 1b. an empty pattern (GitHub schema: non-empty-string?) in its own fixture: a load error stops lci's run.
    fixture('zl-empty', {'e_empty': P(''), 'e_emptyign': PI('')}, ff([[['w', 'docs/a.md', 'a\n']]]))

    # 2. dotfiles.
    dot = {'d_star': P('*'), 'd_startxt': P('*.txt'), 'd_src': P('src/*'), 'd_cfg': P('*/x.txt'),
           'd_dcfg': P('**/x.txt'), 'd_dstar': P('**'), 'd_dot': P('.*'), 'd_nope': P('nothere/**')}
    fixture('zl-dot', dot, ff([[['w', '.hidden.txt', 'h\n'], ['w', '.cfg/x.txt', 'x\n'], ['w', 'src/.env.txt', 'e\n']]]))

    # 3. what counts as changed (one workflow per planted file).
    S1, S2 = '1' * 40, '2' * 40
    base = [['w', 'ren/old.txt', 'rename me\n'], ['w', 'del/gone.txt', 'gone\n'], ['w', 'mode/run.sh', 'echo\n'],
            ['ln', 'sym/link', 't1'], ['bin', 'bin/data.bin', '00ff10'], ['w', 'rev/file.txt', 'v1\n'],
            ['sub', 'sub/mod', S1], ['w', 'cs/File.txt', 'case\n'], ['w', 'tc/f', 'regular\n'],
            ['w', 'same/a.txt', 'same\n']]
    c1 = [['mv', 'ren/old.txt', 'ren2/new.txt'], ['rm', 'del/gone.txt'], ['chmod', 'mode/run.sh'],
          ['ln', 'sym/link', 't2'], ['bin', 'bin/data.bin', '00ff11'], ['w', 'rev/file.txt', 'v2\n'],
          ['sub', 'sub/mod', S2], ['mv', 'cs/File.txt', 'cs/file.txt'], ['rm', 'tc/f'], ['ln', 'tc/f', 'regular']]
    c2 = [['w', 'rev/file.txt', 'v1\n']]
    side = {'id': 'S', 'parents': ['A'], 'msg': 'side [skip ci]', 'ops': [['w', 'merged/side.txt', 's\n']]}
    merge = {'id': 'M', 'parents': ['B2', 'S'], 'msg': 'Merge side', 'ops': [['w', 'merged/side.txt', 's\n']]}
    chg = {'c_renold': P('ren/old.txt'), 'c_rennew': P('ren2/new.txt'), 'c_del': P('del/gone.txt'),
           'c_mode': P('mode/run.sh'), 'c_sym': P('sym/link'), 'c_bin': P('bin/data.bin'), 'c_rev': P('rev/file.txt'),
           'c_sub': P('sub/mod'), 'c_subdir': P('sub/**'), 'c_csold': P('cs/File.txt'), 'c_csnew': P('cs/file.txt'),
           'c_tc': P('tc/f'), 'c_same': P('same/**'), 'c_merged': P('merged/**')}
    spec = ff([c1, c2], base, [side, merge])
    spec['pre'].append(['S', '{b}-side'])
    spec['tip'] = 'M'
    fixture('zl-chg', chg, spec)

    # 4. net zero: change, revert, empty commit.
    zero = {'z_file': P('z/file.txt'), 'z_all': P('**'), 'z_ign': PI('nothing/**')}
    fixture('zl-zero', zero, ff([[['w', 'z/file.txt', 'v2\n']], [['w', 'z/file.txt', 'v1\n']], []],
                                [['w', 'z/file.txt', 'v1\n']]))

    # 5. force push: before X is not an ancestor of the tip.
    force = {'f_old': P('old/**'), 'f_new': P('new/**'), 'f_data': P('data/**'), 'f_base': P('basefile/**')}
    fixture('zl-force', force, {
        'commits': [{'id': 'A', 'parents': [], 'src': True, 'msg': SKIP,
                     'ops': [['w', 'basefile/b.txt', 'b\n'], ['w', 'data/m.txt', 'a\n']]},
                    {'id': 'X', 'parents': ['A'], 'msg': 'old tip [skip ci]',
                     'ops': [['w', 'old/x.txt', 'x\n'], ['w', 'data/m.txt', 'x\n']]},
                    {'id': 'B', 'parents': ['A'], 'msg': 'new tip', 'ops': [['w', 'new/b.txt', 'b\n']]}],
        'pre': [['A', '{b}-base'], ['X', '{b}-old'], ['X', '{b}']], 'tip': 'B', 'before': 'X'})

    # 6. new branch: first new commit, head commit, untouched base file, already-pushed side merged in.
    new = {'n_first': P('first/**'), 'n_head': P('head/**'), 'n_untouched': P('untouched/**'),
           'n_side': P('side/**'), 'n_readme': P('README.md')}
    fixture('zl-new', new, {
        'commits': [{'id': 'R0', 'parents': [], 'src': True, 'msg': SKIP, 'ops': [['w', 'untouched/u.txt', 'u\n']]},
                    {'id': 'S', 'parents': ['R0'], 'msg': 'side [skip ci]', 'ops': [['w', 'side/s.txt', 's\n']]},
                    {'id': 'N1', 'parents': ['R0'], 'msg': 'first', 'ops': [['w', 'first/f.txt', 'f\n']]},
                    {'id': 'N2', 'parents': ['N1'], 'msg': 'head', 'ops': [['w', 'head/h.txt', 'h\n']]},
                    {'id': 'N3', 'parents': ['N2', 'S'], 'msg': 'Merge side', 'ops': [['w', 'side/s.txt', 's\n']]}],
        'pre': [['R0', '{b}-base'], ['S', '{b}-side']], 'tip': 'N3', 'before': None})

    # 7. new branch with two lines of new commits; the oldest (by date) is on the merged side line.
    newml = {'ml_r1': P('r1/**'), 'ml_s': P('s/**'), 'ml_m': P('m/**')}
    fixture('zl-newml', newml, {
        'commits': [{'id': 'R0', 'parents': [], 'src': True, 'msg': SKIP, 'date': '2026-01-01T00:00:00+00:00'},
                    {'id': 'R1', 'parents': ['R0'], 'msg': 'r1 [skip ci]', 'date': '2026-01-02T00:00:00+00:00',
                     'ops': [['w', 'r1/r.txt', 'r\n']]},
                    {'id': 'S', 'parents': ['R0'], 'msg': 'side', 'date': '2025-06-01T00:00:00+00:00',
                     'ops': [['w', 's/s.txt', 's\n']]},
                    {'id': 'M1', 'parents': ['R1'], 'msg': 'main', 'date': '2026-03-01T00:00:00+00:00',
                     'ops': [['w', 'm/m.txt', 'm\n']]},
                    {'id': 'M2', 'parents': ['M1', 'S'], 'msg': 'Merge side', 'date': '2026-03-02T00:00:00+00:00',
                     'ops': [['w', 's/s.txt', 's\n']]}],
        'pre': [['R1', '{b}-base']], 'tip': 'M2', 'before': None})

    # 8. new branch at a commit that a remote branch already has (no new commits).
    same = {'ns_b': P('b/**'), 'ns_base': P('basefile/**'), 'ns_none': P('nothere/**')}
    fixture('zl-newsame', same, {
        'commits': [{'id': 'R0', 'parents': [], 'src': True, 'msg': 'root', 'ops': [['w', 'basefile/x.txt', 'x\n']]},
                    {'id': 'B1', 'parents': ['R0'], 'msg': 'b', 'ops': [['w', 'b/b.txt', 'b\n']]}],
        'pre': [['B1', '{b}-base']], 'tip': 'B1', 'before': None}, extra_on={'branches': ['fx/zl-newsame']})

    # 9. many files: the only match is the last file in diff order.
    # Wave 2: minimal repros and more patterns.
    fixture('zl-min-esc', {'m_esc': P('esc/\\a.txt'), 'm_escb': P('esc/\\b\\.txt'), 'm_plain': P('esc/a.txt')},
            ff([[['w', 'esc/a.txt', 'a\n'], ['w', 'esc/b.txt', 'b\n']]]))
    fixture('zl-min-cls', {'m_clsneg': P('chars/[!ab].txt'), 'm_unicls': P('unicode/[éx].txt')},
            ff([[['w', 'chars/c.txt', 'c\n'], ['w', 'unicode/é.txt', 'e\n']]]))
    fixture('zl-pat2', {
        'p_qlead2': P('?nothere/x.txt'), 'p_plead': P('+nothere/x.txt'), 'p_trailbs': P('nothere\\'),
        'p_unterm': P('chars/[abc.txt'), 'p_emptycls': P('chars/[].txt'), 'p_revrange': P('chars/[z-a].txt'),
        'p_escstar': P('esc/a\\*.txt'), 'p_uniq': P('unicode/xé?.txt'), 'p_clsesc': P('chars/[\\]c].txt'),
        'p_dstarmid': P('docs**'), 'p_star2': P('*/*/*'), 'p_dot': P('chars/c.txt', '!**/c.txt', 'chars/*'),
        'p_q2': P('chars/cc?.txt'), 'p_plus2': P('chars/c+.txt'), 'p_qq': P('chars/c??.txt'),
        'p_ascii_cls': P('unicode/[a-zé].txt'), 'p_uniclass2': P('unicode/[^x].txt'),
    }, ff([[['w', 'chars/c.txt', 'c\n'], ['w', 'unicode/é.txt', 'e\n'], ['w', 'esc/a.txt', 'a\n'],
            ['w', 'docs/d.md', 'd\n']]]))
    # A root file named HEAD (both OSes; on Windows also a head/ directory): git HEAD is ambiguous.
    fixture('zl-min-headfile', {'h_docs': P('docs/**'), 'h_none': P('nothere/**')}, {
        'commits': [{'id': 'R0', 'parents': [], 'src': True, 'msg': SKIP},
                    {'id': 'N1', 'parents': ['R0'], 'msg': 'head commit message',
                     'ops': [['w', 'HEAD', 'not a ref\n'], ['w', 'docs/x.md', 'x\n']]}],
        'pre': [['R0', '{b}-base']], 'tip': 'N1', 'before': None})
    d = os.path.join(ROOT, 'fixtures', 'zl-min-headfile', '.github', 'workflows', 'hc.yml')
    with open(d, 'w', encoding='utf-8', newline='\n') as f:
        f.write('name: hc\non: push\njobs:\n  hc:\n    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
                '    runs-on: ${{ matrix.os }}\n    steps:\n      - run: |\n'
                '          echo "DIFF::hc_msg=${{ github.event.head_commit.message }}"\n'
                '          echo "DIFF::hc_tree=${{ github.event.head_commit.tree_id }}"\n'
                '          echo "DIFF::hc_author=${{ github.event.head_commit.author.email }}"\n'
                '          echo "DIFF::hc_n=${{ github.event.head_commit && \'set\' || \'null\' }}"\n'
                '        shell: bash\n')

    # Wave 3: which base GitHub uses for a forced / fast-forward push (B1 is already on another remote branch).
    w3 = {'f2_old': P('old/**'), 'f2_b1': P('b1/**'), 'f2_b2': P('b2/**')}
    base3 = [{'id': 'A', 'parents': [], 'src': True, 'msg': SKIP},
             {'id': 'X', 'parents': ['A'], 'msg': 'old tip [skip ci]', 'ops': [['w', 'old/x.txt', 'x\n']]},
             {'id': 'B1', 'parents': ['A'], 'msg': 'b1 [skip ci]', 'ops': [['w', 'b1/f.txt', '1\n']]},
             {'id': 'B2', 'parents': ['B1'], 'msg': 'b2', 'ops': [['w', 'b2/f.txt', '2\n']]}]
    fixture('zl-force2', w3, {'commits': base3, 'pre': [['A', '{b}-base'], ['X', '{b}-old'], ['B1', '{b}-side'], ['X', '{b}']],
                              'tip': 'B2', 'before': 'X'})
    fixture('zl-ff2', w3, {'commits': base3, 'pre': [['B1', '{b}-side'], ['A', '{b}']], 'tip': 'B2', 'before': 'A'})

    # Wave 4: zl-newml with the side commit dated AFTER the main-line commit.
    fixture('zl-newml2', newml, {
        'commits': [{'id': 'R0', 'parents': [], 'src': True, 'msg': SKIP, 'date': '2026-01-01T00:00:00+00:00'},
                    {'id': 'R1', 'parents': ['R0'], 'msg': 'r1 [skip ci]', 'date': '2026-01-02T00:00:00+00:00',
                     'ops': [['w', 'r1/r.txt', 'r\n']]},
                    {'id': 'S', 'parents': ['R0'], 'msg': 'side', 'date': '2026-03-01T12:00:00+00:00',
                     'ops': [['w', 's/s.txt', 's\n']]},
                    {'id': 'M1', 'parents': ['R1'], 'msg': 'main', 'date': '2026-02-01T00:00:00+00:00',
                     'ops': [['w', 'm/m.txt', 'm\n']]},
                    {'id': 'M2', 'parents': ['M1', 'S'], 'msg': 'Merge side', 'date': '2026-03-02T00:00:00+00:00',
                     'ops': [['w', 's/s.txt', 's\n']]}],
        'pre': [['R1', '{b}-base']], 'tip': 'M2', 'before': None})
    # Tag push with path filters (published by findings/zl_tag.py, not by the harness).
    fixture('zl-tag', {'t_tagpaths': {'tags': ['zl-tag-*'], 'paths': ['nothere/**']},
                       't_paths': P('nothere/**'), 't_ign': PI('**'),
                       't_tagign': {'tags': ['zl-tag-*'], 'paths-ignore': ['**']}},
            {'commits': [{'id': 'A', 'parents': [], 'src': True, 'msg': 'tag commit'}], 'tip': 'A'},
            extra_on={})

    for n in (301, 3000, 3001):
        many = {'n_last': P('zz-last.txt'), 'n_ign': PI('a/**', '0-first.txt'), 'n_first': P('0-first.txt')}
        fixture(f'zl-n{n}', many, ff([[['w', '0-first.txt', 'f\n'], ['many', 'a/f{:04d}.txt', n - 2, 'a\n'],
                                       ['w', 'zz-last.txt', 'z\n']]]))


if __name__ == '__main__':
    main()
