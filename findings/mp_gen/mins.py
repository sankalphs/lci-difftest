import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
CO = '- uses: actions/checkout@v5\n'


def steps(t, head=''):
    return head + 'steps:\n' + '\n'.join('  ' + l for l in (CO + t).strip('\n').split('\n'))


def comp(s, head=''):
    return head + 'runs:\n  using: composite\n  steps:\n' + '\n'.join('    ' + l for l in s.strip('\n').split('\n')) + '\n'


def comppost():
    A = '.github/actions/'
    pages = '- run: |\n    git checkout -q --orphan gh-pages\n    git rm -rfq .\n    echo "<h1>docs</h1>" > index.html\n'
    F = {A + 'setup/action.yml': comp('- uses: actions/setup-node@v5\n  with: { node-version: 24, package-manager-cache: false }\n'),
         A + 'cache/action.yml': comp('- uses: actions/cache@v4\n  with: { path: .c, key: "mp-comppost-${{ github.sha }}" }\n- run: mkdir -p .c && touch .c/x\n  shell: bash\n'),
         A + 'runonly/action.yml': comp('- run: echo hi\n  shell: bash\n'),
         A + 'outer/action.yml': comp('- uses: ./.github/actions/runonly\n'),
         A + 'upload/action.yml': comp('- uses: actions/upload-artifact@v5\n  with: { name: r, path: README.md }\n'),
         A + 'skipped/action.yml': comp('- uses: actions/setup-node@v5\n  if: false\n'),
         A + 'node/action.yml': 'runs: { using: node24, main: main.js, post: main.js }\n', A + 'node/main.js': "console.log('node action')\n",
         A + 'nested/action.yml': comp('- uses: ./.github/actions/node\n'), 'README.md': 'x\n'}
    J = {k: steps(f'- uses: ./.github/actions/{k}\n' + pages) for k in ('setup', 'cache', 'runonly', 'outer', 'upload', 'skipped', 'node', 'nested')}
    J['broken'] = steps('- uses: ./.github/actions/setup\n- run: "echo \'runs: [\' > .github/actions/setup/action.yml"\n')
    J['kept'] = steps('- uses: ./.github/actions/setup\n- run: echo "nothing removed"\n')
    F['.github/workflows/ci.yml'] = wf('ci', J)
    write('mp-min-comppost', F, {'lci_args': ['--isolate']})


def postcond():
    js = "const p = require('path').basename(__filename); const n = process.env.INPUT_N; console.log(`DIFF::${n}.${p}=ran ${process.env.INPUT_S}`); if (process.env.INPUT_FAIL === p) process.exit(1)\n"
    F = {}
    for k, c in {'plain': 'always()', 'onfail': 'failure()', 'onok': 'success()', 'status': "job.status == 'failure'"}.items():
        F[f'{k}/action.yml'] = f"inputs: {{ n: {{}}, fail: {{}}, s: {{ default: '${{{{ job.status }}}}' }} }}\nruns: {{ using: node24, main: main.js, post: post.js, post-if: \"{c}\" }}\n"
        F[f'{k}/main.js'] = F[f'{k}/post.js'] = js
    body = ''.join(f'- uses: ./{k}\n  with: {{ n: "${{{{ inputs.n }}}}-{k}" }}\n' for k in ('onfail', 'onok', 'status')) + '- uses: ./plain\n  with: { n: "${{ inputs.n }}-plain", fail: post.js }\n'
    F['comp/action.yml'] = comp(body, 'inputs: { n: {} }\n')
    J = {'incomp': steps('- uses: ./comp\n  with: { n: comp }\n'),
         'injob': steps(body.replace('${{ inputs.n }}', 'job')),
         'two': steps(''.join(f'- uses: ./{k}\n  with: {{ n: "job-{k}" }}\n' for k in ('onfail', 'onok')) + '- uses: ./comp\n  with: { n: c1 }\n- uses: ./comp\n  with: { n: c2 }\n')}
    F['.github/workflows/ci.yml'] = wf('ci', J)
    write('mp-min-postcond', F, {'lci_args': ['--isolate']})


def ignoreddist():
    F = {'.gitignore': 'node_modules/\ndist/\n', 'action.yml': "name: greet\ndescription: d\ninputs: { who: { default: world } }\nruns: { using: node24, main: dist/index.js }\n",
         'src/index.js': "const who = process.env.INPUT_WHO\nconsole.log(`DIFF::greet=hello ${who}`)\n", 'package.json': '{ "name": "greet", "private": true, "scripts": { "build": "mkdir -p dist && cp src/index.js dist/" } }\n',
         'nobundle/action.yml': "name: nobundle\ndescription: d\nruns: { using: node24, main: index.js }\n", 'nobundle/index.js': "const leftPad = require('left-pad')\nconsole.log(`DIFF::pad=${leftPad('5', 3, '0')}`)\n",
         'nobundle/package.json': '{ "name": "nobundle", "private": true, "dependencies": { "left-pad": "1.3.0" } }\n',
         'composite/action.yml': comp('- run: ${{ github.action_path }}/dist/run.sh\n  shell: bash\n'), 'composite/run.sh': '#!/bin/sh\necho "DIFF::comp=ran"\n'}
    F['.github/workflows/ci.yml'] = wf('ci', {'bundle': steps('- uses: ./\n'), 'nobundle': steps('- uses: ./nobundle\n'), 'composite': steps('- uses: ./composite\n')})
    write('mp-min-ignoreddist', F)


def genbad():
    ok = 'name: gen\nruns:\n  using: composite\n  steps:\n    - run: echo \"DIFF::gen=ran\"\n      shell: bash\n'
    G = {'good': ok, 'noshell': ok.replace('      shell: bash\n', ''), 'badyaml': 'name: gen: x\n' + ok[10:], 'unknownkey': ok.replace('using: composite', 'using: composite\n  main: x.js'), 'badexpr': ok.replace('ran', '${{ secrets.T }}')}
    F = {'tpl/' + k + '.yml': v for k, v in G.items()}
    J = {k: steps(f'- run: mkdir -p act && cp tpl/{k}.yml act/action.yml      # stands for a generator\n- uses: ./act\n') for k in G}
    J['nothing'] = steps('- run: mkdir -p act\n- uses: ./act\n')
    F['.github/workflows/ci.yml'] = wf('ci', J)
    write('mp-min-genbad', F)


def selfref(state='good'):
    n = 'mp-min-selfref'
    bad = state == 'broken'
    F = {'.lci.yml': 'remote_actions: true\n', '.github/actions/greet/action.yml': comp('- run: test "${{ inputs.who }}" = world && echo "DIFF::greet=hello ${{ inputs.%s }}"\n  shell: bash\n' % 'who', 'inputs: { %s: { default: world } }\n' % ('name' if bad else 'who')),
         '.github/workflows/lib.yml': "name: lib\non:\n  workflow_call: { inputs: { who: { type: string, default: %s } } }\njobs:\n  hello:\n    runs-on: ubuntu-latest\n    timeout-minutes: 3\n    steps:\n      - run: echo \"DIFF::lib=${{ inputs.who }}\"; test -n \"${{ inputs.who }}\"\n" % ("''" if bad else 'world'),
         '.github/workflows/ci.yml': wf('ci', {'action': f'steps:\n  - uses: sankalphs/lci-difftest/.github/actions/greet@fx/{n}\n', 'call': f'runs-on:\nuses: sankalphs/lci-difftest/.github/workflows/lib.yml@fx/{n}\n'}).replace('    runs-on:\n    uses', '    uses')}
    write(n, F)


def selfrefbad():
    selfref('broken')


if __name__ == '__main__':
    for f in sys.argv[1:]:
        globals()[f]()
