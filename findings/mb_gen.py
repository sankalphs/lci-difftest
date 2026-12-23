#!/usr/bin/env python3
"""MB timeline generator: workflows without reusable calls whose result depends on what overlaps in time.
python3 findings/mb_gen.py <fixture> <seed> [files] [kinds: conc,ff,tmo]
Events that must have an order are at least 12 s apart: a chain of gate jobs g1 -> g2 -> ... opens one entrant after the
other, `short` entrants are needed by the next gate (they end before it), `long` ones outlast the whole chain."""
import json, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SF = ['', 'always()', 'cancelled()', 'failure()', '!cancelled()', 'success() || cancelled()', 'failure() || cancelled()', '!failure()']


def q(s): return json.dumps(s)


class Gen:
    def __init__(s, fx, seed, i, kind):
        s.r = random.Random(f'{seed}-{i}'); s.kind = kind; s.name = f'w{i:02d}{kind}'; s.jobs = []; s.all = []
        s.base = f'{fx}-{i}-${{{{ github.run_id }}}}'
        s.post = s.comp = False

    def add(s, id, lines, needs=(), cond='', outputs=True):
        L = [f'  {id}:', '    runs-on: ubuntu-latest']
        if needs: L.append('    needs: [' + ', '.join(needs) + ']')
        if cond: L.append('    if: ' + q('${{ ' + cond + ' }}'))
        if not any('timeout-minutes:' in x and x.startswith('    t') for x in lines): L.append('    timeout-minutes: 5')
        s.jobs.append('\n'.join(L + lines)); s.all.append(id)

    # -- steps -------------------------------------------------------------
    def body(s, secs, fail=False, bad='', stepto=False):
        """Steps of an entrant or leg. bad: an expression of 0 or 1 for the exit code."""
        r = s.r; S = []
        S.append('      - {id: o, run: \'echo "o=${{ strategy.job-index }}" >> $GITHUB_OUTPUT; echo "DIFF::start=1"; date +%s\'}')
        kinds = r.sample(['co', 'comp', 'post'], r.choice([0, 0, 1, 2]))
        if ('comp' in kinds or 'post' in kinds): S.append('      - uses: actions/checkout@v4')
        if 'post' in kinds: S.append('      - {id: ps, uses: ./.github/actions/post, with: {v: p}}')
        end = f'exit {bad}' if bad else ('exit 1' if fail else 'true')
        cmd = f'echo "m=1" >> $GITHUB_OUTPUT; sleep {secs}; echo "DIFF::slept=1"; echo "n=1" >> $GITHUB_OUTPUT; {end}'
        ex = ''
        if stepto: ex += ', timeout-minutes: 1'
        if r.random() < .25: ex += ', continue-on-error: true'
        if r.random() < .12: ex += ', if: "${{ !cancelled() }}"'
        if 'comp' in kinds and not stepto and r.random() < .7:
            S.append('      - {id: w, uses: ./.github/actions/comp, with: {secs: "%s", bad: "%s"}%s}' % (secs, bad or int(fail), ex))
        else:
            S.append("      - {id: w, run: '%s'%s}" % (cmd, ex))
        S.append('''      - {id: mid, run: 'echo "DIFF::mid=1"'}''')
        for k, c in enumerate(r.sample(SF[1:], r.randint(2, 4))):
            t = r.choice(['', '', 'sleep 3; ', 'false; ' if r.random() < .3 else ''])
            x = ', continue-on-error: true' if r.random() < .2 else ''
            S.append("      - {id: c%d, if: \"${{ %s }}\", run: 'echo \"DIFF::c%d=${{ job.status }} ${{ steps.w.outcome }}/${{ steps.w.conclusion }} ${{ steps.mid.conclusion }}\"; %strue'%s}" % (k, c, k, t, x))
        S.append('''      - {id: l, if: always(), run: 'echo "l=${{ steps.w.outcome }}" >> $GITHUB_OUTPUT; echo "DIFF::st=${{ join(steps.*.outcome) }} [${{ steps.w.outputs.m }}${{ steps.w.outputs.n }}]"'}''')
        out = '    outputs: {o: "${{ steps.o.outputs.o }}", m: "${{ steps.w.outputs.m }}", n: "${{ steps.w.outputs.n }}", l: "${{ steps.l.outputs.l }}"}'
        s.comp |= 'comp' in kinds; s.post |= 'post' in kinds
        return [out, '    steps:'] + S

    def deps(s, ids, n):
        r = s.r
        for k in range(n):
            nd = r.sample(ids, min(len(ids), r.choice([1, 1, 2])))
            c = r.choice(SF)
            if r.random() < .3: c = (c + ' && ' if c else '') + f"needs.{nd[0]}.result {r.choice(['==', '!='])} '{r.choice(['success', 'failure', 'cancelled'])}'"
            nid = f'd{k}'
            cg = [f'    concurrency: {{group: "{s.base}-A", cancel-in-progress: {r.choice(["true", "false"])}}}'] if s.kind in ('conc', 'mix') and r.random() < .35 else []
            s.add(nid, cg + ['    steps:', "      - run: 'echo \"DIFF::d=" + ' '.join('${{ needs.%s.result }}' % x for x in nd) + " ${{ needs.%s.outputs.o }}${{ needs.%s.outputs.l }}\"'" % (nd[0], nd[0])], nd, c)
            if r.random() < .4: ids = ids + [nid]
        s.add('rep', ['    steps:', '      - {env: {N: "${{ toJSON(needs) }}"}, run: \'echo "DIFF::needs=$(echo "$N" | tr -d " \\n")"\'}'], [x for x in s.all if x[0] != 'g'], 'always()')

    # -- kinds -------------------------------------------------------------
    def conc(s):
        r = s.r; n = r.randint(3, 5); ents = []; groups = ['A', 'B'][:r.choice([1, 1, 2])]
        prev = None; short_prev = None; LONG = 34 * n + 15
        s.add('g1', ['    outputs: {g: "%s-A"}' % s.base, '    steps: [{run: sleep 30}]'])
        for k in range(1, n + 1):
            id = f'e{k}'; first = k == 1
            if k > 2: s.add(f'g{k-1}', ['    steps: [{run: sleep 12}]'], [f'g{k-2}'] + ([short_prev] if short_prev else []), 'always()')
            gate = [] if first else [f'g{k-1}']
            dur = r.choice(['long', 'long', 'short']) if k < n else 'short'
            if first: dur = 'long'
            L = []; g = r.choice(groups); mx = r.random() < .35
            form = r.choice(['plain', 'plain', 'needs' if gate == ['g1'] else 'plain', 'sha'])
            grp = {'plain': f'{s.base}-{g}', 'sha': f"${{{{ format('{{0}}-{{1}}', github.run_id, github.sha) }}}}-{g}", 'needs': '${{ needs.g1.outputs.g }}'}[form if len(groups) > 1 or form != 'sha' else 'plain']
            if form == 'sha': grp = f'{s.base}-{g}'
            if mx:
                legs = ['A', 'B', 'C', 'D'][:r.choice([2, 3])]
                L.append('    strategy: {%smatrix: {k: [%s]}}' % (r.choice(['', 'fail-fast: false, ', 'max-parallel: 5, ']), ', '.join(legs)))
                grp = f'{s.base}-${{{{ matrix.k }}}}'
            cip = r.choice(['true', 'false', None, "${{ github.event_name == 'push' }}", '${{ needs.g1.result == \'success\' }}' if gate == ['g1'] else 'true'])
            L.append(f'    concurrency: {{group: {q(grp)}' + (f', cancel-in-progress: {q(cip) if "$" in cip else cip}' if cip else '') + '}')
            if r.random() < .3: L.append('    continue-on-error: ' + ('"${{ matrix.k == \'%s\' }}"' % r.choice('AB') if mx and r.random() < .6 else 'true'))
            cond = ''
            if r.random() < .15 and gate: cond = r.choice(['always()', "github.ref == 'x'", '!cancelled()'])
            if r.random() < .12: L.append('    timeout-minutes: 1')
            L += s.body(LONG if dur == 'long' else 4, fail=r.random() < .2)
            s.add(id, L, gate, cond); ents.append(id)
            short_prev = id if dur == 'short' else None
        s.deps(ents, r.randint(2, 4))

    def ff(s):
        r = s.r; n = r.randint(3, 5)
        times = [5, 40, 85, 130][:]; inc = []
        for k in range(n):
            t = r.choice(times); bad = int(r.random() < (.75 if k == 0 else .35)); coe = r.random() < .3
            inc.append('{k: %s%d, s: %d, bad: %d, coe: %s}' % ('n', k, t, bad, str(coe).lower()))
        # equal times of two failing legs give no fixed order: make them different
        seen = set(); inc2 = []
        for x in inc:
            t = int(x.split('s: ')[1].split(',')[0])
            while t in seen: t = (times + [175])[((times + [175]).index(t) + 1) % 5]
            seen.add(t); inc2.append(x.replace('s: ' + x.split('s: ')[1].split(',')[0], f's: {t}', 1))
        st = r.choice(['', '', '', 'fail-fast: true, ', 'fail-fast: "${{ github.event_name == \'push\' }}", ', 'fail-fast: false, '])
        mp = r.choice(['', '', 'max-parallel: 1, ', 'max-parallel: 2, '])
        if mp: st += mp
        L = ['    strategy: {%smatrix: {include: [%s]}}' % (st, ', '.join(inc2))]
        if r.random() < .7: L.append('    continue-on-error: ${{ matrix.coe }}')
        L += s.body('${{ matrix.s }}', bad='${{ matrix.bad }}')
        s.add('m', L)
        s.deps(['m'], r.randint(2, 4))

    def mix(s):
        """A holder, a matrix whose legs wait, fail, time out or run on, a later entrant."""
        r = s.r; b = s.base
        s.add('g1', ['    steps: [{run: sleep 25}]'])
        s.add('h', [f'    concurrency: "{b}-A"'] + s.body(r.choice([110, 200])))
        n = r.randint(3, 4); inc = []; ts = r.sample([5, 35, 65, 95], n)
        for k in range(n):
            g = r.choice(['A', f'L{k}', f'L{k}', 'B'])
            inc.append('{k: n%d, s: %d, bad: %d, g: "%s", tm: %d, coe: %s}' % (k, ts[k], int(r.random() < .45), g, 1 if ts[k] > 60 and r.random() < .5 else 5, str(r.random() < .3).lower()))
        L = ['    strategy: {%s%smatrix: {include: [%s]}}' % (r.choice(['', '', 'fail-fast: false, ']), r.choice(['', '', 'max-parallel: 2, ']), ', '.join(inc)),
             f'    concurrency: {{group: "{b}-${{{{ matrix.g }}}}", cancel-in-progress: false}}', '    timeout-minutes: ${{ matrix.tm }}']
        if r.random() < .5: L.append('    continue-on-error: ${{ matrix.coe }}')
        s.add('m', L + s.body('${{ matrix.s }}', bad='${{ matrix.bad }}'), ['g1'])
        k = r.choice(['g', 'dep', 'none'])
        if k == 'g':
            s.add('g2', ['    steps: [{run: sleep 12}]'], ['g1'])
            s.add('x', [f'    concurrency: {{group: "{b}-{r.choice("AB")}", cancel-in-progress: {r.choice(["true", "false"])}}}'] + s.body(4), ['g2'])
        elif k == 'dep':
            s.add('x', [f'    concurrency: {{group: "{b}-A", cancel-in-progress: true}}'] + s.body(4), ['m'], r.choice(['always()', 'failure()', '!cancelled()']))
        s.deps(['h', 'm'] + (['x'] if k != 'none' else []), r.randint(2, 4))

    def tmo(s):
        r = s.r; ids = []
        for k in range(r.randint(2, 3)):
            id = f't{k}'; mode = r.choice(['step', 'job', 'jobleg', 'both']); L = []
            if mode == 'jobleg':
                L.append('    strategy: {%smatrix: {tm: [1, 4]}}' % r.choice(['', 'fail-fast: false, ']))
                L.append('    timeout-minutes: ${{ matrix.tm }}')
            elif mode in ('job', 'both'): L.append('    timeout-minutes: %d' % (1 if mode == 'job' else 2))
            if r.random() < .35: L.append('    continue-on-error: ' + ('${{ matrix.tm == 1 }}' if mode == 'jobleg' else 'true'))
            L += s.body(100, stepto=mode in ('step', 'both'))
            if mode == 'both': L.append("      - {if: always(), id: zz, run: 'echo \"DIFF::zz=${{ job.status }}\"; sleep 80; echo \"DIFF::zz2=1\"', timeout-minutes: %d}" % r.choice([1, 2]))
            s.add(id, L); ids.append(id)
        s.deps(ids, r.randint(2, 4))

    def text(s):
        getattr(s, s.kind)()
        return f'name: {s.name}\non: push\njobs:\n' + '\n'.join(s.jobs) + '\n'


COMP = '''name: comp
inputs: {secs: {default: '1'}, bad: {default: '0'}}
outputs: {m: {value: "${{ steps.i.outputs.m }}"}, n: {value: "${{ steps.i.outputs.n }}"}}
runs:
  using: composite
  steps:
    - {id: i, shell: bash, run: 'echo "m=1" >> $GITHUB_OUTPUT; sleep ${{ inputs.secs }}; echo "DIFF::slept=1"; echo "n=1" >> $GITHUB_OUTPUT; exit ${{ inputs.bad }}'}
    - {if: always(), shell: bash, run: 'echo "DIFF::in_always=${{ job.status }} ${{ steps.i.outcome }}"'}
    - {if: cancelled(), shell: bash, run: 'echo "DIFF::in_cancelled=1"'}
    - {if: failure(), shell: bash, run: 'echo "DIFF::in_failure=1"'}
    - {shell: bash, run: 'echo "DIFF::in_def=1"'}
'''
POST = '''name: post
inputs: {v: {default: '1'}}
runs: {using: node20, main: main.js, post: post.js}
'''


def main():
    fx, seed = sys.argv[1], sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    kinds = (sys.argv[4] if len(sys.argv) > 4 else 'conc,mix,ff,tmo').split(',')
    d = os.path.join(ROOT, 'fixtures', fx); w = os.path.join(d, '.github', 'workflows'); os.makedirs(w, exist_ok=True)
    for f in os.listdir(w): os.remove(os.path.join(w, f))
    for i in range(n):
        g = Gen(fx, seed, i, kinds[i % len(kinds)]); open(os.path.join(w, g.name + '.yml'), 'w').write(g.text())
    for a, files in (('comp', {'action.yml': COMP}), ('post', {'action.yml': POST, 'main.js': 'console.log("DIFF::pmain=1")\n', 'post.js': 'console.log("DIFF::ppost=1"); setTimeout(() => console.log("DIFF::ppost2=1"), 2000)\n'})):
        p = os.path.join(d, '.github', 'actions', a); os.makedirs(p, exist_ok=True)
        for k, v in files.items(): open(os.path.join(p, k), 'w').write(v)
    json.dump({'lci_args': ['--parallel', '40']}, open(os.path.join(d, 'difftest.json'), 'w'))


if __name__ == '__main__': main()
