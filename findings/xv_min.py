"""XV: write the minimal fixtures (one workflow each, ubuntu + windows legs). python findings/xv_min.py"""
import os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def wf(name, top='', job='', step_extra=''):
    s = f'name: {name}\non: push\n' + (top + '\n' if top else '') + 'jobs:\n  j:\n'
    s += '    strategy:\n      fail-fast: false\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
    s += '    runs-on: ${{ matrix.os }}\n' + ''.join('    ' + l + '\n' for l in job.split('\n') if job)
    s += '    steps:\n' + step_extra
    s += f'      - run: echo "DIFF::{name}_${{{{ matrix.os }}}}=ran"\n        shell: bash\n'
    return s


CASES = {
    'xv-min-permexpr': wf('permexpr', top="permissions:\n  contents: read\n  drives: ${{ 'read' }}"),
    'xv-min-nullconc': wf('nullconc', top='concurrency: ~'),
    'xv-min-runname': wf('runname', top="run-name: \"${{ fromJSON('[1]') }}\""),
    'xv-min-concgroup': wf('concgroup', job='concurrency: ${{ null }}'),
    'xv-min-concqueue': wf('concqueue', top='concurrency:\n  group: xv-min-concqueue-${{ github.sha }}\n  queue: single'),
    'xv-min-litexpr': wf('litexpr', step_extra="      - timeout-minutes: ${{ '5' }}\n        run: echo step-with-literal-timeout\n        shell: bash\n"),
    'xv-min-envlen': wf('envlen', job='environment: xv-min-' + 'L' * (256 - 7)),
}

for name, text in CASES.items():
    d = os.path.join(ROOT, 'fixtures', name)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    open(os.path.join(d, 'README.md'), 'w').write(f'# {name}\n\nXV minimal case.\n')
    open(os.path.join(d, '.github', 'workflows', 'ci.yml'), 'w', newline='\n').write(text)
    print(name)
