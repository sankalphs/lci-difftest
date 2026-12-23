#!/usr/bin/env python3
"""One workflow file per case (background-step forms). gen: write fixtures/<fx>; lci: `lci plan --json` per file.
Usage: pb_gen.py gen|lci pb-bad1   (lci needs the env of harness/linux_host.py)"""
import json, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG = "      - {id: a, background: true, run: echo a}\n"
END = "      - run: echo done\n"
S = {}
# name: steps text
S['bad1'] = {
 'bg_expr': "      - {id: a, background: '${{ true }}', run: echo a}\n",
 'bg_exprraw': "      - id: a\n        background: ${{ true }}\n        run: echo a\n",
 'bg_str': "      - {id: a, background: 'true', run: echo a}\n",
 'bg_yes': "      - {id: a, background: yes, run: echo a}\n",
 'bg_TRUE': "      - {id: a, background: TRUE, run: echo a}\n",
 'bg_null': "      - id: a\n        background:\n        run: echo a\n",
 'bg_false': "      - {id: a, background: false, run: echo a}\n      - wait: a\n",
 'bg_int': "      - {id: a, background: 1, run: echo a}\n",
 'bg_on_wait': BG + "      - {wait: a, background: true}\n",
 'wait_empty_seq': BG + "      - wait: []\n",
 'wait_null': BG + "      - wait:\n",
 'wait_empty': BG + "      - wait: ''\n",
 'wait_dup': BG + "      - wait: [a, a]\n",
 'wait_case': BG + "      - wait: A\n",
 'wait_blank': BG + "      - wait: ' a '\n",
 'wait_expr': BG + "      - wait: ${{ 'a' }}\n",
 'wait_seq_expr': BG + "      - wait: ['${{ 'a' }}']\n".replace("'${{ 'a' }}'", '"${{ \'a\' }}"'),
 'wait_seq_null': BG + "      - wait: [a, ~]\n",
 'wait_later': "      - wait: a\n" + BG,
 'wait_self': BG + "      - {id: w, wait: w}\n",
 'wait_unknown': BG + "      - wait: zz\n",
 'wait_nonbg': "      - {id: a, run: echo a}\n      - wait: a\n",
 'wait_if': BG + "      - {wait: a, if: always()}\n",
 'wait_timeout': BG + "      - {wait: a, timeout-minutes: 1}\n",
 'wait_env': BG + "      - {wait: a, env: {X: y}}\n",
 'wait_name_expr': BG + "      - {name: 'w ${{ github.event_name }}', wait: a}\n",
 'wait_coe_expr': BG + "      - {continue-on-error: '${{ true }}', wait: a}\n",
 'wait_run': BG + "      - {wait: a, run: echo x}\n",
 'wait_map': BG + "      - wait: {id: a}\n",
 'wa_false': BG + "      - wait-all: false\n",
 'wa_true': BG + "      - wait-all: true\n",
 'wa_tilde': BG + "      - wait-all: ~\n",
 'wa_empty': BG + "      - wait-all: ''\n",
 'wa_str': BG + "      - wait-all: 'true'\n",
 'wa_seq': BG + "      - wait-all: [a]\n",
 'wa_nobg': "      - run: echo a\n      - wait-all:\n",
 'wa_only': "      - wait-all:\n",
 'cancel_seq': BG + "      - cancel: [a]\n",
 'cancel_null': BG + "      - cancel:\n",
 'cancel_if': BG + "      - {cancel: a, if: always()}\n",
 'cancel_unknown': BG + "      - cancel: zz\n",
 'cancel_coe': BG + "      - {cancel: a, continue-on-error: true}\n",
 'cancel_num': "      - {id: '_1', background: true, run: echo a}\n      - cancel: 1\n",
 'cancel_case': BG + "      - cancel: A\n",
}
P = "      - parallel:\n"
S['bad2'] = {
 'par_empty': P + "        []\n".replace('        []', '          []'),
 'par_null': P + END,
 'par_name': "      - name: grp\n        parallel:\n          - run: echo a\n",
 'par_id': "      - id: grp\n        parallel:\n          - run: echo a\n",
 'par_if': "      - if: always()\n        parallel:\n          - run: echo a\n",
 'par_coe': "      - continue-on-error: true\n        parallel:\n          - run: echo a\n",
 'par_bg_true': P + "          - {run: echo a, background: true}\n",
 'par_bg_false': P + "          - {run: echo a, background: false}\n",
 'par_wait': BG + P + "          - wait: a\n",
 'par_waitall': BG + P + "          - wait-all:\n",
 'par_cancel': BG + P + "          - cancel: a\n",
 'par_nested': P + "          - parallel:\n              - run: echo a\n",
 'par_wait_member': P + "          - {id: m, run: echo a}\n      - wait: m\n",
 'par_cancel_member': P + "          - {id: m, run: echo a}\n      - cancel: m\n",
 'par_member_ref_out': P + "          - {id: m, run: 'echo v=1 >> $GITHUB_OUTPUT'}\n      - run: echo DIFF::v=${{ steps.m.outputs.v }}\n",
 'par_dup_id_in': P + "          - {id: m, run: echo a}\n          - {id: m, run: echo b}\n",
 'par_dup_id_out': "      - {id: m, run: echo a}\n" + P + "          - {id: m, run: echo b}\n",
 'par_dup_id_after': P + "          - {id: m, run: echo b}\n      - {id: m, run: echo a}\n",
 'par_dup_two': P + "          - {id: m, run: echo b}\n" + P + "          - {id: m, run: echo b}\n",
 'par_map': "      - parallel: {run: echo a}\n",
 'par_str': "      - parallel: x\n",
 'par_expr': "      - parallel: ${{ fromJSON('[]') }}\n",
 'par_run': "      - run: echo a\n        parallel:\n          - run: echo b\n",
 'par_member_empty': P + "          - {name: x}\n",
 'par_member_null': P + "          -\n          - run: echo a\n",
 'par_12': P + "".join("          - run: echo %d\n" % i for i in range(12)),
 'par_reserved': P + "          - {id: __m, run: echo a}\n",
 'par_uses_bad': P + "          - uses: foo\n",
 'par_self_ref': P + "          - {id: m, run: 'echo ${{ steps.m.outputs.v }}'}\n",
 'par_only': P + "          - run: echo a\n",
 'bg_ref_unknown_step': BG + "      - run: echo [${{ steps.nope.outputs.v }}]\n",
 'wait_reserved': "      - {background: true, run: echo a}\n      - wait: __run\n",
 'cancel_reserved': "      - {background: true, run: echo a}\n      - cancel: __run\n",
 'wait_two_kinds': BG + "      - {wait: a, cancel: a}\n",
 'wait_uses': BG + "      - {wait: a, uses: actions/checkout@v4}\n",
 'bg_uses_with': "      - {id: a, background: true, uses: actions/checkout@v4, with: {fetch-depth: 1}}\n      - wait: a\n",
 'wait_id_expr': BG + "      - {id: w, wait: a}\n      - run: echo DIFF::w=${{ steps.w.outcome }}/${{ steps.w.conclusion }}\n",
 'wait_shell': BG + "      - {wait: a, shell: bash}\n",
 'wait_wd': BG + "      - {wait: a, working-directory: x}\n",
 'wait_Case': BG + "      - Wait: a\n",
 'waitall_us': BG + "      - wait_all:\n",
 'wait_later_member': P + "          - {id: m, run: echo a}\n          - {id: n, run: echo b}\n      - wait: [m, n]\n",
}

S['bad3'] = {
 'wait_coe_true': BG + "      - {wait: a, continue-on-error: true}\n",
 'wait_coe_false': BG + "      - {wait: a, continue-on-error: false}\n",
 'waitall_coe_true': BG + "      - wait-all:\n        continue-on-error: true\n",
 'waitall_coe_expr': BG + "      - wait-all:\n        continue-on-error: ${{ true }}\n",
 'par_empty2': P + "          []\n" + END,
 'wait_seq_case': BG + "      - wait: [A]\n",
 'par_coe_member': P + "          - {run: exit 1, continue-on-error: true}\n",
 'cancel_blank': BG + "      - cancel: ' a '\n",
 'cancel_expr': BG + "      - cancel: ${{ 'a' }}\n",
 'cancel_expr_ctx': BG + "      - cancel: ${{ github.event_name }}\n",
 'wait_expr_ctx': BG + "      - wait: ${{ github.event_name }}\n",
 'wait_expr_unknown': BG + "      - wait: ${{ 'zz' }}\n",
 'wait_num': "      - {id: a1, background: true, run: echo a}\n      - wait: 1.5\n",
 'wait_nested_seq': BG + "      - wait: [[a]]\n",
 'wait_two_ok': BG + "      - {id: b, background: true, run: echo b}\n      - wait: [b, a]\n",
 'par_member_wait_outer': BG + P + "          - {run: echo b}\n      - wait: a\n",
 'par_bg_expr': P + "          - {run: echo a, background: '${{ true }}'}\n",
 'par_id_ref_dup_case': P + "          - {id: m, run: echo a}\n          - {id: M, run: echo b}\n",
 'bg_docker': "      - {id: a, if: false, background: true, uses: 'docker://alpine:3'}\n",
 'wait_null_name': BG + "      - {name: ~, wait: a}\n",
 'cancel_dup': BG + "      - cancel: a\n      - cancel: a\n",
 'bg_12': "".join("      - {background: true, run: echo %d}\n" % i for i in range(12)),
 'wait_trail': "      - {id: a, background: true, run: 'sleep 1'}\n      - wait-all: True\n",
}


def text(name, steps):
    return f"name: {name}\non: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n{steps}{END if not steps.endswith(END) else ''}"


def main():
    cmd, fx = sys.argv[1:3]
    cases = S[fx.split('-')[1]]
    d = os.path.join(ROOT, 'fixtures', fx, '.github', 'workflows')
    if cmd == 'gen':
        os.makedirs(d, exist_ok=True)
        for k, v in cases.items():
            open(os.path.join(d, k + '.yml'), 'w').write(text(k, v))
        return
    out = {}
    for k in cases:
        with tempfile.TemporaryDirectory() as t:
            r = os.path.join(t, 'r')
            os.makedirs(os.path.join(r, '.github/workflows'))
            open(os.path.join(r, '.github/workflows', k + '.yml'), 'w').write(open(os.path.join(d, k + '.yml')).read())
            for a in (['init', '-q', '-b', 'main'], ['add', '-A'], ['commit', '-qm', 'x']):
                subprocess.run(['git'] + a, cwd=r, check=True)
            p = subprocess.run([os.environ.get('LCI', 'lci'), 'plan', '--json'], cwd=r, capture_output=True, text=True)
            j = json.loads(p.stdout)
            out[k] = ('REFUSE ' + j['error'].get('message', '')) if j.get('error') else 'accept'
    try:
        g = json.load(open(os.path.join(ROOT, 'out', fx, 'gh.json')))
        gh = {os.path.basename(r['path'])[:-4]: r for r in g['runs']}
        jobs = {k.split('/')[0][:-4] for k in g['jobs']}
    except FileNotFoundError:
        gh, jobs = {}, set()
    for k in cases:
        r = gh.get(k)
        gs = '?' if not r else ('accept' if k in jobs else 'REFUSE') + ' ' + str(r['id']) + ' ' + str(r['conclusion'])
        flag = '' if not r or gs.split()[0] == out[k].split()[0] else '<<< DIFF'
        print(f'{k:22} GH {gs:32} | lci {out[k][:170]} {flag}')


main()
