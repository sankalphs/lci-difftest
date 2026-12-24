"""coll.py <clone> [runid-dir]: newest run of the clone -> dict of leg/step conclusions + markers"""
import json,os,re,sys,glob
M=re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
def runs(clone):
    return sorted(glob.glob(clone+'/.git/lci/runs/*/result.json'))
def coll(path):
    r=json.load(open(path)); d=os.path.dirname(path); o={}
    for j in r['jobs']:
        for l in j.get('legs') or [{'name':j['name'],'status':j['status'],'reason':j['reason'],'steps':[]}]:
            o[l['name']]=l['status']+(':'+l['reason'] if l.get('reason') else '')
            for i,s in enumerate(l.get('steps') or []):
                k='%s/%02d'%(l['name'],i)
                o[k]=s.get('conclusion') or s.get('status')
                p=os.path.join(d,s.get('log') or '')
                if s.get('log') and os.path.isfile(p):
                    for ln in open(p,errors='replace'):
                        m=M.match(ln.rstrip('\n'))
                        if m: o[k+' '+m.group(1)]=m.group(2)
    o['~warnings']=json.dumps([w if isinstance(w,str) else w.get('message',w.get('code')) for w in r.get('warnings') or []])[:300]
    o['~gaps']=len(r.get('gaps') or []); o['~ok']=r['ok']
    return o
def diff(a,b): return [(k,a.get(k),b.get(k)) for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)]
if __name__=='__main__':
    for k,v in coll(runs(sys.argv[1])[-1]).items(): print(k,'=',v)
