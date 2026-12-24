console.log('DIFF::pre=' + process.env['INPUT_WHO-TO-GREET'] + ' ' + process.env['INPUT_NUM-OCTOCATS']); require('fs').appendFileSync(process.env.GITHUB_STATE, 'processID=12345\n')
