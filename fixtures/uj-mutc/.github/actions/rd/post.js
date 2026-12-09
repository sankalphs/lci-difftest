const fs = require('fs');
const { core } = require('../tk/tk.cjs');
const tag = core.getState('tag');
const t = fs.readFileSync(process.env.GITHUB_EVENT_PATH, 'utf8');
const keys = ['uj_c1', 'uj_c2', 'uj_job', 'uj_node'];
console.log(`DIFF::${tag}post_seen=${keys.filter((k) => t.includes(`"${k}"`)).join(',') || 'none'}`);
