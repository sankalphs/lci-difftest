const fs = require('fs');
const get = (n) => (process.env['INPUT_' + n.toUpperCase()] || '').trim();
const who = get('who');
if (!who) { console.log('::error::Input required and not supplied: who'); process.exit(1); }
let msg = Array(Number(get('count'))).fill('hi ' + who).join(' ');
if (get('loud') === 'true') msg = msg.toUpperCase();
fs.appendFileSync(process.env.GITHUB_OUTPUT, `message=${msg}\nloud=${get('loud')}\n`);
fs.appendFileSync(process.env.GITHUB_ENV, `NOTED=${who}\n`);
fs.appendFileSync(process.env.GITHUB_STATE, `who=${who}\n`);
