const fs=require('fs');console.log('DIFF::n_'+process.env.INPUT_K+'='+JSON.stringify(require('path').basename(__dirname)));fs.appendFileSync(process.env.GITHUB_OUTPUT,'o=ok\n')
