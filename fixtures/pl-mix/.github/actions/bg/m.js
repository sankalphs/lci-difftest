const cp=require('child_process');
cp.spawn('sleep',['81.5'],{detached:true,stdio:'ignore'}).unref();
cp.spawn('sleep',['81.6'],{stdio:'inherit'}).unref();
