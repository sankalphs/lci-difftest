"""rep.py <fixture>: cases whose GitHub and lci values differ, with the case note, and counts of oracle errors."""
import re,sys,json,os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'); fx=sys.argv[1]
N=json.load(open(f'{R}/fixtures/{fx}/cases.json')); t=open(f'{R}/out/{fx}/report.md').read()
D={m[1]:(m[2],m[3]) for m in re.finditer(r"marker `(\w+)`: GitHub=(.*?) lci=(.*)",t)}
print(len(N),'cases',len(D),'differ')
for k,(g,l) in sorted(D.items(), key=lambda x:(x[1][0][:5],N[x[0]].split('|')[1])): print(k,'GH',g[1:9],'lci',l[1:9],'|',N[k])
