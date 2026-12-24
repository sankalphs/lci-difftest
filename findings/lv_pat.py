# The filter pattern cheat sheet and the skip markers of the docs, as commits in a local repository.
# env: SCRATCH (work folder with bin-<commit>/lci and dt/lv), DT_HOME, PXDIR; see BRIEF.md
import re,json,subprocess,os
S=os.environ['SCRATCH']; W=S+'/dt/lv/w/pat'; env=dict(os.environ,HOME=os.environ['DT_HOME'],GIT_TERMINAL_PROMPT='0')
t=open('x/pages/reference__workflows-and-actions__workflow-syntax.md').read(); i=t.find('Filter pattern cheat'); rows=[r for r in t[i:].split('\n') if r.startswith('| ') and '---' not in r and not r.startswith('| Pattern')]
def sh(*a): return subprocess.run(a,cwd=W,env=env,capture_output=True,text=True)
os.makedirs(W+'/.github/workflows',exist_ok=True); sh('git','init','-q','-b','main'); sh('git','config','user.name','dt'); sh('git','config','user.email','dt@example.com')
n=bad=0; kind='branches'
for r in rows:
    c=[x.strip() for x in re.split(r'(?<!\\)\|',r)[1:-1]]
    if len(c)!=3 or 'match' not in c[1].lower() and 'file' not in c[1].lower() and 'character' not in c[1]: continue
    pats=[p.strip("'") for p in re.findall(r'`([^`]+)`',c[0])]
    if pats==['*'] and n>3 and 'README.md' in c[2]: kind='paths'
    ex=c[2].split('_Does not match_'); pos=re.findall(r'`([^`]+)`',ex[0]); neg=re.findall(r'`([^`]+)`',ex[1]) if len(ex)>1 else []
    for e,want in [(p,1) for p in pos]+[(p,0) for p in neg]:
        n+=1
        wf='on:\n  push:\n    %s: %s\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps: [{run: echo}]\n'%(kind,json.dumps(pats))
        open(W+'/.github/workflows/w.yml','w').write(wf)
        if kind=='branches':
            sh('git','checkout','-q','--orphan','tmp%d'%n); sh('git','add','-A'); sh('git','commit','-qm','x'); sh('git','branch','-m',e); a=()
        else:
            sh('git','checkout','-q','--orphan','p%d'%n); sh('git','add','-A'); sh('git','commit','-qm','base'); sh('git','update-ref','refs/remotes/origin/p%d'%n,'HEAD')
            sh('git','config','remote.origin.url','https://example.com/x/y.git'); sh('git','config','remote.origin.fetch','+refs/heads/*:refs/remotes/origin/*'); sh('git','config','branch.p%d.remote'%n,'origin'); sh('git','config','branch.p%d.merge'%n,'refs/heads/p%d'%n)
            os.makedirs(os.path.dirname(W+'/'+e) or W,exist_ok=True); open(W+'/'+e,'w').write('x'); sh('git','add','-A'); sh('git','commit','-qm','c')
        p=sh(S+'/bin-e0abca6/lci','plan','--json')
        try: w=json.loads(p.stdout)['result']['workflows'][0]; got=int(w['status']=='run')
        except Exception as x: w={}; got=p.stdout[-200:]+p.stderr[-200:]
        if got!=want: bad+=1; print(kind,pats,e,'want',want,'got',got,w.get('reason'),w.get('filter_notes'))
        if kind=='paths': sh('git','rm','-qr','--cached',e); os.remove(W+'/'+e)
        else: sh('git','checkout','-q','--detach'); sh('git','branch','-D',e)
print(n,'examples',bad,'differ')
