import os,subprocess,json,re,shutil
MJ=os.environ['MJ']; d=MJ+'/hint'
if os.path.exists(d): shutil.rmtree(d)
os.makedirs(d+'/.github/workflows')
env=dict(os.environ,HOME=os.environ['DT_HOME'])
names=['plain.yml','-x.yml','a b.yml',"it's.yml",'$(echo x).yml','`x`.yml','--json.yml','n\nl.yml','a"b.yml',"q'$x.yml",'~x.yml','=x.yml','{a,b}.yml','%x.yml','ünï.yml','!!x.yml',"b'!x.yml",'t\tb.yml','a\\b.yml',"c\\'d.yml"]
for i,n in enumerate(names):
    open(d+'/.github/workflows/'+n,'w').write('on: push\njobs:\n  t%d:\n    runs-on: ubuntu-latest\n    strategy: {fail-fast: false, matrix: {v: ["a b", "$(x)"]}}\n    steps:\n      - run: |\n          echo DIFF_%d ${{ strategy.job-index }}; exit 3\n'%(i,i))
g=lambda *a: subprocess.run(['git','-C',d,*a],check=True,env=env)
g('init','-q','-b','m');g('add','-A');g('-c','user.name=x','-c','user.email=x@example.invalid','commit','-qm','x')
def lci(*a): 
    p=subprocess.run(['lci',*a],cwd=d,env=env,capture_output=True,text=True,timeout=200); return p
p=lci('run','--json','--no-cache'); r=json.loads(p.stdout)
rd=r['result']['log_dir']; full=json.load(open(rd+'/result.json'))
print(r['error']['message'],len(full['failures']))
for f in full['failures']:
    h=f['hint']
    q=subprocess.run(['bash','-c',h],cwd=d,env=env,capture_output=True,text=True)
    n=re.search(r'\d+',f['job'].split('/')[-1]).group()
    ok=('DIFF_%s %d'%(n,f['leg'])) in q.stdout
    if not ok or q.returncode: print('BAD',repr(f['job']),h,q.returncode,(q.stdout+q.stderr)[:200])
# --job for each key
for n in []:
  i=names.index(n); k=n+'/t%d'%i
  for a in (['run','--job',k],['run','--job='+k],['trace','--job',k],['plan','--job',k]):
    q=lci(*a,'--json')
    try: j=json.loads(q.stdout)
    except Exception: print('nojson',a,q.stdout[:100],q.stderr[:200]); continue
    e=j.get('error')
    if e and e['code']!='run.job_failed': print(a,e['code'],e['message'][:150],e.get('hint'))

print('---- logs')
q=lci('run','--json','--no-cache'); rid=json.loads(q.stdout)['result']['run_id']
for i,n in enumerate(names):
    k=n+'/t%d'%i
    q=lci('logs',k,'--json','--run',rid)
    j=json.loads(q.stdout)
    if not j['ok'] : print(repr(k),j['error']['code'],j['error']['message'][:200],j['error'].get('hint'))
