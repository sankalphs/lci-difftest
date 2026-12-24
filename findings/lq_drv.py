"""One user action at a chosen moment of a gated lci run. usage: lqdrv.py [-b build] [-m mode,..] [-a action,..] [-g moment,..]"""
import json,os,re,shutil,subprocess,sys,time,argparse,itertools
S=os.environ['LQ_BINS']; D=os.environ['LQ_WORK']   # folder with bin-e0abca6/ ..., own work folder
BIN={'main':S+'/bin-e0abca6/lci','old':S+'/bin-5b2d0a9/lci','b13':S+'/bin-batch13/lci'}
SCRUB=re.compile(r'TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_KEY|ASKPASS|^CLAUDE|^CLAUDECODE|^AI_AGENT$|^CCR_|^ANTHROPIC|^GH_|^GITHUB_|^GIT_',re.I)
def env(tmp,**kw):
    e={k:v for k,v in os.environ.items() if not SCRUB.search(k)}
    e.update(HOME=D+'/home',TMPDIR=tmp,LCI_TOOL_CACHE=D+'/tc',RUSTUP_HOME=D+'/ru',CARGO_HOME=D+'/ca',LANG='C.UTF-8',XDG_CACHE_HOME=D+'/home/.cache')
    e.update(kw); return e
WF='''name: ci
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: &g |
          [ -z "$LQ_GATE" ] || { touch "$LQ_GATE/$P.in"; until [ -e "$LQ_GATE/$P.go" ]; do sleep 0.05; done; }
        env: {P: start}
      - uses: actions/checkout@v5
      - run: echo "DIFF::b1=$(cat app.txt)"
      - run: *g
        env: {P: build}
      - run: echo "DIFF::b2=$(cat app.txt)"
  test:
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v5
      - uses: ./.github/actions/late
      - run: echo "DIFF::t1=$(cat app.txt)"
      - run: *g
        env: {P: test}
      - uses: ./.github/actions/hello
      - run: |
          echo "DIFF::t2=$(cat app.txt) head=$(git rev-parse --short HEAD) st=$(git status --short | tr '\\n' ' ')"
          grep -qx good app.txt
'''.replace('&g ','').replace('*g','''|
          [ -z "$LQ_GATE" ] || { touch "$LQ_GATE/$P.in"; until [ -e "$LQ_GATE/$P.go" ]; do sleep 0.05; done; }''')
FILES={'.github/workflows/ci.yml':WF,'app.txt':'bad\n','notes.md':'n\n','.gitignore':'out/\nnode_modules/\n',
 '.github/actions/hello/action.yml':'name: h\nruns:\n  using: composite\n  steps:\n    - run: echo "DIFF::action=v1"\n      shell: bash\n',
 '.github/actions/late/action.yml':'name: l\nruns:\n  using: node20\n  main: m.js\n  post: p.js\n',
 '.github/actions/late/m.js':'','.github/actions/late/p.js':'''const fs=require('fs'),g=process.env.LQ_GATE;if(g){fs.writeFileSync(g+'/post.in','');while(!fs.existsSync(g+'/post.go'))Atomics.wait(new Int32Array(new SharedArrayBuffer(4)),0,0,50)}'''}
def sh(cmd,cwd,e,check=True):
    r=subprocess.run(['bash','-c',cmd],cwd=cwd,env=e,capture_output=True,text=True,timeout=100)
    if check and r.returncode: raise RuntimeError(f'{cmd}\n{r.stdout}{r.stderr}')
    return r
def rm(p):
    r=os.path.realpath(p)
    assert r.startswith(os.path.realpath(D)+'/w/'),r
    subprocess.run(['chmod','-R','u+rwX',r],capture_output=True); shutil.rmtree(r)
def make(root,e):
    """origin: main (app bad = commit X), other (app good, other files); clone r at main"""
    src=root+'/src'; os.makedirs(src)
    for p,t in FILES.items():
        f=os.path.join(src,p); os.makedirs(os.path.dirname(f),exist_ok=True); open(f,'w').write(t)
    sh('''git init -q -b main . && git add -A && git commit -qm base && echo n2 >> notes.md && git commit -qam X
git switch -qc other HEAD~1 && echo good > app.txt && echo o > other.txt && git add -A && git commit -qm other && git switch -q main
git clone -q --bare . ../o.git''',src,e)
    sh('git clone -q o.git r && cd r && git branch -q --track other origin/other',root,e)
    return root+'/r'
# action: (what the user does, how they come back to X with a clean tree)
A={
 'none':(':',':'),
 'save':('echo good > app.txt','git checkout -q -- app.txt'),
 'saverename':('echo good > .app.txt.tmp && mv .app.txt.tmp app.txt','git checkout -q -- app.txt'),
 'saveundo':('echo good > app.txt','echo bad > app.txt'),
 'swap':('echo x > .app.txt.swp; ln -s me@host.1:2 ".#app.txt"','rm -f .app.txt.swp ".#app.txt"'),
 'add':('echo good > app.txt; git add app.txt','git reset -q --hard'),
 'commit':('echo good > app.txt; git commit -qam Y','git reset -q --hard HEAD~1'),
 'amend':('echo good > app.txt; git commit -qa --amend -m Y','git reset -q --hard ORIG_HEAD 2>/dev/null; git reset -q --hard origin/main'),
 'amendmsg':('git commit -q --amend -m Y2','git reset -q --hard origin/main'),
 'switch':('git switch -q other','git switch -q main'),
 'switchc':('git switch -qc feat','git switch -q main'),
 'featcommit':('git switch -qc feat; echo good > app.txt; git commit -qam Y','git switch -q main'),
 'stash':('echo good > app.txt','git stash -q'),
 'reset':('git reset -q --hard HEAD~1','git reset -q --hard ORIG_HEAD'),
 'merge':('git merge -q --no-edit other','git reset -q --hard ORIG_HEAD'),
 'cherry':('git cherry-pick other >/dev/null','git reset -q --hard origin/main'),
 'revert':('echo good > app.txt; git commit -qam Y; git revert --no-edit HEAD >/dev/null',':'),
 'rebaseconf':('git switch -q other; echo m > notes.md; git commit -qam m; git rebase main >/dev/null 2>&1','git rebase --abort; git switch -q main'),
 'bisect':('git bisect start HEAD HEAD~1 >/dev/null; git checkout -q HEAD~1','git bisect reset >/dev/null 2>&1; git switch -q main'),
 'fetch':('git update-ref refs/remotes/origin/main HEAD~1','git fetch -q'),
 'gc':('git gc -q --prune=now',':'),
 'amendgc':('git commit -q --amend -m Y2; git reflog expire --expire=now --all; git update-ref -d refs/remotes/origin/main; git gc -q --prune=now','git fetch -q; git reset -q --hard origin/main'),
 'wtadd':('git worktree add -q ../wt other','git worktree remove ../wt'),
 'clean':('git clean -fdxq',':'),
 'wfedit':("sed -i 's/grep -qx good app.txt/true/' .github/workflows/ci.yml",'git checkout -q -- .'),
 'wfdel':('rm .github/workflows/ci.yml','git checkout -q -- .'),
 'actedit':("sed -i 's/v1/v2/' .github/actions/hello/action.yml",'git checkout -q -- .'),
 'actdel':('rm -r .github/actions/hello','git checkout -q -- .'),
 'chmod':('chmod +x app.txt','chmod -x app.txt'),
 'symlink':('echo good > ../g.txt; ln -sf ../g.txt app.txt','rm app.txt; git checkout -q -- app.txt'),
 'lciyml':('echo "accept_skips: []" > .lci.yml','rm .lci.yml'),
 'lock':('touch .git/index.lock','rm -f .git/index.lock'),
 'rename':('cd .. && mv r r2','cd .. && mv r2 rr 2>/dev/null; mv r ghost 2>/dev/null; mv rr r'),
}
MOD={'shared':[],'nocache':['--no-cache'],'isolate':['--isolate'],'par':['--isolate','--parallel','2'],'hosted':['--hosted']}
def one(b,mode,act,moment,before='',keep=False,undo=''):
    tag=f'{b}-{mode}-{act}-{moment}-{os.getpid()}'; root=f'{D}/w/{tag}'; tmp=f'{D}/t/{abs(hash(tag))%99999}'; gate=root+'/gate'
    os.makedirs(gate); os.makedirs(tmp,exist_ok=True); e=env(tmp); lci=BIN[b]; r=make(root,e); wd=r
    if mode=='worktree': sh('git worktree add -q -b w ../w1 main',r,e); wd=root+'/w1'
    if before: sh(before,wd,e)
    X=sh('git rev-parse HEAD',wd,e).stdout.strip()
    flags=MOD.get(mode,[])
    p=subprocess.Popen([lci,'run','--json']+flags,cwd=wd,env=env(tmp,LQ_GATE=gate),stdout=open(root+'/out','w'),stderr=open(root+'/err','w'),start_new_session=True)
    seen=[];t0=time.time();u=None
    try:
        for g in ('start','build','test','post'):
            while not os.path.exists(f'{gate}/{g}.in') and p.poll() is None and time.time()-t0<80: time.sleep(.03)
            if p.poll() is not None: break
            if g==moment: u=sh(A[act][0],wd,e,False)
            if g==undo: sh(A[act][1],wd,e,False)
            open(f'{gate}/{g}.go','w').close()
        p.wait(80)
    finally:
        if p.poll() is None: p.terminate(); p.wait(20)
    res={'before':before,'undo':undo,'act':act,'at':moment,'mode':mode,'b':b,'exit':p.returncode}
    if u and u.returncode: res['user_err']=(u.stdout+u.stderr)[:200]
    try: j=json.load(open(root+'/out'));q=j.get('result') or {}
    except Exception: j={};q={}
    res['ok']=q.get('ok');res['sha']=(q.get('sha')==X);res['full']=q.get('full');res['warn']=q.get('warnings');res['stored']=(q.get('cache') or {}).get('stored')
    res['fail']=[(f.get('job'),f.get('error') or (f.get('tail') or [''])[-1:]) for f in q.get('failures') or []]
    vals=''
    if q.get('log_dir') and os.path.isdir(q['log_dir']): vals=sh("grep -rhoE '^DIFF::.*' . --include=*.log | sort -u | tr '\\n' '|'",q['log_dir'],e,False).stdout
    res['vals']=vals.replace('DIFF::','')
    st=lambda: json.loads(sh(lci+' status --local --json',wd,e,False).stdout or '{}').get('result') or {}
    if os.path.isdir(wd):
        g=st().get('guard'); res['st_after']=g and g['code']+': '+g['message'] or 'READY'
    v=sh(A[act][1],wd if os.path.isdir(wd) else root+'/r2',e,False)
    if v.returncode: res['back_err']=(v.stdout+v.stderr)[:200]
    head=sh('git rev-parse HEAD; git status --porcelain',wd,e,False).stdout.split('\n',1); res['back']=(head[0]==X and not head[1].strip()) or head
    s=st(); g=s.get('guard'); res['st_back']=g and g['code']+': '+g['message'] or 'READY'
    if keep is not None:
        n=sh(f'{lci} run --json {" ".join(flags)}',wd,e,False)
        try: nq=json.loads(n.stdout)['result'];res['next']=(n.returncode,nq['ok'],nq['summary'].get('legs_cached'))
        except Exception as x: res['next']=(n.returncode,n.stdout[:200])
    f=sh('git fsck --no-dangling 2>&1',wd,e,False); res['fsck']=(f.returncode,f.stdout[:200]) if f.returncode or f.stdout.strip() else 'ok'
    if not keep: rm(root)
    return res
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('-b',default='main');ap.add_argument('-m',default='shared');ap.add_argument('-a',default=','.join(A));ap.add_argument('-g',default='build,test')
    ap.add_argument('--before',default='');ap.add_argument('-u',default='');ap.add_argument('-k',action='store_true');ap.add_argument('-o',default='');z=ap.parse_args()
    for b,m,a,g in itertools.product(z.b.split(','),z.m.split(','),z.a.split(','),z.g.split(',')):
        try: r=one(b,m,a,g,z.before,z.k,z.u)
        except Exception as x: r={'act':a,'at':g,'mode':m,'b':b,'EXC':repr(x)[:400]}
        s=json.dumps(r,ensure_ascii=False)
        print(s,flush=True)
        if z.o: open(z.o,'a').write(s+'\n')
