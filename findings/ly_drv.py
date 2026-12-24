"""LY: two builds of lci on one clone, one home, one temp folder and one tool cache.
Library and command line. Needs LY_BINS (folder with bin-5b2d0a9/lci, bin-e0abca6/lci, bin-batch13/lci) and
LY_WORK (own work folder); stops when one is empty."""
import json,os,re,shutil,subprocess,sys,time
S=os.environ.get('LY_BINS') or sys.exit('LY_BINS is empty'); D=os.environ.get('LY_WORK') or sys.exit('LY_WORK is empty')
BIN={'old':S+'/bin-5b2d0a9/lci','main':S+'/bin-e0abca6/lci','b13':S+'/bin-batch13/lci'}
if os.path.exists(S+'/bin-138b83f2/lci') and os.environ.get('LY_138'): BIN['138']=S+'/bin-138b83f2/lci'
SCRUB=re.compile(r'TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_KEY|ASKPASS|^CLAUDE|^AI_AGENT$|^CCR_|^ANTHROPIC|^AWS_|^GH_|^GITHUB_|^GIT_|^LCI_',re.I)
MARK=re.compile(r'^DIFF::([^=]+)=(.*)$')
def env(home='home',tmp='t',tc='tc',**kw):
    e={k:v for k,v in os.environ.items() if not SCRUB.search(k)}
    h=f'{D}/{home}'; t=f'{D}/{tmp}'
    for p in (h,t,h+'/.cache'): os.makedirs(p,exist_ok=True)
    e.update(HOME=h,XDG_CACHE_HOME=h+'/.cache',XDG_CONFIG_HOME=h+'/.config',TMPDIR=t,LCI_TOOL_CACHE=f'{D}/{tc}',RUSTUP_HOME=D+'/ru',CARGO_HOME=D+'/ca',LANG='C.UTF-8')
    e.update(kw)
    if not os.path.exists(h+'/.gitconfig'):
        open(h+'/.gitconfig','w').write('[user]\n\tname = difftest\n\temail = difftest@example.invalid\n[init]\n\tdefaultBranch = main\n')
    return e
def sh(cmd,cwd,e,check=True,timeout=150):
    r=subprocess.run(['bash','-c',cmd],cwd=cwd,env=e,capture_output=True,text=True,timeout=timeout)
    if check and r.returncode: raise RuntimeError(f'{cmd}\n{r.stdout}{r.stderr}')
    return r.stdout.strip()
def rm(p):
    r=os.path.realpath(p)
    if not r.startswith((os.path.realpath(D)+'/w/',os.path.realpath(D)+'/t/')): raise RuntimeError('not mine: '+r)
    if os.path.lexists(p):
        subprocess.run(['chmod','-R','u+rwX',r],capture_output=True); shutil.rmtree(r)
def lci(b,cwd,args,e,timeout=170):
    p=subprocess.run([BIN[b]]+args,cwd=cwd,env=e,capture_output=True,text=True,timeout=timeout,stdin=subprocess.DEVNULL)
    try: j=json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
    except Exception: 
        try: j=json.loads(p.stdout)
        except Exception: j={'raw':p.stdout[-1500:]}
    j['exit']=p.returncode; j['stderr']=p.stderr[-1500:]
    return j
def summary(j,cwd):
    """exit, job/leg status with reason, markers, gaps of a run --json"""
    r=j.get('result') or {}; d=r.get('log_dir') or ''
    out={'exit':j['exit'],'legs':{},'m':{},'log':d,'warn':r.get('warnings')}
    if j.get('error'): out['err']=str(j['error'].get('code'))+': '+str(j['error'].get('message'))[:300]
    if not d or not os.path.exists(d+'/result.json'): return out
    f=json.load(open(d+'/result.json'))
    out['gaps']=[g.get('id') for g in f.get('gaps') or []]
    for jb in f.get('jobs') or []:
        for l in jb.get('legs') or [{'status':jb.get('status'),'reason':jb.get('reason')}]:
            k=jb['key'].split('/')[-1]+(f"[{l.get('name')}]" if len(jb.get('legs') or [])>1 else '')
            out['legs'][k]=(l.get('status') or '')+('*' if l.get('cached') else '')
            for st in l.get('steps') or []:
                if st.get('log') and os.path.exists(d+'/'+st['log']):
                    for line in open(d+'/'+st['log'],errors='replace'):
                        m=MARK.match(line.rstrip('\n'))
                        if m: out['m'][k+'.'+m.group(1)]=m.group(2)
                if (st.get('outcome') or st.get('conclusion'))=='failure' and st.get('log'):
                    out.setdefault('fail',{})[k]=(st.get('name') or '')+': '+open(d+'/'+st['log'],errors='replace').read()[-300:] if os.path.exists(d+'/'+st['log']) else ''
    return out
def run(b,cwd,e,*args): 
    j=lci(b,cwd,['run','--json',*args],e); s=summary(j,cwd); s['j']=j; return s
def strip(s): return {k:v.rstrip('*') for k,v in s['legs'].items()}
