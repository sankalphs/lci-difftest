const { github, core } = require('../tk/tk.cjs');
const tag = core.getState('tag') + 'post';
const c = github.context;
const p = (k, v) => console.log(`DIFF::${tag}_${k}=${v}`);
p('action', c.action);
p('job', c.job);
p('pl_after_eq', c.payload.after === c.sha);
p('pl_mut', c.payload.uj_added === undefined ? 'none' : c.payload.uj_added);
