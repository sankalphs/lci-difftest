"""python3 ly_both.py <fixture> <build A> <build B> [args]: B starts 3 s after A on another clone, same home; A sleeps LY_SLEEP"""
import sys,os,shutil,threading,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ly_drv import *
fx,a,b=sys.argv[1:4]; args=[x for x in sys.argv[4:]]; n='both-'+str(os.getpid()); root=f'{D}/w/{n}'
e=env(home=f'w/{n}.h',tmp=f't/{n}'); os.makedirs(root); src=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/fixtures/'+fx
same=os.environ.get('SAME')
for r in ('r1','r2'):
    shutil.copytree(src,f'{root}/{r}'); sh('rm -f difftest.json; git init -q -b main . && git remote add origin https://github.com/acme/x.git && git add -A && git commit -qm c1',f'{root}/{r}',e)
if not os.environ.get('COLD'): s=run(a,root+'/r1',e,'--no-cache',*args); print('warm',a,s['legs'])
res={}
t=threading.Thread(target=lambda:res.update(a=run(a,root+'/r1',dict(e,LY_SLEEP=os.environ.get('ASLEEP','12')),'--no-cache',*args))); t.start(); time.sleep(4)
res['b']=run(b,root+('/r1' if same else '/r2'),dict(e,LY_SLEEP='1'),'--no-cache',*args); print('B',b,res['b']['exit'],res['b']['legs'],res['b']['m'],res['b'].get('err')); t.join()
print('A',a,res['a']['exit'],res['a']['legs'],res['a']['m'],json.dumps(res['a'].get('fail')),res['a'].get('err'),res['a']['j'].get('stderr','')[-300:])
if not os.environ.get('KEEP'):
    for p in (root,f'{D}/w/{n}.h',f'{D}/t/{n}'):rm(p)
