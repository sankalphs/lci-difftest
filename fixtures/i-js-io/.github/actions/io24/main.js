// Local JavaScript action, no npm dependencies.
const fs = require('fs');
const path = require('path');
const e = process.env;
const tag = e.INPUT_TAG || 'x';
const p = (k, v) => console.log(`DIFF::${tag}_${k}=${v}`);
const rel = (x) => path.relative(e.GITHUB_WORKSPACE, x).split(path.sep).join('/');

const keys = Object.keys(e).filter((k) => k.toUpperCase().startsWith('INPUT_')).sort();
p('input_keys', keys.join(','));
for (const k of keys) p('in_' + k.replace(/[^A-Za-z0-9_.-]/g, '_'), JSON.stringify(e[k]));
p('node_major', process.versions.node.split('.')[0]);
p('cwd_is_ws', path.resolve(process.cwd()) === path.resolve(e.GITHUB_WORKSPACE));
p('action_path', e.GITHUB_ACTION_PATH ? rel(e.GITHUB_ACTION_PATH) : 'unset');
p('dirname', rel(__dirname));
p('runner_temp_exists', fs.existsSync(e.RUNNER_TEMP || '/nonexistent'));
p('state_in_main', e.STATE_s1 === undefined ? 'unset' : e.STATE_s1);
p('step_env', e.STEP_ENV === undefined ? 'unset' : e.STEP_ENV);
p('job_env', e.JOB_ENV === undefined ? 'unset' : e.JOB_ENV);
p('wf_env', e.WF_ENV === undefined ? 'unset' : e.WF_ENV);
p('argv_len', process.argv.length);
p('output_file_set', !!e.GITHUB_OUTPUT);
p('state_file_set', !!e.GITHUB_STATE);

fs.appendFileSync(e.GITHUB_OUTPUT, `out1=hello-${tag}\n`);
fs.appendFileSync(e.GITHUB_OUTPUT, 'multi<<EOF\nl1\nl2\nEOF\n');
fs.appendFileSync(e.GITHUB_OUTPUT, 'undeclared=u\n');
fs.appendFileSync(e.GITHUB_STATE, `s1=from-file-${tag}\n`);
console.log(`::save-state name=s2::from-cmd-${tag}`);
fs.appendFileSync(e.GITHUB_STATE, 'Mixed=first\n');
fs.appendFileSync(e.GITHUB_STATE, 'MIXED=second\n');
fs.appendFileSync(e.GITHUB_ENV, `FROM_MAIN_${tag}=yes\n`);
