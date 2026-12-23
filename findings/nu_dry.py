"""NU: run lci in an unpublished copy and show the first failed step of each leg.   nu_dry.py <dir>"""
import json,sys,subprocess,os,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/harness')
import linux_host as L
p=subprocess.run(['lci','run','--json','--parallel','4','--no-cache'],cwd=sys.argv[1],env=L.clean_env(),capture_output=True,text=True,timeout=1500)
r=json.loads(p.stdout); print(json.dumps(r.get('error'))[:300]); d=json.load(open(r['result']['log_dir']+'/result.json'))
c=collections.Counter(); s=collections.Counter()
for j in d['jobs']:
    for l in j.get('legs') or [j]:
        s[l.get('status')]+=1
        for q in l.get('steps') or []:
            if (q.get('conclusion') or q.get('status')) in ('failure','failed'): c[(q.get('name') or '')[:60]+' | '+str(q.get('error'))[:80]]+=1; break
print(s); [print(n,k) for k,n in c.most_common(40)]; print(r['result']['log_dir']); print(d.get('gaps'))
