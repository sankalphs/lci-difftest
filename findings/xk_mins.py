"""XK minimal fixtures (ubuntu-latest; run on the Windows host with --os-policy all via xk_tool).

  python findings/xk_mins.py      write fixtures/xk-min-*
"""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def job(case, jid, needs=None, cond=None, run='true', runs_on='ubuntu-latest', extra=''):
    y = f'  {jid}:\n'
    if needs:
        y += f'    needs: [{", ".join(needs)}]\n'
    if cond:
        y += f'    if: {cond}\n'
    y += extra
    y += f'    runs-on: {runs_on}\n    steps:\n'
    y += ("      - shell: bash\n        env:\n          N: ${{ toJSON(needs) }}\n"
          f"        run: printf 'DIFF::{case}.{jid}.0.needs=%s\\n' \"$(printf '%s' \"$N\" | tr -d '\\r\\n')\"\n")
    y += f'      - shell: bash\n        run: {run}\n'
    return y


def call(jid, needs=None, cond=None, wf='_one.yml', with_=None):
    y = f'  {jid}:\n'
    if needs:
        y += f'    needs: [{", ".join(needs)}]\n'
    if cond:
        y += f'    if: {cond}\n'
    y += f'    uses: ./.github/workflows/{wf}\n'
    if with_:
        y += '    with:\n' + ''.join(f'      {k}: {v}\n' for k, v in with_.items())
    return y


ONE = '''name: one
on:
  workflow_call:
    inputs:
      fail: {type: boolean, default: false}
    outputs:
      o:
        value: ${{ jobs.inner.outputs.o }}
jobs:
  inner:
    runs-on: ubuntu-latest
    outputs:
      o: ${{ steps.s.outputs.o }}
    steps:
      - id: s
        shell: bash
        run: |
          echo "o=x" >> "$GITHUB_OUTPUT"
          if [ "${{ inputs.fail }}" = "true" ]; then exit 1; fi
'''


def write(name, files):
    d = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(d, ignore_errors=True)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd)
    for f, body in files.items():
        open(os.path.join(wd, f), 'w', newline='\n', encoding='utf-8').write(body)
    open(os.path.join(d, 'README.md'), 'w').write(f'{name}: findings/xk_mins.py\n')
    json.dump({'lci_args': ['--os-policy', 'all']}, open(os.path.join(d, 'difftest.json'), 'w'))


def wf(case, body):
    return f'name: {case}\non: push\njobs:\n{body}'


def main():
    # 1. status functions do not look past a reusable-workflow call
    write('xk-min-callanc', {
        '_one.yml': ONE,
        # failed ancestor above a passing call: failure() true / implicit success() false on GitHub
        'c1.yml': wf('c1', job('c1', 'a', run='exit 1') + call('k', ['a'], '${{ always() }}')
                     + job('c1', 'd', ['k'], '${{ failure() }}') + job('c1', 'e', ['k'])
                     + job('c1', 'f', ['k'], '${{ !failure() }}')),
        # skipped ancestor above a passing call: implicit success() false on GitHub
        'c2.yml': wf('c2', job('c2', 'a', cond='false') + call('k', ['a'], '${{ always() }}')
                     + job('c2', 'e', ['k']) + job('c2', 'f', ['k'], '${{ success() }}')),
        # control: the same with a plain job in the middle
        'c3.yml': wf('c3', job('c3', 'a', run='exit 1') + job('c3', 'k', ['a'], '${{ always() }}')
                     + job('c3', 'd', ['k'], '${{ failure() }}') + job('c3', 'e', ['k'])),
    })
    # 2. a job behind plan-skipped needs starts before its other ancestors finish
    write('xk-min-earlyskip', {
        'e1.yml': wf('e1', job('e1', 'a', run='sleep 15; exit 1') + job('e1', 's', ['a'], 'false')
                     + job('e1', 'c', ['s'], '${{ failure() }}') + job('e1', 'd', ['s'], '${{ !failure() }}')),
        # passing slow ancestor: always() job reads nothing wrong, but success() of a cancelled-free chain
        'e2.yml': wf('e2', job('e2', 'a', run='sleep 15') + job('e2', 's', ['a'], 'false')
                     + job('e2', 't', ['s'], '${{ always() }}')
                     + job('e2', 'c', ['t'], '${{ needs.t.result == \'success\' }}')),
        # control: s skipped at run time (needs.a.result read at run time)
        'e3.yml': wf('e3', job('e3', 'a', run='sleep 15; exit 1')
                     + job('e3', 's', ['a'], "${{ needs.a.result == 'nope' }}")
                     + job('e3', 'c', ['s'], '${{ failure() }}') + job('e3', 'd', ['s'], '${{ !failure() }}')),
    })
    # 3. outputs of a call whose called job is skipped
    two = '''name: two
on:
  workflow_call:
    inputs:
      skip: {type: boolean, default: false}
      set: {type: boolean, default: true}
    outputs:
      o:
        value: ${{ jobs.inner.outputs.o }}
      q:
        value: ${{ jobs.other.outputs.q }}
jobs:
  inner:
    if: ${{ !inputs.skip }}
    runs-on: ubuntu-latest
    outputs:
      o: ${{ steps.s.outputs.o }}
    steps:
      - id: s
        shell: bash
        run: if [ "${{ inputs.set }}" = "true" ]; then echo "o=x" >> "$GITHUB_OUTPUT"; fi
  other:
    runs-on: ubuntu-latest
    outputs:
      q: ${{ steps.s.outputs.q }}
    steps:
      - id: s
        shell: bash
        run: echo "q=y" >> "$GITHUB_OUTPUT"
'''
    def dj(case):
        return job(case, 'd', ['k'], '${{ always() }}',
                   run=f"echo \"DIFF::{case}.d.o=[${{{{ needs.k.outputs.o }}}}][${{{{ needs.k.outputs.o == null }}}}][${{{{ toJSON(needs.k.outputs) }}}}]\" | tr -d '\\r\\n'; echo")
    write('xk-min-calloutskip', {
        '_two.yml': two, '_one.yml': ONE.replace('jobs:\n  inner:\n', 'jobs:\n  inner:\n    if: ${{ inputs.fail }}\n'),
        # inner skipped, other runs: call result success
        's1.yml': wf('s1', call('k', wf='_two.yml', with_={'skip': 'true'}) + dj('s1')),
        # only job skipped: call result skipped
        's2.yml': wf('s2', call('k', wf='_one.yml') + dj('s2')),
        # control: inner runs but sets no output
        's3.yml': wf('s3', call('k', wf='_two.yml', with_={'set': 'false'}) + dj('s3')),
        # control: call skipped by its caller's if: false
        's4.yml': wf('s4', call('k', cond='false', wf='_two.yml') + dj('s4')),
    })
    print('ok')


if __name__ == '__main__':
    main()
