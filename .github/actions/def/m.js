console.log('DIFF::def.main=' + process.env.INPUT_X);
const fs=require('fs'),p=require('path').join(__dirname,'action.yml');
fs.writeFileSync(p, fs.readFileSync(p,'utf8').replace('d1', 'd2'));
