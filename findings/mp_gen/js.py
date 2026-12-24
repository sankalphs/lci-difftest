import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

SRC = r'''
import * as core from '@actions/core'
const ALL: Record<string, () => any> = {
  // inputs
  input() { console.log('DIFF::' + process.env.K + '.v=' + JSON.stringify([core.getInput('name'), core.getInput('Name'), core.getInput('my input'), core.getInput('dash-in'), core.getInput('name', {trimWhitespace: false}), core.getInput('nope')])) },
  required() { const v = core.getInput('name', {required: true}); core.setOutput('got', v) },
  bool() { const v = core.getBooleanInput('name'); core.setOutput('got', v) },
  multi() { core.setOutput('got', JSON.stringify([core.getMultilineInput('name'), core.getMultilineInput('name', {trimWhitespace: false})])) },
  // outputs
  outputs() {
    core.setOutput('obj', {a: 1, b: [true, null, 'x']}); core.setOutput('num', 1.50); core.setOutput('nul', null); core.setOutput('undef', undefined)
    core.setOutput('ml', 'l1\nl2\r\n  l3\n'); core.setOutput('empty', ''); core.setOutput('t', true); core.setOutput('uni', 'ü😀\u2028x'); core.setOutput('big', 12345678901234567890n.toString())
    core.setOutput('Got Blank', 'b'); core.setOutput('a.b', 'dot'); core.setOutput('nan', NaN); core.setOutput('date', new Date(0)); core.setOutput('arr', [1, 'two'])
  },
  badname() { core.setOutput('x\ny', '1'); core.setOutput('after', '2') },
  delim() { core.setOutput('d', 'ghadelimiter_x\nEOF\n<<EOF\na=b') },
  // failures
  failmore() { core.setOutput('before', '1'); core.setFailed('planted failure'); core.setOutput('after', '2'); core.info('more work'); core.exportVariable('AFTER_FAIL', 'yes'); core.addPath('/opt/after-fail') },
  failerr() { core.setFailed(new Error('an error object')) },
  failml() { core.setFailed('line 1\nline 2: 50%\r\nend') },
  failempty() { core.setFailed('') },
  reject() { core.setOutput('before', '1'); return Promise.reject(new Error('unhandled one')) },
  rejectstr() { return Promise.reject('just a string') },
  throwsync() { core.setOutput('before', '1'); throw new TypeError('sync throw') },
  exit0() { core.setFailed('failed but exit(0)'); process.exit(0) },
  exitcode() { core.setOutput('before', '1'); process.exitCode = 3 },
  exit7() { process.exit(7) },
  exitcodeoverride() { core.setFailed('x'); process.exitCode = 0 },
  sig() { core.setOutput('before', '1'); process.kill(process.pid, 'SIGTERM'); return new Promise(r => setTimeout(r, 3000)) },
  abort() { process.abort() },
  never() { core.info('waits for ever'); return new Promise(() => {}) },
  flush() { for (let i = 0; i < 3000; i++) process.stdout.write('row ' + i + ' ' + 'x'.repeat(60) + '\n'); console.log('DIFF::' + process.env.K + '=last'); process.exit(0) },
  flushcmd() { process.stdout.write('x'.repeat(300000) + '\n'); core.warning('after the big line'); process.exit(1) },
  noeol() { process.stdout.write('no newline then'); core.error('an error in the middle'); process.stdout.write('tail without eol') },
  later() { setTimeout(() => core.setFailed('late failure'), 300) },
  child() { require('node:child_process').spawn('bash', ['-c', 'sleep 1; echo "DIFF::' + process.env.K + '.v=child"'], {stdio: 'inherit'}) },
  // env and annotations
  envs() { core.exportVariable('E_OBJ', {a: 1}); core.exportVariable('E_ML', 'a\nb\n'); core.exportVariable('E_NUL', null); core.exportVariable('E_NUM', 5); core.exportVariable('GITHUB_SHA', 'fake'); core.exportVariable('CI', 'no'); core.setSecret('sup3rs3cret'); core.info('this is sup3rs3cret'); core.setOutput('sec', 'sup3rs3cret') },
  nodeopts() { core.exportVariable('NODE_OPTIONS', '--no-warnings'); core.exportVariable('RUNNER_OS', 'Fake') },
  annot() { core.notice('n1', {title: 'T: a,b', file: 'src/main.ts', startLine: 3, endLine: 4}); core.warning('w%1\nw2', {title: '50%', file: './src/main.ts', startLine: 1, startColumn: 2, endColumn: 5}); core.error(new Error('e1'), {file: process.env.GITHUB_WORKSPACE + '/src/main.ts', startLine: 2}); core.debug('hidden'); console.log('DIFF::isdebug=' + core.isDebug()) },
  async group() { core.startGroup('G1'); core.info('in'); core.endGroup(); const r = await core.group('G2', async () => { core.info('in2'); return 5 }); console.log('DIFF::group=' + r) },
  async summary() { await core.summary.addHeading('H').addTable([[{data: 'a', header: true}], ['1']]).addRaw('raw', true).write(); console.log('DIFF::sum=' + (await require('node:fs').promises.readFile(process.env.GITHUB_STEP_SUMMARY)).length); await core.summary.addRaw('again').write({overwrite: true}) },
  ctx() {
    const e = process.env
    for (const k of ['GITHUB_ACTION', 'GITHUB_ACTIONS', 'CI', 'GITHUB_JOB', 'GITHUB_EVENT_NAME', 'GITHUB_REF', 'GITHUB_ACTION_REF', 'GITHUB_ACTION_REPOSITORY', 'RUNNER_OS', 'RUNNER_ARCH', 'GITHUB_RUN_ATTEMPT', 'GITHUB_RETENTION_DAYS', 'GITHUB_REF_PROTECTED', 'RUNNER_DEBUG', 'ACTIONS_CACHE_SERVICE_V2', 'ACTIONS_CACHE_MODE', 'NODE_OPTIONS', 'NODE_PATH', 'NODE_ENV', 'RUNNER_ENVIRONMENT', 'INPUT_MODE', 'GITHUB_TOKEN', 'ACTIONS_ID_TOKEN_REQUEST_URL', 'FORCE_COLOR', 'NO_COLOR', 'TERM', 'npm_execpath']) console.log('DIFF::env.' + k + '=' + (k in e ? JSON.stringify(e[k]) : 'unset'))
    for (const k of ['ACTIONS_RUNTIME_URL', 'ACTIONS_RUNTIME_TOKEN', 'ACTIONS_CACHE_URL', 'ACTIONS_RESULTS_URL', 'GITHUB_STATE', 'GITHUB_OUTPUT', 'GITHUB_ACTION_PATH', 'RUNNER_TOOL_CACHE', 'RUNNER_WORKSPACE', 'HOME', 'USER', 'RUNNER_TRACKING_ID', 'RUNNER_USER', 'ACTIONS_STEP_DEBUG', 'ACTIONS_RUNNER_ACTION_ARCHIVE_CACHE']) console.log('DIFF::has.' + k + '=' + !!e[k])
    console.log('DIFF::cwd=' + (process.cwd() === e.GITHUB_WORKSPACE)); console.log('DIFF::argv1=' + process.argv[1].replace(e.GITHUB_WORKSPACE!, 'WS')); console.log('DIFF::major=' + process.version.split('.')[0])
    console.log('DIFF::tty=' + [process.stdin.isTTY, process.stdout.isTTY, process.stderr.isTTY]); console.log('DIFF::inputs=' + Object.keys(e).filter(k => /^INPUT_/.test(k)).sort()); console.log('DIFF::execargv=' + process.execArgv); console.log('DIFF::argv=' + process.argv.length)
    console.log('DIFF::stdin=' + JSON.stringify(require('node:fs').readFileSync(0, 'utf8')))
  },
  async idtoken() { try { await core.getIDToken() } catch (e: any) { console.log('DIFF::idtoken=' + e.message) } },
}
const mode = core.getInput('mode') || 'input'
await0(ALL[mode]())
function await0(p: any) { return p }
'''
ACTION = '''name: toolbox
description: one action, many modes
inputs:
  mode: { description: what to do, required: true }
  name: { description: a value, required: false, default: '' }
  my input: { description: blank in the name, default: 'a default' }
  dash-in: { description: dash }
outputs:
  got: { description: the value }
runs:
  using: USING
  main: dist/index.js
'''
PROBE = '''- if: always()
  env: { S: "${{ toJSON(steps.ID) }}" }
  run: |
    echo "DIFF::ID=$(jq -c . <<<"$S")"
    echo "DIFF::ID.env=${AFTER_FAIL-unset} $(grep -c after-fail <<<"$PATH")"'''


def step(i, mode, w='', coe=True):
    s = [f'- uses: ./', f'  id: {i}']
    if coe:
        s.append('  continue-on-error: true')
    s += ['  env: { K: ' + i + ' }', '  with:', f'    mode: {mode}'] + ['    ' + l for l in w.split('\n') if l]
    return '\n'.join(s) + '\n' + PROBE.replace('ID', i)


def job(steps):
    return 'steps:\n' + '\n'.join('  ' + l for l in ('- uses: actions/checkout@v5\n' + '\n'.join(steps)).split('\n'))


def make(fx, which, fmt, using):
    J = {}
    J['inputs'] = job([
        step('i1', 'input', 'name: "  padded  "'), step('i2', 'input', 'NAME: upper'), step('i3', 'input', 'my_input: underscore\ndash_in: us\nmy-input: d'),
        step('i4', 'input', "my input: ''\nname: |\n  l1\n  l2\n"), step('i5', 'input', 'name: 1.50\ndash-in: 0x10\nmy input: ~'),
        step('i6', 'input', 'name: "${{ github.event_name }}  "\nunknown: 1'),
        step('r1', 'required'), step('r2', 'required', 'name: "   "'), step('r3', 'required', 'nmae: typo'), step('r4', 'required', 'name: ok'),
        step('b1', 'bool', 'name: true'), step('b2', 'bool', 'name: TRUE'), step('b3', 'bool', 'name: "yes"'), step('b4', 'bool', 'name: tRue'), step('b5', 'bool', 'name: 1'), step('b6', 'bool'),
        step('m1', 'multi', 'name: |\n  a\n\n    b  \n  c\n'), step('m2', 'multi', "name: >-\n  a\n  b\n"), step('m3', 'multi', 'name: "a\\r\\nb\\r\\n"')])
    J['outputs'] = job([step('o1', 'outputs'), step('o2', 'badname'), step('o3', 'delim')]) 
    J['fails'] = job([step(m, m) for m in ('failerr', 'failml', 'failempty', 'reject', 'rejectstr', 'throwsync', 'exit0', 'exitcode', 'exit7', 'exitcodeoverride', 'sig', 'abort', 'never', 'later', 'failmore')])
    J['red'] = job([step('failmore', 'failmore', coe=False), '- run: echo never\n', '- if: failure()\n  run: echo "DIFF::jobstatus=${{ job.status }}"'])
    J['io'] = job([step(m, m) for m in ('flush', 'flushcmd', 'noeol', 'child')])
    J['env'] = job([step('annot', 'annot'), step('group', 'group'), step('summary', 'summary'), step('ctx', 'ctx'), step('idtoken', 'idtoken'), step('envs', 'envs'),
                    '- run: echo "DIFF::vars=$E_OBJ|$E_ML|$E_NUL|$E_NUM|$GITHUB_SHA|$CI"', step('nodeopts', 'nodeopts'), '- run: echo "DIFF::opts=${NODE_OPTIONS-unset}|$RUNNER_OS"', '- uses: ./\n  with: { mode: ctx }'])
    files = {'.github/workflows/ci.yml': wf('ci', J), 'action.yml': ACTION.replace('USING', using), 'src/main.ts': SRC, 'dist/index.js': esbuild(SRC, which, fmt),
             'package.json': '{"name":"toolbox","private":true%s}\n' % (',"type":"module"' if fmt == 'esm' else ''), '.gitattributes': '* text=auto eol=lf\n\ndist/** -diff linguist-generated=true\n'}
    return write(fx, files, {'ignore_markers': [r'^env\.GITHUB_REF$']} if 0 else None)


if __name__ == '__main__':
    make('mp-jsnew', 'new', 'esm', 'node24')
    make('mp-jsold', 'old', 'cjs', 'node16')
