#!/usr/bin/env python3
"""VR generator: whole-context rewrite paths (githubWhole, githubExtra, job outside/inside a composite).

  python findings/vr_gen.py

Writes fixtures/vr-gen1 (step env chunks, step if gates, with: of a local composite, env/if inside the action)
and findings/vr_cases_gen1.json ({id: [group, expr]}). Compare: python findings/vp_cmp.py vr-gen1 findings/vr_cases_gen1.json
Every printed value is a boolean, a number, a fixed string or event_name: never a token or a whole context.
"""
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# githubWhole: the whole github context (any use that is not the receiver of github.NAME).
GW = [
    "github != null", "!!github", "!github", "github && 'Y' || 'N'", "(github) && 'Y' || 'N'",
    "github['event_name']", "github['EVENT_NAME']", "GITHUB['event_name']", "Github['Event_Name']",
    "github[format('{0}', 'event_name')]", "github[env.KEV]", "(github)['event_name']",
    "github['event'] == github.event", "github['event'] == github['event']", "github.event == github.event",
    "github == github", "github['event'].repository == github.event.repository",
    "github['event']['repository'] == github.event.repository", "github['event']['commits'] == github.event.commits",
    "github[format('{0}', 'event')] == github.event", "github[env.KEVENT] == github.event",
    "contains(github.*, github.event)", "contains(github.*, 'push')", "contains(github.*, github.sha)",
    "contains(github.*.ref, github.ref)", "contains(github, 'Object')", "contains(github, 'push')",
    "startsWith(github, 'Obj')", "format('{0}', github)", "format('{0}', github['event'])",
    "github['event']['ref'] == github.ref", "github['event'].head_commit.id == github.sha",
    "github['nosuch'] == null", "github['nosuch'] == ''", "github.nosuch == github['nosuch']",
    "toJSON(github['nosuch'])", "toJSON(github['event_name'])", "github[null]", "github[1]", "github[1.5]",
    "github[true]", "github['run_number'] == github.run_number", "github['run_number'] == fromJSON(github.run_number)",
    "github['event'] == fromJSON(toJSON(github.event))", "github['event'] != null", "github['event'] == null",
    "fromJSON('[10,20]')[github != null]", "fromJSON('[10,20]')[!!github]", "fromJSON('[10,20]')[github['ref_protected']]",
    "fromJSON('[10,20]')[github['ref_protected'] || 1.5]", "fromJSON('[10,20]')[github['event_name'] == 'PUSH']",
    "fromJSON('[10,20]')[(github['event_name'] == 'PUSH') && 1.5 || 0.5]", "(github && 'a') == 'A'",
    "(github['event_name'] && 'a') < '_'", "(github['ref_protected'] || 'a') < '_'", "github['event_name'] < '_'",
    "github['event_name'] == 'PUSH'", "contains(fromJSON('[\"x\"]'), github)", "fromJSON('[10,20]')[contains(github.*, 'push')]",
    "fromJSON(format('[{0}]', github['ref_protected']))[0]", "github['event']['forced'] == github.event.forced",
    "toJSON(github['event']['forced'])", "toJSON(github['event']['created'])", "github['event'].created == github.event.created",
    "join(github['event'].commits.*.id, ',') == join(github.event.commits.*.id, ',')",
    "contains(github['event'].commits, github.event.commits[0])", "contains(github.event.commits, github['event'].commits[0])",
    "github['event'].commits[0] == github.event.commits[0]", "github['event'].head_commit == github.event.head_commit",
    "github.*.ref[0] == github.ref", "toJSON(github['ref_protected'])", "github['ref_protected'] == false",
    "github['repository_id'] == github.repository_id", "github['actor_id'] == github.actor_id",
]
# githubExtra: github.NAME for the names lci adds (ref_protected, triggering_actor, ids, workflow_ref/sha).
GX = [
    "github.ref_protected", "github.REF_PROTECTED", "(github).ref_protected", "((github)).ref_protected",
    "github['REF_PROTECTED']", "github.ref_protected == false", "!github.ref_protected", "github.ref_protected == 'false'",
    "github.ref_protected && 'Y' || 'N'", "fromJSON('[10,20]')[github.ref_protected]", "toJSON(github.ref_protected)",
    "format('{0}', github.ref_protected)", "github.ref_protected == 0", "github.ref_protected < 1",
    "github.workflow_sha == github.sha", "github['WORKFLOW_SHA'] == github.sha", "startsWith(github.workflow_ref, github.repository)",
    "endsWith(github.workflow_ref, github.ref)", "contains(github.workflow_ref, '.github/workflows/')",
    "github.actor_id == github['actor_id']", "github.actor_id > 0",
    "github.repository_owner_id > 0", "github.repository_id > 0", "toJSON(github.actor_id) == toJSON(format('{0}', github.actor_id))",
    "github.triggering_actor == github.actor", "github.event_name == github['EVENT_NAME']",
    "contains(fromJSON('[false]'), github.ref_protected)", "github.ref_protected == github.ref_protected",
    "github.actor_id < '_'", "github.actor_id == ''",
]
# job outside a composite: act's struct (jobWhole does not run).
JW = [
    "contains(job.*, 'success')", "contains(job.*, job.status)", "job['status']", "job[format('{0}', 'status')]",
    "job.STATUS", "JOB.status", "(job).status", "job[env.KST]", "job.status == 'SUCCESS'", "job['status'] == job.status",
    "job == job", "job != null", "format('{0}', job)", "contains(job, 'Object')", "job[null]", "job['nosuch'] == null",
    "fromJSON('[10,20]')[job.status == 'success']", "fromJSON('[10,20]')[job['status'] == 'SUCCESS' && 1.5 || 0.5]",
    "(job.status && 'a') < '_'", "job.status < 'T'", "job.*[0] == job.status", "join(job.*.status, ',')",
]
# .* over other contexts (struct or map) and contains().
CX = [
    "contains(runner.*, runner.os)", "contains(strategy.*, strategy.job-index)", "contains(strategy.*, 0)",
    "contains(matrix.*, matrix.os)", "contains(env.*, env.E1)", "contains(steps.*.outcome, 'success')",
    "contains(steps.*.outputs.o1, 'x')", "contains(github.*, github.event_name)", "contains(runner.*, 'X64')",
    "contains(strategy.*, strategy.fail-fast)", "contains(strategy.*, false)", "contains(steps.*.conclusion, 'SUCCESS')",
]
# Inside a composite action (its own env:): jobStatusOuter, jobWhole, github.action_status.
AC = [
    "job.status", "job['status']", "job[format('{0}', 'status')]", "contains(job.*, 'success')", "job.STATUS", "(job).status",
    "job.status == job['status']", "job == job", "!!job", "job && 'Y' || 'N'", "job[env.KST]", "job.status == 'SUCCESS'",
    "fromJSON('[10,20]')[job.status == 'success']", "(job.status && 'a') < '_'", "format('{0}', job)",
    "github.action_status", "github['action_status']", "(github).action_status", "github.ACTION_STATUS",
    "github.action_status == 'SUCCESS'", "github[format('{0}', 'action_status')]", "contains(github.*, 'success')",
    "github['event'] == github.event", "github['event_name']", "github.ref_protected", "github['ref_protected']",
    "fromJSON('[10,20]')[github != null]", "job.*[0] == job.status", "contains(job.*, job.status)",
]
# step if: gates (GitHub true expected for all but n*).
GATES = [
    ('g01', "github['event'] == github.event"), ('g02', "contains(job.*, 'success')"),
    ('g03', "fromJSON('[false,true]')[!!github]"), ('g04', "github['event_name'] == 'PUSH'"),
    ('g05', "github[format('{0}', 'event_name')] == 'push'"), ('g06', "contains(github.*.ref, github.ref)"),
    ('g07', "!github.ref_protected"), ('g08', "job[format('{0}', 'status')] == 'success'"),
    ('g09', "contains(github.*, github.event)"), ('g10', "github['event'].head_commit == github.event.head_commit"),
    ('n01', "github['ref_protected']"), ('n02', "github == null"),
]
ACT_GATES = [('ag1', "contains(job.*, 'success')"), ('ag2', "github['event'] == github.event"),
             ('ag3', "github['action_status'] == 'success'")]


def yq(s):
    return json.dumps(s, ensure_ascii=True)


PRINT = 'for k in {keys}; do v="${{!k}}"; v="${{v//$\'\\n\'/\\\\n}}"; echo "DIFF::{p}$k=[$v]"; done'


def main():
    cases = {}
    for g, lst in (('GW', GW), ('GX', GX), ('JW', JW), ('CX', CX)):
        for i, e in enumerate(lst):
            cases[f'{g}{i:02d}'] = [g, e]
    acts = {f'AC{i:02d}': ['AC', e] for i, e in enumerate(AC)}
    name = 'vr-gen1'
    fx = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(fx, ignore_errors=True)
    os.makedirs(os.path.join(fx, '.github', 'workflows'))
    os.makedirs(os.path.join(fx, '.github', 'actions', 'vr'))
    L = [f'name: {name}', 'on: push', 'env:', '  E1: "1"', '  KEV: event_name', '  KEVENT: event', '  KST: status', 'jobs:',
         '  vr:', '    strategy:', '      fail-fast: false', '      matrix:', '        os: [ubuntu-latest, windows-latest]',
         '    runs-on: ${{ matrix.os }}', '    defaults:', '      run:', '        shell: bash', '    steps:',
         '      - uses: actions/checkout@v4', '      - id: st', '        run: echo "o1=x" >> "$GITHUB_OUTPUT"']
    ids = list(cases)
    for c in range(0, len(ids), 20):
        chunk = ids[c:c + 20]
        L += [f'      - name: values {c // 20}', '        env:']
        L += [f'          {k}: {yq("=${{ " + cases[k][1] + " }}")}' for k in chunk]
        L += ['        run: ' + yq(PRINT.format(keys=' '.join(chunk), p=''))]
    for k, e in GATES:
        L += [f'      - name: gate {k}', f'        if: {yq(e)}', f'        run: echo "DIFF::if.{k}=ran"']
    wids = [k for k in ids if cases[k][0] in ('GW', 'GX', 'JW')]
    L += ['      - name: composite', '        uses: ./.github/actions/vr', '        with:']
    L += [f'          {k.lower()}: {yq("=${{ " + cases[k][1] + " }}")}' for k in wids]
    L += ['  planted-red:', '    runs-on: ubuntu-latest', '    steps:', '      - run: exit 3']
    with open(os.path.join(fx, '.github', 'workflows', 'vr.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    A = ['name: vr', 'description: vr cases', 'inputs:']
    for k in wids:
        A += [f'  {k.lower()}:', '    description: case', '    required: false']
    A += ['runs:', '  using: composite', '  steps:']
    for c in range(0, len(wids), 30):
        chunk = wids[c:c + 30]
        A += ['    - shell: bash', '      env:']
        A += [f'        W{k}: ${{{{ inputs.{k.lower()} }}}}' for k in chunk]
        A += ['      run: ' + yq(PRINT.format(keys=' '.join('W' + k for k in chunk), p=''))]
    aids = list(acts)
    for c in range(0, len(aids), 15):
        chunk = aids[c:c + 15]
        A += ['    - shell: bash', '      env:']
        A += [f'        {k}: {yq("=${{ " + acts[k][1] + " }}")}' for k in chunk]
        A += ['      run: ' + yq(PRINT.format(keys=' '.join(chunk), p=''))]
    for k, e in ACT_GATES:
        A += ['    - shell: bash', f'      if: {yq(e)}', f'      run: echo "DIFF::act.if.{k}=ran"']
    with open(os.path.join(fx, '.github', 'actions', 'vr', 'action.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(A) + '\n')
    with open(os.path.join(fx, 'difftest.json'), 'w') as f:
        json.dump({'lci_args': ['--parallel', '1']}, f)
    with open(os.path.join(fx, 'README.md'), 'w', newline='\n') as f:
        f.write('VR fuzz fixture (whole-context rewrites). Generated by findings/vr_gen.py.\n')
    allc = dict(cases)
    allc.update(acts)
    allc.update({'W' + k: [cases[k][0] + '-with', cases[k][1]] for k in wids})
    with open(os.path.join(ROOT, 'findings', 'vr_cases_gen1.json'), 'w', encoding='utf-8') as f:
        json.dump(allc, f, indent=0)
    print(name, len(cases), len(acts))


if __name__ == '__main__':
    main()
