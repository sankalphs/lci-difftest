const fs=require('fs');console.log('DIFF::main='+process.env.INPUT_WHO);fs.appendFileSync(process.env.GITHUB_OUTPUT,'o=v'+fs.readFileSync('lib/v.txt','utf8'))
