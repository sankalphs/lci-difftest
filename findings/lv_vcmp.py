# Compare job results, steps and log lines of a by-hand `lci run --json` answer with out/<fixture>/gh-*.log.
# env: SCRATCH (work folder with bin-<commit>/lci and dt/lv), DT_HOME, PXDIR; see BRIEF.md
import json,sys,re,os,collections
n,m=sys.argv[1:3]
O=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/out/%s/'%n
g=json.load(open(O+'gh.json'))['jobs']; R=json.load(open('x/vb-%s.json'%m))['result']; ld=R['log_dir']
print('gaps',json.dumps(R.get('gaps'))[:1500]); print('missing',R.get('missing_secrets')); print('warn',R.get('warnings'))
F=json.load(open(ld+'/result.json')); J={}
for j in F['jobs']:
    for leg in j.get('legs') or [dict(name=j.get('name') or j['id'],status=j['status'],reason=j.get('reason'))]:
        J['%s|%s|%s'%(j['key'].split('/')[0],j['id'] if len(j.get('legs') or [1])<2 else '',leg.get('name'))]=leg
def norm(l): return re.sub(r'\x1b\[[0-9;]*m','',l).rstrip()
def ghlines(url):
    f=O+'gh-%s.log'%url.split('/')[-1]; out=[]; grp=0
    if not os.path.exists(f): return None
    for l in open(f,errors='replace'):
        l=norm(re.sub(r'^\ufeff?\S+Z ?','',l))
        if l.startswith('##[group]Run '): grp=1; continue
        if grp:
            if l.startswith('##[endgroup]'): grp=0
            continue
        out.append(l)
    return out
used=set()
for k,j in sorted(g.items()):
    w,name=k.split('/',1)
    c=[x for x in J if x.startswith(w+'|') and (x.split('|')[1]==name or x.split('|')[2]==name) and x not in used]
    if not c: print('NO LCI',k,j['conclusion']); continue
    used.add(c[0]); l=J[c[0]]
    st=l.get('status') or l.get('conclusion')
    if st!=j['conclusion'] : print('RESULT',k,j['conclusion'],st,l.get('reason'))
    gs=[tuple(s) for s in j['steps'] if s[0] not in('Set up job','Complete job') and not s[0].startswith('Post ')]
    ls=[(s['name'],s.get('conclusion') or s.get('status')) for s in l.get('steps') or [] if not s['name'].startswith('Post ')]
    if gs!=ls: print('STEPS',k,[a for a in gs if a not in ls],[a for a in ls if a not in gs])
    G=ghlines(j['url'])
    if G is None: continue
    L=[]
    for s in l.get('steps') or []:
        f=os.path.join(ld,s.get('log') or 'nope')
        if os.path.isfile(f): L+= [norm(x) for x in open(f,errors='replace')]
    a=[x for x in L if x and x not in G]
    if a: print('ONLYLCI',k,a[:8])
    if '-v' in sys.argv:
        b=[x for x in G if x and x not in L]; print('ONLYGH',k,b[-14:])
print('left',[x for x in J if x not in used])
