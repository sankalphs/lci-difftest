#!/usr/bin/env python3
"""QO generator: expression fuzz in job-level places that GitHub evaluates on its server.

Fixture qo-fz (all jobs ubuntu-latest):
  mx.yml   strategy.matrix values (server): one leg per job, ~45 keys `cNNN: ['${{ EXPR }}']`,
           a step prints toJSON(matrix.cNNN) as DIFF::cNNN=...  (safe cases only)
  jif.yml  job if: one job per case; collector job prints DIFF::<id>=needs.<id>.result
  nm.yml   job name: one job per risky case `name: <id> ${{ EXPR }}`; collector prints results
Reuses the QK tables (findings/qk_gen.py).
Usage: python findings/qo_gen.py
"""
import importlib.util, json, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location('qk_gen', os.path.join(ROOT, 'findings', 'qk_gen.py'))
qk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(qk)


def q(s):
    # YAML double-quoted; escape characters YAML does not allow raw or reads as line breaks
    import unicodedata
    out = json.dumps(s, ensure_ascii=False)
    return ''.join('\\u%04x' % ord(ch) if (unicodedata.category(ch) in ('Cc', 'Cf', 'Zl', 'Zp', 'Cs') and ch not in '\n\t')
                   else ch for ch in out)


# contexts that job if:/name:/matrix cannot read (GitHub refuses the file)
BAD_CTX = re.compile(r'\b(env|steps|job|runner|strategy|secrets)\b(\.|\[)')


def sq(s):  # expression string literal
    return "'" + s.replace("'", "''") + "'"


FOLD = [('Σ', 'ς'), ('σ', 'ς'), ('ſ', 's'), ('ſ', 'S'), ('ı', 'i'), ('ı', 'I'), ('İ', 'i'), ('İ', 'I'),
        ('\u212a', 'k'), ('\u2126', 'ω'), ('\u212b', 'å'), ('ǅ', 'ǆ'), ('ǅ', 'Ǆ'), ('ϐ', 'β'), ('ẞ', 'ß'),
        ('µ', 'μ'), ('\u0345', 'ι'), ('ϑ', 'θ'), ('ϕ', 'Φ'), ('ϰ', 'κ'), ('ẛ', 'ṡ'), ('ß', 'SS'), ('ﬀ', 'FF'),
        ('Ꞵ', 'ꞵ'), ('ɤ', 'Ɤ'), ('𐐀', '𐐨'), ('ᲀ', 'в'), ('ᾳ', 'ᾼ'), ('ǰ', 'J̌'), ('Ⱥ', 'ⱥ')]
FOLD_OPS = {
    'eq': lambda a, b: '%s == %s' % (sq(a), sq(b)),
    'ct': lambda a, b: 'contains(%s, %s)' % (sq('x' + a + 'y'), sq(b)),
    'sw': lambda a, b: 'startsWith(%s, %s)' % (sq(a + 'y'), sq(b)),
    'ew': lambda a, b: 'endsWith(%s, %s)' % (sq('x' + a), sq(b)),
    'ca': lambda a, b: "contains(fromJSON(%s), %s)" % (sq(json.dumps([a], ensure_ascii=False)), sq(b)),
    'pk': lambda a, b: "toJSON(fromJSON(%s)[%s])" % (sq(json.dumps({a: 1}, ensure_ascii=False)), sq(b)),
}

TJ_CHARS = ['<', '>', '&', "'", '"', '\\', '/', '+', '`', '=', 'é', '中', '😀', '\u0085', '\u2028', '\u2029',
            '\u007f', '\u00a0', '\ufeff', '\u200b', '\t', '\n', '\r', '\u0001', '\u001f', '%', '$', '{', '}', '~',
            '\u00ad', '\ud7ff', '\ue000', '\u0080', '\u009f']
TJ_MORE = ["toJSON(fromJSON('{\"<\":\"&\"}'))", "toJSON(fromJSON('[\"\\u0085\",\"<\"]'))",
           "toJSON(fromJSON('\"\\u003c\"'))", "toJSON(format('{0}', '<'))", "toJSON(toJSON('<'))",
           "toJSON(fromJSON('{\"a\":{\"b\":\"<>\"}}'))", "toJSON(fromJSON('[]'))", "toJSON(fromJSON('{}'))",
           "toJSON(null)", "toJSON(true)", "toJSON(fromJSON('[1e21,0.1,5e-324,1.0,-1.5e-7]'))",
           "toJSON(fromJSON('{\"k\":1.0000000000000002}'))", "toJSON(fromJSON('\"\\ud83d\"'))",
           "fromJSON(toJSON('<')) == '<'", "length(toJSON('<'))" if False else "toJSON('<') == '\"<\"'",
           "contains(toJSON('<'), '003c')", "contains(toJSON('<'), '003C')", "startsWith(toJSON('&'), '\"\\')"]

FMT = ["format('{0}{1}', 'a', 'b')", "format('{{{0}}}', 1)", "format('{0}{0}', 'x')", "format('{1}{0}', 'a', 'b')",
       "format('{0}', '{1}')", "format('{0}', null)", "format('{0}', true)", "format('{0}', fromJSON('[1]'))",
       "format('{0}', fromJSON('{}'))", "format('{0}', 1e-7)", "format('{0}', 2147483648)", "format('}}{{')",
       "format('{0}', '')", "format('a')", "format('{0}', fromJSON('null'))", "format('{0}', 0x1F)",
       "format('{0}', fromJSON('\"x\"'))", "format('{0}{1}{2}{3}{4}{5}{6}{7}{8}{9}{10}', 0,1,2,3,4,5,6,7,8,9,'A')",
       "format('{0}', 1.0)", "format('{0}', 100000000000000000000)", "format('{0}', -1.5)",
       "format('{0}', fromJSON('-0'))", "format('{0}', 0xFFFFFFFF)", "format('{0}', 0x80000000)",
       "format('{0}', 0o17)", "format('{0}', fromJSON('0x10'))", "format('{0}', fromJSON('1e400'))",
       "format('{0}', fromJSON('NaN'))" if False else "format('{0}', fromJSON('Infinity'))",
       "format('{0}', fromJSON('-Infinity'))", "format('{0}', fromJSON('[{\"a\":1}]').*.a)",
       "format('{0} {1}', fromJSON('[1]'), fromJSON('{}'))", "format('{0}', fromJSON('9007199254740993'))",
       "format('{0}', fromJSON('12345678901234567890'))", "format('{0}', fromJSON('1E+2'))",
       "format('{0}', 1.7976931348623157e308)", "format('{0}', 5e-324)", "format('{0}', fromJSON('0.1e1'))"]

# safe JSON in fromJSON (standard), for the matrix channel
JSONS = ['1', '-1', '1.5', '1e2', '1E-2', '0', '-0', '0.0', 'true', 'false', 'null', '"s"', '""', '[]', '{}',
         '[1,[2,{"a":3}]]', '{"a":{"b":[1,2]}}', '"\\u0041"', '"\\/"', '"\\b\\f"', '" "', '9007199254740993',
         '1.0000000000000002', '123456789012345678901234567890', '-9223372036854775809', '18446744073709551616',
         '9223372036854775807', '9223372036854775808', '-9223372036854775808', '79228162514264337593543950335',
         '79228162514264337593543950336', '1.5e300', '4.9e-324', '1e-400', '0.1', '100', '1.10', '[1.10]',
         '{"a":1,"a":2}', '{"A":1,"a":2}', '{"a":1,"A":2}.a' if False else '{"x":1,"X":2,"x":3}']

# odd JSON (risky): name channel
ODD_JSON = ['NaN', 'Infinity', '-Infinity', '1e400', '0x10', '010', '.5', "'a'", '{a:1}', '[1,/*c*/2]',
            '//c\n1', 'undefined', '[1,]', '{"a":1,}', '1 2', '1,', '[1,,2]', '+1', '-.5', '1.', '00',
            'TRUE', 'True', 'nul', '"\\x41"', '"a\tb"', '{"a":1}x', '[1]]', '', ' ', '/*x*/', '"\\u00"',
            "{'a':'b'}", '[NaN]', '-0.0', '1e05', '0x7FFFFFFFFFFFFFFF', '"\\ud800"', '1E400', 'new Date(1)',
            '[1e400]', '{"a":-Infinity}', 'Infinity1', '9e9999']

FMT_RISKY = ["format('{0:}', 1)", "format('{0:x}', 255)", "format('{0,5}', 1)", "format('{0 }', 1)",
             "format('{ 0}', 1)", "format('{00}', 1)", "format('{1}', 1)", "format('{', 1)", "format('}', 1)",
             "format('{0}{', 1)", "format('{-1}', 1)", "format('{0:D3}', 1)", "format('{2147483648}', 1)",
             "format('{0}')", "format(1, 2)", "format(true)", "format('{0}', 1,)", "format('{0:N}', 1.5)",
             "format('{a}', 1)", "format('{0}}', 1)", "format('{{0}', 1)", "format('{0,}', 1)",
             "format('{0:{1}}', 1, 2)", "format('{١}', 1)", "format('{0}', 1, 2)", "format(null)"]

TRUTHY = ["fromJSON('0.0')", "fromJSON('[]')", "fromJSON('{}')", "format('{0}', false)",
          "-0", "-0.0", "0x0", "case(true, 0, 1)", "case(true, 'false', 1)", "fromJSON('\"0\"')", "0.0", "null",
          "fromJSON('null')", "!fromJSON('[]')", "fromJSON('[]').*", "toJSON(null)", "join(fromJSON('[]'))",
          "fromJSON('NaN')", "fromJSON('-0')", "fromJSON('false')", "fromJSON('\"false\"')", "5e-324",
          "fromJSON('1e-400')", "fromJSON('[0]')[0]", "fromJSON('[false]').*", "fromJSON('{\"a\":0}').*",
          "github.nope", "github.event.nope.x", "toJSON(false)", "fromJSON(toJSON(false))",
          "fromJSON('0x0')", "fromJSON('0.0e5')", "case(false, 1, '')", "1 && 0", "0 || ''", "'' || null",
          "!!'0'", "fromJSON('\" \"')", "fromJSON('\"\\u0000\"')"]
IF_FORMS = ["${{ false }} ", " ${{ false }}", "${{ false }}${{ false }}", "${{ 0 }}", "x${{ false }}",
            "${{ false }}\n", "${{false}}", "${{ fromJSON('false') }}", "${{ null }}", "${{ 0 }} "]
# literal-only string if: forms (may refuse the file): one workflow file each
LIT_IF = ["${{ ' ' }}", "${{ '' }}", "${{ 'false' }}", "${{ 'x' }}", "${{ '1 ' }}", "'false'", "''", "' '",
          "${{ '\t' }}", "${{ 'success()' }}", "${{ ' false ' }}", "${{ 'false' }} ", "${{ 'null' }}",
          "${{ '0' }}", "${{ '''' }}", "${{ '${{ false }}' }}", "${{ 'fromJSON(''0'')' }}", "${{ ' # x' }}",
          "${{ '　' }}", "${{ 'x' }}${{ '' }}"]
IF_COERCE = ["'0x10' == 16", "' 1 ' == 1", "'1e3' == 1000", "'.5' == 0.5", "'Infinity' > 1e308", "'1_000' == 1000",
             "'0X10' == 16", "'0x' == 0", "'-0x10' == -16", "'0x10 ' == 16", "' 0x10' == 16", "'0x1F' == '31'",
             "'0o17' == 15", "'0O17' == 15", "'0b11' == 3", "'1,000' == 1000", "'١' == 1", "'+0x10' == 16",
             "'0xffffffffffffffff' > 4294967296", "'0x10000000000000000' > 0", "'0x0000000000000000001' == 1",
             "'0o' == 0", "'0o8' == 0", "'0x1g' == 0", "'0xFFFFFFFF' == fromJSON('\"4294967295\"')",
             "fromJSON('\"0xFFFFFFFF\"') == 4294967295", "'0xFFFFFFFF' == '4294967295'", "0xFFFFFFFF == '4294967295'",
             "'1e05' == 100000", "'٣' == 3", "'\u00a01' == 1", "'\u20031' == 1", "'\u200b1' == 1", "'\ufeff1' == 1",
             "'\u00851' == 1", "'0x7FFFFFFF' == 2147483647", "true == '1'", "null == ''",
             "'-0' == 0", "'Infinity' == fromJSON('Infinity')" if False else "'infinity' > 1e308", "'INFINITY' > 1e308",
             "'+Infinity' > 1e308", "'∞' > 1e308", "'NaN' != 'NaN'", "fromJSON('NaN') == fromJSON('NaN')"]


def matrix_cases():
    cases = []
    for i, n in enumerate(qk.NUMS):
        cases += [('n%02dLf' % i, "format('{0}', %s)" % n), ('n%02dJf' % i, "format('{0}', fromJSON('%s'))" % n),
                  ('n%02dLt' % i, 'toJSON(%s)' % n), ('n%02dJt' % i, "toJSON(fromJSON('[%s]'))" % n)]
    for i, (a, b) in enumerate(FOLD):
        for k, f in FOLD_OPS.items():
            cases.append(('f%02d%s' % (i, k), f(a, b)))
    for i, c in enumerate(TJ_CHARS):
        cases.append(('t%02d' % i, 'toJSON(%s)' % sq(c)))
        cases.append(('t%02do' % i, 'toJSON(fromJSON(%s))' % sq(json.dumps({c: c}, ensure_ascii=False))))
    for i, e in enumerate(TJ_MORE):
        cases.append(('tm%02d' % i, e))
    for i, e in enumerate(FMT):
        cases.append(('fm%02d' % i, e))
    for i, j in enumerate(JSONS):
        cases.append(('js%02d' % i, 'toJSON(fromJSON(%s))' % sq(j)))
    for i, e in enumerate(qk.COERCE):
        cases.append(('co%02d' % i, e))
    for i, e in enumerate(qk.FILTERS):
        cases.append(('fi%02d' % i, e))
    for i, e in enumerate(qk.PROPS):
        cases.append(('pr%02d' % i, e))
    for i, e in enumerate(qk.CASES):
        cases.append(('ka%02d' % i, e))
    for i, e in enumerate(IF_COERCE):
        cases.append(('ic%02d' % i, e))
    out = []
    for cid, e in cases:
        if BAD_CTX.search(e) or 'fromJSON(\'x\')' in e:
            continue
        # keep the text of non-strings: toJSON in the step shows the matrix type
        out.append((cid, e))
    return out


STEP_RUN = r'''for n in %s; do v="${!n}"; v="${v//$'\r'/\\r}"; v="${v//$'\n'/\\n}"; printf 'DIFF::%%s=%%s\n' "$n" "$v"; done'''


def gen_mx(cases, per=45):
    jobs = []
    for gi in range(0, len(cases), per):
        chunk = cases[gi:gi + per]
        jid = 'mx%02d' % (gi // per)
        lines = ['  %s:' % jid, '    name: ${{ matrix.n }}', '    runs-on: ubuntu-latest', '    timeout-minutes: 5',
                 '    strategy:', '      matrix:', '        n: [%s]' % jid]
        for cid, e in chunk:
            lines.append('        %s: [%s]' % (cid, q('${{ %s }}' % e)))
        lines += ['    steps:', '      - shell: bash', '        env:']
        for cid, e in chunk:
            lines.append('          %s: ${{ toJSON(matrix.%s) }}' % (cid, cid))
        lines.append('        run: ' + q(STEP_RUN % ' '.join(c for c, _ in chunk)))
        jobs.append('\n'.join(lines))
    return 'name: qo-mx\non: push\njobs:\n' + '\n'.join(jobs) + '\n'


def collector(ids):
    lines = ['  sum:', '    needs: [%s]' % ', '.join(ids), '    if: always()', '    runs-on: ubuntu-latest',
             '    steps:', '      - shell: bash', '        run: |']
    for i in ids:
        lines.append('          echo "DIFF::r_%s=${{ needs.%s.result }}"' % (i, i))
    return '\n'.join(lines)


def gen_jif():
    jobs, ids = [], []
    for i, e in enumerate(TRUTHY):
        ids.append('tr%02d' % i)
        jobs.append('  tr%02d:\n    if: %s\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::tr%02d=ran"'
                    % (i, q('${{ %s }}' % e), i))
    for i, f in enumerate(IF_FORMS):
        ids.append('if%02d' % i)
        jobs.append('  if%02d:\n    if: %s\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::if%02d=ran"'
                    % (i, q(f), i))
    return 'name: qo-jif\non: push\njobs:\n' + '\n'.join(jobs) + '\n' + collector(ids) + '\n', ids


def gen_nm():
    jobs, ids = [], []
    risky = [('oj%02d' % i, "toJSON(fromJSON(%s))" % sq(j)) for i, j in enumerate(ODD_JSON)]
    risky += [('fr%02d' % i, e) for i, e in enumerate(FMT_RISKY)]
    risky += [('rk%02d' % i, e) for i, e in enumerate(qk.RISKY) if not BAD_CTX.search(e)]
    for cid, e in risky:
        ids.append(cid)
        jobs.append('  %s:\n    name: %s\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::%s=ran"'
                    % (cid, q('%s ${{ %s }}' % (cid, e)), cid))
    return risky, jobs, ids


def write(fx, files, cases):
    d = os.path.join(ROOT, 'fixtures', fx)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    for fn, text in files.items():
        with open(os.path.join(d, '.github', 'workflows', fn), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    with open(os.path.join(d, 'README.md'), 'w', encoding='utf-8') as f:
        f.write('# %s\nQO job-level expression fuzz. Generated by findings/qo_gen.py.\n' % fx)
    with open(os.path.join(d, 'cases.json'), 'w', encoding='utf-8') as f:
        json.dump(cases, f, indent=0, ensure_ascii=False)
    with open(os.path.join(d, 'difftest.json'), 'w') as f:
        json.dump({'lci_args': ['--parallel', '1']}, f)
    print(fx, {k: len(v) for k, v in files.items()}, 'cases', len(cases))


def main():
    mc = matrix_cases()
    cases = {c: e for c, e in mc}
    mx = gen_mx(mc)
    jif, jids = gen_jif()
    for i, e in enumerate(TRUTHY):
        cases['tr%02d' % i] = 'if: ' + e
    for i, f in enumerate(IF_FORMS):
        cases['if%02d' % i] = 'if: ' + f
    risky, nj, nids = gen_nm()
    for c, e in risky:
        cases[c] = 'name: ' + e
    # split name jobs: at most 50 jobs + collector per file
    files = {'mx.yml': mx, 'jif.yml': jif}
    for i, f in enumerate(LIT_IF):
        cid = 'li%02d' % i
        cases[cid] = 'if: ' + f
        files['li%02d.yml' % i] = ('name: qo-li%02d\non: push\njobs:\n  %s:\n    if: %s\n    runs-on: ubuntu-latest\n'
                                   '    steps:\n      - run: echo "DIFF::%s=ran"\n') % (i, cid, q(f), cid)
    for k in range(0, len(nj), 50):
        part = nj[k:k + 50]
        pids = nids[k:k + 50]
        files['nm%d.yml' % (k // 50)] = 'name: qo-nm%d\non: push\njobs:\n' % (k // 50) + '\n'.join(part) + '\n' + collector(pids) + '\n'
    print('matrix cases', len(mc), 'jif jobs', len(jids), 'name jobs', len(nids))
    write('qo-fz', files, cases)


if __name__ == "__main__" and not os.environ.get("QO_R2"):
    main()


# round 2: cases lost when GitHub failed jobs mx10/mx19 (fromJSON forms the server refuses), plus number text
R2_EXTRA = ["'INFINITY' > 1e308", "'+Infinity' > 1e308", "'-infinity' < -1e308", "'Infinity ' > 1e308",
            "' Infinity' > 1e308", "'1e309' > 1", "'1e308' > 1", "'-1e309' < 0", "'1.8e308' > 1", "'1e-400' == 0",
            "'0x8000000000000000' > 0", "'0x7fffffffffffffff' > 0", "'0x7FFFFFFFFFFFFFFF' > 0", "'0XFF' == 255",
            "'0xFFFFFFFFFFFFFFFF' > 0", "'0x10000000000000000' > 0", "'NaN' == 'NaN'", "'1e309' == '1e309'",
            "format('{0}', '1e309') == '1e309'", "'179769313486232000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000' > 1",
            "'Infinity' == '+Infinity'", "1e308 < 'Infinity'", "'∞' > 1", "toJSON(fromJSON('\"Infinity\"'))",
            "'1e400' == fromJSON('\"1e400\"')", "'-0' == '0'", "'-0' < 0",
            "'σ' < 'Σ'", "'ς' < 'σ'", "'ſ' < 't'", "'K' < 'l'", "'K' > 'j'", "'ß' < 'ẞ'", "'a' < 'B'", "'_' < 'a'",
            "'_' < 'A'", "'[' < 'a'", "'Ω' < 'ω'", "'İ' < 'j'", "'ı' < 'j'", "'Ꞵ' == 'ꞵ'", "'ɤ' == 'Ɤ'"]
R2_DROP = re.compile(r"fromJSON\('(NaN|Infinity|-Infinity|0x|1e400|undefined|\[NaN|\[1e400)")


def main2():
    gh = json.load(open(os.path.join(ROOT, 'out', 'qo-fz', 'gh.json'), encoding='utf-8'))
    seen = set()
    for v in gh['jobs'].values():
        seen |= set(v['markers'])
    lost = [(c, e) for c, e in matrix_cases() if c not in seen and not R2_DROP.search(e)]
    extra = [('x2%02d' % i, e) for i, e in enumerate(R2_EXTRA)]
    cases = lost + extra
    print('lost', len(lost), 'extra', len(extra))
    write('qo-fz2', {'mx2.yml': gen_mx(cases, 40).replace('name: qo-mx', 'name: qo-mx2')}, dict(cases))


if __name__ == '__main__' and os.environ.get('QO_R2'):
    main2()
