"""WQ: generate fixtures/wq-cmp1 (expression compares and string functions).

python findings/wq_gen.py
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def q(s):
    return "'" + s.replace("'", "''") + "'"


# A: an operand that holds a comparison (not replaced by lci's rewrite)
A = {
    'A01': "(1 == 1) == '+1'",
    'A02': "((1 == 1) && 0.5) == '.5'",
    'A03': "((1 == 1) && '_') < 'a'",
    'A04': "((1 == 1) && 'Σ') == 'ς'",
    'A05': "((1 == 1) && 5) == '(5)'",
    'A06': "((1 == 1) && 0) == 'strategy.job-index'",
    'A07': "((1 == 1) && 1e308) < 'Infinity'",
    'A08': "format('{0}{1}', 1 == 1, '_') < 'truea'",
    'A09': "(github.run_number > 0 && steps.s.outputs.delta) > 0",
    'A11': "!(1 == 2) == '+1'",
    'A12': "true == '+1'",
    'A13': "((1 == 1) && 'a') == 'A'",
    'A14': "((1 == 1) && 'K') == 'k'",
    'A15': "(1 == 1) != '+1'",
    'A18': "contains(format('{0}', (1 == 1) == '+1'), 'true')",
    'A20': "(1 == 2 || '+1') == 1",
    'A21': "(1 == 2 || '_') >= 'a'",
    'A22': "('_' == '_' && '_') < 'a'",
    'A23': "(true == false || 'ı') == 'I'",
    'A24': "(1 == 1 && 'ſ') == 's'",
    'A25': "(1 < 2 && '0x10') == 16",
    'A26': "(1 < 2 && ' 0x10 ') == 16",
    'A27': "(1 < 2 && 'github.run_number') == github.run_number",
    'A28': "(1 < 2 && 'true') == true",
    'A29': "(1 < 2 && '1.') == 1",
    'A30': "(1 < 2 && '007') == 7",
    'A31': "(1 < 2 && 'INFINITY') > 1",
    'A32': "(1 < 2 && '1_000') == 1000",
}

# U: case pairs from newer Unicode versions (Go 1.27 = Unicode 17)
PAIRS = [
    ('u01', '\u0264', '\ua7cb'),  # Unicode 16
    ('u02', '\ua7cd', '\ua7cc'),  # 16
    ('u03', '\u1c8a', '\u1c89'),  # 16
    ('u04', '\ua7db', '\ua7da'),  # 16
    ('u05', '\u019b', '\ua7dc'),  # 16
    ('u06', '\U00010d70', '\U00010d50'),  # Garay 16
    ('u07', '\U00016ebb', '\U00016ea0'),  # Beria Erfe 17
    ('u08', '\U00010597', '\U00010570'),  # Vithkuqi 14
    ('u09', '\U00010428', '\U00010400'),  # Deseret (old)
    ('u10', '\u10d0', '\u1c90'),  # Georgian 11
    ('u11', '\U0001e922', '\U0001e900'),  # Adlam 9
    ('u12', '\ua7c1', '\ua7c0'),  # 14
    ('u13', '\ua7d1', '\ua7d0'),  # 14
    ('u14', '\u2c5f', '\u2c2f'),  # Glagolitic 14
    ('u15', '\U000104d8', '\U000104b0'),  # Osage 9
    ('u16', '\U00010cc0', '\U00010c80'),  # Old Hungarian 8
    ('u17', '\U000118c0', '\U000118a0'),  # Warang Citi 7
    ('u18', '\U00016e60', '\U00016e40'),  # Medefaidrin 11
    ('u19', '\u00e9', '\u00c9'),  # control
]
U = {}
for k, lo, up in PAIRS:
    K = k.upper()
    U[K + '_eq'] = f"{q(lo)} == {q(up)}"
    U[K + '_lt'] = f"{q(lo)} < {q(up)}"
    U[K + '_gt'] = f"{q(lo)} > {q(up)}"
    U[K + '_con'] = f"contains({q('x' + lo + 'y')}, {q(up)})"
    U[K + '_sw'] = f"startsWith({q(up + 'z')}, {q(lo)})"
    U[K + '_ew'] = f"endsWith({q('z' + lo)}, {q(up)})"
    U[K + '_carr'] = f"contains(fromJSON('[\"{up}\"]'), {q(lo)})"
    U[K + '_prop'] = f"fromJSON('{{\"{lo}\":1}}')[{q(up)}]"
    U[K + '_dup'] = f"toJSON(fromJSON('{{\"{lo}\":1,\"{up}\":2}}'))"

# N: string to number edges
N = {
    'N01': "'infinity' > 1e308",
    'N02': "'+Infinity' > 1e308",
    'N03': "'-INFINITY' < -1e308",
    'N04': "fromJSON('\"\\u001c1\"') == 1",
    'N05': "fromJSON('\"\\u001f1\"') == 1",
    'N06': "fromJSON('\"\\u200b1\"') == 1",
    'N07': "fromJSON('\"\\ufeff1\"') == 1",
    'N08': "fromJSON('\"\\u00851\"') == 1",
    'N09': "fromJSON('\"\\u180e1\"') == 1",
    'N10': "fromJSON('\"1\\u3000\"') == 1",
    'N11': "'0X10' == 16",
    'N12': "'0o37777777777' == -1",
    'N13': "'0o40000000000' == 0",
    'N14': "'1.e1' == 10",
    'N15': "'1e1000000000000' > 1",
    'N16': "'3e-324' > 0",
    'N17': "'2e-324' > 0",
    'N18': "'0xFFFFFFFF' == -1",
    'N19': "'0x0000000010' == 16",
    'N20': "'+.5' == 0.5",
    'N21': "'1e' == 1",
    'N22': "'.' == 0",
    'N23': "'-' == 0",
    'N24': "'+' == 0",
    'N25': "'∞' > 1",
    'N26': "'-nan' == 0",
    'N27': "'1d' == 1",
    'N28': "'0x' == 0",
    'N29': "'0o' == 0",
    'N30': "'0b1' == 1",
    'N31': "'1e+308' < '1e309'",
    'N32': "'Infinity' == 'INFINITY'",
    'N33': "'0x7fffffff' > '0x80000000'",
    'N34': "'2' > '10'",
    'N35': "1 < '1e309'",
    'N36': "'-0x10' == -16",
    'N37': "fromJSON('\"\\u00a01\\u2028\"') == 1",
    'N38': "fromJSON('\"\\u00001\"') == 1",
}

# I: object and array identity in contains() and ==
I = {
    'I01': "contains(fromJSON(env.J), fromJSON(env.J)[0])",
    'I02': "contains(needs.*.outputs, needs.a.outputs)",
    'I03': "contains(steps.*.outputs, steps.s.outputs)",
    'I04': "contains(github.event.commits, github.event.commits[0])",
    'I05': "contains(github.event.commits.*.author, github.event.head_commit.author)",
    'I06': "github.event.commits[0] == github.event.commits[0]",
    'I07': "github.event.commits[0].author == github.event.commits[0]['author']",
    'I08': "needs.a.outputs == needs.a.outputs",
    'I09': "steps.s.outputs == steps.s.outputs",
    'I10': "contains(github.event.commits.*.message, 'fixture')",
    'I11': "contains(github.event.commits.*.message, 'FIXTURE WQ-CMP2')",
    'I12': "contains(join(github.event.commits.*.message), 'WQ')",
    'I13': "contains(needs.*.result, 'SUCCESS')",
    'I14': "contains(fromJSON('[[1]]'), fromJSON('[1]'))",
    'I15': "contains(steps.*.conclusion, 'Success')",
    'I16': "github.event.commits[0] == github.event.head_commit",
    'I17': "contains(github.event.commits.*.id, github.sha)",
    'I18': "contains(github.event.commits.*.id, github.event.after)",
    'I19': "github.event.repository == github.event.repository",
    'I20': "contains(fromJSON(env.J).*, fromJSON(env.J)[0])",
    'I21': "contains(github.event.commits.*.author, github.event.commits[0].author)",
    'I22': "needs.a == needs.a",
    'I23': "contains(needs.*, needs.a)",
    'I24': "contains(steps.*, steps.s)",
    'I25': "contains(github.event.*, github.event.repository)",
    'I26': "contains(needs.a.outputs.*, needs.a.outputs.o)",
    'I27': "github.event.head_commit.message == github.event.commits[0].message",
    'I28': "contains(github.event.commits[0], 'x')",
}

# S: operand scoping and controls
S = {
    'S01': "!'' == 'a'",
    'S02': "!'a' != 'b'",
    'S03': "'a' == !''",
    'S05': "fromJSON('[1]')[0] == '+1'",
    'S07': "(1) == '+1'",
    'S09': "!('a' == 'b') == '+1'",
    'S10': "'a' == 'A' && 'b' < 'C'",
    'S11': "'b' < 'C'",
    'S12': "'[' < 'a'",
    'S13': "!!'0' == true",
    'S14': "!fromJSON('[]') == false",
    'S15': "('a' || 'b') == 'A'",
    'S16': "('' || 0 || null) == ''",
    'S17': "(null && 'x') == ''",
    'S18': "format('{0}', null == '') == 'true'",
    'S19': "join(fromJSON('[\"_\", \"a\"]'), 'Σ') == '_ςa'",
    'S20': "startsWith(github.ref, 'REFS/HEADS/FX/WQ')",
    'S21': "endsWith(github.repository, 'LCI-DIFFTEST')",
    'S22': "contains(github.ref, 'Wq-Cmp')",
    'S23': "github.ref_name == 'FX/WQ-CMP2'",
    'S24': "'1.10.0' >= '1.9'",
    'S25': "'v2' > 'V10'",
    'S26': "'release_1' < 'releaseA'",
    'S27': "'ß' == 'SS'",
    'S28': "'ß' == 'ẞ'",
    'S29': "contains('STRASSE', 'ß')",
    'S30': "'ǆ' == 'ǅ'",
    'S31': "'ǅ' == 'Ǆ'",
    'S32': "'ΐ' == 'Ϊ́'",
    'S33': "'ﬀ' == 'FF'",
    'S34': "startsWith('İstanbul', 'i')",
    'S35': "'é' == 'é'",
    'S36': "contains('a\u00ad', 'a')",
    'S37': "'\u00b5' == '\u039c'",
    'S38': "'\u03c2' < '\u03c3'",
    'S39': "'\u1e9e' < '\u00df'",
}

PRINT = 'bash p.sh {p}'


def batch(name, prefix, cases):
    lines = [f"      - name: {name}", "        if: always()", "        shell: bash", "        env:"]
    for k, e in cases.items():
        lines.append(f"          {prefix}_{k}: " + q("${{ " + e + " }}"))
    lines.append(f"        run: bash p.sh {prefix}_")
    return '\n'.join(lines)


JIF = {
    'j01': "(1 == 1) == '+1'",
    'j02': "((1 == 1) && 'Σ') == 'ς'",
    'j03': "'\u0264' == '\ua7cb'",
    'j04': "startsWith(github.ref, 'REFS/HEADS/FX/')",
    'j05': "((1 == 1) && '_') < 'a'",
    'j06': "'+1' == 1",
    'j07': "'\U00010597' == '\U00010570'",
    'j08': "contains(github.event.commits, github.event.commits[0])",
}


def main():
    d = os.path.join(ROOT, 'fixtures', 'wq-cmp2')
    os.makedirs(os.path.join(d, '.github', 'workflows'), exist_ok=True)
    with open(os.path.join(d, 'p.sh'), 'w', newline='\n', encoding='utf-8') as f:
        f.write('''# print each env var that starts with $1 as DIFF::<name>=<value>
# values outside [A-Za-z0-9_.+-] are printed as len:hex
for k in $(compgen -e | grep "^$1" | sort); do
  v="${!k}"
  if [[ "$v" =~ ^[A-Za-z0-9_.+-]*$ ]]; then
    echo "DIFF::$k=$v"
  else
    echo "DIFF::$k=h${#v}_$(printf %s "$v" | od -An -tx1 | tr -d ' \\n')"
  fi
done
''')
    with open(os.path.join(d, 'gate.sh'), 'w', newline='\n', encoding='utf-8') as f:
        f.write('# release gate: deploy only when the coverage delta is positive\necho "DIFF::gate_$1=ran"\n')
    json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(d, 'difftest.json'), 'w'))
    mat = "    strategy:\n      fail-fast: false\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n    runs-on: ${{ matrix.os }}\n"
    wf = ["name: wq-cmp", "on: push", "jobs:",
          "  a:", mat.rstrip('\n'),
          "    outputs:", "      o: ${{ steps.o.outputs.v }}",
          "    steps:",
          "      - id: o", "        shell: bash", "        run: echo v=1 >> \"$GITHUB_OUTPUT\"",
          "  cases:", "    needs: a", mat.rstrip('\n'),
          "    env:", "      J: '[{\"a\":1},{\"b\":2}]'",
          "    steps:",
          "      - uses: actions/checkout@v4",
          "      - id: s", "        shell: bash",
          "        run: |", "          echo 'delta=+2' >> \"$GITHUB_OUTPUT\"", "          echo 'ver=1.10.0' >> \"$GITHUB_OUTPUT\"",
          batch('A', 'A', A), batch('U', 'U', U), batch('N', 'N', N), batch('I', 'I', I), batch('S', 'S', S),
          "      - name: gate delta - planted, +2 read through a nested compare",
          "        if: " + q("(github.run_number > 0 && steps.s.outputs.delta) > 0"),
          "        shell: bash", "        run: bash gate.sh delta",
          "      - name: gate branch",
          "        if: " + q("startsWith(github.ref, 'refs/heads/FX/WQ')"),
          "        shell: bash", "        run: bash gate.sh branch",
          "      - name: gate version (string compare)",
          "        if: " + q("steps.s.outputs.ver >= '1.9'"),
          "        shell: bash", "        run: bash gate.sh version",
          "  planted:", mat.rstrip('\n'),
          "    steps:",
          "      - name: sigma check - planted red, exit 1 on GitHub",
          "        shell: bash",
          "        run: " + q("exit ${{ ((1 == 1) && 'Σ') == 'ς' && 1 || 0 }}"),
          "  green:", mat.rstrip('\n'),
          "    steps:",
          "      - shell: bash", "        run: echo DIFF::green=ok",
          ]
    for k, e in JIF.items():
        wf += [f"  {k}:", "    if: " + q(e), mat.rstrip('\n'), "    steps:",
               "      - shell: bash", f"        run: echo DIFF::jif_{k}=ran"]
    with open(os.path.join(d, '.github', 'workflows', 'cmp.yml'), 'w', newline='\n', encoding='utf-8') as f:
        f.write('\n'.join(wf) + '\n')
    print('cases', len(A) + len(U) + len(N) + len(I) + len(S), 'jif', len(JIF))


main()
