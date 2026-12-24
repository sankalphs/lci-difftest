"""par.py <clone> <mode-args or ''> <names|all> : run the clone under each parent, store results in res/<clone>.<tag>.json"""
import shutil,os,sys,subprocess,json,time,signal,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mz_base import base,D
from mz_coll import coll,runs,diff
clone,tag,args,names=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4:]
C=D+'/work/'+clone
par=dict(l.rstrip('\n').split('\t') for l in open(D+'/parents.txt') if '\t' in l)
par['baseline']='$L'
rf=D+'/res/%s.%s.json'%(clone,tag); os.makedirs(D+'/res',exist_ok=True)
res=json.load(open(rf)) if os.path.exists(rf) else {}
guard=os.environ.get('GUARD','')
lbin=os.environ.get('LBIN') or shutil.which('lci')
if names==['all']: names=['baseline']+[n for n in par if n!='baseline' and n not in res]
for n in names:
    open(D+'/L.conf','w').write('LCLONE=%s LHOME=%s LTMP=%s LARGS=%r LOUT=%s LBIN=%s\n'%(C,D+'/home',D+'/tmp',args,D+'/o.par.json',lbin))
    e=base({'L':D+'/L','V':D+'/tools/venv/bin','J':D+'/tools/js/node_modules/.bin','D':D,'GUARD':guard})
    for f in (D+'/o.par.json',):
        if os.path.exists(f): os.remove(f)
    before=set(runs(C)); t=time.time()
    p=subprocess.Popen(['bash','-c',par[n]],cwd=C,env=e,stdin=subprocess.DEVNULL,stdout=open(D+'/par.log','w'),stderr=subprocess.STDOUT,start_new_session=True)
    try: rc=p.wait(280)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid,signal.SIGTERM); rc='timeout'; p.wait(20)
    rs=runs(C)
    if not rs or rs[-1] in before:
        res[n]={'~norun':open(D+'/par.log').read()[-300:]+(open(D+'/o.par.json').read()[:300] if os.path.exists(D+'/o.par.json') else '')}
    else: res[n]=coll(rs[-1])
    json.dump(res,open(rf,'w'),indent=1)
    dd=diff(res.get('baseline',{}),res[n]); dd=[x for x in dd if not re.search(r'env\.(_|RUNNER_|GITHUB_|LCI_RUN|ACTIONS_)|~norun|env.TMPDIR|path\.',x[0]) and not (' run.env' in x[0] and x[2] is None)]
    print('##',n,'rc',rc,'%.0fs'%(time.time()-t),'NORUN '+res[n]['~norun'] if '~norun' in res[n] else '')
    for k,a,b in dd:
        if ' node.' in k: continue
        print('   ',k,'|',a,'->',b)
    sys.stdout.flush()
