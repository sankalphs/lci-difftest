const fs = require('fs');
process.stdout.write('::save-state name=fromPre::p1\n');
fs.appendFileSync(process.env.GITHUB_STATE, 'fromPreFile=pf\n');
console.log('DIFF::pre_state_env=' + JSON.stringify(Object.keys(process.env).filter(k => k.toUpperCase().startsWith('STATE_')).sort()));
