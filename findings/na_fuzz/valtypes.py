"""Fixture na-types: values of every type in every step level place, and in outputs, call outputs and concurrency."""
import json, os, shutil, sys
D = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(D)); sys.path.insert(0, D)
from wf import Y, PRINT
VAL = ['5', '1.5', '-1', '0', '-0', 'true', 'false', 'null', "''", "' '", "'true'", "'TRUE'", "'5'", "' 5 '", "'0x5'", "'x'", "fromJSON('[]')", "fromJSON('{}')", "fromJSON('[5]')", "fromJSON('{\"a\":1}')", '1e21', 'NaN', 'Infinity', "fromJSON('\"5\"')", 'github.event.nope', '1e-7', "'d'", '0.4', '0.01', '1e3', "'\n'", "fromJSON('\"d\\\\n\"')", 'steps.*.outputs']
F = ROOT + '/fixtures/na-types'; shutil.rmtree(F, ignore_errors=True); os.makedirs(F + '/.github/workflows'); T = {}
for d in ('5', '1.5', 'd', 'true', 'false', '0'): os.makedirs(F + '/' + d); open(F + '/' + d + '/k', 'w').write(d)
w = 'on: push\njobs:\n'; places = {
 'coe': ('continue-on-error: %s', 'exit 1'), 'tmo': ('timeout-minutes: %s', 'true'), 'wd': ('working-directory: %s', 'echo "DIFF::V_%(k)s_pwd=$(basename "$PWD")"'),
 'env': ('env: {V: %s}', 'printf "DIFF::V_%(k)s_v=[%%s]\\n" "$(printf %%s "$V" | tr "\\n" "~")"'), 'run': (None, None), 'name': ('name: %s', 'true'), 'if': ('if: %s', 'true')}
for p, (f, run) in places.items():
    w += '  %s:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n' % p; ks = []
    for i, v in enumerate(VAL):
        k = '%s%02d' % (p, i); T[k] = v; ks.append(k); x = Y('${{ github.ref && %s }}' % v)

        if p == 'shell' and i not in (0, 5, 16, 17, 24): ks.pop(); continue
        body = {'if': 'always()', 'id': k}
        w += '      - id: %s\n' % k + ('' if p == 'if' else '        if: always()\n') + ('        %s\n' % (f % x) if f else '') + '        run: %s\n' % (Y((run % {'k': k})) if run else x)
    w += '      - if: always()\n        shell: python\n        env:\n' + ''.join('          V_%s: ${{ steps.%s.outcome }}/${{ steps.%s.conclusion }}\n' % (k, k, k) for k in ks) + PRINT
w += '  sum:\n    if: always()\n    needs: [%s]\n    runs-on: ubuntu-latest\n    steps:\n      - shell: python\n        env:\n' % ', '.join(places) + ''.join('          V_job_%s: ${{ needs.%s.result }}\n' % (p, p) for p in places) + PRINT
open(F + '/.github/workflows/steps.yml', 'w').write(w)
# composite: with, inner coe / wd / env / if, outputs.value
os.makedirs(F + '/.github/actions/c'); a = "name: c\ninputs:\n" + ''.join('  i%02d: {}\n' % i for i in range(len(VAL))) + 'outputs:\n' + ''.join('  o%02d: {value: %s}\n' % (i, Y('${{ %s }}' % v)) for i, v in enumerate(VAL) if 'JSON(\'[' not in v and "JSON('{" not in v and '*' not in v) + "runs:\n  using: composite\n  steps:\n    - {shell: bash, run: 'echo \"DIFF::V_with=$(echo $I)\"', env: {I: '${{ toJSON(inputs) }}'}}\n"
ks = []
for p in ('coe', 'wd'):
    for i, v in enumerate(VAL):
        if p == 'coe' and i not in (5, 6, 7): continue
        k = 'c%s%02d' % (p, i); T[k] = v; ks.append(k); a += '    - id: %s\n      if: always()\n      shell: bash\n      %s\n      run: %s\n' % (k, (places[p][0] % Y('${{ %s }}' % v)), Y(places[p][1] % {'k': k}))
a += '    - if: always()\n      shell: python\n      env:\n' + ''.join('        V_%s: ${{ steps.%s.outcome }}/${{ steps.%s.conclusion }}\n' % (k, k, k) for k in ks) + PRINT.replace('\n  ', '\n').replace('        run', '      run', 1)
open(F + '/.github/actions/c/action.yml', 'w').write(a)
bad = [i for i, v in enumerate(VAL) if "JSON('[" in v or "JSON('{" in v or '*' in v]
w = "on: push\njobs:\n  c:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - id: c\n        continue-on-error: true\n        uses: ./.github/actions/c\n        with:\n" + ''.join('          i%02d: %s\n' % (i, Y('${{ %s }}' % v)) for i, v in enumerate(VAL) if i not in bad)
w += "      - if: always()\n        shell: python\n        env:\n" + ''.join('          V_co%02d: "[${{ steps.c.outputs.o%02d }}]"\n' % (i, i) for i in range(len(VAL))) + PRINT
for i in bad: w += "      - {id: w%d, if: always(), uses: ./.github/actions/c, with: {i00: %s}}\n" % (i, Y('${{ %s }}' % VAL[i]))
w += "      - if: always()\n        shell: python\n        env:\n" + ''.join('          V_cw%02d: ${{ steps.w%d.outcome }}\n' % (i, i) for i in bad) + PRINT
# job outputs, call inputs/outputs with these types
good = [i for i in range(len(VAL)) if i not in bad]
w += "  o:\n    runs-on: ubuntu-latest\n    outputs:\n" + ''.join('      o%02d: %s\n' % (i, Y('${{ %s }}' % VAL[i])) for i in good) + "    steps: [{run: echo x}]\n"
for i in bad: w += "  ob%d:\n    runs-on: ubuntu-latest\n    outputs: {a: k, x: %s}\n    steps: [{run: echo x}]\n" % (i, Y('${{ %s }}' % VAL[i]))
w += "  call:\n    uses: ./.github/workflows/c.yml\n"
w += "  p:\n    if: always()\n    needs: [o, call, %s]\n    runs-on: ubuntu-latest\n    steps:\n      - shell: python\n        env:\n" % ', '.join('ob%d' % i for i in bad) + ''.join('          V_jo%02d: "[${{ needs.o.outputs.o%02d }}]"\n          V_cl%02d: "[${{ needs.call.outputs.o%02d }}]"\n' % (i, i, i, i) for i in good) + ''.join('          V_ob%02d: "${{ needs.ob%d.result }}[${{ needs.ob%d.outputs.a }}][${{ needs.ob%d.outputs.x }}]"\n' % (i, i, i, i) for i in bad) + PRINT
open(F + '/.github/workflows/act.yml', 'w').write(w)
open(F + '/.github/workflows/c.yml', 'w').write("on:\n  workflow_call:\n    outputs:\n" + ''.join('      o%02d: {value: %s}\n' % (i, Y('${{ %s }}' % VAL[i])) for i in good) + "jobs:\n  p: {runs-on: ubuntu-latest, steps: [{run: echo x}]}\n")
for i in [i for i in bad if '*' not in VAL[i]]:
    open(F + '/.github/workflows/cb%d.yml' % i, 'w').write("on:\n  workflow_call:\n    outputs:\n      a: {value: k}\n      x: {value: %s}\njobs:\n  p: {runs-on: ubuntu-latest, steps: [{run: echo x}]}\n" % Y('${{ %s }}' % VAL[i]))
    open(F + '/.github/workflows/cm%d.yml' % i, 'w').write("on: push\njobs:\n  call:\n    uses: ./.github/workflows/cb%d.yml\n  p:\n    if: always()\n    needs: call\n    runs-on: ubuntu-latest\n    steps: [{run: 'echo \"DIFF::V_cb%d=${{ needs.call.result }}[${{ needs.call.outputs.a }}][${{ needs.call.outputs.x }}]\"'}]\n" % (i, i))
json.dump(T, open(F + '/table.json', 'w'))
