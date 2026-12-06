const fs = require('fs');
const path = require('path');

function diff(k, v) { console.log(`DIFF::${k}=${v}`); }
function out(k, v) { fs.appendFileSync(process.env.GITHUB_OUTPUT, `${k}=${v}\n`); }
function state(k, v) { fs.appendFileSync(process.env.GITHUB_STATE, `${k}=${v}\n`); }

function info(tag) {
  const ap = process.env.GITHUB_ACTION_PATH || '';
  const p = (process.env.INPUT_PREFIX || 'x');
  const t = p + '.' + tag;
  diff(t + '.node_major', process.versions.node.split('.')[0]);
  diff(t + '.action_path_set', ap ? 'yes' : 'no');
  diff(t + '.action_path_base', path.basename(ap));
  diff(t + '.dirname_is_action_path', ap && path.resolve(__dirname) === path.resolve(ap) ? 'yes' : 'no');
  diff(t + '.action_repository', process.env.GITHUB_ACTION_REPOSITORY || '');
  diff(t + '.action_ref', process.env.GITHUB_ACTION_REF || '');
  diff(t + '.cwd_is_workspace', path.resolve(process.cwd()) === path.resolve(process.env.GITHUB_WORKSPACE) ? 'yes' : 'no');
  const ins = Object.keys(process.env).filter(k => k.startsWith('INPUT_')).sort();
  diff(t + '.inputs', ins.map(k => k + ':' + process.env[k]).join(','));
  // Files at the root of the action repository (the action is in a subdir).
  const root = path.resolve(__dirname, '..');
  const names = fs.readdirSync(root).filter(n => n !== '.github').sort();
  diff(t + '.repo_root', names.join(','));
  // Line endings of a text file of the action.
  const txt = fs.readFileSync(path.join(__dirname, 'data.txt'));
  diff(t + '.data_bytes', txt.length);
  diff(t + '.state_in', process.env.STATE_phase || '');
}

module.exports = { diff, out, state, info };
