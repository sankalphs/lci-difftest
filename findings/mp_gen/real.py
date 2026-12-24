import sys, os, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *


def lock(pkg):
    t = tempfile.mkdtemp()
    open(t + '/package.json', 'w').write(pkg)
    subprocess.run(['npm', 'i', '--package-lock-only', '--no-audit', '--no-fund', '--silent'], cwd=t, check=True)
    return open(t + '/package-lock.json').read()


def template():
    """actions/typescript-action like repository; planted: dist is one commit behind src (input `suffix` unknown to dist)."""
    main = '''import * as core from '@actions/core'
import {wait} from './wait.js'

export async function run(): Promise<void> {
  try {
    const ms = core.getInput('milliseconds', {required: true})
    core.debug(`Waiting ${ms} milliseconds ...`)
    core.startGroup('wait')
    core.info(new Date(0).toISOString())
    await wait(parseInt(ms, 10))
    core.endGroup()
    core.setOutput('time', 'done' + SUFFIX)
    await core.summary.addHeading('Wait').addRaw(`${ms} ms`).write()
  } catch (error) {
    if (error instanceof Error) core.setFailed(error.message)
  }
}
'''
    wait = "export async function wait(ms: number): Promise<string> {\n  return new Promise(resolve => {\n    if (isNaN(ms)) throw new Error('milliseconds is not a number')\n    setTimeout(() => resolve('done!'), ms)\n  })\n}\n"
    pkg = json.dumps({'name': 'wait-action', 'version': '1.0.0', 'private': True, 'type': 'module', 'scripts': {'bundle': "esbuild src/index.ts --bundle --platform=node --target=node24 --format=esm --minify --legal-comments=none --outfile=dist/index.js \"--banner:js=" + REQ.replace("'", "'") + "\"", 'typecheck': 'tsc --noEmit', 'test': 'node --test __tests__/*.test.ts', 'all': 'npm run typecheck && npm test && npm run bundle'},
                      'dependencies': {'@actions/core': '3.0.1'}, 'devDependencies': {'esbuild': '0.28.2', 'typescript': '5.9.3', '@types/node': '24.0.0'}}, indent=2) + '\n'
    F = {'package.json': pkg, 'package-lock.json': lock(pkg), 'src/main.ts': main.replace('SUFFIX', "core.getInput('suffix')"), 'src/wait.ts': wait, 'src/index.ts': "import {run} from './main.js'\n\nrun()\n",
         'tsconfig.json': '{ "compilerOptions": { "target": "ES2022", "module": "NodeNext", "moduleResolution": "NodeNext", "strict": true, "skipLibCheck": true, "types": ["node"], "allowImportingTsExtensions": true }, "include": ["src"] }\n',
         '__tests__/wait.test.ts': "import test from 'node:test'\nimport assert from 'node:assert/strict'\nimport {wait} from '../src/wait.ts'\n\ntest('throws on no number', async () => { await assert.rejects(wait(NaN), /not a number/) })\ntest('waits', async () => { const t = Date.now(); await wait(50); assert.ok(Date.now() - t >= 49) })\n",
         'action.yml': "name: Wait\ndescription: Wait some time\nauthor: me\nbranding: { icon: clock, color: red }\ninputs:\n  milliseconds: { description: time, required: true, default: '1000' }\n  suffix: { description: text after done, default: '!' }\noutputs:\n  time: { description: result }\nruns:\n  using: node24\n  main: dist/index.js\n",
         '.gitattributes': '* text=auto eol=lf\n\ndist/** -diff linguist-generated=true\n', '.gitignore': 'node_modules/\ncoverage/\n', '.node-version': '24\n'}
    old = tempfile.mkdtemp()
    os.makedirs(old + '/src')
    for f, t in (('main.ts', main.replace('SUFFIX', "'!'")), ('wait.ts', wait), ('index.ts', F['src/index.ts'])):
        open(old + '/src/' + f, 'w').write(t)
    os.symlink(os.path.join(NPM, 'new/node_modules'), old + '/node_modules')
    F['dist/index.js'] = subprocess.run([NPM + '/new/node_modules/.bin/esbuild', 'src/index.ts', '--bundle', '--platform=node', '--target=node24', '--format=esm', '--minify', '--legal-comments=none', '--log-level=error', '--banner:js=' + REQ], cwd=old, check=True, capture_output=True).stdout
    F['.github/workflows/check-dist.yml'] = '''# In TypeScript actions, `dist/` is a special directory: check that it is up to date
name: Check Transpiled JavaScript
on:
  push:
    branches: ['**']
  pull_request:
    branches: [main]
permissions:
  contents: read
jobs:
  check-dist:
    name: Check dist/
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: Checkout
        id: checkout
        uses: actions/checkout@v5
      - name: Setup Node.js
        uses: actions/setup-node@v5
        with:
          node-version-file: .node-version
          cache: npm
      - name: Install Dependencies
        id: install
        run: npm ci
      - name: Build dist/ Directory
        id: build
        run: npm run bundle
      - name: Compare Directories
        id: diff
        run: |
          if [ ! -d dist/ ]; then
            echo "Expected dist/ directory does not exist.  See status below:"
            ls -la ./
            exit 1
          fi
          if [ "$(git diff --ignore-space-at-eol --text dist/ | wc -l)" -gt "0" ]; then
            echo "Detected uncommitted changes after build. See status below:"
            git diff --ignore-space-at-eol --text dist/ | grep -c '^[+-]' | sed 's/^/DIFF::lines=/'
            exit 1
          fi
      - if: ${{ failure() && steps.diff.outcome == 'failure' }}
        name: Upload Artifact
        id: upload
        uses: actions/upload-artifact@v5
        with:
          name: dist
          path: dist/
      - if: always()
        run: echo "DIFF::diff=${{ steps.diff.outcome }}|${{ steps.upload.outcome }}|${{ steps.upload.outputs.artifact-id != '' }}|$(git diff --exit-code dist >/dev/null; echo $?)|$(git status --porcelain)"
'''
    F['.github/workflows/ci.yml'] = '''name: Continuous Integration
on: [push, pull_request]
jobs:
  test-typescript:
    name: TypeScript Tests
    runs-on: ubuntu-latest
    timeout-minutes: 5
    strategy: { matrix: { node: [22, 24] } }
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-node@v5
        with: { node-version: '${{ matrix.node }}', cache: npm }
      - run: npm ci
      - run: npm run typecheck
      - run: npm test 2>&1 | grep -E '^. (pass|fail) ' | sed 's/^[^a-z]*/DIFF::tests./; s/ /=/'
  test-action:
    name: GitHub Actions Test (${{ matrix.ms }})
    runs-on: ubuntu-latest
    timeout-minutes: 5
    strategy: { fail-fast: false, matrix: { ms: [10, 'x', ''], include: [{ ms: 20, suffix: '?' }] } }
    steps:
      - uses: actions/checkout@v5
      - name: Test Local Action
        id: test-action
        uses: ./
        continue-on-error: ${{ matrix.ms == 'x' }}
        with:
          milliseconds: ${{ matrix.ms }}
          suffix: ${{ matrix.suffix || '!' }}
      - name: Print Output
        id: output
        run: echo "DIFF::time=${{ steps.test-action.outputs.time }}|${{ steps.test-action.outcome }}|${{ steps.test-action.conclusion }}"
      - name: must fail for a bad input
        if: matrix.ms == 'x' && steps.test-action.outcome != 'failure'
        run: exit 1
      - name: suffix is used
        if: matrix.suffix
        run: test "${{ steps.test-action.outputs.time }}" = "done${{ matrix.suffix }}"
'''
    write('mp-template', F, {'lci_args': ['--isolate']})


def gh():
    src = r'''import * as core from '@actions/core'
import * as github from '@actions/github'
import * as fs from 'node:fs'
const out = (n, v) => console.log(`DIFF::${process.env.K}.${n}=` + (typeof v === 'string' ? v : JSON.stringify(v)))
const tryit = async (n, f) => { try { out(n, (await f()) ?? 'undefined') } catch (e) { out(n, `${e.name}: ${e.status ?? ''} ${String(e.message).split('\n')[0]}`) } }
const c = github.context
out('repo', c.repo); await tryit('issue', () => c.issue); out('ctx', [c.eventName, c.ref, c.job, c.action, c.workflow, c.apiUrl, c.serverUrl, c.graphqlUrl, c.runAttempt, typeof c.runId, typeof c.runNumber, c.sha.length, c.payload.after === c.sha])
out('payload', [c.payload.repository?.full_name, c.payload.repository?.owner?.login, c.payload.repository?.default_branch, c.payload.repository?.html_url, c.payload.sender?.login !== undefined, c.payload.head_commit?.message, c.payload.ref, c.payload.pusher !== undefined, c.payload.repository?.private])
out('keys', Object.keys(c.payload).sort())
const token = core.getInput('token')
out('token', [token.length > 0, (process.env.GITHUB_TOKEN ?? 'unset').length])
await tryit('octokit', () => typeof github.getOctokit(token).rest.repos.get)
await tryit('getrepo', async () => { const o = github.getOctokit(token || 'none', {baseUrl: process.env.GITHUB_API_URL}); const r = await o.rest.repos.getContent({...c.repo, path: 'README.md', ref: 'main'}); return [r.status, r.data.name] })
await tryit('fetch', async () => { const r = await fetch(`${process.env.GITHUB_API_URL}/repos/${process.env.GITHUB_REPOSITORY}/branches/main`, {headers: token ? {authorization: `Bearer ${token}`} : {}}); return [r.status, (await r.json()).name] })
await tryit('raw', async () => { const r = await fetch(`https://raw.githubusercontent.com/${process.env.GITHUB_REPOSITORY}/${process.env.GITHUB_SHA}/marker.txt`); return [r.status, (await r.text()).trim()] })
fs.writeFileSync('m.json', JSON.stringify({problemMatcher: [{owner: 'mp', pattern: [{regexp: '^(.+):(\\d+): (warn|err) (.*)$', file: 1, line: 2, severity: 3, message: 4}]}]}))
core.info('::add-matcher::m.json')
console.log('src/a.js:3: warn from the same step')
await core.summary.addHeading('Report', 2).addTable([[{data: 'f', header: true}, {data: 'n', header: true}], ['a', '1']]).addCodeBlock('x < y', 'js').addList(['a', 'b'], true).addDetails('l', 'c').addImage('u', 'alt', {width: '1'}).addQuote('q', 'c').addLink('t', 'http://x').addBreak().addSeparator().write()
out('sum', fs.readFileSync(process.env.GITHUB_STEP_SUMMARY, 'utf8'))
'''
    F = {'action.yml': "name: gh\ndescription: d\ninputs: { token: { default: '${{ github.token }}' } }\nruns: { using: node24, main: dist/index.mjs }\n", 'src/index.js': src, 'dist/index.mjs': esbuild(src), 'marker.txt': 'marker\n', 'README.md': '# x\n', 'src/a.js': '1\n2\n3\n'}
    F['old/dist/index.js'] = esbuild(src.replace("const out", "async function main() {\nconst out", 1) + '}\nmain()\n', 'old', 'cjs')
    F['old/action.yml'] = F['action.yml'].replace('dist/index.mjs', 'dist/index.js').replace('node24', 'node20')
    F['.github/workflows/ci.yml'] = wf('ci', {k: 'permissions: { contents: read }\nsteps:\n  - uses: actions/checkout@v5\n  - uses: ' + p + '\n    env: { K: ' + k + ' }\n  - run: |\n      echo "src/a.js:2: err from the next step"\n      echo "::remove-matcher owner=mp::"\n      echo "src/a.js:1: err after remove"\n  - uses: ' + p + '\n    env: { K: ' + k + "2 }\n    with: { token: '' }\n" for k, p in (('new', './'), ('old', './old'))})
    write('mp-gh', F, {'lci_args': ['--isolate']})


if __name__ == '__main__':
    for f in sys.argv[1:]:
        globals()[f]()
