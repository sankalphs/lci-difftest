const fs=require('fs');console.log('DIFF::main-'+process.env.INPUT_WHO+'=1');fs.appendFileSync(process.env.GITHUB_STATE,'w='+process.env.INPUT_WHO+'\n');
