#!/usr/bin/env python3
"""MQ generator: random job graphs (needs, if, matrix, calls, outputs, artifacts, cache, concurrency). Deterministic by number.

Usage: mq_gen.py <first> <last>   writes fixtures/mq-g<nn>
"""
import os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IFS = ['always()', 'failure()', '!cancelled()', 'success()', "!failure() && !cancelled()", 'success() || failure()',
       "needs.@.result == 'success'", "always() && needs.@.result != 'success'", "always() && needs.@.outputs.v == 'v-@'",
       "!cancelled() && contains(needs.*.result, 'failure')", "github.event_name == 'push'", "github.event_name == 'pull_request'",
       "needs.@.outputs.v", "always() && contains(join(needs.*.result), 'skipped')", "github.ref_type == 'branch'", "false", "${{ failure() && needs.@.result == 'failure' }}"]


def step_out(jid, needs, outs):
    s = [f'      - run: echo "DIFF::id=${{{{ github.job }}}} idx=${{{{ strategy.job-index }}}}/${{{{ strategy.job-total }}}} ff=${{{{ strategy.fail-fast }}}} mp=${{{{ strategy.max-parallel }}}}"']
    if needs:
        s.append('      - run: \'echo "DIFF::needs=$N"\'\n        env: { N: "' + ' '.join(f'{n}=${{{{ needs.{n}.result }}}}/${{{{ needs.{n}.outputs.v }}}}' for n in needs) + '" }')
    s.append(f'      - id: o\n        run: echo "v=v-{jid}" >> "$GITHUB_OUTPUT"')
    return s


def job(r, jid, prev, calls, arts):
    needs = r.sample(prev, min(len(prev), r.choice([0, 1, 1, 1, 2, 2, 3]))) if prev else []
    L = [f'  {jid}:']
    if r.random() < .3: L.append(f'    name: {r.choice(["Job " + jid.upper(), jid + " of ${{ github.event_name }}", "J ${{ github.ref_type }} " + jid])}')
    if needs: L.append(f'    needs: [{", ".join(needs)}]')
    if r.random() < (.55 if needs else .15):
        c = r.choice([x for x in IFS if needs or '@' not in x])
        L.append('    if: "' + c.replace('@', r.choice(needs) if needs else '') + '"' if c != 'false' else '    if: false')
    if calls and r.random() < .22:
        if r.random() < .5: L.append('    strategy: { fail-fast: false, matrix: { m: [p, q] } }'); mv = '${{ matrix.m }}'
        else: mv = 'one'
        L += [f'    uses: ./.github/workflows/{r.choice(calls)}', f'    with: {{ who: "{jid}-{mv}", bad: "{r.choice(["no", "no", "yes"])}"' +
              (f', up: "${{{{ needs.{needs[0]}.outputs.v }}}}"' if needs else '') + ' }']
        return L, needs
    L += ['    runs-on: ubuntu-latest', '    timeout-minutes: 4']
    mx = None
    x = r.random()
    if x < .18:
        L.append('    strategy: { fail-fast: false, matrix: { k: [a, b, c] } }'); mx = 'abc'
    elif x < .30:
        L.append('    strategy: { fail-fast: false, max-parallel: 2, matrix: { k: [a, b], z: [1, 2], exclude: [{ k: a, z: 2 }], include: [{ k: c, extra: hi }] } }'); mx = 'abc'
    elif x < .45 and needs:
        L.append(f'    strategy: {{ fail-fast: false, matrix: {{ k: "${{{{ fromJSON(needs.{needs[0]}.outputs.v && \'[1,2]\' || \'[9]\') }}}}" }} }}'); mx = '19'
    if r.random() < .15: L.append(f'    continue-on-error: {r.choice(["true", "${{ github.event_name == @push@ }}".replace("@", chr(39))])}')
    if r.random() < .15: L.append('    concurrency: grp-' + jid)
    if r.random() < .8: L.append('    outputs: { v: "${{ steps.o.outputs.v }}" }')
    if r.random() < .15: L.append('    defaults: { run: { working-directory: sub } }')
    L.append('    steps:')
    co = r.random() < .4 or 'working-directory: sub' in '\n'.join(L)
    if co: L.append('      - uses: actions/checkout@v5')
    L += step_out(jid, needs, None)
    leg = ('-${{ matrix.k }}' + ('-${{ matrix.z }}' if 'z: [1' in '\n'.join(L) else '')) if mx else ''
    up = [n for n in needs if n in arts]
    if up and r.random() < .8:
        L.append(f'      - uses: actions/download-artifact@v5\n        with: {{ pattern: "{up[0]}*", path: "${{{{ github.workspace }}}}/in", merge-multiple: true }}')
        L.append('      - run: echo "DIFF::in=$(ls "$GITHUB_WORKSPACE/in" | sort | tr \'\\n\' \' \')"')
    if r.random() < .35:
        L.append(f'      - run: echo {jid} > "$GITHUB_WORKSPACE/f-{jid}{leg}.txt"')
        L.append(f'      - uses: actions/upload-artifact@v5\n        with: {{ name: "{jid}{leg}", path: "f-{jid}{leg}.txt" }}'); arts.add(jid)
    if r.random() < .15:
        k = f'mq-{jid}{leg}-${{{{ github.run_id }}}}-${{{{ github.workflow }}}}'
        L.append(f'      - run: mkdir -p "$GITHUB_WORKSPACE/c" && echo {jid} > "$GITHUB_WORKSPACE/c/x"\n      - uses: actions/cache/save@v4\n        with: {{ path: c, key: "{k}" }}')
    y = r.random()
    if y < .22: L.append(f'      - run: {"test ${{ matrix.k }} != %s" % mx[0] if mx else "exit 3"}')
    elif y < .3: L.append('      - run: exit 5\n        continue-on-error: true')
    if r.random() < .3: L.append('      - if: failure()\n        run: echo "DIFF::onfail=yes"')
    if r.random() < .3: L.append('      - if: always()\n        run: echo "DIFF::end=${{ job.status }}"')
    return L, needs


def callee(r, name):
    o = [f'name: {name}', 'on:', '  workflow_call:', '    inputs: { who: { type: string, required: true }, bad: { type: string, default: "no" }, up: { type: string, default: none } }',
         '    outputs: { v: { value: "${{ jobs.last.outputs.v }}" } }', 'jobs:',
         '  first:', '    runs-on: ubuntu-latest', '    timeout-minutes: 4', '    outputs: { v: "${{ steps.o.outputs.v }}" }', '    steps:']
    o += step_out('first', [], None)
    o += ['      - run: echo "DIFF::who=${{ inputs.who }} up=${{ inputs.up }}"', '      - run: \'[ "${{ inputs.bad }}" != yes ]\'']
    o += ['  last:', '    needs: first']
    c = r.choice([None, 'always()', '!cancelled()', "inputs.bad == 'no'"])
    if c: o.append(f'    if: "{c}"')
    o += ['    runs-on: ubuntu-latest', '    timeout-minutes: 4', '    outputs: { v: "${{ steps.o.outputs.v }}" }']
    if r.random() < .4: o.append('    strategy: { fail-fast: false, matrix: { t: [x, y] } }')
    o += ['    steps:'] + step_out('last-${{ inputs.who }}', ['first'], None)
    return o


def wf(r, name, calls, n):
    o = [f'name: {name}', 'on: [push, pull_request]']
    if r.random() < .2: o.append(f'concurrency: wf-{name}-${{{{ github.ref }}}}')
    o.append('jobs:')
    ids = r.sample(['lint', 'build', 'test', 'e2e', 'docs', 'pack', 'scan', 'gate', 'report', 'deploy'], n)
    prev, arts = [], set()
    for j in ids:
        L, _ = job(r, j, prev, calls, arts); o += L; prev.append(j)
    if r.random() < .5:   # YAML order is not needs order
        pass
    return o


def main():
    for n in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
        r = random.Random(7000 + n)
        fx = f'{ROOT}/fixtures/mq-g{n:02d}'
        os.makedirs(fx + '/.github/workflows', exist_ok=True); os.makedirs(fx + '/sub', exist_ok=True)
        open(fx + '/sub/keep.txt', 'w').write('keep\n'); open(fx + '/.gitignore', 'w').write('in/\nc/\nf-*.txt\n')
        calls = ['_c.yml']
        fs = {'_c.yml': callee(r, 'called'), 'ci.yml': wf(r, 'ci', calls, r.randint(5, 9))}
        if r.random() < .5: fs['extra.yml'] = wf(r, 'extra', calls, r.randint(3, 5))
        for f, o in fs.items():
            open(f'{fx}/.github/workflows/{f}', 'w').write('\n'.join(o) + '\n')


if __name__ == '__main__':
    main()
