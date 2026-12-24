import json,os
for k,(p,f) in json.load(open('c.json')).items():
    d=os.path.dirname(f)
    if d: os.makedirs(d,exist_ok=True)
    open(f,'w').write(k)
