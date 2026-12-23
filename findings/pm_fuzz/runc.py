import json,sys,subprocess,os,shutil,tarfile,glob
seed,n=sys.argv[1],int(sys.argv[2]); P=os.path.dirname(os.path.abspath(__file__)); LCI=os.environ.get('LCI','lci')
ws=P+'/wc%s'%seed; gd=P+'/gc%s'%seed
for d in(ws,gd): shutil.rmtree(d,ignore_errors=True)
os.makedirs(ws); cf=P+'/cc%s.json'%seed
subprocess.check_call(['python3',P+'/gen.py',seed,str(n),cf]); C=json.load(open(cf))
subprocess.check_call(['bash',P+'/mk.sh'],cwd=ws)
os.remove(ws+'/t/B/broken.txt')  # known difference
env={k:v for k,v in os.environ.items() if not any(x in k for x in('TOKEN','GITHUB_','CLAUDE','SECRET'))}; env['HOME']=os.environ['DT_HOME']
os.makedirs(ws+'/.github/workflows')
sub=lambda c:c.replace('$WS',ws)
st=[{'id':'c%d'%i,'continue-on-error':True,'uses':'actions/cache/save@v5','with':{'key':'c%d'%i,'path':sub(c)}} for i,c in enumerate(C)]
json.dump({'on':'push','jobs':{'j%d'%b:{'runs-on':'ubuntu-latest','steps':st[b:b+200]} for b in range(0,len(st),200)}},open(ws+'/.github/workflows/c.yml','w'))
open(ws+'/.lci.yml','w').write('actions_cache: persist\n')
g=lambda *a: subprocess.check_call(['git','-c','user.name=x','-c','user.email=x@x']+list(a),cwd=ws,stdout=subprocess.DEVNULL)
g('init','-q','--separate-git-dir',gd); g('add','-A'); g('commit','-qm','x')
subprocess.check_call(['node',P+'/exp.mjs',ws,cf,P+'/ec%s.json'%seed,'6'],cwd=P); E=json.load(open(P+'/ec%s.json'%seed))
p=subprocess.run([LCI,'run','--json','--os-policy','strict','--no-cache'],cwd=ws,env=env,capture_output=True,text=True)
r=json.loads(p.stdout); print('lci',p.returncode,(r.get('error') or {}).get('message'))
ix=glob.glob(gd+'/**/actions-cache/index.json',recursive=True)[0]; ents={e['key']:e for e in json.load(open(ix))['entries']}
bad=0
for i,(c,e) in enumerate(zip(C,E)):
    x=e['cache']; got=set()
    if 'c%d'%i in ents:
        for m in tarfile.open(os.path.dirname(ix)+'/entries/'+ents['c%d'%i]['file']): got.add(os.path.normpath(m.name))
    exp=set()
    if not isinstance(x,str):
        for q in x:
            exp.add(os.path.normpath(q)); 
            if os.path.isdir(ws+'/'+q) and not os.path.islink(ws+'/'+q):
                for a,ds,fs in os.walk(ws+'/'+q):
                    for f in ds+fs: exp.add(os.path.relpath(a+'/'+f,ws))
    if exp!=got: bad+=1; print(i,repr(c),str(x)[:60] if isinstance(x,str) else '','\n  EXP-only',sorted(exp-got)[:6],'\n  LCI-only',sorted(got-exp)[:6])
print('cases',len(C),'diffs',bad)
