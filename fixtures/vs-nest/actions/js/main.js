const fs = require('fs');
const path = require('path');
const e = process.env;
const ap = e.GITHUB_ACTION_PATH === undefined ? 'unset' : path.basename(e.GITHUB_ACTION_PATH);
console.log(`DIFF::js_main_${e.INPUT_WHO}=${e.INPUT_WHO}|${e.GITHUB_ACTION}|${ap}|${e.GITHUB_ACTION_REPOSITORY ?? 'unset'}|${e.GITHUB_ACTION_REF ?? 'unset'}`);
console.log(`DIFF::js_env_${e.INPUT_WHO}=${e.DEEP_L5 ?? 'unset'}|${e.MIXENV ?? 'unset'}`);
fs.appendFileSync(e.GITHUB_OUTPUT, `v=js-${e.INPUT_WHO}\n`);
fs.appendFileSync(e.GITHUB_STATE, `who=${e.INPUT_WHO}\n`);
fs.appendFileSync(e.GITHUB_ENV, `JS_SET=from-js\n`);
