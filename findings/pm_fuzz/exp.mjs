import * as fs from 'fs'; import * as path from 'path'; import * as crypto from 'crypto'
const [,, ws, casesf, outf, g]=process.argv
const glob=await import(g==='7'?'./g7/node_modules/@actions/glob/lib/glob.js':'./node_modules/@actions/glob/lib/glob.js')
process.chdir(ws)
const lca=(ps)=>{const sp=ps.map(p=>path.normalize(p).split('/'));const min=Math.min(...sp.map(x=>x.length));const c=[];if(ps[0].startsWith('/'))c.push('/');let i=0;while(i<min&&sp.every(x=>x[i]===sp[0][i])){c.push(sp[0][i]);i++}return path.join(...c)}
async function up(p,hid){const gl=await glob.create(p,{followSymbolicLinks:true,implicitDescendants:true,omitBrokenSymbolicLinks:true,excludeHiddenFiles:!hid});const raw=await gl.glob();const f=raw.filter(x=>!fs.statSync(x).isDirectory());if(!f.length)return [];const s=gl.getSearchPaths();let root=s[0];if(s.length>1)root=lca(s);else if(f.length===1&&s[0]===f[0])root=path.dirname(f[0]);return [...new Set(f.map(x=>path.relative(root,x)))].sort()}
async function hash(p){const r=crypto.createHash('sha256');let n=0;const gl=await glob.create(p,{followSymbolicLinks:false});for await(const f of gl.globGenerator()){if(!f.startsWith(ws+'/'))continue;if(fs.statSync(f).isDirectory())continue;r.write(crypto.createHash('sha256').update(fs.readFileSync(f)).digest());n++}r.end();return n?r.digest('hex'):''}
async function ch(p){const gl=await glob.create(p,{implicitDescendants:false});const o=[];for await(const f of gl.globGenerator())o.push(path.relative(ws,f)||'.');return o}
process.stdout.write=((w)=>(s,...a)=>String(s).startsWith('::debug')?true:w.call(process.stdout,s,...a))(process.stdout.write);
const out=[];for(const c of JSON.parse(fs.readFileSync(casesf))){const p=c.replaceAll('$WS',ws);const r={};for(const[k,f]of[['up',()=>up(p,false)],['uph',()=>up(p,true)],['hash',()=>hash(p)],['cache',()=>ch(p)]]){try{r[k]=await f()}catch(e){r[k]='ERR '+e.message.slice(0,90)}}out.push(r)}
fs.writeFileSync(outf,JSON.stringify(out))
