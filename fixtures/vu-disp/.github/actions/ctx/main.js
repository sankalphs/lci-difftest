const { core, github } = require('../tk/tk.cjs');
const p = (k, v) => console.log(`DIFF::${k}=${v}`);
const c = github.context;
const pl = c.payload;
const sortObj = (o) => (o && typeof o === 'object' ? JSON.stringify(Object.keys(o).sort().reduce((a, k) => ((a[k] = o[k]), a), {})) : String(o));
p('l_event', c.eventName);
p('l_ref', c.ref);
p('l_workflow', c.workflow);
p('l_action', c.action);
p('l_job', c.job);
p('l_runAttempt', c.runAttempt);
p('l_issue', JSON.stringify(c.issue));
p('l_keys', JSON.stringify(Object.keys(pl).sort()));
p('l_inputs', sortObj(pl.inputs));
p('l_inputs_types', pl.inputs ? Object.keys(pl.inputs).sort().map((k) => k + ':' + typeof pl.inputs[k]).join(',') : 'none');
p('l_pl_ref', pl.ref);
p('l_pl_workflow', pl.workflow);
p('l_repo', pl.repository && pl.repository.full_name);
p('l_flag_input', JSON.stringify(core.getInput('flag')));
try {
  p('l_flag_bool', core.getBooleanInput('flag'));
} catch (e) {
  p('l_flag_bool', 'err');
}
