"""wfrep.py <fixture>: one line per workflow file: GitHub (REFUSED = a run with no jobs, or none), lci run, case note, run URL."""
import re,sys,json,os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'); fx=sys.argv[1]
N=json.load(open(f'{R}/fixtures/{fx}/cases.json')); g=json.load(open(f'{R}/out/{fx}/gh.json')); l=json.load(open(f'{R}/out/{fx}/linux.json'))
J={}
for j in g['jobs'] if isinstance(g['jobs'],list) else [dict(v,key=k) for k,v in g['jobs'].items()]:
    J.setdefault((j.get('key') or j.get('workflow') or '').split('/')[0].replace('.yml',''),[]).append(f"{j.get('name') or j.get('key')}={j.get('conclusion')}")
run={r['path'].split('/')[-1][:-4]:r for r in g['runs']}
s=json.dumps(l)
for k,n in N.items():
    r=run.get(k); gh='NORUN' if not r else ('REFUSED' if k not in J else 'ok '+r['conclusion'])
    li='L=True' in n
    print('**' if (gh=='REFUSED' or gh=='NORUN')==li else '  ',k,gh,'| lci', 'accepts' if li else 'refuses','|',n.split(' | ')[0],'|',n.split(' ',1)[1].split('O=')[1][:90],'|',r and r['url'].split('/')[-1])
