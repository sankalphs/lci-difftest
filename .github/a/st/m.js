const c=require('child_process'),e=process.env;const r=c.spawnSync('python3',['w.py','x','GITHUB_STATE','K'+e.INPUT_N+'_',e.INPUT_T],{stdio:'inherit'});process.exit(r.status)
