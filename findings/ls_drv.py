"""Run one published fixture with lci in each mode and compare its DIFF:: values with GitHub (out/<fixture>/gh.json).
usage: LS_WORK=<own folder> LS_BINS=<folder with bin-*/lci> ls_drv.py [-b main,old,b13] [-m default,isolate,hosted] [-e NAME=VALUE] [--keep-home] fixture..."""
import json,os,re,shutil,subprocess,sys,argparse
D=os.path.realpath(os.environ['LS_WORK']); B=os.environ['LS_BINS']
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN={'main':B+'/bin-e0abca6/lci','old':B+'/bin-5b2d0a9/lci','b13':B+'/bin-batch13/lci'}
MODE={'default':[],'isolate':['--isolate'],'hosted':['--hosted'],'parallel':['--parallel','2']}
URL='https://github.com/sankalphs/lci-difftest.git'
SCRUB=re.compile(r'TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_KEY|ASKPASS|^CLAUDE|^AI_AGENT$|^CCR_|^ANTHROPIC|^GH_|^GITHUB_|^GIT_|^LS_',re.I)
MARK=re.compile(r'^DIFF::([\w.\-]+)=(.*)$')
def env(home,tmp):
    e={k:v for k,v in os.environ.items() if not SCRUB.search(k)}
    e.update(HOME=home,XDG_CACHE_HOME=home+'/.cache',TMPDIR=tmp,LCI_TOOL_CACHE=D+'/tc',RUSTUP_HOME=D+'/ru',CARGO_HOME=D+'/ca',LANG='C.UTF-8')
    e.pop('GNUPGHOME',None); return e
def rm(p):
    r=os.path.realpath(p); assert r.startswith(D+'/') and len(r)>len(D)+3,r
    if os.path.lexists(r):
        subprocess.run(['chmod','-R','u+rwX',r],capture_output=True); shutil.rmtree(r)
def home(p):
    os.makedirs(p,exist_ok=True); os.makedirs(p+'/.gnupg',exist_ok=True); os.chmod(p+'/.gnupg',0o700)
    open(p+'/.gitconfig','w').write('[user]\n\tname = difftest\n\temail = difftest@example.invalid\n')
def clone(fx,dst,e):
    subprocess.run(['git','clone','-q','--single-branch','-b','fx/'+fx,URL,dst],check=True,env=e)
    subprocess.run(['git','branch','-q','--unset-upstream'],cwd=dst,env=e,check=True)
    subprocess.run(['git','update-ref','-d','refs/remotes/origin/fx/'+fx],cwd=dst,env=e,check=True)
def run(build,args,cwd,e,t=280):
    p=subprocess.run([BIN[build],'run','--json','--os-policy','strict']+args,cwd=cwd,env=e,capture_output=True,text=True,timeout=t)
    try: r=json.loads(p.stdout)
    except ValueError: return p.returncode,{'raw':p.stdout[-600:]+p.stderr[-600:]},{}
    res=r.get('result') or {}; ld=res.get('log_dir') or ''; full={}
    if os.path.exists(ld+'/result.json'): full=json.load(open(ld+'/result.json'))
    out={}
    for j in full.get('jobs',[]):
        for l in j.get('legs') or [{'name':j.get('name') or j['id'],'status':j.get('status'),'steps':[]}]:
            m={}
            for s in l.get('steps') or []:
                f=os.path.join(ld,s.get('log') or '')
                if s.get('log') and os.path.isfile(f):
                    for x in open(f,errors='replace'):
                        x=MARK.match(x.rstrip('\r\n'))
                        if x: m[x[1]]=x[2]
            out[j['key'].split('/')[0]+'/'+l.get('name',j['id'])]=(l.get('status'),m,l.get('reason'))
    return p.returncode,r,out
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('-b',default='main'); a.add_argument('-m',default='default,isolate,hosted'); a.add_argument('fx',nargs='+'); a.add_argument('-t',type=int,default=280)
    a=a.parse_args()
    for fx in a.fx:
        g=json.load(open(f'{ROOT}/out/{fx}/gh.json')) if os.path.exists(f'{ROOT}/out/{fx}/gh.json') else {'jobs':{},'runs':[]}
        print('##',fx,[r['url']+' '+str(r['conclusion']) for r in g['runs']])
        for b in a.b.split(','):
            for m in a.m.split(','):
                w=f'{D}/w/{fx}-{b}-{m}-{os.getpid()}'; h=w+'-home'; t=D+'/t'  # short: a gpg socket below it must fit in 107 bytes
                home(h); os.makedirs(t,exist_ok=True); e=env(h,t); clone(fx,w,e)
                try: rc,r,o=run(b,['--no-cache']+MODE[m],w,e,a.t)
                except subprocess.TimeoutExpired: print(b,m,'TIMEOUT'); continue
                res=r.get('result') or {}
                print(f'-- {b} {m}: exit {rc} gaps={[x.get("id") for x in res.get("gaps",[])]} warnings={res.get("warnings")}',r.get('raw',''),(r.get('error') or {}).get('code',''))
                for k in sorted(set(o)|set(g['jobs'])):
                    gj=g['jobs'].get(k,{}); lj=o.get(k,(None,{},None)); gm=gj.get('markers',{})
                    d=[f'{x}: gh={gm.get(x)!r} lci={lj[1].get(x)!r}' for x in sorted(set(gm)|set(lj[1])) if gm.get(x)!=lj[1].get(x)]
                    same=gj.get('conclusion')==lj[0] and not d
                    print('  ','ok  ' if same else 'DIFF',k,gj.get('conclusion'),lj[0],'' if not d else '\n        '+'\n        '.join(d))
                json.dump(r,open(f'{D}/last-{fx}-{b}-{m}.json','w'),indent=1)
                rm(w); rm(h)
        print(subprocess.run(['du','-sh',D],capture_output=True,text=True).stdout.split()[0])
