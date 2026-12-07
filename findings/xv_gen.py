"""XV: generate one-file-per-case fixtures for job-level key schema/runtime fuzz.

  python findings/xv_gen.py <fixture> [<fixture> ...]     (xv-perm, xv-env, xv-conc, xv-def, xv-ctr, xv-misc)

Each case is .github/workflows/<case>.yml with `on: push`. Run with findings/xk_tool.py.
"""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ind(text, n):
    return '\n'.join((' ' * n + l) if l else l for l in text.strip('\n').split('\n'))


def wf(case, top='', job='', steps=None, runs_on='ubuntu-latest', extra_jobs=''):
    steps = steps or f'- run: echo "DIFF::{case}=ok"'
    s = f'name: {case}\non: push\n'
    if top:
        s += top.strip('\n') + '\n'
    s += 'jobs:\n'
    if extra_jobs:
        s += ind(extra_jobs, 2) + '\n'
    s += f'  j:\n    runs-on: {runs_on}\n'
    if job:
        s += ind(job, 4) + '\n'
    s += '    steps:\n' + ind(steps, 6) + '\n'
    return s


SCOPES = ['actions', 'attestations', 'checks', 'contents', 'deployments', 'discussions', 'id-token', 'issues', 'models',
          'packages', 'pages', 'pull-requests', 'repository-projects', 'security-events', 'statuses']


def perm():
    c = {}
    for k, v in {'readall': 'read-all', 'writeall': 'write-all', 'emptymap': '{}', 'rall-mixed': 'Read-All',
                 'rall-upper': 'READ-ALL', 'read_all': 'read_all', 'none': 'none', 'read': 'read', 'write': 'write',
                 'null': '~', 'emptystr': "''", 'list': '[contents]', 'exprall': "${{ 'read-all' }}",
                 'num': '1', 'true': 'true'}.items():
        c[f'pa-{k}'] = wf(f'pa-{k}', top=f'permissions: {v}')
        c[f'pj-{k}'] = wf(f'pj-{k}', job=f'permissions: {v}')
    allr = '\n'.join(f'  {s}: read' for s in SCOPES if s != 'id-token')
    allw = '\n'.join(f'  {s}: write' for s in SCOPES if s != 'models')
    alln = '\n'.join(f'  {s}: none' for s in SCOPES)
    c['ps-allread'] = wf('ps-allread', top='permissions:\n' + allr)
    c['ps-allwrite'] = wf('ps-allwrite', top='permissions:\n' + allw)
    c['ps-allnone'] = wf('ps-allnone', top='permissions:\n' + alln)
    c['ps-job-allwrite'] = wf('ps-job-allwrite', job='permissions:\n' + allw)
    for k, v in {'admin': 'contents: admin', 'Read': 'contents: Read', 'WRITE': 'contents: WRITE',
                 'None': 'contents: None', 'true': 'contents: true', 'null': 'contents: ~', 'empty': "contents: ''",
                 'num': 'contents: 1', 'list': 'contents: [read]', 'map': 'contents: {a: read}',
                 'keycase': 'Contents: read', 'underscore': 'pull_requests: write', 'workflows': 'workflows: write',
                 'metadata': 'metadata: read', 'readall': 'contents: read-all', 'writeall': 'contents: write-all',
                 'exprlit': "contents: ${{ 'read' }}", 'exprctx': "contents: ${{ github.event_name == 'push' && 'read' || 'none' }}",
                 'dup': 'contents: read\n  contents: write', 'idtoken-read': 'id-token: read',
                 'quoted': "contents: 'read'", 'tagged': 'contents: !!str read', 'newexpr': "drives: ${{ 'read' }}",
                 'newcase': 'drives: Read', 'newnull': 'drives: ~', 'repoproj-write': 'repository-projects: write',
                 'secev-write': 'security-events: write', 'models-read': 'models: read'}.items():
        c[f'pv-{k}'] = wf(f'pv-{k}', top='permissions:\n  ' + v)
    c['pvj-exprlit'] = wf('pvj-exprlit', job="permissions:\n  contents: ${{ 'read' }}")
    c['pvj-exprmatrix'] = wf('pvj-exprmatrix', job="strategy:\n  matrix:\n    p: [read]\npermissions:\n  contents: ${{ matrix.p }}")
    c['pvj-newexpr'] = wf('pvj-newexpr', job="permissions:\n  code-quality: ${{ 'read' }}")
    return c


def env():
    c = {}
    pr = lambda k, e: f'- run: echo "DIFF::{k}=[{e}]"'
    for k, v in {'str': 'xv-e1', 'map': '{name: xv-e1, url: "https://example.com/a"}', 'urlonly': '{url: "https://example.com/a"}',
                 'emptymap': '{}', 'emptystr': "''", 'null': '~', 'nameempty': "{name: ''}", 'namenull': '{name: ~}',
                 'num': '5', 'namenum': '{name: 5}', 'list': '[xv-e1]', 'unknownkey': '{name: xv-e1, foo: 1}',
                 'Namecase': '{Name: xv-e1}', 'url-num': '{name: xv-e1, url: 5}', 'url-empty': "{name: xv-e1, url: ''}",
                 'url-steps': '{name: xv-e1, url: "${{ steps.s.outputs.u }}"}', 'url-runner': '{name: xv-e1, url: "${{ runner.os }}"}',
                 'url-job': '{name: xv-e1, url: "${{ job.status }}"}', 'url-env': '{name: xv-e1, url: "${{ env.U }}"}',
                 'url-secrets': '{name: xv-e1, url: "${{ secrets.NOPE }}"}', 'url-hash': "{name: xv-e1, url: \"${{ hashFiles('x') }}\"}",
                 'name-steps': '"${{ steps.s.outputs.u }}"', 'name-env': '"xv-${{ env.U }}"', 'name-runner': '"xv-${{ runner.os }}"',
                 'name-secrets': '"xv-${{ secrets.NOPE }}"', 'name-job': '"xv-${{ job.status }}"', 'name-vars': '"xv-e${{ vars.NOPE }}1"',
                 'name-github': '"xv-${{ github.event_name }}"', 'name-inputs': '"xv-e${{ inputs.x }}1"', 'name-hash': "\"xv-${{ hashFiles('x') }}\"",
                 'name-exprempty': "${{ '' }}", 'name-exprnull': '${{ null }}', 'name-long': 'xv-' + 'L' * 300,
                 'name-space': "'xv e1'", 'name-slash': "'xv/e1'", 'deploy-false': '{name: xv-e1, deployment: false}',
                 'deploy-nameexpr': '{name: "${{ github.event_name }}-xv", deployment: false}'}.items():
        c[f'e-{k}'] = wf(f'e-{k}', job=f'env:\n  U: "https://example.com/u"\nenvironment: {v}',
                         steps=f'- id: s\n  run: echo "u=https://example.com/s" >> "$GITHUB_OUTPUT"\n' + pr(f'e-{k}', 'ok'))
    c['e-matrix'] = wf('e-matrix', job='strategy:\n  matrix:\n    e: [xv-m1]\nenvironment: ${{ matrix.e }}')
    c['e-needs'] = wf('e-needs', job='needs: a\nenvironment:\n  name: xv-${{ needs.a.outputs.x }}\n  url: https://example.com/${{ needs.a.outputs.x }}',
                      extra_jobs='a:\n  runs-on: ubuntu-latest\n  outputs:\n    x: n1\n  steps:\n    - run: echo hi')
    c['e-strategy'] = wf('e-strategy', job='strategy:\n  matrix:\n    a: [1]\nenvironment: xv-s${{ strategy.job-total }}')
    # vars
    c['v-values'] = wf('v-values', top='env:\n  W: "[${{ vars.NOPE }}]"\nrun-name: "v ${{ vars.NOPE }}"',
                       job='env:\n  J: "[${{ vars.NOPE }}]"',
                       steps='\n'.join([pr('v-dot', '${{ vars.NOPE }}'), pr('v-idx', "${{ vars['NOPE'] }}"),
                                        pr('v-json', '${{ toJSON(vars) }}'),
                                        pr('v-type', "${{ vars.NOPE == '' }}"), pr('v-null', '${{ vars.NOPE == null }}'),
                                        pr('v-wenv', '$W'), pr('v-jenv', '$J'), pr('v-or', "${{ vars.NOPE || 'dflt' }}"),
                                        pr('v-secret', '${{ secrets.NOPE }}'), pr('v-secnull', '${{ secrets.NOPE == null }}'),
                                        pr('v-star', '${{ toJSON(vars.*) }}')]))
    c['v-upper'] = wf('v-upper', steps=pr('v-upper', '${{ VARS.NOPE }}'))
    c['v-timeout'] = wf('v-timeout', job='timeout-minutes: ${{ vars.T || 7 }}')
    c['v-jobname'] = wf('v-jobname', job='name: "j${{ vars.NOPE }}"')
    c['v-runson'] = wf('v-runson', runs_on="${{ vars.RUNNER || 'ubuntu-latest' }}")
    c['v-if'] = wf('v-if', job="if: ${{ vars.NOPE == '' }}")
    c['v-matrix'] = wf('v-matrix', job="strategy:\n  matrix:\n    a: ['x${{ vars.NOPE }}']",
                       steps='- run: echo "DIFF::v-matrix=${{ matrix.a }}"')
    c['v-conc'] = wf('v-conc', top="concurrency: xv-v-${{ vars.NOPE }}${{ github.sha }}")
    c['v-uses'] = wf('v-uses', steps="- uses: ${{ vars.NOPE || 'actions/checkout@v4' }}")
    c['v-cont'] = wf('v-cont', job="continue-on-error: ${{ vars.NOPE == '' }}")
    c['v-stepif'] = wf('v-stepif', steps="- if: vars.NOPE == ''\n  run: echo \"DIFF::v-stepif=ran\"")
    c['v-shell'] = wf('v-shell', steps="- shell: ${{ vars.NOPE || 'bash' }}\n  run: echo \"DIFF::v-shell=ok\"")
    return c


def conc():
    c = {}
    g = 'xv-${{ github.sha }}'
    for k, v in {'str': f'"{g}-str"', 'map': f'{{group: "{g}-map", cancel-in-progress: true}}',
                 'queue': f'{{group: "{g}-q", queue: max}}', 'unknown': f'{{group: "{g}-u", foo: 1}}',
                 'nogroup': '{cancel-in-progress: true}', 'num': '5', 'groupnum': '{group: 6}', 'groupnull': '{group: ~}',
                 'null': '~', 'list': '[a]', 'Groupcase': f'{{Group: "{g}"}}', 'cipnull': f'{{group: "{g}-cn", cancel-in-progress: ~}}',
                 'cipfalse': f'{{group: "{g}-cf", cancel-in-progress: false}}', 'cipexpr-ctx': f'{{group: "{g}-ce", cancel-in-progress: "${{{{ github.ref == \'x\' }}}}"}}',
                 'exprempty': "${{ '' }}", 'groupexprempty': "{group: \"${{ '' }}\"}", 'exprnull': '${{ null }}',
                 'ctx-env': '"xv-${{ env.X }}"', 'ctx-matrix': '"xv-${{ matrix.x }}"', 'ctx-needs': '"xv-${{ needs.a }}"',
                 'ctx-runner': '"xv-${{ runner.os }}"', 'ctx-secrets': '"xv-${{ secrets.NOPE }}"', 'ctx-job': '"xv-${{ job.status }}"',
                 'ctx-steps': '"xv-${{ steps.a }}"', 'ctx-strategy': '"xv-${{ strategy.fail-fast }}"',
                 'ctx-inputs': f'"{g}-${{{{ inputs.x }}}}i"', 'ctx-vars': f'"{g}-${{{{ vars.x }}}}v"',
                 'fn-hash': "\"xv-${{ hashFiles('x') }}\"", 'fn-always': '"xv-${{ always() }}"', 'fn-json': f'"{g}-${{{{ toJSON(fromJSON(\'[1]\')) }}}}"',
                 'long': '"xv-' + 'G' * 500 + '-${{ github.sha }}"', 'ctx-github-num': '"${{ github.run_number }}"'}.items():
        v = v.replace('"xv-', f'"xv-cw-{k}-${{{{ github.sha }}}}-')
        c[f'cw-{k}'] = wf(f'cw-{k}', top=f'concurrency: {v}')
    for k, v in {'str': f'"{g}-jstr"', 'ctx-env': '"xv-${{ env.X }}"', 'ctx-runner': '"xv-${{ runner.os }}"',
                 'ctx-secrets': '"xv-${{ secrets.NOPE }}"', 'ctx-job': '"xv-${{ job.status }}"', 'ctx-steps': '"xv-${{ steps.a }}"',
                 'ctx-matrix': f'"{g}-${{{{ matrix.x }}}}"', 'ctx-needs': f'"{g}-${{{{ needs.a.outputs.o }}}}"',
                 'ctx-strategy': f'"{g}-${{{{ strategy.job-index }}}}"', 'fn-hash': "\"xv-${{ hashFiles('x') }}\"",
                 'exprempty': "${{ '' }}", 'groupexprempty': "{group: \"${{ '' }}\"}", 'nogroup': '{cancel-in-progress: false}',
                 'queue': f'{{group: "{g}-jq", queue: max}}', 'unknown': f'{{group: "{g}-ju", foo: 1}}', 'null': '~',
                 'cip-matrix': f'{{group: "{g}-jcm-${{{{ matrix.x }}}}", cancel-in-progress: "${{{{ matrix.x == 2 }}}}"}}'}.items():
        v = v.replace('"xv-', f'"xv-cj-{k}-${{{{ github.sha }}}}-')
        c[f'cj-{k}'] = wf(f'cj-{k}', job=f'needs: a\nstrategy:\n  matrix:\n    x: [1, 2]\nconcurrency: {v}',
                          extra_jobs='a:\n  runs-on: ubuntu-latest\n  outputs:\n    o: oo\n  steps:\n    - run: echo hi')
    return c


def defaults():
    c = {}
    pwd = '- run: echo "DIFF::{0}=$(basename "$PWD")"'
    for k, v in {'wd-github': 'run:\n  working-directory: ${{ github.event_name }}', 'shell-expr': "run:\n  shell: ${{ 'bash' }}",
                 'wd-lit': "run:\n  working-directory: ${{ 'sub' }}", 'unknown': 'foo: 1', 'run-null': 'run: ~', 'null': '~',
                 'wd-empty': "run:\n  working-directory: ''", 'wd-num': 'run:\n  working-directory: 5', 'run-list': 'run: [x]',
                 'run-str': 'run: bash', 'shell-null': 'run:\n  shell: ~', 'wd-null': 'run:\n  working-directory: ~',
                 'Runcase': 'Run:\n  shell: bash', 'shellcase': 'run:\n  Shell: bash', 'list': '[run]', 'str': 'x',
                 'shell-sh': 'run:\n  shell: sh', 'shell-custom': 'run:\n  shell: bash --noprofile -eo pipefail {0}',
                 'wd-sub': 'run:\n  working-directory: sub'}.items():
        c[f'dw-{k}'] = wf(f'dw-{k}', top='defaults:\n' + ind(v, 2), steps='- run: mkdir -p sub push\n  working-directory: .\n' + pwd.format(f'dw-{k}'))
    for k, v in {'wd-matrix': 'run:\n  working-directory: ${{ matrix.d }}', 'wd-needs': 'run:\n  working-directory: ${{ needs.a.outputs.d }}',
                 'wd-runner': 'run:\n  working-directory: ${{ runner.os }}', 'wd-secrets': 'run:\n  working-directory: ${{ secrets.NOPE }}sub',
                 'wd-steps': 'run:\n  working-directory: ${{ steps.x.outputs.d }}', 'wd-job': 'run:\n  working-directory: ${{ job.status }}',
                 'wd-strategy': 'run:\n  working-directory: sub${{ strategy.job-index }}', 'wd-hash': "run:\n  working-directory: sub${{ hashFiles('nope') }}",
                 'wd-github': 'run:\n  working-directory: ${{ github.event_name }}', 'shell-matrix': 'run:\n  shell: ${{ matrix.s }}',
                 'unknown': 'foo: 1', 'run-null': 'run: ~', 'wd-env': 'run:\n  working-directory: ${{ env.D }}',
                 'wd-inputs': 'run:\n  working-directory: sub${{ inputs.x }}', 'wd-vars': 'run:\n  working-directory: sub${{ vars.NOPE }}',
                 'wd-exprempty': "run:\n  working-directory: ${{ '' }}"}.items():
        c[f'dj-{k}'] = wf(f'dj-{k}', job='needs: a\nenv:\n  D: sub\nstrategy:\n  matrix:\n    d: [sub]\n    s: [bash]\ndefaults:\n' + ind(v, 2),
                          steps='- run: mkdir -p sub sub0 Linux success push\n  working-directory: .\n' + pwd.format(f'dj-{k}'),
                          extra_jobs='a:\n  runs-on: ubuntu-latest\n  outputs:\n    d: sub\n  steps:\n    - run: echo hi')
    return c


def ctr():
    c = {}
    for k, v in {'str': 'container: alpine:3.20', 'map': 'container: {image: alpine:3.20}', 'imgempty': "container: {image: ''}",
                 'imgnull': 'container: {image: ~}', 'noimage': 'container: {options: --cpus 1}', 'exprlit': "container: ${{ 'alpine:3.20' }}",
                 'imgexpr': "container: {image: \"${{ format('alpine:{0}', '3.20') }}\"}", 'exprempty': "container: ${{ '' }}",
                 'cred-nopass': 'container: {image: alpine:3.20, credentials: {username: u}}',
                 'cred-nouser': 'container: {image: alpine:3.20, credentials: {password: p}}',
                 'cred-empty': 'container: {image: alpine:3.20, credentials: {}}',
                 'cred-secrets': 'container: {image: alpine:3.20, credentials: {username: "${{ github.actor }}", password: "${{ secrets.GITHUB_TOKEN }}"}}',
                 'cred-env': 'container: {image: alpine:3.20, credentials: {username: "${{ env.U }}", password: p}}',
                 'cred-str': 'container: {image: alpine:3.20, credentials: x}',
                 'ports-num': 'container: {image: alpine:3.20, ports: [80, "8080:80", 9000/udp]}', 'ports-empty': "container: {image: alpine:3.20, ports: ['']}",
                 'ports-map': 'container: {image: alpine:3.20, ports: [{a: 1}]}', 'ports-emptylist': 'container: {image: alpine:3.20, ports: []}',
                 'opts-num': 'container: {image: alpine:3.20, options: 5}', 'opts-empty': "container: {image: alpine:3.20, options: ''}",
                 'vols': "container: {image: alpine:3.20, volumes: ['/tmp:/x', 'named:/y', '/anon', 'a:/b:ro']}",
                 'vols-empty': "container: {image: alpine:3.20, volumes: ['']}", 'vols-num': 'container: {image: alpine:3.20, volumes: [5]}',
                 'env-num': 'container: {image: alpine:3.20, env: {A: 1, B: true}}', 'env-emptykey': "container: {image: alpine:3.20, env: {'': x}}",
                 'env-steps': 'container: {image: alpine:3.20, env: {A: "${{ steps.x.outputs.y }}"}}',
                 'env-secrets': 'container: {image: alpine:3.20, env: {A: "${{ secrets.NOPE }}"}}',
                 'img-secrets': 'container: {image: "alpine:${{ secrets.NOPE }}3.20"}', 'img-env': 'container: {image: "alpine:${{ env.U }}"}',
                 'img-runner': 'container: {image: "alpine:${{ runner.os }}"}', 'str-steps': 'container: "${{ steps.x.outputs.y }}"',
                 'list': 'container: [alpine]', 'num': 'container: 5',
                 'svc-map': 'services: {r: {image: redis:7}}', 'svc-empty': "services: {r: ''}", 'svc-null': 'services: {r: ~}',
                 'svc-imgempty': "services: {r: {image: ''}}", 'svc-emptykey': "services: {'': {image: redis:7}}",
                 'svc-exprempty': "services: {r: \"${{ '' }}\"}", 'svc-imgexprempty': "services: {r: {image: \"${{ '' }}\"}}",
                 'svc-null-all': 'services: ~', 'svc-list': 'services: [redis]', 'svc-ports-num': 'services: {r: {image: redis:7, ports: [6379]}}',
                 'svc-cred-nopass': 'services: {r: {image: redis:7, credentials: {username: u}}}', 'svc-unknown': 'services: {r: {image: redis:7, foo: 1}}',
                 'svc-keyexpr': "services: {\"${{ 'r' }}\": {image: redis:7}}", 'svc-matrix': 'services: {r: {image: "${{ matrix.i }}"}}',
                 'svc-steps': 'services: {r: {image: "${{ steps.x.outputs.y }}"}}', 'svc-envctx': 'services: {r: {image: redis:7, env: {A: "${{ env.U }}"}}}',
                 'svc-cmd': 'services: {r: {image: redis:7, command: redis-server}}', 'svc-entry': 'services: {r: {image: redis:7, entrypoint: sh}}',
                 'ctr-cmd': 'container: {image: alpine:3.20, command: sh}', 'ctr-entry': 'container: {image: alpine:3.20, entrypoint: sh}'}.items():
        jb = 'if: false\nenv:\n  U: "3.20"\n'
        if 'matrix' in k:
            jb += "strategy:\n  matrix:\n    i: ['redis:7']\n"
        c[f'k-{k}'] = wf(f'k-{k}', job=jb + v, extra_jobs=f'b:\n  runs-on: ubuntu-latest\n  steps:\n    - run: echo "DIFF::k-{k}=ok"')
    return c


def misc():
    c = {}
    vals = {'num': '5', 'float': '1.50', 'hex': '0x10', 'exp': '1e3', 'octal': '007', 'dot5': '.5', 'True': 'True',
            'null': '~', 'empty': "''", 'list': '[1]', 'neg0': '-0', 'inf': '.inf', 'bool': 'true', 'big': '12345678901234567890'}
    safe = [k for k in vals if k not in ('list', 'null', 'empty', 'inf', 'big')]
    outs = '\n'.join(f'  o_{k}: {vals[k]}' for k in safe)
    c['o-types'] = wf('o-types', job='needs: a\nenv:\n  OJ: ${{ toJSON(needs.a.outputs) }}',
                      extra_jobs='a:\n  runs-on: ubuntu-latest\n  outputs:\n' + ind(outs, 4) + '\n  steps:\n    - run: echo hi',
                      steps='\n'.join([f'- run: echo "DIFF::o-{k}=[${{{{ needs.a.outputs.o_{k} }}}}]"' for k in safe] +
                                      ['- run: echo "DIFF::o-json=$(echo "$OJ" | tr -d \'\\n \')"']))
    for k in ('null', 'empty', 'inf', 'big'):
        c[f'o-t{k}'] = wf(f'o-t{k}', job='needs: a',
                          extra_jobs=f'a:\n  runs-on: ubuntu-latest\n  outputs:\n    o: {vals[k]}\n  steps:\n    - run: echo hi',
                          steps=f'- run: echo "DIFF::o-t{k}=[${{{{ needs.a.outputs.o }}}}]|${{{{ toJSON(needs.a.outputs.o) }}}}"')
    for k, v in {'list': '{a: [1]}', 'null': '~', 'emptykey': "{'': x}", 'str': 'x', 'listall': '[a]', 'emptymap': '{}',
                 'expr-secrets': '{a: "${{ secrets.NOPE }}"}', 'expr-steps-bad': '{a: "${{ steps }}"}',
                 'expr-hash': "{a: \"${{ hashFiles('x') }}\"}", 'expr-always': '{a: "${{ always() }}"}', 'expr-runner': '{a: "${{ runner.os }}"}'}.items():
        c[f'o-{k}'] = wf(f'o-{k}', job=f'outputs: {v}')
    for k, v in {'str': "'5'", 'zero': '0', 'neg': '-1', 'frac': '1.5', 'expr': '${{ 5 }}', 'exprstr': "${{ '5' }}",
                 'exprbad': "${{ 'abc' }}", 'exprtrue': '${{ true }}', 'exprnull': '${{ null }}', 'exprempty': "${{ '' }}",
                 'exp': '1e1', 'hex': '0x5', 'matrixstr': '${{ matrix.t }}', 'bool': 'true', 'list': '[5]', 'big': '100000',
                 'exprfrac': '${{ 1.5 }}', 'exprneg': '${{ -1 }}', 'exprzero': '${{ 0 }}', 'steps': '${{ steps.a }}', 'env': '${{ env.T }}'}.items():
        jb = f"strategy:\n  matrix:\n    t: ['5']\ntimeout-minutes: {v}"
        c[f't-{k}'] = wf(f't-{k}', job=jb)
        if k in ('exprstr', 'exprbad', 'exprtrue', 'exprnull', 'exprempty', 'exprfrac', 'exprneg', 'exprzero', 'env', 'steps', 'str', 'hex'):
            c[f'ts-{k}'] = wf(f'ts-{k}', job="env:\n  T: '5'\nstrategy:\n  matrix:\n    t: ['5']",
                              steps=f'- id: a\n  run: echo hi\n- timeout-minutes: {v}\n  run: echo "DIFF::ts-{k}=ok"')
    for k, v in {'cto': 'cancel-timeout-minutes: 5', 'cto-str': "cancel-timeout-minutes: '5'", 'cto-expr': 'cancel-timeout-minutes: ${{ 5 }}'}.items():
        c[f't-{k}'] = wf(f't-{k}', job=v)
    for k, v in {'exprstr': "${{ 'true' }}", 'exprnum': '${{ 1 }}', 'exprempty': "${{ '' }}", 'exprnull': '${{ null }}',
                 'True': 'True', 'null': '~', 'matrixstr': '${{ matrix.c }}', 'matrixbool': '${{ matrix.b }}',
                 'exprfalse': '${{ false }}', 'exprstrfalse': "${{ 'false' }}", 'steps': '${{ steps.a }}', 'env': "${{ env.C == 'x' }}",
                 'vars': "${{ vars.NOPE == '' }}", 'needs': "${{ needs }}"}.items():
        jb = f"strategy:\n  matrix:\n    c: ['true']\n    b: [true]\ncontinue-on-error: {v}"
        c[f'ce-{k}'] = wf(f'ce-{k}', job=jb, steps=f'- run: echo "DIFF::ce-{k}=ran"\n- run: exit 3')
    for k, v in {'github': 'xv ${{ github.ref_name }}', 'vars': 'xv ${{ vars.NOPE }}', 'inputs': 'xv ${{ inputs.x }}',
                 'secrets': 'xv ${{ secrets.NOPE }}', 'env': 'xv ${{ env.X }}', 'matrix': 'xv ${{ matrix.x }}', 'job': 'xv ${{ job.status }}',
                 'runner': 'xv ${{ runner.os }}', 'needs': 'xv ${{ needs.a }}', 'steps': 'xv ${{ steps.a }}', 'num': '5', 'empty': "''",
                 'null': '~', 'list': '[a]', 'map': '{a: b}', 'long': 'xv-' + 'R' * 1200, 'longexpr': "${{ format('{0}{0}{0}{0}{0}{0}{0}{0}', format('{0}{0}{0}{0}', github.sha)) }}",
                 'fnbad': "${{ fromJSON('x') }}", 'fn-hash': "xv ${{ hashFiles('x') }}", 'fn-always': 'xv ${{ always() }}',
                 'fn-success': 'xv ${{ success() }}', 'exprempty': "${{ '' }}", 'exprobj': '${{ github.event }}', 'strategy': 'xv ${{ strategy.job-index }}'}.items():
        c[f'r-{k}'] = wf(f'r-{k}', top=f'run-name: {v}' if k in ('num', 'empty', 'null', 'list', 'map') else f'run-name: "{v}"')
    return c


def more():
    """Follow-ups after the first wave (perm read-all, literal expressions, queue, lengths, run-name errors)."""
    c = {}
    for k, v in {'pa-readall': 'permissions: read-all', 'pa-rall-mixed': 'permissions: Read-All'}.items():
        c[k] = wf(k, top=v)
    for k, v in {'pj-readall': 'permissions: read-all', 'pj-rall-mixed': 'permissions: Read-All'}.items():
        c[k] = wf(k, job=v)
    for k, v in {'bogus': "contents: ${{ 'bogus' }}", 'Read': "contents: ${{ 'Read' }}", 'idtoken-read': "id-token: ${{ 'read' }}",
                 'models-write': "models: ${{ 'write' }}", 'drives-bogus': "drives: ${{ 'bogus' }}", 'num': 'contents: ${{ 1 }}',
                 'copilot': "copilot-requests: ${{ 'write' }}", 'vuln-write': "vulnerability-alerts: ${{ 'write' }}"}.items():
        c[f'pe-{k}'] = wf(f'pe-{k}', top='permissions:\n  ' + v)
    c['pe-all-bogus'] = wf('pe-all-bogus', top="permissions: ${{ 'bogus-all' }}")
    c['pe-all-read'] = wf('pe-all-read', top="permissions: ${{ 'read' }}")
    for n in (255, 256):
        c[f'e-len{n}'] = wf(f'e-len{n}', job='environment: xv-' + 'L' * (n - 3))
    g = 'xv-${{ github.sha }}'
    for k, v in {'max': 'max', 'single': 'single', 'bogus': 'bogus', 'num': '5', 'null': '~', 'true': 'true',
                 'expr': "${{ 'max' }}", 'maxcase': 'Max'}.items():
        c[f'cq-{k}'] = wf(f'cq-{k}', top=f'concurrency:\n  group: "xv-cq-{k}-{g}"\n  queue: {v}')
    c['cqj-single'] = wf('cqj-single', job=f'concurrency:\n  group: "xv-cqj-{g}"\n  queue: single')
    for n in (399, 400):
        c[f'cl-{n}'] = wf(f'cl-{n}', top='concurrency: ' + ('xv-cl%d-' % n).ljust(n, 'G'))
    c['clj-500'] = wf('clj-500', job='concurrency: "xv-clj-${{ github.sha }}-' + 'G' * 500 + '"')
    c['cw-fnerr'] = wf('cw-fnerr', top="concurrency: \"xv-${{ fromJSON('x') }}\"")
    c['cj-fnerr'] = wf('cj-fnerr', job="concurrency: \"xv-${{ fromJSON('x') }}\"")
    c['cw-obj'] = wf('cw-obj', top='concurrency: ${{ github.event.head_commit }}')
    c['cj-nullexpr'] = wf('cj-nullexpr', job='concurrency: ${{ null }}')
    for k, v in {'arr': "${{ fromJSON('[1]') }}", 'num': '${{ 1 }}', 'bool': '${{ true }}', 'nullprop': '${{ github.event.nope }}',
                 'fmterr': "${{ format('{1}', 'a') }}", 'strjson': '${{ toJSON(github.event.ref) }}', 'nullexpr': '${{ null }}',
                 'long1200expr': "${{ format('{0}{0}{0}', format('{0}{0}{0}{0}{0}{0}{0}{0}{0}{0}', github.sha)) }}"}.items():
        c[f'rn-{k}'] = wf(f'rn-{k}', top=f'run-name: "{v}"')
    for k, v in {'exprstr': "${{ '5' }}", 'exprbad': "${{ 'abc' }}", 'jsonstr': "${{ fromJSON('\"5\"') }}", 'jsonbad': "${{ fromJSON('\"abc\"') }}"}.items():
        c[f'tsx-{k}'] = wf(f'tsx-{k}', steps=f'- timeout-minutes: {v}\n  run: echo "DIFF::tsx-{k}=ok"\n- run: echo "DIFF::tsx-{k}-after=ok"')
    c['tj-cto-exprstr'] = wf('tj-cto-exprstr', job="cancel-timeout-minutes: ${{ '5' }}")
    return c


GENS = {'xv-perm': perm, 'xv-env': env, 'xv-conc': conc, 'xv-def': defaults, 'xv-ctr': ctr, 'xv-misc': misc, 'xv-more': more}


def main(names):
    for name in names:
        d = os.path.join(ROOT, 'fixtures', name)
        if os.path.exists(d):
            shutil.rmtree(d)
        wd = os.path.join(d, '.github', 'workflows')
        os.makedirs(wd)
        open(os.path.join(d, 'README.md'), 'w').write(f'# {name}\n\nXV job-key schema fuzz; one workflow file per case.\n')
        open(os.path.join(d, 'x'), 'w').write('x\n')
        cases = GENS[name]()
        for k, v in cases.items():
            open(os.path.join(wd, k + '.yml'), 'w', newline='\n').write(v)
        print(name, len(cases), 'cases')


if __name__ == '__main__':
    main(sys.argv[1:])
