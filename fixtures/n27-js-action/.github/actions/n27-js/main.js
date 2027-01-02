const fs = require('fs');
const a = (f, t) => fs.appendFileSync(process.env[f], t + '\n');
const v = process.env['INPUT_SOME_KEY'];
a('GITHUB_STATE', 'n=' + process.env.INPUT_LIST.split('\n').filter(Boolean).length);
a('GITHUB_OUTPUT', 'seen=[' + v + ']');
a('GITHUB_OUTPUT', 'json=' + JSON.stringify(Object.keys(process.env).filter(k => k.startsWith('INPUT_')).sort()));
a('GITHUB_ENV', 'EXPORTED=from-js');
if (process.env.INPUT_FAIL === 'true') process.exitCode = 1;
