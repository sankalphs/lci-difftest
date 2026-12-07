"""XI minimal fixtures (ubuntu-latest legs; run with xi_tool.py so Windows lci uses --os-policy all).

  python findings/xi_mins.py        write fixtures/xi-min-*
"""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP = '''    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          M: ${{ toJSON(matrix) }}
        run: |
          printf 'DIFF::%s=%s|%s|%s\\n' "${{ github.job }}.${{ strategy.job-index }}" "${{ strategy.job-total }}" "${{ github.job }}" "$(printf '%s' "$M" | sed 's/^ *//' | tr -d '\\r\\n')"
'''


def q(x):
    return json.dumps(x, ensure_ascii=False)


def fj(text):
    e = "${{ fromJSON('" + text.replace("'", "''") + "') }}"
    return "'" + e.replace("'", "''") + "'"


def write(name, files):
    d = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(d, ignore_errors=True)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd)
    for f, jobs in files.items():  # one file per job: a refused matrix refuses its whole run
        for jid, (m, extra) in jobs.items():
            body = f'  {jid}:\n{extra}    strategy:\n      fail-fast: false\n      matrix: {m}\n{STEP}'
            open(os.path.join(wd, jid + '.yml'), 'w', newline='\n', encoding='utf-8').write(
                f'name: {jid}\non: push\njobs:\n{body}')
    open(os.path.join(d, 'README.md'), 'w').write(f'{name}: findings/xi_mins.py\n')


def j(m, extra=''):
    return (m, extra)


write('xi-min-mx-partial', {'partial.yml': {
    'exc_obj': j('{cfg: [{k: 1, j: 2}, {k: 2}], exclude: [{cfg: {k: 1}}]}'),
    'inc_obj': j('{cfg: [{k: 1, j: 2}, {k: 2}], include: [{cfg: {k: 1}, extra: partial}]}'),
    'exc_super': j('{cfg: [{k: 1}, {k: 2}], exclude: [{cfg: {k: 1, x: 9}}]}'),
    'exc_emptyobj': j('{cfg: [{k: 1}, {k: 2}], v: [a, b], exclude: [{cfg: {}, v: a}]}'),
    'exc_nested': j('{cfg: [{k: {m: 1, n: 2}}, {k: {m: 2}}], exclude: [{cfg: {k: {m: 1}}}]}'),
    'exc_objcase': j('{cfg: [{k: x}, {k: y}], exclude: [{cfg: {K: x}}]}'),
    'exc_arr_prefix': j('{a: [[1, 2], [2], [3]], exclude: [{a: [1]}]}'),
    'exc_arr_elem': j('{a: [[1, 2], [3]], exclude: [{a: [2]}]}'),
    'exc_arr_order': j('{a: [[1, 2], [3]], exclude: [{a: [2, 1]}]}'),
    'exc_arr_longer': j('{a: [[1], [3]], exclude: [{a: [1, 2]}]}'),
    'exc_arr_empty': j('{a: [[1], [2]], v: [a, b], exclude: [{a: [], v: a}]}'),
    'exc_arr_objs': j('{a: [[{k: 1, j: 2}], [{k: 2}]], exclude: [{a: [{k: 1}]}]}'),
    'inc_arr_prefix': j('{a: [[1, 2], [3]], include: [{a: [1], extra: prefix}]}'),
    'exc_json': j(fj('{"cfg":[{"k":1,"j":2},{"k":2}],"exclude":[{"cfg":{"k":1}}]}')),
}})

write('xi-min-mx-keyword', {'keyword.yml': {
    'yaml_Include': j('{v: [x], Include: [{v: y}]}'),
    'yaml_Exclude': j('{v: [x, y], Exclude: [{v: x}]}'),
    'yaml_INCLUDE_only': j('{INCLUDE: [{v: y}, {v: z}]}'),
    'json_Include': j(fj('{"v":["x"],"Include":[{"v":"y"}]}')),
    'json_EXCLUDE': j(fj('{"v":["x","y"],"EXCLUDE":[{"v":"x"}]}')),
    'yaml_lower_include': j('{v: [x], include: [{v: y}]}'),
}})

write('xi-min-mx-splice', {'splice.yml': {
    'axis_mid': j('{a: [0, ' + q("${{ fromJSON('[1, 2]') }}") + ', 3]}'),
    'axis_one': j('{a: [' + q("${{ fromJSON('[1]') }}") + ', x]}'),
    'axis_empty': j('{a: [' + q("${{ fromJSON('[]') }}") + ', 5]}'),
    'axis_nested': j('{a: [[' + q("${{ fromJSON('[1, 2]') }}") + ', 9], [x]]}'),
    'axis_obj': j('{a: [' + q("""${{ fromJSON('{"k":1}') }}""") + ', x]}'),
    'axis_str': j('{a: [' + q("${{ '[1,2]' }}") + ', x]}'),
    'inc_list': j('{a: [x], include: [' + q("""${{ fromJSON('[{"a":"x","e":1},{"a":"y","e":2}]') }}""") + ']}'),
    'exc_list': j('{a: [x, y, z], exclude: [' + q("""${{ fromJSON('[{"a":"x"},{"a":"y"}]') }}""") + ']}'),
    'inc_value': j('{a: [x], include: [{a: x, v: [' + q("${{ fromJSON('[1, 2]') }}") + ']}]}'),
}})

write('xi-min-mx-incname', {'incname.yml': {
    'n1': j('{b: [1], a: [2], include: [{z: 9, a: 5, b: 6}]}'),
    'n2': j('{a: [x], b: [y], include: [{a: x, c: 2, b: z}]}'),
    'n3': j('{a: [x], b: [y], include: [{c: 1}, {a: x, c: 2, b: z}]}'),
    'n4': j('{a: [x], b: [y], include: [{d: 1}, {a: x, c: 2, b: z}]}'),
    'n5': j('{a: [x], include: [{c: 1}, {c: 2, a: q}]}'),
    'n6': j('{a: [x], include: [{c: 1, d: 1}, {d: 2, a: q, c: 3}]}'),
    'n7': j('{a: [x], include: [{c: 1}, {e: 5, a: q, c: 2}]}'),
    'n8': j('{include: [{c: 1, a: 1}, {a: 2, c: 2}]}'),
    'n9': j('{a: [x], include: [{c: 1}, {d: 4, c: 2, a: q}]}'),
}})

write('xi-min-mx-namelit', {'namelit.yml': {
    'l1': j('{a: [x, y]}', "    name: ${{ 'Lit' }}\n"),
    'l2': j('{a: [x, y]}', "    name: A ${{ 'b' }}\n"),
    'l3': j('{a: [x, y]}', "    name: ${{ format('F{0}', 1) }}\n"),
    'l4': j('{a: [x, y]}', "    name: ${{ 1 }}\n"),
    'l5': j('{a: [x, y]}', "    name: ${{ github.event_name }}\n"),
    'l6': j('{a: [x, y]}', "    name: ${{ 'L' }}-${{ github.event_name }}\n"),
    'l7': j('{a: [x, y]}', "    name: ${{ true && 'T' }}\n"),
    'l8': j('{a: [x, y]}', "    name: Plain\n"),
    'l9': j('{a: [x, y]}', "    name: ${{ toJSON('j') }}\n"),
}})

write('xi-min-mx-dupkey', {'dupkey.yml': {
    'd1': j(fj('{"a":[1],"A":[2]}')),
    'd2': j(fj('{"A":[1],"a":[2]}')),
    'd3': j(fj('{"a":[1],"b":[3],"A":[2]}')),
}})
print('written')
