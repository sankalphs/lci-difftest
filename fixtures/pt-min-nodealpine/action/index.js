require('fs').appendFileSync(process.env.GITHUB_OUTPUT, 'o=' + process.env.INPUT_X + '\n'); console.log('DIFF::action=ran');
