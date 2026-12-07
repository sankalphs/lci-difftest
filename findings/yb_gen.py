"""YB: reusable-workflow fuzz fixtures (one case per file; '_' files are callees).

  python findings/yb_gen.py      writes fixtures/yb-fuzz1 (run-time cases) and fixtures/yb-bad1 (load cases)

Run with findings/yb_tool.py (copy of xk_tool that keeps only the referenced callees).
"""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pr(pairs, name='p', tag='$T', ind=6, extra_env=None):
    """A bash step that prints DIFF::<tag>.<key>=<value> for (key, expr) pairs."""
    sp = ' ' * ind
    lines = [f'{sp}- name: {name}', f'{sp}  shell: bash', f'{sp}  env:']
    for k, v in (extra_env or {}).items():
        lines.append(f'{sp}    {k}: {v}')
    for i, (k, e) in enumerate(pairs):
        lines.append(f"{sp}    V{i}: ${{{{ {e} }}}}")
    lines.append(f'{sp}  run: |')
    for i, (k, e) in enumerate(pairs):
        lines.append(f'{sp}    echo "DIFF::{tag}.{k}=$(printf \'%s\' "$V{i}" | tr -d \'\\n\')"')
    return '\n'.join(lines) + '\n'


def job(jid, steps, extra='', ind=2):
    sp = ' ' * ind
    out = f'{sp}{jid}:\n{sp}  runs-on: ubuntu-latest\n'
    if extra:
        out += ''.join(f'{sp}  {l}\n' for l in extra.strip('\n').split('\n'))
    out += f'{sp}  steps:\n' + steps
    return out


def tagged(pairs, name='p'):
    return pr(pairs, name, tag='$T', extra_env={'T': '${{ inputs.tag }}'})


def lit(tag, pairs, name='p'):
    return pr(pairs, name, tag=tag)


OK_STEP = "      - run: echo ok\n        shell: bash\n"
FAIL_STEP = "      - run: exit 3\n        shell: bash\n"

# --------------------------------------------------------------------------- run-time cases
F = {}

# c01: types and defaults, nothing passed but tag
F['_in1.yml'] = """on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
      s: {type: string}
      n: {type: number}
      b: {type: boolean}
      sd: {type: string, default: dflt}
      nd: {type: number, default: 42}
      nf: {type: number, default: 1.50}
      bd: {type: boolean, default: true}
      MixedCase: {type: string, default: mc}
jobs:
""" + job('show', tagged([
    ('s', 'toJSON(inputs.s)'), ('n', 'toJSON(inputs.n)'), ('b', 'toJSON(inputs.b)'),
    ('sd', 'toJSON(inputs.sd)'), ('nd', 'toJSON(inputs.nd)'), ('nf', 'toJSON(inputs.nf)'),
    ('bd', 'toJSON(inputs.bd)'), ('mc1', 'inputs.mixedcase'), ('mc2', "inputs['MIXEDCASE']"),
    ('seq', "inputs.s == ''"), ('neq', 'inputs.n == 0'), ('beq', 'inputs.b == false'),
    ('all', 'toJSON(inputs)'), ('evin', 'toJSON(github.event.inputs)'),
    ('fmt', "format('{0}|{1}|{2}', inputs.nf, inputs.bd, inputs.n)"),
]))
F['c01.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_in1.yml
    with:
      tag: c01
"""

# c02: YAML 1.1-looking defaults and passed values for string inputs
F['_in2.yml'] = """on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
      dy: {type: string, default: yes}
      doff: {type: string, default: off}
      dhex: {type: string, default: 0x10}
      dflt: {type: string, default: 1.0}
      dexp: {type: string, default: 1e3}
      doct: {type: string, default: 010}
      dtrue: {type: string, default: True}
      dnull: {type: string, default: null}
      dtil: {type: string, default: ~}
      ny: {type: number, default: 0x10}
      nexp: {type: number, default: 1e3}
      noct: {type: number, default: 0o17}
      by: {type: boolean, default: false}
      py: {type: string}
      phex: {type: string}
      pflt: {type: string}
      pnum: {type: number}
      pnum2: {type: number}
      pbool: {type: boolean}
jobs:
""" + job('show', tagged([(k, f'toJSON(inputs.{k})') for k in
                          ['dy', 'doff', 'dhex', 'dflt', 'dexp', 'doct', 'dtrue', 'dnull', 'dtil', 'ny', 'nexp',
                           'noct', 'by', 'py', 'phex', 'pflt', 'pnum', 'pnum2', 'pbool']]))
F['c02.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_in2.yml
    with:
      tag: c02
      py: yes
      phex: 0x1F
      pflt: 2.50
      pnum: 0x1F
      pnum2: 2.50
      pbool: true
"""

# c03: expression defaults (github context)
F['_in3.yml'] = """on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
      ev: {type: string, default: "${{ github.event_name }}"}
      rt: {type: string, default: "r-${{ github.ref_type }}-${{ github.job }}"}
jobs:
""" + job('show', tagged([('ev', 'inputs.ev'), ('rt', 'inputs.rt')]))
F['c03.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_in3.yml
    with:
      tag: c03
"""

# c04: typed expression default
F['_in4.yml'] = """on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
      n: {type: number, default: "${{ 3 }}"}
      b: {type: boolean, default: "${{ github.event_name == 'push' }}"}
jobs:
""" + job('show', tagged([('n', 'toJSON(inputs.n)'), ('b', 'toJSON(inputs.b)')]))
F['c04.yml'] = F['c03.yml'].replace('_in3', '_in4').replace('c03', 'c04')

# c05: default that reads another input
F['_in5.yml'] = """on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
      a: {type: string, default: aa}
      dep: {type: string, default: "${{ inputs.a }}-x"}
jobs:
""" + job('show', tagged([('dep', 'inputs.dep')]))
F['c05.yml'] = F['c03.yml'].replace('_in3', '_in5').replace('c03', 'c05')

# c06-c09: required with a default, not passed
for cid, decl in [('c06', '{type: string, required: true, default: rd}'),
                  ('c07', "{type: string, required: true, default: ''}"),
                  ('c08', '{type: boolean, required: true, default: false}'),
                  ('c09', '{type: number, required: true, default: 0}')]:
    F[f'_r{cid}.yml'] = f"""on:
  workflow_call:
    inputs:
      tag: {{type: string, required: true}}
      r: {decl}
jobs:
""" + job('show', tagged([('r', 'toJSON(inputs.r)')]))
    F[f'{cid}.yml'] = f"""on: push
jobs:
  call:
    uses: ./.github/workflows/_r{cid}.yml
    with:
      tag: {cid}
"""

# c10: with: key in another case
F['_in10.yml'] = """on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
      myin: {type: string, default: d}
      num: {type: number, default: 1}
jobs:
""" + job('show', tagged([('myin', 'inputs.myin'), ('MYIN', 'inputs.MYIN'), ('num', 'toJSON(inputs.num)')]))
F['c10.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_in10.yml
    with:
      tag: c10
      MyIn: v
      NUM: 5
"""
# c11: two with: keys that differ in case
F['c11.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_in10.yml
    with:
      tag: c11
      myin: lower
      MYIN: upper
"""

# c12: workflow outputs: rewrite forms
F['_out12.yml'] = """on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
    outputs:
      o1: {value: "${{ jobs.a.outputs.x }}"}
      o2: {value: "${{ jobs['a'].outputs.x }}"}
      o3: {value: "${{ jobs.a.result }}"}
      o4: {value: lit-value}
      o5: {value: "${{ inputs.tag }}-${{ github.event_name }}"}
      o6: {value: "${{ jobs.b.result }}"}
      o7: {value: "${{ toJSON(jobs.a.outputs) }}"}
      o8: {value: "${{ toJSON(jobs.*.result) }}"}
      o9: {value: "${{ JOBS.A.OUTPUTS.X }}"}
      o10: {value: "${{ format('jobs.a.outputs.x={0}', jobs.a.outputs.x) }}"}
      o11: {value: "${{ jobs.c.outputs.z }}"}
      o12: {value: "g-${{ github.job }}"}
      o13: {value: "${{ jobs.a.outputs.x == 'ax' }}"}
      o14: {value: "${{ toJSON(jobs.a) }}"}
      o15: {value: "${{ jobs.a.outputs.X }}"}
      Upper: {value: up}
      o16: {value: "${{ toJSON(jobs.*.outputs.x) }}"}
      o17: {value: "pre ${{ jobs.a.outputs.x }} mid ${{ jobs.c.outputs.z }} post"}
jobs:
  a:
    runs-on: ubuntu-latest
    outputs:
      x: ax
      y: ay
    steps:
""" + OK_STEP + """  b:
    if: false
    runs-on: ubuntu-latest
    outputs:
      x: bx
    steps:
""" + OK_STEP + """  c:
    needs: a
    runs-on: ubuntu-latest
    outputs:
      z: z-${{ needs.a.outputs.y }}
    steps:
""" + OK_STEP
F['c12.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_out12.yml
    with:
      tag: c12
  use:
    needs: call
    runs-on: ubuntu-latest
    steps:
""" + lit('c12', [(f'o{i}', f'needs.call.outputs.o{i}') for i in range(1, 18)] +
              [('up1', 'needs.call.outputs.upper'), ('up2', 'needs.call.outputs.Upper'),
               ('idx', "needs.call.outputs['o1']"), ('res', 'needs.call.result'),
               ('keys', 'toJSON(needs.call.outputs)')])

# c13/c14: nested outputs, inputs, env, contexts (depth 2 and 4)
def chain(cid, depth):
    files = {}
    for lvl in range(1, depth + 1):
        name = f'_{cid}d{lvl}.yml'
        outs = f'      lo: {{value: "${{{{ jobs.inner.outputs.lo }}}}-L{lvl}"}}\n'
        head = f"""on:
  workflow_call:
    inputs:
      tag: {{type: string, required: true}}
      v: {{type: string, default: none}}
    outputs:
{outs}env:
  E{lvl}: e{lvl}
  WIN: w${{{{ inputs.v }}}}
"""
        if lvl < depth:
            body = f"""jobs:
  pre:
    runs-on: ubuntu-latest
    steps:
""" + tagged([(f'L{lvl}.env', "format('{0}|{1}|{2}|{3}|{4}', env.E1, env.E2, env.E3, env.E4, env.WIN)"),
              (f'L{lvl}.v', 'inputs.v'), (f'L{lvl}.job', 'github.job')]) + f"""  inner:
    needs: pre
    uses: ./.github/workflows/_{cid}d{lvl + 1}.yml
    with:
      tag: {cid}
      v: v{lvl + 1}
"""
        else:
            body = """jobs:
  inner:
    runs-on: ubuntu-latest
    outputs:
      lo: leaf
    steps:
""" + tagged([(f'L{lvl}.env', "format('{0}|{1}|{2}|{3}|{4}', env.E1, env.E2, env.E3, env.E4, env.WIN)"),
              (f'L{lvl}.v', 'inputs.v'), (f'L{lvl}.job', 'github.job'), (f'L{lvl}.wf', 'github.workflow'),
              (f'L{lvl}.wref', 'github.workflow_ref'), (f'L{lvl}.ev', 'github.event_name'),
              (f'L{lvl}.envjob', 'env.GITHUB_JOB')])
        files[name] = head + body
    files[f'{cid}.yml'] = f"""on: push
env:
  E0: top
jobs:
  call:
    uses: ./.github/workflows/_{cid}d1.yml
    with:
      tag: {cid}
      v: v1
  use:
    needs: call
    runs-on: ubuntu-latest
    steps:
""" + lit(cid, [('out', 'needs.call.outputs.lo'), ('res', 'needs.call.result')])
    return files


F.update(chain('c13', 2))
F.update(chain('c14', 4))

# c15: every called job skipped
F['_skip15.yml'] = """on:
  workflow_call:
    outputs:
      o: {value: "${{ jobs.a.outputs.x }}"}
jobs:
  a:
    if: false
    runs-on: ubuntu-latest
    outputs:
      x: ax
    steps:
""" + OK_STEP + """  b:
    if: ${{ github.event_name == 'nope' }}
    runs-on: ubuntu-latest
    steps:
""" + OK_STEP
F['c15.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_skip15.yml
  plain:
    needs: call
    runs-on: ubuntu-latest
    steps:
""" + lit('c15', [('plain.res', 'needs.call.result')], 'p1') + """  alw:
    needs: call
    if: always()
    runs-on: ubuntu-latest
    steps:
""" + lit('c15', [('alw.res', 'needs.call.result'), ('alw.o', "needs.call.outputs.o || 'EMPTY'")], 'p2') + """  succ:
    needs: call
    if: success()
    runs-on: ubuntu-latest
    steps:
""" + lit('c15', [('succ.res', 'needs.call.result')], 'p3')

# c16: mixed: success, skipped, failure with continue-on-error
F['_mix16.yml'] = """on:
  workflow_call:
    outputs:
      oa: {value: "${{ jobs.a.outputs.x }}"}
      oc: {value: "${{ jobs.c.outputs.x }}"}
jobs:
  a:
    runs-on: ubuntu-latest
    outputs:
      x: ax
    steps:
""" + OK_STEP + """  b:
    if: false
    runs-on: ubuntu-latest
    steps:
""" + OK_STEP + """  c:
    runs-on: ubuntu-latest
    continue-on-error: true
    outputs:
      x: ${{ steps.s.outputs.v }}
    steps:
      - id: s
        shell: bash
        run: echo "v=cv" >> "$GITHUB_OUTPUT"
""" + FAIL_STEP + """  d:
    needs: [b]
    runs-on: ubuntu-latest
    steps:
""" + OK_STEP
F['c16.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_mix16.yml
  plain:
    needs: call
    runs-on: ubuntu-latest
    steps:
""" + lit('c16', [('res', 'needs.call.result'), ('oa', 'needs.call.outputs.oa'), ('oc', 'needs.call.outputs.oc')])

# c17/c18: caller matrix with a failing leg
F['_leg.yml'] = """on:
  workflow_call:
    inputs:
      v: {type: string, required: true}
    outputs:
      o: {value: "${{ jobs.one.outputs.x }}"}
jobs:
  one:
    runs-on: ubuntu-latest
    outputs:
      x: x-${{ inputs.v }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::leg.${{ inputs.v }}=ran"
          if [ "${{ inputs.v }}" = b ]; then exit 4; fi
"""
F['c17.yml'] = """on: push
jobs:
  mx:
    strategy:
      fail-fast: false
      matrix:
        v: [a, b, c]
    uses: ./.github/workflows/_leg.yml
    with:
      v: ${{ matrix.v }}
  plain:
    needs: mx
    runs-on: ubuntu-latest
    steps:
""" + OK_STEP + """  alw:
    needs: mx
    if: always()
    runs-on: ubuntu-latest
    steps:
""" + lit('c17', [('res', 'needs.mx.result')]) + """  fail:
    needs: mx
    if: failure()
    runs-on: ubuntu-latest
    steps:
""" + OK_STEP
F['c18.yml'] = """on: push
jobs:
  mx:
    strategy:
      fail-fast: true
      max-parallel: 1
      matrix:
        v: [b, a, c]
    uses: ./.github/workflows/_leg.yml
    with:
      v: ${{ matrix.v }}
  alw:
    needs: mx
    if: always()
    runs-on: ubuntu-latest
    steps:
""" + lit('c18', [('res', 'needs.mx.result')])
F['c18b.yml'] = """on: push
jobs:
  mx:
    strategy:
      max-parallel: 1
      matrix:
        v: [a, c, d]
    uses: ./.github/workflows/_leg.yml
    with:
      v: ${{ matrix.v }}
  use:
    needs: mx
    runs-on: ubuntu-latest
    steps:
""" + lit('c18b', [('res', 'needs.mx.result'), ('o', 'needs.mx.outputs.o')])

# c19: same callee twice, needs between calls, with: from needs
F['_tw.yml'] = """on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
      s: {type: string, default: none}
    outputs:
      o: {value: "${{ jobs.j.outputs.x }}"}
jobs:
  j:
    runs-on: ubuntu-latest
    outputs:
      x: ${{ inputs.tag }}-${{ inputs.s }}
    steps:
""" + tagged([('s', 'inputs.s'), ('job', 'github.job')])
F['c19.yml'] = """on: push
jobs:
  call1:
    uses: ./.github/workflows/_tw.yml
    with:
      tag: t1
      s: one
  call2:
    needs: call1
    uses: ./.github/workflows/_tw.yml
    with:
      tag: t2
      s: ${{ needs.call1.outputs.o }}
  use:
    needs: [call1, call2]
    runs-on: ubuntu-latest
    steps:
""" + lit('c19', [('o1', 'needs.call1.outputs.o'), ('o2', 'needs.call2.outputs.o'),
                  ('needs', 'toJSON(needs)')])

# c20: if: on calling jobs, status functions inside the callee under always()
F['_st20.yml'] = """on:
  workflow_call:
jobs:
  s1:
    if: success()
    runs-on: ubuntu-latest
    steps:
""" + OK_STEP + """  s2:
    if: failure()
    runs-on: ubuntu-latest
    steps:
""" + OK_STEP + """  s3:
    runs-on: ubuntu-latest
    steps:
""" + OK_STEP + """  s4:
    needs: s1
    if: always()
    runs-on: ubuntu-latest
    steps:
""" + lit('c20', [('s4.needs', 'toJSON(needs)')]) + """  s5:
    needs: s2
    runs-on: ubuntu-latest
    steps:
""" + OK_STEP + """  s6:
    needs: s2
    if: ${{ !cancelled() }}
    runs-on: ubuntu-latest
    steps:
""" + OK_STEP
F['c20.yml'] = """on: push
jobs:
  pre:
    runs-on: ubuntu-latest
    outputs:
      go: 'yes'
    steps:
""" + FAIL_STEP + """  call:
    needs: pre
    if: always()
    uses: ./.github/workflows/_st20.yml
  skipcall:
    needs: pre
    if: needs.pre.outputs.go == 'no'
    uses: ./.github/workflows/_st20.yml
  after:
    needs: [skipcall]
    if: always()
    runs-on: ubuntu-latest
    steps:
""" + lit('c20', [('after.res', 'needs.skipcall.result')])

# c21: contexts inside the callee; caller env/defaults must not pass
F['_ctx21.yml'] = """on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
env:
  CW: w-${{ inputs.tag }}
  CJ: j-${{ github.job }}
jobs:
  ctx:
    name: n-${{ inputs.tag }}
    runs-on: ubuntu-latest
    steps:
""" + tagged([('wf', 'github.workflow'), ('wref', 'github.workflow_ref'), ('job', 'github.job'),
              ('ev', 'github.event_name'), ('ce', "env.CE || 'unset'"), ('cw', 'env.CW'), ('cj', 'env.CJ'),
              ('evinputs', 'toJSON(github.event.inputs)'), ('jobstatus', 'job.status')]) + """      - run: |
          echo "DIFF::c21.bashv=${BASH_VERSION:+yes}"
          echo "DIFF::c21.ghwf=$GITHUB_WORKFLOW"
          echo "DIFF::c21.ghjob=$GITHUB_JOB"
          echo "DIFF::c21.ghwref=$GITHUB_WORKFLOW_REF"
          echo "DIFF::c21.ceenv=${CE:-unset}"
"""
F['c21.yml'] = """name: Caller Twenty One
on: push
env:
  CE: caller-env
defaults:
  run:
    shell: sh
jobs:
  call:
    uses: ./.github/workflows/_ctx21.yml
    with:
      tag: c21
"""

# c22-c24: secrets through nested calls (repo secrets YB_S1, YB_S2; lci: .lci.yml secret_file)
def leaf_sec(tag):
    return """on:
  workflow_call:
    secrets:
      tok:
        required: false
jobs:
  leaf:
    runs-on: ubuntu-latest
    steps:
""" + pr([('s1', "secrets.YB_S1 != ''"), ('s2', "secrets.YB_S2 != ''"), ('tok', "secrets.tok != ''"),
          ('toklen', 'secrets.tok')], tag='$T', extra_env={'T': tag}).replace(
        'echo "DIFF::$T.toklen=$(printf \'%s\' "$V3" | tr -d \'\\n\')"', 'echo "DIFF::$T.toklen=${#V3}"')


F['_s22leaf.yml'] = leaf_sec('c22')
F['_s22mid.yml'] = """on:
  workflow_call:
jobs:
  mid:
    uses: ./.github/workflows/_s22leaf.yml
    secrets: inherit
"""
F['c22.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_s22mid.yml
    secrets: inherit
"""
F['_s23leaf.yml'] = leaf_sec('c23')
F['_s23mid.yml'] = """on:
  workflow_call:
    secrets:
      tok:
        required: true
jobs:
  mid:
    uses: ./.github/workflows/_s23leaf.yml
    secrets: inherit
"""
F['c23.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_s23mid.yml
    secrets:
      tok: literal-yb-23
"""
F['_s24leaf.yml'] = leaf_sec('c24')
F['_s24mid.yml'] = """on:
  workflow_call:
jobs:
  mid:
    uses: ./.github/workflows/_s24leaf.yml
    secrets:
      tok: lit-${{ github.event_name }}
"""
F['c24.yml'] = F['c22.yml'].replace('_s22mid', '_s24mid')

# c25: callee job keys from inputs (runs-on, timeout, matrix, continue-on-error, if)
F['_keys25.yml'] = """on:
  workflow_call:
    inputs:
      os: {type: string, default: ubuntu-latest}
      t: {type: number, default: 5}
      list: {type: string, default: '["x","y"]'}
      coe: {type: boolean, default: true}
      flag: {type: boolean, default: false}
    outputs:
      mo: {value: "${{ jobs.m.outputs.o }}"}
jobs:
  m:
    runs-on: ${{ inputs.os }}
    timeout-minutes: ${{ inputs.t }}
    continue-on-error: ${{ inputs.coe }}
    strategy:
      max-parallel: 1
      matrix:
        v: ${{ fromJSON(inputs.list) }}
    outputs:
      o: ${{ steps.s.outputs.o }}
    steps:
      - id: s
        shell: bash
        run: |
          echo "o=${{ matrix.v }}" >> "$GITHUB_OUTPUT"
          echo "DIFF::c25.m.${{ matrix.v }}=${{ strategy.job-total }}"
          if [ "${{ matrix.v }}" = y ]; then exit 1; fi
  foff:
    if: inputs.flag
    runs-on: ubuntu-latest
    steps:
""" + OK_STEP + """  fon:
    if: ${{ !inputs.flag }}
    runs-on: ubuntu-latest
    steps:
""" + OK_STEP
F['c25.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_keys25.yml
  use:
    needs: call
    if: always()
    runs-on: ubuntu-latest
    steps:
""" + lit('c25', [('res', 'needs.call.result'), ('mo', 'needs.call.outputs.mo')])

# c26-c28: on: workflow_call shapes
F['_sh26.yml'] = "on: workflow_call\njobs:\n" + job('j', lit('c26', [('ok', "'yes'")]))
F['_sh27.yml'] = "on: [workflow_call]\njobs:\n" + job('j', lit('c27', [('ok', "'yes'")]))
F['_sh28.yml'] = "on:\n  workflow_call:\njobs:\n" + job('j', lit('c28', [('ok', "'yes'")]))
for c in ('c26', 'c27', 'c28'):
    F[f'{c}.yml'] = f"""on: push
jobs:
  call:
    uses: ./.github/workflows/_sh{c[1:]}.yml
"""

# c29: names: calling job name with an expression, called job name
F['_nm29.yml'] = """on:
  workflow_call:
jobs:
  inner:
    name: Inner Name
    runs-on: ubuntu-latest
    steps:
""" + lit('c29', [('job', 'github.job')])
F['c29.yml'] = """on: push
jobs:
  call:
    name: Call ${{ github.event_name }}
    uses: ./.github/workflows/_nm29.yml
  after:
    needs: call
    runs-on: ubuntu-latest
    steps:
""" + lit('c29', [('res', 'needs.call.result')], 'p2')

# --------------------------------------------------------------------------- load cases
B = {}
B['_ok.yml'] = """on:
  workflow_call:
    inputs:
      s: {type: string, default: d}
    secrets:
      sec:
        required: false
jobs:
""" + job('j', lit('ok', [('s', 'inputs.s')]))
B['_OKcase.yml'] = B['_ok.yml']
os_sub = """on:
  workflow_call:
jobs:
""" + job('j', lit('sub', [('ran', "'yes'")]))
B['sub/_sub.yml'] = os_sub
B['_up.YML'] = os_sub.replace("'sub'", "'up'").replace('DIFF::sub', 'DIFF::up')
B['../../other/_out.yml'] = os_sub.replace('DIFF::sub', 'DIFF::other')


def caller(cid, uses, extra=''):
    return f"""on: push
jobs:
  call:
    uses: {uses}
{extra}  after:
    runs-on: ubuntu-latest
    steps:
""" + lit(cid, [('after', "'ran'")])


B['b01.yml'] = caller('b01', './.github/workflows/_nope.yml')
B['b02.yml'] = caller('b02', './.github/workflows/sub/_sub.yml')
B['b03.yml'] = caller('b03', './.github/workflows/_ok.yml@main')
B['b04.yml'] = caller('b04', '.github/workflows/_ok.yml')
B['b05.yml'] = caller('b05', './.github/workflows/_okcase.yml')
B['b06.yml'] = caller('b06', './.github/workflows/../workflows/_ok.yml')
B['b07.yml'] = caller('b07', './.github//workflows/_ok.yml')
B['b08.yml'] = caller('b08', './.github/workflows/_up.YML')
B['b09.yml'] = caller('b09', './other/_out.yml')
B['b10.yml'] = caller('b10', "' ./.github/workflows/_ok.yml'")
B['b11.yml'] = caller('b11', './.github/workflows/_ok.yml', '    env:\n      X: y\n')
B['b12.yml'] = caller('b12', './.github/workflows/_ok.yml', '    runs-on: ubuntu-latest\n')
B['b13.yml'] = caller('b13', './.github/workflows/_ok.yml', '    steps:\n      - run: echo hi\n')
B['b14.yml'] = caller('b14', './.github/workflows/_ok.yml', '    timeout-minutes: 5\n')
B['b15.yml'] = caller('b15', './.github/workflows/_ok.yml', '    continue-on-error: true\n')
B['b16.yml'] = caller('b16', './.github/workflows/_ok.yml', '    defaults:\n      run:\n        shell: bash\n')
B['b17.yml'] = caller('b17', './.github/workflows/_ok.yml', '    environment: yb-env-b17\n')
B['b18.yml'] = caller('b18', './.github/workflows/_ok.yml', '    outputs:\n      x: y\n')
B['b19.yml'] = caller('b19', './.github/workflows/_ok.yml', '    container: ubuntu:24.04\n')
B['b20.yml'] = caller('b20', './.github/workflows/_ok.yml', '    services:\n      db:\n        image: redis\n')
for cid, decl in [('b21', '{default: x}'), ('b22', '{type: choice, options: [a, b], default: a}'),
                  ('b23', '{type: String, default: x}'), ('b24', '{type: number, default: abc}'),
                  ('b25', '{type: boolean, default: maybe}'), ('b26', '{type: environment, default: x}'),
                  ('b27', "{type: string, default: '${{ env.X }}'}"),
                  ('b28', "{type: string, required: maybe}")]:
    B[f'_{cid}.yml'] = f"""on:
  workflow_call:
    inputs:
      i: {decl}
jobs:
""" + job('j', lit(cid, [('i', 'toJSON(inputs.i)')]))
    B[f'{cid}.yml'] = caller(cid, f'./.github/workflows/_{cid}.yml')
for cid, outs in [('b29', '      o: {description: no value}\n'),
                  ('b30', "      o: {value: '${{ needs.j.outputs.x }}'}\n"),
                  ('b31', "      o: {value: '${{ jobs.nope.outputs.x }}'}\n"),
                  ('b32', "      o: {value: '${{ steps.s.outputs.x }}'}\n"),
                  ('b33', "      o: {value: '${{ env.X }}'}\n")]:
    B[f'_{cid}.yml'] = f"""on:
  workflow_call:
    outputs:
{outs}jobs:
""" + job('j', lit(cid, [('j', "'ran'")]))
    B[f'{cid}.yml'] = caller(cid, f'./.github/workflows/_{cid}.yml').replace(
        "('after'", "('after'") + "      - shell: bash\n        run: echo x\n"
B['_b34.yml'] = "on:\n  workflow_call:\njobs: {}\n"
B['b34.yml'] = caller('b34', './.github/workflows/_b34.yml')
B['_b35.yml'] = "on:\n  workflow_call:\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo [\n    bad: [\n"
B['b35.yml'] = caller('b35', './.github/workflows/_b35.yml')
B['b36.yml'] = """on: [push, workflow_call]
jobs:
  self:
    if: github.event_name == 'never'
    uses: ./.github/workflows/b36.yml
  after:
    runs-on: ubuntu-latest
    steps:
""" + lit('b36', [('after', "'ran'")])
B['_b37a.yml'] = "on:\n  workflow_call:\njobs:\n  x:\n    uses: ./.github/workflows/_b37b.yml\n"
B['_b37b.yml'] = "on:\n  workflow_call:\njobs:\n  y:\n    if: false\n    uses: ./.github/workflows/_b37a.yml\n"
B['b37.yml'] = caller('b37', './.github/workflows/_b37a.yml')
# required secret / input missing at depth 2
B['_b38leaf.yml'] = """on:
  workflow_call:
    inputs:
      need: {type: string, required: true}
    secrets:
      req:
        required: true
jobs:
""" + job('j', lit('b38', [('j', "'ran'")]))
B['_b38mid.yml'] = """on:
  workflow_call:
jobs:
  mid:
    uses: ./.github/workflows/_b38leaf.yml
    with:
      need: x
    secrets:
      other: x
"""
B['b38.yml'] = caller('b38', './.github/workflows/_b38mid.yml')
B['_b39mid.yml'] = """on:
  workflow_call:
jobs:
  mid:
    uses: ./.github/workflows/_b38leaf.yml
    secrets:
      req: x
"""
B['b39.yml'] = caller('b39', './.github/workflows/_b39mid.yml')
B['_b40mid.yml'] = """on:
  workflow_call:
jobs:
  mid:
    uses: ./.github/workflows/_b38leaf.yml
    with:
      need: x
      extra: y
    secrets:
      req: x
"""
B['b40.yml'] = caller('b40', './.github/workflows/_b40mid.yml')
B['b41.yml'] = caller('b41', './.github/workflows/_ok.yml', "    secrets:\n      sec: ${{ env.X }}\n")
B['b42.yml'] = caller('b42', './.github/workflows/_ok.yml', "    with:\n      s: ${{ secrets.X }}\n")
B['b43.yml'] = caller('b43', './.github/workflows/_ok.yml', "    with:\n      s: ${{ runner.os }}\n")
B['b44.yml'] = caller('b44', './.github/workflows/_ok.yml', "    with:\n      s: [1, 2]\n")
B['b45.yml'] = caller('b45', './.github/workflows/_ok.yml', "    with:\n      s: {a: 1}\n")
B['_b46.yml'] = """on:
  workflow_call:
    inputs:
      A: {type: string, default: up}
      a: {type: string, default: low}
jobs:
""" + job('j', lit('b46', [('a', 'inputs.a'), ('A', 'inputs.A')]))
B['b46.yml'] = caller('b46', './.github/workflows/_b46.yml')
B['b47.yml'] = caller('b47', './.github/workflows/_ok.yml', "    strategy:\n      fail-fast: false\n")
B['b48.yml'] = caller('b48', './.github/workflows/_ok.yml', "    with:\n      s: x\n      S: y\n")
B['b49.yml'] = caller('b49', './.github/workflows/_ok.yml', "    secrets:\n      SEC: x\n      sec: y\n")
B['b50.yml'] = caller('b50', './.github/workflows/_ok.yml', "    secrets: inherit\n    with:\n      s: ${{ secrets.YB_S1 != '' }}\n")
B['b51.yml'] = caller('b51', './.github/workflows/_ok.yml', "    name: ${{ inputs.nope }}\n")
B['b52.yml'] = caller('b52', './.github/workflows/_ok.yml', "    permissions:\n      contents: read\n      nonsense: write\n")


def write(name, files, extra=None):
    d = os.path.join(ROOT, 'fixtures', name)
    if os.path.exists(d):
        shutil.rmtree(d)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd)
    for f, txt in files.items():
        p = os.path.normpath(os.path.join(wd, f))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(txt)
    for f, txt in (extra or {}).items():
        with open(os.path.join(d, f), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(txt)
    print(name, len([f for f in files if not os.path.basename(f).startswith('_')]), 'cases')


if __name__ == '__main__':
    which = sys.argv[1:] or ['fuzz1', 'bad1']
    if 'fuzz1' in which:
        write('yb-fuzz1', F, {'.lci.yml': 'secret_file: yb.env\n',
                              'yb.env': 'YB_S1=yb-dummy-one-5521\nYB_S2=yb-dummy-two-8830\n',
                              'README.md': 'yb reusable-workflow fuzz (run-time cases)\n'})
    if 'bad1' in which:
        write('yb-bad1', B, {'README.md': 'yb reusable-workflow fuzz (load cases)\n',
                             '.lci.yml': 'secret_file: yb.env\n', 'yb.env': 'YB_S1=yb-dummy-one-5521\n'})
