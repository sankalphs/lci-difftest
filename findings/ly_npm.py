"""reuse: [npm-ci, npm-ci-snapshot] over builds: sequences of builds on one clone; argument ws keeps the workspaces"""
import sys,glob; sys.path.insert(0,__file__.rsplit('/',1)[0])
from ly_drv import *
ws='ws' in sys.argv; HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
root=D+'/w/np'+str(os.getpid()); n=os.path.basename(root); e=env(home=f'w/{n}.h',tmp=f't/{n}'); os.makedirs(root); r=root+'/r'; shutil.copytree(HERE+'/fixtures/ly-npm',r)
sh('git init -q -b main . && git remote add origin https://github.com/acme/x.git',r,e)
if not ws:
    sh('''rm -r packages package-lock.json; echo '{"name":"root","version":"1.0.0","private":true,"dependencies":{"is-number":"7.0.0","left-pad":"1.3.0"}}' > package.json; npm install --package-lock-only
python3 - <<'X'
p='.github/workflows/ci.yml'; s=open(p).read(); i=s.index('  all:'); j=s.index('  patch:'); k=s.index('  omit:')
one=s[i:j].replace('      - run: npx --no-install a-cli\\n','').replace(' $(stat -L -c %a node_modules/.bin/a-cli)','')
s=s[:s.index('jobs:')]+'jobs:\\n'+one+s[j:k]+one.replace('  all:','  last:')
open(p,'w').write(s)
X''',r,e)
sh('git add -A && git commit -qm c0',r,e)
for m in ([],['--isolate']):
  for b in ('old','old','main','main','b13','main','old','b13'):
    sh('git commit -q --allow-empty -m n',r,e); s=run(b,r,e,*m); j=json.load(open(s['log']+'/result.json')); print(m,b,s['exit'],s['m'],[x.get('job','').split('/')[-1] for x in j.get('reused')or[]], s['warn'], s.get('err'))
for p in (root,f'{D}/w/{n}.h',f'{D}/t/{n}'): rm(p)
