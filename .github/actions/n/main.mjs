// Odd names through real @actions/core 3.0.1, Unicode output, stdio identity.
import tk from '../tk/tk.cjs';
import fs from 'node:fs';
const { core } = tk;
const mode = core.getInput('mode');
const p = (k, v) => console.log(`DIFF::${mode}.${k}=${v}`);
if (mode === 'names') {
  core.exportVariable('TJ A', 'sp');
  core.exportVariable('tj_lower', 'l');
  core.exportVariable('TJ-DASH', 'd');
  core.exportVariable('TJ.DOT', 'dot');
  core.setOutput('a b', 'ab');
  core.setOutput('A-UP', 'up');
  core.setOutput('x.y', 'xy');
  core.addPath('relbin');
  core.addPath('');
  p('done', 'yes');
} else if (mode === 'outeq') {
  core.setOutput('a=b', 'v');
  p('done', 'yes');
} else if (mode === 'envlt') {
  core.exportVariable('L<<T', 'v');
  p('done', 'yes');
} else if (mode === 'stateeq') {
  core.saveState('s=t', 'v');
  p('done', 'yes');
} else if (mode === 'outnl') {
  core.setOutput('n\nm', 'v');
  p('done', 'yes');
} else if (mode === 'io') {
  console.log('DIFF::io.uni=é✓日本');
  process.stderr.write('DIFF::io.uni_err=ü€\n');
  if (process.platform !== 'win32') {
    const a = fs.fstatSync(1);
    const b = fs.fstatSync(2);
    p('same_pipe', String(a.ino === b.ino && a.dev === b.dev));
  }
  core.setCommandEcho(true);
  core.setOutput('echoed', 'e');
  core.setCommandEcho(false);
  p('done', 'yes');
}
