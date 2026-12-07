"""XW hand cases: python findings/xw_hand.py <fixture>

Writes fixtures/<fixture> with the node actions of xw_gen, a few special composites and
workflow files h1..h3 (one job per case). Markers as in xw_gen.
"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xw_gen as G  # noqa: E402

ROOT = G.ROOT
C = G.COMPACT


def step(case, sid, extra=(), fail=False, body_extra=(), env=()):
    lines = [f'      - name: {sid}', f'        id: {sid}']
    lines += ['        ' + x for x in extra]
    body = list(body_extra) + [f'echo "DIFF::{case}.{sid}=ran|$JS|{C}"'] + (['exit 1'] if fail else [])
    lines += ['        env:', '          JS: ${{ job.status }}', '          S: ${{ toJSON(steps) }}'] + ['          ' + x for x in env] + ['        run: |']
    lines += ['          ' + b for b in body]
    return lines


def node(case, sid, act, extra=(), w=()):
    lines = [f'      - name: {sid}', f'        id: {sid}'] + ['        ' + x for x in extra]
    lines += [f'        uses: ./.github/actions/{act}', '        with:', f'          tag: {case}.{sid}',
              '          status: ${{ job.status }}', '          steps: ${{ toJSON(steps) }}']
    lines += ['          ' + x for x in w]
    return lines


def comp(case, sid, act, extra=()):
    return [f'      - name: {sid}', f'        id: {sid}'] + ['        ' + x for x in extra] + [
        f'        uses: ./.github/actions/{act}', '        with:', f'          tag: {case}.{sid}']


def job(case, steps):
    lines = [f'  {case}:', '    runs-on: ubuntu-latest', '    defaults: {run: {shell: bash}}', '    steps:',
             '      - uses: actions/checkout@v4']
    for s in steps:
        lines += s
    lines += ['      - name: end', '        if: always()', '        env:', '          JS: ${{ job.status }}',
              '          S: ${{ toJSON(steps) }}', f'        run: echo "DIFF::{case}.end=$JS|{C}"']
    return lines


def inner(sid, extra=(), fail=False, out=None):
    body = [f'echo "DIFF::${{{{ inputs.tag }}}}.{sid}=ran|$JS|{C}"']
    if out:
        body.append(f'echo "{out}" >> "$GITHUB_OUTPUT"')
    if fail:
        body.append('exit 1')
    return [f'    - id: {sid}'] + ['      ' + x for x in extra] + [
        '      shell: bash', '      env:', '        JS: ${{ job.status }}', '        S: ${{ toJSON(steps) }}',
        '      run: |'] + ['        ' + b for b in body]


def composite(name, outputs, steps):
    lines = [f'name: {name}', 'inputs:', '  tag: {required: true}', 'outputs:']
    lines += [f'  {k}: {{description: d, value: "{v}"}}' for k, v in outputs.items()]
    lines += ['runs:', '  using: composite', '  steps:']
    for s in steps:
        lines += s
    return '\n'.join(lines) + '\n'


COMPS = {
    # outputs after an inner failure
    'cout': composite('cout', {
        'o0': '${{ steps.i0.outputs.v }}', 'o1': '${{ steps.i1.outputs.v }}', 'o2': '${{ steps.i2.outputs.v }}',
        'oc': '${{ steps.i1.conclusion }}', 'oo': '${{ steps.i1.outcome }}', 'o2c': '${{ steps.i2.conclusion }}',
        'js': '${{ job.status }}', 'lit': 'lit'},
        [inner('i0', out='v=a'), inner('i1', out='v=b', fail=True), inner('i2', out='v=c'),
         inner('i3', ['if: always()'])]),
    # status functions inside a composite (outer failure before it, or not)
    'cstat': composite('cstat', {'js': '${{ job.status }}'}, [
        inner('i0'), inner('i1', ['if: failure()']), inner('i2', ['if: always()']), inner('i3', ['if: success()']),
        inner('i4', ["if: job.status == 'failure'"]), inner('i5', ['if: cancelled()']),
        inner('i6', ["if: always() && job.status == 'failure'"])]),
    # inner failure, then status functions
    'cstat2': composite('cstat2', {'js': '${{ job.status }}'}, [
        inner('i0', fail=True), inner('i1'), inner('i2', ['if: failure()']), inner('i3', ['if: always()']),
        inner('i4', ['if: success()']), inner('i5', ["if: job.status == 'failure'"]),
        inner('i6', ["if: steps.i0.outcome == 'failure'"])]),
    # inner continue-on-error failure, then status functions
    'cstat3': composite('cstat3', {'js': '${{ job.status }}', 'c': '${{ steps.i0.conclusion }}'}, [
        inner('i0', ['continue-on-error: true'], fail=True), inner('i1'), inner('i2', ['if: failure()']),
        inner('i3', ["if: job.status == 'failure'"]), inner('i4', ["if: steps.i0.outcome == 'failure'"])]),
    # if: expression error inside a composite
    'cerr': composite('cerr', {'js': '${{ job.status }}'}, [
        inner('i0'), inner('i1', ["if: fromJSON('x') == 1"]), inner('i2'), inner('i3', ['if: always()'])]),
}

PERR = 'n-perr'


def h1():
    """if: errors and non-boolean if values."""
    J = []
    c = 'iferr'
    J += job(c, [step(c, 's1'), step(c, 's2', ["if: fromJSON(steps.s1.outcome) == 1"]), step(c, 's3'),
                 step(c, 's4', ['if: failure()']), step(c, 's5', ["if: steps.s2.outcome == 'failure'"])])
    c = 'iferr2'
    J += job(c, [step(c, 's1'), step(c, 's2', ['if: always() && fromJSON(steps.s1.outputs.none)',
                                               'continue-on-error: true']),
                 step(c, 's3'), step(c, 's4', ['if: failure()'])])
    c = 'iferr3'
    J += job(c, [step(c, 's1', fail=True), step(c, 's2', ["if: failure() && fromJSON('{') "]),
                 step(c, 's3', ['if: always()'])])
    c = 'ifval'
    vals = ["${{ 'false' }}", '${{ 0 }}', "${{ '0' }}", 'steps.s1.outputs.none', "${{ fromJSON('[]') }}",
            "${{ fromJSON('{}') }}",  '${{ null }}', "${{ 'x' == 'x' }}", "${{ fromJSON('0.0') }}",
            '${{ false }} && false', '${{ true }} && false', "'false'", 'success() && 0', "always() && ''"]
    J += job(c, [step(c, 's1')] + [step(c, f'v{i}', [f'if: {v}']) for i, v in enumerate(vals)])
    c = 'ifvalf'   # after a failure: does a truthy non-status if get implicit success()?
    J += job(c, [step(c, 's1', fail=True)] + [step(c, f'v{i}', [f'if: {v}']) for i, v in enumerate(
        ["${{ 'false' }}", "${{ true }}", "steps.s1.outcome == 'failure'", "${{ success() || true }}",
         "${{ always() }} && false", "${{ failure() }}"])])
    return J


def h2():
    """continue-on-error / env / with errors; post-if errors."""
    J = []
    c = 'coeerr'
    J += job(c, [step(c, 's1', ["continue-on-error: ${{ fromJSON('x') }}"], fail=True), step(c, 's2'),
                 step(c, 's3', ['if: failure()'])])
    c = 'coeerr2'
    J += job(c, [step(c, 's1', ["continue-on-error: ${{ fromJSON('x') }}"]), step(c, 's2'),
                 step(c, 's3', ['if: failure()'])])
    c = 'coeskip'   # continue-on-error expression on a skipped step
    J += job(c, [step(c, 's1', ['if: false', "continue-on-error: ${{ fromJSON('x') }}"], fail=True),
                 step(c, 's2')])
    c = 'enverr'
    J += job(c, [step(c, 's1', env=["X: ${{ fromJSON('x') }}"]), step(c, 's2'),
                 step(c, 's3', ['if: failure()'])])
    c = 'witherr'
    J += job(c, [node(c, 's1', 'n-alw', w=["fail: ${{ fromJSON('x') }}"]), step(c, 's2'),
                 step(c, 's3', ['if: failure()'])])
    c = 'witherrcoe'
    J += job(c, [node(c, 's1', 'n-alw', ['continue-on-error: true'], w=["fail: ${{ fromJSON('x') }}"]),
                 step(c, 's2'), step(c, 's3', ['if: failure()'])])
    c = 'perr'
    J += job(c, [node(c, 's1', PERR), step(c, 's2'), node(c, 's3', 'n-alw')])
    return J


def h4():
    """timeout-minutes expression error (own file: GitHub may refuse it at load)."""
    c = 'tmerr'
    return job(c, [step(c, 's1', ["timeout-minutes: ${{ fromJSON('x') }}"]), step(c, 's2'),
                   step(c, 's3', ['if: failure()'])])


def h3():
    """composites: outputs after failure, status scope."""
    J = []
    c = 'coutcoe'
    J += job(c, [comp(c, 'c', 'cout', ['continue-on-error: true']),
                 step(c, 's2')])
    c = 'coutfail'
    J += job(c, [comp(c, 'c', 'cout'), step(c, 's2', ['if: always()'])])
    c = 'cstatout'   # outer failure, composite under always()
    J += job(c, [step(c, 's1', fail=True), comp(c, 'c', 'cstat', ['if: always()']), step(c, 's3', ['if: always()'])])
    c = 'cstatok'
    J += job(c, [step(c, 's1'), comp(c, 'c', 'cstat'), step(c, 's3')])
    c = 'cstatcoe'  # outer continue-on-error failure before the composite
    J += job(c, [step(c, 's1', ['continue-on-error: true'], fail=True), comp(c, 'c', 'cstat'), step(c, 's3')])
    c = 'cstat2'
    J += job(c, [comp(c, 'c', 'cstat2'), step(c, 's2', ['if: always()']), step(c, 's3', ['if: failure()'])])
    c = 'cstat2coe'
    J += job(c, [comp(c, 'c', 'cstat2', ['continue-on-error: true']), step(c, 's2'),
                 step(c, 's3', ['if: failure()'])])
    c = 'cstat3'
    J += job(c, [comp(c, 'c', 'cstat3'), step(c, 's2'), step(c, 's3', ['if: failure()'])])
    c = 'cerr'
    J += job(c, [comp(c, 'c', 'cerr'), step(c, 's2', ['if: always()']), step(c, 's3', ['if: failure()'])])
    c = 'cerrcoe'
    J += job(c, [comp(c, 'c', 'cerr', ['continue-on-error: true']), step(c, 's2')])
    return J


def main():
    name = sys.argv[1]
    d = os.path.join(ROOT, 'fixtures', name)
    if os.path.exists(d):
        shutil.rmtree(d)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd)
    nodes = dict(G.NODE)
    nodes[PERR] = "fromJSON('x')"
    for a, pif in nodes.items():
        ad = os.path.join(d, '.github', 'actions', a)
        os.makedirs(ad)
        open(os.path.join(ad, 'action.yml'), 'w', newline='\n').write(G.node_yml(a, pif))
        open(os.path.join(ad, 'main.js'), 'w', newline='\n').write(G.MAIN_JS)
        open(os.path.join(ad, 'post.js'), 'w', newline='\n').write(G.POST_JS)
        if a == 'n-pre':
            open(os.path.join(ad, 'pre.js'), 'w', newline='\n').write(G.PRE_JS)
    for a, txt in COMPS.items():
        ad = os.path.join(d, '.github', 'actions', a)
        os.makedirs(ad)
        open(os.path.join(ad, 'action.yml'), 'w', newline='\n').write(txt)
    for fn, f in (('h1', h1), ('h2', h2), ('h3', h3), ('h4', h4)):
        open(os.path.join(wd, fn + '.yml'), 'w', newline='\n').write(
            '\n'.join([f'name: {fn}', 'on: push', 'jobs:'] + f()) + '\n')
    open(os.path.join(d, 'README.md'), 'w', newline='\n').write('XW hand cases\n')
    print('wrote', d)


if __name__ == '__main__':
    main()
