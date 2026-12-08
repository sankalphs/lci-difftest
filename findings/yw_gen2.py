"""YW generator 2: template parsing cases (yw-tpl1) and step continue-on-error (yw-coe2).

python findings/yw_gen2.py -> fixtures/yw-tpl1 (run per file), fixtures/yw-coe2, findings/yw_cases2.json
"""
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAD = '''    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:'''
PRINT = 'v="${!k}"; v="${v//$\'\\r\'/\\\\r}"; v="${v//$\'\\n\'/\\\\n}"; echo "DIFF::$k=[$v]"'


def yq(s):
    return json.dumps(s, ensure_ascii=False)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


cases = {}
# safe: whole env values (raw YAML value text after "KEY: ")
SAFE = ["${{ FROMJSON('1') }}", "${{ ToJson(1) }}", "${{ Contains('ab','B') }}", "${{ STARTSWITH('ab','A') }}",
        "${{ format('{0}', GITHUB.event_name) }}", "${{ Github.EVENT_NAME }}", "${{ github['event_name'] }}",
        "${{ github['EVENT_NAME'] }}", "${{ env['NUM'] }}", "${{ env.num }}", "${{ ENV.NUM }}",
        "${{ Runner.OS == runner.os }}", "${{ JOIN(fromJSON('[1,2]')) }}", "${{ hashfiles('nope') }}",
        "a${{ 1 }}b", "${{ 1 }}${{ 2 }}", "${{ true }} x", "${{ null }}x", "x${{ '' }}y", "${{ 1.0 }}-${{ 1e21 }}",
        "$${{ 1 }}", "${ {1} }", "${{1}}", "${{ 1 }} ${{ 2 }}", "\\${{ 1 }}", "${{ 'a' }}${{ 'b' }}",
        yq(" ${{ 1 }} "), yq("${{ 'x' }}\n"), "${{ '{0}' }}", "${{ format('{{') }}", "${{ '$' }}{{ 1 }}",
        yq("{{ 1 }}"), "$ {{ 1 }}", 
        "${{ 'a'=='A' }}", "${{ 1!=2 }}", "${{ !true }}", "${{(1)}}", "${{ ( ( 1 ) ) }}",
        "${{ -1 }}", "${{ env.NUM==5 }}", "${{ env['N' ] }}", "${{ github.event_name }}${{ github.event_name }}",
         "${{ 'x' }} # not a comment",
        "${{ matrix.os != '' && 'y' || 'n' }}", "${{ 0.0 }}",
        "${{ 'é' }}${{ '\u00e9' }}", "${{ fromJSON('\"\\u00e9\"') == 'É' }}", "${{ 'ǅ' == 'ǆ' }}"]
RISKY = ["x${{ fromJSON('[1]') }}", "x${{ github.event.repository.owner }}", "${{ fromJSON('{}') }}y",
         "${{ fromJSON('[1]') }}", "${{ 1 }}${{ fromJSON('{}') }}", 
         "${{ github.nope.x }}", "${{ hashFiles('nope') }}${{ fromJSON('[]') }}"]
# per file: template parser edge cases
PARSE = ["${{ '}}' }}", "${{ 'a}}b' }}", "${{ '${{' }}", "${{ '${{ 1 }}' }}", "${{ format('{0}}}', 1) }}",
         "${{ '}' }}", "${{ '{' }}", "|\n            ${{\n              1\n            }}", "${{ }}", "${{ 1 }} }}",
         "${{ ${{ 1 }} }}", "${{ 'a' }} ${{", "${{ 1 # c }}", "${{ 'x' }}}}", "${{ format('}}') }}",
         "${{ format('{{}}') }}", "${{ '' }}}}{{", "${{ 1 }}${{", "|\n            a\n            ${{ 1 }}\n            b",
         "${{ 'a' == 'a' }}}", "${{ format('{0}', '}}') }}", "${{ fromJSON('{\"a\":\"}}\"}').a }}",
         "${{ \"x\" }}", "${{ `x` }}", "${{ fromJSON('\"}}\"') == '}' }}", "${{ format('{0}', '${{ 1 }}') }}",
         "${{ toJSON('${{') }}", "${{{ 1 }}", "${{ 'a' }}}", "|\n            ${{ 'a'\n            }}","${{ 1 }}{{ 2 }}}}", "${{ 1. }}", "${{ 00 }}", "${{ 1_000 }}", "${{ - 1 }}", "${{ success() }}", "${{ always() }}"]

fx = os.path.join(ROOT, 'fixtures', 'yw-tpl1')
shutil.rmtree(fx, ignore_errors=True)
L = ['name: tpl-safe', 'on: push', 'env:', '  NUM: "5"', 'jobs:', '  safe:', HEAD]
ids = []
for i, v in enumerate(SAFE):
    cid = f'TS{i:03d}'
    cases[cid] = v
    ids.append(cid)
for c in range(0, len(ids), 30):
    chunk = ids[c:c + 30]
    L += [f'      - name: chunk {c}', '        env:'] + [f'          {k}: {cases[k]}' for k in chunk]
    L += ['        run: |', f'          for k in {" ".join(chunk)}; do {PRINT}; done']
L += ['  risky:', HEAD]
for i, v in enumerate(RISKY):
    cid = f'TR{i:03d}'
    cases[cid] = v
    L += [f'      - id: s{i}', '        continue-on-error: true', '        env:', f'          V: {v}',
          f'        run: v="$V"; echo "DIFF::{cid}=[${{v//$\'\\n\'/\\\\n}}]"']
L += ['      - if: always()', '        run: |']
L += [f'          echo "DIFF::TR{i:03d}.o=${{{{ steps.s{i}.outcome }}}}"' for i in range(len(RISKY))]
write(os.path.join(fx, '.github', 'workflows', 'tpl-safe.yml'), '\n'.join(L) + '\n')
for i, v in enumerate(PARSE):
    cid = f'TP{i:03d}'
    cases[cid] = v
    t = '\n'.join([f'name: tp{i:03d}', 'on: push', 'jobs:', '  p:', HEAD, '      - id: s', '        env:',
                   f'          V: {v}', f'        run: v="$V"; echo "DIFF::{cid}=[${{v//$\'\\n\'/\\\\n}}]"',
                   '      - if: always()', f'        run: echo "DIFF::{cid}.o=${{{{ steps.s.outcome }}}}"']) + '\n'
    write(os.path.join(fx, '.github', 'workflows', f'tp{i:03d}.yml'), t)
write(os.path.join(fx, 'README.md'), 'YW template parsing cases. Run per file (findings/yw_pre.py).\n')
write(os.path.join(fx, 'difftest.json'), json.dumps({'lci_args': ['--parallel', '1']}))

# ---- coe2: unique leg names ----
fx2 = os.path.join(ROOT, 'fixtures', 'yw-coe2')
shutil.rmtree(fx2, ignore_errors=True)
COE = [("s_true", "'true'"), ("b_true", "true"), ("s_TRUE", "'TRUE'"), ("s_True", "'True'"), ("n_1", "1"),
       ("s_1", "'1'"), ("s_sp", "' true '"), ("s_yes", "'yes'"), ("b_false", "false"), ("s_false", "'false'"),
       ("s_empty", "''"), ("n_0", "0"), ("f_15", "1.5")]
inc = '\n'.join(f'          - {{ id: {a}, v: {b} }}' for a, b in COE)
t = f'''name: coe2
on: push
jobs:
  coe:
    name: coe ${{{{ matrix.os }}}} ${{{{ matrix.id }}}}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        id: [x]
        exclude:
          - id: x
        include:
{chr(10).join(f"          - {{ os: {o}, id: {a}, v: {b} }}" for o in ['ubuntu-latest', 'windows-latest'] for a, b in COE)}
    runs-on: ${{{{ matrix.os }}}}
    defaults:
      run:
        shell: bash
    steps:
      - id: s
        continue-on-error: ${{{{ matrix.v }}}}
        run: exit 1
      - if: always()
        env:
          V: ${{{{ toJSON(matrix.v) }}}}
        run: echo "DIFF::COE_${{{{ matrix.id }}}}=$V|${{{{ steps.s.outcome }}}}|${{{{ steps.s.conclusion }}}}"
  direct:
{HEAD}
      - id: a
        continue-on-error: ${{{{ 'true' }}}}
        run: exit 1
      - id: b
        if: always()
        continue-on-error: ${{{{ fromJSON('true') }}}}
        run: exit 1
      - id: c
        if: always()
        continue-on-error: ${{{{ 1 == 1 }}}}
        run: exit 1
      - if: always()
        run: echo "DIFF::DIRECT=${{{{ steps.a.conclusion }}}}|${{{{ steps.b.conclusion }}}}|${{{{ steps.c.conclusion }}}}"
'''
write(os.path.join(fx2, '.github', 'workflows', 'coe2.yml'), t)
write(os.path.join(fx2, 'README.md'), 'YW step continue-on-error values with unique leg names.\n')
write(os.path.join(fx2, 'difftest.json'), json.dumps({'lci_args': ['--parallel', '1']}))
json.dump(cases, open(os.path.join(ROOT, 'findings', 'yw_cases2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(cases), 'cases')
