#!/usr/bin/env python3
"""VR minimal fixtures and round-2 cases. Each fixture puts its cases in step env: (chunks of 20), step if: gates,
job if: jobs, with: of a local composite action, and env:/if: inside that action.

  python findings/vr_min.py

Writes fixtures/vr-min-ghwhole, vr-min-jobstar, vr-gen2 and findings/vr_cases_<name>.json.
"""
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FIELDS = ['event_name', 'sha', 'ref', 'ref_name', 'ref_type', 'repository', 'repository_owner', 'repositoryUrl',
          'run_id', 'run_number', 'run_attempt', 'retention_days', 'actor', 'triggering_actor', 'workflow', 'workflow_ref',
          'workflow_sha', 'workspace', 'action', 'action_path', 'action_ref', 'action_repository', 'job', 'head_ref',
          'base_ref', 'server_url', 'api_url', 'graphql_url', 'event_path', 'env', 'path', 'token', 'secret_source',
          'ref_protected', 'actor_id', 'repository_id', 'repository_owner_id', 'job_workflow_sha', 'output', 'state',
          'step_summary']

FX = {
    'vr-min-ghwhole': {
        'env': [
            ('M0', "github.event == github.event"),                                     # control true
            ('M1', "github['event'] == github['event']"),                               # control true
            ('M2', "github['event'] == github.event"),
            ('M3', "github[format('{0}', 'event')] == github.event"),
            ('M4', "contains(github.*, github.event)"),
            ('M5', "github['event'].head_commit == github.event.head_commit"),
            ('M6', "contains(github.event.commits, github['event'].commits[0])"),
            ('M7', "fromJSON('[10,20]')[github['event'] == github.event]"),
        ],
        'if': [('g0', "github.event == github.event"), ('g1', "github['event'] == github.event"),
               ('g2', "contains(github.*, github.event)")],
        'job_if': [('j0', "github.event == github.event"), ('j1', "github['event'] == github.event"),
                   ('j2', "contains(github.*, github.event)")],
        'act_env': [('A0', "github.event == github.event"), ('A1', "github['event'] == github.event")],
        'act_if': "github['event'] == github.event",
    },
    'vr-min-jobstar': {
        'env': [
            ('J0', "contains(runner.*, runner.os)"),                                    # control true
            ('J1', "contains(job.*, 'success')"),
            ('J2', "contains(job.*, job.status)"),
            ('J3', "join(job.*.status, ',')"),
            ('J4', "job.*[0] == job.status"),
            ('J5', "fromJSON('[10,20]')[contains(job.*, 'success')]"),
        ],
        'if': [('g0', "contains(runner.*, runner.os)"), ('g1', "contains(job.*, 'success')")],
        'job_if': [],
        'act_env': [('A1', "contains(job.*, 'success')"), ('A3', "join(job.*.status, ',')")],
        'act_if': "contains(job.*, 'success')",
    },
    'vr-gen2': {
        'env': [(f'F{i:02d}', f"github['{f}'] == github.{f}") for i, f in enumerate(FIELDS)] +
               [(f'T{i:02d}', f"toJSON(github['{f}']) == toJSON(github.{f})") for i, f in enumerate(FIELDS)] +
               [('X00', "toJSON(github['event']) == toJSON(github.event)"),
                ('X01', "toJSON(github['event'].head_commit) == toJSON(github.event.head_commit)"),
                ('X02', "toJSON(github['event'].commits) == toJSON(github.event.commits)"),
                ('X03', "toJSON(github['event'].repository) == toJSON(github.event.repository)"),
                ('X04', "github[format('{0}', 'event')].ref == github.event.ref"),
                ('X05', "job['container'] == job.container"), ('X06', "job['services'] == job.services"),
                ('X07', "job[format('{0}', 'container')] == job.container"),
                ('X08', "github['event'].commits[0].distinct == github.event.commits[0].distinct"),
                ('X09', "join(github.*.ref, ',') == github.ref"),
                ('X10', "contains(github.*, github.workspace)"), ('X11', "contains(github.*, github.ref_protected)")],
        'if': [], 'job_if': [], 'act_env': [], 'act_if': None,
    },
}


def yq(s):
    return json.dumps(s, ensure_ascii=True)


PRINT = 'for k in {keys}; do v="${{!k}}"; v="${{v//$\'\\n\'/\\\\n}}"; echo "DIFF::{p}$k=[$v]"; done'
MAT = ['    strategy:', '      fail-fast: false', '      matrix:', '        os: [ubuntu-latest, windows-latest]',
       '    runs-on: ${{ matrix.os }}', '    defaults:', '      run:', '        shell: bash']


def build(name, spec):
    fx = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(fx, ignore_errors=True)
    os.makedirs(os.path.join(fx, '.github', 'workflows'))
    os.makedirs(os.path.join(fx, '.github', 'actions', 'vr'))
    env = spec['env']
    L = [f'name: {name}', 'on: push', 'jobs:', '  vr:'] + MAT + ['    steps:', '      - uses: actions/checkout@v4']
    for c in range(0, len(env), 20):
        chunk = env[c:c + 20]
        L += [f'      - name: values {c // 20}', '        env:']
        L += [f'          {k}: {yq("=${{ " + e + " }}")}' for k, e in chunk]
        L += ['        run: ' + yq(PRINT.format(keys=' '.join(k for k, _ in chunk), p=''))]
    for k, e in spec['if']:
        L += [f'      - name: gate {k}', f'        if: {yq(e)}', f'        run: echo "DIFF::if.{k}=ran"']
    if spec['act_if']:
        L += ['      - name: composite', '        uses: ./.github/actions/vr', '        with:']
        L += [f'          {k.lower()}: {yq("=${{ " + e + " }}")}' for k, e in env]
    for k, e in spec['job_if']:
        L += [f'  if-{k}:', f'    if: {yq(e)}'] + MAT + ['    steps:', f'      - run: echo "DIFF::job.{k}=ran"']
    L += ['  planted-red:', '    runs-on: ubuntu-latest', '    steps:', '      - run: exit 3']
    with open(os.path.join(fx, '.github', 'workflows', 'vr.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    if spec['act_if']:
        A = ['name: vr', 'description: vr cases', 'inputs:']
        for k, _ in env:
            A += [f'  {k.lower()}:', '    description: case', '    required: false']
        A += ['runs:', '  using: composite', '  steps:', '    - shell: bash', '      env:']
        A += [f'        W{k}: ${{{{ inputs.{k.lower()} }}}}' for k, _ in env]
        A += ['      run: ' + yq(PRINT.format(keys=' '.join('W' + k for k, _ in env), p=''))]
        A += ['    - shell: bash', '      env:']
        A += [f'        {k}: {yq("=${{ " + e + " }}")}' for k, e in spec['act_env']]
        A += ['      run: ' + yq(PRINT.format(keys=' '.join(k for k, _ in spec['act_env']), p='act.'))]
        A += ['    - shell: bash', f'      if: {yq(spec["act_if"])}', '      run: echo "DIFF::act.if=ran"']
        with open(os.path.join(fx, '.github', 'actions', 'vr', 'action.yml'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(A) + '\n')
    else:
        os.rmdir(os.path.join(fx, '.github', 'actions', 'vr'))
        os.rmdir(os.path.join(fx, '.github', 'actions'))
    with open(os.path.join(fx, 'difftest.json'), 'w') as f:
        json.dump({'lci_args': ['--parallel', '1']}, f)
    with open(os.path.join(fx, 'README.md'), 'w', newline='\n') as f:
        f.write(f'VR fixture {name}. Generated by findings/vr_min.py.\n')
    cases = {k: [name, e] for k, e in env}
    cases.update({'W' + k: [name + '-with', e] for k, e in env} if spec['act_if'] else {})
    cases.update({'act.' + k: [name + '-act', e] for k, e in spec['act_env']})
    with open(os.path.join(ROOT, 'findings', f'vr_cases_{name}.json'), 'w', encoding='utf-8') as f:
        json.dump(cases, f, indent=0)
    return name


if __name__ == '__main__':
    print(' '.join(build(k, s) for k, s in FX.items()))
