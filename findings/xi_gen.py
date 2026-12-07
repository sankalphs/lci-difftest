"""XI: differential fuzz of strategy.matrix expansion (lci vs GitHub).

  python findings/xi_gen.py <fixture>      write fixtures/<fixture> (default xi-fuzz1)

Every case is one job c<NNN> on ubuntu-latest. Each leg prints
  DIFF::<case>.<job-index>=<job-total>|<github.job>|<toJSON(matrix) on one line>
Safe cases (valid on GitHub, I expect) go 25 per file s<NN>.yml. Risky cases (may be
refused by GitHub or fail at run time) get one file each r<NN>.yml, so one refusal does
not hide the others (#49 in lci). Compare with findings/xi_tool.py.
"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STEP = r'''    steps:
      - shell: bash
        env:
          M: ${{ toJSON(matrix) }}
        run: |
          printf 'DIFF::%s=%s|%s|%s\n' "${{ github.job }}.${{ strategy.job-index }}" "${{ strategy.job-total }}" "${{ github.job }}" "$(printf '%s' "$M" | sed 's/^ *//' | tr -d '\r\n')"
'''


def fj(text):
    """matrix: ${{ fromJSON('<text>') }} as a YAML single-quoted scalar."""
    e = "${{ fromJSON('" + text.replace("'", "''") + "') }}"
    return "'" + e.replace("'", "''") + "'"


# (matrix flow YAML, extra job YAML lines)
SAFE = []
RISKY = []


def q(x):
    """A YAML double-quoted scalar (a JSON string)."""
    return json.dumps(x, ensure_ascii=False)


def s(m, extra=''):
    SAFE.append((m, extra))


def r(m, extra=''):
    RISKY.append((m, extra))


# ---- A. base axes ----
s('{a: [x, y, z]}')
s('{a: [x, y], b: [1, 2]}')
s('{a: [x, y], b: [1, 2.5], c: [true, false]}')
s('{b: [1, 2], a: [x, y]}')                       # key order in names
s('{a: [x, x, y]}')                               # duplicate values
s('{a: [1, "1", 1.0]}')                           # duplicates across types
s('{a: [true, "true", "TRUE"]}')
s('{a: [{k: 1}, {k: 2}]}')                        # object values
s('{a: [[1, 2], [3]]}')                           # array values
s('{a: [{k: [1, {z: null}]}, {}]}')               # nested / empty object
s('{a: [[], [[]]]}')                              # empty arrays as values
s('{a: [1, "1", true, "true", null, ""]}')
s('{a: [0.1, 1.50, 100, 1e3, 1e21, 123456789012345678]}')
s('{a: ["a, b", "(c)", ")", " sp ", "x y"]}')     # name punctuation
s('{a: ["é", "日本", "😀"]}')
s('{node-version: [18, 20], a.b: [x], "1": [y]}')  # odd key names
s('{a: [x], b: [y], c: [z], d: [w]}')            # 4 single-value keys
s('{a: [3.10, "3.10", 3.1]}')
s('{a: [-1, 0, 2147483648, 9007199254740993]}')
s('{a: [yes, no, on, off, ~]}')                   # YAML 1.1 forms
s('{z: [1], y: [2], x: [3], include: [{w: 4}, {v: 5}]}')
s('{os: [a, b], OsName: [c]}')

# ---- B. include ----
s('{a: [x, y], b: [1, 2], include: [{a: x, b: 1, n: new}]}')          # full match, adds key
s('{a: [x, y], b: [1, 2], include: [{a: x, n: part}]}')                # partial match
s('{a: [x, y], b: [1, 2], include: [{a: x, b: 3}]}')                   # overwrite original -> new leg
s('{a: [x, y], include: [{a: q, n: 1}]}')                               # matches nothing
s('{include: [{a: x, b: 1}, {a: y}, {c: z, a: w}]}')                  # include-only
# GitHub docs example
s('{fruit: [apple, pear], animal: [cat, dog], include: [{color: green}, {color: pink, animal: cat}, '
  '{fruit: apple, shape: circle}, {fruit: banana}, {fruit: banana, animal: cat}]}')
s('{a: [x, y], include: [{a: x, e: 1}, {e: 1, f: 2}]}')                 # later include matches key added earlier
s('{a: [x, y], include: [{a: x, e: 1}, {e: 2, f: 3}]}')                 # later include overwrites added key
s('{a: [x, y], include: [{e: 1}, {a: x, e: 2}]}')                       # overwrite added in one combo
s('{a: [x, y], include: [{a: q, e: 1}, {e: 1, f: 2}]}')                 # later include vs include-added combo
s('{a: [x, y], include: [{a: q}, {a: q, f: 2}]}')                       # 2nd matches 1st new combo only
s('{a: [{k: 1}, {k: 2}], include: [{a: {k: 1}, e: deep}]}')             # object compare
s('{a: [{k: 1, j: 2}], include: [{a: {k: 1}, e: partial}]}')            # object partial
s('{a: [{k: 1, j: 2}], include: [{a: {j: 2, k: 1}, e: reorder}]}')      # object key order
s('{a: [[1, 2], [3]], include: [{a: [1, 2], e: arr}]}')                 # array compare
s('{a: [[1, 2]], include: [{a: [2, 1], e: arrorder}]}')
s('{a: [[1, 2]], include: [{a: [1], e: arrprefix}]}')
s('{a: [x, y], include: [{a: null, e: n}]}')                            # null vs original
s('{a: [x, null], include: [{a: null, e: n}]}')                         # null matches null
s('{a: [x, y], include: [{a: x}, {a: x}]}')                             # no-op duplicates
s('{a: [x, y], include: [{a: q}, {a: q}]}')                             # duplicate new combos
s('{a: [x, y], b: [1], include: [{b: 1, a: q}]}')                       # new combo key order
s('{a: [x, y], b: [1], include: [{n: 1, a: x}]}')                       # added key before original in entry
s('{a: [x, y], include: [{a: x, b: {deep: [1]}}]}')                     # include adds object
s('{a: [1, 2], include: [{a: 1.0, e: f}]}')                             # number forms
s('{a: [x], include: [{a: x, n: 1}, {a: x, n: 2}]}')                    # later overwrites same combo
s('{a: [x, y], b: [1, 2], include: [{a: x, b: 1, c: 1}, {a: x, c: 2}]}')
s('{a: [x, y], include: [{b: 1}, {b: 2, a: y}, {c: 3, b: 1}]}')
s('{a: [x], b: [y], include: [{c: 1}, {a: x, c: 2, b: z}]}')            # partial: b contradicts -> new

# ---- C. exclude ----
s('{a: [x, y], b: [1, 2], exclude: [{a: x}]}')
s('{a: [x, y], b: [1, 2], exclude: [{a: x, b: 1}]}')
s('{a: [x, y], b: [1, 2], exclude: [{a: q}]}')
s('{a: [{k: 1, j: 2}, {k: 2}], exclude: [{a: {k: 1}}]}')               # object partial
s('{a: [{k: 1, j: 2}, {k: 2}], exclude: [{a: {k: 1, j: 2}}]}')         # object full
s('{a: [{k: 1, j: 2}, {k: 2}], exclude: [{a: {j: 2, k: 1}}]}')
s('{a: [[1, 2], [3]], exclude: [{a: [1, 2]}]}')
s('{a: [[1, 2], [3]], exclude: [{a: [1]}]}')
s('{a: [x, y], include: [{a: c}], exclude: [{a: c}]}')                  # exclude before include
s('{a: [x, null], b: [1], exclude: [{a: null}]}')
s('{a: [x, y], b: [1, 2], exclude: [{a: x}, {b: 1}, {a: x, b: 2}]}')
s('{a: [x, y], b: [1, 2], exclude: [{a: x, b: 1}], include: [{a: x, b: 1, e: back}]}')
s('{a: [x, y], b: [1, 2], exclude: [{a: x}], include: [{b: 2, e: e}]}')
s('{a: [{k: {m: 1, n: 2}}], b: [1, 2], exclude: [{a: {k: {m: 1}}, b: 1}]}')  # nested partial

# ---- D. fromJSON ----
s(fj('{"a":[1,2],"include":[{"a":1,"x":"y"}]}'))
s(fj('{"a":["x","y"],"b":[1,2],"exclude":[{"a":"x","b":2}]}'))
s(fj('{"include":[{"b":1,"a":2},{"a":3}]}'))
s(fj('{"b":[1],"a":[2]}'))
s(fj('{"a":[1.0,1.5,1e2],"include":[{"a":1,"e":"one"}]}'))
s(fj('{"a":[{"k":1,"j":2}],"include":[{"a":{"k":1},"e":"p"}]}'))
s(fj('{"a":[{"k":1,"j":2},{"k":2}],"exclude":[{"a":{"k":1}}]}'))
s(fj('{"Include":[{"a":1}],"b":[2]}'))
s(fj('{"a":["x","y"],"include":[{"a":"q","n":1},{"n":1,"f":2}]}'))
s('{a: ' + q("""${{ fromJSON('[1, 2, "three"]') }}""") + '}')
s('{a: [x, y], include: ' + q("""${{ fromJSON('[{"a":"x","e":1}]') }}""") + '}')
s('{a: [x, y], exclude: ' + q("""${{ fromJSON('[{"a":"x"}]') }}""") + '}')
# a value that holds ${{ github.ref }} text is not evaluated again (#583)
s(q("""${{ fromJSON(format('{0}"a":["x"],"include":[{0}"a":"x","n":"${0}{0} github.ref {1}{1}"{1}]{1}', '{', '}')) }}"""))

# ---- E. expressions ----
s('{a: ["${{ github.ref }}", "${{ github.event_name }}", "pre-${{ github.ref_name }}-post"]}')
s('{a: [x, y], include: [{a: x, r: "${{ github.ref }}"}]}')
s('{a: ["${{ github.event_name }}", y], exclude: [{a: "${{ github.event_name }}"}]}')
s('{a: ["${{ 3 }}", "${{ true }}", "${{ null }}", "${{ \'s\' }}"]}')
s('{a: ["${{ fromJSON(\'{\\"k\\":1}\') }}", "${{ fromJSON(\'[1]\') }}"]}')
s('{a: ["${{ 1 }}", 1], include: [{a: 1, e: num}]}')
s('{a: ["x-${{ 3 }}", "${{ 3 }}${{ 4 }}"]}')
s('{a: [x, y], include: [{a: "${{ \'x\' }}", e: exprmatch}]}')

# ---- F. names ----
s('{a: [x, y], b: [1]}', "    name: Build\n")
s('{a: [x, y]}', "    name: B-${{ matrix.a }}\n")
s('{a: [x, y]}', "    name: ${{ 'Lit' }}\n")
s('{a: [x, y]}', "    name: N-${{ github.event_name }}\n")
s('{a: [x, y], include: [{a: x, e: 1}]}', "    name: E-${{ matrix.e }}\n")
s('{a: ["' + 'v' * 120 + '", short]}')
s('{a: [x], b: [' + ', '.join(f'"{c * 30}"' for c in 'pqr') + ']}')

# ---- G. max-parallel / fail-fast ----
s('{a: [x, y, z]}', "    STRAT:max-parallel: 1\n")
s('{a: [x, y, z], include: [{a: w}]}', "    STRAT:max-parallel: 2\n")

# ---- risky: one file each ----
r('{a: []}')                                       # empty vector
r('{a: [x], b: []}')
r(fj('[1,2]'))                                     # array instead of object
r(fj('null'))
r(fj('{}'))
r(fj('{"a":[]}'))
r(fj('{"a":"x"}'))                                 # scalar vector
r(fj('{"a":[1],"A":[2]}'))                         # keys differ in case
r(fj('{"include":[]}'))
r(fj('{"a":[1],"exclude":[{"b":1}]}'))             # exclude unknown key
r(fj('{"a":[1],"include":{"a":1}}'))
r(fj('{"a":[1],"exclude":[{"a":1}]}'))             # exclude all (#79?)
r('{os: [a], OS: [b]}')
r('{a: x}')                                        # scalar vector in YAML
r('{include: []}')
r('{exclude: [{a: 1}]}')
r('{a: [x, y], include: [{A: x, e: case}]}')       # include key case
r('{a: [x, y], exclude: [{A: x}]}')                # exclude key case
r('{a: [x], Include: [{a: y}]}')                   # keyword case in YAML
r('{a: ' + q("""${{ fromJSON('[]') }}""") + '}')
r('{a: "${{ \'[1,2]\' }}"}')                       # string from expression
r('{a: [x], include: ["s"]}')
r('{a: [x], include: [{a: x}, "${{ fromJSON(\'{\\"a\\":\\"y\\"}\') }}"]}')
r('{a: [x], include: [{}]}')                       # #162
r(fj('{"a":[1],"include":[{}]}'))
r(fj('{"a":[1],"include":[1]}'))
r('{a: [x], exclude: [{}]}')
r(fj('{"a":[1],"exclude":[{}]}'))
r('{a: [x, y], include: [{a: x}], exclude: [{a: x}]}')
r('{a: [[]]}')
r('{a: [x], b: ' + q("""${{ fromJSON('{"k":1}') }}""") + '}')
r(fj('{"a":[1,2],"exclude":[{"a":1},{"a":2}],"include":[{"a":3}]}'))   # exclude all + include


def job(cid, m, extra):
    strat = ''
    lines = []
    for ln in extra.splitlines():
        if ln.strip().startswith('STRAT:'):
            strat += '      ' + ln.strip()[6:] + '\n'
        else:
            lines.append(ln)
    head = '\n'.join(lines) + ('\n' if lines else '')
    return (f'  {cid}:\n{head}    strategy:\n      fail-fast: false\n{strat}      matrix: {m}\n'
            f'    runs-on: ubuntu-latest\n{STEP}')


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'xi-fuzz1'
    d = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(d, ignore_errors=True)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd)
    per = 25
    for f in range(0, len(SAFE), per):
        body = ''.join(job(f'c{i:03d}', m, e) for i, (m, e) in enumerate(SAFE[f:f + per], start=f))
        open(os.path.join(wd, f's{f // per:02d}.yml'), 'w', newline='\n', encoding='utf-8').write(
            f'name: s{f // per:02d}\non: push\njobs:\n{body}')
    for i, (m, e) in enumerate(RISKY):
        open(os.path.join(wd, f'r{i:02d}.yml'), 'w', newline='\n', encoding='utf-8').write(
            f'name: r{i:02d}\non: push\njobs:\n{job(f"r{i:02d}", m, e)}')
    open(os.path.join(d, 'README.md'), 'w').write('XI matrix fuzz, generated by findings/xi_gen.py\n')
    print(name, len(SAFE), 'safe cases,', len(RISKY), 'risky files')


if __name__ == '__main__':
    main()
