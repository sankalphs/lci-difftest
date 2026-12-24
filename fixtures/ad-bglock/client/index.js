const http=require('http');
const cache=process.env.RUNNER_TOOL_CACHE;   // as in each bundle of @actions/tool-cache
let n=0;
function get(u){http.get('http://127.0.0.1:38123/'+u,r=>{r.on('data',d=>console.log('DIFF::client='+d));r.on('end',()=>{if(u!=='stop')get('stop')});}).on('error',e=>{if(++n<60)setTimeout(()=>get(u),500);else{console.log('DIFF::client=noserver');process.exit(1)}});}
get('');
