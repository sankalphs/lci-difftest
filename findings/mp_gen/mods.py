import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from mins import steps, comp


def mods():
    """Module formats and bundle layouts."""
    F, B = {'package.json': '{ "name": "a", "type": "module" }\n'}, []

    def act(n, files, main='dist/index.js', using='node24', extra=''):
        F[f'{n}/action.yml'] = f'name: {n}\nruns: {{ using: {using}, main: "{main}"{extra} }}\n'
        for p, t in files.items():
            F[f'{n}/{p}'] = t
        B.append(f'- uses: ./{n}\n  id: {n}\n  continue-on-error: true\n- if: always()\n  run: echo "DIFF::{n}.o=${{{{ steps.{n}.outcome }}}}|${{{{ steps.{n}.outputs.x }}}}"\n')

    def log(n, e="'ran'"):
        return f"console.log('DIFF::{n}=' + {e})\n"
    act('cjsinmodule', {'dist/index.js': "const fs = require('fs')\n" + log('cjsinmodule')})
    act('cjsext', {'dist/index.cjs': "const p = require('path')\n" + log('cjsext', 'p.basename(__filename)')}, 'dist/index.cjs')
    act('pkgdist', {'dist/index.js': log('pkgdist', 'typeof require'), 'dist/package.json': '{ "type": "commonjs" }\n'})
    act('esm', {'dist/index.js': "import {readFileSync} from 'node:fs'\nimport d from '../data.json' with { type: 'json' }\nconst x = await Promise.resolve(readFileSync(new URL('../package.json', import.meta.url), 'utf8'))\n" + log('esm', "JSON.parse(x).version + d.a + import.meta.dirname.endsWith('/esm/dist')"), 'package.json': '{ "version": "1.2.3", "type": "module" }\n', 'data.json': '{ "a": 7 }\n'})
    act('chunks', {'dist/index.js': "import('./123.index.js').then(m => " + log('chunks', 'm.v').strip() + ")\nimport('./456.index.js').catch(e => " + log('chunkmiss', 'e.code').strip() + ")\n", 'dist/123.index.js': "export const v = 'chunk'\n"})
    act('asset', {'dist/index.js': "import {readFileSync} from 'node:fs'\nimport {Worker} from 'node:worker_threads'\nconst w = new Worker(new URL('./w.js', import.meta.url)); w.on('message', m => { " + log('asset', "m + readFileSync(new URL('./t.txt', import.meta.url), 'utf8').trim()").strip() + " })\n", 'dist/w.js': "import {parentPort} from 'node:worker_threads'; parentPort.postMessage('worker')\n", 'dist/t.txt': 'asset\n'})
    act('nodemods', {'index.cjs': "const d = require('dep'), s = require('@s/p/sub'); " + log('nodemods', 'd + s'), 'node_modules/dep/package.json': '{ "name": "dep", "main": "lib/m.js" }\n', 'node_modules/dep/lib/m.js': "module.exports = 'dep'\n", 'node_modules/@s/p/package.json': '{ "name": "@s/p", "type": "commonjs", "exports": { "./sub": "./s.js" } }\n', 'node_modules/@s/p/s.js': "module.exports = 'sub'\n"}, 'index.cjs')
    act('noext', {'dist/index.js': log('noext')}, 'dist/index')
    act('maindir', {'dist/index.js': log('maindir')}, 'dist')
    act('mainslash', {'dist/index.js': log('mainslash')}, './dist//index.js')
    act('mainabs', {'dist/index.js': log('mainabs')}, '/dist/index.js')
    act('maints', {'src/index.ts': "const x: string = 'stripped'\n" + log('maints', 'x')}, 'src/index.ts')
    act('mainenum', {'src/index.ts': "enum E { A = 1 }\n" + log('mainenum', 'E.A')}, 'src/index.ts')
    act('mainspace', {'dist dir/in dex.js': log('mainspace')}, 'dist dir/in dex.js')
    act('mainuni', {'dist/ünï.js': log('mainuni')}, 'dist/ünï.js')
    act('shebang', {'dist/index.js': '#!/usr/bin/env node\n' + log('shebang')})
    act('bom', {'dist/index.js': '\ufeff' + log('bom')})
    act('crlf', {'dist/index.js': "const t = `a\r\nb`\r\n" + log('crlf', 't.length').replace('\n', '\r\n')})
    act('empty', {'dist/index.js': ''})
    act('syntax', {'dist/index.js': 'const = 1\n'})
    act('cwd', {'dist/index.js': "import fs from 'node:fs'\n" + log('cwd', "[process.cwd() === process.env.GITHUB_WORKSPACE, process.argv.length, process.argv[1].endsWith('/cwd/dist/index.js'), process.execArgv.length, process.stdin.isTTY === undefined, fs.fstatSync(0).isFile(), process.stdout.isTTY === undefined, process.env.FORCE_COLOR, process.version.split('.')[0]].join()")})
    act('stdin', {'dist/index.js': "let n = 0; process.stdin.on('data', d => { n += d.length }); process.stdin.on('end', () => " + log('stdin', 'n').strip() + ")\n"})
    act('warn', {'dist/index.js': "process.emitWarning('w1', 'DeprecationWarning', 'DEP9'); process.on('warning', w => " + log('warn', 'w.code').strip() + ")\n"})
    act('tla', {'dist/index.js': log('tla') + "await new Promise(() => {})\n"})
    act('sig', {'dist/index.js': log('sig') + "process.kill(process.pid, 'SIGKILL')\n"})
    act('abort', {'dist/index.js': log('abort') + "process.exit(300)\n"})
    act('neg', {'dist/index.js': "process.exitCode = -1\n"})
    act('child', {'dist/index.js': "import {spawnSync} from 'node:child_process'\nconst r = spawnSync('node', ['-p', 'process.version.length > 0'], {encoding: 'utf8'}); " + log('child', "r.stdout.trim() + spawnSync('sh', ['-c', 'echo ::set-output name=x::viachild; echo x=file >> $GITHUB_OUTPUT'], {stdio: 'inherit'}).status")})
    act('gone', {'dist/index.js': "import fs from 'node:fs'\nfs.rmSync(new URL('..', import.meta.url), {recursive: true})\n" + log('gone')})
    act('mainbom', {'dist/index.js': log('mainbom')})
    F['mainbom/action.yml'] = '\ufeff' + F['mainbom/action.yml']
    J = {'mods': steps(''.join(B)), 'opts': steps('- uses: ./cwd\n- uses: ./esm\n', 'env: { NODE_OPTIONS: "--trace-warnings --no-deprecation", NODE_ENV: production, FORCE_COLOR: 1 }\n')}
    F['.github/workflows/ci.yml'] = wf('ci', J)
    write('mp-mods', F, {'lci_args': ['--isolate']})


def minpaths():
    F = {'sub/deep/action.yml': comp('- run: echo "DIFF::deep=ran"\n  shell: bash\n'), 'up/action.yml': comp('- uses: ../sub/deep\n'), 'ok/action.yml': comp('- uses: ./sub/deep\n'), 'in2/action.yml': comp('- uses: .//sub//deep\n')}
    J = {k: steps(f'- uses: {u}\n') for k, u in (('double', './/sub//deep'), ('trailing', './sub/deep/'), ('dots', './sub/../sub/deep'), ('dotdot', './up'), ('inner', './ok'), ('innerdouble', './in2'))}
    F['.github/workflows/ci.yml'] = wf('ci', J)
    write('mp-min-paths', F)


def toolcache(state='good'):
    """setup-type action under development: installs a tool in RUNNER_TOOL_CACHE."""
    src = "echo '#!/bin/sh' > \"$t/mytool\"; echo 'echo mytool 1.0' >> \"$t/mytool\"; chmod +x \"$t/mytool\"" if state == 'good' else "cp \"$GITHUB_ACTION_PATH/not-there/mytool\" \"$t/mytool\""
    js = '''const fs = require('fs'), path = require('path'), {execSync} = require('child_process')
const dir = path.join(process.env.RUNNER_TOOL_CACHE, 'mp-mytool', '1.0.0', 'x64')
if (!fs.existsSync(dir + '.complete')) {
  console.log('DIFF::install=ran')
  fs.mkdirSync(dir, {recursive: true})
  INSTALL
  fs.writeFileSync(dir + '.complete', '')
}
fs.appendFileSync(process.env.GITHUB_PATH, dir + '\\n')
'''.replace('INSTALL', "fs.writeFileSync(dir + '/mytool', '#!/bin/sh\\necho mytool 1.0\\n', {mode: 0o755})" if state == 'good' else "fs.copyFileSync(path.join(__dirname, 'not-there', 'mytool'), dir + '/mytool')")
    F = {'action.yml': 'name: setup-mytool\nruns: { using: node24, main: dist/index.js }\n', 'dist/index.js': js, '.github/workflows/ci.yml': wf('ci', {'test': steps('- uses: ./\n- run: mytool | sed "s/^/DIFF::tool=/"\n')})}
    write('mp-min-toolcache', F, {'lci_args': ['--isolate']})


if __name__ == '__main__':
    for f in sys.argv[1:]:
        globals()[f]()
