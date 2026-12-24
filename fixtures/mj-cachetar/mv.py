import json,os
os.makedirs('/tmp/x' if 0 else 'gone',exist_ok=True)
for i,(k,(p,f)) in enumerate(json.load(open('c.json')).items()):
    os.rename(f,'gone/%d'%i)
