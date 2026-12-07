#!/usr/bin/env python3
"""XP: generate workflow_dispatch / workflow_call input fuzz fixtures.

Usage: python findings/xp_gen.py <fixture-dir-name> [...]   (writes fixtures/<name>/)
Each 'show' job prints one DIFF:: line per probe through env: V_<nn>_<label> (so quotes survive).
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MATRIX = "    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}\n    runs-on: ${{ matrix.os }}\n"
PRINT = ("        run: |\n"
         "          for v in $(compgen -e | grep '^V_' | sort); do printf 'DIFF::%s=%s\\n' \"${v#V_}\" \"$(printf '%s' \"${!v}\" | tr -d '\\r\\n')\"; done\n")


def probes(expr_name, kind):
    """expressions for one input (expr_name like inputs.x or inputs['a.b'])."""
    ev = expr_name.replace('inputs', 'github.event.inputs', 1)
    out = [f"${{{{ toJSON({expr_name}) }}}}|${{{{ toJSON({ev}) }}}}"]
    if kind in ('boolean', 'number', 'choice'):
        out.append(f"${{{{ {expr_name} == true }}}}|${{{{ {expr_name} == 'true' }}}}|${{{{ {expr_name} == 0 }}}}|"
                   f"${{{{ {expr_name} > 5 }}}}|${{{{ format('{{0}}', {expr_name}) }}}}|${{{{ {expr_name} && 'T' || 'F' }}}}")
    return out


def key(i, label):
    return 'V_%02d_%s' % (i, re.sub(r'[^A-Za-z0-9_]', '_', label))


def show_job(entries, extra_env=None, name='show'):
    """entries: list of (label, value-expression-text)."""
    s = f"  {name}:\n" + MATRIX + "    steps:\n      - shell: bash\n        env:\n"
    for i, (label, val) in enumerate(entries):
        s += f"          {key(i, label)}: {json.dumps(val)}\n"
    for k, v in (extra_env or {}).items():
        s += f"          {k}: {json.dumps(v)}\n"
    return s + PRINT


def input_entries(decls):
    """decls: list of (name, kind). Returns probe entries plus the whole contexts."""
    e = []
    for name, kind in decls:
        ref = f"inputs.{name}" if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*', name) else f"inputs['{name}']"
        for j, p in enumerate(probes(ref, kind)):
            e.append((f"{name}.{j}", p))
    e.append(("all.inputs", "${{ toJSON(inputs) }}"))
    e.append(("all.event", "${{ toJSON(github.event.inputs) }}"))
    e.append(("ev", "${{ github.event_name }}"))
    return e


def header(name, inputs_yaml, extra_on=''):
    return (f"name: {name}\nrun-name: q ${{{{ inputs.case || 'push' }}}}\non:\n  push:\n{extra_on}"
            f"  workflow_dispatch:\n    inputs:\n      case: {{type: string, default: {name}}}\n{inputs_yaml}jobs:\n")


# --- xp-dd: string defaults in YAML 1.1 forms ---
DD = ['017', '0o17', '1_000', '1:30', '190:20:30', '.inf', '-.inf', '.NaN', '+12', '1e3', '1.0',
      '-0', '0.0', '1.', 'Null', 'NULL', 'y', 'n', 'ON', 'Off', 'True', '2001-12-14', '0x1F', '.Inf']


def gen_dd():
    ins = ''.join(f"      s{i:02d}: {{type: string, default: {v}}}\n" for i, v in enumerate(DD))
    decls = [(f"s{i:02d}", 'string') for i in range(len(DD))]
    return {'xp-dd.yml': header('xp-dd', ins) + show_job(input_entries(decls))}


# --- xp-dt: typed defaults (number / boolean / choice) ---
DT = [('n0', 'number', '017'), ('n1', 'number', '0o17'), ('n2', 'number', '+12'), ('n3', 'number', '1.'),
      ('n4', 'number', '.5'), ('n5', 'number', '1E3'), ('n6', 'number', "' 7 '"), ('n7', 'number', '1_000'),
      ('n8', 'number', '0x1p4'), ('n9', 'number', "'-0'"),
      ('b0', 'boolean', 'True'), ('b1', 'boolean', 'TRUE'), ('b2', 'boolean', "' true'"), ('b3', 'boolean', "'False'"),
      ('b4', 'boolean', None),
      ('c0', 'choice', '007'), ('c1', 'choice', 'yes'), ('c2', 'choice', '0x10'), ('c3', 'choice', '1.0'),
      ('c4', 'choice', 'Off'), ('c5', 'choice', None)]
CHOICES = '[007, yes, 0x10, 1.0, Off, 1_000, x y]'


def gen_dt():
    ins = ''
    for n, k, d in DT:
        opt = f", options: {CHOICES}" if k == 'choice' else ''
        dd = f", default: {d}" if d is not None else ''
        ins += f"      {n}: {{type: {k}{opt}{dd}}}\n"
    return {'xp-dt.yml': header('xp-dt', ins) + show_job(input_entries([(n, k) for n, k, _ in DT]))}


# --- xp-dv: given values, odd names, choice with odd options ---
DV = [('s', 'string', 'hello'), ('b', 'boolean', None), ('bd', 'boolean', 'true'), ('n', 'number', '3'),
      ('c', 'choice', None), ('MyIn', 'string', 'dm'), ('a.b', 'string', 'dab'), ('1abc', 'string', 'd1'),
      ('-x', 'string', 'dx'), ('my input', 'string', 'dsp'), ('Über', 'string', 'du'), ('kebab-Case', 'string', 'dk')]


def gen_dv():
    ins = ''
    for n, k, d in DV:
        opt = f", options: {CHOICES}" if k == 'choice' else ''
        dd = f", default: {d}" if d is not None else ''
        ins += f"      {json.dumps(n) if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*', n) else n}: {{type: {k}{opt}{dd}}}\n"
    return {'xp-dv.yml': header('xp-dv', ins) + show_job(input_entries([(n, k) for n, k, _ in DV]))}


# --- xp-ctx: inputs in many places ---
def gen_ctx():
    ins = ("      w: {type: string, default: wv}\n      t: {type: number, default: 5}\n"
           "      coe: {type: boolean, default: true}\n      dir: {type: string, default: sub}\n")
    y = header('xp-ctx', ins).replace('jobs:\n', '')
    y += ("env:\n  WF: ${{ inputs.w }}|${{ toJSON(inputs.t) }}|${{ toJSON(inputs.coe) }}\n"
          "concurrency:\n  group: xp-ctx-${{ inputs.case }}-${{ github.sha }}-${{ inputs.w }}\n  cancel-in-progress: false\n"
          "jobs:\n"
          "  show:\n    name: show-${{ inputs.w }}-${{ matrix.os }}\n" + MATRIX +
          "    timeout-minutes: ${{ inputs.t || 7 }}\n"
          "    continue-on-error: ${{ inputs.coe || false }}\n"
          "    defaults:\n      run:\n        working-directory: ${{ inputs.dir || 'sub' }}\n"
          "    env:\n      JOB: ${{ inputs.w }}|${{ github.event.inputs.t }}\n"
          "    outputs:\n      o: ${{ steps.s.outputs.o }}\n"
          "    steps:\n      - uses: actions/checkout@v4\n"
          "      - id: s\n        name: step ${{ inputs.w }}\n        if: inputs.coe || github.event_name == 'push'\n        shell: bash\n"
          "        env:\n          STEP: ${{ inputs.t }}|${{ inputs.coe }}\n"
          "        run: |\n          echo \"DIFF::wf=$WF\"\n          echo \"DIFF::job=$JOB\"\n          echo \"DIFF::step=$STEP\"\n"
          "          echo \"DIFF::pwd=$(basename \"$PWD\")\"\n          echo \"o=${{ inputs.w }}-${{ inputs.t }}\" >> \"$GITHUB_OUTPUT\"\n"
          "      - uses: ./.github/actions/echo\n        with:\n          v: ${{ inputs.w }}-${{ inputs.t }}-${{ inputs.coe }}\n"
          "  after:\n    needs: show\n    if: ${{ inputs.coe || github.event_name == 'push' }}\n    runs-on: ubuntu-latest\n"
          "    steps:\n      - shell: bash\n        env:\n          O: ${{ needs.show.outputs.o }}\n"
          "        run: echo \"DIFF::needs_o=$O\"\n"
          "  red:\n" + MATRIX + "    steps:\n      - shell: bash\n        run: |\n          echo \"DIFF::red=${{ inputs.w }}\"\n          exit 3\n")
    act = ("name: echo\ndescription: d\ninputs:\n  v: {description: d}\nruns:\n  using: composite\n  steps:\n"
           "    - shell: bash\n      env:\n        V: ${{ inputs.v }}\n      run: echo \"DIFF::act=$V\"\n")
    return {'xp-ctx.yml': y, '../actions/echo/action.yml': act, '../../sub/README.md': 'sub\n'}


# --- xp-call / xp-callee / xp-both / xp-pc ---
def gen_call():
    caller_in = ("      flag: {type: boolean, default: true}\n      n: {type: number, default: 2.50}\n"
                 "      s: {type: string, default: '007'}\n")
    caller = header('xp-call', caller_in) + (
        "  c1:\n    uses: ./.github/workflows/xp-callee.yml\n    with:\n"
        "      cb: ${{ inputs.flag || false }}\n      cs: ${{ inputs.s }}\n"
        "  c2:\n    if: github.event_name == 'workflow_dispatch'\n    uses: ./.github/workflows/xp-callee.yml\n    with:\n"
        "      cn: ${{ inputs.n }}\n"
        "  c3:\n    uses: ./.github/workflows/xp-both.yml\n    with:\n      x: 8\n")
    callee_decl = [('cb', 'boolean'), ('cn', 'number'), ('cs', 'string'), ('dz', 'string'), ('flag', 'boolean'), ('n', 'number')]
    callee = ("name: xp-callee\nrun-name: q ${{ inputs.case || 'callee' }}\non:\n  workflow_call:\n    inputs:\n"
              "      cb: {type: boolean, default: false}\n      cn: {type: number, default: 1}\n"
              "      cs: {type: string, default: cdef}\n"
              "  workflow_dispatch:\n    inputs:\n      case: {type: string, default: xp-callee}\n"
              "      cs: {type: number, default: 9}\n      dz: {type: string, default: dzv}\n"
              "jobs:\n" + show_job(input_entries(callee_decl)))
    both = ("name: xp-both\nrun-name: q ${{ inputs.case || 'push' }}\non:\n  push:\n  workflow_call:\n    inputs:\n"
            "      x: {type: number, default: 7}\n      k: {type: string, default: kdef}\n"
            "      kb: {type: boolean, default: true}\n"
            "  workflow_dispatch:\n    inputs:\n      case: {type: string, default: xp-both}\n"
            "      x: {type: string, default: '5'}\n      d1: {type: string, default: d1v}\n"
            "jobs:\n" + show_job(input_entries([('x', 'number'), ('k', 'string'), ('kb', 'boolean'), ('d1', 'string')])))
    return {'xp-call.yml': caller, 'xp-callee.yml': callee, 'xp-both.yml': both}


def gen_inf():
    ins = "      ni: {type: number, default: Infinity}\n      nn: {type: number, default: .inf}\n"
    e = [("ni.0", "${{ toJSON(inputs.ni) }}"), ("ni.1", "${{ inputs.ni }}|${{ github.event.inputs.ni }}|${{ inputs.ni > 5 }}"),
         ("nn.0", "${{ inputs.nn }}|${{ github.event.inputs.nn }}")]
    return {'xp-inf.yml': header('xp-inf', ins) + show_job(e[1:], name='plain') + show_job(e[:1], name='json')}


def gen_req():
    ins = ("      r1: {type: string, required: True}\n      r2: {type: string, required: TRUE}\n"
           "      r3: {type: boolean, required: true}\n      r4: {type: number, required: True}\n")
    return {'xp-req.yml': header('xp-req', ins) + show_job(input_entries(
        [('r1', 'string'), ('r2', 'string'), ('r3', 'boolean'), ('r4', 'number')]))}


SINGLES = {
    'xp-r-0b101': "      s: {type: string, default: 0b101}\n",
    'xp-r-sexa': "      n: {type: number, default: 1:30}\n",
    'xp-r-exprdef': "      s: {type: string, default: '${{ github.ref }}'}\n",
    'xp-lim26': ''.join(f"      i{i:02d}: {{type: string, default: d{i}}}\n" for i in range(25)),
}


def gen_single(fixture):
    y = header(fixture, SINGLES[fixture]) + show_job([("all.inputs", "${{ toJSON(inputs) }}"), ("ev", "${{ github.event_name }}")])
    return {fixture + '.yml': y}


def gen_dt2():
    y = gen_dt()['xp-dt.yml'].replace('xp-dt', 'xp-dt2').replace("      b2: {type: boolean, default: ' true'}\n", '')
    return {'xp-dt2.yml': y}


def gen_ctx2():
    parts = gen_ctx()
    y = parts['xp-ctx.yml'].replace('xp-ctx', 'xp-ctx2').replace(
        "timeout-minutes: ${{ inputs.t || 7 }}", "timeout-minutes: ${{ fromJSON(inputs.t || 7) }}").replace(
        'DIFF::pwd=', 'DIFF::dir=')
    return {'xp-ctx2.yml': y, '../actions/echo/action.yml': parts['../actions/echo/action.yml'],
            '../../sub/README.md': 'sub\n'}


def callee_text(name, dispatch=''):
    e = [("s", "${{ toJSON(inputs.s) }}"), ("b", "${{ toJSON(inputs.b) }}"), ("case", "${{ toJSON(inputs.case) }}"),
         ("x", "${{ toJSON(inputs.x) }}"), ("all.inputs", "${{ toJSON(inputs) }}"), ("all.event", "${{ toJSON(github.event.inputs) }}")]
    return (f"name: {name}\non:\n  workflow_call:\n    inputs:\n      s: {{type: string}}\n"
            f"      b: {{type: boolean, default: false}}\n{dispatch}jobs:\n" + show_job(e))


def gen_callin():
    caller = header('xp-ci', "      s: {type: string, default: sdef}\n      b: {type: boolean, default: true}\n"
                    "      x: {type: string, default: xdef}\n") + (
        "  own:\n" + MATRIX + "    steps:\n      - shell: bash\n        env:\n          V: ${{ toJSON(inputs.s) }}|${{ toJSON(inputs.b) }}\n"
        "        run: echo \"DIFF::own=$V\"\n"
        "  c1:\n    uses: ./.github/workflows/xp-ci-callee.yml\n    with:\n      s: ${{ inputs.s }}\n      b: ${{ inputs.b || false }}\n"
        "  c2:\n    uses: ./.github/workflows/xp-ci-callee2.yml\n    with:\n      s: ${{ inputs.s }}\n      b: ${{ inputs.b || false }}\n")
    d2 = "  workflow_dispatch:\n    inputs:\n      s: {type: string, default: callee-def}\n      z: {type: string, default: zz}\n"
    return {'xp-ci.yml': caller, 'xp-ci-callee.yml': callee_text('xp-ci-callee'),
            'xp-ci-callee2.yml': callee_text('xp-ci-callee2', d2)}


def gen_tmo():
    y = header('xp-tmo', "      t: {type: number, default: 5}\n") + (
        "  tmo:\n" + MATRIX + "    timeout-minutes: ${{ inputs.t || 7 }}\n    steps:\n      - shell: bash\n"
        "        run: echo \"DIFF::ran=yes\"\n"
        "  red:\n" + MATRIX + "    steps:\n      - shell: bash\n        run: |\n          echo \"DIFF::red=1\"\n          exit 3\n")
    return {'xp-tmo.yml': y}


def gen_boolsp():
    y = header('xp-boolsp', "      b: {type: boolean, default: ' true'}\n") + show_job(input_entries([('b', 'boolean')]))
    return {'xp-boolsp.yml': y}


def gen_callname():
    caller = header('xp-cn', "      s: {type: string, default: sdef}\n      x: {type: string, default: xdisp}\n") + (
        "  c:\n    uses: ./.github/workflows/xp-cn-callee.yml\n    with:\n      q: ${{ inputs.s }}\n"
        "      r: lit-${{ inputs.s }}\n      p: ${{ inputs.q }}\n      x: from-with\n")
    e = [(n, "${{ toJSON(inputs.%s) }}" % n) for n in ('q', 'r', 'p', 'x', 's', 'case')] + [
        ("all.inputs", "${{ toJSON(inputs) }}")]
    callee = ("name: xp-cn-callee\non:\n  workflow_call:\n    inputs:\n      q: {type: string}\n      r: {type: string}\n"
              "      p: {type: string}\n      x: {type: string}\njobs:\n" + show_job(e))
    return {'xp-cn.yml': caller, 'xp-cn-callee.yml': callee}


def gen_dispdef():
    ins = ("      s1: {type: string, default: 017}\n      s2: {type: string, default: 1_000}\n"
           "      s3: {type: string, default: 1e3}\n      s4: {type: string, default: ON}\n"
           "      c: {type: choice, options: [yes, 1.0, x], default: yes}\n")
    return {'xp-dispdef.yml': header('xp-dispdef', ins) + show_job(input_entries(
        [('s1', 'string'), ('s2', 'string'), ('s3', 'string'), ('s4', 'string'), ('c', 'choice')]))}


GENS = {'callname': gen_callname, 'dispdef': gen_dispdef, 'dt2': gen_dt2, 'ctx2': gen_ctx2, 'callin': gen_callin, 'tmo': gen_tmo, 'boolsp': gen_boolsp,
        'inf': gen_inf, 'req': gen_req, 'dd': gen_dd, 'dt': gen_dt, 'dv': gen_dv, 'ctx': gen_ctx, 'call': gen_call}


def write(fixture, parts):
    wf = os.path.join(ROOT, 'fixtures', fixture, '.github', 'workflows')
    os.makedirs(wf, exist_ok=True)
    for name, text in parts.items():
        p = os.path.normpath(os.path.join(wf, name))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8', newline='\n').write(text)


if __name__ == '__main__':
    fixture, gens = sys.argv[1], sys.argv[2:]
    if fixture in SINGLES:
        write(fixture, gen_single(fixture))
    for g in gens:
        write(fixture, GENS[g]())
    print('wrote', fixture, gens)
