const fs=require("fs");fs.appendFileSync(process.env.GITHUB_OUTPUT,"dec=1"+String.fromCharCode(10)+"undec=2"+String.fromCharCode(10));console.log("DIFF::"+process.env.XL+".ran_main=yes");
