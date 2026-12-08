const fs=require('fs'),p=require('path').join(__dirname,'action.yml');
fs.writeFileSync(p, fs.readFileSync(p,'utf8').replace('p1.js','p2.js'));
console.log('DIFF::rwp.main=ran');
