const fs = require('fs');
const path = require('path');
const e = process.env;
const L = e.INPUT_LABEL || 'n';
const out = (k, v) => console.log(`DIFF::${L}.${k}=${v}`);
const has = (k) => (e[k] === undefined ? 'unset' : e[k] === '' ? 'empty' : 'set');
for (const k of ['ACTIONS_RUNTIME_URL', 'ACTIONS_RUNTIME_TOKEN', 'ACTIONS_CACHE_URL', 'ACTIONS_RESULTS_URL',
  'ACTIONS_ID_TOKEN_REQUEST_URL', 'ACTIONS_ID_TOKEN_REQUEST_TOKEN', 'ACTIONS_CACHE_SERVICE_V2',
  'GITHUB_ACTION_REPOSITORY', 'GITHUB_ACTION_REF', 'GITHUB_STATE', 'GITHUB_OUTPUT', 'GITHUB_ENV', 'GITHUB_PATH',
  'GITHUB_STEP_SUMMARY', 'RUNNER_TEMP', 'RUNNER_TOOL_CACHE', 'GITHUB_TOKEN', 'INPUT_LABEL']) {
  out('has.' + k, has(k));
}
out('action', e.GITHUB_ACTION === undefined ? 'unset' : e.GITHUB_ACTION);
const ap = e.GITHUB_ACTION_PATH;
out('ap', ap === undefined ? 'unset' : fs.existsSync(path.join(ap, 'action.yml')) ? 'has_action_yml' : 'other');
out('cwd_eq_ws', path.resolve(process.cwd()).toLowerCase() === path.resolve(e.GITHUB_WORKSPACE || '').toLowerCase());
out('state_exists', !!e.GITHUB_STATE && fs.existsSync(e.GITHUB_STATE));
out('node_major', process.versions.node.split('.')[0] >= 20 ? 'ge20' : 'lt20');
