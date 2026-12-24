#!/usr/bin/env python3
"""MG: writes the probe fixtures mg-a .. mg-d (one workflow file per claim of an ADR)."""
import os, textwrap
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fixtures')


def w(fx, path, text):
    p = os.path.join(ROOT, fx, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(textwrap.dedent(text).lstrip('\n'))


def wf(fx, name, body):
    w(fx, '.github/workflows/%s.yml' % name, 'name: %s\non: push\n' % name + textwrap.dedent(body).lstrip('\n'))


H = 'runs-on: ubuntu-latest\n    timeout-minutes: 5'


def pair(expr):  # two independent jobs with one group; the third job reports the results
    return f'''
jobs:
  a:
    {H}
    concurrency: {expr}
    steps: [{{run: 'sleep 30; echo "DIFF::a=done"'}}]
  b:
    {H}
    concurrency: {expr}
    steps: [{{run: 'sleep 30; echo "DIFF::b=done"'}}]
  report:
    needs: [a, b]
    if: always()
    {H}
    steps:
      - run: echo "DIFF::r=${{{{ needs.a.result }}}} ${{{{ needs.b.result }}}}"
'''


# --- mg-a: concurrency, matrix, names
A = 'mg-a'
wf(A, 'a01-objjob', pair("${{ fromJSON(format('{{\"group\":\"mg-obj-{0}\",\"cancel-in-progress\":true}}', github.run_id)) }}"))
wf(A, 'a02-objwf', '''
concurrency: ${{ fromJSON(format('{{"group":"mg-objwf-{0}","cancel-in-progress":true}}', github.run_id)) }}
jobs:
  a: {runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{run: 'echo "DIFF::a=ran"'}]}
''')
wf(A, 'a03-blank', f'''
jobs:
  a: {{runs-on: ubuntu-latest, timeout-minutes: 5, concurrency: "${{{{ github.run_id && ' ' }}}}", steps: [{{run: sleep 40}}]}}
  b: {{runs-on: ubuntu-latest, timeout-minutes: 5, concurrency: "${{{{ github.run_id && ' ' }}}}", steps: [{{run: sleep 40}}]}}
  c: {{runs-on: ubuntu-latest, timeout-minutes: 5, concurrency: "${{{{ github.run_id && ' ' }}}}", steps: [{{run: sleep 40}}]}}
  report:
    needs: [a, b, c]
    if: always()
    {H}
    steps: [{{run: 'echo "DIFF::r=${{{{ needs.a.result }}}} ${{{{ needs.b.result }}}} ${{{{ needs.c.result }}}}"'}}]
''')
wf(A, 'a04-longjob', f'''
jobs:
  a: {{runs-on: ubuntu-latest, timeout-minutes: 5, concurrency: "mg-{'x' * 420}", steps: [{{run: 'echo "DIFF::a=ran"'}}]}}
  b: {{runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{{run: 'echo "DIFF::b=ran"'}}]}}
''')
wf(A, 'a05-longwf', f'''
concurrency: mg-{'y' * 420}
jobs:
  a: {{runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{{run: 'echo "DIFF::a=ran"'}}]}}
''')
for n, g in (('a06-case1', 'mg-case-GRP'), ('a07-case2', 'mg-case-grp'), ('a08-ctl1', 'mg-ctl-grp'), ('a09-ctl2', 'mg-ctl-grp')):
    wf(A, n, f'''
jobs:
  a:
    {H}
    concurrency: {{group: {g}, cancel-in-progress: true}}
    steps: [{{run: 'sleep 45; echo "DIFF::a=done"'}}]
''')
wf(A, 'a10-exclall', f'''
jobs:
  gen:
    {H}
    outputs: {{m: "${{{{ steps.x.outputs.m }}}}"}}
    steps: [{{id: x, run: "echo 'm={{\\"v\\":[1,2],\\"exclude\\":[{{\\"v\\":1}},{{\\"v\\":2}}]}}' >> \\"$GITHUB_OUTPUT\\""}}]
  leg:
    needs: gen
    strategy: {{matrix: "${{{{ fromJSON(needs.gen.outputs.m) }}}}"}}
    {H}
    steps: [{{run: 'echo "DIFF::leg=${{{{ toJSON(matrix) }}}} ${{{{ strategy.job-total }}}}"'}}]
  after:
    needs: leg
    if: always()
    {H}
    steps: [{{run: 'echo "DIFF::r=${{{{ needs.leg.result }}}}"'}}]
''')
L = 'N' * 60 + 'm' * 60
wf(A, 'a11-names', f'''
jobs:
  c1: {{name: "{'P' * 120}", uses: ./.github/workflows/lib-names.yml}}
  c2: {{uses: ./.github/workflows/lib-names.yml, name: "${{{{ format('{'Q' * 120}') }}}}"}}
  c3: {{strategy: {{matrix: {{v: ["{'v' * 60}", "{'w' * 130}"]}}}}, uses: ./.github/workflows/lib-names.yml}}
''')
w(A, '.github/workflows/lib-names.yml', f'''
name: lib
on: workflow_call
jobs:
  j1: {{name: "{L}", runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{{run: 'true'}}]}}
  j2: {{name: "${{{{ format('{L}') }}}}", runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{{run: 'true'}}]}}
  j3: {{strategy: {{matrix: {{v: ["{'z' * 110}"]}}}}, runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{{run: 'true'}}]}}
''')
wf(A, 'a12-ff', f'''
jobs:
  called: {{uses: ./.github/workflows/lib-ff.yml}}
  ff:
    strategy: {{max-parallel: 2, matrix: {{v: ["the-very-long-matrix-value-number-one-fails", "the-very-long-matrix-value-number-two", "never-started"]}}}}
    {H}
    steps: [{{run: 'case "${{{{ matrix.v }}}}" in *fails) sleep 15; exit 3;; esac; sleep 60'}}]
  uniq:
    strategy: {{matrix: {{v: ["the-very-long-matrix-value-number-one", "the-very-long-matrix-value-number-two", "the.very/long matrix value number three fails"]}}}}
    {H}
    steps: [{{run: 'case "${{{{ matrix.v }}}}" in *fails) sleep 15; exit 3;; esac; sleep 60'}}]
''')
w(A, '.github/workflows/lib-ff.yml', f'''
name: libff
on: workflow_call
jobs:
  inner:
    strategy: {{matrix: {{k: [fail, slow]}}}}
    {H}
    steps: [{{run: 'if [ "${{{{ matrix.k }}}}" = fail ]; then sleep 15; exit 3; fi; sleep 60'}}]
''')
# a13: a job cancel (fail-fast) with a background process on Linux (ADR 0178)
wf(A, 'a13-bg', f'''
jobs:
  ff:
    strategy: {{matrix: {{k: [fail, bg]}}}}
    {H}
    steps:
      - if: matrix.k == 'fail'
        run: sleep 30; exit 3
      - if: matrix.k == 'bg'
        run: |
          (for i in $(seq 1 200); do echo $i > "$RUNNER_TEMP/tick"; sleep 1; done) &
          setsid nohup sleep 291 > /dev/null 2>&1 &
          echo $! > "$RUNNER_TEMP/pid"
          sleep 200
      - if: always() && matrix.k == 'bg'
        run: |
          a=$(cat "$RUNNER_TEMP/tick"); sleep 4; b=$(cat "$RUNNER_TEMP/tick")
          [ "$a" != "$b" ] && s=alive || s=dead
          kill -0 "$(cat "$RUNNER_TEMP/pid")" 2>/dev/null && t=alive || t=dead
          echo "DIFF::bg=$s setsid=$t job=${{{{ job.status }}}} step=${{{{ steps.none.outcome }}}}"
''')

# --- mg-b: contexts, runner facts, action.yml, limits
B = 'mg-b'
wf(B, 'b01-title', f'''
jobs:
  t:
    {H}
    outputs: {{o: "${{{{ steps.s.outputs.o }}}}"}}
    steps:
      - run: echo '::notice::S0'
      - id: s
        run: |
          printf '::notice title=%s\\xf0\\x9f\\x98\\x80tail::S1\\n' "$(head -c 1023 /dev/zero | tr '\\0' x)"
          echo o=v >> "$GITHUB_OUTPUT"
      - run: echo '::notice::S2'
  after:
    needs: t
    if: always()
    {H}
    steps: [{{run: 'echo "DIFF::r=${{{{ needs.t.result }}}} ${{{{ needs.t.outputs.o }}}}"'}}]
''')
wf(B, 'b02-mask', f'''
jobs:
  m:
    {H}
    steps:
      - run: |
          h=0123456789abcdef; u=0123456789ABCDEF; t=abcdefghijklmnopqrstuvwxyz0123456789
          echo "DIFF::v1low=v1.$h$h${{h:0:8}}"
          echo "DIFF::v1up=v1.$u$u${{u:0:8}}"
          echo "DIFF::V1=V1.$h$h${{h:0:8}}"
          echo "DIFF::v1mix=v1.$h$u${{h:0:8}}"
          for c in - + = '~' @ : , '|' '!' '#' '%'; do echo "DIFF::ghsdot$(printf %02x "'$c")=ghs_$t.a${{c}}b"; done
          echo "DIFF::ghs37=ghs_${{t}}a"
          echo "DIFF::ghsdots=ghs_$t.a.b.c"
          echo "DIFF::ghpdot=ghp_$t.abc"
          echo "DIFF::ghpnodigits=ghp_${{t/0123456789/abcdefghij}}"
          echo "DIFF::npmup=npm_${{t^^}}"
          echo "DIFF::ghr76=ghr_$t$t$t"
          echo "DIFF::patshort=github_pat_$t"
          echo "DIFF::patlong=github_pat_${{t:0:22}}_$t${{t:0:23}}"
          echo "DIFF::basic=Basic YWJjOmRlZg=="
          echo "DIFF::akia=AKIA${{t^^}}"
          echo "DIFF::sig=https://x.blob.core.windows.net/a?sig=abc%2Bdef%3D&se=1"
          echo "DIFF::jwtshort=eyJhbGciOi.eyJ.x"
          echo "DIFF::jwt2=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0"
          echo "DIFF::glpat=glp${{x:-at}}-abcdefghij0123456789"
          echo "DIFF::xoxb=xo${{x:-xb}}-123456789012-123456789012-abcdefghijabcdefghijabcd"
          echo "DIFF::skant=sk-ant-api03-$t$t$t"
          echo "DIFF::pem=-----BEGIN RSA ${{x:-PRIVATE}} KEY-----"
      - name: regex mask hints of the job message (GitHub only)
        if: runner.environment == 'github-hosted'
        run: |
          f=$(find / -name 'Worker_*.log' -path '*_diag*' 2>/dev/null | tail -1)
          [ -n "$f" ] || {{ echo no worker log; exit 0; }}
          grep -nE '"(timeoutInMinutes|cancelTimeoutInMinutes|jobCancelTimeoutInMinutes)"|"type": "regex"' "$f" | head -60
          grep -A1 -E '"type": "regex"' "$f" | grep '"value"' | head -60 | sed 's/^/HINT /'
''')
wf(B, 'b03-facts', f'''
jobs:
  f:
    {H}
    steps:
      - run: |
          echo "DIFF::umask=$(umask)"
          echo "DIFF::oom=$(cat /proc/self/oom_score_adj)"
          echo "DIFF::consts=${{{{ github.secret_source }}}} ${{{{ github.retention_days }}}} ${{{{ github.artifact_cache_size_limit }}}} ${{{{ github.repository_visibility }}}} ${{{{ github.repositoryUrl }}}} ${{{{ github.ref_protected }}}} ${{{{ github.ref_type }}}} ${{{{ github.api_url }}}} ${{{{ github.graphql_url }}}} ${{{{ github.server_url }}}}"
          echo "DIFF::types=${{{{ toJSON(github.retention_days) }}}} ${{{{ toJSON(github.ref_protected) }}}} ${{{{ toJSON(github.run_id) == format('"{{0}}"', github.run_id) }}}} ${{{{ toJSON(github.run_attempt) }}}} ${{{{ toJSON(github.actor_id) == format('"{{0}}"', github.actor_id) }}}} ${{{{ toJSON(github.artifact_cache_size_limit) }}}}"
          echo "DIFF::empty=${{{{ fromJSON('[1]')[5] == null }}}} [${{{{ github.head_ref }}}}] [${{{{ github.base_ref }}}}] ${{{{ toJSON(github.head_ref) }}}} ${{{{ toJSON(github.action_ref) }}}} ${{{{ toJSON(github.action_repository) }}}} ${{{{ toJSON(github.triggering_actor) == toJSON(github.actor) }}}}"
      - run: |
          python3 - <<'P'
          import json,os
          for n in ('R','J','S'):
              d=json.loads(os.environ[n]); print('KEYS',n,' '.join(sorted(d)))
          P
        env: {{R: "${{{{ toJSON(runner) }}}}", J: "${{{{ toJSON(job) }}}}", S: "${{{{ toJSON(strategy) }}}}"}}
      - run: env | grep -oE '^(GITHUB|RUNNER|ACTIONS|CI|Image)[A-Za-z0-9_]*' | sort | tr '\\n' ' ' | sed 's/^/ENVNAMES /'
''')
wf(B, 'b04-emptyitem', f'''
jobs:
  step:
    {H}
    steps:
      - {{id: a, continue-on-error: true, run: "echo 'DIFF::ei=${{{{ toJSON(fromJSON('[1,,2]')) }}}}' | tr -d '\\n'"}}
      - {{id: b, continue-on-error: true, run: "echo 'DIFF::lead=${{{{ join(fromJSON('[,1]'), '|') }}}}'"}}
      - {{id: c, continue-on-error: true, run: "echo 'DIFF::trail=${{{{ join(fromJSON('[1,,]'), '|') }}}}'"}}
      - {{id: d, continue-on-error: true, run: "echo 'DIFF::only=${{{{ join(fromJSON('[,]'), '|') }}}}'"}}
      - {{id: e, continue-on-error: true, run: "echo 'DIFF::obj=${{{{ fromJSON('{{\\"a\\":1,,\\"b\\":2}}').b }}}}'"}}
      - {{id: f, continue-on-error: true, run: "echo 'DIFF::objval=${{{{ fromJSON('{{\\"a\\":,\\"b\\":2}}').b }}}}'"}}
      - {{if: always(), run: 'echo "DIFF::o=${{{{ steps.a.outcome }}}} ${{{{ steps.b.outcome }}}} ${{{{ steps.c.outcome }}}} ${{{{ steps.d.outcome }}}} ${{{{ steps.e.outcome }}}} ${{{{ steps.f.outcome }}}}"'}}
''')
srv = [("s1", "startsWith('ıx', 'I')"), ("s2", "startsWith('ı', 'i')"), ("s3", "startsWith('İx', 'i')"), ("s4", "endsWith('xı', 'I')"),
       ("s5", "contains('xı', 'I')"), ("s6", "startsWith('ı', 'ı')"), ("s7", "startsWith('Kx', 'k')"), ("s8", "startsWith('ẞ', 'ß')"),
       ("s9", "startsWith('Σ', 'ς')"), ("s10", "toJSON(fromJSON('[1,,2]'))"), ("s11", "startsWith('ǅx', 'ǆ')"), ("s12", "startsWith('µ', 'μ')"),
       ("s13", "startsWith('Ω', 'ω')")]
wf(B, 'b05-server', 'jobs:\n' + ''.join(f'''  {k}: {{name: "{k} ${{{{ {e} }}}}", {H.replace(chr(10) + '    ', ', ')}, steps: [{{run: 'true'}}]}}\n''' for k, e in srv))
wf(B, 'b06-callout', '''
jobs:
  c:
    uses: ./.github/workflows/lib-out.yml
    with:
      nel: "${{ toJSON(fromJSON('\\"a\\\\u0085b\\\\u2028c\\\\u007fd\\"')) }}"
      lt: "${{ toJSON('<&>') }}"
      plus: "${{ toJSON(fromJSON('\\"+\\\\u00e9\\\\u001f/\\"')) }}"
  r:
    needs: c
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: |
          echo "DIFF::r=${{ needs.c.result }}"
          echo "DIFF::a=$A"; echo "DIFF::b=$B"; echo "DIFF::c=$C"; echo "DIFF::d=$D"
        env: {A: "${{ needs.c.outputs.a }}", B: "${{ needs.c.outputs.b }}", C: "${{ needs.c.outputs.c }}", D: "${{ needs.c.outputs.d }}"}
''')
w(B, '.github/workflows/lib-out.yml', '''
name: libout
on:
  workflow_call:
    inputs: {nel: {type: string}, lt: {type: string}, plus: {type: string}}
    outputs:
      a: {value: "${{ join(jobs.j.outputs.*, '|') }}"}
      b: {value: "${{ contains('Σ', 'ς') }} ${{ startsWith('ς', 'Σ') }} ${{ 'ẞ' == 'ß' }} ${{ jobs.j.outputs.n > 9 }}"}
      c: {value: "${{ toJSON(jobs.j.outputs.lt) }}"}
      d: {value: "${{ inputs.lt }} ${{ github.job }}|${{ github.workspace }}|${{ jobs.j.result }}"}
jobs:
  j:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    outputs: {n: "10", lt: "<é&>", z: last}
    steps:
      - run: |
          printf '%s' "$N" | od -An -c | tr -s ' \\n' ' ' | sed 's/^/DIFF::nel=/'; echo
          echo "DIFF::lt=$L"
          printf '%s' "$P" | od -An -c | tr -s ' \\n' ' ' | sed 's/^/DIFF::plus=/'; echo
        env: {N: "${{ inputs.nel }}", L: "${{ inputs.lt }}", P: "${{ inputs.plus }}"}
''')
ACT = [('dupenv', '''
name: a
runs:
  using: composite
  steps:
    - shell: bash
      env: {UCK1: lit, "${{ 'uck1' }}": expr}
      run: echo "DIFF::dupenv=$UCK1,$uck1"
'''), ('dupenvsame', '''
name: a
runs:
  using: composite
  steps:
    - shell: bash
      env: {UCK1: lit, "${{ 'UCK1' }}": expr}
      run: echo "DIFF::dupenvsame=$UCK1"
'''), ('exprkey', '''
name: a
runs:
  using: composite
  steps:
    - shell: bash
      env: {"${{ 'K1' }}": expr, "${{ format('K{0}', 2) }}": two}
      run: echo "DIFF::exprkey=$K1,$K2"
'''), ('withdup', '''
name: a
runs:
  using: composite
  steps:
    - uses: ./acts/inner
      with: {q: lit, "${{ 'Q' }}": expr}
'''), ('inner', '''
name: a
inputs: {q: {default: d}}
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::inner=${{ inputs.q }}"
'''), ('node26', '''
name: a
runs: {using: node26, main: m.js}
'''), ('node22', '''
name: a
runs: {using: node22, main: m.js}
'''), ('node24', '''
name: a
runs: {using: node24, main: m.js}
'''), ('node20', '''
name: a
runs: {using: node20, main: m.js}
'''), ('seqtag', '''
name: a
inputs: !!map {q: {default: d}}
runs:
  using: composite
  steps: !!seq
    - shell: bash
      env: !!map {A: b}
      run: echo "DIFF::seqtag=$A"
'''), ('foo', '''
name: a
runs:
  using: composite
  steps: !foo
    - shell: bash
      run: echo "DIFF::foo=ran"
'''), ('big', '''
name: a
inputs: {q: {default: d}}
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::big=${{ endsWith(inputs.q, 'yy') }}"
''')]
for n, t in ACT:
    w(B, f'acts/{n}/action.yml', t)
    if n.startswith('node'):
        w(B, f'acts/{n}/m.js', "console.log('NODE '+process.version); console.log('DIFF::%s='+process.version.split('.')[0])\n" % n)
wf(B, 'b07-acts', f'''
jobs:
  j:
    {H}
    steps:
      - uses: actions/checkout@v4
''' + ''.join(f'''      - {{id: {n}, if: always(), continue-on-error: true, uses: ./acts/{n}}}
''' for n, _ in ACT if n not in ('inner', 'big')) + '''      - if: always()
        run: |
''' + ''.join(f'''          echo "DIFF::o_{n}=${{{{ steps.{n}.outcome }}}}"
''' for n, _ in ACT if n not in ('inner', 'big')))
wf(B, 'b08-bigval', f'''
jobs:
  j:
    {H}
    steps:
      - uses: actions/checkout@v4
      - {{id: p, run: 'head -c 100000 /dev/zero | tr "\\0" x | sed "s/^/x=/" >> "$GITHUB_OUTPUT"; echo >> "$GITHUB_OUTPUT"'}}
''' + ''.join(f'''      - {{id: t{n}, if: always(), continue-on-error: true, uses: ./acts/big, with: {{q: "{'${{ steps.p.outputs.x }}' * n}yy"}}}}
''' for n in (9, 11, 13, 15, 17, 19)) + '''      - if: always()
        run: echo "DIFF::o=''' + ' '.join('${{ steps.t%d.outcome }}' % n for n in (9, 11, 13, 15, 17, 19)) + '''"
''')
wf(B, 'b09-tags', f'''
jobs: !!map
  a: {{runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{{run: 'true'}}]}}
  b:
    needs: !!seq [a]
    {H}
    env: !!map {{A: b}}
    steps: !!seq
      - run: echo "DIFF::b=$A"
''')
for n, body in (('b10-tagset', 'needs: [a]\n    env: !!set {A: b}'), ('b11-tagomap', 'needs: !!omap [a]'), ('b12-tagfoo', 'env: !foo {A: b}'),
                ('b13-tagseqonmap', 'env: !!seq {A: b}'), ('b14-tagstronmap', 'env: !!str {A: b}'), ('b15-tagbang', 'env: ! {A: b}')):
    wf(B, n, f'''
jobs:
  a: {{runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{{run: 'true'}}]}}
  b:
    {body}
    {H}
    steps: [{{run: 'echo "DIFF::b=ran"'}}]
''')
wf(B, 'b16-artlist', f'''
jobs:
  j:
    {H}
    steps:
      - run: echo one > one; echo two > two; mkdir d; echo 'one' >> "$GITHUB_ARTIFACTS"; echo junk >> "$GITHUB_ARTIFACTS_LIST"
      - {{id: c, continue-on-error: true, run: "printf 'two\\nghcr.io/A/b:c@sha256:%064d\\none\\nnope\\n' 0 >> \\"$GITHUB_ARTIFACTS\\""}}
      - {{id: d, continue-on-error: true, run: "echo changed > one; printf 'two\\none\\n' >> \\"$GITHUB_ARTIFACTS\\""}}
      - {{id: e, continue-on-error: true, run: "echo d >> \\"$GITHUB_ARTIFACTS\\""}}
      - {{id: f, continue-on-error: true, run: "printf 'OCI://ghcr.io/A/b:c@SHA256:%064d\\n' 0 >> \\"$GITHUB_ARTIFACTS\\""}}
      - run: |
          echo "DIFF::list=$(cat "$GITHUB_ARTIFACTS_LIST")"
          echo "DIFF::o=${{{{ steps.c.outcome }}}} ${{{{ steps.d.outcome }}}} ${{{{ steps.e.outcome }}}} ${{{{ steps.f.outcome }}}}"
''')

# --- mg-c: refused versions, by commit
C = 'mg-c'
refs = [('cache-v331sha', 'actions/cache@88522ab9f39a2ea568f7027eddc7d8d8bc9d59c8'), ('cache-v400sha', 'actions/cache@13aacd865c20de90d75de3b17ebe84f7a17d57d2'),
        ('cache-v340', 'actions/cache@v3.4.0'), ('cache-v333', 'actions/cache@v3.3.3'), ('cache-v411', 'actions/cache@v4.1.1'), ('cache-v412sha', 'actions/cache@6849a6489940f00c2f30c0fb92c6274307ccb58a'), ('cache-v420', 'actions/cache@v4.2.0'),
        ('cache-v3', 'actions/cache@v3'), ('up-v313sha', 'actions/upload-artifact@a8a3f3ad30e3422c9c7b888a15615d19a852ae32'), ('up-v322', 'actions/upload-artifact@v3.2.2'),
        ('up-v3n20', 'actions/upload-artifact@v3-node20'), ('up-v322n20sha', 'actions/upload-artifact@c6a3b2bd78b3985e4b2f15397fec357f0fd808de'),
        ('up-v400', 'actions/upload-artifact@v4.0.0'), ('dl-v302sha', 'actions/download-artifact@9bc31d5ccc31df68ecc42ccf4149144866c47d8a'), ('dl-v3n20', 'actions/download-artifact@v3-node20'),
        ('co-v1', 'actions/checkout@v1'), ('co-v2', 'actions/checkout@v2'), ('co-v3', 'actions/checkout@v3'), ('sn-v1', 'actions/setup-node@v1'), ('sp-v2', 'actions/setup-python@v2'),
        ('cache-save-v331sha', 'actions/cache/save@88522ab9f39a2ea568f7027eddc7d8d8bc9d59c8')]
body = 'jobs:\n'
for k, u in refs:
    wi = {'cache': f'{{path: o, key: "mg-{k}-${{{{ github.run_id }}}}"}}', 'up': f'{{name: {k}, path: o}}', 'dl': '{path: o}'}.get(k.split('-')[0], None)
    body += f'''  {k}:
    {H}
    steps:
      - run: mkdir -p o; echo o > o/f.txt; echo "DIFF::before=ran"
      - {{id: x, continue-on-error: true, uses: "{u}"{', with: ' + wi if wi else ''}}}
      - run: echo "DIFF::o=${{{{ steps.x.outcome }}}}"
'''
wf(C, 'c01-refs', body)
wf(C, 'c02-nbsp', f'''
jobs:
''' + ''.join(f'''  {k}:
    {H}
    steps:
      - {{id: x, continue-on-error: true, uses: "actions/checkout@{v}", with: {{ref: "\\u00a0${{{{ github.sha }}}}"}}}}
      - run: echo "DIFF::o=${{{{ steps.x.outcome }}}} $(ls README.md 2>/dev/null)"
''' for k, v in (('v5', 'v5'), ('v500', 'v5.0.0'), ('v501', 'v5.0.1'), ('v510', 'v5.1.0'), ('v7', 'v7'))))
w(C, 'README.md', 'mg-c\n')

# --- mg-d: cancel-timeout-minutes
D = 'mg-d'
body = 'jobs:\n'
for k, v in (('unset', None), ('zero', '0'), ('neg', '-1'), ('frac', '0.5'), ('onehalf', '1.5'), ('two', '2')):
    body += f'''  {k}:
    runs-on: ubuntu-latest
    timeout-minutes: 1
''' + (f'    cancel-timeout-minutes: {v}\n' if v else '') + '''    steps:
      - run: sleep 300
      - if: always()
        run: for i in $(seq 1 90); do echo "T $i"; sleep 5; done
      - if: always()
        run: echo LATER
'''
wf(D, 'd01-canceltimeout', body)

import json
for fx, n in ((A, 6), (B, 4), (C, 4), (D, 6)):
    w(fx, 'difftest.json', json.dumps({'lci_args': ['--parallel', str(n)]}) + '\n')
