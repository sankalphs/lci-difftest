#!/usr/bin/env python3
"""TK: write fixtures/tk-load (one workflow file per id/name load case)."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures', 'tk-load')
WF = os.path.join(FX, '.github', 'workflows')

HEAD = 'name: {n}\non: push\njobs:\n'


def job(jid, extra='', steps=None, key=None):
    key = key or jid
    steps = steps or [f'      - run: echo "DIFF::{{f}}_{safe(jid)}=${{{{ github.job }}}}|$GITHUB_JOB"']
    return f'  {key}:\n    runs-on: ubuntu-latest\n{extra}    steps:\n' + '\n'.join(steps) + '\n'


def safe(s):
    return ''.join(c if c.isalnum() or c in '_-' else '_' for c in s)


CASES = {}
# Step ids
CASES['l01-sid-dunder'] = job('a', steps=['      - id: __x\n        run: echo "DIFF::{f}=${{ github.action }}"'])
CASES['l02-sid-dunder-run'] = job('a', steps=[
    '      - id: __run\n        run: echo "DIFF::{f}_1=${{ github.action }}"',
    '      - run: echo "DIFF::{f}_2=${{ github.action }}"'])
CASES['l03-sid-under'] = job('a', steps=[
    '      - id: _\n        run: echo "DIFF::{f}_1=${{ github.action }}" && echo "o=1" >> "$GITHUB_OUTPUT"',
    '      - id: _x\n        run: echo "DIFF::{f}_2=${{ github.action }}|${{ steps._.outputs.o }}"'])
CASES['l04-sid-dunder-upper'] = job('a', steps=['      - id: __RUN_2\n        run: echo "DIFF::{f}=${{ github.action }}"'])
CASES['l05-sid-dunder-composite'] = job('a', steps=['      - uses: actions/checkout@v4',
                                                    '      - uses: ./.github/actions/cdu'])
# Job ids
CASES['l06-jid-dunder'] = job('__x')
CASES['l07-jid-case'] = job('Build') + job('build')
CASES['l08-jid-keywords'] = ''.join(job(k) for k in
                                    ['if', 'needs', 'jobs', 'steps', 'uses', 'with', 'name', 'env', 'github',
                                     'secrets', 'matrix', 'strategy', 'runs-on', 'on', 'push', 'job'])
CASES['l09-jid-quoted-scalars'] = (job('true', key="'true'") + job('null', key="'null'") + job('yes', key="'yes'"))
CASES['l10-jid-plain-true'] = job('true')
CASES['l11-jid-plain-yes'] = job('yes') + job('on2', key='off') + job('No')
CASES['l12-needs-dupcase'] = job('a') + job('b', extra='    needs: [a, A]\n')
CASES['l13-needs-dup'] = job('a') + job('b', extra='    needs: [a, a]\n')
CASES['l14-needs-selfcase'] = job('a') + job('b', extra='    needs: [a, B]\n')
CASES['l15-jid-dunder-only'] = job('__')
# Names
CASES['l16-jname-empty'] = job('a', extra="    name: ''\n")
CASES['l17-sname-empty'] = job('a', steps=["      - name: ''\n        run: echo \"DIFF::{f}=${{ github.action }}\""])
CASES['l18-jname-nl'] = job('a', extra='    name: "line1\\nline2"\n')
CASES['l19-sname-nl'] = job('a', steps=['      - name: "s1\\ns2"\n        run: echo "DIFF::{f}=ok"'])
CASES['l20-jname-secrets'] = job('a', extra="    name: n-${{ secrets.TK_NONE }}\n")
CASES['l21-jname-env'] = 'env:\n  TKV: v\n' and job('a', extra="    name: n-${{ env.TKV }}\n")
CASES['l22-sname-secrets'] = job('a', steps=['      - name: s-${{ secrets.TK_NONE }}-x\n        run: echo "DIFF::{f}=ok"'])
CASES['l23-jname-steps'] = job('a', extra="    name: n-${{ steps.x.outcome }}\n")


def main():
    os.makedirs(WF, exist_ok=True)
    for f in os.listdir(WF):
        os.remove(os.path.join(WF, f))
    for name, body in CASES.items():
        top = HEAD.format(n=name)
        if name == 'l21-jname-env':
            top = f'name: {name}\non: push\nenv:\n  TKV: v\njobs:\n'
        text = top + body.replace('{f}', name.split('-')[0])
        open(os.path.join(WF, name + '.yml'), 'w', newline='\n').write(text)
    act = os.path.join(FX, '.github', 'actions', 'cdu')
    os.makedirs(act, exist_ok=True)
    open(os.path.join(act, 'action.yml'), 'w', newline='\n').write(
        "name: cdu\ndescription: composite with a __ inner step id\nruns:\n  using: composite\n  steps:\n"
        "    - id: __inner\n      shell: bash\n      run: echo \"DIFF::l05=${{ github.action }}\"\n")
    print(len(CASES), 'files')


if __name__ == '__main__':
    main()
