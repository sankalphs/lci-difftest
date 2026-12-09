"""US: workflow YAML details round 2 (typed fields, if: literal styles, encodings, multi-line
expressions, block scalars into with:, keys/structure). One case per workflow file.

  python findings/us_gen.py <fixture> [case-id-prefix ...]

Files are written as bytes (.gitattributes -text keeps UTF-16/CRLF/BOM bytes).
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HEX = "od -An -tx1 | tr -d ' \\n'"

ACTION = """name: show
description: print inputs as hex
inputs:
  k: {description: key, required: true}
  a: {description: a, required: false, default: ''}
  b: {description: b, required: false, default: ''}
  c: {description: c, required: false, default: ''}
  d: {description: d, required: false, default: ''}
runs:
  using: composite
  steps:
    - shell: bash
      env:
        IA: ${{ inputs.a }}
        IB: ${{ inputs.b }}
        IC: ${{ inputs.c }}
        ID: ${{ inputs.d }}
      run: |
        for v in IA IB IC ID; do printf 'DIFF::%s.%s=%s\\n' "${{ inputs.k }}" "$v" "$(printf %s "${!v}" | od -An -tx1 | tr -d ' \\n')"; done
"""


def envdump(case, names):
    """A bash step that prints the env vars as hex."""
    ns = ' '.join(names)
    return ("      - shell: bash\n"
            "        run: |\n"
            f"          for k in {ns}; do printf 'DIFF::{case}.%s=%s\\n' \"$k\" \"$(printf %s \"${{!k-UNSET}}\" | {HEX})\"; done\n")


def mark(case, key, val='ran'):
    return f"echo 'DIFF::{case}.{key}={val}'"


def wf(case, job='', steps='', top='', jobkeys='', checkout=False):
    t = top + f"name: {case}\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n" + jobkeys
    if job:
        t += job
    t += "    steps:\n"
    if checkout:
        t += "      - uses: actions/checkout@v4\n"
    t += steps
    return t


def cases():
    c = {}

    def add(cid, text):
        c[cid] = text.encode() if isinstance(text, str) else text

    # T: typed number/boolean forms in typed places
    pm = "      - run: " + mark('{c}', 'mp', '${{{{ strategy.max-parallel }}}}') + "\n"
    ff = "      - run: " + mark('{c}', 'ff', '${{{{ strategy.fail-fast }}}}') + "\n"
    ok = "      - run: " + mark('{c}', 'ok') + "\n"
    for cid, v in [('t01', '1_0'), ('t04', '+5'), ('t05', '0o10'), ('t15', '1e1'), ('t18', '10.'), ('t19', '010')]:
        add(cid, wf(cid, jobkeys=f"    timeout-minutes: {v}\n", steps=ok.format(c=cid)))
    add('t02', wf('t02', steps="      - timeout-minutes: 1_0\n        run: " + mark('t02', 'ok') + "\n"))
    add('t14', wf('t14', steps="      - timeout-minutes: 0x10\n        run: " + mark('t14', 'ok') + "\n"))
    add('t13', wf('t13', jobkeys="    cancel-timeout-minutes: 1_0\n", steps=ok.format(c='t13')))
    for cid, v in [('t03', '1_0'), ('t06', '0x2'), ('t07', '+2'), ('t08', '2.0'), ('t16', '0o2'), ('t20', '1e0')]:
        add(cid, wf(cid, jobkeys=f"    strategy:\n      max-parallel: {v}\n      matrix:\n        v: [1]\n",
                    steps=pm.format(c=cid)))
    for cid, v in [('t09', 'TRUE'), ('t10', 'False'), ('t21', '1')]:
        add(cid, wf(cid, jobkeys=f"    strategy:\n      fail-fast: {v}\n      matrix:\n        v: [1]\n",
                    steps=ff.format(c=cid)))
    for cid, v in [('t11', '1'), ('t17', 'TRUE'), ('t22', '0x1'), ('t23', '1.0')]:
        add(cid, wf(cid, steps=f"      - continue-on-error: {v}\n        run: exit 3\n"
                    "      - run: " + mark(cid, 'after') + "\n"))
    add('t12', wf('t12', jobkeys="    continue-on-error: 0\n", steps="      - run: exit 3\n"))

    # I: a lone string literal in if: written in other scalar styles
    after = "      - run: " + mark('{c}', 'ctl') + "\n"

    def ifcase(cid, ifsrc):
        return wf(cid, steps="      - name: s\n" + ifsrc + "        run: " + mark(cid, 'step') + "\n" + after.format(c=cid))
    add('i01', ifcase('i01', "        if: >-\n          ${{ 'false' }}\n"))
    add('i02', ifcase('i02', "        if: |-\n          ${{ 'false' }}\n"))
    add('i03', ifcase('i03', "        if: ${{\n          'false' }}\n"))
    add('i04', ifcase('i04', "        if: \"${{\n          'false' }}\"\n"))
    add('i06', ifcase('i06', "        if: ${{ 'false' }}\n"))
    add('i07', ifcase('i07', "        if: >-\n          ${{ 'x' }}\n"))
    add('i08', ifcase('i08', "        if: |\n          ${{ 'false' }}\n"))
    add('i09', ifcase('i09', "        if: '${{ ''false''\n          }}'\n"))
    add('i10', ifcase('i10', "        if: >-\n          ${{ 'true' }}\n"))
    add('i13', ifcase('i13', "        if: >-\n          ${{ '' }}\n"))
    add('i14', ifcase('i14', "        if: |-\n          ${{ 'success()' }}\n"))
    add('i05', "name: i05\non: push\njobs:\n  t:\n    if: >-\n      ${{ 'false' }}\n    runs-on: ubuntu-latest\n"
        "    steps:\n      - run: " + mark('i05', 'job') + "\n"
        "  u:\n    runs-on: ubuntu-latest\n    steps:\n      - run: " + mark('i05', 'ctl') + "\n")
    for cid, src in [('i11', "${{ 'true' }}"), ('i12', ">-\n          ${{ 'true' }}")]:
        add(cid, wf(cid, steps=f"      - continue-on-error: {src}\n        run: exit 3\n"
                    "      - run: " + mark(cid, 'after') + "\n"))

    # U: file encodings with typed scalars and a lone if: literal
    def ubody(cid, top=''):
        return wf(cid, top=top, job="    env:\n      X_A: 0x10\n      X_B: True\n      X_C: 1.50\n      X_D: &a 1e3\n      X_E: *a\n",
                  steps="      - if: ${{ 'false' }}\n        run: " + mark(cid, 'iflit') + "\n" + envdump(cid, ['X_A', 'X_B', 'X_C', 'X_D', 'X_E']))
    add('u01', b'\xff\xfe' + ubody('u01').encode('utf-16-le'))
    add('u02', b'\xfe\xff' + ubody('u02').encode('utf-16-be'))
    add('u03', b'\xff\xfe\x00\x00' + ubody('u03').encode('utf-32-le'))
    add('u04', ubody('u04').replace('\n', '\r\n').encode())
    add('u05', b'\xef\xbb\xbf' + ("env: {X_A: 0x10, X_B: True}\n" + wf('u05', steps=envdump('u05', ['X_A', 'X_B']))).encode())
    add('u06', b'\xfe\xff' + ubody('u06').replace('\n', '\r\n').encode('utf-16-be'))

    # M: expressions that span lines
    add('m01', wf('m01', steps="      - shell: bash\n        run: |\n          echo \"DIFF::m01.a=${{\n            github.event_name }}\"\n"))
    add('m02', wf('m02', job="    env:\n      X_A: >-\n        ${{ format('{0}-{1}',\n        'a', 'b') }}\n",
                  steps=envdump('m02', ['X_A'])))
    add('m03', wf('m03', job="    env:\n      X_A: |-\n        ${{ format('a\n          b') }}\n",
                  steps=envdump('m03', ['X_A'])))
    add('m04', ifcase('m04', "        if: |\n          github.event_name == 'push' &&\n          false\n"))
    add('m05', ifcase('m05', "        if: |\n          github.event_name == 'push' &&\n          true\n"))
    add('m07', wf('m07', job="    env:\n      X_A: ${{ format('{0}',\n        'a') }}\n", steps=envdump('m07', ['X_A'])))
    add('m08', wf('m08', job="    env:\n      X_A: |+\n        ${{ 'a' }}\n\n\n      X_B: >\n        ${{ 'a' }}\n        ${{ 'b' }}\n\n        c\n",
                  steps=envdump('m08', ['X_A', 'X_B'])))
    add('m09', wf('m09', steps="      - shell: bash\n        run: |\n          echo \"DIFF::m09.a=${{ format('{0}',\n            'x\n            y') }}\" | " + HEX + "; echo\n"))

    # B: block scalars in run:, env:, with:
    add('b01', wf('b01', steps="      - shell: bash\n        run: |+\n          printf 'DIFF::b01.s=%s\\n' \"$(od -An -tx1 \"$0\" | tr -d ' \\n')\"\n\n\n"))
    add('b02', wf('b02', steps="      - shell: bash\n        run: >\n          x=1;\n            echo more;\n          printf 'DIFF::b02.s=%s\\n' \"$(od -An -tx1 \"$0\" | tr -d ' \\n')\"\n"))
    add('b03', wf('b03', steps="      - shell: bash\n        run: |2\n\n           echo lead\n          printf 'DIFF::b03.s=%s\\n' \"$(od -An -tx1 \"$0\" | tr -d ' \\n')\"\n"))
    add('b04', wf('b04', checkout=True, steps="      - uses: ./.github/actions/show\n        with:\n          k: b04\n"
                  "          a: |+\n            x\n\n\n          b: >-\n            y\n              z\n            w\n"
                  "          c: |-\n            \tt\n             s\n          d: |2\n\n             lead\n            line\n"))
    add('b06', wf('b06', job="    env:\n      X_A: |-2\n\n           a\n          b\n      X_B: |2+\n          a\n\n",
                  steps=envdump('b06', ['X_A', 'X_B'])))
    add('b07', wf('b07', job="    env:\n      X_A: >\n        a\n        \tb\n        c\n      X_B: >\n        a\n        b\t\n        c\n",
                  steps=envdump('b07', ['X_A', 'X_B'])))
    add('b08', wf('b08', job="    env:\n      X_A: >\n\n\n        a\n        b\n      X_B: >-\n        a\n\n        b  \n",
                  steps=envdump('b08', ['X_A', 'X_B'])))
    add('b09', wf('b09', checkout=True, steps="      - uses: ./.github/actions/show\n        with:\n          k: b09\n"
                  "          a: \"x\\ty\\u00e9\\\n            z\"\n          b: 'p\n\n            q'\n          c: r\n            s\n\n            t\n"
                  "          d: 0x10\n"))
    add('b10', wf('b10', checkout=True, steps="      - uses: ./.github/actions/show\n        with:\n          k: b10\n"
                  "          a: |+\n            ${{ 'e' }}\n\n          b: >\n            ${{ 'f' }}\n            g\n          c: ${{ format('{0}',\n            'h') }}\n          d: True\n"))

    # K: keys and structure
    add('k01', 'name: k01\n"on": push\njobs:\n  t:\n    "runs-on": ubuntu-latest\n    "env": {"X_A": 0x10, \'X_B\': True}\n    \'steps\':\n'
        '      - "if": ${{ \'false\' }}\n        "run": ' + mark('k01', 'iflit') + '\n' + envdump('k01', ['X_A', 'X_B']))
    add('k02', wf('k02', steps="      [{shell: bash, run: \"echo DIFF::k02.a=1\"},\n       {if: \"${{ 'false' }}\", run: \"echo DIFF::k02.iflit=ran\"},\n"
                  "       {env: {X_A: 0x10}, shell: bash, run: \"echo DIFF::k02.x=$X_A\"}]\n").replace("    steps:\n      [", "    steps:\n      ["))
    add('k03', "# c0\nname: k03 # c1\non: # c2\n  push # c3\njobs: # c4\n  t: # c5\n    runs-on: # c6\n      ubuntu-latest # c7\n"
        "    steps: # c8\n      - # c9\n        run: | # c10\n          echo 'DIFF::k03.a=1 # not a comment'\n        # c11\n      - {run: echo DIFF::k03.b=2, # c12\n         shell: bash} # c13\n# c14\n")
    add('k04', wf('k04', steps="      - ? if\n        : ${{ 'false' }}\n        run: " + mark('k04', 'iflit') + "\n" + after.format(c='k04')))
    big = 'ab' * 50000
    add('k05', wf('k05', steps="      - shell: bash\n        run: |\n          v='" + big + "'; printf 'DIFF::k05.n=%s\\n' \"${#v}\"\n"))
    add('k06', wf('k06', job="    env:\n      X_A: a#b\n      X_B: a :b\n      X_C: http://a:b\n      X_D: -a\n      X_E: ?a\n      X_F: :a\n      X_G: a ,b]\n      X_H: a\t#b\n",
                  steps=envdump('k06', ['X_A', 'X_B', 'X_C', 'X_D', 'X_E', 'X_F', 'X_G', 'X_H'])))
    add('k07', 'name: k07\non: push\njobs:\n  t:\n    "runs-on ": ubuntu-latest\n    steps:\n      - run: ' + mark('k07', 'ok') + '\n')
    add('k08', '---\n' + wf('k08', steps="      - run: " + mark('k08', 'ok') + "\n") + '...\n')
    add('k09', wf('k09', job="    env:\n      ? X_A\n      : 0x10\n      ? |-\n        X_B\n      : True\n", steps=envdump('k09', ['X_A', 'X_B'])))
    add('k10', wf('k10', job="    env: {X_A: 0x10,\n      X_B: True, X_C:\n        1.50}\n", steps=envdump('k10', ['X_A', 'X_B', 'X_C'])))
    return c


def cases2():
    """Round 2 (us-fuzz2)."""
    c = {}

    def add(cid, text):
        c[cid] = text.encode() if isinstance(text, str) else text

    ok = "      - run: " + mark('{c}', 'ok') + "\n"
    for cid, v in [('t24', '0x1p4'), ('t26', '0x_10'), ('t28', '1_0.5'), ('t29', '0b1_0'), ('t30', '0X10')]:
        add(cid, wf(cid, jobkeys=f"    timeout-minutes: {v}\n", steps=ok.format(c=cid)))
    add('t25', wf('t25', steps="      - timeout-minutes: 0x_10\n        run: " + mark('t25', 'ok') + "\n"))
    pm = "      - run: " + mark('{c}', 'mp', '${{{{ strategy.max-parallel }}}}') + "\n"
    for cid, v in [('t27', '0x_2'), ('t31', '2'), ('t32', '1_0')]:
        add(cid, wf(cid, jobkeys=f"    strategy:\n      max-parallel: {v}\n      matrix:\n        v: [1]\n",
                    steps=pm.format(c=cid)))
    for cid, v in [('c01', 'yes'), ('c03', 'TRUE'), ('c04', '1')]:
        add(cid, wf(cid, jobkeys=f"    concurrency:\n      group: us-{cid}-${{{{ github.sha }}}}\n      cancel-in-progress: {v}\n",
                    steps=ok.format(c=cid)))
    flow = ("{name: u07, on: push, jobs: {t: {runs-on: ubuntu-latest, env: {X_A: 0x10, X_B: True},"
            " steps: [{if: \"${{ 'false' }}\", run: \"echo DIFF::u07.iflit=ran\"},"
            " {shell: bash, run: 'echo \"DIFF::u07.x=$X_A,$X_B\"'}]}}}\n")
    add('u07', b'\xef\xbb\xbf' + flow.encode())
    body = wf('u08', job="    env:\n      X_A: 0x10\n", steps=envdump('u08', ['X_A']))
    add('u08', b'\x00\x00\xfe\xff' + body.encode('utf-32-be'))
    j = ("name: u09\non: push\njobs:\n  t:\n    if: ${{ 'false' }}\n    runs-on: ubuntu-latest\n"
         "    steps:\n      - run: " + mark('u09', 'job') + "\n"
         "  u:\n    runs-on: ubuntu-latest\n    steps:\n      - run: " + mark('u09', 'ctl') + "\n")
    add('u09', b'\xff\xfe' + j.encode('utf-16-le'))
    return c


def minimal():
    """Minimal fixtures: name -> {workflow file: bytes}. Matrix of both OS."""
    def mx(name, extra_job='', env='', steps=''):
        return (f"name: {name}\non: push\njobs:\n  t:\n    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n"
                + extra_job + "    runs-on: ${{ matrix.os }}\n" + env + "    steps:\n" + steps)
    typed = ("    env:\n      X_A: 0x10\n      X_B: True\n      X_C: 1.50\n")
    st = ("      - if: ${{{{ 'false' }}}}\n        run: echo 'DIFF::{n}.iflit=ran'\n"
          "      - shell: bash\n        run: echo \"DIFF::{n}.env=$X_A,$X_B,$X_C\"\n")
    m = {}
    m['us-min-utf16b'] = {
        'utf16.yml': b'\xff\xfe' + mx('utf16', env=typed, steps=st.format(n='utf16')).encode('utf-16-le'),
        'utf8.yml': mx('utf8', env=typed, steps=st.format(n='utf8')).encode(),
    }
    m['us-min-underscore'] = {
        'tmo.yml': mx('tmo', extra_job="    timeout-minutes: 1_0\n",
                      steps="      - timeout-minutes: 0x_10\n        run: echo 'DIFF::tmo.ran=yes'\n").encode(),
        'ok.yml': mx('ok', extra_job="    timeout-minutes: 10\n",
                     steps="      - timeout-minutes: 16\n        run: echo 'DIFF::ok.ran=yes'\n").encode(),
    }
    m['us-min-hexfloat'] = {
        'hexf.yml': mx('hexf', extra_job="    timeout-minutes: 0x1p4\n",
                       env="    env:\n      X_A: 0x1p4\n      X_B: 0x10p0\n",
                       steps="      - shell: bash\n        run: echo \"DIFF::hexf.env=$X_A,$X_B\"\n").encode(),
    }
    m['us-min-hexfloat2'] = {
        'hexf.yml': mx('hexf2', env="    env:\n      X_A: 0x1p4\n      X_B: 0x10p0\n      X_C: 0x1.8p1\n",
                       steps="      - shell: bash\n        run: echo \"DIFF::hexf2.env=$X_A,$X_B,$X_C\"\n").encode(),
    }
    m['us-min-utf32b'] = {
        'utf32.yml': b'\xff\xfe\x00\x00' + mx('utf32', env=typed, steps=st.format(n='utf32')).encode('utf-32-le'),
    }
    return m


def write_min():
    for name, files in minimal().items():
        d = os.path.join(ROOT, 'fixtures', name)
        if os.path.isdir(d):
            shutil.rmtree(d)
        wd = os.path.join(d, '.github', 'workflows')
        os.makedirs(wd)
        with open(os.path.join(d, '.gitattributes'), 'wb') as f:
            f.write(b'*.yml -text\n')
        with open(os.path.join(d, 'difftest.json'), 'w') as f:
            json.dump({'lci_args': ['--parallel', '1']}, f)
        for fn, b in files.items():
            with open(os.path.join(wd, fn), 'wb') as f:
                f.write(b)
        print(name, len(files), 'files')


def main():
    if sys.argv[1] == 'min':
        write_min()
        return
    name = sys.argv[1]
    only = sys.argv[2:]
    d = os.path.join(ROOT, 'fixtures', name)
    wd = os.path.join(d, '.github', 'workflows')
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(wd)
    os.makedirs(os.path.join(d, '.github', 'actions', 'show'))
    with open(os.path.join(d, '.github', 'actions', 'show', 'action.yml'), 'wb') as f:
        f.write(ACTION.encode())
    with open(os.path.join(d, '.gitattributes'), 'wb') as f:
        f.write(b'*.yml -text\n')
    with open(os.path.join(d, 'difftest.json'), 'w') as f:
        json.dump({'lci_args': ['--parallel', '1']}, f)
    n = 0
    for cid, b in (cases2() if name.endswith('fuzz2') else cases()).items():
        if only and not any(cid.startswith(p) for p in only):
            continue
        with open(os.path.join(wd, cid + '.yml'), 'wb') as f:
            f.write(b)
        n += 1
    print(n, 'files in', d)


if __name__ == '__main__':
    main()
