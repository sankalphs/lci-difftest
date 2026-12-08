"""YW: writes fixtures/yw-misc1 (format index forms, env templates, short-circuit, indexes)."""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures', 'yw-misc1')

ENV = {
    'T1': 'a}b', 'T2': '{+1}', 'T3': '{-0}', 'T4': '{0}}}{{', 'T5': '{0:x}', 'T6': '{ 0}',
    'T7': '{0 }', 'T8': '{00}', 'T9': '{-1}', 'T10': '}{0}', 'T11': '{0:}', 'T12': '{}',
    'T13': '{0}', 'T14': '{1}', 'T15': '{{0}', 'T16': '{0}}', 'T17': '{256}', 'T18': '{٠}',
    'N': '1', 'E': '', 'S': ' x ',
}

C = []
def c(e):
    C.append(e)

# format templates as literals
for t in ['a}b', '{+1}', '{-0}', '{0}}}}{{{{', '{0:x}', '{ 0}', '{0 }', '{00}', '{-1}', '}{0}', '{0:}',
          '{}', '{{0}', '{0}}', '{256}', '{0:}}}', '{0::}', '{0:{{}', '{1}{0}', '{0}{2}']:
    c("format('%s', 'A', 'B')" % t)
# format templates from env (not literal)
for i in range(1, 19):
    c("format(env.T%d, 'A', 'B')" % i)
c("format(env.T13)")
c("format(env.T13, fromJSON('[1]'))")
c("format(env.T13, env)")
c("format(env.N, 'A')")
c("format(env.E, 'A')")
c("format(fromJSON('\"{0}-{1}\"'), 1, 2)")
c("format(1, 'A')")
c("format(true)")
c("format(null, 'A')")
c("format('{0}', null)")
c("format('{0}', -0)")
c("format('{1}', fromJSON('x'), 'B')")
c("format('{0}', 'A', fromJSON('x'))")
# short-circuit with errors in the unused operand
c("false && fromJSON('x')")
c("true || fromJSON('x')")
c("null && format('{0}')")
c("'a' || format('}')")
c("0 && fromJSON('[1]')[5].x")
c("(false && fromJSON('x')) == false")
c("!(true || fromJSON('x'))")
c("fromJSON('x') || true")
c("false || fromJSON('x')")
c("env.E && fromJSON(env.E)")
c("env.N || fromJSON(env.E)")
c("toJSON(false && fromJSON('x'))")
c("1 == 1 || fromJSON('x')")
# indexes
for ix in ["[-1]", "['-1']", "['1']", "[' 1 ']", "[1e0]", "[0x1]", "[2147483648]", "[-0]", "['1.0']",
           "[fromJSON('1')]", "['']", "[env.N]", "[-1.5]", "[0.99999]"]:
    c("toJSON(fromJSON('[10,20]')%s)" % ix)
for ix in ["[1]", "[true]", "[null]", "['']", "[1.0]", "['a']", "['A']", "[' a']"]:
    c("toJSON(fromJSON('{\"1\":5,\"true\":6,\"null\":7,\"\":8,\"a\":9}')%s)" % ix)
c("toJSON('abc'[0])")
c("toJSON(env['N'])")
c("toJSON(env['n'])")
c("toJSON(env[''])")
c("toJSON(fromJSON('[[1,2],[3]]').*[0])")
c("toJSON(fromJSON('[[1,2],[3]]')[0][-1])")
# contains / join / starts
c("contains(fromJSON('[1]'), '1')")
c("contains(fromJSON('[\"1\"]'), 1)")
c("contains(fromJSON('[true]'), 'true')")
c("contains(fromJSON('[null]'), '')")
c("contains(fromJSON('[\"\"]'), null)")
c("contains(fromJSON('[\"A\"]'), 'a')")
c("contains(fromJSON('[[1]]'), fromJSON('[1]'))")
c("contains(fromJSON('{\"a\":1}'), 'a')")
c("contains(fromJSON('[\"0x10\"]'), 16)")
c("contains(fromJSON('[\" 1 \"]'), 1)")
c("contains(1.0, '1.0')")
c("contains(1e21, 'e')")
c("startsWith(-0, '-')")
c("endsWith(0.1, '1')")
c("join(fromJSON('[1,2]'), null)")
c("join(fromJSON('[1,2]'), fromJSON('[]'))")
c("join(fromJSON('[1,2]'), true)")
c("join(fromJSON('[1,2]'), 1.50)")
c("join(fromJSON('[null,true,1.5,\"x\",-0]'), '|')")
c("join(fromJSON('[{},[]]'), '|')")
c("join(fromJSON('[]'), 'x')")
c("join(fromJSON('{\"a\":1}'), 'x')")
c("join(env, ',')")
# toJSON / fromJSON forms
c("toJSON(fromJSON(' true '))")
c("toJSON(fromJSON('\"\\u2028\\u2029\"'))")
c("toJSON(fromJSON('\"\\ud800\"'))")
c("toJSON(fromJSON('\"\\ud83d\\ude00\"'))")
c("toJSON(fromJSON('\"\\u007f\\u0080\\u00a0\"'))")
c("toJSON(fromJSON('\"<>&\\u0027\"'))")
c("toJSON(fromJSON('\"\\/\"'))")
c("toJSON(fromJSON('[1E2, 1e-0, 2.000]'))")
c("toJSON(fromJSON('{\"b\":1,\"a\":{\"d\":1,\"c\":2}}'))")
c("toJSON(fromJSON('{\"a\":[]}'))")
c("toJSON(fromJSON('[{}]'))")
c("toJSON('')")
c("toJSON(' ')")
c("toJSON(1.0)")
c("toJSON(-1.5e-10)")
c("toJSON(fromJSON('123456789012345678'))")
c("fromJSON(toJSON(fromJSON('{\"a\":1}'))).a")
c("fromJSON('\"\\\"x\\\"\"')")
# short-circuit where the unused operand is a call or compare that lci rewrites
c("false && fromJSON('x') == 1")
c("true || fromJSON('x') < 1")
c("false && contains(fromJSON('x'), 1)")
c("false && startsWith(fromJSON('x'), 'a')")
c("false && join(fromJSON('x'), ',')")
c("false && toJSON(fromJSON('x'))")
c("false && format('{0}', fromJSON('x'))")
c("false && format('{9}', 1)")
c("false && fromJSON('[1]')[fromJSON('x')]")
c("true || case(fromJSON('x'), 1, 2)")
c("false && hashFiles('[')")
c("null || (false && fromJSON('x') != 1)")
# case()
for e in ["case(true, 'a', 'b')", "case(false, 'a', 'b')", "case(false, 'a', true, 'b', 'c')",
          "case(false, 'a', false, 'b', 'c')", "case(1, 'a', 'b')", "case(0, 'a', 'b')", "case('x', 'a', 'b')",
          "case('', 'a', 'b')", "case('true', 'a', 'b')", "case(null, 'a', 'b')", "case(fromJSON('true'), 'a', 'b')",
          "case(fromJSON('[]'), 'a', 'b')", "case(env.N == 1, 'a', 'b')", "case(env.N, 'a', 'b')",
          "case(true, 'a', fromJSON('x'))", "case(false, fromJSON('x'), 'b')", "case(true, 1, 2) == 1",
          "toJSON(case(true, fromJSON('[1]'), 2))", "toJSON(case(false, 1, null))", "CASE(true, 'a', 'b')",
          "case(!env.E, 'a', 'b')", "case(env.E || false, 'a', 'b')", "case(contains('ab', 'b'), 'a', 'b')",
          "case(true, case(false, 'x', 'y'), 'z')", "format('{0}', case(true, 1.50, 2))",
          "case(fromJSON('x'), 'a', 'b')", "case(true && 'x', 'a', 'b')", "case(1 == 1, 'a', fromJSON('x') == 1, 'b', 'c')",
          "case(false, 'a', fromJSON('x'), 'b', 'c')"]:
    c(e)

wf = {'name': 'misc', 'on': 'push', 'env': ENV, 'jobs': {'misc': {
    'strategy': {'fail-fast': False, 'matrix': {'os': ['ubuntu-latest', 'windows-latest']}},
    'runs-on': '${{ matrix.os }}', 'defaults': {'run': {'shell': 'bash'}}, 'steps': []}}}
steps = wf['jobs']['misc']['steps']
outs = []
for i, e in enumerate(C):
    sid = 'm%03d' % i
    steps.append({'id': sid, 'continue-on-error': True, 'env': {'V': '${{ %s }}' % e},
                  'run': 'printf "DIFF::%s=[%%s]\\n" "$V"' % sid})
    outs.append('DIFF::o%s=${{ steps.%s.outcome }}' % (sid, sid))
steps.append({'if': 'always()', 'run': 'cat <<\'EOF\'\n' + '\n'.join(outs) + '\nEOF'})
# if: short-circuit forms
for i, e in enumerate(["false && fromJSON('x')", "success() || fromJSON('x')", "!success() && fromJSON('x')",
                       "always() || fromJSON('x')", "fromJSON('x') && false", "${{ false }} && fromJSON('x')"]):
    sid = 'i%02d' % i
    steps.append({'id': sid, 'continue-on-error': True, 'if': e, 'run': 'echo "DIFF::%s=ran"' % sid})
steps.append({'if': 'always()', 'run': 'echo "DIFF::END=${{ job.status }}"\n' +
              '\n'.join('echo "DIFF::oi%02d=${{ steps.i%02d.outcome }}"' % (i, i) for i in range(6))})

os.makedirs(os.path.join(FX, '.github', 'workflows'), exist_ok=True)
import yaml  # noqa
class D(yaml.SafeDumper):
    pass
def s(d, v):
    style = '|' if '\n' in v else ("'" if any(ch in v for ch in ':{}[]#&*!|>\'"%@`,?-') or v in ('', ' x ') or v.strip() != v else None)
    return d.represent_scalar('tag:yaml.org,2002:str', v, style=style)
D.add_representer(str, s)
with open(os.path.join(FX, '.github', 'workflows', 'misc.yml'), 'w', encoding='utf-8', newline='\n') as f:
    yaml.dump(wf, f, Dumper=D, sort_keys=False, allow_unicode=True, width=10000)
with open(os.path.join(FX, 'README.md'), 'w', encoding='utf-8') as f:
    f.write('YW misc expression cases: format index forms, env templates, short-circuit, indexes. findings/yw_gen5.py\n')
with open(os.path.join(FX, 'difftest.json'), 'w') as f:
    json.dump({'lci_args': ['--parallel', '1']}, f)
print(len(C), 'cases')
