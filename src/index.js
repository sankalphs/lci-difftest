import * as core from '@actions/core'
import * as cache from '@actions/cache'
import {DefaultArtifactClient} from '@actions/artifact'
import * as glob from '@actions/glob'
import * as exec from '@actions/exec'
import * as io from '@actions/io'
import * as tc from '@actions/tool-cache'
import * as fs from 'node:fs'
import * as path from 'node:path'
const K = core.getInput('k'), mode = core.getInput('mode'), key = core.getInput('key')
const out = (n, v) => console.log(`DIFF::${K}.${n}=` + (typeof v === 'string' ? v : JSON.stringify(v)))
const err = e => `${e.name}: ${String(e.message).split('\n')[0]}`
const tryit = async (n, f) => { try { out(n, (await f()) ?? 'undefined') } catch (e) { out(n, err(e)) } }
const S = '-' + (key.includes('-new-') ? 'new' : 'old')
const art = new DefaultArtifactClient()
const M = {
  async save() {
    fs.mkdirSync('c1/sub', {recursive: true}); fs.writeFileSync('c1/a.txt', 'A'); fs.writeFileSync('c1/sub/b.sh', '#!/bin/sh\n', {mode: 0o755}); fs.symlinkSync('a.txt', 'c1/link'); fs.writeFileSync('c2.log', 'log')
    out('avail', cache.isFeatureAvailable())
    await tryit('save', async () => (await cache.saveCache(['c1', '*.log'], key)) > 0)
    await tryit('saveagain', async () => (await cache.saveCache(['c1', '*.log'], key)) > 0)
    await tryit('savenone', async () => (await cache.saveCache(['nope'], key + '-n')) > 0)
    await tryit('savecomma', async () => (await cache.saveCache(['c1'], 'a,b')) > 0)
    await tryit('savelong', async () => (await cache.saveCache(['c1'], 'x'.repeat(513))) > 0)
    await tryit('saveempty', async () => (await cache.saveCache([], key)) > 0)
    await tryit('samejob', async () => await cache.restoreCache(['c1', '*.log'], key) === key)
    await tryit('lookup', async () => await cache.restoreCache(['c1', '*.log'], key, [], {lookupOnly: true}) === key)
  },
  async restore() {
    await tryit('exact', async () => await cache.restoreCache(['c1', '*.log'], key) === key)
    await tryit('files', async () => [fs.readdirSync('c1').sort(), (fs.statSync('c1/sub/b.sh').mode & 0o777).toString(8), fs.readlinkSync('c1/link'), fs.existsSync('c2.log')])
    await tryit('otherpath', async () => await cache.restoreCache(['c1'], key))
    await tryit('prefix', async () => await cache.restoreCache(['c1', '*.log'], key.slice(0, -3)) === key)
    await tryit('restorekeys', async () => await cache.restoreCache(['c1', '*.log'], 'zz', ['yy', key.slice(0, -5)]) === key)
    await tryit('upper', async () => await cache.restoreCache(['c1', '*.log'], key.toUpperCase()))
    await tryit('miss', async () => await cache.restoreCache(['c1', '*.log'], 'none-' + key))
    await tryit('many', async () => await cache.restoreCache(['c1'], 'a', Array(11).fill('b')))
  },
  async upload() {
    fs.mkdirSync('r/d', {recursive: true}); fs.writeFileSync('r/x.xml', '<x/>'); fs.writeFileSync('r/d/y.txt', 'y'); fs.writeFileSync('r/.hidden', 'h')
    const files = ['r/x.xml', 'r/d/y.txt', 'r/.hidden'].map(f => path.resolve(f))
    await tryit('up', async () => { const r = await art.uploadArtifact('mp-rep' + S, files, 'r', {retentionDays: 1, compressionLevel: 0}); return [typeof r.id, r.size > 0, (r.digest || '').length] })
    await tryit('upagain', async () => (await art.uploadArtifact('mp-rep' + S, files, 'r')).id > 0)
    await tryit('upbadname', async () => (await art.uploadArtifact('a/b', files, 'r')).id > 0)
    await tryit('upnone', async () => (await art.uploadArtifact('mp-none', [], 'r')).id > 0)
    await tryit('upmissing', async () => (await art.uploadArtifact('mp-miss', [path.resolve('r/zz')], 'r')).id > 0)
    await tryit('upoutside', async () => (await art.uploadArtifact('mp-out', files, 'r/d')).id > 0)
    await tryit('up2', async () => (await art.uploadArtifact('mp-two' + S, files.slice(0, 1), 'r')).id > 0)
    await tryit('list', async () => (await art.listArtifacts()).artifacts.map(a => a.name).filter(n => n.startsWith('mp-') && n.endsWith(S)).sort())
    await tryit('del', async () => (await art.deleteArtifact('mp-two' + S)).id > 0)
    await tryit('list2', async () => (await art.listArtifacts({latest: true})).artifacts.map(a => [a.name, a.size > 0, Object.keys(a).sort().join()]).filter(n => n[0].startsWith('mp-') && n[0].endsWith(S)).sort())
    await tryit('getmissing', async () => (await art.getArtifact('nope')))
  },
  async download() {
    await tryit('get', async () => (await art.getArtifact('mp-rep' + S)).artifact.name)
    await tryit('dl', async () => { const a = (await art.getArtifact('mp-rep' + S)).artifact; const r = await art.downloadArtifact(a.id, {path: 'got', expectedHash: a.digest}); return [path.relative('.', r.downloadPath), !!r.digestMismatch, fs.readdirSync('got', {recursive: true}).sort()] })
    await tryit('dlbad', async () => (await art.downloadArtifact(1, {path: 'got'})))
    await tryit('shimart', async () => { const a = (await art.getArtifact('shim-' + S.slice(1))).artifact; await art.downloadArtifact(a.id); return fs.readFileSync('s.txt', 'utf8').trim() })
  },
  async misc() {
    out('hash', await glob.hashFiles('src/**\n!src/x*')); out('hashnone', await glob.hashFiles('zzz'))
    out('glob', (await (await glob.create('src/**/*.js\n!**/x.js\n# c')).glob()).map(f => path.relative('.', f)).sort())
    out('exec', [await exec.exec('bash', ['-c', 'echo out; echo err >&2; exit 3'], {ignoreReturnCode: true}), (await exec.getExecOutput('sh -c "printf %s \\"a b\\""', [], {silent: true})).stdout])
    await tryit('execfail', () => exec.exec('bash -c "exit 4"')); await tryit('execmissing', () => exec.exec('no-such-tool')); await tryit('execstderr', () => exec.exec('bash', ['-c', 'echo x >&2'], {failOnStdErr: true}))
    out('which', [!!(await io.which('git')), await io.which('no-such-tool')]); await tryit('whichreq', () => io.which('no-such-tool', true))
    await io.mkdirP('t/a/b'); fs.writeFileSync('t/a/b/f', '1'); await io.cp('t/a', 't/c', {recursive: true}); await io.mv('t/c', 't/d'); await io.rmRF('t/a'); out('io', fs.readdirSync('t', {recursive: true}).sort())
    out('find0', tc.find('mptool', '1.x')); out('all0', tc.findAllVersions('mptool'))
    fs.mkdirSync('tool'); fs.writeFileSync('tool/mptool', '#!/bin/sh\necho "mptool 1.2.3"\n', {mode: 0o755})
    const d = await tc.cacheDir('tool', 'mptool', '1.2.3'); out('cachedir', path.relative(process.env.RUNNER_TOOL_CACHE, d)); core.addPath(d)
    out('find1', path.relative(process.env.RUNNER_TOOL_CACHE, tc.find('mptool', '1.x'))); out('all1', tc.findAllVersions('mptool'))
    await exec.exec('tar', ['czf', 't.tgz', 'tool']); const x = await tc.extractTar('t.tgz'); out('extract', [path.dirname(x) === process.env.RUNNER_TEMP, fs.readdirSync(x)])
    await tryit('dl404', () => tc.downloadTool('https://raw.githubusercontent.com/sankalphs/lci-difftest/main/none'))
    out('summary', !!process.env.GITHUB_STEP_SUMMARY)
  },
  async found() { out('find', tc.find('mptool', '1.x') !== '') }
}
try { await M[mode]() } catch (e) { core.setFailed(e.stack) }
