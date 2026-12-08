const path = require('path');
const { core } = require('../tk/tk.cjs');
const p = (k, v) => console.log(`DIFF::${k}=${v}`);
const tag = core.getInput('tag');
const other = core.getInput('other');
core.saveState('st', 'main-' + tag);
core.saveState('ml', 'l1\nl2');
core.setSecret('vumainsecret' + tag);
core.exportVariable('VU_MAINENV_' + tag, 'm' + tag);
core.addPath(path.join(process.env.RUNNER_TEMP, 'vu-mp-' + tag));
core.setOutput('mo', 'main-' + tag);
p(`main_${tag}_postsec_other`, 'vupostsecret' + other);
p(`main_${tag}_mainsec_self`, 'vumainsecret' + tag);
if (core.getInput('fail') === 'yes') {
  core.setFailed('planted main failure ' + tag);
}
