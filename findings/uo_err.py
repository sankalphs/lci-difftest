import json,glob,os,sys
pat=sys.argv[1]; root=sys.argv[2]
fs=[f for f in glob.glob(root+'/**/result.json',recursive=True)]
fs=[f for f in fs if pat in open(f,encoding='utf-8',errors='replace').read()]
fs.sort(key=os.path.getmtime)
f=fs[-1]; r=json.load(open(f,encoding='utf-8'))
print(f)
for j in r.get('jobs',[]):
    for l in j.get('legs') or [j]:
        e=l.get('error') or l.get('reason')
        if e: print(j.get('key'), l.get('name'), l.get('status'), str(e)[:300])
for x in (r.get('failures') or [])[:5]: print('F', json.dumps(x)[:400])
