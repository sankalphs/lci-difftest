import os,subprocess,json,shutil,time,signal,threading
MJ=os.environ['MJ']; d=MJ+'/wt'
if os.path.exists(d): shutil.rmtree(d)
os.makedirs(d+'/.github/workflows'); env=dict(os.environ,HOME=os.environ['DT_HOME'],LCI_DOCKER='0')
open(d+'/.github/workflows/c.yml','w').write('on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: "true"\n')
N=['plain.txt','é.txt','q"q.txt','n\nl.txt',' x','y ','-f','b\\s','t\tb','e\x1bx','[z]','st*r','#h','!e','new dir/n\nq/é"','e\u0301x','\udcff\udcfe.txt']
IGN=['a.log','é.log','q"q.log','n\nl.log',' x.log','b\\s.log','ig"n/x','t\tb.log','\udcff.log']
for n in N:
    os.makedirs(os.path.dirname(d+'/'+n),exist_ok=True); open(d+'/'+n,'w').write('0')
open(d+'/.gitignore','w').write('*.log\nig*/\n'); os.makedirs(d+'/ig"n')
g=lambda *a: subprocess.run(['git','-C',d,*a],check=True,env=env,capture_output=True)
g('init','-q','-b','m'); g('add','-A'); g('-c','user.name=x','-c','user.email=x@example.invalid','commit','-qm','x')
p=subprocess.Popen(['lci','watch','--json'],cwd=d,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
L=[]; t=threading.Thread(target=lambda:[L.append(x) for x in p.stdout],daemon=True); t.start()
def wait(sec):
    n=len(L); t0=time.time(); last=t0
    while time.time()-t0<sec:
        time.sleep(.2)
        if len(L)!=n: n=len(L); last=time.time()
        if len(L)>0 and time.time()-last>1.2 and n: 
            if last!=t0: break
    return
wait(10); print(L[:4])
for i,n in enumerate(N):
    a=len(L); open(d+'/'+n,'w').write('1x%d'%i); wait(6); print(repr(n),'events',len(L)-a, [json.loads(x).get('event') for x in L[a:]][:4] if len(L)>a else 'NONE')
for n in IGN:
    a=len(L); open(d+'/'+n,'w').write('1'); wait(3); print('ign',repr(n),'events',len(L)-a)
p.send_signal(signal.SIGINT); p.wait(10)
