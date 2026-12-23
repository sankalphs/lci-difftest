const fs = require('fs'), f = process.env.RUNNER_TEMP + '/order';
fs.appendFileSync(f, process.env.STATE_name + ',');
console.log('DIFF::post.' + process.env.STATE_name + '=' + fs.readFileSync(f, 'utf8'));
