#!/usr/bin/env python3
"""PI: cross-field expression fixtures (server fields against runner fields). Usage: pi_gen.py val|json|ifs|risk ..."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOW = r'''import json, os, sys
# show.py env PREFIX | json PREFIX (JSON object in $J) : one DIFF line per value, as ASCII JSON
kind, pre = sys.argv[1:3]
if kind == 'env':
    d = {k[2:]: v for k, v in os.environ.items() if k.startswith('X_')}
else:
    d = json.loads(os.environ['J'])
for k in sorted(d):
    if k.startswith('c') and k[1:2].isdigit():
        print('DIFF::%s.%s=%s' % (k, pre, json.dumps(d[k], sort_keys=True)))
'''
SRC = r'''import json, os
out = open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8')
for k, v in json.load(open('data.json', encoding='utf-8')).items():
    out.write('%s<<EOF_%s\n%s\nEOF_%s\n' % (k, k, v, k))
'''
DATA = {
 'arr': '["a","b","c"]',
 'obj': '{"pkgs":[{"name":"api","ver":1.10,"os":["linux","mac"]},{"name":"Web","ver":2,"on":true}],"z":null,'
        '"Big":12345678901234567890,"neg":-0,"f":1e21,"Key":"x","n":{"a":[1,2,{"b":"c"}]},"t":0.30000000000000004}',
 'html': '<b>&"q"\\n\'s\'', 'hex': '0x1F', 'exp': '1e3', 'sp12': ' 12 ', 'empty': '', 'false': 'false',
 'msg': 'chore(release): v1.2.0 [Skip-x]\n\nBody Straße',
}
# '@x' is a data output
VAL = r'''
toJSON(fromJSON(@obj))
fromJSON(@obj).pkgs[0].name
fromJSON(@obj).pkgs[1]['NAME']
fromJSON(@obj).pkgs['1'].ver
fromJSON(@obj).pkgs[1.7].name
fromJSON(@obj).pkgs[true].name
fromJSON(@obj).pkgs[-1].name
fromJSON(@obj).pkgs[99].name.x
join(fromJSON(@obj).pkgs.*.name, '+')
join(fromJSON(@obj).pkgs.*.os.*, '+')
join(fromJSON(@obj).pkgs.*.os)
toJSON(fromJSON(@obj).pkgs.*.on)
join(fromJSON(@obj).pkgs.*.name, null)
fromJSON(@obj).big
toJSON(fromJSON(@obj).BIG)
fromJSON(@obj).neg
fromJSON(@obj).f
fromJSON(@obj).z
fromJSON(@obj).t
toJSON(fromJSON(@obj).t)
fromJSON(@obj).n.a[2].b
fromJSON(@obj).n['a'][2]['B']
toJSON(@html)
format('{0}', @html)
toJSON(format('{0}|{1}', @html, 'é😀\/'))
join(fromJSON('["<&>","é"]'), '<')
format('{0} {1} {2} {3} {4}', @hex == 31, @hex > 30, @exp == 1000, @sp12 == 12, @empty == 0)
format('{0} {1} {2} {3} {4} {5} {6}', '007' == 7, '+5' == 5, '1_000' == 1000, '.5' == 0.5, '5.' == 5, '-0' == 0, ' ' == 0)
format('{0} {1} {2} {3} {4} {5}', '0b1' == 1, '0o17' == 15, '1,000' == 1000, '-0x10' == -16, '1e+3' == 1000, '0X1F' == 31)
format('{0} {1} {2} {3}', '0xFFFFFFFF' == 4294967295, '0xFFFFFFFF' == -1, '0x7FFFFFFF' == 2147483647, '0xZZ' == 0)
format('{0} {1} {2} {3}', '1e309' > 1, 'infinity' > 1, 'Infinity' > 1, '-Infinity' < 1)
contains(@arr, 'B')
contains(fromJSON(@arr), 'B')
format('{0} {1} {2} {3} {4}', contains(fromJSON('[1,2]'), '1'), contains(fromJSON('["1"]'), 1), contains(fromJSON('[null]'), ''), contains(fromJSON('[true]'), 1), contains(1.5, '.'))
format('{0} {1} {2} {3}', contains(fromJSON(@obj), 'x'), contains('abc', fromJSON('["a"]')), contains(fromJSON('[["a"]]'), 'a'), contains(null, ''))
format('{0} {1} {2} {3} {4}', startsWith(1234, 12), startsWith(true, 'TR'), startsWith(null, ''), endsWith(1.50, '5'), startsWith(fromJSON(@arr), 'a'))
startsWith(@msg, 'CHORE(release)')
format('{0} {1}', fromJSON(@arr), fromJSON(@obj))
format('{{0}} {{{0}}} {1}{0}{1}', 'a', null)
format('{0} {1} {2} {3}', 1e21, 1e-7, 1.10, 0.1)
format('{0} {1} {2} {3}', 100000000000000000000, 123456789012345678, 1234567.891, 5e-324)
format('{0} {1} {2}', 0.30000000000000004, 1e15, 1e16)
toJSON(1e21)
toJSON(0.30000000000000004)
toJSON(123456789012345678)
toJSON(1e-7)
123456789012345678
0xFFFFFFFF
-0
0o17
toJSON(-0)
toJSON(0xFFFFFFFF)
case(@arr != '', 'y', 'n')
case(contains(@msg, 'RELEASE'), 'rel', startsWith(@msg, 'fix'), 'fix', 'no')
toJSON(case(false, 1, true, fromJSON(@arr)[1], 0))
@empty || 'dflt'
@false && 'a' || 'b'
fromJSON(@false) && 'a' || 'b'
!fromJSON(@arr)
toJSON(0 || null || '')
toJSON(null || fromJSON('{}'))
format('{0} {1} {2} {3} {4} {5}', 'ſ' == 's', 'İ' == 'i', 'ı' == 'i', 'K' == 'k', 'Straße' == 'STRASSE', 'Σ' == 'ς')
format('{0} {1} {2} {3} {4}', startsWith('ſx', 's'), contains('xK', 'k'), contains('Σ', 'ς'), endsWith('xΣ', 'ς'), contains('İ', 'i'))
format('{0} {1} {2} {3}', contains(fromJSON('["ſ"]'), 's'), contains(fromJSON('["ẞ"]'), 'ß'), fromJSON('{"K":1}')['k'], fromJSON('{"Σ":1}')['ς'])
toJSON('<&>+''/')
toJSON(fromJSON('"\u0085\u007f\u2028\u001f\t"'))
toJSON(fromJSON('{"a":1,"A":2,"b":{"x":1},"B":{"y":2}}'))
fromJSON('{"a":1,"A":2}').a
github.event_name
github['EVENT_NAME']
toJSON(github.nope)
github.event.repository.name
startsWith(github.ref, 'refs/heads/')
toJSON(github.event.head_commit.message)
github.event.commits[0].id == github.sha
format('{0}/{1}', github.repository_owner, github.run_attempt)
join(fromJSON('[1.0,null,true,"x",[1],{},1e21]'), ', ')
join('abc', 'x')
join(fromJSON(@arr), fromJSON('[","]'))
join(@arr, ',')
join(fromJSON(@obj), '-')
join(fromJSON('[1]'))
fromJSON('1.50')
fromJSON('"x"')
fromJSON(format('[{0}]', '1,2,3'))[2]
fromJSON(toJSON(@html))
toJSON(fromJSON(@obj).pkgs[0])
format('{0} {1} {2} {3} {4} {5} {6}', 'a' < 'B', 'Z' < 'a', '10' < '9', 10 < '9', null < 1, true > false, 'é' < 'z')
format('{0} {1} {2} {3} {4} {5}', fromJSON('[]') == fromJSON('[]'), 'x' == 0, null == '', null == false, '0' == false, 'false' == false)
format('{0} {1} {2}', NaN == NaN, NaN < 1, Infinity > 1e308)
format('{0}{1}', NaN, Infinity)
toJSON(fromJSON('[1.0,-0.0,1E5,100000000000000000000,0.1e1]'))
toJSON(fromJSON('{}'))
toJSON(fromJSON('[[],{}]'))
fromJSON(@obj).pkgs.*.name[0]
toJSON(fromJSON(@arr).*)
fromJSON(@obj).*.name
toJSON(fromJSON('{"b":1,"a":{"d":1,"c":2}}').*)
fromJSON(@arr)[github.run_attempt]
fromJSON(@arr)[format('{0}', 1)]
fromJSON(@arr)['x']
fromJSON(@obj)[null]
fromJSON('{"1":"one","true":"t","":"e"}')[1]
fromJSON('{"1":"one","true":"t","":"e"}')[true]
fromJSON('{"1":"one","true":"t","":"e"}')['']
fromJSON('"abc"')[0]
fromJSON('5').x
'it''s' == 'IT''S'
'''
IGN = {}


def w(fx, path, text):
    p = os.path.join(ROOT, 'fixtures', fx, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(text)


def y(s):  # YAML double-quoted
    return json.dumps(s, ensure_ascii=False)


def val(fx='pi-val', cases=None):
    cases = cases or [l for l in VAL.strip('\n').split('\n')]
    C = [('c%03d' % i, e) for i, e in enumerate(cases)]
    ref = lambda e, r: __import__('re').sub(r'@(\w+)', lambda m: r + '.' + m.group(1), e)
    N = 'needs.src.outputs'
    ex = lambda e, r=N: '<${{ %s }}>' % ref(e, r)
    raw = lambda e, r=N: '${{ %s }}' % ref(e, r)
    w(fx, 'show.py', SHOW); w(fx, 'src.py', SRC); w(fx, 'data.json', json.dumps(DATA, ensure_ascii=False, indent=1))
    w(fx, 'cases.txt', ''.join('%s %s\n' % c for c in C))
    src = '''  src:
    runs-on: ubuntu-latest
    outputs:
''' + ''.join('      %s: ${{ steps.s.outputs.%s }}\n' % (k, k) for k in DATA) + '''    steps:
      - uses: actions/checkout@v4
      - {id: s, run: python3 src.py}
'''
    job = lambda n, extra, env, cmd: '''  %s:
    needs: [src%s]
    runs-on: ubuntu-latest
%s    steps:
      - uses: actions/checkout@v4
      - env:
%s        run: %s
''' % (n, '', extra, env, cmd)
    envs = lambda f, ind, pre='X_', r=N: ''.join(' ' * ind + pre + k + ': ' + y(f(e, r)) + '\n' for k, e in C)
    t = 'on: push\njobs:\n' + src
    t += job('mx', '    strategy:\n      matrix:\n        include:\n          - k: 1\n' + envs(ex, 12, ''), '          J: ${{ toJSON(matrix) }}\n', 'python3 show.py json mx')
    t += job('mt', '    strategy:\n      matrix:\n        include:\n          - k: 1\n' + envs(raw, 12, ''), '          J: ${{ toJSON(matrix) }}\n', 'python3 show.py json mt')
    t += job('je', '    env:\n' + envs(ex, 6), '          Q: 1\n', 'python3 show.py env je')
    t += '''  jo:
    needs: src
    runs-on: ubuntu-latest
    outputs:
''' + envs(ex, 6, '') + '''    steps:
      - run: echo x
  se:
    needs: src
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - env:
''' + envs(ex, 10) + '''        run: python3 show.py env se
      - uses: ./.github/actions/a
        with:
''' + envs(ex, 10, '') + ''.join('          %s: ${{ %s.%s }}\n' % (k, N, k) for k in DATA) + '''  call:
    needs: src
    uses: ./.github/workflows/c.yml
    with:
''' + envs(ex, 6, '') + '''  sum:
    needs: [jo, call]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - env:
          J: ${{ toJSON(needs.jo.outputs) }}
        run: python3 show.py json jo
      - env:
          J: ${{ toJSON(needs.call.outputs) }}
        run: python3 show.py json co
      - run: exit 3  # planted
'''
    w(fx, '.github/workflows/main.yml', t)
    c = 'on:\n  workflow_call:\n    inputs:\n' + ''.join('      %s: {type: string}\n' % k for k, _ in C) + '    outputs:\n'
    c += ''.join('      %s: {value: %s}\n' % (k, y(ex(e, 'jobs.src.outputs'))) for k, e in C)
    c += 'jobs:\n' + src + '''  cw:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - env:
          J: ${{ toJSON(inputs) }}
        run: python3 show.py json cw
'''
    w(fx, '.github/workflows/c.yml', c)
    a = 'name: a\ninputs:\n' + ''.join('  %s: {default: ""}\n' % k for k in [k for k, _ in C] + list(DATA))
    a += '''runs:
  using: composite
  steps:
    - shell: bash
      env:
        J: ${{ toJSON(inputs) }}
      run: python3 show.py json wi
    - shell: bash
      env:
''' + envs(ex, 8, r='inputs') + '''      run: python3 show.py env cp
'''
    w(fx, '.github/actions/a/action.yml', a)


JS = [r'''['a','b']''', "{a:1}", "{'a':1}", "[1,2,]", '{"a":1,}', "[1,,2]", "", " ", "[1] x", "[1] [2]", "[1]\n ", '"a', "[1", '{"a":1', '{"a"}',
 '{"a":}', '{"a" 1}', '"tab\tin"', '"nl\nin"', r'"\x41"', r'''"\'"''', r'"\u00"', r'"\ud800"', "tru", "True", "TRUE", "None", "nul", "null", "null x", "+1", ".5",
 "5.", "1.e3", "1_000", "-", "--1", "1e", "1e+", "[1] // c", "[1, // c\n 2]", "# c", "a", '{"a":1 "b":2}', "[1 2]", "\ufeff[1]", "\u00a0[1]", "\f[1]", '{"a":1}}', "]", "{1:2}",
 "new Date(1)", '"2020-01-01T00:00:00Z"', '{"d":"2020-01-01T00:00:00.000Z"}', "-01", "00", "0.10", "012.5", "[1.0,2.50]", "0o7", "-0", "-0.0", "9223372036854777855", "[12345678901234567890]",
 '{"a":1,"a":2}', '{"":1}', '["\\u003c\\/\\b"]', "[" * 63 + "]" * 63, "[" * 64 + "]" * 64, "[" * 65 + "]" * 65, "[" * 101 + "]" * 101, "[1]\u2028", "[1]\u000b", "[true,false,null]", "'a'", '"\u0001"', "[1]]", ",", "1 2", "1e5", "1E+5", "[1;2]", "{}", "[]x"]


def js(fx='pi-json', js=None, extra=False):
    js = js or JS
    T = [('t%02d' % i, s) for i, s in enumerate(js)]
    w(fx, 'src.py', SRC); w(fx, 'data.json', json.dumps(dict(T), indent=1))
    t = 'on: push\njobs:\n  src:\n    runs-on: ubuntu-latest\n    outputs:\n' + ''.join('      %s: ${{ steps.s.outputs.%s }}\n' % (k, k) for k, _ in T)
    t += '    steps:\n      - uses: actions/checkout@v4\n      - {id: s, run: python3 src.py}\n'
    for k, _ in T:
        t += '''  m%s:
    needs: src
    strategy: {matrix: {v: ["${{ toJSON(fromJSON(needs.src.outputs.%s)) }}"]}}
    name: m%s
    runs-on: ubuntu-latest
    steps:
      - env: {V: "${{ matrix.v }}"}
        run: python3 -c 'import os,json;print("DIFF::%s.mx=" + json.dumps(os.environ["V"][:300]))'
''' % (k, k, k, k)
    t += '  rn:\n    needs: src\n    runs-on: ubuntu-latest\n    steps:\n'
    for k, _ in T:
        t += '''      - id: %s
        continue-on-error: true
        env: {V: "${{ toJSON(fromJSON(needs.src.outputs.%s)) }}"}
        run: python3 -c 'import os,json;print("DIFF::%s.rn=" + json.dumps(os.environ["V"][:300]))'
''' % (k, k, k)
    t += '      - run: |\n' + ''.join('          echo "DIFF::%s.rn.outcome=${{ steps.%s.outcome }}"\n' % (k, k) for k, _ in T)
    t += '  sum:\n    if: always()\n    needs: [src, %s]\n    runs-on: ubuntu-latest\n    steps:\n      - run: |\n' % ', '.join('m' + k for k, _ in T)
    t += ''.join('          echo "DIFF::%s.mx.result=${{ needs.m%s.result }}"\n' % (k, k) for k, _ in T)
    w(fx, '.github/workflows/main.yml', t)


# whole value against text around ${{ }} in with:, secrets: and call outputs ('@x' = data output)
SRV = r"""
${{ toJSON('<') }}
${{ toJSON(@html) }}
x${{ toJSON('<') }}
x${{ toJSON(@html) }}
${{ toJSON('<') }}${{ '' }}
 ${{ toJSON('<') }}
${{ format('{0}', toJSON('<')) }}
${{ format('x{0}', toJSON(@html)) }}
${{ toJSON('<') || 'x' }}
${{ join(fromJSON('["a"]'), toJSON('<')) }}
${{ toJSON(toJSON('<')) }}
${{ contains(toJSON('<'), 'u003c') }}
${{ toJSON(fromJSON('{"a":"<&>"}')) }}
${{ fromJSON('"<&>"') }}
${{ toJSON(fromJSON('{"a":1,"A":2}')) }}
${{ 0xFFFFFFFF }}
${{ -0.0 }}
${{ fromJSON('-0.0') }}
x${{ fromJSON('-0.0') }}
${{ fromJSON('010') }}
${{ '\u003c' }}
${{ toJSON('\u003c') }}
${{ toJSON(format('{0}{1}', '\', 'u003c')) }}
${{ toJSON('é&') }}
${{ toJSON(github.event.head_commit.message) }}
${{ toJSON(fromJSON(@arr)) }}
a <b> ${{ toJSON('&') }} & \u003c
"""


def srv(fx='pi-srv'):
    import re
    C = [('c%03d' % i, e) for i, e in enumerate(SRV.strip('\n').split('\n'))]
    ref = lambda e, r='needs.src.outputs': re.sub(r'@(\w+)', lambda m: r + '.' + m.group(1), e)
    w(fx, 'show.py', SHOW); w(fx, 'src.py', SRC); w(fx, 'data.json', json.dumps(DATA, ensure_ascii=False, indent=1))
    src = '  src:\n    runs-on: ubuntu-latest\n    outputs:\n' + ''.join('      %s: ${{ steps.s.outputs.%s }}\n' % (k, k) for k in DATA)
    src += '    steps:\n      - uses: actions/checkout@v4\n      - {id: s, run: python3 src.py}\n'
    show = lambda j, tag: '      - env:\n          J: ${{ %s }}\n        run: python3 show.py json %s\n' % (j, tag)
    t = 'on: push\nrun-name: "rn ${{ toJSON(\'<&>\') }} ${{ 0xFFFFFFFF }} ${{ -0 }} ${{ fromJSON(\'{\\"a\\":1,\\"A\\":2}\').A }}"\njobs:\n' + src
    # each secret is read back through booleans and lengths, never as text
    t += '  call:\n    needs: src\n    uses: ./.github/workflows/c.yml\n    with:\n' + ''.join('      %s: %s\n' % (k, y(ref(e))) for k, e in C)
    t += '    secrets:\n      S1: ${{ toJSON(\'<\') }}\n      S2: "x${{ toJSON(\'<\') }}"\n      S3: "x${{ 0xFFFFFFFF }}"\n      S4: "${{ toJSON(needs.src.outputs.html) }}"\n'
    t += '  mx:\n    needs: src\n    strategy:\n      matrix:\n        include:\n          - k: 1\n' + ''.join('            %s: %s\n' % (k, y(ref(e))) for k, e in C)
    t += '    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n' + show('toJSON(matrix)', 'mx')
    t += '  sum:\n    needs: call\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n' + show('toJSON(needs.call.outputs)', 'co') + '      - run: exit 3\n'
    w(fx, '.github/workflows/main.yml', t)
    c = 'on:\n  workflow_call:\n    secrets: {S1: {}, S2: {}, S3: {}, S4: {}}\n    inputs:\n' + ''.join('      %s: {type: string}\n' % k for k, _ in C) + '    outputs:\n'
    c += ''.join('      %s: {value: %s}\n' % (k, y(ref(e, 'jobs.src.outputs'))) for k, e in C) + 'jobs:\n' + src
    c += '  cw:\n    runs-on: ubuntu-latest\n    name: "cw ${{ toJSON(\'<\') }}"\n    steps:\n      - uses: actions/checkout@v4\n' + show('toJSON(inputs)', 'cw')
    c += '      - env: {S1: "${{ secrets.S1 }}", S2: "${{ secrets.S2 }}", S3: "${{ secrets.S3 }}", S4: "${{ secrets.S4 }}"}\n'
    c += '        run: |\n' + ''.join("          python3 -c \"import os;v=os.environ['S%d'];print('DIFF::sec%d=%%d-%%s' %% (len(v), 'u003c' in v))\"\n" % (n, n) for n in (1, 2, 3, 4))
    w(fx, '.github/workflows/c.yml', c)


# ways to reach an object of a fromJSON text: key order in toJSON, in a typed matrix value and in leg names
ORD = r"""
fromJSON(@o)
fromJSON(@o).n
fromJSON(@o).l[0]
fromJSON(@o)['l'][0]
fromJSON(@l)[0]
fromJSON(@l)[1]
fromJSON(@l)[needs.src.outputs.ix]
case(true, fromJSON(@o), fromJSON('{}'))
case(false, 1, fromJSON(@o).n)
fromJSON(@l)[0].n
fromJSON(@o)[format('{0}', 'n')]
fromJSON(@l)[0] || fromJSON('{}')
true && fromJSON(@l)[1]
fromJSON(toJSON(fromJSON(@l)[0]))
fromJSON(@o).l
fromJSON(@l)
fromJSON(@l).*.n
"""


def order(fx='pi-ord'):
    import re
    D = {'o': '{"z":1,"a":2,"n":{"y":1,"b":{"q":1,"c":2}},"l":[{"m":1,"d":2}]}',
         'l': '[{"os":"ubuntu-latest","arch":"x64","n":{"y":1,"b":2}},{"zeta":1,"alpha":2}]', 'ix': '0'}
    C = [('c%03d' % i, e) for i, e in enumerate(ORD.strip('\n').split('\n'))]
    ref = lambda e: re.sub(r'@(\w+)', lambda m: 'needs.src.outputs.' + m.group(1), e)
    w(fx, 'src.py', SRC); w(fx, 'data.json', json.dumps(D, indent=1))
    pr = "python3 -c 'import os,json;[print(\"DIFF::\" + k + \"=\" + json.dumps(json.loads(v)) ) for k, v in sorted(os.environ.items()) if k[0] == \"c\" and k[1:2].isdigit()]'\n"
    t = 'on: push\njobs:\n  src:\n    runs-on: ubuntu-latest\n    outputs:\n' + ''.join('      %s: ${{ steps.s.outputs.%s }}\n' % (k, k) for k in D)
    t += '    steps:\n      - uses: actions/checkout@v4\n      - {id: s, run: python3 src.py}\n'
    t += '  st:\n    needs: src\n    runs-on: ubuntu-latest\n    steps:\n      - env:\n' + ''.join('          %s.st: ${{ toJSON(%s) }}\n' % (k, ref(e)) for k, e in C) + '        run: ' + pr
    t += '  mt:\n    needs: src\n    strategy:\n      matrix:\n        include:\n          - k: 1\n' + ''.join('            %s: ${{ %s }}\n' % (k, ref(e)) for k, e in C)
    t += '    runs-on: ubuntu-latest\n    name: mt\n    steps:\n      - env:\n' + ''.join('          %s.mt: ${{ toJSON(matrix.%s) }}\n' % (k, k) for k, e in C) + '        run: ' + pr
    # whole matrix / include from an indexed or chosen object: the leg names
    for n, e in {'n1': 'fromJSON(needs.src.outputs.l2)[0]', 'n2': 'case(true, fromJSON(needs.src.outputs.l2)[0], fromJSON(needs.src.outputs.l2)[1])',
                 'n3': 'fromJSON(needs.src.outputs.l3).push', 'n4': "case(github.event_name == 'push', fromJSON(needs.src.outputs.l4), fromJSON('{}'))", 'n5': 'fromJSON(needs.src.outputs.l3)[github.event_name]'}.items():
        t += '  %s:\n    needs: src\n    strategy: {matrix: "${{ %s }}"}\n    runs-on: ubuntu-latest\n    steps: [{run: echo x}]\n' % (n, e)
    t = t.replace('      ix: ${{', "      l2: '[{\"py\":[\"3.12\"],\"arch\":[\"x64\"]},{}]'\n      l3: '{\"push\":{\"py\":[\"3.12\"],\"arch\":[\"x64\"]}}'\n      l4: '{\"py\":[\"3.12\"],\"arch\":[\"x64\"]}'\n      ix: ${{")
    w(fx, '.github/workflows/main.yml', t)


# conditions of typical workflows: job if:, call if:, step if:, and as a boolean call input
IFS = r"""
contains(github.event.head_commit.message, 'fixture')
startsWith(github.event.head_commit.message, 'FIXTURE pi')
!contains(github.event.head_commit.message, '[skip-x]')
github.event.head_commit.message == 'fixture pi-if'
contains(github.ref, 'refs/tags/')
github.ref_type == 'branch'
github.event.created
github.event.deleted == false
github.event.forced == 'false'
github.event.pull_request == null
!github.event.pull_request
github.event.pull_request.head.repo.full_name == github.repository
contains(github.event.pull_request.labels.*.name, 'x')
!contains(github.event.pull_request.labels.*.name, 'x')
contains(github.event.commits.*.message, 'fixture pi-if')
contains(join(github.event.commits.*.message), 'PI-IF')
contains(github.event.commits.*.added, 'x')
contains(toJSON(github.event.commits.*.message), 'pi-if')
contains(fromJSON('["main","develop"]'), github.ref_name)
contains('["refs/heads/x","refs/heads/fx/pi-if"]', github.ref)
@false == 'true'
@false
@false == false
@false == 'FALSE'
fromJSON(@false)
@empty
@empty == ''
@nope == null
@nope == ''
@nope == 0
needs.src.result == 'Success'
contains(needs.*.result, 'failure')
!contains(needs.*.result, 'failure')
contains(@arr, '"b"')
contains(fromJSON(@arr), 'b')
@arr != '[]'
fromJSON(@arr)[0] == 'a'
fromJSON(@arr)[3] == null
fromJSON(@arr)[3] == ''
fromJSON(@obj).pkgs[0]
fromJSON(@obj).pkgs[0].ver > 1
fromJSON(@obj).pkgs[0].ver == '1.1'
fromJSON(@obj).pkgs[0].ver == '1.10'
fromJSON(@obj).pkgs[5]
fromJSON(@obj).pkgs == ''
fromJSON(@obj).pkgs[0] == fromJSON(@obj).pkgs[0]
fromJSON(@empty)
fromJSON(@empty || '[]')[0] == null
@empty && fromJSON(@empty)
fromJSON(@msg)
github.actor != 'dependabot[bot]'
github.repository == 'SANKALPHS/LCI-difftest'
github.repository_owner == 'sankalphs'
github.event.repository.fork
github.event.repository.default_branch == 'main'
format('refs/heads/{0}', github.event.repository.default_branch) == github.ref
vars.NOPE == ''
vars.NOPE
vars['NOPE'] == null
inputs.x == null
inputs.dry != true
!inputs.dry
github.event.inputs.x == ''
github.event.schedule == null
github.run_attempt == 1
github.run_attempt > 1
github.run_attempt == '1.0'
github.run_number > 0
success() && @false == 'true' || always()
always() && @false == 'true'
!cancelled() && needs.src.result == 'success'
failure() || @false == 'false'
endsWith(github.ref, '-if')
github.ref != 'x' && 'false'
case(@false == 'true', true, false)
case(@false, true, false)
case(@empty == '', 'x', fromJSON(@empty))
contains(fromJSON(@obj).pkgs.*.name, 'WEB')
contains(fromJSON(@obj).pkgs.*.on, true)
fromJSON(@obj).pkgs.*.name == 'api'
contains(toJSON(fromJSON(@obj)), '"ver": 2')
contains(toJSON(fromJSON(@obj)), '"ver":2')
toJSON(@html) == '"<b>&\"q\"\\n''s''"'
toJSON(fromJSON(@arr)) == @arr
format('{0}', fromJSON(@obj).f) == '1E+21'
fromJSON(@obj).f == '1e21'
fromJSON(@obj).Big == '12345678901234567890'
fromJSON(@obj).Big == 12345678901234567890
fromJSON('9007199254740993') == 9007199254740992
fromJSON('9223372036854777855') == 9223372036854775808
@hex == '31'
@hex == 31
@exp > '999'
@exp > 999
@msg > 'a'
'v1.10.0' > 'v1.9.0'
startsWith(@msg, 'chore(release):') && !contains(@msg, '[skip-x]')
contains(@msg, fromJSON('"\n"'))
'a' && 'b' == 'b'
!@false == 'x'
!(@false == 'x')
1 < 2 == true
(github.event_name == 'push') == 'true'
github['event']['head_commit']['message'] == github.event.head_commit.message
github.event.head_commit.timestamp > '2020'
github.event.commits[1] == null
github.event.commits[0].distinct
github.base_ref == ''
github.head_ref == null
needs.src.outputs[format('{0}', 'arr')] == @arr
toJSON(needs.src.outputs.nope) == 'null'
join(needs.*.result, ',') == 'success'
github.event.before == '0000000000000000000000000000000000000000'
"""


def ifs(fx='pi-if'):
    import re
    C = [('c%03d' % i, e) for i, e in enumerate(IFS.strip('\n').split('\n'))]
    ref = lambda e: re.sub(r'(?<!\w)@(\w+)', lambda m: 'needs.src.outputs.' + m.group(1), e)
    w(fx, 'show.py', SHOW); w(fx, 'src.py', SRC); w(fx, 'data.json', json.dumps(DATA, ensure_ascii=False, indent=1))
    w(fx, 'cases.txt', ''.join('%s %s\n' % c for c in C))
    head = 'on: push\njobs:\n  src:\n    runs-on: ubuntu-latest\n    outputs:\n' + ''.join('      %s: ${{ steps.s.outputs.%s }}\n' % (k, k) for k in list(DATA) + ['nope'])
    head += '    steps:\n      - uses: actions/checkout@v4\n      - {id: s, run: python3 src.py}\n'
    t = head
    for k, e in C:
        t += '  %s:\n    needs: src\n    if: %s\n    runs-on: ubuntu-latest\n    steps: [{run: echo x}]\n' % (k, y(ref(e)))
    t += '  sum:\n    if: always()\n    needs: [%s]\n    runs-on: ubuntu-latest\n    steps:\n      - run: |\n' % ', '.join(k for k, _ in C)
    t += ''.join('          echo "DIFF::%s.jb=${{ needs.%s.result }}"\n' % (k, k) for k, _ in C) + '      - run: exit 3\n'
    w(fx, '.github/workflows/jobs.yml', t)
    t = head + '  st:\n    needs: src\n    runs-on: ubuntu-latest\n    steps:\n'
    t += ''.join('      - {id: %s, if: %s, continue-on-error: true, run: echo x}\n' % (k, y('${{ always() && (%s) }}' % ref(e))) for k, e in C)
    t += '      - if: always()\n        run: |\n' + ''.join('          echo "DIFF::%s.st=${{ steps.%s.outcome }}"\n' % (k, k) for k, _ in C)
    ok = [(k, e) for k, e in C if not re.search(r'fromJSON\(@(empty|msg)\)$|case\(@false,|always|success\(|failure\(|cancelled', e)]
    t += '  call:\n    needs: src\n    uses: ./.github/workflows/c.yml\n    with:\n' + ''.join('      %s: %s\n' % (k, y('${{ !!(%s) }}' % ref(e))) for k, e in ok)
    w(fx, '.github/workflows/steps.yml', t)
    c = 'on:\n  workflow_call:\n    inputs:\n' + ''.join('      %s: {type: boolean}\n' % k for k, _ in ok)
    c += 'jobs:\n  p:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - env:\n          J: ${{ toJSON(inputs) }}\n        run: python3 show.py json cw\n'
    w(fx, '.github/workflows/c.yml', c)


# limits: one workflow file per case; a file that GitHub refuses has no jobs
def lim(fx='pi-lim'):
    R = '${{ github.event_name }}'  # format('', github.event_name) and {0}: 8 + 3 + 3 + 17 + 1 = 32
    run = lambda text: '        run: |\n          # %s\n          echo "DIFF::%%s=%s"\n' % (text, R)  # text + 27 more characters
    one = lambda body, extra='': 'on: push\n%sjobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      -\n%s' % (extra, body)
    F = {}
    ov = len('# \necho "DIFF::zzz="\n') + len("format('{0}', github.event_name)")
    for n, pad in (('a00', 'a' * (21000 - ov)), ('a01', 'a' * (21001 - ov)), ('q00', "'" * ((21000 - ov) // 2)), ('q01', "'" * ((21000 - ov) // 2 + 1)),
                   ('b00', '{' * ((21000 - ov) // 2)), ('b01', '}' * ((21000 - ov) // 2 + 1)), ('m01', 'é' * (21000 - ov)), ('x01', '😀' * ((21000 - ov) // 2 + 1)),
                   ('x00', '😀' * ((21000 - ov) // 2))):
        F[n] = one(run(pad) % n)
    e = lambda x, k: one('        env:\n          V: %s\n        run: echo "DIFF::%s=$V"\n' % (y('${{ %s }}' % x), k))
    nest = lambda n, x: '(' * n + x + ')' * n
    for k, x in {'d00': nest(49, 'true'), 'd01': nest(46, 'false || true && 1 == !true'), 'd02': nest(48, 'false || true && 1 == 1'), 'd03': nest(47, 'false || !true'),
                 'd04': ' == '.join(['1'] * 49), 'd05': ' == '.join(['1'] * 60), 'd06': ' || '.join(["github.ref == 'r%d'" % i for i in range(80)]),
                 'd07': ' || '.join(["github.ref == 'r%d' && 'v%d'" % (i, i) for i in range(80)]), 'd08': "format('{0}', " * 45 + 'github.event.repository.owner.login' + ')' * 45,
                 'd09': "format('{0}', " * 46 + 'github.event.repository.owner.login' + ')' * 46, 'd10': 'case(false, 1, ' * 49 + '2' + ')' * 49, 'd11': 'case(false, 1, ' * 30 + "github.event.repository['owner']['login'] == 'x' || 'y'" + ')' * 30,
                 'd12': 'fromJSON(' * 3 + "'\"1\"'" + ')' * 2 + ")", 'd13': 'false || (' * 48 + 'true' + ')' * 48, 'd14': "fromJSON('{}')" + '.a' * 48, 'd15': "fromJSON('{}')" + "['a']" * 48, 'd16': "fromJSON('{}')" + '.a' * 49,
                 'd17': 'true && !(' * 24 + 'true' + ')' * 24, 'd18': 'true && !(' * 26 + 'true' + ')' * 26, 'd19': nest(48, "github.sha == ''"), 'd20': nest(47, "github.event.before == ''")}.items():
        F[k] = e(x, k)
    F['i00'] = 'on: push\njobs:\n  t:\n    if: %s\n    runs-on: ubuntu-latest\n    steps: [{run: echo "DIFF::i00=ran"}]\n' % y(' || '.join(["contains(github.ref, 'fx/r%03d')" % i for i in range(550)]) + " || github.event_name == 'push'")
    F['i01'] = 'on: push\njobs:\n  t:\n    if: %s\n    runs-on: ubuntu-latest\n    steps: [{run: echo "DIFF::i01=ran"}]\n' % y(nest(48, "github.event_name == 'push'"))
    F['i02'] = 'on: push\njobs:\n  t:\n    if: %s\n    runs-on: ubuntu-latest\n    steps: [{run: echo "DIFF::i02=ran"}]\n' % y(nest(48, 'always()'))
    F['i03'] = 'on: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps: [{if: %s, run: echo "DIFF::i03=ran"}]\n' % y(' ' * 21000 + "github.event_name == 'push'")
    F['i04'] = 'on: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps: [{run: %s}]\n' % y("echo DIFF::i04=${{" + ' ' * 21000 + "github.event_name == 'push' }}")
    F['r00'] = 'run-name: %s\n' % y('a' * 20960 + ' ' + R) + one('        run: echo "DIFF::r00=ran"\n')
    F['r01'] = 'run-name: %s\n' % y('a' * 21000 + ' ' + R) + one('        run: echo "DIFF::r01=ran"\n')
    F['n01'] = one('        name: %s\n        run: echo "DIFF::n01=ran"\n' % y('a' * 21000 + ' ' + R))
    F['c00'] = one('        uses: actions/checkout@v4\n      - {id: a, continue-on-error: true, uses: ./.github/actions/a}\n      - {id: b, continue-on-error: true, uses: ./.github/actions/b}\n      - run: echo "DIFF::c00=${{ steps.a.outcome }}-${{ steps.b.outcome }}"\n')
    w(fx, '.github/actions/a/action.yml', 'name: a\nruns:\n  using: composite\n  steps:\n    - shell: bash\n' + run('a' * (21000 - ov))[0:].replace('        run', '      run').replace('\n          ', '\n        ') % 'aca')
    w(fx, '.github/actions/b/action.yml', 'name: b\nruns:\n  using: composite\n  steps:\n    - shell: bash\n' + run('a' * (21001 - ov))[0:].replace('        run', '      run').replace('\n          ', '\n        ') % 'acb')
    for k, t in F.items():
        w(fx, '.github/workflows/%s.yml' % k, 'name: %s\n' % k + t)


# which arguments are evaluated: E fails when it is evaluated ('@e' is the empty text of a job output)
LAZY = r"""
false && fromJSON(@e)
true || fromJSON(@e)
case(true, 1, fromJSON(@e))
case(false, fromJSON(@e), 2)
case(true, 1, fromJSON(@e), 2, 3)
contains('abc', fromJSON(@e))
contains(null, fromJSON(@e))
contains('', fromJSON(@e))
contains(fromJSON('[]'), fromJSON(@e))
contains(fromJSON('[1]'), fromJSON(@e))
contains(fromJSON('{}'), fromJSON(@e))
startsWith(fromJSON('[]'), fromJSON(@e))
endsWith(fromJSON('{"a":1}'), fromJSON(@e))
startsWith('', fromJSON(@e))
format('x', fromJSON(@e))
format('{0}', 1, fromJSON(@e))
format('{1}', fromJSON(@e), 1)
format('{{0}}', fromJSON(@e))
github.nope[fromJSON(@e)]
fromJSON('null')[fromJSON(@e)]
fromJSON('[]')[fromJSON(@e)]
fromJSON('{}')[fromJSON(@e)]
fromJSON('"a"')[fromJSON(@e)]
fromJSON('[]').*[fromJSON(@e)]
fromJSON('[{"a":1}]').*[fromJSON(@e)]
null == fromJSON(@e)
fromJSON('[]') == fromJSON(@e)
fromJSON('[]') < fromJSON(@e)
fromJSON('{}') != 1
!fromJSON(@e)
join(fromJSON('[]'), fromJSON(@e))
join(null, fromJSON(@e))
join(fromJSON('[1]'), fromJSON(@e))
toJSON(fromJSON('[]').x[fromJSON(@e)])
fromJSON('[]')[-1]
fromJSON('[1]')['a']
fromJSON('[1]')[1e10]
fromJSON('[1]')[NaN]
fromJSON('[1]')[Infinity]
fromJSON('[1]')[fromJSON('[]')]
fromJSON('{"a":1}')[fromJSON('{}')]
fromJSON('[1,2]')[0.9]
fromJSON('[1,2]')[-0.5]
fromJSON('[1,2]')['0x1']
fromJSON('[1,2]')[' 1 ']
fromJSON('[1,2]')['1.9']
fromJSON('[1,2]')['']
fromJSON('[1,2]')[null]
fromJSON('[1,2]')[2147483648]
fromJSON('[1,2]')[4294967296]
fromJSON('{"Array":1,"Object":2}')[fromJSON('[]')]
fromJSON('{"1.5":1}')[1.50]
fromJSON('{"1E+21":1}')[1e21]
fromJSON('{"NaN":1}')[NaN]
format('{0}', fromJSON('[1]').*)
format(fromJSON('"{0}"'), 1)
format(fromJSON('[]'), 1)
format(12, 1)
format('{0}{1}{0}', format('{{0}}'), '{0}')
format('{0}', '{')
format('{0}\{1\}', 1, 2)
contains(format('{0}', fromJSON('[1]')), 'arr')
startsWith(fromJSON('1e21'), '1E+21')
endsWith(1e21, '21')
startsWith(NaN, 'nan')
contains(Infinity, 'INF')
contains(0.1, '.1')
contains(-0.0, '-')
startsWith(-0.0, '-')
startsWith(0xFF, '255')
contains(fromJSON('[0]'), -0.0)
contains(fromJSON('[0]'), false)
contains(fromJSON('[0]'), '')
contains(fromJSON('[""]'), null)
contains(fromJSON('["0x10"]'), 16)
contains(fromJSON('[16]'), '0x10')
contains(fromJSON('["NaN"]'), NaN)
contains(fromJSON('[{}]'), fromJSON('{}'))
contains(fromJSON('[[1,2]]').*, 1)
contains(fromJSON('{"a":[1]}').a, true)
contains(github.event.commits.*.id, github.sha)
"""


def lazy(fx='pi-lazy'):
    import re
    C = [('t%02d' % i, re.sub(r'@e\b', 'needs.src.outputs.e', e)) for i, e in enumerate(LAZY.strip('\n').split('\n'))]
    w(fx, 'cases.txt', ''.join('%s %s\n' % c for c in C))
    w(fx, 'p.py', "import os,json\nprint('DIFF::%s=%s' % (os.environ['K'], json.dumps(os.environ['V'])))\n")
    t = 'on: push\njobs:\n  src:\n    runs-on: ubuntu-latest\n    outputs: {e: "${{ steps.s.outputs.e }}"}\n    steps: [{id: s, run: "echo e= >> $GITHUB_OUTPUT"}]\n'
    for k, e in C:
        t += '  m%s:\n    needs: src\n    strategy: {matrix: {v: [%s]}}\n    name: m%s\n    runs-on: ubuntu-latest\n    steps: [{uses: actions/checkout@v4}, {run: python3 p.py, env: {K: %s.mx, V: "${{ matrix.v }}"}}]\n' % (k, y('<${{ %s }}>' % e), k, k)
    t += '  rn:\n    needs: src\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n'
    t += ''.join('      - {id: %s, continue-on-error: true, run: python3 p.py, env: {K: %s.rn, V: %s}}\n' % (k, k, y('<${{ %s }}>' % e)) for k, e in C)
    t += '      - run: |\n' + ''.join('          echo "DIFF::%s.rn.o=${{ steps.%s.outcome }}"\n' % (k, k) for k, _ in C)
    t += '  sum:\n    if: always()\n    needs: [%s]\n    runs-on: ubuntu-latest\n    steps:\n      - run: |\n' % ', '.join('m' + k for k, _ in C)
    t += ''.join('          echo "DIFF::%s.mx.r=${{ needs.m%s.result }}"\n' % (k, k) for k, _ in C)
    w(fx, '.github/workflows/main.yml', t)


# context values that only the runner knows, and whole contexts, in each field
CTX = """github.job|github.workspace|github.action|github.action_path|github.action_ref|github.action_repository|github.action_status|github.event_path|github.env|github.path|github.output|github.step_summary|github.state
github.retention_days|github.repositoryUrl|github.secret_source|github.artifact_cache_size_limit|github.repository_visibility|github.ref_protected|github.base_ref|github.head_ref|github.server_url|github.api_url|github.graphql_url
github.workflow|github.workflow_ref|github.ref|github.ref_name|github.ref_type|github.run_attempt|github.event.after|github.event.inputs|github.event.ref|github.repository_owner|github.nope|github.event.nope""".replace('\n', '|').split('|')


def ctx(fx='pi-ctx'):
    C = [('c%03d' % i, 'toJSON(%s)' % e) for i, e in enumerate(CTX)]
    W = ['toJSON(@)', 'toJSON(@.src)', 'toJSON(@.src.outputs)', 'toJSON(@.src.outputs.big)', 'join(@.*.result)', "contains(@.*.result, 'Success')", 'toJSON(@.nope)', "@.src.outputs.A", 'toJSON(vars)', "toJSON(@['src'].result)", 'toJSON(@.src.name)', 'toJSON(@.src.outcome)', 'toJSON(@.src.conclusion)', 'join(@.src.outputs.*, 0)']
    C += [('c%03d' % (len(C) + i), e) for i, e in enumerate(W)]
    w(fx, 'cases.txt', ''.join('%s %s\n' % c for c in C)); w(fx, 'show.py', SHOW)
    ex = lambda e, r='needs': '<${{ %s }}>' % e.replace('@', r)
    S = lambda ind, r='needs', pre='': ''.join('%s%s%s: %s\n' % (' ' * ind, pre, k, y(ex(e, r))) for k, e in C)
    src = '  src:\n    runs-on: ubuntu-latest\n    outputs: {b: "1", a: "<x>", E: "", big: "${{ 12345678901234567890 }}"}\n    steps: [{run: echo x}]\n'
    st = lambda env, cmd: '    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - id: q\n        env:\n%s        run: %s\n' % (env, cmd)
    J = lambda j: '          J: ${{ toJSON(%s) }}\n' % j
    t = 'name: ctx\non: push\njobs:\n' + src
    t += '  mx:\n    needs: src\n    strategy:\n      matrix:\n        include:\n          - k: 1\n' + S(12) + st(J('matrix'), 'python3 show.py json mx')
    t += '  se:\n    needs: src\n' + st(S(10, pre='X_'), 'python3 show.py env se')
    t += '  call:\n    needs: src\n    uses: ./.github/workflows/c.yml\n    with:\n' + S(6)
    # a decision per scheduling field: github.job and github.workspace are null on the server
    D = "case(github.job == null && github.workspace == null && github.action == null, %s, %s)"
    t += '  dto:\n    timeout-minutes: ${{ ' + D % ('5', "'x'") + ' }}\n    runs-on: ubuntu-latest\n    steps: [{run: echo x}]\n'
    t += "  dcg:\n    concurrency: {group: \"${{ " + D % ("format('g-{0}', github.run_id)", "''") + " }}\", cancel-in-progress: \"${{ github.job != null }}\"}\n    runs-on: ubuntu-latest\n    steps: [{run: echo x}]\n"
    t += '  dro:\n    runs-on: ${{ ' + D % ("'ubuntu-latest'", "'windows-latest'") + ' }}\n    steps: [{run: echo x}]\n'
    t += '  dff:\n    strategy: {fail-fast: "${{ ' + D % ('false', "true") + ' }}", max-parallel: "${{ ' + D % ('2', "1") + ' }}", matrix: {k: [1]}}\n    runs-on: ubuntu-latest\n    steps: [{run: "echo DIFF::dff=${{ strategy.fail-fast }}-${{ strategy.max-parallel }}"}]\n'
    t += '  dce:\n    continue-on-error: ${{ ' + D % ('true', "false") + ' }}\n    runs-on: ubuntu-latest\n    steps: [{run: exit 1}]\n'
    t += '  djf:\n    if: ' + y(D % ('true', "false")) + '\n    runs-on: ubuntu-latest\n    steps: [{run: echo x}]\n'
    ds = ['dto', 'dcg', 'dro', 'dff', 'dce', 'djf']
    t += '  sum:\n    needs: [call, %s]\n    if: always()\n' % ', '.join(ds) + st(J('needs.call.outputs'), 'python3 show.py json co')
    t += '      - run: |\n' + ''.join('          echo "DIFF::%s.r=${{ needs.%s.result }}"\n' % (d, d) for d in ds) + '      - run: exit 3\n'
    w(fx, '.github/workflows/main.yml', t)
    c = 'on:\n  workflow_call:\n    inputs:\n' + ''.join('      %s: {type: string}\n' % k for k, _ in C) + '      dj: {type: string, default: "${{ toJSON(github.job) }}${{ toJSON(github.workspace) }}${{ toJSON(github.repositoryUrl) }}"}\n    outputs:\n' + ''.join('      %s: {value: %s}\n' % (k, y(ex(e, 'jobs'))) for k, e in C)
    c += 'jobs:\n' + src + '  cw:\n    needs: src\n' + st(J('inputs'), 'python3 show.py json cw') + '      - {run: \'echo "DIFF::dj=$V"\', env: {V: "${{ inputs.dj }}"}}\n'
    w(fx, '.github/workflows/c.yml', c)


if __name__ == '__main__':
    for a in sys.argv[1:]:
        {'val': val, 'json': js, 'srv': srv, 'ord': order, 'ifs': ifs, 'lim': lim, 'lazy': lazy, 'ctx': ctx}[a]()
