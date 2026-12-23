"""run.py <seed> <n>: n random patterns, upload-artifact and hashFiles of lci against @actions/glob. Needs DT_HOME and, in this folder,
`npm i @actions/glob@0.6.1` and in g7/ `npm i @actions/glob@0.7.0` (copy the folder out of the repo first). CASES=<json list> for fixed patterns."""
import json,sys,subprocess,os,shutil,hashlib
seed,n=sys.argv[1],int(sys.argv[2]); P=os.path.dirname(os.path.abspath(__file__)); LCI=os.environ.get('LCI','lci')
ws=P+'/ws%s'%seed; shutil.rmtree(ws,ignore_errors=True); os.makedirs(ws)
cf=P+'/c%s.json'%seed
if not os.environ.get('CASES'): subprocess.check_call(['python3',P+'/gen.py',seed,str(n),cf])
else: shutil.copy(os.environ['CASES'],cf)
C=json.load(open(cf))
subprocess.check_call(['bash',P+'/mk.sh'],cwd=ws)
env={k:v for k,v in os.environ.items() if not any(x in k for x in('TOKEN','GITHUB_','CLAUDE','SECRET'))}; env['HOME']=os.environ['DT_HOME']
os.makedirs(ws+'/.github/workflows'); W=[]
B=200
def q(s): return json.dumps(s,ensure_ascii=False)
def sub(c): return c.replace('$WS',ws)
for b in range(0,len(C),B):
    st=[]
    for i in range(b,min(b+B,len(C))):
        st.append({'id':'u%d'%i,'continue-on-error':True,'uses':'actions/upload-artifact@v7','with':{'name':'u%d'%i,'path':sub(C[i]),'if-no-files-found':'ignore'}})
        st.append({'id':'h%d'%i,'continue-on-error':True,'uses':'actions/upload-artifact@v7','with':{'name':'h%d'%i,'path':sub(C[i]),'if-no-files-found':'ignore','include-hidden-files':True}})
    json.dump({'on':'push','jobs':{'j':{'runs-on':'ubuntu-latest','steps':st}}},open(ws+'/.github/workflows/up%d.yml'%b,'w'))
    st=[]
    for i in range(b,min(b+B,len(C))):
        pl=', '.join("'"+x.replace("'","''")+"'" for x in sub(C[i]).split('\n'))
        st.append({'id':'s%d'%i,'continue-on-error':True,'env':{'H':'${{ hashFiles(%s) }}'%pl},'run':'echo "H%d=$H"'%i})
    json.dump({'on':'push','jobs':{x['id']:{'runs-on':'ubuntu-latest','steps':[x]} for x in st}},open(ws+'/.github/workflows/ha%d.yml'%b,'w'))
g=lambda *a: subprocess.check_call(['git','-c','user.name=x','-c','user.email=x@x']+list(a),cwd=ws,stdout=subprocess.DEVNULL)
gd=P+'/gd%s'%seed; shutil.rmtree(gd,ignore_errors=True)
g('init','-q','--separate-git-dir',gd); g('add','-A'); g('commit','-qm','x')
subprocess.check_call(['node',P+'/exp.mjs',ws,cf,P+'/e%s.json'%seed,'6'],cwd=P)
E=json.load(open(P+'/e%s.json'%seed))
subprocess.check_call(['node',P+'/exp.mjs',ws,cf,P+'/f%s.json'%seed,'7'],cwd=P)
E7=json.load(open(P+'/f%s.json'%seed))
for i,(a,b) in enumerate(zip(E,E7)):
    for k in a:
        if a[k]!=b[k]: print('G6!=G7',i,k,repr(C[i]),str(a[k])[:80],'|',str(b[k])[:80])
p=subprocess.run([LCI,'run','--json','--os-policy','strict','--no-cache'],cwd=ws,env=env,capture_output=True,text=True)
r=json.loads(p.stdout); res=r.get('result') or {}
ld=res.get('log_dir'); print('lci',p.returncode,r.get('error'),ld)
import glob,re,urllib.parse
logs=''.join(open(f,errors='replace').read() for f in glob.glob(ld+'/**/*.log',recursive=True))
H=dict(re.findall(r'(?m)^(?:\S+Z )?H(\d+)=(.*)$',logs))
art=[d for d in (ld+'/../artifacts',ld+'/artifacts',ld+'/../../artifacts') if os.path.isdir(d)]
print(art)
def tree(name):
    out=None
    for a in art:
        for w in os.listdir(a):
            d=a+'/'+w+'/'+name
            if os.path.isdir(d):
                out=sorted(os.path.relpath(os.path.join(x,f),d) for x,_,fs in os.walk(d) for f in fs)
    return out or []
bad=0
for i,(c,e) in enumerate(zip(C,E)):
    for k,nm in(('up','u%d'%i),('uph','h%d'%i)):
        l=tree(nm); x=e[k]
        if isinstance(x,str): 
            if l: print(i,k,repr(c),'EXP',x,'LCI',l[:6]); bad+=1
        elif sorted(x)!=l: print(i,k,repr(c),'\n   EXP-only',sorted(set(x)-set(l))[:6],'\n   LCI-only',sorted(set(l)-set(x))[:6]); bad+=1
    x=e['hash']; l=H.get(str(i))
    if x.startswith('ERR'):
        if l is not None: print(i,'hash',repr(c),x,'LCI',l[:12]); bad+=1
    elif l!=x: print(i,'hash',repr(c),'EXP',x[:12],'LCI',l and l[:12]); bad+=1
print('cases',len(C),'diffs',bad)
