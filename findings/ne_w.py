"""Helpers of child NE: scratch repositories under $NE/t, lci watch as an event stream, lci run --json."""
import os,subprocess,json,threading,queue,time,signal,shutil,sys
NE=os.environ.get('NE','/tmp/ne'); LCI=os.environ.get('LCI','lci')
def sh(c,cwd,check=True):
    r=subprocess.run(['bash','-ec',c],cwd=cwd,capture_output=True,text=True,errors='replace')
    if check and r.returncode: raise SystemExit('FAIL %s\n%s%s'%(c,r.stdout,r.stderr))
    return r.stdout
def repo(name,files,modes=(),commit=True):
    d=f'{NE}/t/{name}'; assert os.path.realpath(NE).startswith('/tmp/')
    shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
    for p,t in files.items():
        os.makedirs(os.path.dirname(f'{d}/{p}'),exist_ok=True); open(f'{d}/{p}','wb').write(t if isinstance(t,bytes) else t.encode())
    for p in modes: os.chmod(f'{d}/{p}',0o755)
    sh('git init -q -b main',d)
    if commit: sh('git add -A; git commit -qm init',d)
    return d
def write(d,p,t):
    os.makedirs(os.path.dirname(f'{d}/{p}'),exist_ok=True); open(f'{d}/{p}','w').write(t)
class W:
    def __init__(s,d,*a,cwd=None,env=None):
        s.d=d;s.ev=[];s.q=queue.Queue()
        s.p=subprocess.Popen([LCI,'watch','--json','--interval','300',*a],cwd=cwd or d,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True,env=env,errors='replace')
        s.t0=time.time();s.err=[]
        threading.Thread(target=s.rd,daemon=True).start(); threading.Thread(target=lambda:s.err.extend(s.p.stderr),daemon=True).start()
    def rd(s):
        for l in s.p.stdout:
            try: e=json.loads(l)
            except Exception: e={'raw':l}
            e['_t']=round(time.time()-s.t0,2); s.ev.append(e); s.q.put(e)
        s.q.put(None)
    def wait(s,ev,to=20):
        end=time.time()+to
        while time.time()<end:
            try: e=s.q.get(timeout=max(.01,end-time.time()))
            except queue.Empty: return None
            if e is None: return 'EOF'
            if e.get('event')==ev or e.get('type')==ev: return e
        return None
    def quiet(s,t):
        "collect all events for t seconds"
        out=[];end=time.time()+t
        while time.time()<end:
            try: e=s.q.get(timeout=max(.01,end-time.time()))
            except queue.Empty: break
            if e is None: break
            out.append(e)
        return out
    def stop(s,sig=signal.SIGINT,to=15):
        try: s.p.send_signal(sig)
        except Exception: pass
        try: return s.p.wait(to)
        except subprocess.TimeoutExpired: os.killpg(s.p.pid,9); return 'KILLED'
def run(d,*a,to=60):
    r=subprocess.run([LCI,'run','--json',*a],cwd=d,capture_output=True,text=True,timeout=to,errors='replace')
    try: return json.loads(r.stdout)
    except Exception: return {'raw':r.stdout,'err':r.stderr}
def brief(e):
    if e in (None,'EOF'): return e
    e=dict(e); e.pop('schema_version',None);return json.dumps(e)[:600]
