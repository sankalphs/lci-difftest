import tk from '../tk/tk.cjs';
import path from 'node:path';
const { core } = tk;
const mode = core.getInput('mode');
if (mode === 'outs') {
  const p = (k, v) => console.log(`DIFF::post.${k}=${v}`);
  p('st', core.getState('st'));
  p('ml', JSON.stringify(core.getState('ml')));
  p('num', core.getState('num'));
  p('none', JSON.stringify(core.getState('none')));
  p('obj', process.env.TJ_OBJ);
  p('path0', path.basename(process.env.PATH.split(path.delimiter)[0]));
  p('sec', 'tjsec-' + process.platform);
}
