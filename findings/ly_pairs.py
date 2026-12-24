"""All ordered pairs of builds on one clone: python3 ly_pairs.py [mode,...] [pair,...]   (see ly_drv.py)"""
import sys,os,json,shutil,itertools,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ly_drv import *
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX=HERE+'/fixtures/ly-mix'
def make(root,e):
    """r: three commits: 1 good, 2 bug in app.txt and pkg (the lock file stays), 3 fix"""
    os.makedirs(root); shutil.copytree(FX,root+'/src')
    sh('''rm -f difftest.json; git init -q -b main . && printf 'good\\n' > app.txt && printf 'good\\n' > lib/v.txt && git add -A && git commit -qm c1 && git tag v1
printf 'bad\\n' > app.txt && git commit -qam c2 && printf 'good\\n' > app.txt && printf 'worse\\n' > lib/v.txt && git commit -qam c3
printf 'good\\n' > lib/v.txt && echo z >> notes.md && git commit -qam c4 && git clone -q --bare . ../o.git''',root+'/src',e)
    return clone(root,'r',e)
def clone(root,n,e):
    sh(f'git clone -q o.git {n} && cd {n} && git config remote.origin.url https://github.com/acme/mix.git && git update-ref -d refs/remotes/origin/main && git symbolic-ref -d refs/remotes/origin/HEAD',root,e)
    return f'{root}/{n}'
MODES={'default':[],'isolate':['--isolate'],'hosted':['--hosted'],'persist':['--isolate','--actions-cache','persist']}
def at(r,c,e): sh(f'git reset -q --hard {c}',r,e)
def cmp(tag,got,want,out):
    d=[]
    if got['exit']!=want['exit']: d.append(f"exit {got['exit']} want {want['exit']}")
    a,b=strip(got),strip(want)
    for k in sorted(set(a)|set(b)):
        if a.get(k)!=b.get(k): d.append(f"{k}: {a.get(k)} want {b.get(k)}")
    for k in sorted(set(got['m'])|set(want['m'])):
        g,w=got['m'].get(k),want['m'].get(k)
        if k.endswith('.left') and got['mode']=='default': continue
        if g!=w and not (g is None and got['legs'].get(k.split('.')[0],'').endswith('*')): d.append(f"{k}: {g!r} want {w!r}")
    if sorted(got.get('gaps',[]))!=sorted(want.get('gaps',[])): d.append(f"gaps {got.get('gaps')} want {want.get('gaps')}")
    if got.get('err') and got['exit'] not in(0,1): d.append('err '+got['err'])
    print('  ',tag,'ok' if not d else 'DIFF '+' | '.join(d),'cached='+','.join(k for k,v in got['legs'].items() if v.endswith('*')),flush=True)
    if d and got.get('fail') and got.get('fail')!=want.get('fail'): print('      ',json.dumps(got.get('fail'))[:900])
    out.append((tag,d))
if __name__=='__main__':
    modes=sys.argv[1].split(',') if len(sys.argv)>1 else list(MODES)
    pairs=[p.split('-') for p in sys.argv[2].split(',')] if len(sys.argv)>2 else list(itertools.permutations(BIN,2))
    for m in modes:
        ref={}
        for a,b in pairs:
            n=f'{m}-{a}-{b}'; root=f'{D}/w/{n}'
            if os.path.exists(root): rm(root)
            tm=f't/{n[:3]}{a}{b}{int(time.time())%100000}'; e=env(home=f'w/{n}.h',tmp=tm); r=make(root,e); out=[]; print(n,flush=True)
            for c in ('v1','v1~0^{commit}'): pass
            C=sh('git rev-list --reverse HEAD',r,e).split()
            def clean(bld,c):
                if (bld,c) not in ref:
                    ro=f'{D}/w/ref-{m}{len(ref)}'; 
                    if os.path.exists(ro): rm(ro)
                    if os.path.exists(ro+'.h'): rm(ro+'.h')
                    e2=env(home=f'w/ref-{m}{len(ref)}.h',tmp=f'{tm}r{len(ref)}'); r2=make(ro,e2); at(r2,C.index(c)-len(C)+1 and f'HEAD~{len(C)-1-C.index(c)}' or 'HEAD',e2)
                    h=e2['HOME']; ref[bld,c]=run(bld,r2,e2,*MODES[m]); rm(ro); rm(h)
                return ref[bld,c]
            for i,(bld,k) in enumerate([(a,0),(b,0),(a,1),(b,1),(b,0),(a,2),(b,2),(b,3),(a,1),(a,3)]):
                at(r,C[k],e); cmp(f'{i} {bld} at c{k+1}',dict(run(bld,r,e,*MODES[m]),mode=m),clean(bld,C[k]),out)
                if i in (1,3,6):
                    for args in (['status','--local','--json'],['logs','test','--json'],['trace','--json'],['cache','info','--json'],['doctor','--json'],['run','--failed','--json']):
                        o=lci(a if args[0]!='run' else a,r,args,e); 
                        if o['exit'] in(10,130) or (o['exit']!=0 and args[0] not in('doctor','run','logs')): print('     ',a,args,o['exit'],json.dumps(o.get('error'))[:400],o['stderr'][:200])
            for p in [root,f'{D}/w/{n}.h',D+'/'+tm]+[D+'/t/'+x for x in os.listdir(D+'/t') if x.startswith(tm[2:]+'r')]: rm(p)
