import os,subprocess,json,shutil
MJ=os.environ['MJ']; d=MJ+'/tc'
if os.path.exists(d): shutil.rmtree(d)
os.makedirs(d+'/.github/workflows')
env=dict(os.environ,HOME=os.environ['DT_HOME'],LCI_DOCKER='0')
def g(*a): return subprocess.run(['git','-C',d,*a],check=True,env=env,capture_output=True,text=True).stdout
C={ # id: (command, file)
'plain':('bash t/plain.sh','t/plain.sh'),
'sq':("bash 't/a b.sh'",'t/a b.sh'),'dq':('bash "t/c d.sh"','t/c d.sh'),'bs':('bash t/e\\ f.sh','t/e f.sh'),
'uni':('bash t/ünï.sh','t/ünï.sh'),'apos':('bash "t/it\'s.sh"',"t/it's.sh"),'aposb':("bash t/it\\'s2.sh","t/it's2.sh"),
'ansi':("bash $'t/tab\\tx.sh'",'t/tab\tx.sh'),'dash':('bash ./-x.sh','-x.sh'),'dd':('bash -- -y.sh','-y.sh'),
'glob':('for f in t/g*.sh; do bash "$f"; done','t/g1.sh'),'br':('bash t/[z].sh','t/[z].sh'),'cond':('[ -f t/w.sh ] && bash t/w.sh','t/w.sh'),
'lt':('bash < t/lt.sh','t/lt.sh'),'src':('. t/src.sh','t/src.sh'),'cat':('cat t/data | bash','t/data'),'semi':('bash t/s1.sh;true','t/s1.sh'),
'sub':('echo "$(bash t/s2.sh)"','t/s2.sh'),'bt':('echo `bash t/s3.sh`','t/s3.sh'),'eq':('bash t/k=v.sh','t/k=v.sh'),'at':('bash t/x@y.sh','t/x@y.sh'),
'comma':('bash t/a,b.sh','t/a,b.sh'),'colon':('bash t/c:d.sh','t/c:d.sh'),'pct':('bash t/p%20q.sh','t/p%20q.sh'),'dol':("bash 't/$HOME.sh'",'t/$HOME.sh'),
'cat2':('bash "t/a"b.sh','t/ab.sh'),'dots':('bash t/../t/dd.sh','t/dd.sh'),'emoji':('bash t/😀.sh','t/😀.sh'),'case':('bash T/Up.sh','T/Up.sh'),
'cont':('bash \\\n  t/ct.sh','t/ct.sh'),'env1':('X=1 bash t/ev.sh','t/ev.sh'),'nfd':('bash t/e\u0301.sh','t/e\u0301.sh'),'plus':('bash t/a+b.sh','t/a+b.sh'),'brace':('bash t/{b1,b2}.sh','t/b1.sh'),'xarg':('echo t/xa.sh | xargs bash','t/xa.sh'),'dir':('cat dd/*.txt','dd/a b.txt'),'amp':('(bash t/am.sh)&&true','t/am.sh'),'tilde':("bash 't/~q.sh'",'t/~q.sh'),
'heredoc':('bash <<X\n. ./t/hd.sh\nX','t/hd.sh')}
y='on: push\njobs:\n'
for k,(c,f) in C.items():
    y+='  j_%s:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: %s\n'%(k,json.dumps(c+'\n',ensure_ascii=False))
    os.makedirs(os.path.dirname(d+'/'+f) or d,exist_ok=True); open(d+'/'+f,'w').write('echo one\n')
open(d+'/t/b2.sh','w').write('true\n')
open(d+'/.github/workflows/c.yml','w').write(y); open(d+'/z.txt','w').write('')
open(d+'/.lci.yml','w').write('task_cache:\n'+''.join('  - {job: c.yml/j_%s, inputs: [z.txt]}\n'%k for k in C))
g('init','-q','-b','m'); c=lambda: (g('add','-A'),g('-c','user.name=x','-c','user.email=x@example.invalid','commit','-qm','c'))
c()
def run():
    p=subprocess.run(['lci','run','--json'],cwd=d,env=env,capture_output=True,text=True,timeout=200); j=json.loads(p.stdout)
    if j.get('error') and not j.get('result'): print(j['error']); raise SystemExit
    rd=j['result']['log_dir']; return {x['id']:(x['status'],x.get('reason'), [l.get('reason') for l in x['legs']]) for x in json.load(open(rd+'/result.json'))['jobs']}
a=run(); print({k:v for k,v in a.items() if v[0]!='success'})
open(d+'/z2','w').write('x'); c()
b=run(); print('not cached after unrelated change:',[k for k in b if 'cached' not in str(b[k])])
for k,(q,f) in C.items(): open(d+'/'+f,'w').write('exit 7\n' if k!='dir' else 'two')
c(); e=run()
print('STALE:',[k for k in e if e[k][0]=='success' and 'cached' in str(e[k])])
print('green not cached',[k for k in e if e[k][0]=='success' and 'cached' not in str(e[k])])
