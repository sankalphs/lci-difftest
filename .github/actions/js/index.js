const fs = require('fs')
console.log(`DIFF::main=${process.env['INPUT_WHO-TO-GREET']} ${process.env['INPUT_NUM-OCTOCATS']} state ${process.env.STATE_processID} old [${process.env.INPUT_OLD}]`)
fs.appendFileSync(process.env.GITHUB_OUTPUT, 'time=now\n'); fs.appendFileSync(process.env.GITHUB_STATE, 'mainState=m\n')
console.log('DIFF::node=' + process.version.split('.')[0])
