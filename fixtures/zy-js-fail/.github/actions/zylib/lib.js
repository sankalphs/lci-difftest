const fs = require('fs');
const path = require('path');
function norm(p) {
  try { p = fs.realpathSync(p); } catch (e) { p = path.resolve(p); }
  return process.platform === 'win32' ? p.toLowerCase() : p;
}
module.exports = function (phase, dir) {
  const e = process.env;
  const tag = e.INPUT_TAG || 'notag';
  const k = `${tag}_${phase}`;
  const d = (n, v) => console.log(`DIFF::${k}_${n}=${v}`);
  const of = path.join(e.RUNNER_TEMP, `zy-order-${e.GITHUB_JOB}.txt`);
  fs.appendFileSync(of, `${phase}:${tag}\n`);
  d('seq', fs.readFileSync(of, 'utf8').trim().split(/\r?\n/).join(','));
  d('action', e.GITHUB_ACTION === undefined ? 'unset' : e.GITHUB_ACTION);
  d('actpath', e.GITHUB_ACTION_PATH === undefined ? 'unset' : String(norm(e.GITHUB_ACTION_PATH) === norm(dir)));
  d('cwd_ws', String(norm(process.cwd()) === norm(e.GITHUB_WORKSPACE)));
  const pick = (pre) => Object.keys(e).filter((x) => x.startsWith(pre)).sort()
    .map((x) => `${x}:${JSON.stringify(e[x])}`).join(';');
  d('inputs', pick('INPUT_'));
  d('state', pick('STATE_'));
  d('zyenv', pick('ZY_'));
  d('path', e.PATH.split(path.delimiter).filter((p) => /zy-/.test(p)).map((p) => path.basename(p)).join(','));
  fs.appendFileSync(e.GITHUB_ENV, `ZY_${tag}_${phase}=1\n`);
  const pd = path.join(e.RUNNER_TEMP, `zy-${tag}-${phase}`);
  fs.mkdirSync(pd, { recursive: true });
  fs.appendFileSync(e.GITHUB_PATH, pd + '\n');
  fs.appendFileSync(e.GITHUB_OUTPUT, `${phase}_out=${tag}-${phase}\n`);
  fs.appendFileSync(e.GITHUB_STATE, `${phase}_plain=a=b==c\n${phase}_multi<<ZYEOF\nl1\nl2=x\nZYEOF\n`);
  console.log(`::save-state name=${phase}_cmd::cmd%0Av=1`);
  console.log(`::warning title=zy ${tag}::${k} warn`);
  fs.appendFileSync(e.GITHUB_STEP_SUMMARY, `zy ${k}\n`);
  const fail = (e.INPUT_FAIL || '').split(',');
  if (fail.includes(phase)) {
    console.log(`::error::${k} planted`);
    process.exitCode = 1;
  }
};
