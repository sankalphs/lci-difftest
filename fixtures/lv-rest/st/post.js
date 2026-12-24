const fs = require('fs'), e = process.env, k = e['INPUT_OCTOCAT-EYE-COLOR'];
console.log('DIFF::post-' + k + '=' + [e.STATE_a, e.STATE_b, e['INPUT_NUM-OCTOCATS'], e.GITHUB_ACTION].join('|'));
fs.appendFileSync(e.GITHUB_STATE, 'post' === 'pre' ? 'a=pre-' + k + '\n' : 'b=post-' + k + '\n');
