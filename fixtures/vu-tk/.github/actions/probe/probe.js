const fs = require('fs');
const path = require('path');
const { core, github, glob, exec } = require('../tk/tk.cjs');
const p = (k, v) => console.log(`DIFF::${k}=${v}`);
const ws = process.env.GITHUB_WORKSPACE;
const rel = (f) => path.relative(ws, f).split(path.sep).join('/');

async function ctx() {
  const c = github.context;
  p('ctx_event', c.eventName);
  p('ctx_sha_eq', c.sha === process.env.GITHUB_SHA && c.sha.length === 40);
  p('ctx_ref', c.ref);
  p('ctx_workflow', c.workflow);
  p('ctx_action', c.action);
  p('ctx_job', c.job);
  p('ctx_runAttempt', c.runAttempt);
  p('ctx_types', [typeof c.runNumber, typeof c.runId, Number.isNaN(c.runNumber), Number.isNaN(c.runId)].join(','));
  p('ctx_urls', [c.apiUrl, c.serverUrl, c.graphqlUrl].join(' '));
  p('ctx_repo', JSON.stringify(c.repo));
  p('ctx_issue', JSON.stringify(c.issue));
  const pl = c.payload;
  p('pl_ref', pl.ref);
  p('pl_after_eq', pl.after === c.sha);
  p('pl_head_eq', pl.head_commit && pl.head_commit.id === c.sha);
  p('pl_flags', [pl.created, pl.deleted, pl.forced, pl.base_ref].join(','));
  p('pl_repo', pl.repository && [pl.repository.full_name, pl.repository.name, pl.repository.owner && pl.repository.owner.login].join(','));
  p('orch', process.env.ACTIONS_ORCHESTRATION_ID ? 'set' : 'unset');
  const ok = github.getOctokit('dummy-not-a-token');
  const ua = ok.request.endpoint.DEFAULTS.headers['user-agent'] || '';
  p('ua_orch', ua.includes('actions_orchestration_id/'));
  p('ua_base', ok.request.endpoint.DEFAULTS.baseUrl);
}

async function gitstate() {
  const r = await exec.getExecOutput('git', ['status', '--porcelain=v1', '--untracked-files=all', '--ignored'], { silent: true });
  const lines = r.stdout.split('\n').filter(Boolean).sort();
  p('git_status_n', lines.length);
  p('git_status', JSON.stringify(lines.slice(0, 10)));
  const top = fs.readdirSync(ws).filter((n) => n !== '.git').sort();
  p('ws_top', JSON.stringify(top));
}

function mk() {
  const g = path.join(ws, 'vu-g');
  fs.rmSync(g, { recursive: true, force: true });
  fs.mkdirSync(path.join(g, 'a'), { recursive: true });
  fs.mkdirSync(path.join(g, 'b', 'sub'), { recursive: true });
  fs.writeFileSync(path.join(g, 'a', 'x.txt'), 'x');
  fs.writeFileSync(path.join(g, 'a', '.h'), 'h');
  fs.writeFileSync(path.join(g, 'b', 'y.log'), 'y');
  fs.writeFileSync(path.join(g, 'b', 'sub', 'z.txt'), 'z');
  fs.mkdirSync(path.join(g, '.hd'));
  fs.writeFileSync(path.join(g, '.hd', 'w.txt'), 'w');
  const win = process.platform === 'win32';
  fs.symlinkSync(win ? path.join(g, 'a') : '../vu-g/a', path.join(g, 'ln'), win ? 'junction' : 'dir');
  fs.symlinkSync(win ? path.join(g, 'nowhere') : 'nowhere', path.join(g, 'bad'), win ? 'junction' : 'file');
}

async function list(name, pat, opts) {
  try {
    const gl = await glob.create(pat, opts);
    const r = (await gl.glob()).map(rel).sort();
    p('glob_' + name, JSON.stringify(r));
  } catch (e) {
    p('glob_' + name, 'err:' + e.message.replace(ws, 'WS').split(path.sep).join('/').slice(0, 120));
  }
}

async function globs() {
  mk();
  await list('all', 'vu-g/**');
  await list('nofollow', 'vu-g/**', { followSymbolicLinks: false });
  await list('nobroken', 'vu-g/**', { omitBrokenSymbolicLinks: false });
  await list('flat', 'vu-g/*', { implicitDescendants: false });
  await list('nodirs', 'vu-g/*', { matchDirectories: false });
  await list('neg', 'vu-g/**/*.txt\n!vu-g/b/**');
  await list('nohidden', 'vu-g/**', { excludeHiddenFiles: true });
  await list('dotslash', './vu-g/**/z.txt');
  await list('trail', 'vu-g/b/');
  const h1 = await glob.hashFiles('vu-g/**/*.txt\nvu-g/b/*.log');
  const h2 = await glob.hashFiles('vu-g/**/*.txt', '', { followSymbolicLinks: false });
  const h3 = await glob.hashFiles('vu-g/**', path.join(ws, 'vu-g'));
  p('hash1', h1);
  p('hash2', h2);
  p('hash3', h3);
}

(async () => {
  const mode = core.getInput('mode', { required: true });
  if (mode === 'ctx') await ctx();
  else if (mode === 'git') await gitstate();
  else if (mode === 'glob') await globs();
  else core.setFailed('planted unknown mode ' + mode);
})();
