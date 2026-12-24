"""Random edits with odd names; --isolate leg tree against the working tree (untracked, not ignored + tracked)."""
import os,random,subprocess,json,shutil,sys,hashlib,stat
MJ=os.environ['MJ']; seed=int(sys.argv[1]); N=int(sys.argv[2]); R=random.Random(seed)
d='%s/fz%d'%(MJ,seed)
if os.path.exists(d): shutil.rmtree(d)
os.makedirs(d+'/.github/workflows')
env=dict(os.environ,HOME=os.environ['DT_HOME'])
g=lambda *a: subprocess.run(['git','-C',d,*a],check=True,env=env,capture_output=True)
NM=['a','A','b c',' x','y ','-f','q"q',"s's",'n\nl','t\tb','\u00e9','e\u0301','st*r','[z]','b\\s','c:d','#h','!e','~t','$(x)','%25','\U0001f600','.h','.gitkeep2','a.log','ign','z\x1b[1m','r\r','dir','Dir','...','{a,b}','x;y','\u2028','k=v']
tree='''import os,stat,hashlib,json,sys
r={}
for a,b,c in os.walk('.'):
    if a=='.': b[:]=[x for x in b if x!='.git']
    for x in c+[x for x in b if os.path.islink(os.path.join(a,x))]:
        p=os.path.join(a,x); s=os.lstat(p)
        r[p]='L'+os.readlink(p) if stat.S_ISLNK(s.st_mode) else ('F%d '%bool(s.st_mode&0o100))+hashlib.md5(open(p,'rb').read()).hexdigest()
open(sys.argv[1],'w').write(json.dumps(r))
'''
open(d+'/tree.py','w').write(tree)
open(d+'/.gitignore','w').write('*.log\nign/\n')
open(d+'/.github/workflows/c.yml','w').write('on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: python3 tree.py "$OUTF" && git status --porcelain -z > "$OUTF.st"\n')
g('init','-q','-b','m'); 
def rp(): return '/'.join(R.choice(NM) for _ in range(R.choice([1,1,2,2,3])))
def files():
    o=[]
    for a,b,c in os.walk(d):
        if a==d: b[:]=[x for x in b if x not in('.git','.github')]
        o+=[os.path.join(a,x) for x in c+[x for x in b if os.path.islink(os.path.join(a,x))]]
    return [x for x in sorted(o) if x not in (d+'/tree.py',d+'/.gitignore')]
def inside(p): return os.path.realpath(os.path.dirname(p)).startswith(d)
ops=[]
def op():
    k=R.choice(['new','new','new','edit','rm','mv','x','ln','commit','add','rmdir','case','rmcached'])
    F=files()
    try:
        if k=='new':
            p=d+'/'+rp()
            if not inside(p) and os.path.exists(os.path.dirname(p)): return
            os.makedirs(os.path.dirname(p),exist_ok=True)
            if os.path.islink(p) or os.path.isdir(p): return
            open(p,'w').write(str(R.random())); ops.append((k,p[len(d):]))
        elif k in('commit','add'):
            if k=='commit' and R.random()<.5: g('add','-A')
            elif k=='add': 
                if F: g('add','-f' if R.random()<.2 else '-A','--',':(literal)'+R.choice(F)[len(d)+1:])
            if k=='commit': g('-c','user.name=x','-c','user.email=x@example.invalid','commit','-qm','c','--allow-empty')
            ops.append((k,))
        elif F:
            p=R.choice(F)
            if not inside(p): return
            ops.append((k,p[len(d):]))
            if k=='edit' and not os.path.islink(p): open(p,'a').write('e%f'%R.random())
            elif k=='rm': os.unlink(p)
            elif k=='mv':
                q=d+'/'+rp()
                if os.path.lexists(q): return
                os.makedirs(os.path.dirname(q),exist_ok=True); os.rename(p,q); ops[-1]+=(q[len(d):],)
            elif k=='x' and not os.path.islink(p): os.chmod(p,os.stat(p).st_mode^0o111)
            elif k=='ln':
                os.unlink(p); os.symlink(R.choice(['a','../b c','nope','.','n\nl','\u00e9']),p)
            elif k=='rmdir':
                q=os.path.dirname(p)
                if q!=d and os.path.realpath(q).startswith(d+'/'): shutil.rmtree(q); open(q,'w').write('was dir') if R.random()<.5 else None
            elif k=='case':
                b=os.path.basename(p); q=os.path.join(os.path.dirname(p),b.swapcase())
                if not os.path.lexists(q): os.rename(p,q)
            elif k=='rmcached': g('rm','-q','--cached','--ignore-unmatch','--',':(literal)'+p[len(d)+1:])
    except (OSError,subprocess.CalledProcessError) as e: ops.append(('err',repr(e)[:80], getattr(e,'stderr',b'')))
g('add','-A'); g('-c','user.name=x','-c','user.email=x@example.invalid','commit','-qm','c0')
def want():
    ls=subprocess.run(['git','-C',d,'ls-files','-z','-c','-o','--exclude-standard'],env=env,capture_output=True).stdout.decode('utf-8','surrogateescape').split('\0')
    r={}
    for f in ls:
        p=d+'/'+f
        if not f or not os.path.lexists(p) : continue
        s=os.lstat(p)
        if stat.S_ISDIR(s.st_mode): continue
        if os.path.realpath(os.path.dirname(p))!=os.path.normpath(os.path.dirname(p)): continue
        if '/.git/' in p: continue
        r['./'+f]='L'+os.readlink(p) if stat.S_ISLNK(s.st_mode) else ('F%d '%bool(s.st_mode&0o100))+hashlib.md5(open(p,'rb').read()).hexdigest()
    return r
bad=0
for i in range(N):
    n0=len(ops)
    for _ in range(R.randint(1,8)): op()
    of=MJ+'/tmp/of%d'%seed
    if os.path.exists(of): os.unlink(of)
    p=subprocess.run(['lci','run','--isolate','--json','--no-cache'],cwd=d,env=dict(env,OUTF=of),capture_output=True,text=True,timeout=100)
    j=json.loads(p.stdout)
    if not j['ok']: print(seed,i,'FAIL',j['error'],json.dumps(j['result'].get('failures') if j.get('result') else '')[:600]); bad+=1
    else:
        a=json.load(open(of)); b=want()
        if a!=b:
            bad+=1
            print(seed,i,'DIFF leg-only',{k:v for k,v in a.items() if b.get(k)!=v},'want',{k:v for k,v in b.items() if a.get(k)!=v})
    if bad: print('ops',ops[n0:]); print('warn',(j.get('result') or {}).get('warnings')); break
print(seed,'steps',i+1,'bad',bad)
