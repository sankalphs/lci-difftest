"""XR: differential fuzz of YAML syntax in workflow files (one case per file).

  python findings/xr_gen.py <fixture> [set]     write fixtures/<fixture> (set: 1 = main cases)

Every case file has one job `t` (runs-on: ubuntu-latest). Its last printer step prints
  DIFF::<case>.e.<env key>=<json of the value>   for every key of toJSON(env) (the job env)
  DIFF::<case>.m=<json of toJSON(matrix)>        when the job has a matrix
  DIFF::<case>.ran=1
Run-script cases print their own script text (shell: python, open(__file__)).
Files are written as bytes: CRLF, CR, UTF-16 and BOM cases keep their bytes (.gitattributes -text).
"""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PRINTER = r'''import hashlib, json, os, re
c = 'CASE'
def s(k):
    return re.sub(r'[^A-Za-z0-9_.-]', lambda m: '_x%X_' % ord(m.group()), k)
def p(k, v):
    t = json.dumps(v, sort_keys=True)
    if len(t) > 3000:
        t = 'len%d:sha%s' % (len(t), hashlib.sha256(t.encode()).hexdigest()[:16])
    print('DIFF::' + c + '.' + k + '=' + t)
for k, v in sorted(json.loads(os.environ['XRJ']).items()):
    p('e.' + s(k), v)
m = json.loads(os.environ['XRM'])
if m:
    p('m', m)
p('ran', 1)
'''

SELF = "import json; print('DIFF::CASE.KEY=' + json.dumps(open(__file__, encoding='utf-8', newline='').read()))"


def ind(text, n):
    return ''.join((' ' * n + l) if l.strip() else l for l in text.splitlines(True))


BIG = r'''cat > xrm.json <<'XREOF'
${{ toJSON(matrix) }}
XREOF
python - xrm.json <<'PYEOF'
import hashlib, json, sys
t = json.dumps(json.load(open(sys.argv[1], encoding='utf-8')), sort_keys=True)
print('DIFF::CASE.mbig=len%d:sha%s' % (len(t), hashlib.sha256(t.encode()).hexdigest()[:16]))
PYEOF
'''


def printer_step(case, big=False):
    """big: the matrix is too large for an env value (Windows 32767 chars); a bash heredoc hashes it."""
    pre = ''
    if big:
        pre = '      - shell: bash\n        run: |\n' + ind(BIG.replace('CASE', case), 10)
    return pre + ('      - shell: python\n'
                  '        env:\n'
                  '          XRJ: ${{ toJSON(env) }}\n'
                  '          XRM: ' + ('"null"' if big else '${{ toJSON(matrix) }}') + '\n'
                  '        run: |\n' + ind(PRINTER.replace('CASE', case), 10))


def wf(case, env=None, strategy=None, pre_steps='', head='', name=None, jobname=None, tail='', big=False):
    """env: lines at indent 6 (job env, written after steps). strategy: lines at indent 6.
    A job with a matrix gets name: t, with an expression, so that matrix values are not in the leg names (#38)."""
    if strategy is not None and jobname is None:
        jobname = "${{ 't' }}"
    t = head + f'name: {name or case}\non: push\njobs:\n  t:\n'
    if jobname is not None:
        t += f'    name: {jobname}\n'
    t += '    runs-on: ubuntu-latest\n'
    if strategy is not None:
        t += '    strategy:\n' + strategy
    t += '    steps:\n' + pre_steps + printer_step(case, big)
    if env is not None:
        t += '    env:\n' + env
    return t + tail


def selfstep(case, key, header, body_lines=None):
    """A shell: python step whose run value is `header` + body (already indented)."""
    return f'      - shell: python\n        run: {header}' + (body_lines or '')


C = {}  # name -> str or bytes


def add(name, text):
    C[name] = text


def cases1():
    # ---- A. anchors, aliases, merge keys
    add('a01-merge-env-scalar', wf('a01', env='      X_A: &s hello\n      <<: *s\n'))
    add('a02-merge-env-map', wf('a02', env='      X_A: 1\n      <<: {X_B: two}\n'))
    add('a03-merge-list-matrix', wf('a03', strategy='      matrix:\n        v: [1]\n        <<: [&x {k: a}]\n'))
    add('a04-merge-quoted-key', wf('a04', env='      X_A: 1\n      "<<": quoted\n'))
    add('a05-merge-explicit-tag', wf('a05', env='      X_A: 1\n      !!str <<: tagged\n'))
    add('a06-alias-undefined', wf('a06', env='      X_A: *nope\n'))
    add('a07-alias-recursive', wf('a07', strategy='      matrix:\n        v: &r [a, *r]\n'))
    add('a08-alias-forward', wf('a08', env='      X_A: *later\n      X_B: &later b\n'))
    add('a09-anchor-redefine', wf('a09', env='      X_A: &a one\n      X_B: *a\n      X_C: &a two\n      X_D: *a\n'))
    add('a10-anchor-name-dot', wf('a10', env='      X_A: &a.b dotted\n      X_B: *a.b\n'))
    add('a11-anchor-name-slash', wf('a11', env='      X_A: &a/b slashed\n      X_B: *a/b\n'))
    add('a12-anchor-name-unicode', wf('a12', env='      X_A: &\u00e4nker uni\n      X_B: *\u00e4nker\n'))
    add('a13-anchor-name-colon', wf('a13', env='      X_A: &a:b colon\n      X_B: *a:b\n'))
    add('a14-alias-matrix-to-env', wf('a14', strategy='      matrix:\n        v: [[&n 0x10, &f 1.50, &t True, &z ~, &e 1e3]]\n',
                                       env='      X_N: *n\n      X_F: *f\n      X_T: *t\n      X_Z: *z\n      X_E: *e\n'))
    add('a15-alias-env-to-matrix', wf('a15', env='      X_N: &n 0x10\n      X_F: &f 1.50\n      X_T: &t True\n',
                                       strategy='      matrix:\n        v: [[*n, *f, *t]]\n'))
    # a16: 10^4 expanded scalars; the anchors are inside the matrix
    lol = ('      matrix:\n'
           '        l1: &a [[x, x, x, x, x, x, x, x, x, x]]\n'
           '        l2: &b [[*a, *a, *a, *a, *a, *a, *a, *a, *a, *a]]\n'
           '        l3: &c [[*b, *b, *b, *b, *b, *b, *b, *b, *b, *b]]\n'
           '        l4: [[*c, *c, *c, *c, *c, *c, *c, *c, *c, *c]]\n')
    add('a16-alias-10k', wf('a16', strategy=lol, big=True))
    add('a17-anchor-empty', wf('a17', env='      X_A: &e\n      X_B: *e\n'))
    add('a18-alias-key', wf('a18', env='      X_A: &k X_KEY\n      *k : via-alias-key\n'))
    add('a19-anchor-on-key-numeric', wf('a19', strategy='      matrix:\n        v: [1]\n        &k 0x10: [a]\n', env='      X_K: *k\n'))
    # ---- B. tags and directives
    add('b01-tag-binary', wf('b01', env='      X_A: !!binary SGVsbG8=\n'))
    add('b02-tag-set', wf('b02', strategy='      matrix:\n        v: [!!set {a, b}]\n'))
    add('b03-tag-omap', wf('b03', strategy='      matrix:\n        v: [!!omap [{a: 1}, {b: 2}]]\n'))
    add('b04-tag-timestamp', wf('b04', env='      X_A: !!timestamp 2001-12-14\n'))
    add('b05-tag-verbatim-str', wf('b05', env='      X_A: !<tag:yaml.org,2002:str> 0x10\n'))
    add('b06-tag-verbatim-int', wf('b06', env='      X_A: !<tag:yaml.org,2002:int> 0x10\n'))
    add('b07-tag-nonspecific', wf('b07', env='      X_A: ! 0x10\n      X_B: ! true\n'))
    add('b08-tag-directive-custom', wf('b08', head='%TAG !e! tag:example.com,2000:\n---\n', env='      X_A: !e!foo bar\n'))
    add('b09-tag-directive-core', wf('b09', head='%TAG !! tag:yaml.org,2002:\n---\n', env='      X_A: !!str 0x10\n      X_B: 0x10\n'))
    add('b10-yaml-1-1', wf('b10', head='%YAML 1.1\n---\n', env='      X_A: yes\n      X_B: 017\n      X_C: 1_000\n      X_D: 0x10\n      X_E: 0o17\n'))
    add('b11-yaml-1-2', wf('b11', head='%YAML 1.2\n---\n', env='      X_A: yes\n      X_B: 0x10\n'))
    add('b12-yaml-1-3', wf('b12', head='%YAML 1.3\n---\n', env='      X_A: a\n'))
    add('b13-yaml-2-0', wf('b13', head='%YAML 2.0\n---\n', env='      X_A: a\n'))
    add('b14-directive-unknown', wf('b14', head='%FOO bar baz\n---\n', env='      X_A: a\n'))
    add('b15-docstart-root-tag', wf('b15', head='--- !!map\n', env='      X_A: a\n'))
    add('b16-docstart-comment', wf('b16', head='--- # start\n', env='      X_A: a\n'))
    add('b17-docend-comment', wf('b17', env='      X_A: a\n', tail='...\n# after the end\n'))
    add('b18-tag-str-on-seq', wf('b18', strategy='      matrix:\n        v: [!!str [a]]\n'))
    add('b19-tag-bool-yes', wf('b19', env='      X_A: !!bool yes\n'))
    add('b20-tag-float-int', wf('b20', env='      X_A: !!float 1\n      X_B: !!float .5\n'))
    add('b21-tag-on-key', wf('b21', env='      !!str X_A: a\n      !!str 123: b\n'))
    add('b22-tag-seq-map', wf('b22', strategy='      matrix:\n        v: !!seq [!!map {a: 1}]\n'))
    add('b23-tag-null-on-env', wf('b23', env='      X_A: !!null\n      X_B: !!null ~\n'))
    add('b24-yaml-directive-twice', wf('b24', head='%YAML 1.2\n%YAML 1.2\n---\n', env='      X_A: a\n'))
    # ---- C. block scalars (env values; EOF cases have env last in the file)
    add('c01-keep-eof-nl', wf('c01', env='      X_A: |+\n        a\n\n'))
    add('c02-keep-eof-nonl', wf('c02', env='      X_A: |+\n        a').rstrip('\n'))
    add('c03-keep-eof-spaces', wf('c03', env='      X_A: |+\n        a\n   \n          '))
    add('c04-foldkeep-eof', wf('c04', env='      X_A: >+\n        a\n        b\n\n\n'))
    add('c05-clip-eof-nonl', wf('c05', env='      X_A: |\n        a'))
    add('c06-strip-eof-blank', wf('c06', env='      X_A: |-\n        a\n\n\n'))
    add('c07-indent-indicators', wf('c07', env='      X_A: |2\n          a\n        b\n      X_B: |-2\n         c\n        d\n'
                                              '      X_C: |2-\n        e\n      X_D: >1\n         f\n        g\n       h\n'))
    add('c08-leading-blank', wf('c08', env='      X_A: |\n\n\n        a\n      X_B: >\n\n        b\n        c\n'))
    add('c09-leading-spacy-blank', wf('c09', env='      X_A: |\n           \n        a\n'))
    add('c10-folded-more-indented', wf('c10', env='      X_A: >\n        a\n        b\n\n          c\n          d\n        e\n\n\n        f\n'
                                                 '      X_B: >-\n          lead\n        x\n'))
    add('c11-trailing-ws', wf('c11', env='      X_A: |\n        a  \n        \tb\n        c\t\n      X_B: >\n        d \n        e\n'))
    add('c12-blank-lines-spaces', wf('c12', env='      X_A: |\n        a\n           \n        b\n      X_B: >\n        c\n            \n        d\n'))
    add('c13-indicator-comment', wf('c13', env='      X_A: | # a comment\n        a\n      X_B: >- #c\n        b\n'))
    add('c14-content-hash', wf('c14', env='      X_A: |\n        # not a comment\n        a # nor this\n'))
    add('c15-less-indented-comment', wf('c15', env='      X_A: |\n        a\n    # comment less indented\n      X_B: b\n'))
    add('c16-keep-middle', wf('c16', env='      X_A: |+\n        a\n\n\n      X_B: >+\n        b\n\n      X_C: c\n'))
    add('c17-indicator-9', wf('c17', env='      X_A: |9\n               a\n                b\n'))
    add('c18-folded-trailing-sp', wf('c18', env='      X_A: >\n        a \n        b\n          c\n        d\n'))
    add('c19-literal-tabs-only-line', wf('c19', env='      X_A: |\n        a\n\t\n        b\n'))
    add('c20-literal-docmarker-like', wf('c20', env='      X_A: |\n        ---\n        ...\n        b\n'))
    # ---- D. plain and quoted scalars
    add('d01-plain-multiline', wf('d01', env='      X_A: a\n        b\n\n        c\n      X_B: x\n         y  \n        z\n'))
    add('d02-plain-hash', wf('d02', env='      X_A: a#b\n      X_B: a #b\n      X_C: a# b\n      X_D: http://x/#y\n      X_E: "#q"\n'))
    add('d03-plain-colon', wf('d03', env='      X_A: a:b\n      X_B: a::b\n      X_C: ::a\n      X_E: :a\n      X_F: -a\n      X_G: ?a\n      X_H: a ? b\n      X_I: a :b\n'))
    add('d04-plain-colon-space', wf('d04', env='      X_A: a: b\n'))
    add('d05-plain-inner-indicators', wf('d05', env='      X_B: a%\n      X_D: a,b\n      X_E: a]b\n      X_F: a}b\n      X_G: a[b\n      X_H: a{b\n      X_I: a*b&c!d|e>f\n'))
    add('d25-plain-percent-start', wf('d25', env='      X_A: %a\n'))
    add('d26-plain-comma-start', wf('d26', env='      X_A: ,a\n'))
    add('d06-plain-at', wf('d06', env='      X_A: @a\n'))
    add('d07-plain-backtick', wf('d07', env='      X_A: `a\n'))
    add('d08-plain-bracket-start', wf('d08', env='      X_A: ]a\n'))
    add('d09-plain-dash-question', wf('d09', env='      X_A: - a\n'))
    add('d10-dq-escapes', wf('d10', env='      X_A: "\\x41\\u263A\\U0001F600"\n      X_B: "t\\tq\\/b\\\\d\\"s\\ e"\n'
                                         '      X_C: "\\a\\b\\e\\f\\v\\r"\n      X_D: "\\x7e\\u00e9\\U000000E9"\n'))
    add('d11-dq-escapes-breaks', wf('d11', env='      X_N: "a\\Nb"\n      X_U: "a\\_b"\n      X_L: "a\\Lb"\n      X_P: "a\\Pb"\n'))
    add('d12-dq-nul', wf('d12', env='      X_A: "a\\0b"\n'))
    add('d13-dq-surrogates', wf('d13', env='      X_A: "\\uD83D\\uDE00"\n'))
    add('d14-dq-continuation', wf('d14', env='      X_A: "a \\\n        b"\n      X_B: "a\n        b"\n      X_C: "a  \n\n        b"\n'
                                            '      X_D: "a\\\n        \\ b"\n      X_E: "x\\t\n        y"\n'))
    add('d15-dq-invalid-escape', wf('d15', env='      X_A: "\\q"\n'))
    add('d16-dq-escaped-tab', wf('d16', env='      X_A: "a\\\tb"\n'))
    add('d17-sq', wf('d17', env="      X_A: 'it''s'\n      X_B: 'a\n        b'\n      X_C: 'a\n\n        b  '\n      X_D: '\\n#x'\n"))
    add('d18-dq-short-hex', wf('d18', env='      X_A: "\\x4"\n'))
    add('d19-dq-lone-surrogate', wf('d19', env='      X_A: "\\uD800"\n'))
    add('d20-dq-big-codepoint', wf('d20', env='      X_A: "\\U00110000"\n'))
    add('d21-quoted-key-escape', wf('d21', env='      "X_\\x41": a\n      \'X_B\': b\n'))
    add('d22-plain-trailing-colon', wf('d22', env='      X_A: a:\n'))
    add('d23-plain-dash-number', wf('d23', env='      X_A: -.5\n      X_B: +.5\n      X_C: 1.\n      X_D: -0.0\n      X_E: 1e-3\n      X_F: 00\n'))
    add('d24-plain-special-words', wf('d24', env='      X_A: .NaN\n      X_B: -.Inf\n      X_C: .inF\n      X_D: nULL\n      X_E: tRUE\n      X_F: =\n      X_G: <<\n'))


def cases2():
    # ---- E. collections
    add('e01-flow-env', 'name: e01\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    env: {X_A: 1, X_B: b c, "X_C": \'d\', X_D: [x]}\n    steps:\n' + printer_step('e01'))
    add('e02-flow-env-ok', 'name: e02\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    env: {X_A: 1, X_B: b c, "X_C": \'d\', X_E: ~, X_F,}\n    steps:\n' + printer_step('e02'))
    add('e03-flow-trailing-comma', wf('e03', strategy='      matrix:\n        v: [[a, b, ], {k: 1, }]\n'))
    add('e04-flow-multiline', wf('e04', strategy='      matrix:\n        v: [\n          {a: 1,\n           b: [x, y]},  # c1\n          [ z ]  # c2\n          ,\n          "q"\n        ]\n'))
    add('e05-flow-pair-in-seq', wf('e05', strategy='      matrix:\n        v: [[a: 1, b, c d: e]]\n'))
    add('e06-flow-json-adjacent', wf('e06', strategy='      matrix:\n        v: [{"a":1, "b":[2], \'c\':x}]\n'))
    add('e07-flow-keys-no-values', wf('e07', strategy='      matrix:\n        v: [{a, b: 2, ? c}]\n'))
    add('e08-flow-empty-entry', wf('e08', strategy='      matrix:\n        v: [[a,,b]]\n'))
    add('e09-complex-key-scalar', wf('e09', env='      ? X_A\n      : v\n      ? X_B\n      X_C: c\n'))
    add('e10-complex-key-map', wf('e10', env='      ? {a: 1}\n      : v\n'))
    add('e11-key-tilde', wf('e11', env='      X_A: a\n      ~: tilde\n'))
    add('e12-key-empty', wf('e12', env='      X_A: a\n      : empty\n'))
    add('e13-key-null-word', wf('e13', env='      X_A: a\n      null: nullword\n'))
    add('e14-key-true', wf('e14', env='      X_A: a\n      true: t\n      False: f\n'))
    add('e15-key-number', wf('e15', env='      X_A: a\n      123: n\n'))
    add('e16-key-hex', wf('e16', env='      X_A: a\n      0x1F: h\n'))
    add('e17-key-float', wf('e17', env='      X_A: a\n      1.50: f\n      1e3: g\n'))
    add('e18-matrix-typed-keys', wf('e18', strategy='      matrix:\n        0x1F: [a]\n        1.50: [b]\n        true: [c]\n        007: [d]\n'))
    add('e19-matrix-null-key', wf('e19', strategy='      matrix:\n        ~: [a]\n'))
    add('e20-dup-kelvin', wf('e20', env='      X_K: ascii\n      X_\u212a: kelvin\n'))
    add('e21-dup-dotless', wf('e21', env='      X_I: ascii\n      X_\u0130: dotted\n'))
    add('e22-dup-sharp-s', wf('e22', env='      X_\u00df: small\n      X_\u1e9e: capital\n'))
    add('e23-dup-on', 'name: e23\non: push\non: workflow_dispatch\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n' + printer_step('e23'))
    add('e24-dup-with-case', 'name: e24\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n'
        '      - uses: actions/checkout@v4\n      - uses: ./.github/actions/show\n        with:\n          a: one\n          A: two\n' + printer_step('e24'))
    add('e25-dup-steps', 'name: e25\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo one\n    steps:\n' + printer_step('e25'))
    add('e26-seq-compact-nested', wf('e26', strategy='      matrix:\n        v:\n          - - a\n            - b\n          - k: 1\n            j: 2\n          -\n            - c\n'))
    add('e27-flow-explicit-key', wf('e27', strategy='      matrix:\n        v: [{? a : 1, ? b}]\n'))
    add('e28-key-zero-width', wf('e28', env='      X_Z\u200b: zw\n      X_N\u00a0: nbsp\n'))
    add('e29-key-1000', wf('e29', env='      X_' + 'K' * 998 + ': long\n'))
    add('e30-key-1100', wf('e30', env='      X_' + 'K' * 1098 + ': long\n'))
    add('e31-key-1100-quoted', wf('e31', env='      "X_' + 'Q' * 1098 + '": long\n'))
    add('e33-seq-of-seq-steps', 'name: e33\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - - run: echo nested\n' + printer_step('e33'))
    add('e34-flow-map-multiline-key', wf('e34', strategy='      matrix:\n        v: [{a\n          b: 1}]\n'))
    add('e35-flow-seq-in-key-position', wf('e35', strategy='      matrix:\n        v: [{[a, b]: 1}]\n'))
    add('e36-dup-in-flow', wf('e36', strategy='      matrix:\n        v: [{a: 1, a: 2}]\n'))
    add('e37-dup-alias-value', wf('e37', env='      X_A: &x one\n      X_B: *x\n      X_C: *x\n'))
    # ---- G. names
    add('g01-jobname-literal', wf('g01', jobname='|\n      multi\n      line'))
    add('g02-jobname-dq-escapes', wf('g02', jobname='"a\\tb\\u00e9\\x41 \\U0001F600"'))
    add('g03-jobname-folded', wf('g03', jobname='>-\n      fold\n      ed'))
    add('g04-jobname-hash', wf('g04', jobname='a#b #c'))
    add('g05-jobname-anchor', wf('g05', jobname='&jn anchored', env='      X_A: *jn\n'))
    add('g06-jobid-quoted', 'name: g06\non: push\njobs:\n  "t":\n    runs-on: ubuntu-latest\n    steps:\n' + printer_step('g06'))
    add('g07-jobid-escaped', 'name: g07\non: push\njobs:\n  "\\x74":\n    runs-on: ubuntu-latest\n    steps:\n' + printer_step('g07'))
    add('g08-jobid-complex', 'name: g08\non: push\njobs:\n  ? t\n  : runs-on: ubuntu-latest\n    steps:\n' + printer_step('g08'))
    # ---- H. run scripts (shell: python prints its own text)
    def sc(case, key, header, body):
        return f'      - shell: python\n        run: {header}\n' + body
    sf = SELF.replace('CASE', 'h')
    add('h01-run-keep', wf('h01', pre_steps=sc('h01', 'k', '|+', '          ' + sf.replace('KEY', 'keep') + '\n\n\n')))
    add('h02-run-folded', wf('h02', pre_steps=sc('h02', 'f', '>', "          import json;\n          print('DIFF::h.fold=' + json.dumps(open(__file__, encoding='utf-8', newline='').read()))\n")))
    add('h03-run-dq', wf('h03', pre_steps="      - shell: python\n        run: \"import json\\nprint('DIFF::h.dq=' + json.dumps(open(__file__, encoding='utf-8', newline='').read()))\\n\\t\"\n"))
    add('h04-run-plain-multiline', wf('h04', pre_steps="      - shell: python\n        run: import json;\n          print('DIFF::h.plain=' + json.dumps(open(__file__, encoding='utf-8', newline='').read()))\n"))
    add('h05-run-strip', wf('h05', pre_steps=sc('h05', 's', '|-', '          ' + sf.replace('KEY', 'strip') + '\n\n')))
    add('h06-run-tabs', wf('h06', pre_steps=sc('h06', 't', '|', "          import json\n          if True:\n          \tprint('DIFF::h.tabs=' + json.dumps(open(__file__, encoding='utf-8', newline='').read()))\n")))
    add('h07-run-keep-eof', wf('h07', tail=sc('h07', 'e', '|+', '          ' + sf.replace('KEY', 'eof') + '\n\n')))
    add('h09-run-clip-eof-nonl', wf('h09', tail=sc('h09', 'n', '|', '          ' + sf.replace('KEY', 'nonl'))))
    add('h08-run-sq-multiline', wf('h08', pre_steps="      - shell: python\n        run: 'import json\n\n          print(''DIFF::h.sq='' + json.dumps(open(__file__, encoding=''utf-8'', newline='''').read()))'\n"))
    # ---- I. with: values through a local composite action
    add('i01-with-values', 'name: i01\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n'
        '      - uses: ./.github/actions/show\n        with:\n          a: 0x10\n          b: "\\u263A\\x41"\n          c: |+\n            k\n\n          d: 1.50\n'
        '          e: ~\n          f: True\n          g: >-\n            x\n            y\n          h: !!str 017\n          i: &w anchored\n          j: *w\n' + printer_step('i01'))
    # ---- F. encodings and whitespace (bytes)
    base = wf('f00', env='      X_A: |\n        a\n        b\n      X_B: >\n        c\n        d\n      X_C: "e\n        f"\n      X_D: plain\n        g\n')
    add('f01-utf16le-bom', b'\xff\xfe' + base.replace('f00', 'f01').encode('utf-16-le'))
    add('f02-utf16be-bom', b'\xfe\xff' + base.replace('f00', 'f02').encode('utf-16-be'))
    add('f03-cr-only', base.replace('f00', 'f03').replace('\n', '\r').encode())
    add('f04-crlf-blocks', base.replace('f00', 'f04').replace('\n', '\r\n').encode())
    mixed = base.replace('f00', 'f05').split('\n')
    add('f05-mixed-eol', ''.join(l + ('\r\n', '\r', '\n')[i % 3] for i, l in enumerate(mixed[:-1])).encode())
    add('f06-utf8-bom-directive', b'\xef\xbb\xbf' + wf('f06', head='%YAML 1.2\n---\n', env='      X_A: a\n').encode())
    add('f07-tab-separator', wf('f07', env='      X_A:\tv\n      X_B: w\t# c\n      X_C:\t\t"x"\n'))
    add('f08-tab-after-dash', wf('f08', strategy='      matrix:\n        v:\n          -\ta\n          - \tb\n'))
    add('f09-tab-indent-flow', wf('f09', strategy='      matrix:\n        v: [\n\ta,\n\tb]\n'))
    add('f10-nbsp-value', wf('f10', env='      X_A: \u00a0lead\n      X_B: trail\u00a0\n      X_C: mid\u00a0dle\n'))
    add('f11-nbsp-separator', wf('f11', env='      X_A:\u00a0v\n'))
    add('f12-long-line-70k', wf('f12', pre_steps=sc('f12', 'l', '|', '          # ' + 'x' * 70000 + '\n          ' + SELF.replace('CASE', 'f12').replace('KEY', 'n').replace(".read())", ".read().__len__())") + '\n')))
    def deep(n):
        return '[' * n + 'x' + ']' * n
    add('f14-deep-flow-40', wf('f14', strategy='      matrix:\n        v: [' + deep(40) + ']\n', big=True))
    add('f15-deep-flow-80', wf('f15', strategy='      matrix:\n        v: [' + deep(80) + ']\n', big=True))
    add('f16-deep-flow-300', wf('f16', strategy='      matrix:\n        v: [' + deep(300) + ']\n', big=True))
    blk = '      matrix:\n        v:\n'
    for i in range(70):
        blk += '  ' * (5 + i) + f'- k{i}:\n'
    blk += '  ' * (5 + 70) + '- end\n'
    add('f17-deep-block-70', wf('f17', strategy=blk, big=True))
    add('f18-raw-bom-in-value', wf('f18', env='      X_A: a\ufeffb\n      X_B: "c\ufeffd"\n'))
    add('f19-raw-del', wf('f19', env='      X_A: "a\x7fb"\n'))
    add('f20-raw-c0', wf('f20', env='      X_A: "a\x01b"\n'))
    add('f21-raw-nel', wf('f21', env='      X_A: a\u0085b\n      X_B: "c\u0085d"\n'))
    add('f22-raw-ls-ps', wf('f22', env='      X_A: a\u2028b\n      X_B: "c\u2029d"\n      X_C: |\n        e\u2028f\n'))
    add('f23-raw-c1', wf('f23', env='      X_A: "a\x80b"\n'))
    add('f24-invalid-utf8', wf('f24', env='      X_A: aZZb\n').encode().replace(b'ZZ', b'\xff\xfe'))
    add('f25-raw-fffe', wf('f25', env='      X_A: "a\ufffeb"\n'))
    add('f26-raw-private-astral', wf('f26', env='      X_A: a\ue000b\U0001F600\n'))
    add('f27-raw-tab-in-plain', wf('f27', env='      X_A: a\tb\n      X_B: "c\td"\n'))
    add('f28-bom-twice', b'\xef\xbb\xbf\xef\xbb\xbf' + wf('f28', env='      X_A: a\n').encode())
    add('f29-utf16le-nobom', wf('f29', env='      X_A: a\n').encode('utf-16-le'))
    add('f30-cr-only-keep', wf('f30', env='      X_A: |+\n        a\n\n      X_B: z\n').replace('\n', '\r').encode())


def wfwin(case, env=None, pre_steps='', head='', crlf=False):
    t = wf(case, env=env, pre_steps=pre_steps, head=head).replace('runs-on: ubuntu-latest', 'runs-on: windows-latest')
    return t.replace('\n', '\r\n') if crlf else t


def cases3():
    # values that start with an indicator
    add('j01-val-bang', wf('j01', env='      X_A: !a\n'))
    add('j02-val-bang-only', wf('j02', env='      X_A: !\n'))
    add('j03-val-amp', wf('j03', env='      X_A: &a\n      X_B: x\n'))
    add('j04-val-star', wf('j04', env='      X_A: *\n'))
    add('j05-val-pipe', wf('j05', env='      X_A: |x\n'))
    add('j06-val-gt', wf('j06', env='      X_A: >x\n'))
    add('j07-val-quote-tail', wf('j07', env='      X_A: "a"b\n'))
    add('j08-val-sq-tail', wf('j08', env="      X_A: 'a' # ok\n      X_B: 'b'c\n"))
    # duplicate keys at the top, job and step level (case-only too)
    add('k01-dup-jobs', 'name: k01\non: push\njobs:\n  u:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo u\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n' + printer_step('k01'))
    add('k02-dup-job-env-case', wf('k02', env='      X_A: a\n', tail='    Env:\n      X_B: b\n'))
    add('k03-dup-step-run-case', 'name: k03\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo one\n        Run: echo two\n' + printer_step('k03'))
    add('k04-dup-jobid-case', 'name: k04\non: push\njobs:\n  T:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo T\n  t:\n    runs-on: ubuntu-latest\n    steps:\n' + printer_step('k04'))
    add('k05-dup-name-top', 'name: k05\nname: k05b\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n' + printer_step('k05'))
    add('k06-dup-step-env-key', 'name: k06\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "$X_A"\n        env:\n          X_A: one\n          x_a: two\n' + printer_step('k06'))
    # plain number forms in a string field (GitHub: typed literal, then its text)
    add('n01-num-big', wf('n01', env='      X_A: 12345678901234567890123\n      X_B: 1e400\n      X_C: 1e-400\n      X_D: 9007199254740993\n'
                                     '      X_E: 4294967296\n      X_F: 2147483648\n      X_G: -2147483649\n      X_H: 0xFFFFFFFF\n'
                                     '      X_I: 0x7FFFFFFF\n      X_J: 0o37777777777\n      X_K: 0x100000000\n'))
    add('n02-num-format', wf('n02', env='      X_A: 1.0e+2\n      X_B: 1E2\n      X_C: 0.000001\n      X_D: 0.0000001\n      X_E: 1e21\n'
                                        '      X_F: 1e15\n      X_G: 123456789012345\n      X_H: 1234567890123456\n'
                                        '      X_I: 1.23456789012345678\n      X_J: 0.1\n      X_K: 100000000000000000000\n      X_L: 3.0\n'))
    add('n03-num-signs', wf('n03', env='      X_A: +1\n      X_B: +0x10\n      X_C: -0x10\n      X_D: 0X10\n      X_E: 0O17\n      X_F: -0o17\n'
                                       '      X_G: 01\n      X_H: -01.50\n      X_I: +.inf\n      X_J: -.NaN\n'))
    add('n04-num-yaml11', wf('n04', env='      X_A: 1:30\n      X_B: 1_000\n      X_D: y\n      X_E: No\n      X_F: 2001-12-14\n      X_G: 2001-12-14t21:59:43.10-05:00\n'))
    add('n05-num-binary', wf('n05', env='      X_A: 0b11\n'))
    add('n06-num-on-keys-anchor', wf('n06', env='      X_A: &h 0x10\n      X_B: *h\n      X_C: &f 1.50\n      X_D: *f\n'))
    add('d28-dq-escape-slash', wf('d28', env='      X_A: "a\\/b"\n'))
    add('d29-dq-escape-squote', wf('d29', env='      X_A: "a\\\'b"\n'))
    add('d30-dq-escape-space', wf('d30', env='      X_A: "a\\ b"\n      X_B: "\\e\\a\\v"\n'))
    add('c21-folded-more-indented', wf('c21', env='      X_A: >\n        a\n        b\n\n          c\n          d\n        e\n\n\n        f\n'))
    add('d27-dq-cr',wf('d27', env='      X_A: "a\\rb"\n      X_B: "a\\r\\nb"\n      X_C: "\\r"\n'))
    # windows-latest legs
    sp = SELF.replace('CASE', 'w')
    add('w01-crlf-run-python', wfwin('w01', pre_steps=f'      - shell: python\n        run: |+\n          {sp.replace("KEY", "crlf")}\n          # second\n\n', crlf=True))
    add('w02-lf-run-python', wfwin('w02', pre_steps=f'      - shell: python\n        run: |+\n          {sp.replace("KEY", "lf")}\n          # second\n\n'))
    add('w03-env-win', wfwin('w03', env='      X_A: |\n        a\n        b\n      X_B: "a\\rb"\n      X_C: "a\\r\\nb"\n      X_D: >+\n        c\n\n      X_E: "\\u263A\\U0001F600"\n'))
    add('w04-crlf-env-win', wfwin('w04', env='      X_A: |\n        a\n        b\n      X_B: >\n        c\n        d\n      X_C: "e\n        f"\n', crlf=True))
    add('w05-crlf-bash-win', wfwin('w05', pre_steps='      - shell: bash\n        run: |\n          printf \'DIFF::w05.b=%s|%s\\n\' "one" "$(printf \'a\\nb\' | wc -l)"\n', crlf=True))


NUMS = ['+1', '-0x10', '0X10', '0O17', '-0o17', '01', '-01.50', '+.inf', '-.NaN', '+0x10', '+0o17',
        '12345678901234567890123', '1e400', '1e-400', '9007199254740993', '4294967296', '2147483648',
        '-2147483649', '0xFFFFFFFF', '0x7FFFFFFF', '0o37777777777', '0x100000000', '0x80000000', '-0', '+0',
        '0x0', '0o0', '1.', '.5e1', '-1e400', '0e0', '00.5', '1E-7', '1e+400', '0.1e1', '-.5', '1_0', '0x_1']


def cases4():
    for i, v in enumerate(NUMS):
        add(f'n{i + 10:02d}-num', wf(f'n{i + 10:02d}', env=f'      X_A: {v}\n      X_S: "{v}"\n'))
    for i, k in enumerate(['NULL', 'Null', 'TRUE', '1', '1.0', '.inf', '-0', '0o10', 'True']):
        add(f'k{i + 10:02d}-envkey', wf(f'k{i + 10:02d}', env=f'      X_A: a\n      {k}: v\n'))
    add('k20-withkey-typed', 'name: k20\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n'
        '      - uses: actions/checkout@v4\n      - uses: ./.github/actions/show\n        with:\n          a: one\n          0x1F: two\n' + printer_step('k20'))
    add('k21-outputs-key-typed', 'name: k21\non: push\njobs:\n  s:\n    runs-on: ubuntu-latest\n    outputs:\n      0x10: hexkey\n      1.50: floatkey\n'
        '    steps:\n      - run: echo s\n  t:\n    needs: s\n    runs-on: ubuntu-latest\n    env:\n      X_O: ${{ toJSON(needs.s.outputs) }}\n    steps:\n' + printer_step('k21'))
    lat = wf('u01', env='      X_A: aZZb\n      X_E: "\u00e9\u20ac"\n      X_F: \u00e9\n').encode().replace(b'ZZ', b'\xe9')
    add('u01-invalid-utf8-latin', lat)
    add('u02-invalid-utf8-only-latin', wf('u02', env='      X_A: aZZb\n').encode().replace(b'ZZ', b'\xe9\x80'))
    add('u03-nul-env-process', wf('u03', pre_steps="      - shell: python\n        run: |\n          import json, os\n          print('DIFF::u03.p=' + json.dumps(os.environ.get('X_A')))\n", env='      X_A: "a\\0b"\n'))
    add('d31-dq-escapes-a', wf('d31', env='      X_A: "\\x41\\u263A\\U0001F600"\n'))
    add('d32-dq-escapes-c', wf('d32', env='      X_C: "\\a\\b\\e\\f\\v\\r"\n'))
    add('d33-dq-escapes-d', wf('d33', env='      X_D: "\\x7e\\u00e9\\U000000E9\\t\\\\\\""\n'))
    add('g10-jobname-keep', wf('g10', jobname='|+\n      keep\n\n'))
    add('g11-jobname-strip', wf('g11', jobname='|-\n      strip'))
    add('g12-jobname-folded-clip', wf('g12', jobname='>\n      fold'))
    add('g13-jobname-dq-spaces', wf('g13', jobname='"  lead and trail  "'))
    add('g14-jobname-dq-tab-nl', wf('g14', jobname='"tab\\there\\nnext"'))


ACTION = '''name: show
inputs:
  a: {required: false}
  b: {required: false}
  c: {required: false}
  d: {required: false}
  e: {required: false}
  f: {required: false}
  g: {required: false}
  h: {required: false}
  i: {required: false}
  j: {required: false}
runs:
  using: composite
  steps:
    - shell: python
      env:
        XRI: ${{ toJSON(inputs) }}
      run: |
        import json, os
        for k, v in sorted(json.loads(os.environ['XRI']).items()):
            print('DIFF::w.' + k + '=' + json.dumps(v))
'''


def main():
    name = sys.argv[1]
    which = sys.argv[2] if len(sys.argv) > 2 else '1'
    d = os.path.join(ROOT, 'fixtures', name)
    if os.path.exists(d):
        shutil.rmtree(d)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd)
    os.makedirs(os.path.join(d, '.github', 'actions', 'show'))
    with open(os.path.join(d, '.github', 'actions', 'show', 'action.yml'), 'w', newline='\n') as f:
        f.write(ACTION)
    with open(os.path.join(d, '.gitattributes'), 'w', newline='\n') as f:
        f.write('* -text\n')
    with open(os.path.join(d, 'README.md'), 'w', newline='\n') as f:
        f.write('XR: YAML syntax fuzz, one case per workflow file. Generated by findings/xr_gen.py.\n')
    {'1': cases1, '2': cases2, '3': cases3, '4': cases4}[which]()
    for n, t in C.items():
        b = t if isinstance(t, bytes) else t.encode('utf-8')
        with open(os.path.join(wd, n + '.yml'), 'wb') as f:
            f.write(b)
    print(len(C), 'files in', d)


if __name__ == '__main__':
    main()
