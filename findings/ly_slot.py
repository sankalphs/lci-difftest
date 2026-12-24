"""python3 ly_slot.py: for each pair A,B with --isolate: A twice (junk left), B, compared with B alone in a new clone"""
import sys,os,shutil,itertools; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ly_drv import *
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FX=os.environ.get('FX','ly-slot'); ARGS=(os.environ.get('ARGS') or '--isolate,--no-cache').split(',')
def mk(n):
    root=f'{D}/w/{n}'; e=env(home=f'w/{n}.h',tmp=f't/{n}'); os.makedirs(root); shutil.copytree(HERE+'/fixtures/'+FX,root+'/r')
    sh('rm -f difftest.json; git init -q -b main . && git remote add origin https://github.com/acme/x.git && git add -A && git commit -qm c0 && echo 1 > n.txt && git add -A && git commit -qm c1',root+'/r',e); return root,e,n
def done(x): 
    for p in (x[0],f'{D}/w/{x[2]}.h',f'{D}/t/{x[2]}'): rm(p)
ref={}
for b in BIN: x=mk('slref'+b); ref[b]=run(b,x[0]+'/r',x[1],*ARGS); done(x); print('ref',b,ref[b]['exit'],ref[b]['legs'],json.dumps(ref[b].get('fail'))[:300] if ref[b].get('fail') else '')
if os.environ.get('SHOW'): print(json.dumps(ref['main']['m'],indent=0))
for a in BIN:
    for b in BIN:
        x=mk(f'sl{a}{b}'); s0=run(a,x[0]+'/r',x[1],*ARGS); 
        sh('echo 2 > n.txt && git commit -qam c2',x[0]+'/r',x[1]) if os.environ.get('COMMIT') else None
        s=run(b,x[0]+'/r',x[1],*ARGS); w=ref[b]; d=[f'{k}: {s["legs"].get(k)} want {v}' for k,v in w['legs'].items() if s['legs'].get(k)!=v]
        d+=[f'{k}: {s["m"].get(k)!r} want {v!r}' for k,v in w['m'].items() if s['m'].get(k)!=v]
        print(a,'->',b,'ok' if not d else 'DIFF\n   '+'\n   '.join(d), json.dumps(s.get('fail'))[:500] if s.get('fail') else ''); done(x)
