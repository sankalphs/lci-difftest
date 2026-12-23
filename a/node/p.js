const fs=require('fs');console.log('DIFF::post.list='+fs.readFileSync(process.env.GITHUB_ARTIFACTS_LIST,'utf8'))
