# 931 context availability cases (workflow keys x contexts and functions), parser against lci.
# env: SCRATCH (work folder with bin-<commit>/lci and dt/lv), DT_HOME, PXDIR; see BRIEF.md
import json,sys,os
os.environ['PXDIR']=os.environ.get('PXDIR','px')
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/px_fuzz',H]
import pxlib, lv_feat as feat
ctx={'github':'github.ref','needs':'needs.z.result','strategy':'strategy.job-index','matrix':'matrix.a','job':'job.status','runner':'runner.os','env':'env.X','vars':'vars.X','secrets':'secrets.X','steps':'steps.x.outcome','inputs':'inputs.x','jobs':'jobs.a.outputs.x','always':'always()','success':'success()','failure':'failure()','cancelled':'cancelled()','hashFiles':"hashFiles('x')",'successarg':"success('z')",'nofn':'nope()'}
Z='  z:\n    runs-on: ubuntu-latest\n    steps: [{run: echo}]\n'
def J(x,steps='steps: [{run: echo}]'): return 'on: push\njobs:\n'+Z+'  a:\n    needs: z\n    runs-on: ubuntu-latest\n    strategy: {matrix: {a: [1]}}\n    '+x+('\n    ' if x else '')+steps+'\n'
def St(x): return J('',"steps: [{id: x, run: echo}, {%s}]"%x)
E='"${{ @ }}"'
K={'run-name':'run-name: %s\n'%E+J(''),'concurrency':'concurrency: %s\n'%E+J(''),'env':'env: {Q: %s}\n'%E+J(''),'jconc':J('concurrency: '+E),'jconcg':J('concurrency: {group: g, cancel-in-progress: %s}'%E),'jcontainer':J('container: '+E),'jcred':J('container: {image: x, credentials: {username: %s, password: p}}'%E),'jcenv':J('container: {image: x, env: {A: %s}}'%E),'jcimg':J('container: {image: %s}'%E),'jcopt':J('container: {image: x, options: %s}'%E),'jcoe':J('continue-on-error: '+E),'jdef':J('defaults: {run: {shell: %s}}'%E),'jdefwd':J('defaults: {run: {working-directory: %s}}'%E),'wdef':'defaults: {run: {shell: %s}}\n'%E+J(''),'jenv':J('env: {A: %s}'%E),'jenvt':J('environment: '+E),'jurl':J('environment: {name: x, url: %s}'%E),'jif':J('if: '+E),'jname':J('name: '+E),'jout':J('outputs: {o: %s}'%E),'jruns':J('').replace('    needs: z\n    runs-on: ubuntu-latest','    needs: z\n    runs-on: '+E),'jserv':J('services: {r: {image: %s}}'%E),'jservs':J('services: '+E),'jscred':J('services: {r: {image: x, credentials: {username: %s, password: p}}}'%E),'jsenv':J('services: {r: {image: x, env: {A: %s}}}'%E),'jscmd':J('services: {r: {image: x, command: %s}}'%E),'jstrat':J('').replace('{matrix: {a: [1]}}','{matrix: {a: [%s]}}'%E),'jstratmp':J('').replace('{matrix: {a: [1]}}','{max-parallel: %s, matrix: {a: [1]}}'%E),'jtmo':J('timeout-minutes: '+E),'jperm':J('permissions: {contents: %s}'%E),'jcache':J('cache-mode: '+E),
'scoe':St('run: echo, continue-on-error: '+E),'senv':St('run: echo, env: {A: %s}'%E),'sif':St('run: echo, if: '+E),'sname':St('run: echo, name: '+E),'srun':St('run: '+E),'stmo':St('run: echo, timeout-minutes: '+E),'swith':St('uses: actions/checkout#v6, with: {a: %s}'%E),'swd':St('run: echo, working-directory: '+E),'sshell':St('run: echo, shell: '+E),'suses':St('uses: '+E),'sid':St('run: echo, id: '+E),'sbg':St('run: echo, background: '+E),'swait':St('wait: '+E),
'cwith':'on: push\njobs:\n'+Z+'  a:\n    needs: z\n    strategy: {matrix: {a: [1]}}\n    uses: o/r/.github/workflows/x.yml#v1\n    with: {a: %s}\n'%E,'csec':'on: push\njobs:\n'+Z+'  a:\n    needs: z\n    strategy: {matrix: {a: [1]}}\n    uses: o/r/.github/workflows/x.yml#v1\n    secrets: {a: %s}\n'%E,'cuses':'on: push\njobs:\n'+Z+'  a:\n    needs: z\n    uses: %s\n'%E,'wcdef':'on: {workflow_call: {inputs: {x: {type: string, default: %s}}}}\n'%E+J('')[9:],'wcout':'on: {workflow_call: {outputs: {x: {value: %s}}}}\n'%E+J('')[9:]}
C={k+' '+c:w.replace('@',e).replace('#v','@v') for k,w in K.items() for c,e in ctx.items()}
o=pxlib.oracle(C)
if len(sys.argv)>1: C={k:v for k,v in C.items() if k.split()[0] in sys.argv[1:]}
R={}; import subprocess
W=feat.W+'/.github/workflows/w.yml'; env=dict(os.environ,HOME=os.environ['DT_HOME'])
for k,wf in C.items():
    open(W,'w').write(wf); p=subprocess.run([feat.S+'/bin-e0abca6/lci','plan','--json'],cwd=feat.W,env=env,capture_output=True,text=True)
    try: r=json.loads(p.stdout); R[k]=None if p.returncode==0 else r['error']['message']
    except Exception: R[k]='RAW '+(p.stdout+p.stderr)[-200:]
json.dump({'C':C,'o':o,'R':R},open('x/avail.json','w'))
n=0
for k in C:
    if o[k]['ok']!=(R[k] is None): n+=1; print(k,'| parser',o[k]['ok'],o[k].get('msg','')[:110],'| lci',str(R[k])[:200])
print(len(C),'cases',n,'differ', 'accepted by both',sum(o[k]['ok'] and R[k] is None for k in C))
