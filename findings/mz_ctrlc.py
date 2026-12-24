"""ctrlc.py <name> <shell command> [keys]: runs the command in a pty, sends Ctrl-C when the step runs, reports"""
import shutil,os,pty,sys,time,signal,termios,fcntl,select,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mz_base import base,D
name,cmd=sys.argv[1:3]; n=int(sys.argv[3]) if len(sys.argv)>3 else 1
C=D+'/work/proc'; log=D+'/home/trap.txt'
for f in (log,D+'/home/always.txt',D+'/home/started.txt'):
    if os.path.exists(f): os.remove(f)
e=base({'L':D+'/L','V':D+'/tools/venv/bin','J':D+'/tools/js/node_modules/.bin','D':D,'TERM':'xterm','MZTAG':name,'MAVEN_OPTS':'-Xmx200m'})
guard=os.environ.get('GUARD','')
open(D+'/L.conf','w').write('LCLONE=%s LHOME=%s LTMP=%s LARGS="--no-cache" LOUT=%s LBIN=%s\n'%(C,D+'/home',D+'/tmp',D+'/o.cc.json',os.environ.get('LBIN') or shutil.which('lci')))
if os.path.exists(D+'/o.cc.json'): os.remove(D+'/o.cc.json')
if os.path.exists(D+'/cc.rc'): os.remove(D+'/cc.rc')
m,s=pty.openpty(); a0=termios.tcgetattr(s)
pid=os.fork()
if pid==0:
    os.close(m); os.setsid(); fcntl.ioctl(s,termios.TIOCSCTTY,0)
    for i in range(3): os.dup2(s,i)
    os.close(s); os.chdir(C)
    # the session leader stays, as the interactive shell of a user: the job runs in its own foreground group
    signal.signal(signal.SIGTTOU,signal.SIG_IGN); signal.signal(signal.SIGINT,signal.SIG_IGN)
    c=os.fork()
    if c==0:
        os.setpgid(0,0); os.tcsetpgrp(0,os.getpgrp())
        for x in (signal.SIGTTOU,signal.SIGINT): signal.signal(x,signal.SIG_DFL)
        os.execvpe('bash',['bash','-c',cmd],e)
    st=os.waitpid(c,0)[1]; fg=os.tcgetpgrp(0); os.tcsetpgrp(0,os.getpgrp())
    open(D+'/cc.rc','w').write('%d %s'%(os.waitstatus_to_exitcode(st),fg==c)); 
    while True: time.sleep(1)
out=b''; t0=time.time(); sent=None; rc=None
def procs():
    r=[]
    for d in os.listdir('/proc'):
        if d.isdigit():
            try:
                en=open('/proc/%s/environ'%d,'rb').read().split(b'\0')
                if b'MZTAG='+name.encode() in en: r.append((int(d),open('/proc/%s/cmdline'%d,'rb').read().replace(b'\0',b' ').decode()[:70]))
                elif b'HOME='+D.encode()+b'/home' in en and b'GITHUB_ACTIONS=true' in en: r.append((int(d),'step '+open('/proc/%s/cmdline'%d,'rb').read().replace(b'\0',b' ').decode()[:70]))
            except Exception: pass
    return r
while time.time()-t0<60:
    if select.select([m],[],[],0.1)[0]:
        try: out+=os.read(m,9999)
        except OSError: pass
    if sent is None and os.path.exists(D+'/home/started.txt'):
        time.sleep(0.5); os.write(m,b'\x03'); sent=time.time()
    if os.path.exists(D+'/cc.rc'): rc=open(D+'/cc.rc').read(); break
os.kill(pid,0); end=time.time(); left0=procs(); time.sleep(12 if left0 else 0.2); left=[x for x in procs() if x[0]!=pid]; left0=[x for x in left0 if x[0]!=pid]
a1=termios.tcgetattr(s)
rd=lambda f:open(f).read().split() if os.path.exists(f) else []
j=rd(D+'/o.cc.json'); 
print('%-10s rc=%s parent-end=%.1fs lci-json=%s trap=%s always=%s lci-alive=%s procs-at-parent-end=%d after12s=%d tty-changed=%s'%(name,rc,end-(sent or t0),bool(j),len(rd(log)),len(rd(D+'/home/always.txt')),any(' run --json' in x[1] and 'helper' not in x[1] for x in left0),len(left0),len(left),a0!=a1))
if left: print('     left:',[x[1][-45:] for x in left][:4])
gl=os.popen("git config -f %s/home/.gitconfig mz.leak"%D).read().strip()
if gl: print('     mz.leak still in ~/.gitconfig'); os.system("git config -f %s/home/.gitconfig --unset mz.leak"%D)
for p,_ in left:
    try: os.kill(p,9)
    except OSError: pass

os.kill(pid,9)
