// Real @actions/core 3.0.1 (bundled in ../tk/tk.cjs) from an ES module action.
import tk from '../tk/tk.cjs';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
const { core } = tk;
const mode = core.getInput('mode');
const p = (k, v) => console.log(`DIFF::${mode}.${k}=${v}`);
const j = (v) => JSON.stringify(v);
const tryv = (f) => { try { return j(f()); } catch (e) { return 'ERR:' + e.message; } };

if (mode === 'inputs') {
  p('s', j(core.getInput('s')));
  p('s_raw', j(core.getInput('s', { trimWhitespace: false })));
  p('missing_req', tryv(() => core.getInput('missing', { required: true })));
  p('missing', tryv(() => core.getInput('missing')));
  p('undeclared', tryv(() => core.getInput('nosuch')));
  p('MiXeD', tryv(() => core.getInput('MiXeD name')));
  p('ml', tryv(() => core.getMultilineInput('ml')));
  p('ml_raw', tryv(() => core.getMultilineInput('ml', { trimWhitespace: false })));
  for (const b of ['b1', 'b2', 'b3', 'b4', 'b5', 'b6']) p(b, tryv(() => core.getBooleanInput(b)));
} else if (mode === 'outs') {
  core.setOutput('obj', { a: 1, b: [1, 'x'] });
  core.setOutput('num', 42.5);
  core.setOutput('ml', 'a\nb\n');
  core.setOutput('nul', null);
  core.setOutput('undef', undefined);
  core.setOutput('bool', false);
  core.exportVariable('TJ_OBJ', { x: [1, 2] });
  core.exportVariable('TJ_NUM', 7);
  core.exportVariable('TJ_ML', 'l1\nl2');
  core.addPath(path.join(process.env.RUNNER_TEMP, 'tj-bin'));
  p('inproc_obj', process.env.TJ_OBJ);
  p('inproc_path0', path.basename(process.env.PATH.split(path.delimiter)[0]));
  core.setSecret('tjsec-' + process.platform);
  console.log('DIFF::outs.sec=tjsec-' + process.platform);
  core.setSecret('tjml1\ntjml2');
  console.log('DIFF::outs.secml=tjml2');
  core.saveState('st', { k: 'v' });
  core.saveState('ml', 'l1\nl2');
  core.saveState('num', 3);
  p('isDebug', core.isDebug());
  p('plat', core.toPlatformPath('a/b\\c').replaceAll('\\', 'BS'));
  p('win', core.toWin32Path('a/b'));
  p('posix', core.toPosixPath('a\\b'));
  try {
    await core.getIDToken();
    p('idtoken', 'ok');
  } catch (e) {
    p('idtoken', 'ERR:' + e.message);
  }
} else if (mode === 'summary') {
  const f = process.env.GITHUB_STEP_SUMMARY;
  await core.summary
    .addHeading('Head', 2)
    .addTable([[{ data: 'a', header: true }, { data: 'b', header: true }], ['1', { data: '2', colspan: '2' }]])
    .addList(['x', 'y'], true)
    .addCodeBlock('let a = 1;', 'js')
    .addDetails('sum', 'body')
    .addLink('l', 'https://example.com')
    .addSeparator()
    .addBreak()
    .addQuote('q', 'https://example.com/c')
    .addImage('i.png', 'alt', { width: '10' })
    .addRaw('raw<&>', true)
    .write();
  const a = fs.readFileSync(f, 'utf8');
  p('len1', a.length);
  p('sha1', crypto.createHash('sha256').update(a).digest('hex').slice(0, 16));
  await core.summary.addRaw('second').write();
  p('len2', fs.readFileSync(f, 'utf8').length);
  await core.summary.addRaw('third').write({ overwrite: true });
  p('after_over', j(fs.readFileSync(f, 'utf8')));
  p('buf_empty', core.summary.isEmptyBuffer());
  await core.summary.clear();
  p('after_clear', j(fs.readFileSync(f, 'utf8')));
} else if (mode === 'annot') {
  core.notice('n1', { title: 'T1', file: 'README.md', startLine: 1, endLine: 2 });
  core.warning(new Error('w1'), { title: 'T2', file: '.github/workflows/core.yml', startLine: 3, startColumn: 2, endColumn: 5 });
  core.error('e1 %, x\ny', { title: 'T3: a,b', file: 'a b.txt', startLine: 4 });
  core.notice('n2');
  p('done', 'yes');
} else if (mode === 'failret') {
  core.setFailed('planned failure');
  p('after', 'yes');
} else if (mode === 'failexit0') {
  core.setFailed('planned failure');
  process.exitCode = 0;
}
