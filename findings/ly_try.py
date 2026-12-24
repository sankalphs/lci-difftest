"""python3 ly_try.py <fixture> <build[:+arg,arg]>...  runs builds one after the other on one clone (isolated)"""
import sys,os,shutil; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ly_drv import *
fx,seq=sys.argv[1],sys.argv[2:]; n='try-'+fx+str(os.getpid()); root=f'{D}/w/{n}'
e=env(home=f'w/{n}.h',tmp=f't/{n}',tc=os.environ.get('TC','tc')); os.makedirs(root); shutil.copytree(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/fixtures/'+fx,root+'/r')
sh('rm -f difftest.json; git init -q -b main . && git remote add origin https://github.com/acme/x.git && git add -A && git commit -qm c1',root+'/r',e)
for x in seq:
    if x.startswith('sh='): print(x, sh(x[3:],root+'/r',e,check=False)); continue
    b,_,a=x.partition(':'); s=run(b,root+'/r',e,*[q for q in a.lstrip('+').split(',') if q])
    print(b,a,'exit',s['exit'],s['legs'],s['m'],s.get('gaps'),s.get('err'),s.get('warn')); 
    if s.get('fail'): print('   ',json.dumps(s['fail'])[:700])
if not os.environ.get('KEEP'):
    for p in (root,f'{D}/w/{n}.h',f'{D}/t/{n}'):rm(p)
else: print(root)
