import json,subprocess
log=subprocess.run(['git','log','--format=%B%x00'],capture_output=True,text=True,check=True).stdout.split('\0')
p=json.load(open('package.json')); a,b,c=map(int,p['version'].split('.'))
s=[m.strip().splitlines()[0] for m in log if m.strip()]
if any('!:' in x for x in s): a,b,c=a+1,0,0
elif any(x.startswith('feat') for x in s): b,c=b+1,0
else: c+=1
p['version']=f'{a}.{b}.{c}'; json.dump(p,open('package.json','w')); print('version='+p['version'])
