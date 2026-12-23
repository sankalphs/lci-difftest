const cp=require('child_process');
console.log('DIFF::post='+cp.spawnSync('pgrep',['-xf','sleep 81.8']).status);
