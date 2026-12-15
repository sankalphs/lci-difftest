const cp = require('child_process');
const c = cp.spawn(process.execPath, ['-e', "setTimeout(()=>{console.log('::set-output name=late::1');console.log('DIFF::lc.child=1')},2000)"], { stdio: ['ignore', 'inherit', 'inherit'], detached: true });
c.unref();
console.log('DIFF::lc.main=1');
