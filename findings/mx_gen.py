#!/usr/bin/env python3
"""MX: random workflows whose results must not depend on what else runs.

mx_gen.py <seed> <repo dir>   writes the files of one workflow (same seed, same files)

Each value that a job prints (DIFF::k=v) follows from the workflow alone, so
--parallel 1, 2 and 4 and GitHub must all agree. Names of files, artifacts and
outputs are unique per leg; equal cache keys always hold equal content.
Nothing here writes to the home folder or to the system.
"""
import os, random, sys
import json

NODES = ['20', '22']


def gen(seed, setup=True):
    R = random.Random(seed)
    n = R.randint(4, 9)
    jobs, meta, calls = {}, [], False
    run = lambda s, **k: {**k, 'run': s}
    uid = 0
    for i in range(n):
        jid = f'j{i}'
        j = {'runs-on': 'ubuntu-latest', 'timeout-minutes': 5}
        needs = [m['id'] for m in meta if R.random() < 0.35][-3:]
        bad = [x for x in needs if meta[int(x[1:])]['fails']]
        if needs:
            j['needs'] = needs
        cond = None
        if needs and R.random() < 0.55:
            cond = R.choice(['always()', '!cancelled()', 'failure()', f"always() && needs.{needs[0]}.result == 'success'",
                             f"always() && contains(needs.*.result, 'failure')", 'success()'])
            j['if'] = cond
        if R.random() < 0.18 and not any(m['call'] for m in meta[-1:]):
            # a call of the reusable workflow
            c = {'uses': './.github/workflows/lib.yml', 'with': {'name': jid, 'fail': 'true' if R.random() < 0.25 else 'false'}}
            if needs:
                c['needs'] = needs
            if cond:
                c['if'] = cond
            if R.random() < 0.5:
                c['strategy'] = {'fail-fast': False, 'matrix': {'k': [1, 2]}}
                c['with']['name'] = jid + '-${{ matrix.k }}'
            jobs[jid] = c
            meta.append({'id': jid, 'fails': c['with']['fail'] == 'true', 'call': True, 'art': False, 'cache': None, 'legs': 1})
            continue
        legs = 1
        L = 'x'
        if R.random() < 0.5:
            legs = R.randint(2, 4)
            j['strategy'] = {'fail-fast': False, 'matrix': {'leg': list(range(1, legs + 1))}}
            if R.random() < 0.3:
                j['strategy']['max-parallel'] = R.randint(1, 3)
            if R.random() < 0.3:
                j['strategy']['matrix']['include'] = [{'leg': 1, 'extra': 'e'}, {'leg': 9, 'extra': 'nine'}]
                legs += 1
            L = '${{ matrix.leg }}'
        if R.random() < 0.15:
            j['concurrency'] = {'group': f'mx-{seed}-{jid}-' + (L if legs > 2 else 'g')}
        if R.random() < 0.3:
            j['env'] = {'JE': f'je-{jid}-{L}'}
        if R.random() < 0.1:
            j['continue-on-error'] = True
        steps = [{'uses': 'actions/checkout@v5'}]
        fails = False
        outs, art, cache = {}, False, None
        P = f'{jid}-{L}'
        for m in needs:
            mm = meta[int(m[1:])]
            steps.append(run(f'echo "DIFF::n.{m}=${{{{ needs.{m}.result }}}}"', **{'if': 'always()'}))
            if not mm['call']:
                steps.append(run(f'echo "DIFF::o.{m}=${{{{ toJSON(needs.{m}.outputs) }}}}" | tr -d "\\n "; echo', **{'if': 'always()'}))
            if mm['art']:
                steps.append({'if': 'always()', 'continue-on-error': True, 'uses': 'actions/download-artifact@v5',
                              'with': {'pattern': f'a-{m}-*', 'path': f'dl/{P}/{m}', 'merge-multiple': R.random() < 0.5}})
                steps.append(run(f'echo "DIFF::a.{m}=$(cd dl/{P}/{m} 2>/dev/null && find . -type f | LC_ALL=C sort | xargs -r cat | tr "\\n" ,)"', **{'if': 'always()'}))
            if mm['cache']:
                cid = f'c{uid}'; uid += 1
                steps.append({'id': cid, 'uses': 'actions/cache/restore@v4', 'with': {'path': mm['cache'][1], 'key': mm['cache'][0], 'restore-keys': mm['cache'][0].rsplit('-', 1)[0] + '-'}})
                steps.append(run(f'echo "DIFF::c.{m}=${{{{ steps.{cid}.outputs.cache-hit }}}} $(cat {mm["cache"][1]}/f 2>/dev/null)"'))
        for _ in range(R.randint(2, 6)):
            k = R.choice('out env path mask ann sum coe fail step_to comp node py art cache sleep group post bg stderr'.split())
            s = f's{uid}'; uid += 1
            if k == 'out':
                steps.append(run(f'sleep 0.{R.randint(0,4)}; echo "v={P}-{s}" >> "$GITHUB_OUTPUT"', id=s))
                steps.append(run(f'echo "DIFF::{s}=${{{{ steps.{s}.outputs.v }}}} ${{{{ steps.{s}.conclusion }}}}"'))
                if legs == 1:
                    outs[s] = f'${{{{ steps.{s}.outputs.v }}}}'
            elif k == 'env':
                steps.append(run(f'echo "MXE=$MXE:{s}-{L}" >> "$GITHUB_ENV"'))
                steps.append(run(f'sleep 0.{R.randint(0,4)}; echo "DIFF::{s}=$MXE $JE"'))
            elif k == 'path':
                steps.append(run(f'mkdir -p "$RUNNER_TEMP/b"; printf "#!/bin/sh\\necho {P}-{s}\\n" > "$RUNNER_TEMP/b/{s}"; chmod +x "$RUNNER_TEMP/b/{s}"; echo "$RUNNER_TEMP/b" >> "$GITHUB_PATH"'))
                steps.append(run(f'echo "DIFF::{s}=$({s})"'))
            elif k == 'mask':
                steps.append(run(f'echo "::add-mask::sec{s}{L}zz"; sleep 0.{R.randint(0,3)}; echo "DIFF::{s}=[sec{s}{L}zz] [secs{uid}1zz] [secs{uid-2}1zz]"'))
            elif k == 'ann':
                lv = R.choice(['error', 'warning', 'notice'])
                steps.append(run(f'echo "::{lv} file=README.md,line={uid},title=T{s}::msg {P}"; sleep 0.{R.randint(0,2)}; echo "::{lv}::second {P}"'))
            elif k == 'sum':
                steps.append(run(f'echo "### {P} {s}" >> "$GITHUB_STEP_SUMMARY"'))
            elif k == 'coe':
                steps.append(run(f'echo "DIFF::{s}=1"; exit {R.randint(1,9)}', id=s, **{'continue-on-error': True}))
                steps.append(run(f'echo "DIFF::{s}r=${{{{ steps.{s}.outcome }}}}/${{{{ steps.{s}.conclusion }}}}/${{{{ job.status }}}}"'))
            elif k == 'fail' and R.random() < 0.6:
                fails = True
                steps.append(run(f'echo "DIFF::{s}=boom"; exit 3', id=s, **({'if': f"matrix.leg == {R.randint(1,2)}"} if legs > 1 else {})))
                steps.append(run(f'echo "DIFF::{s}r=${{{{ steps.{s}.outcome }}}} ${{{{ job.status }}}}"', **{'if': R.choice(['always()', 'failure()', 'success()'])}))
            elif k == 'step_to':
                steps.append(run('sleep 20', id=s, **{'timeout-minutes': 0.02, 'continue-on-error': True}))
                steps.append(run(f'echo "DIFF::{s}=${{{{ steps.{s}.outcome }}}}"'))
            elif k == 'comp':
                steps.append({'id': s, 'uses': './act', 'with': {'who': f'{P}-{s}', 'nap': f'0.{R.randint(0,5)}'}})
                steps.append(run(f'echo "DIFF::{s}=${{{{ steps.{s}.outputs.said }}}}"'))
            elif k in ('node', 'post') and setup:
                v = R.choice(NODES)
                if k == 'node':
                    steps.append({'uses': 'actions/setup-node@v4', 'with': {'node-version': v}})
                    steps.append(run(f'echo "DIFF::{s}=$(node -p "process.versions.node.split(\'.\')[0]")"'))
                else:
                    steps.append({'uses': './nodeact', 'with': {'who': f'{P}-{s}'}})
            elif k == 'py' and setup:
                steps.append({'uses': 'actions/setup-python@v5', 'with': {'python-version': R.choice(['3.11', '3.12'])}})
                steps.append(run(f'echo "DIFF::{s}=$(python -c "import sys; print(sys.version_info[1], sys.prefix != None)")"'))
            elif k == 'art' and not art:
                art = True
                steps.append(run(f'mkdir -p up/{P}/d; echo {P} > up/{P}/f-{P}.txt; echo d{P} > up/{P}/d/g-{P}'))
                steps.append({'uses': 'actions/upload-artifact@v4', 'with': {'name': f'a-{P}', 'path': f'up/{P}'}})
            elif k == 'cache' and not cache:
                same = R.random() < 0.6
                key = f'mx{seed}-${{{{ github.run_id }}}}-{jid}-' + ('k' if same or legs == 1 else L)
                pth = f'cc/{jid}'
                if legs == 1 or same:
                    cache = (key, pth)
                steps.append({'id': s, 'uses': 'actions/cache@v4', 'with': {'path': pth, 'key': key}})
                steps.append(run(f'mkdir -p {pth}; sleep 0.{R.randint(0,3)}; echo data-{jid} > {pth}/f'))
            elif k == 'sleep':
                steps.append(run(f'sleep {R.choice(["0.2","0.7","1.1"])}'))
            elif k == 'group':
                steps.append(run(f'echo "::group::{s}"; for i in 1 2 3; do echo "{P} $i"; sleep 0.0{R.randint(1,9)}; done; echo "::endgroup::"'))
            elif k == 'bg':
                steps.append({'id': s, 'background': True, 'run': f'sleep 0.{R.randint(1,6)}; echo "b={P}" >> "$GITHUB_OUTPUT"'})
                steps.append({'wait': s})
                steps.append(run(f'echo "DIFF::{s}=${{{{ steps.{s}.outputs.b }}}}"'))
            elif k == 'stderr':
                steps.append(run(f'echo "out {P}"; echo "err {P}" >&2; printf "no newline {P}"'))
        steps.append(run('echo "DIFF::end=${{ job.status }} ${{ strategy.job-index }}/${{ strategy.job-total }}"', **{'if': 'always()'}))
        if outs:
            j['outputs'] = outs
        if j.get('continue-on-error'):
            fails = False
        j['steps'] = steps
        jobs[jid] = j
        meta.append({'id': jid, 'fails': fails, 'call': False, 'art': art, 'cache': cache, 'legs': legs})
    wf = {'name': f'mx-g{seed}', 'on': 'push', 'jobs': jobs}
    lib = {'name': 'lib', 'on': {'workflow_call': {'inputs': {'name': {'type': 'string'}, 'fail': {'type': 'string'}},
                                                   'outputs': {'o': {'value': '${{ jobs.a.outputs.o }}'}}}},
           'jobs': {'a': {'runs-on': 'ubuntu-latest', 'timeout-minutes': 5, 'outputs': {'o': '${{ steps.x.outputs.o }}'},
                          'steps': [{'id': 'x', 'run': 'sleep 0.3; echo "o=${{ inputs.name }}" >> "$GITHUB_OUTPUT"'},
                                    {'run': 'echo "::notice::lib ${{ inputs.name }}"; ${{ inputs.fail }} && exit 4; true'}]},
                    'b': {'needs': 'a', 'runs-on': 'ubuntu-latest', 'timeout-minutes': 5, 'if': 'always()',
                          'steps': [{'run': 'echo "DIFF::b=${{ needs.a.result }} ${{ needs.a.outputs.o }}"'}]}}}
    return {'.github/workflows/ci.yml': json.dumps(wf, indent=1), '.github/workflows/lib.yml': json.dumps(lib, indent=1),
            'README.md': '\n'.join(f'line {i}' for i in range(200)) + '\n',
            '.gitignore': 'up/\ndl/\ncc/\n',
            'act/action.yml': json.dumps({'name': 'say', 'description': 'say', 'inputs': {'who': {}, 'nap': {}},
                                          'outputs': {'said': {'value': '${{ steps.i.outputs.r }}'}},
                                          'runs': {'using': 'composite', 'steps': [
                                              {'id': 'i', 'shell': 'bash', 'run': 'sleep ${{ inputs.nap }}; echo "r=hi ${{ inputs.who }}" >> "$GITHUB_OUTPUT"; echo "::warning::from ${{ inputs.who }}"'}]}}, indent=1),
            'nodeact/action.yml': json.dumps({'name': 'n', 'description': 'n', 'inputs': {'who': {}},
                                              'runs': {'using': 'node24', 'main': 'main.js', 'post': 'post.js'}}, indent=1),
            'nodeact/main.js': "const fs=require('fs');console.log('DIFF::main-'+process.env.INPUT_WHO+'=1');fs.appendFileSync(process.env.GITHUB_STATE,'w='+process.env.INPUT_WHO+'\\n');\n",
            'nodeact/post.js': "console.log('DIFF::post-'+process.env.INPUT_WHO+'='+process.env.STATE_w);\n"}


if __name__ == '__main__':
    for p, t in gen(int(sys.argv[1]), os.environ.get('MX_SETUP', '1') == '1').items():
        q = os.path.join(sys.argv[2], p)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        open(q, 'w').write(t)
