import json,os
for k,n in json.load(open('names.json')).items():
    for p in ('flat/'+n,'d/'+n+'/'+k+'.txt'):
        os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w').write(k)
