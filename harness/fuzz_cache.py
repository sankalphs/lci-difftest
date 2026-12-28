"""Random workflows for the leg cache and the reruns of lci.

python3 -I harness/fuzz_cache.py <lci> <first seed> <count> <scratch folder>

Each case: a run that fills the cache, a second run, --rerun last, --failed after the flaky jobs work again.
Each must give the job results and outputs of a run without a cache.
"""
import random,os,re,sys,subprocess,json,shutil
new,seed0,n,base=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
env={'PATH':os.environ['PATH'],'HOME':base+'/home','XDG_CACHE_HOME':base+'/home/c','TMPDIR':base+'/t','LANG':'C.UTF-8'}
for x in ('home','t'): os.makedirs(base+'/'+x,exist_ok=True)
IFS=['','','','','always()','failure()','!cancelled()','success()']
def jobs(r,files,flag):
    J={}; ids=[f'j{i}' for i in range(r.randint(2,5))]
    for i,x in enumerate(ids):
        j={}
        if i and r.random()<.65: j['needs']=sorted(r.sample(ids[:i],r.randint(1,min(i,2))))
        c=r.choice(IFS)
        if c: j['if']=c
        if 'needs' in j and r.random()<.2: j['if']=f"needs.{j['needs'][0]}.outputs.o != ''"
        m=r.random()<.35
        if m: j['strategy']={'matrix':{'v':list(range(1,r.randint(2,4)))},'fail-fast':False}
        if files and r.random()<.4: j['uses']='./.github/workflows/'+r.choice(files)
        else:
            j['runs-on']='ubuntu-latest'; j['outputs']={'o':'${{ steps.s.outputs.o }}'}
            q=r.random(); one='${{ matrix.v }} -ne 2 -o ' if m and r.random()<.6 else ''
            end='exit 1' if q<.1 else f'test {one}-e {flag}' if q<.35 else 'true'
            v='-${{ matrix.v }}' if m else ''
            run=('sleep 0.${{ matrix.v }}; ' if m else '')+'echo "o=%s%s[${{ join(needs.*.result) }}|${{ join(needs.*.outputs.o) }}]" >> $GITHUB_OUTPUT; %s'%(x,v,end)
            if m and r.random()<.3: run='[ ${{ matrix.v }} = 3 ] && exit 0; '+run
            j['steps']=[{'id':'s','run':run}]
        J[x]=j
    return J
def gen(r,d,flag):
    shutil.rmtree(d,ignore_errors=True); os.makedirs(d+'/.github/workflows'); files=[]
    for k in range(r.randint(0,2)):
        json.dump({'on':{'workflow_call':{'outputs':{'o':{'value':'${{ jobs.j0.outputs.o }}+${{ jobs.j1.outputs.o }}'}}}},'jobs':jobs(r,files,flag)},open(f'{d}/.github/workflows/c{k}.yml','w')); files.append(f'c{k}.yml')
    json.dump({'on':'push','jobs':jobs(r,files,flag)},open(f'{d}/.github/workflows/w.yml','w'))
    for a in (['init','-q','-b','main'],['add','-A'],['-c','user.name=a','-c','user.email=a@example.invalid','commit','-qm','x']): subprocess.run(['git',*a],cwd=d,check=True,env=env)
cnt={}
def run(d,p,*a):
    q=subprocess.run([new,'run','--json','--parallel',str(p),*a],cwd=d,env=env,capture_output=True,timeout=120)
    err=q.stderr.decode()
    if 'panic' in err or q.returncode not in (0,1,2,3,4): return f'CRASH {q.returncode} {err[-300:]}',None,0
    r=json.loads(q.stdout)
    if not r.get('result'): return r['error']['code'],None,0
    rec=json.load(open(r['result']['log_dir']+'/result.json')); x=rec.get('result') or rec; lo=rec.get('leg_outputs') or {}
    out={}; cached=0
    for j in x['jobs']:
        if j.get('reason') in ('skip:not-selected','not-selected'): continue
        legs={}
        for l in j['legs']:
            cached+=bool(l.get('cached')); legs[l['index']]=(l['status'],'' if p>1 else json.dumps((lo.get(j['key']) or {}).get(str(l['index'])) or {},sort_keys=True))
        out[j['key']]=(j['status'],tuple(sorted(legs.items())) if j['status']!='skipped' else ())
    return 'ok',out,cached
def cmp(what,a,b,sub=False):
    bad=[]
    if sub: # a leg that --failed runs again ends last, so its output counts, as on GitHub
        a,b=({k:eval(re.sub(r'-\d','-N',repr(v))) for k,v in x.items()} for x in (a,b))
    for k in b:
        if k not in a and b[k][0]=='skipped': continue
        if k not in a: bad.append(f'{what}: {k} only there'); continue
        if a[k]!=b[k]: bad.append(f'{what}: {k} want {a[k]} got {b[k]}')
    if not sub: bad+=[f'{what}: {k} missing' for k in a if k not in b]
    return bad
for i in range(seed0,seed0+n):
    r=random.Random(i); d=f'{base}/r{i}'; flag=f'{base}/flag{i}'; gen(r,d,flag); p=1 if i%2 else 4; bad=[]
    if os.path.exists(flag): os.remove(flag)
    def note(k,c): cnt[k]=cnt.get(k,0)+c
    s,want,_=run(d,p,'--no-cache'); note('cases',1)
    if want is None: print(i,s); continue
    s1,a,c=run(d,p); bad+=cmp('first',want,a) if a else [s1]
    s2,b,c=run(d,p); note('cached',c); bad+=cmp('second',want,b) if b else [s2]
    s3,b,c=run(d,p,'--rerun','last'); bad+=cmp('rerun',want,b) if b else [s3]
    if c: bad.append('rerun has cached legs')
    if any(v[0] in('failure','cancelled') for v in want.values()):
        s4,b,c=run(d,p,'--failed'); note('kept',c); bad+=cmp('failed-same',want,b,True) if b else [s4]
        open(flag,'w').close()
        s5,b,c=run(d,p,'--failed'); note('kept',c)
        s6,full,_=run(d,p,'--no-cache')
        if s5=='ok': bad+=cmp('failed-fixed',full,b,True); note('failed-fixed',1); note('selected',len(b))
        else: bad.append('failed: '+s5)
    if bad: print(i,p,bad[:3],flush=True)
    else: shutil.rmtree(d); os.path.exists(flag) and os.remove(flag)
print(cnt)
