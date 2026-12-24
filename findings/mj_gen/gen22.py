exec(open('gen1.py').read().split('# --- mj-names')[0])
base=F+'mj-min-artext/'
shutil.rmtree(base,ignore_errors=True)
P=['+(a|b)*','+(a|b)*c','x+(a|b)*','+(a|b)','*(a|b)*','@(a|b)*','?(a|b)*','+(a|b)?','+(aa|b)*']
N=['a','b','ab','a1','b1','xb','xa1','bc','c']
y='on: push\njobs:\n  up:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    strategy: {matrix: {n: %s}}\n    steps:\n      - run: echo x > f.txt\n      - uses: actions/upload-artifact@v4\n        with: {name: "${{ matrix.n }}", path: f.txt}\n'%json.dumps(N)
for v in ('v4','v8'):
  y+='  dl_%s:\n    needs: up\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    steps:\n'%v
  for i,p in enumerate(P):
    y+="      - uses: actions/download-artifact@%s\n        with: {pattern: '%s', path: d%s%d, merge-multiple: false}\n      - run: mkdir -p d%s%d; echo \"DIFF::p%d=$(ls d%s%d | tr '\\n' ' ')\"\n"%(v,p,v,i,v,i,i,v,i)
w(base+'.github/workflows/ci.yml',y)
base=F+'mj-min-tcword/'
shutil.rmtree(base,ignore_errors=True)
C={'plain':('bash ci/plain.sh','ci/plain.sh'),'glob':('for f in ci/g*.sh; do bash "$f"; done','ci/g1.sh'),'brace':('bash ci/{b1,b2}.sh','ci/b1.sh'),'cat':('cat conf/*.txt | grep -q ok','conf/a.txt'),'part':('bash "ci/pa"rt.sh','ci/part.sh'),'ansi':("bash $'ci/an\\x73i.sh'",'ci/ansi.sh'),'colon':('bash ci/c%d.sh','ci/c%d.sh'),'dash':('bash -- -y.sh','-y.sh')}
C['colon']=('bash ci/c:d.sh','ci/c:d.sh')
del C['colon']   # not a name for a Windows checkout
y='on: push\njobs:\n'
for k,(c,f) in C.items():
    y+='  %s:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    steps:\n      - uses: actions/checkout@v4\n      - run: |\n          %s\n'%(k,c)
    w(base+f,'echo v2; exit 3\n' if k!='cat' else 'bad\n')
w(base+'ci/b2.sh','true\n'); w(base+'src/x.txt','x\n')
w(base+'.github/workflows/ci.yml',y)
w(base+'.lci.yml','task_cache:\n'+''.join('  - {job: ci.yml/%s, inputs: ["src/**"]}\n'%k for k in C))
