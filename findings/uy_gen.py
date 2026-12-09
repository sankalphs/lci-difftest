"""Generate the UY fixtures with many keys: fixtures/uy-io (action inputs, env, job outputs, big expressions)
and fixtures/uy-jobout (GitHub measurement of the 1 MiB job-output bound).

Big values are made at run time; the files hold only the generators.
"""
import json
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fixtures')


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


NODE_MAIN = r"""const fs = require('fs'), crypto = require('crypto');
const tag = process.env.INPUT_TAG || 'x';
const v = process.env.INPUT_V || '';
const h = crypto.createHash('sha256').update(v).digest('hex').slice(0, 16);
let k = 0;
for (const n of Object.keys(process.env)) if (/^INPUT_K\d+$/.test(n)) k++;
console.log(`DIFF::${tag}_in=${v.length} ${h} k=${k} z=${v.endsWith('Z')}`);
const sn = parseInt(process.env.INPUT_STATE || '0', 10);
if (sn) fs.appendFileSync(process.env.GITHUB_STATE, `big=${'s'.repeat(sn - 1)}Z\n`);
const on = parseInt(process.env.INPUT_OUT || '0', 10);
if (on) fs.appendFileSync(process.env.GITHUB_OUTPUT, `o=${'o'.repeat(on - 1)}Z\n`);
"""

NODE_POST = r"""const tag = process.env.INPUT_TAG || 'x';
const s = process.env.STATE_big || '';
console.log(`DIFF::${tag}_post=${s.length} z=${s.endsWith('Z')}`);
"""

PYHASH = r"""import hashlib, sys
for name in sys.argv[1:]:
    b = open(name, 'rb').read()
    cr = b.count(b'\r')
    b = b.replace(b'\r\n', b'\n').rstrip(b'\n')
    parts = [hashlib.sha256(b[i * len(b) // 8:(i + 1) * len(b) // 8]).hexdigest()[:6] for i in range(8)]
    print('DIFF::%s=%d %s cr=%s parts=%s' % (name.split('/')[-1].split('\\')[-1], len(b),
          hashlib.sha256(b).hexdigest()[:16], 'yes' if cr else 'no', '.'.join(parts)))
"""

PYGEN = r"""import json, os, random
r = random.Random(7)
vals = [1, -2, 1.5, 0.25, -3.75, 123456789, 9007199254740991, 1e5, 2.5e-3, True, False, None,
        'plain', 'quo"te', 'back\\slash', 'nl\nline', 'tab\tx', 'ctl\u0001x', 'café', '中文',
        '\U0001F600', '<tag>&amp;', "it's", '', ' lead', 'trail ', '{{ x }}', '${{ y }}']
def item(d):
    if d > 3 or r.random() < 0.6:
        return r.choice(vals)
    if r.random() < 0.5:
        return [item(d + 1) for _ in range(r.randint(0, 4))]
    return {'k%d_%s' % (i, r.choice(['a', 'B', 'c_d', 'é'])): item(d + 1) for i in range(r.randint(0, 4))}
obj = {'items': [item(0) for _ in range(9000)], 'n': 9000}
j = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
arr = json.dumps(['e%05d-%s' % (i, r.choice(['x', 'yy', 'café', '中'])) for i in range(40000)], ensure_ascii=False)
with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
    f.write('j<<UYEOF\n%s\nUYEOF\n' % j)
    f.write('a<<UYEOF\n%s\nUYEOF\n' % arr)
print('DIFF::gen=%d %d' % (len(j), len(arr)))
"""


def gen_io():
    base = os.path.join(ROOT, 'uy-io')
    inputs = {'tag': {'description': 't'}, 'v': {'description': 'v', 'default': ''},
              'state': {'description': 's', 'default': '0'}, 'out': {'description': 'o', 'default': '0'}}
    for i in range(1000):
        inputs['k%d' % i] = {'description': 'k', 'default': ''}
    act = {'name': 'node-big', 'description': 'big inputs', 'inputs': inputs,
           'outputs': {'o': {'description': 'o'}},
           'runs': {'using': 'node24', 'main': 'main.js', 'post': 'post.js'}}
    write(os.path.join(base, '.github/actions/node-big/action.yml'), json.dumps(act, indent=1) + '\n')
    write(os.path.join(base, '.github/actions/node-big/main.js'), NODE_MAIN)
    write(os.path.join(base, '.github/actions/node-big/post.js'), NODE_POST)
    write(os.path.join(base, '.github/actions/comp-big/action.yml'), """name: comp-big
description: big composite input
inputs:
  tag: {description: t}
  v: {description: v}
runs:
  using: composite
  steps:
    - shell: python
      run: |
        import hashlib
        v = '''${{ inputs.v }}'''
        print('DIFF::${{ inputs.tag }}_script=%d %s' % (len(v), hashlib.sha256(v.encode()).hexdigest()[:16]))
    - shell: python
      continue-on-error: true
      env:
        V: ${{ inputs.v }}
      run: |
        import os
        print('DIFF::${{ inputs.tag }}_env=%d' % len(os.environ['V']))
""")
    write(os.path.join(base, 'uy_hash.py'), PYHASH)
    write(os.path.join(base, 'uy_big.py'), PYGEN)
    write(os.path.join(base, 'difftest.json'), json.dumps({'lci_args': ['--parallel', '1']}) + '\n')
    gen_step = """      - id: g
        shell: python
        run: |
          import os
          with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
              for n in (40000, 100000, 140000):
                  f.write('v%dk=%sZ\\n' % (n // 1000, 'a' * (n - 1)))
"""
    ks = ''.join('          k%d: x%d\n' % (i, i) for i in range(1000))
    node = f"""name: node
on: push
jobs:
  node:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
{gen_step}      - id: a40
        uses: ./.github/actions/node-big
        with:
          tag: a40
          v: ${{{{ steps.g.outputs.v40k }}}}
          state: '100'
          out: '200000'
{ks}      - id: a100
        continue-on-error: true
        uses: ./.github/actions/node-big
        with:
          tag: a100
          v: ${{{{ steps.g.outputs.v100k }}}}
      - id: a140
        continue-on-error: true
        uses: ./.github/actions/node-big
        with:
          tag: a140
          v: ${{{{ steps.g.outputs.v140k }}}}
      - name: read output
        shell: python
        run: |
          v = '''${{{{ steps.a40.outputs.o }}}}'''
          print('DIFF::a40_out=%d %s' % (len(v), v.endswith('Z')))
      - name: outcomes
        if: always()
        shell: bash
        run: echo "DIFF::node_outcomes=${{{{ steps.a40.outcome }}}},${{{{ steps.a100.outcome }}}},${{{{ steps.a140.outcome }}}}"
      - uses: ./.github/actions/comp-big
        continue-on-error: true
        with:
          tag: c140
          v: ${{{{ steps.g.outputs.v140k }}}}
  state:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - id: s
        uses: ./.github/actions/node-big
        with:
          tag: st140
          state: '140000'
      - run: echo "DIFF::state_main=done"
        shell: bash
  envbig:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    timeout-minutes: 5
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - shell: python
        run: |
          import os
          with open(os.environ['GITHUB_ENV'], 'a') as f:
              f.write('BIG=%sZ\\n' % ('b' * 139999))
      - id: s2
        continue-on-error: true
        run: echo "DIFF::s2=${{#BIG}}"
      - id: s3
        continue-on-error: true
        uses: ./.github/actions/node-big
        with:
          tag: e3
      - id: s4
        if: always()
        continue-on-error: true
        env:
          BIG: small
        run: |
          echo "DIFF::s4=${{#BIG}}"
          echo "BIG=reset" >> "$GITHUB_ENV"
      - id: s5
        if: always()
        run: echo "DIFF::s5=${{#BIG}} ${{{{ steps.s2.outcome }}}},${{{{ steps.s3.outcome }}}},${{{{ steps.s4.outcome }}}}"
  expr:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    timeout-minutes: 5
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - id: g
        shell: bash
        run: python uy_big.py
      - run: |
          cat > "$RUNNER_TEMP/tojson.txt" <<'UYEOF'
          ${{{{ toJSON(fromJSON(steps.g.outputs.j)) }}}}
          UYEOF
          cat > "$RUNNER_TEMP/join.txt" <<'UYEOF'
          ${{{{ join(fromJSON(steps.g.outputs.a), ',') }}}}
          UYEOF
          cat > "$RUNNER_TEMP/items.txt" <<'UYEOF'
          ${{{{ toJSON(fromJSON(steps.g.outputs.j).items.*) }}}}
          UYEOF
          python uy_hash.py "$RUNNER_TEMP/tojson.txt" "$RUNNER_TEMP/join.txt" "$RUNNER_TEMP/items.txt"
"""
    write(os.path.join(base, '.github/workflows/node.yml'), node)
    outs = ''.join('      o%d: ${{ steps.s.outputs.o%d }}\n' % (i, i) for i in range(1200))
    jobs = f"""name: jobs
on: push
jobs:
  p:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    outputs:
      v: ${{{{ steps.s.outputs.v }}}}
{outs}    steps:
      - id: s
        shell: python
        run: |
          import os
          with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
              f.write('v=A%sZ\\n' % ('x' * 299998))
              for i in range(1200):
                  f.write('o%d=val%d\\n' % (i, i))
  q:
    needs: p
    runs-on: ubuntu-latest
    timeout-minutes: 5
    outputs:
      v: ${{{{ needs.p.outputs.v }}}}
    steps:
      - run: echo "DIFF::q_ran=yes"
  r:
    needs: [p, q]
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - shell: python
        run: |
          import hashlib, json
          v = '''${{{{ needs.q.outputs.v }}}}'''
          print('DIFF::r_v=%d %s' % (len(v), hashlib.sha256(v.encode()).hexdigest()[:16]))
          j = json.loads(r'''${{{{ toJSON(needs.p.outputs) }}}}''')
          print('DIFF::r_keys=%d o1199=%s' % (len(j), j.get('o1199')))
  call:
    uses: ./.github/workflows/callee.yml
  rc:
    needs: call
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - shell: python
        run: |
          v = '''${{{{ needs.call.outputs.v }}}}'''
          print('DIFF::rc_v=%d %s' % (len(v), v.endswith('Z')))
"""
    write(os.path.join(base, '.github/workflows/jobs.yml'), jobs)
    write(os.path.join(base, '.github/workflows/callee.yml'), """name: callee
on:
  workflow_call:
    outputs:
      v:
        value: ${{ jobs.w.outputs.v }}
jobs:
  w:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    outputs:
      v: ${{ steps.s.outputs.v }}
    steps:
      - id: s
        shell: python
        run: |
          import os
          with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
              f.write('v=C%sZ\\n' % ('c' * 299998))
""")


def gen_jobout():
    base = os.path.join(ROOT, 'uy-jobout')
    cases = [  # job, output name, char, count
        ('b287', 'v', 'a', 524287), ('b288', 'v', 'a', 524288), ('b289', 'v', 'a', 524289),
        ('nc', 'v', 'a', 524000), ('nm', 'v' + 'n' * 999, 'a', 524000),
        ('cjk400', 'v', '\\u4e2d', 400000), ('cjk530', 'v', '\\u4e2d', 530000),
    ]
    jobs = []
    for job, name, ch, n in cases:
        jobs.append(f"""  {job}:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    outputs:
      {name}: ${{{{ steps.s.outputs.v }}}}
    steps:
      - id: s
        shell: python
        run: |
          import os
          with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
              f.write('v=' + '{ch}' * {n} + '\\n')
""")
    needs = [c[0] for c in cases]
    checks = ' '.join(f"{c[0]}=${{{{ needs.{c[0]}.result }}}}/${{{{ needs.{c[0]}.outputs.{c[1]} != '' }}}}" for c in cases)
    jobs.append(f"""  c:
    needs: [{', '.join(needs)}]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: |
          for kv in {checks}; do echo "DIFF::$kv"; done
""")
    write(os.path.join(base, '.github/workflows/jobout.yml'), 'name: jobout\non: push\njobs:\n' + ''.join(jobs))
    write(os.path.join(base, 'difftest.json'), json.dumps({'lci_args': ['--parallel', '1']}) + '\n')


if __name__ == '__main__':
    gen_io()
    gen_jobout()


def gen_jobout2(name='uy-jobout2', cases=None):
    base = os.path.join(ROOT, name)
    cases = cases or [('a279', 'a', 524279), ('a280', 'a', 524280), ('a281', 'a', 524281),
             ('cjk87380', '\\u4e2d', 87380), ('cjk87381', '\\u4e2d', 87381), ('cjk174760', '\\u4e2d', 174760),
             ('lt100k', '<', 100000), ('quot300k', '\\"', 300000), ('eacute100k', '\\u00e9', 100000)]
    jobs = []
    for job, ch, n in cases:
        jobs.append(f"""  {job}:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    outputs:
      {oname(job)}: ${{{{ steps.s.outputs.v }}}}
    steps:
      - id: s
        shell: python
        run: |
          import os
          with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
              f.write('v=' + '{ch}' * {n} + '\\n')
""")
    checks = ' '.join(f"{c[0]}=${{{{ needs.{c[0]}.result }}}}/${{{{ needs.{c[0]}.outputs.{oname(c[0])} != '' }}}}" for c in cases)
    jobs.append(f"""  c:
    needs: [{', '.join(c[0] for c in cases)}]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: |
          for kv in {checks}; do echo "DIFF::$kv"; done
""")
    write(os.path.join(base, '.github/workflows/jobout2.yml'), 'name: jobout2\non: push\njobs:\n' + ''.join(jobs))
    write(os.path.join(base, 'difftest.json'), json.dumps({'lci_args': ['--parallel', '1']}) + '\n')


def oname(job):
    m = re.match(r'name(\d+)_', job)
    return 'v' + 'w' * (int(m.group(1)) - 1) if m else 'v'


gen_jobout2('uy-jobout3', [('a524150', 'a', 524150), ('a524250', 'a', 524250), ('cjk174600', '\\u4e2d', 174600),
                           ('ea262000', '\\u00e9', 262000), ('ea263000', '\\u00e9', 263000),
                           ('name100_a524000', 'a', 524000), ('name250_a524000', 'a', 524000)])
