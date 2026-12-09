const fs = require('fs');
const { github, core } = require('../tk/tk.cjs');
const tag = core.getInput('tag');
const pl = github.context.payload;
const keys = ['uj_c1', 'uj_c2', 'uj_job', 'uj_node'];
console.log(`DIFF::${tag}_seen=${keys.filter((k) => k in pl).join(',') || 'none'}`);
core.saveState('tag', tag);
// change the event file from a node action main
const f = process.env.GITHUB_EVENT_PATH;
const t = fs.readFileSync(f, 'utf8');
const i = t.indexOf('{');
fs.writeFileSync(f, t.slice(0, i + 1) + '"uj_node":"yes",' + t.slice(i + 1));
