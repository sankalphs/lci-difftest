#!/usr/bin/env node
const srt=v=>Array.isArray(v)?v.map(srt):v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,srt(v[k])])):v;
let d=srt(JSON.parse(require('fs').readFileSync(0,'utf8')));
if(process.argv[3]!=='.')d=Object.fromEntries(Object.entries(d).map(([k,v])=>[k,[v.outputs,v.outcome,v.conclusion]]));
console.log(JSON.stringify(d));
