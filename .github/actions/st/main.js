const fs = require('fs');
const st = Object.keys(process.env).filter(k => k.toUpperCase().startsWith('STATE_')).sort();
console.log('DIFF::main_state=' + JSON.stringify(st.map(k => [k, process.env[k]])));
process.stdout.write('::save-state name=Mixed::cmd1\n');
fs.appendFileSync(process.env.GITHUB_STATE, 'mixed=file2\nmulti<<EOF\nl1\nl2\nEOF\nempty=\nfromPre=over\nwith space=s\n');
process.stdout.write('::save-state name=late::cmdlate\n');
process.stdout.write('::save-state name=late::cmdlate2\n');
process.stdout.write('::save-state::noname\n');
process.stdout.write('::set-output name=o::' + (process.env['INPUT_TAG'] || '') + '\n');
