const fs = require('fs'), e = process.env;
const p = (k, v) => console.log('DIFF::' + k + '=' + String(v).replace(/\n/g, '|'));
const main = () => {
  p('node.a', JSON.stringify(e['INPUT_A']) + ' ' + JSON.stringify(e['INPUT_B-C']) + ' ' + JSON.stringify(e['INPUT_D']));
  p('node.K', (e.K === undefined ? 'unset' : e.K) + ' ' + (e.GITHUB_ACTION_PATH ? 'ap' : '') + ' ' + process.cwd().replace(e.GITHUB_WORKSPACE, 'W'));
  fs.appendFileSync(e.GITHUB_OUTPUT, 'v<<Q\n' + (e.INPUT_A || 'none') + '\nQ\n');
  fs.appendFileSync(e.GITHUB_ENV, 'MH_NODE=set\n');
  fs.appendFileSync(e.GITHUB_STATE, 's<<Q\n' + (e.INPUT_A || 'none') + '\nQ\n');
};
p('nodepost.s', e.STATE_s + ' ' + (e.K === undefined ? 'unset' : e.K) + ' ' + e.INPUT_A + ' ' + (e.MH_NODE || 'unset') + ' ' + (e.MH_E1 || 'unset'));
