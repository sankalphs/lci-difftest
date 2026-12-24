"""ly_kill.py: A is killed (SIGKILL to its own process group) in a step; then B runs and reads the state; then a build of batch 13 runs"""
import sys,os,shutil,signal,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ly_drv import *
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for args in ([],['--isolate']):
  for a in BIN:
    for b in BIN:
        n=f'kl{a}{b}'; root=f'{D}/w/{n}'; e=env(home=f'w/{n}.h',tmp=f't/{n}'); os.makedirs(root); r=root+'/r'; shutil.copytree(HERE+'/fixtures/ly-kill',r)
        sh('git init -q -b main . && git remote add origin https://github.com/acme/x.git && git add -A && git commit -qm c0; echo left >> .git/info/exclude',r,e)
        s0=run(a,r,e,*args)
        p=subprocess.Popen([BIN[a],'run','--json','--no-cache',*args],cwd=r,env=dict(e,LY_SLEEP='20'),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True); time.sleep(2.5)
        os.killpg(p.pid,signal.SIGKILL); p.wait()
        cfg=lambda: sh('git config --global ly.x',r,e,check=False)
        c0=cfg(); st=lci(b,r,['status','--local','--json'],e); lg=lci(b,r,['logs','a','--json'],e); f=run(b,r,e,'--failed',*args); s=run(b,r,e,'--no-cache',*args); c1=cfg(); s2=run('b13',r,e,'--no-cache',*args)
        print(args,a,'killed ->',b,'| global after kill',repr(c0),'status',st['exit'],(st.get('error') or {}).get('code'),'logs',lg['exit'],(lg.get('error') or {}).get('code'),'--failed',f['exit'],(f.get('err')or '')[:60],'| run',s['exit'],s['legs'],s['m'],'global',repr(c1),'| b13',s2['exit'],s2['m'],repr(cfg()))
        for q in (root,f'{D}/w/{n}.h',f'{D}/t/{n}'): rm(q)
