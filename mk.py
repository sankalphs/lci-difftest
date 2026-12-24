import json,os,sys
N=json.load(open('names.json'))
for k,n in N.items():
    for base in ('f/'+k,'all/'+k,'flat'):
        p=os.path.join(base,n); os.makedirs(os.path.dirname(p),exist_ok=True)
        open(p,'w').write(k)
