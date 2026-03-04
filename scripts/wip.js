// Fails the push when any pushed commit is a work-in-progress commit.
const fs = require('fs');
const ev = JSON.parse(fs.readFileSync(process.env.GITHUB_EVENT_PATH, 'utf8'));
const commits = ev.commits || [];
const wip = commits.filter((c) => /\bWIP\b/.test(c.message));
console.log(`DIFF::node_commits=${commits.length}`);
console.log(`DIFF::node_wip=${wip.length}`);
const files = new Set();
for (const c of commits) for (const k of ['added', 'removed', 'modified']) for (const f of c[k] || []) files.add(`${k}:${f}`);
console.log(`DIFF::node_files=${[...files].sort().join(',')}`);
if (wip.length > 0) {
  console.error(`refusing ${wip.length} WIP commit(s): ${wip.map((c) => c.id.slice(0, 7)).join(' ')}`);
  process.exit(3);
}
