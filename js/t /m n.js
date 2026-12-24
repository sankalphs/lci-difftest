const fs=require('fs'),path=require('path');
const ap=process.env.GITHUB_ACTION_PATH||'';
console.log('DIFF::'+process.env.INPUT_K+'_js='+JSON.stringify([path.basename(__dirname),process.env.INPUT_K]));
