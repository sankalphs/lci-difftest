require('fs').appendFileSync(process.env.GITHUB_STATE, 'pre=' + process.env.INPUT_NAME + '\n'); console.log('DIFF::pre_' + process.env.INPUT_NAME + '=ran');
