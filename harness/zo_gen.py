#!/usr/bin/env python3
"""Generate zo-* fixtures (pull_request filters with real pull requests). Run: python findings/zo_gen.py
Each fixture: .github/workflows/*.yml + zl.json (graph spec for harness/zo_pub.py, read via zl_pub.build)."""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MATRIX = "    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}\n    runs-on: ${{ matrix.os }}\n"


def wf(name, on, extra=''):
    return (f"name: {name}\non:\n{on}jobs:\n  j:\n{MATRIX}    steps:\n      - shell: bash\n        run: |\n"
            f"          echo \"DIFF::action=${{{{ github.event.action }}}}\"\n          echo \"DIFF::wf_{name}=ran\"\n{extra}")


CTX = ''.join(f"          echo \"DIFF::{k}=${{{{ {v} }}}}\"\n" for k, v in [
    ('ref', 'github.ref'), ('ref_name', 'github.ref_name'), ('base_ref', 'github.base_ref'), ('head_ref', 'github.head_ref'),
    ('sha', 'github.sha'), ('ev_before', 'github.event.before'), ('ev_after', 'github.event.after'),
    ('ev_number', 'github.event.number'), ('pr_head_sha', 'github.event.pull_request.head.sha'),
    ('pr_base_sha', 'github.event.pull_request.base.sha'), ('pr_base_ref', 'github.event.pull_request.base.ref'),
    ('pr_merge_sha', 'github.event.pull_request.merge_commit_sha'), ('pr_draft', 'github.event.pull_request.draft'),
    ('pr_state', 'github.event.pull_request.state'), ('pr_commits', 'github.event.pull_request.commits'),
    ('pr_changed_files', 'github.event.pull_request.changed_files'), ('pr_mergeable', 'github.event.pull_request.mergeable'),
    ('sender', 'github.event.sender.login'), ('actor', 'github.actor'), ('triggering_actor', 'github.triggering_actor'),
    ('label', 'github.event.label.name'), ('chg_base', 'github.event.changes.base.ref.from'),
    ('chg_title', 'github.event.changes.title.from'),
])
PAYLOAD = ("      - if: runner.os == 'Linux'\n        shell: bash\n        run: python3 -c \"import json,os;print('PAYLOAD::'+json.dumps(json.load(open(os.environ['GITHUB_EVENT_PATH'])),separators=(',',':')))\"\n")


def ctl(name='ctl', on="  pull_request:\n"):
    return wf(name, on, CTX) + PAYLOAD


def paths(p, key='paths'):
    return f"  pull_request:\n    {key}: {json.dumps(p)}\n"


def c(id, parents, ops=(), src=False, date=None):
    d = {'id': id, 'parents': list(parents), 'ops': [list(o) for o in ops]}
    if src:
        d['src'] = True
    if date:
        d['date'] = date
    return d


def fixture(name, wfs, spec):
    d = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    for f, text in wfs.items():
        open(os.path.join(d, '.github', 'workflows', f + '.yml'), 'w', newline='\n').write(text)
    json.dump(spec, open(os.path.join(d, 'zl.json'), 'w'), indent=1)
    open(os.path.join(d, 'README.md'), 'w', newline='\n').write(f'# {name}\n')


TGT = ctl('tgt', "  pull_request_target:\n")


def main():
    n = 'zo-mergein'
    fixture(n, {
        'ctl': ctl(), 'tgt': TGT,
        'p_h': wf('p_h', paths(['h/**'])), 'p_b1': wf('p_b1', paths(['b1/**'])), 'p_b2': wf('p_b2', paths(['b2/**'])),
        'pi_h': wf('pi_h', paths(['h/**'], 'paths-ignore')),
        'br_refs': wf('br_refs', f"  pull_request:\n    branches: ['refs/heads/fx/{n}-base']\n"),
        'br_head': wf('br_head', f"  pull_request:\n    branches: ['fx/{n}']\n"),
        'bad_paths': wf('bad_paths', paths(['h/[!x].txt'])),
        'bad_br': wf('bad_br', "  pull_request:\n    branches: ['fx/[!q]*']\n"),
    }, {'commits': [
        c('A', [], [('w', 'base.txt', 'v1\n')], src=True),
        c('H1', ['A'], [('w', 'h/a.txt', 'h1\n')]),
        c('B1', ['A'], [('w', 'b1/x.txt', 'b1\n')]),
        c('H2', ['H1', 'B1'], [('w', 'b1/x.txt', 'b1\n')]),
        c('B2', ['B1'], [('w', 'b2/y.txt', 'b2\n')]),
        c('H3', ['H2'], [('w', 'h/c.txt', 'h3\n')]),
        c('H4', ['H3']),
    ], 'base': 'A', 'head': 'H1',
        'steps': [['base', 'B1'], ['head', 'H2'], ['base', 'B2'], ['head', 'H3'], ['head', 'H4']]})

    n = 'zo-criss'
    fixture(n, {'ctl': ctl(), 'c_b1': wf('c_b1', paths(['b1/**'])), 'c_h1': wf('c_h1', paths(['h1/**'])),
                'c_h3': wf('c_h3', paths(['h3/**'])), 'c_b3': wf('c_b3', paths(['b3/**']))},
            {'commits': [
                c('A', [], [('w', 'r.txt', 'r\n')], src=True),
                c('B1', ['A'], [('w', 'b1/f.txt', 'b1\n')], date='2026-03-04T05:00:00+00:00'),
                c('H1', ['A'], [('w', 'h1/f.txt', 'h1\n')], date='2026-03-04T05:01:00+00:00'),
                c('B2', ['B1', 'H1'], [('w', 'h1/f.txt', 'h1\n')], date='2026-03-04T05:02:00+00:00'),
                c('H2', ['H1', 'B1'], [('w', 'b1/f.txt', 'b1\n')], date='2026-03-04T05:03:00+00:00'),
                c('B3', ['B2'], [('w', 'b3/f.txt', 'b3\n')], date='2026-03-04T05:04:00+00:00'),
                c('H3', ['H2'], [('w', 'h3/f.txt', 'h3\n')], date='2026-03-04T05:05:00+00:00'),
                c('H4', ['H3'], date='2026-03-04T05:06:00+00:00'),
            ], 'base': 'B3', 'head': 'H3', 'steps': [['head', 'H4']]})

    n = 'zo-criss2'  # as zo-criss, but B1 is newer than H1
    fixture(n, {'ctl': ctl(), 'c_b1': wf('c_b1', paths(['b1/**'])), 'c_h1': wf('c_h1', paths(['h1/**'])),
                'c_h3': wf('c_h3', paths(['h3/**'])), 'c_b3': wf('c_b3', paths(['b3/**']))},
            {'commits': [
                c('A', [], [('w', 'r.txt', 'r\n')], src=True),
                c('H1', ['A'], [('w', 'h1/f.txt', 'h1\n')], date='2026-03-04T05:00:00+00:00'),
                c('B1', ['A'], [('w', 'b1/f.txt', 'b1\n')], date='2026-03-04T05:01:00+00:00'),
                c('B2', ['B1', 'H1'], [('w', 'h1/f.txt', 'h1\n')], date='2026-03-04T05:02:00+00:00'),
                c('H2', ['H1', 'B1'], [('w', 'b1/f.txt', 'b1\n')], date='2026-03-04T05:03:00+00:00'),
                c('B3', ['B2'], [('w', 'b3/f.txt', 'b3\n')], date='2026-03-04T05:04:00+00:00'),
                c('H3', ['H2'], [('w', 'h3/f.txt', 'h3\n')], date='2026-03-04T05:05:00+00:00'),
                c('H4', ['H3'], date='2026-03-04T05:06:00+00:00'),
            ], 'base': 'B3', 'head': 'H3', 'steps': [['head', 'H4']]})

    n = 'zo-min-payload'  # real webhook payload replay: opened (merge_commit_sha null) and synchronize (previous merge)
    fixture(n, {'ctl': ctl()}, {'commits': [
        c('A', [], [('w', 'keep.txt', 'k\n')], src=True),
        c('H1', ['A'], [('w', 'h/a.txt', 'a\n')]),
        c('H2', ['H1'], [('w', 'h/b.txt', 'b\n')]),
    ], 'base': 'A', 'head': 'H1', 'steps': [['head', 'H2']]})

    n = 'zo-headfile'  # zl finding 2 (#169) on pull_request: the head adds a root file HEAD
    fixture(n, {'ctl': ctl(), 'hf_docs': wf('hf_docs', paths(['docs/**'])), 'hf_none': wf('hf_none', paths(['nothere/**']))},
            {'commits': [
                c('A', [], [('w', 'keep.txt', 'k\n')], src=True),
                c('H1', ['A'], [('w', 'HEAD', 'root file named HEAD\n'), ('w', 'docs/x.md', 'x\n')]),
                c('H2', ['H1']),
            ], 'base': 'A', 'head': 'H1', 'steps': [['head', 'H2']]})

    n = 'zo-zero'
    fixture(n, {'ctl': ctl(), 'z_all': wf('z_all', paths(['**'])), 'z_ign': wf('z_ign', paths(['nothere/**'], 'paths-ignore')),
                'z_z': wf('z_z', paths(['z/**']))},
            {'commits': [
                c('A', [], [('w', 'z/a.txt', 'orig\n')], src=True),
                c('H1', ['A'], [('w', 'z/a.txt', 'changed\n')]),
                c('H2', ['H1'], [('w', 'z/a.txt', 'orig\n')]),
                c('H3', ['H2']),
            ], 'base': 'A', 'head': 'H2', 'steps': [['head', 'H3']]})

    n = 'zo-same'
    fixture(n, {'ctl': ctl(), 's_same': wf('s_same', paths(['s/**'])), 's_h': wf('s_h', paths(['h/**'])),
                's_ign': wf('s_ign', paths(['h/**'], 'paths-ignore'))},
            {'commits': [
                c('A', [], [('w', 'keep.txt', 'k\n')], src=True),
                c('H1', ['A'], [('w', 's/same.txt', 'S\n'), ('w', 'h/own.txt', 'o\n')]),
                c('B1', ['A'], [('w', 's/same.txt', 'S\n')]),
                c('H2', ['H1']),
            ], 'base': 'A', 'head': 'H1', 'steps': [['base', 'B1'], ['head', 'H2']]})

    n = 'zo-many'
    fixture(n, {'ctl': ctl(), 'm300': wf('m300', paths(['many/f0299.txt'])), 'm301': wf('m301', paths(['many/f0300.txt'])),
                'm3000': wf('m3000', paths(['many/f2999.txt'])), 'm3001': wf('m3001', paths(['zz/t.txt'])),
                'mign': wf('mign', paths(['many/**'], 'paths-ignore'))},
            {'commits': [
                c('A', [], [('w', 'keep.txt', 'k\n')], src=True),
                c('H1', ['A'], [('many', 'many/f{:04d}.txt', 3000, 'x\n'), ('w', 'zz/t.txt', 't\n')]),
                c('H2', ['H1']),
            ], 'base': 'A', 'head': 'H1', 'steps': [['head', 'H2']]})

    n = 'zo-force'
    fixture(n, {'ctl': ctl(), 'f_old': wf('f_old', paths(['old/**'])), 'f_new': wf('f_new', paths(['new/**']))},
            {'commits': [
                c('A', [], [('w', 'keep.txt', 'k\n')], src=True),
                c('H1', ['A'], [('w', 'old/x.txt', 'x\n')]),
                c('H2', ['A'], [('w', 'new/y.txt', 'y\n')]),
            ], 'base': 'A', 'head': 'H1', 'steps': [['head', 'H2']]})

    n = 'zo-conflict'
    fixture(n, {'ctl': ctl(), 'tgt': TGT, 'k_h': wf('k_h', paths(['h/**']))},
            {'commits': [
                c('A', [], [('w', 'c.txt', 'line\n')], src=True),
                c('H1', ['A'], [('w', 'c.txt', 'head\n')]),
                c('B1', ['A'], [('w', 'c.txt', 'base\n')]),
                c('H2', ['H1'], [('w', 'h/n.txt', 'n\n')]),
            ], 'base': 'A', 'head': 'H1', 'steps': [['base', 'B1'], ['head', 'H2']]})

    n = 'zo-types'
    types = ['opened', 'ready_for_review', 'converted_to_draft', 'edited', 'labeled', 'closed', 'reopened', 'synchronize']
    wfs = {'ctl': ctl(), 'tgt': TGT}
    for t in types:
        wfs['t_' + t] = ctl('t_' + t, f"  pull_request:\n    types: [{t}]\n")
    wfs['t_edit_b2'] = wf('t_edit_b2', f"  pull_request:\n    types: [edited]\n    branches: ['fx/{n}-base2']\n")
    wfs['t_draft_paths'] = wf('t_draft_paths', "  pull_request:\n    types: [ready_for_review, converted_to_draft]\n    paths: ['h/**']\n")
    fixture(n, wfs, {'commits': [
        c('A', [], [('w', 'keep.txt', 'k\n')], src=True),
        c('H1', ['A'], [('w', 'h/a.txt', 'a\n')]),
        c('H2', ['H1']),
    ], 'base': 'A', 'head': 'H1', 'draft': True, 'pre': [['A', '{b}-base2']],
        'steps': [['ready'], ['draft'], ['title', 'zo-types renamed'], ['label', 'zo-label'], ['retarget', '{b}-base2'],
                  ['close'], ['reopen'], ['head', 'H2']]})


if __name__ == '__main__':
    main()
