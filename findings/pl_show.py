#!/usr/bin/env python3
"""pl_show.py <fixture> [job-substr]: markers of GitHub and lci side by side"""
import json,sys
g=json.load(open(f'out/{sys.argv[1]}/gh.json'))['jobs']; l=json.load(open(f'out/{sys.argv[1]}/linux.json'))
if l.get('error'): print('lci error',l['error'])
l=l['jobs']
for k in sorted(set(g)|set(l)):
    if len(sys.argv)>2 and sys.argv[2] not in k: continue
    a,b=g.get(k,{}),l.get(k,{})
    print('==',k,a.get('conclusion'),b.get('conclusion'),b.get('error',''))
    for m in sorted(set(a.get('markers',{}))|set(b.get('markers',{}))):
        x,y=a.get('markers',{}).get(m),b.get('markers',{}).get(m)
        print('   ',m,'=',x if x==y else f'<<< gh {x} | lci {y}')
    x=[(s[0][:40],s[1]) for s in a.get('steps',[])]; y=[(s[0][:40],s[1]) for s in b.get('steps',[])]
    print('    steps gh ',[s for s in x if s not in y]); print('    steps lci',[s for s in y if s not in x])
