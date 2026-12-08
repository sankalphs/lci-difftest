const fs=require('fs'),p=require('path').join(__dirname,'action.yml');
fs.writeFileSync(p, fs.readFileSync(p,'utf8').replace('  post: p.js\n', ''));
