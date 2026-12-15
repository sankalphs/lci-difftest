import fs from 'node:fs';
import path from 'node:path';
const DIRNAME = import.meta.dirname;

const tag = process.env.QG_TAG || 'x';
const d = (k, v) => console.log(`DIFF::${tag}.${k}=${v}`);
d('major', process.versions.node.split('.')[0]);
d('argc', process.argv.length);
d('execargc', process.execArgv.length);
d('cwd_ws', process.cwd() === process.env.GITHUB_WORKSPACE);
d('dir_rel', path.relative(process.env.GITHUB_WORKSPACE, DIRNAME).split(path.sep).join('/'));
let k = '?';
try { const s = fs.fstatSync(0); k = s.isFIFO() ? 'fifo' : s.isCharacterDevice() ? 'chr' : s.isFile() ? 'file' : s.isSocket() ? 'sock' : 'other'; } catch (e) { k = 'err:' + e.code; }
d('stdin', k);
for (const n of ['RUNNER_TRACKING_ID', 'ACTIONS_RUNTIME_URL', 'ACTIONS_RUNTIME_TOKEN', 'ACTIONS_RESULTS_URL', 'ACTIONS_CACHE_URL',
  'ACTIONS_CACHE_SERVICE_V2', 'ACTIONS_CACHE_MODE', 'ACTIONS_ID_TOKEN_REQUEST_URL', 'ACTIONS_ORCHESTRATION_ID',
  'GITHUB_ACTION_PATH', 'GITHUB_TOKEN', 'NODE_OPTIONS', 'NODE_PATH', 'INIT_CWD', 'npm_config_cache', 'NODE_ENV', 'FORCE_COLOR',
  'GITHUB_ACTION_REPOSITORY', 'GITHUB_ACTION_REF', 'RUNNER_TEMP', 'RUNNER_TOOL_CACHE', 'RUNNER_WORKSPACE', 'GITHUB_STEP_SUMMARY'])
  d('has.' + n, process.env[n] !== undefined);
d('cache_v2', process.env.ACTIONS_CACHE_SERVICE_V2 || '');
d('cache_mode', process.env.ACTIONS_CACHE_MODE || '');
d('tok_parts', (process.env.ACTIONS_RUNTIME_TOKEN || '').split('.').length);
d('track_shape', (process.env.RUNNER_TRACKING_ID || '').replace(/[0-9a-fA-F-]{36}/, 'G'));
d('fc', ['GITHUB_OUTPUT', 'GITHUB_ENV', 'GITHUB_PATH', 'GITHUB_STATE', 'GITHUB_STEP_SUMMARY']
  .map(n => path.basename(process.env[n] || '').replace(/[0-9a-fA-F-]{36}$/, 'G')).join('|'));
d('fc_dir_is_temp', path.dirname(process.env.GITHUB_OUTPUT || '') === path.join(process.env.RUNNER_TEMP || '', '_runner_file_commands'));
d('title', path.basename(process.title).replace(/\.exe$/i, ''));
d('exec_base', path.basename(process.execPath).replace(/\.exe$/i, ''));
d('platform', process.platform);
d('tz_env', process.env.TZ === undefined ? 'unset' : 'set');
d('typeof_require', typeof require);
d('meta_file_base', path.basename(import.meta.filename));
fs.appendFileSync(process.env.GITHUB_STATE, 'k=v1\n');
