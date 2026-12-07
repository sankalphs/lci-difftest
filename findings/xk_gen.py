"""XK: differential fuzz of the job graph and status propagation.

  python findings/xk_gen.py <fixture> [seed] [nrandom]     write fixtures/<fixture>

One case per workflow file (own run conclusion, own lci exit code). Hand cases h*.yml,
seeded random DAGs r*.yml (3-8 jobs). Every job prints (runs-on: ubuntu-latest only):
  DIFF::<case>.<job>.<leg>.needs=<toJSON(needs)>   (first step, if: always())
  DIFF::<case>.<job>.<leg>.s<k>=ran:<job.status>   (each body step that runs)
  DIFF::<case>.<job>.<leg>.end=<job.status>|<outcome>/<conclusion> per body step
Called workflows: _called.yml (inner + after), _called_one.yml (inner only); they print
  DIFF::<tag>.inner=..., DIFF::<tag>.after=<toJSON(needs)>.
"""
import os, random, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CALLED = r'''name: called
on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
      fail: {type: boolean, default: false}
      skip: {type: boolean, default: false}
      coe: {type: boolean, default: false}
    outputs:
      o:
        value: ${{ jobs.inner.outputs.o }}
      r:
        value: ${{ jobs.after.outputs.r }}
jobs:
  inner:
    if: ${{ !inputs.skip }}
    continue-on-error: ${{ inputs.coe }}
    runs-on: ubuntu-latest
    outputs:
      o: ${{ steps.out.outputs.o }}
    steps:
      - id: out
        shell: bash
        run: echo "o=call-${{ inputs.tag }}" >> "$GITHUB_OUTPUT"
      - shell: bash
        run: |
          echo "DIFF::${{ inputs.tag }}.inner=${{ job.status }}"
          if [ "${{ inputs.fail }}" = "true" ]; then exit 1; fi
  after:
    needs: inner
    if: ${{ always() }}
    runs-on: ubuntu-latest
    outputs:
      r: ${{ steps.r.outputs.r }}
    steps:
      - id: r
        shell: bash
        env:
          N: ${{ toJSON(needs) }}
        run: |
          printf 'DIFF::%s.after=%s\n' "${{ inputs.tag }}" "$(printf '%s' "$N" | tr -d '\r\n')"
          echo "r=${{ needs.inner.result }}" >> "$GITHUB_OUTPUT"
'''

CALLED_ONE = r'''name: called_one
on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
      fail: {type: boolean, default: false}
      skip: {type: boolean, default: false}
      coe: {type: boolean, default: false}
    outputs:
      o:
        value: ${{ jobs.inner.outputs.o }}
jobs:
  inner:
    if: ${{ !inputs.skip }}
    continue-on-error: ${{ inputs.coe }}
    runs-on: ubuntu-latest
    outputs:
      o: ${{ steps.out.outputs.o }}
    steps:
      - id: out
        shell: bash
        run: echo "o=call-${{ inputs.tag }}" >> "$GITHUB_OUTPUT"
      - shell: bash
        run: |
          echo "DIFF::${{ inputs.tag }}.inner=${{ job.status }}"
          if [ "${{ inputs.fail }}" = "true" ]; then exit 1; fi
'''


def key(case, job, what):
    return f'{case}.{job}.${{{{ strategy.job-index }}}}.{what}'


def needs_step(case, job):
    return (f"      - name: n\n        if: ${{{{ always() }}}}\n        shell: bash\n"
            f"        env:\n          N: ${{{{ toJSON(needs) }}}}\n"
            f"        run: printf 'DIFF::%s=%s\\n' \"{key(case, job, 'needs')}\" "
            f"\"$(printf '%s' \"$N\" | tr -d '\\r\\n')\"\n")


def body_step(case, job, k, kind):
    """kind: pass | fail | failcoe | mfail:<v> | mfailcoe:<v> | if:<expr> | out"""
    sid = f's{k}'
    mk = f'echo "DIFF::{key(case, job, sid)}=ran:${{{{ job.status }}}}"'
    head = f'      - id: {sid}\n        shell: bash\n'
    if kind == 'pass':
        return head + f'        run: {mk}\n'
    if kind == 'fail':
        return head + f'        run: |\n          {mk}\n          exit 1\n'
    if kind == 'failcoe':
        return head + f'        continue-on-error: true\n        run: |\n          {mk}\n          exit 3\n'
    if kind.startswith('mfail'):
        v = kind.split(':', 1)[1]
        coe = '        continue-on-error: true\n' if kind.startswith('mfailcoe') else ''
        return head + coe + (f'        run: |\n          {mk}\n'
                             f'          if [ "${{{{ matrix.v }}}}" = "{v}" ]; then exit 1; fi\n')
    if kind.startswith('if:'):
        expr = kind[3:]
        return head + f'        if: {expr}\n        run: {mk}\n'
    if kind == 'out2':  # second output written late (after possible failures)
        return head + f'        run: |\n          {mk}\n          echo "p=p-{job}" >> "$GITHUB_OUTPUT"\n'
    raise ValueError(kind)


def end_step(case, job, nsteps):
    parts = '|'.join(f'${{{{ steps.s{k}.outcome }}}}/${{{{ steps.s{k}.conclusion }}}}' for k in range(nsteps))
    return (f'      - name: end\n        if: ${{{{ always() }}}}\n        shell: bash\n'
            f'        run: echo "DIFF::{key(case, job, "end")}=${{{{ job.status }}}}|{parts}"\n')


def job_yaml(case, j):
    """j: dict(id, needs, if, coe, matrix, ff, maxp, steps, call)"""
    y = f'  {j["id"]}:\n'
    if j.get('needs'):
        y += f'    needs: [{", ".join(j["needs"])}]\n'
    if j.get('if') is not None:
        y += f'    if: {j["if"]}\n'
    if j.get('call'):
        c = j['call']
        y += f'    uses: ./.github/workflows/_{c["wf"]}.yml\n    with:\n      tag: {case}.{j["id"]}\n'
        for k in ('fail', 'skip', 'coe'):
            if c.get(k):
                y += f'      {k}: true\n'
        return y
    if j.get('coe') is not None:
        y += f'    continue-on-error: {j["coe"]}\n'
    if j.get('matrix'):
        y += '    strategy:\n'
        if j.get('ff') is not None:
            y += f'      fail-fast: {j["ff"]}\n'
        if j.get('maxp'):
            y += f'      max-parallel: {j["maxp"]}\n'
        y += f'      matrix:\n        v: [{", ".join(map(str, j["matrix"]))}]\n'
    y += '    runs-on: ubuntu-latest\n'
    y += f'    outputs:\n      o: ${{{{ steps.out.outputs.o }}}}\n      p: ${{{{ steps.s{len(j["steps"]) - 1}.outputs.p }}}}\n'
    y += '    steps:\n'
    y += needs_step(case, j['id'])
    y += f'      - id: out\n        shell: bash\n        run: echo "o=o-{j["id"]}" >> "$GITHUB_OUTPUT"\n'
    steps = list(j['steps'])
    for k, s in enumerate(steps):
        y += body_step(case, j['id'], k, s)
    y += end_step(case, j['id'], len(steps))
    return y


def wf(case, jobs):
    return f'name: {case}\non: push\njobs:\n' + ''.join(job_yaml(case, j) for j in jobs)


def J(id, steps=('pass',), **kw):
    steps = list(steps)
    if steps[-1] != 'out2':
        steps.append('out2')
    return dict(id=id, steps=steps, **kw)


def C(id, wfname='called', **kw):
    call = {k: kw.pop(k) for k in ('fail', 'skip', 'coe') if k in kw}
    call['wf'] = wfname
    return dict(id=id, call=call, **kw)


A = '${{ always() }}'
F = '${{ failure() }}'
S = '${{ success() }}'
CN = '${{ cancelled() }}'
NC = '${{ !cancelled() }}'


def hand():
    h = {}
    # transitive ancestors: A fails, B always() passes, C needs B only
    h['h01'] = [J('a', ['fail']), J('b', needs=['a'], **{'if': A}), J('c', needs=['b']),
                J('d', needs=['b'], **{'if': F}), J('e', needs=['b'], **{'if': S})]
    # same with A skipped by if: false
    h['h02'] = [J('a', **{'if': 'false'}), J('b', needs=['a'], **{'if': A}), J('c', needs=['b']),
                J('d', needs=['b'], **{'if': F}), J('e', needs=['b'], **{'if': "${{ !failure() }}"})]
    # job continue-on-error true that fails
    h['h03'] = [J('a', ['fail'], coe='true'), J('b', needs=['a']), J('c', needs=['a'], **{'if': F}),
                J('d', needs=['a'], **{'if': "${{ needs.a.result == 'failure' }}"}),
                J('e', needs=['a'], **{'if': "${{ always() && needs.a.result == 'success' }}"})]
    # contains(needs.*.result, 'failure'): one skipped, one failed
    h['h04'] = [J('a', **{'if': 'false'}), J('b', ['fail']),
                J('c', needs=['a', 'b'], **{'if': "${{ contains(needs.*.result, 'failure') }}"}),
                J('d', needs=['a', 'b'], **{'if': "${{ contains(needs.*.result, 'skipped') }}"}),
                J('e', needs=['a', 'b'], **{'if': "${{ always() && contains(needs.*.result, 'skipped') }}"})]
    # failed call, failure() after it, outputs downstream
    h['h05'] = [C('k', fail=True), J('d', needs=['k'], **{'if': F}), J('e', needs=['k'], **{'if': A}),
                J('f', needs=['k'])]
    # call skipped by caller if: false; outputs downstream
    h['h06'] = [J('a'), C('k', needs=['a'], **{'if': 'false'}), J('d', needs=['k'], **{'if': A}),
                J('e', needs=['k'])]
    # inner job skipped by input (one-job called workflow); downstream
    h['h07'] = [C('k', 'called_one', skip=True), J('d', needs=['k'], **{'if': A}), J('e', needs=['k']),
                J('f', needs=['k'], **{'if': "${{ needs.k.result == 'skipped' }}"})]
    # inner job skipped, called workflow with an always() second job
    h['h08'] = [C('k', skip=True), J('d', needs=['k'], **{'if': A}), J('e', needs=['k'])]
    # called job fails with continue-on-error
    h['h09'] = [C('k', 'called_one', fail=True, coe=True), J('d', needs=['k'], **{'if': A}),
                J('e', needs=['k']), J('f', needs=['k'], **{'if': F})]
    # matrix fail-fast true, max-parallel 1, leg 1 fails first
    h['h10'] = [J('m', ['mfail:1'], matrix=[1, 2, 3], ff='true', maxp=1),
                J('d', needs=['m'], **{'if': A}), J('e', needs=['m'], **{'if': CN}),
                J('f', needs=['m'], **{'if': "${{ needs.m.result == 'cancelled' }}"})]
    # matrix fail-fast false, failing leg tolerated by job coe expression
    h['h11'] = [J('m', ['mfail:2'], matrix=[1, 2, 3], ff='false', coe='${{ matrix.v == 2 }}'),
                J('d', needs=['m'], **{'if': A}), J('e', needs=['m']), J('f', needs=['m'], **{'if': F})]
    # coe on a non-failing leg only
    h['h12'] = [J('m', ['mfail:2'], matrix=[1, 2, 3], ff='false', coe='${{ matrix.v == 1 }}'),
                J('d', needs=['m'], **{'if': A}), J('e', needs=['m'])]
    # fail-fast true, failing leg tolerated, max-parallel 1: do the later legs run?
    h['h13'] = [J('m', ['mfail:1'], matrix=[1, 2, 3], ff='true', maxp=1, coe='${{ matrix.v == 1 }}'),
                J('d', needs=['m'], **{'if': A}), J('e', needs=['m'])]
    # step continue-on-error then failure()/success() steps
    h['h14'] = [J('a', ['failcoe', 'if:' + F, 'if:' + S, 'if:${{ steps.s0.outcome == \'failure\' }}']),
                J('b', needs=['a'])]
    # chain: A fails, B (no if) skipped, C if failure() needs B only
    h['h15'] = [J('a', ['fail']), J('b', needs=['a']), J('c', needs=['b'], **{'if': F}),
                J('d', needs=['b'], **{'if': A}), J('e', needs=['c', 'd'])]
    # A skipped; B if success(); C if !failure(); D if !cancelled()
    h['h16'] = [J('a', **{'if': 'false'}), J('b', needs=['a'], **{'if': S}),
                J('c', needs=['a'], **{'if': '${{ !failure() }}'}), J('d', needs=['a'], **{'if': NC}),
                J('e', needs=['a'], **{'if': "${{ needs.a.result == 'skipped' }}"})]
    # deep chain with failure in the middle and always() at the end
    h['h17'] = [J('a'), J('b', needs=['a']), J('c', ['fail'], needs=['b']), J('d', needs=['c'], **{'if': A}),
                J('e', needs=['d']), J('f', needs=['e'], **{'if': '${{ success() || failure() }}'}),
                J('g', needs=['f'], **{'if': F})]
    # failure() in a job that fails and is coe, failure step in a job with always() steps
    h['h18'] = [J('a', ['fail', 'if:' + F, 'if:' + A, 'if:' + CN, 'if:' + NC]),
                J('b', ['failcoe', 'fail', 'if:' + F], needs=['a'], **{'if': A}, coe='true'),
                J('c', needs=['b'], **{'if': F}), J('d', needs=['b'])]
    # fail-fast true without max-parallel: needed matrix job, one leg fails at once, others sleep
    h['h19'] = [J('m', ['mfail:2'], matrix=[1, 2], ff='true'),
                J('d', needs=['m'], **{'if': A}), J('e', needs=['m'], **{'if': F})]
    # needed matrix job with one failing leg (fail-fast false), success()/failure() downstream
    h['h20'] = [J('m', ['mfail:3'], matrix=[1, 2, 3], ff='false'), J('d', needs=['m']),
                J('e', needs=['m'], **{'if': F}), J('f', needs=['m'], **{'if': "${{ needs.m.outputs.o }}"})]
    # caller if: failure() after a called job failing, caller always() chain
    h['h21'] = [J('a'), C('k', needs=['a'], fail=True), C('k2', needs=['k'], **{'if': F}),
                J('d', needs=['k2'], **{'if': A})]
    # call skipped because a needed job failed (no if); outputs
    h['h22'] = [J('a', ['fail']), C('k', needs=['a']), J('d', needs=['k'], **{'if': A}),
                C('k3', 'called_one', needs=['k'], **{'if': A})]
    # step if with status functions inside a coe job that fails: job.status in end
    h['h23'] = [J('a', ['pass', 'fail', 'if:' + S, 'if:${{ failure() && steps.s1.conclusion == \'failure\' }}'],
                  coe='true'), J('b', needs=['a'], **{'if': '${{ needs.a.result }}'})]
    return h


IFS_NONE = [None, None, None, A, S, F, NC, CN, "${{ github.event_name == 'push' }}", 'false', 'success()',
            'failure()', 'always()']
IFS_X = ["${{ needs.X.result == 'skipped' }}", "${{ needs.X.result == 'failure' }}",
         "${{ needs.X.result != 'success' }}", "${{ always() && needs.X.result == 'success' }}",
         "${{ failure() || needs.X.result == 'skipped' }}", "${{ needs.X.outputs.o == '' }}",
         "${{ always() && needs.X.outputs.o != '' }}", "${{ always() && needs.X.outputs.p == '' }}",
         "${{ needs.X.result == 'success' || needs.X.result == 'skipped' }}",
         "${{ !cancelled() && needs.X.result != 'failure' }}"]
IFS_ALL = ["${{ contains(needs.*.result, 'failure') }}", "${{ contains(needs.*.result, 'skipped') }}",
           "${{ !cancelled() && !failure() }}", '${{ success() || failure() }}', '${{ !failure() }}',
           "${{ always() && !contains(needs.*.result, 'cancelled') }}",
           "${{ always() && !contains(needs.*.result, 'failure') }}",
           "${{ !contains(needs.*.result, 'failure') }}", '${{ failure() && !cancelled() }}',
           "${{ cancelled() || failure() }}"]
STEP_IFS = ['if:' + F, 'if:' + A, 'if:' + S, 'if:' + CN, 'if:' + NC, 'if:${{ !failure() }}',
            "if:${{ failure() && steps.s0.outcome == 'failure' }}", "if:${{ steps.s0.conclusion == 'success' }}"]


def rand_case(rnd):
    n = rnd.randint(3, 8)
    jobs = []
    ids = [f'j{i}' for i in range(n)]
    for i, jid in enumerate(ids):
        prev = ids[:i]
        k = 0 if not prev else min(len(prev), rnd.choice([1, 1, 1, 2, 2, 3]))
        if prev and rnd.random() < 0.6:  # bias to recent jobs: chains/diamonds
            pool = prev[-3:]
            k = min(k, len(pool))
            needs = rnd.sample(pool, k)
        else:
            needs = rnd.sample(prev, k) if prev else []
        r = rnd.random()
        if needs:
            if r < 0.25:
                cond = rnd.choice(IFS_NONE)
            elif r < 0.6:
                cond = rnd.choice(IFS_X).replace('X', rnd.choice(needs))
            elif r < 0.85:
                cond = rnd.choice(IFS_ALL)
            else:
                cond = None
        else:
            cond = rnd.choice([None, None, None, None, 'false', A, "${{ github.ref_type == 'branch' }}"])
        kind = rnd.random()
        kw = {'needs': needs}
        if cond is not None:
            kw['if'] = cond
        if kind < 0.15:
            wfname = rnd.choice(['called', 'called_one'])
            fl = {}
            if rnd.random() < 0.45:
                fl['fail'] = True
            if rnd.random() < 0.15:
                fl['skip'] = True
            if rnd.random() < 0.2:
                fl['coe'] = True
            jobs.append(C(jid, wfname, **kw, **fl))
            continue
        if kind < 0.40:
            vals = [1, 2] if rnd.random() < 0.5 else [1, 2, 3]
            fv = rnd.choice(vals + [9])
            ff = rnd.choice([None, 'true', 'false'])
            steps = [rnd.choice([f'mfail:{fv}', f'mfail:{fv}', f'mfailcoe:{fv}'])]
            if rnd.random() < 0.5:
                steps.append(rnd.choice(STEP_IFS + ['pass']))
            kw.update(matrix=vals, ff=ff)
            if ff != 'false':
                kw['maxp'] = 1  # deterministic fail-fast
            r2 = rnd.random()
            if r2 < 0.15:
                kw['coe'] = f'${{{{ matrix.v == {rnd.choice(vals)} }}}}'
            elif r2 < 0.25:
                kw['coe'] = 'true'
            jobs.append(J(jid, steps, **kw))
            continue
        steps = []
        for _ in range(rnd.randint(1, 3)):
            steps.append(rnd.choice(['pass', 'pass', 'fail', 'fail', 'failcoe'] + STEP_IFS))
        r2 = rnd.random()
        if r2 < 0.15:
            kw['coe'] = 'true'
        elif r2 < 0.2:
            kw['coe'] = 'false'
        jobs.append(J(jid, steps, **kw))
    return jobs


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'xk-fuzz1'
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261207
    nrand = int(sys.argv[3]) if len(sys.argv) > 3 else 60
    hands = sys.argv[4] != 'nohand' if len(sys.argv) > 4 else True
    rnd = random.Random(seed)
    d = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(d, ignore_errors=True)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd)
    cases = dict(hand()) if hands else {}
    for i in range(nrand):
        cases[f'r{i:02d}'] = rand_case(rnd)
    for c, jobs in cases.items():
        open(os.path.join(wd, f'{c}.yml'), 'w', newline='\n', encoding='utf-8').write(wf(c, jobs))
    open(os.path.join(wd, '_called.yml'), 'w', newline='\n', encoding='utf-8').write(CALLED)
    open(os.path.join(wd, '_called_one.yml'), 'w', newline='\n', encoding='utf-8').write(CALLED_ONE)
    open(os.path.join(d, 'README.md'), 'w').write(f'XK job-graph fuzz, findings/xk_gen.py seed {seed}\n')
    print(name, len(cases), 'cases')


if __name__ == '__main__':
    main()
