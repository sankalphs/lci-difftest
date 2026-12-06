const e = process.env;
const v = (k) => (e[k] === undefined ? 'unset' : e[k]);
for (const k of ['npm_lifecycle_event', 'npm_package_name', 'npm_package_version', 'CI', 'NODE_ENV',
  'GITHUB_ACTIONS', 'RUNNER_OS', 'npm_command']) {
  console.log(`DIFF::env_${k}=${v(k)}`);
}
console.log(`DIFF::platform=${process.platform}`);
console.log(`DIFF::ua_npm=${(e.npm_config_user_agent || '').split(' ')[0].split('/')[0]}`);
console.log(`DIFF::stdout_tty=${Boolean(process.stdout.isTTY)}`);
console.log(`DIFF::color_level=${v('FORCE_COLOR')}`);
