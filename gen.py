"""Generates the workflows of ul-nodeenv. Run from this folder: python gen.py"""
import os

ALLOW = 'ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION'
FORCE = 'FORCE_JAVASCRIPT_ACTIONS_TO_NODE24'
VERS = ['12', '16', '20', '24']


def job(name, job_env=None, step_env=None, envfile=None):
    out = [f'  {name}:',
           "    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }",
           '    runs-on: ${{ matrix.os }}']
    if job_env:
        out.append('    env: { ' + ', '.join(f"{k}: '{v}'" for k, v in job_env.items()) + ' }')
    out.append('    steps:')
    out.append('      - uses: actions/checkout@v4')
    if envfile:
        out.append('      - shell: bash')
        out.append(f'        run: echo "{envfile}" >> "$GITHUB_ENV"')
    for v in VERS:
        env = {'UL_CASE': f'{name}.v{v}'}
        env.update(step_env or {})
        out.append(f'      - id: v{v}')
        out.append('        continue-on-error: true')
        out.append(f'        uses: ./.github/actions/v{v}')
        out.append('        env: { ' + ', '.join(f"{k}: '{val}'" for k, val in env.items()) + ' }')
    out.append('      - if: always()')
    out.append('        shell: bash')
    lines = ' && '.join(f'echo "DIFF::{name}.v{v}.outcome=${{{{ steps.v{v}.outcome }}}}"' for v in VERS)
    out.append(f'        run: {lines}')
    return '\n'.join(out)


jobs = [
    job('none'),
    job('jobenv', job_env={ALLOW: 'true'}),
    job('stepenv', step_env={ALLOW: 'true'}),
    job('envfile', envfile=f'{ALLOW}=true'),
    job('force', job_env={FORCE: 'true'}),
    job('both', job_env={ALLOW: 'true', FORCE: 'true'}),
    job('forcefalse', job_env={FORCE: 'false'}),
]
with open('.github/workflows/env.yml', 'w', newline='\n') as f:
    f.write('name: env\non: push\njobs:\n' + '\n'.join(jobs) + '\n')
with open('.github/workflows/envwf.yml', 'w', newline='\n') as f:
    f.write(f"name: envwf\non: push\nenv: {{ {ALLOW}: 'true' }}\njobs:\n" + job('wf') + '\n')
