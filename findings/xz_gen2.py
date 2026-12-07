"""XZ round 2: discriminating function results at many expression sites, status calls, fromJSON depth/surrogates.

  python findings/xz_gen2.py <n>     write fixtures/xz-sites<n>

D is one format() of results where act alone differs from GitHub (lci fixes them with rewrites):
GitHub gives EXP. Each site prints D (or runs/skips on D == EXP).
"""
import json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xz_gen import q, write, PRINT, ROOT  # noqa: E402

PARTS = [
    ("toJSON('<&>')", '"<&>"'),
    ("format('{0}', fromJSON('{}'))", 'Object'),
    ("join(fromJSON('{\"a\":1}'))", ''),
    ("startsWith(fromJSON('[1]'), 'Arr')", 'false'),
    ("toJSON(1e-7)", '1E-07'),
    ("'_' < 'a'", 'false'),
    ("fromJSON('[1,]')[0]", '1'),
    ("fromJSON('{\"A\":1,\"a\":2}').A", '2'),
    ("join(fromJSON('[{\"a\":1},{\"a\":2}]').*.a, '-')", '1-2'),
    ("1 == '(1)'", 'false'),
    ("contains(fromJSON('[\"x\"]'), 'X')", 'true'),
    ("fromJSON('[5,6]')[1.5]", '6'),
]
D = "format('" + '|'.join('{%d}' % i for i in range(len(PARTS))) + "', " + ', '.join(p for p, _ in PARTS) + ')'
EXP = '|'.join(e for _, e in PARTS)
DQ = D  # used inside ${{ }}
COND = f"{D} == '{EXP}'"


def sites(n):
    fx = os.path.join(ROOT, 'fixtures', f'xz-sites{n}')
    shutil.rmtree(fx, ignore_errors=True)
    wf = os.path.join(fx, '.github', 'workflows')
    E = '${{ ' + D + ' }}'
    # ---- sites.yml
    L = ['name: sites', 'on: push', 'env:', f'  WFV: {q(E)}', 'jobs:']
    L += ['  a:', '    runs-on: ubuntu-latest', '    env:', f'      JOBV: {q(E)}', '    outputs:',
          f'      o: {q(E)}', '      p: ${{ steps.s.outputs.v }}', '    defaults:', '      run:',
          '        working-directory: ${{ (toJSON(\'<&>\') == \'"<&>"\') && \'.\' || \'nope-dir\' }}',
          '    timeout-minutes: ${{ fromJSON(\'[5,]\')[0] }}', '    steps:',
          '      - uses: actions/checkout@v4',
          '      - id: s', '        shell: bash', '        env:', f'          STEPV: {q(E)}',
          '        run: |', '          echo "DIFF::step_env=$STEPV"', '          echo "DIFF::job_env=$JOBV"',
          '          echo "DIFF::wf_env=$WFV"', f"          echo 'DIFF::run_text={E}'",
          f"          echo 'v={E}' >> \"$GITHUB_OUTPUT\"",
          f"          echo 'GV={E}' >> \"$GITHUB_ENV\"",
          '      - shell: bash', '        run: echo "DIFF::github_env=$GV"',
          f'      - if: {q(COND)}', '        shell: bash', '        run: echo "DIFF::step_if=ran"',
          f'      - if: {q("${{ " + COND + " }}")}', '        shell: bash', '        run: echo "DIFF::step_if_wrapped=ran"',
          '      - shell: bash', '        working-directory: ${{ startsWith(fromJSON(\'[1]\'), \'Arr\') && \'nope-dir\' || \'.\' }}',
          '        run: echo "DIFF::step_wd=ok"',
          '      - shell: bash', '        timeout-minutes: ${{ fromJSON(\'[3,]\')[0] }}', '        run: echo "DIFF::step_timeout=ok"',
          '      - id: c', '        uses: ./.github/actions/c', '        with:', f'          v: {q(E)}',
          '      - shell: bash', '        env:', '          CO: ${{ steps.c.outputs.out }}', '          CI: ${{ steps.c.outputs.inner }}',
          '        run: |', '          echo "DIFF::comp_out=$CO"', '          echo "DIFF::comp_out_inner=$CI"',
          '      - id: d', '        uses: ./.github/actions/c',
          '      - shell: bash', '        env:', '          CO: ${{ steps.d.outputs.out }}',
          '        run: echo "DIFF::comp_default_out=$CO"',
          '      - id: f', '        continue-on-error: ${{ startsWith(fromJSON(\'[1]\'), \'Arr\') }}', '        shell: bash',
          '        run: exit 0']
    L += ['  b:', '    needs: a', '    runs-on: ubuntu-latest', f'    if: {q(COND)}', '    steps:',
          '      - shell: bash', '        env:', '          O: ${{ needs.a.outputs.o }}', '          P: ${{ needs.a.outputs.p }}',
          '        run: |', '          echo "DIFF::job_out=$O"', '          echo "DIFF::job_out_step=$P"',
          '          echo "DIFF::job_if=ran"']
    L += ['  mx:', '    runs-on: ubuntu-latest', '    strategy:', '      matrix:',
          f'        v: {q("${{ fromJSON(format(" + chr(39) + "[{0}]" + chr(39) + ", toJSON(" + D + "))) }}")}',
          '    steps:', '      - shell: bash', '        env:', '          V: ${{ matrix.v }}',
          '        run: echo "DIFF::matrix_v=$V"']
    L += ['  nm:', f'    name: {q("nm-" + E)}', '    runs-on: ubuntu-latest', '    steps:',
          '      - shell: bash', '        run: echo "DIFF::nm=ran"']
    L += ['  call:', '    uses: ./.github/workflows/_called.yml', '    with:', f'      v: {q(E)}']
    L += ['  callout:', '    needs: call', '    runs-on: ubuntu-latest', '    steps:', '      - shell: bash', '        env:',
          '          O: ${{ needs.call.outputs.o }}', '          I: ${{ needs.call.outputs.inner }}', '        run: |',
          '          echo "DIFF::call_out=$O"', '          echo "DIFF::call_out_inner=$I"']
    # needs.* / steps.* with case
    L += ['  nd:', '    needs: [a, nm]', '    runs-on: ubuntu-latest', '    steps:',
          '      - id: x', '        shell: bash', '        run: echo hi',
          '      - shell: bash', '        env:']
    nd = ["contains(needs.*.result, 'SUCCESS')", "contains(needs.*.result, 'success')", "contains(steps.*.outcome, 'Success')",
          "contains(steps.*.conclusion, 'success')", "join(needs.*.result, '+')", "join(steps.*.outcome)",
          "toJSON(needs.*.result)", "contains(needs.*.outputs.o, 'x')", "needs.*.result[0]", "toJSON(steps.*.outcome[0])",
          "contains(needs.a.result, 'SUCC')", "startsWith(needs.a.result, 'S')", "needs.A.RESULT == 'SUCCESS'",
          "contains(toJSON(needs), 'outputs')", "format('{0}', needs.a)", "format('{0}', needs.*.result)",
          "format('{0}', steps.x)", "join(steps.x)", "contains(steps.x, 'success')", "startsWith(steps, 'O')",
          "format('{0}', job)", "format('{0}', runner)", "format('{0}', strategy)", "format('{0}', github.event)",
          "contains(github, 'push')", "contains(runner, 'Linux')", "contains(job, 'success')", "contains(strategy, 0)",
          "join(github)", "join(runner)", "join(job)", "join(strategy, '-')", "toJSON(strategy.*)",
          "contains(strategy.*, 1)", "contains(runner.*, 'Linux')", "contains(job.*, 'success')", "contains(github.*, 'push')",
          "toJSON(job.*)", "toJSON(steps.x.*)", "toJSON(needs.a.*)"]
    L += [f'          ZD_N{i:03d}: {q("${{ toJSON(" + e + ") }}")}' for i, e in enumerate(nd)]
    L += ['        run: |'] + ['          ' + ln for ln in PRINT.splitlines()]
    nd_if = ["contains(needs.*.result, 'SUCCESS')", "contains(steps.*.outcome, 'SUCCESS')", "needs.a.result == 'SUCCESS'",
             "contains(needs.*.result, 'failure')", "startsWith(job.status, 'S')"]
    for i, c in enumerate(nd_if):
        L += [f'      - if: {q(c)}', '        shell: bash', f'        run: echo "DIFF::nd_if{i}=ran"']
    L += ['  ndj:', '    needs: [a, nm]', "    if: contains(needs.*.result, 'SUCCESS')", '    runs-on: ubuntu-latest',
          '    steps:', '      - shell: bash', '        run: echo "DIFF::ndj=ran"']
    write(os.path.join(wf, 'sites.yml'), L)
    # ---- status functions with case / names in strings (a job that fails on purpose)
    S = ['name: status', 'on: push', 'jobs:', '  st:', '    runs-on: ubuntu-latest', '    steps:',
         '      - id: f', '        shell: bash', '        run: exit 3']
    conds = ['ALWAYS()', 'Always()', 'FAILURE()', 'Failure() && true', "'always()' != ''", "format('{0}', 'failure()') != ''",
             "contains('failure()', 'fail')", 'toJSON(always())', 'always() && false', '!cancelled()', 'cancelled() == false',
             'success() || failure()', '${{ failure() }}', "failure() && contains(steps.*.outcome, 'FAILURE')",
             "failure() && steps.f.outcome == 'FAILURE'", "always() && job.status == 'FAILURE'",
             "always() && contains(job.status, 'FAIL')", "always() && startsWith(job.status, 'f')",
             "always() && format('{0}', job.status) == 'failure'", "always() && toJSON(steps.f.outcome) == '\"failure\"'",
             "always() && join(steps.*.outcome) == 'failure'", "always() && contains(toJSON(steps), 'failure')",
             "format('{0}', failure()) == 'true'", "toJSON(failure()) == 'true'", "join(fromJSON('[1]'), failure()) == '1'",
             "contains(format('{0}', always()), 'true')", "startsWith(toJSON(cancelled()), 'f')",
             "fromJSON(toJSON(failure()))", "fromJSON('[true]')[0] && failure()", "(failure())", "!(!failure())",
             "failure() == 'TRUE'", "failure() == 1", "always() != always()", "steps.f.conclusion == 'failure' && always()",
             "github.event_name == 'push' || always()", "success() == false", "failure() || false", "!success()"]
    for i, c in enumerate(conds):
        S += [f'      - if: {q(c)}', '        shell: bash', f'        run: echo "DIFF::st{i:02d}=ran"']
    write(os.path.join(wf, 'status.yml'), S)
    # ---- json: fromJSON depth, surrogates, numbers (risky, one per step)
    envs = {}
    for d in (62, 63, 64, 65, 66, 100, 1000):
        envs[f'DA{d}'] = '[' * d + '1' + ']' * d
        envs[f'DO{d}'] = '{"a":' * d + '1' + '}' * d
    J = ['name: json', 'on: push', 'env:'] + [f'  {k}: {q(v)}' for k, v in envs.items()]
    J += ['jobs:', '  js:', '    runs-on: ubuntu-latest', '    steps:']
    risky = []
    for k in envs:
        risky.append((f'depth_{k}', f"toJSON(fromJSON(env.{k})) != ''"))
    risky += [(f'depth_tojson_{k}', f"contains(toJSON(fromJSON(env.{k})), '1')") for k in ('DA64', 'DA65', 'DA100')]
    U = [("sur_eq_d800_dbff", "fromJSON('\"\\ud800\"') == fromJSON('\"\\udbff\"')"),
         ("sur_eq_d800_fffd", "fromJSON('\"\\ud800\"') == fromJSON('\"\\ufffd\"')"),
         ("sur_eq_d800_lit", "fromJSON('\"\\ud800\"') == '\ufffd'"),
         ("sur_starts_half", "startsWith(fromJSON('\"\\ud83d\\ude00\"'), fromJSON('\"\\ud83d\"'))"),
         ("sur_ends_half", "endsWith(fromJSON('\"\\ud83d\\ude00\"'), fromJSON('\"\\ude00\"'))"),
         ("sur_contains", "contains(fromJSON('\"a\\udc00b\"'), fromJSON('\"\\udc00\"'))"),
         ("sur_cmp", "fromJSON('\"\\ud800\"') < fromJSON('\"\\ue000\"')"),
         ("sur_cmp2", "fromJSON('\"\\ud800\"') > fromJSON('\"\\uffff\"')"),
         ("sur_arr", "contains(fromJSON('[\"\\ud800\"]'), fromJSON('\"\\udbff\"'))"),
         ("sur_key", "fromJSON('{\"\\ud800\":1,\"\\udbff\":2}')[fromJSON('\"\\ud800\"')]"),
         ("sur_upper", "fromJSON('\"\\uD800\"') == fromJSON('\"\\ud800\"')"),
         ("ws_nbsp", "fromJSON('\u00a01')"), ("ws_ideo", "fromJSON('1\u3000')"), ("ws_vt", "fromJSON('\u000b1')"),
         ("ws_ff", "fromJSON('\u000c1')"), ("ws_bom", "fromJSON('\ufeff1')"), ("ws_nul", "fromJSON(format('1{0}', fromJSON('\"\\u0000\"')))"),
         ("n_400_401", "fromJSON('1e400') == fromJSON('1e401')"), ("n_neg400", "fromJSON('-1e400')"),
         ("n_small", "fromJSON('1e-400')"), ("n_small_neg", "fromJSON('-1e-400') == 0"), ("n_arr400", "fromJSON('[1e400]')[0]"),
         ("n_obj400", "fromJSON('{\"a\":1e400}').a"), ("n_bigint30", "fromJSON('123456789012345678901234567890')"),
         ("n_bigint_eq", "fromJSON('123456789012345678901234567890') == 1.2345678901234568e29"),
         ("n_1e0", "fromJSON('1.0e0')"), ("n_E0", "fromJSON('1E+0')"), ("n_01e1", "fromJSON('0.1e1')"),
         ("n_u64", "fromJSON('18446744073709551615')"), ("n_u64p1", "fromJSON('18446744073709551616')"),
         ("n_i64min", "fromJSON('-9223372036854775808')"), ("n_i64min1", "fromJSON('-9223372036854775809')"),
         ("n_frac_long", "fromJSON('0.1000000000000000055511151231257827')"), ("n_dec_big", "fromJSON('79228162514264337593543950336.5')"),
         ("dup_nested", "toJSON(fromJSON('{\"a\":{\"b\":1},\"A\":{\"c\":2}}'))"), ("dup_three", "fromJSON('{\"a\":1,\"A\":2,\"a\":3}').A"),
         ("dup_arr", "toJSON(fromJSON('[{\"k\":1,\"K\":2},{\"k\":3}]'))"),
         ("esc_slash", "fromJSON('\"\\/\"')"), ("esc_nul", "toJSON(fromJSON('\"a\\u0000b\"'))"),
         ("esc_upper", "fromJSON('\"\\u00E9\"') == fromJSON('\"\\u00e9\"')"), ("str_ctrl_raw", "fromJSON(format('\"{0}\"', fromJSON('\"\\t\"')))"),
         ("top_str_ws", "fromJSON(' \"a\" ')"), ("empty_obj_ws", "toJSON(fromJSON('{ }'))"), ("nested_empty", "toJSON(fromJSON('[[ ],{ }]'))"),
         ]
    risky += U
    risky += [('dup2_A', """fromJSON('{"A":1,"a":2,"A":3}').a"""),
              ('dup2_A_json', """toJSON(fromJSON('{"A":1,"a":2,"A":3}'))"""),
              ('dup2_aaA', """fromJSON('{"a":1,"a":2,"A":3}').a"""),
              ('dup2_three_json', """toJSON(fromJSON('{"a":1,"A":2,"a":3}'))"""),
              ('dup2_order', """toJSON(fromJSON('{"a":1,"b":2,"a":3}'))"""),
              ('dup2_order_star', """join(fromJSON('{"a":1,"b":2,"a":3}').*, ',')"""),
              ('dup2_nested', """toJSON(fromJSON('{"x":{"a":1,"A":2,"a":3}}').x)"""),
              ('dup2_exact_obj', """toJSON(fromJSON('{"a":{"p":1},"a":{"q":2}}'))"""),
              ('big_u64max_eq', "fromJSON('18446744073709551615') == 18446744073709551616"),
              ('big_2p63_2047', "fromJSON('9223372036854777855') == 9223372036854777856"),
              ('big_2p63_2047_eq0', "fromJSON('9223372036854777855') == fromJSON('9223372036854775808')"),
              ('big_2p63_2047_fmt', "format('{0}', fromJSON('9223372036854777855'))"),
              ('big_1e20', "fromJSON('100000000000000016385') == 100000000000000016384"),
              ('big_neg', "fromJSON('-9223372036854777855') == -9223372036854777856"),
              ('big_arr', "fromJSON('[18446744073709551615]')[0] == 18446744073709551616"),
              ('big_u64_str', "format('{0}', fromJSON('18446744073709551615'))"),
              ('big_lit', "18446744073709551615 == 18446744073709551616"),
              ('big_dec', "fromJSON('18446744073709551615.0') == 18446744073709551616"),
              ('ctrl_raw_nl', """fromJSON(format('"a{0}b"', fromJSON('"\\n"')))"""),
              ('ctrl_raw_nul', """toJSON(fromJSON(format('"a{0}b"', fromJSON('"\\u0000"'))))"""),
              ('flat_json', """fromJSON('[{"o":{"x":1}},{"o":{"y":2}}]').*.o.*"""),
              ]
    for k, e in risky:
        J += [f'      - name: {k}', '        if: always()', '        continue-on-error: true', '        shell: bash', '        env:',
              f'          ZD_{k}: {q("${{ toJSON(" + e + ") }}")}', '          ZH_hex_' + k + ': ' + q('${{ ' + e + ' }}'),
              '        run: |'] + ['          ' + ln for ln in PRINT.splitlines()]
    J += ['      - if: always()', '        shell: bash', '        run: echo "DIFF::after_json=ok"']
    write(os.path.join(wf, 'json.yml'), J)
    # ---- composite action and called workflow
    A = ['name: c', 'inputs:', '  v:', f'    default: {q(E)}', 'outputs:', '  out:', f'    value: {q(E)}',
         '  inner:', '    value: ${{ steps.i.outputs.v }}', 'runs:', '  using: composite', '  steps:',
         '    - id: i', '      shell: bash', '      env:', '        IN: ${{ inputs.v }}', f'        CE: {q(E)}', '      run: |',
         '        echo "DIFF::comp_${{ inputs.v == \'' + EXP + '\' && \'eq\' || \'ne\' }}_in=$IN"',
         '        echo "DIFF::comp_env_${{ github.action }}=$CE"',
         f"        echo 'v={E}' >> \"$GITHUB_OUTPUT\"",
         f'    - if: {q(COND)}', '      shell: bash', '      run: echo "DIFF::comp_if_${{ github.action }}=ran"']
    write(os.path.join(fx, '.github', 'actions', 'c', 'action.yml'), A)
    C = ['name: called', 'on:', '  workflow_call:', '    inputs:', '      v:', '        type: string', '        required: true',
         '    outputs:', '      o:', f'        value: {q(E)}', '      inner:', '        value: ${{ jobs.cj.outputs.x }}',
         'jobs:', '  cj:', '    runs-on: ubuntu-latest', f'    if: {q(COND)}', '    env:', f'      CJ: {q(E)}',
         '    outputs:', f'      x: {q(E)}', '    steps:', '      - shell: bash', '        env:', '          IN: ${{ inputs.v }}',
         f'          SE: {q(E)}', '        run: |', '          echo "DIFF::call_in=$IN"', '          echo "DIFF::call_job_env=$CJ"',
         '          echo "DIFF::call_step_env=$SE"']
    write(os.path.join(wf, '_called.yml'), C)
    write(os.path.join(fx, 'README.md'), ['xz sites fuzz'])
    server(wf)
    print('EXP', EXP)


SERVER = [
    "toJSON('<&>')", "toJSON('''')", """toJSON(fromJSON('{"<":">"}'))""", """toJSON(fromJSON('["&"]'))""",
    "toJSON(1e-7)", "toJSON(0.1)", "format('{0}', 1e21)", "format('{0}', fromJSON('{}'))", """join(fromJSON('{"a":1}'))""",
    "startsWith(fromJSON('[1]'), 'Arr')", "'_' < 'a'", "fromJSON('[1,]')[0]", """fromJSON('{"A":1,"a":2}').A""",
    """fromJSON('{"a":1,"A":2,"a":3}').A""", """join(fromJSON('[{"a":1},{"a":2}]').*.a, '-')""", "1 == '(1)'",
    """contains(fromJSON('["x"]'), 'X')""", "fromJSON('[5,6]')[1.5]", """toJSON(fromJSON('{"b":1,"a":2}'))""",
    "format('{0:}', 1)", """toJSON(fromJSON('"\\u0085"'))""", """toJSON(fromJSON('"\\u2028"'))""",
    "contains('\u03a3', '\u03c2')", "fromJSON('18446744073709551615') == 18446744073709551616", "toJSON(fromJSON('{}'))",
    """toJSON(fromJSON('[1,[2,{"a":[]}]]'))""", """toJSON('\\"/')""",
    "format('{0}', 0.30000000000000004)", "toJSON(fromJSON('1.0'))", "toJSON(github.event_name)",
    """toJSON(fromJSON('"\\u001f\\u007f"'))""",
]


def server(wf):
    """Server-side sites: strategy.matrix values, job name, job if (GitHub evaluates them before the runner)."""
    L = ['name: server', 'on: push', 'jobs:', '  mx:', '    name: mx', '    runs-on: ubuntu-latest', '    strategy:',
         '      matrix:']
    L += [f'        k{i:02d}: [{q("${{ toJSON(" + e + ") }}")}]' for i, e in enumerate(SERVER)]
    L += ['    steps:', '      - shell: bash', '        env:']
    L += [f'          ZD_srvm{i:02d}: ${{{{ matrix.k{i:02d} }}}}' for i in range(len(SERVER))]
    L += [f'          ZD_srvr{i:02d}: {q("${{ toJSON(" + e + ") }}")}' for i, e in enumerate(SERVER)]
    L += ['        run: |'] + ['          ' + ln for ln in PRINT.splitlines()]
    for i, e in enumerate(SERVER[:20]):
        L += [f'  nm{i:02d}:', f'    name: {q("nm" + str(i) + "=${{ toJSON(" + e + ") }}")}', '    runs-on: ubuntu-latest',
              '    steps:', '      - shell: bash', f'        run: echo "DIFF::nm{i:02d}=ran"']
    write(os.path.join(wf, 'server.yml'), L)
    # job if: each value against the runner-side value from round 1
    J = ['name: serverif', 'on: push', 'jobs:']
    checks = [("toJSON('<&>')", "'\"<&>\"'"), ("""fromJSON('{"A":1,"a":2}').A""", '2'), ("toJSON(1e-7)", "'1E-07'"),
              ("format('{0}', fromJSON('{}'))", "'Object'"), ("fromJSON('[1,]')[0]", '1'), ("('_' < 'a')", 'false')]
    for i, (e, lit) in enumerate(checks):
        J += [f'  ji{i}:', '    runs-on: ubuntu-latest', f'    if: {q(e + " == " + lit)}', '    steps:',
              '      - shell: bash', f'        run: echo "DIFF::ji{i}=ran"']
    J += ['  jx:', '    runs-on: ubuntu-latest', '    continue-on-error: ' + q("${{ toJSON('<') != '\"<\"' }}"), '    steps:',
          '      - shell: bash', '        run: exit 1']
    J += ['  jxafter:', '    needs: jx', '    if: always()', '    runs-on: ubuntu-latest', '    steps:', '      - shell: bash',
          '        run: echo "DIFF::jx_result=${{ needs.jx.result }}"']
    write(os.path.join(wf, 'serverif.yml'), J)


def server2(n):
    """One job per SERVER expression: matrix value (server) and step env (runner)."""
    fx = os.path.join(ROOT, 'fixtures', f'xz-server{n}')
    shutil.rmtree(fx, ignore_errors=True)
    L = ['name: server2', 'on: push', 'jobs:']
    for i, e in enumerate(SERVER):
        L += [f'  s{i:02d}:', f'    name: s{i:02d}', '    runs-on: ubuntu-latest', '    strategy:', '      matrix:',
              f'        v: [{q("${{ toJSON(" + e + ") }}")}]', '    steps:', '      - shell: bash', '        env:',
              f'          ZD_m{i:02d}: ${{{{ matrix.v }}}}', f'          ZD_r{i:02d}: {q("${{ toJSON(" + e + ") }}")}',
              '        run: |'] + ['          ' + ln for ln in PRINT.splitlines()]
        L += [f'  i{i:02d}:', '    runs-on: ubuntu-latest', f'    if: {q("toJSON(" + e + ") != " + chr(39) + "~" + chr(39))}',
              '    steps:', '      - shell: bash', f'        run: echo "DIFF::if{i:02d}=ran"']
    write(os.path.join(fx, '.github', 'workflows', 'server2.yml'), L)
    write(os.path.join(fx, 'README.md'), ['xz server-side expression sites'])


if __name__ == '__main__':
    if sys.argv[1] == 'server':
        server2(sys.argv[2])
    else:
        sites(sys.argv[1])
