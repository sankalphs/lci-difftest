// a server action that also downloads its tool with @actions/tool-cache
const http=require('http'),fs=require('fs');
const cache=process.env.RUNNER_TOOL_CACHE;   // as in each bundle of @actions/tool-cache
const s=http.createServer((q,r)=>{r.end('up');if(q.url==='/stop')s.close();});
s.listen(38123,'127.0.0.1',()=>console.log('listening'));
