"""Random workflows (needs, if, matrix, nested calls, concurrency groups) for the scheduler of lci.

python3 -I harness/fuzz_sched.py <new lci> <old lci> <first seed> <count> <scratch folder>

Reports a hang, a crash, a run that ends "cancelled:interrupted" with no interrupt, and, for the seeds without
concurrency groups (every third), a job result that the old lci did not give.
"""
import random,os,sys,subprocess,json,shutil,tempfile,time
new,old,seed0,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
base=sys.argv[5]; env={'PATH':os.environ['PATH'],'HOME':base+'/home','XDG_CACHE_HOME':base+'/home/c','TMPDIR':base+'/t','LANG':'C.UTF-8'}
os.makedirs(base+'/home',exist_ok=True); os.makedirs(base+'/t',exist_ok=True)
IFS=['','','','always()','failure()','!cancelled()','success()','cancelled()']
def conc(r,top=False):
    g=r.choice(['g1','g2','g1','${{ github.workflow }}','g-${{ github.ref }}'])
    s={'group':g}
    if r.random()<.5: s['cancel-in-progress']=r.random()<.7
    elif r.random()<.3: s['queue']='max'
    return s
def jobs(r,files,depth,cc):
    J={}; ids=[f'j{i}' for i in range(r.randint(1,5))]
    for i,x in enumerate(ids):
        j={}
        if i and r.random()<.55: j['needs']=sorted(r.sample(ids[:i],r.randint(1,min(i,2))))
        c=r.choice(IFS)
        if c: j['if']=c
        if cc and r.random()<.35: j['concurrency']=conc(r)
        m=r.random()<.3
        if m:
            j['strategy']={'matrix':{'v':list(range(1,r.randint(2,4)))},'fail-fast':r.random()<.6}
            if r.random()<.4: j['strategy']['max-parallel']=r.randint(1,2)
        if files and depth and r.random()<.4:
            f=r.choice(files)
            if not cc: j.pop('strategy',None)
            j['uses']='./.github/workflows/'+f
        else:
            j['runs-on']='ubuntu-latest'; j['outputs']={'o':'${{ steps.s.outputs.o }}'}
            code='1' if r.random()<.2 else ('$(( ${{ matrix.v }} == 2 ))' if m and r.random()<.4 else '0')
            j['steps']=[{'id':'s','run':f'echo o={x} >> $GITHUB_OUTPUT; sleep 0.0{r.randint(0,5)}; exit {code}'}]
        J[x]=j
    return J
def gen(r,d,cc):
    shutil.rmtree(d,ignore_errors=True); os.makedirs(d+'/.github/workflows'); files=[]
    for k in range(r.randint(0,3)):
        w={'on':{'workflow_call':{'outputs':{'o':{'value':'${{ jobs.j0.outputs.o }}'}}}},'jobs':jobs(r,files,1,cc)}
        if cc and r.random()<.35: w['concurrency']=conc(r)
        json.dump(w,open(f'{d}/.github/workflows/c{k}.yml','w')); files.append(f'c{k}.yml')
    for k in range(r.randint(1,2)):
        w={'on':'push','jobs':jobs(r,files,1,cc)}
        if cc and r.random()<.35: w['concurrency']=conc(r)
        json.dump(w,open(f'{d}/.github/workflows/w{k}.yml','w'))
    for a in (['init','-q','-b','main'],['add','-A'],['-c','user.name=a','-c','user.email=a@example.invalid','commit','-qm','x']): subprocess.run(['git',*a],cwd=d,check=True,env=env)
def run(b,d,p):
    t=time.time()
    try: q=subprocess.run([b,'run','--json','--no-cache','--parallel',str(p)],cwd=d,env=env,capture_output=True,timeout=90)
    except subprocess.TimeoutExpired: return 'HANG',None
    err=q.stderr.decode()
    if 'panic' in err or q.returncode not in (0,1,2,3,4): return f'CRASH {q.returncode} {err[-300:]}',None
    try: r=json.loads(q.stdout)
    except Exception as e: return 'NOJSON '+err[-300:],None
    if not r.get('result'): return 'E '+r['error']['code'],{}
    try: r['result']=json.load(open(r['result']['log_dir']+'/result.json')).get('result') or json.load(open(r['result']['log_dir']+'/result.json'))
    except Exception as e: return 'NOREC '+str(e),None
    return 'ok',r['result']
cnt={}
for i in range(seed0,seed0+n):
    r=random.Random(i); cc=i%3!=0; d=f'{base}/r{i}'; gen(r,d,cc); p=r.choice([1,2,4]); bad=[]
    st,x=run(new,d,p); cnt[st[:14]]=cnt.get(st[:14],0)+1
    if x is None: bad.append(st)
    elif st=='ok':
        for j in x['jobs']:
            if j['status'] not in ('success','failure','cancelled','skipped','unsupported'): bad.append(f"status {j['key']} {j['status']!r}")
            for o in [j]+j['legs']:
                if o['status']=='cancelled' and 'interrupt' in (o.get('reason') or ''): bad.append(f"reason {j['key']} {o.get('reason')!r}")
                cnt[o['status']+':'+(o.get('reason') or '')]=cnt.get(o['status']+':'+(o.get('reason') or ''),0)+1
    if not cc:
        so,y=run(old,d,p)
        f=lambda z:(st,sorted((j['key'],j['status'],j.get('reason'),len(j['legs'])) for j in z['jobs'])) if z else so
        if x is not None and y is not None and st=='ok'==so:
            a,b=f(x)[1],f(y)[1]
            if a!=b: bad.append('DIFF '+str([q for q in zip(b,a) if q[0]!=q[1]][:3]))
        elif st!=so: bad.append(f'DIFF {so} -> {st}')
    if bad: print(i,p,bad[:4],flush=True)
    else: shutil.rmtree(d)
print(cnt)
