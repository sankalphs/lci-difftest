"""LN: names in a workflow that nothing in the file defines (step id, needs job or output, matrix key, property); only what the text decides.

ln_refs.py <workflow.yml>...   prints the names
ln_refs.py stats               counts over the ln-* mutants (needs $LN/res/cmp.json of ln_mut.py cmp; run from the repository root)
Limits: a job `if:` may name an indirect need (#957 of sankalphs/lci), ids inside a `parallel:` group and names inside `[...]` are not read.
"""
import sys,os,json,re,glob,yaml
from collections import Counter,defaultdict
EX=re.compile(r"\$\{\{(.*?)\}\}",re.S)
def strs(o,inif=False):
    if isinstance(o,dict):
        for k,v in o.items(): yield from strs(v,k=='if')
    elif isinstance(o,list):
        for v in o: yield from strs(v)
    elif isinstance(o,str):
        for e in ([o] if inif else EX.findall(o)): yield re.sub(r"'(?:[^']|'')*'","''",e)
def check(t):
    try: d=yaml.load(t,Loader=yaml.BaseLoader); J=d['jobs']; assert isinstance(J,dict)
    except Exception: return []
    out=set(); lo=lambda x:str(x).lower()
    for jn,j in J.items():
        if not isinstance(j,dict): continue
        needs=j.get('needs') or []; needs=[needs] if isinstance(needs,str) else needs; needs={lo(n) for n in needs if isinstance(n,str)}
        steps=[s for s in (j.get('steps') or []) if isinstance(s,dict)] if isinstance(j.get('steps'),list) else []; ids={lo(s['id']) for s in steps if 'id' in s}
        mx=(j.get('strategy') or {}).get('matrix') if isinstance(j.get('strategy'),dict) else None
        if mx is None: keys=set() if 'strategy' not in j or isinstance(j['strategy'],dict) else None
        elif isinstance(mx,dict) and isinstance(mx.get('include',[]),list): keys={lo(k) for k in mx if k not in('include','exclude')}|{lo(k) for q in mx.get('include',[]) if isinstance(q,dict) for k in q}
        else: keys=None
        for e in strs(j):
            for a in re.findall(r'\bsteps\.([\w-]+)',e):
                if lo(a) not in ids: out.add(f'{jn}: steps.{a}: no step has this id')
            for a,p in re.findall(r'\bsteps\.([\w-]+)\.([\w-]+)',e):
                if lo(p) not in('outputs','outcome','conclusion'): out.add(f'{jn}: steps.{a}.{p}: no such property')
            for a in re.findall(r'\bneeds\.([\w-]+)',e):
                if lo(a) not in needs: out.add(f'{jn}: needs.{a}: not in needs')
            for a,p in re.findall(r'\bneeds\.([\w-]+)\.([\w-]+)',e):
                if lo(p) not in('outputs','result'): out.add(f'{jn}: needs.{a}.{p}: no such property')
            for a,p in re.findall(r'\bneeds\.([\w-]+)\.outputs\.([\w-]+)',e):
                q=next((v for k,v in J.items() if lo(k)==lo(a)),None)
                if isinstance(q,dict) and 'uses' not in q and lo(a) in needs and lo(p) not in {lo(k) for k in (q.get('outputs') or {})}: out.add(f'{jn}: needs.{a}.outputs.{p}: job {a} has no such output')
            if keys is not None:
                for a in re.findall(r'\bmatrix\.([\w-]+)',e):
                    if lo(a) not in keys: out.add(f'{jn}: matrix.{a}: no such matrix key')
    return sorted(out)
if len(sys.argv) > 1 and sys.argv[1] != 'stats':
    for f in sys.argv[1:]:
        for r in check(open(f).read()): print(f, r)
    sys.exit()
for b in sorted(glob.glob('findings/ln_bases/b*')):
    for f in glob.glob(b+'/.github/workflows/*'): 
        r=check(open(f).read().replace('@ID@','m000')); 
        if r: print('BASE HIT',f,r)
c=json.load(open(os.environ['LN']+'/res/cmp.json')); C=Counter(); ex=defaultdict(list)
for k,v in c.items():
    fx,md=k.split('/'); 
    if md!='isolate': continue
    for i,m in v.items():
        if i=='m000': continue
        r=[]
        for w in (i,i+'_call'):
            p=f'fixtures/{fx}/.github/workflows/{w}.yml'
            if os.path.exists(p): r+=check(open(p).read())
        C[(m['kill'],bool(r))]+=1
        if r: ex[m['kill']].append((fx,i,m['op'],m['line'],m['desc'][:60],r[:2]))
print(C)
for x in ex: print('==',x,len(ex[x])); [print('  ',*e) for e in ex[x]]
