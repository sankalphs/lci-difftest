const fs = require('fs');
const path = require('path');
const { core } = require('../tk/tk.cjs');
const p = (k, v) => console.log(`DIFF::${k}=${v}`);
(async () => {
  const tag = core.getInput('tag');
  const other = core.getInput('other');
  const parts = (process.env.PATH || '').split(path.delimiter);
  const has = (n) => parts.some((e) => e.endsWith(n));
  p(`post_${tag}_state`, core.getState('st'));
  p(`post_${tag}_state_ml`, JSON.stringify(core.getState('ml')));
  p(`post_${tag}_state_pst`, JSON.stringify(core.getState('pst')));
  p(`post_${tag}_input_other`, other);
  p(`post_${tag}_mainenv_self`, process.env['VU_MAINENV_' + tag] ?? 'unset');
  p(`post_${tag}_mainenv_other`, process.env['VU_MAINENV_' + other] ?? 'unset');
  p(`post_${tag}_postenv_other`, process.env['VU_POSTENV_' + other] ?? 'unset');
  p(`post_${tag}_runenv`, process.env.VU_RUNENV ?? 'unset');
  p(`post_${tag}_mainpath_other`, has('vu-mp-' + other));
  p(`post_${tag}_postpath_other`, has('vu-pp-' + other));
  p(`post_${tag}_runpath`, has('vu-runpath'));
  p(`post_${tag}_postsec_other`, 'vupostsecret' + other);
  p(`post_${tag}_mainsec_self`, 'vumainsecret' + tag);
  p(`post_${tag}_runsec`, 'vurunsecret');
  const files = ['GITHUB_OUTPUT', 'GITHUB_ENV', 'GITHUB_PATH', 'GITHUB_STATE', 'GITHUB_STEP_SUMMARY'].map((k) => {
    const f = process.env[k];
    if (!f) return k + ':unset';
    return k + ':' + (fs.existsSync(f) ? fs.statSync(f).size : 'nofile');
  });
  p(`post_${tag}_files`, files.join(','));
  p(`post_${tag}_action`, process.env.GITHUB_ACTION);
  try {
    await core.summary.addRaw('post ' + tag).write();
    p(`post_${tag}_summary`, 'ok');
  } catch (e) {
    p(`post_${tag}_summary`, 'err');
  }
  core.exportVariable('VU_POSTENV_' + tag, 'p' + tag);
  core.addPath(path.join(process.env.RUNNER_TEMP, 'vu-pp-' + tag));
  core.saveState('pst', 'post-' + tag);
  core.setOutput('po', 'post-' + tag);
  core.setSecret('vupostsecret' + tag);
  core.notice('post notice ' + tag, { title: 'T' + tag });
  p(`post_${tag}_postsec_self_after`, 'vupostsecret' + tag);
})();
