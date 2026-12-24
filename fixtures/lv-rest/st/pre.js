const fs = require('fs'), e = process.env, k = e['INPUT_OCTOCAT-EYE-COLOR'];
console.log('DIFF::pre-' + k + '=' + [e.STATE_a, e.STATE_b, e['INPUT_NUM-OCTOCATS'], e.GITHUB_ACTION].join('|'));
fs.appendFileSync(e.GITHUB_STATE, 'pre' === 'pre' ? 'a=pre-' + k + '\n' : 'b=pre-' + k + '\n');
