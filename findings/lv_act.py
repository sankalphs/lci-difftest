# 84 action.yml cases (metadata syntax page), parser against lci.
# env: SCRATCH (work folder with bin-<commit>/lci and dt/lv), DT_HOME, PXDIR; see BRIEF.md
import json,sys,os,subprocess
os.environ['PXDIR']=os.environ.get('PXDIR','px')
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/px_fuzz',H]
import pxlib, lv_feat as feat
S=feat.S; W=S+'/dt/lv/w/act'; env=dict(os.environ,HOME=os.environ['DT_HOME'])
os.makedirs(W+'/.github/workflows',exist_ok=True); os.makedirs(W+'/a',exist_ok=True)
for c in ('git init -q -b main','git config user.name dt','git config user.email dt@example.com'): subprocess.run(c.split(),cwd=W,env=env)
open(W+'/.github/workflows/w.yml','w').write('on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: ./a\n')
open(W+'/a/i.js','w').write("console.log('main')"); open(W+'/a/p.js','w').write("console.log('pre')")
H='name: x\ndescription: y\n'; N='runs: {using: node24, main: i.js}\n'; Co='runs:\n  using: composite\n  steps:\n    - {run: echo hi, shell: bash'
C={}
for k,v in {'author':'me','branding':'{icon: award, color: green}','branding2':'{icon: nope, color: nope}','inputs':'{a: {description: x, required: true, default: 1, deprecationMessage: no}}','inputs2':'{a: {type: string}}','inputs3':'{a: {required: yes}}','inputs4':'{a: }','inputs5':'{a: {default: "${{ github.token }}"}}','inputs6':'{a: {default: "${{ secrets.X }}"}}','inputs7':'{a: {default: "${{ env.X }}"}}','inputs8':'{a: {default: "${{ runner.os }}"}}','inputs9':'{a: {default: "${{ hashFiles(\'x\') }}"}}','outputs':'{a: {description: x}}','outputs2':'{a: {value: x}}','env':'{A: b}','permissions':'{contents: read}','on':'push','jobs':'{}','timeout-minutes':'5'}.items():
    C['top %s: %s'%(k,v)]=H+k.rstrip('0123456789')+': '+v+'\n'+N
C['no name']='description: y\n'+N; C['no desc']='name: x\n'+N
for r in ['{using: node24, main: i.js, pre: p.js}','{using: node24, main: i.js, pre: p.js, pre-if: "runner.os == \'linux\'"}','{using: node24, main: i.js, post: p.js, post-if: "success()"}','{using: node24, main: i.js, post: p.js, post-if: "nope.x"}','{using: node24, main: i.js, post: p.js, post-if: "steps.x.outcome"}','{using: node24, main: i.js, pre: p.js, pre-if: "hashFiles(\'x\')"}','{using: node20, main: i.js}','{using: node16, main: i.js}','{using: node12, main: i.js}','{using: node22, main: i.js}','{using: node26, main: i.js}','{using: NODE24, main: i.js}','{using: nodejs, main: i.js}','{using: node24}','{using: node24, main: i.js, env: {A: b}}','{using: node24, main: i.js, args: [a]}','{using: node24, main: i.js, steps: []}','{main: i.js}','{using: composite}','{using: composite, steps: []}','{using: docker}','{using: docker, image: "docker://alpine:3.20", args: ["${{ inputs.x }}"], entrypoint: echo}','{using: docker, image: "docker://alpine:3.20", args: ["${{ env.x }}"], entrypoint: echo}','{using: docker, image: "docker://alpine:3.20", args: ["${{ github.ref }}"], entrypoint: echo}','{using: docker, image: "docker://alpine:3.20", args: x, entrypoint: echo}','{using: docker, image: "docker://alpine:3.20", env: {A: "${{ inputs.x }}"}, entrypoint: ls}','{using: docker, image: "docker://alpine:3.20", env: {A: "${{ github.ref }}"}, entrypoint: ls}','{using: docker, image: "docker://alpine:3.20", entrypoint: ls, options: x}','{using: docker, image: "docker://alpine:3.20", pre-entrypoint: ls, pre-if: "nope.x", entrypoint: ls}']:
    C['runs '+r]=H+'runs: '+r+'\n'
for s in ['name: "n ${{ github.ref }}"','id: x','if: always()','if: "secrets.X"','if: "hashFiles(\'x\')"','if: "inputs.x"','if: "${{ runner.os == \'Linux\' }}"','env: {A: "${{ secrets.X }}"}','env: {A: "${{ vars.X }}"}','env: {A: "${{ needs.x }}"}','env: {A: "${{ matrix.x }}"}','working-directory: /','continue-on-error: true','continue-on-error: "${{ inputs.x == 1 }}"','timeout-minutes: 3','background: true','with: {a: b}','entrypoint: x','shell2: x']:
    C['cstep '+s]=H+Co+', '+s+'}\n'
C['cstep noshell']=H+'runs: {using: composite, steps: [{run: echo}]}\n'
for x in ['{wait: [a]}','{wait-all: }','{cancel: a}','{parallel: [{run: echo, shell: bash}]}','{uses: ./b, timeout-minutes: 3}','{uses: ./b, shell: bash}','{uses: "docker://alpine:3.20", with: {args: ls}}','{uses: "$/a"}','{name: x}','{run: echo, shell: "${{ inputs.x || \'bash\' }}"}','{run: echo, shell: "perl {0}"}','{uses: actions/checkout}','{uses: "actions/checkout@${{ inputs.x }}"}','{run: "", shell: bash}']:
    C['csteps '+x]=H+'runs: {using: composite, steps: [%s]}\n'%x
o=pxlib.oracle(C,'action'); R={}; n=0
for k,a in C.items():
    open(W+'/a/action.yml','w').write(a)
    p=subprocess.run([S+'/bin-e0abca6/lci','run','--json','--no-cache'],cwd=W,env=env,capture_output=True,text=True,timeout=60)
    try: r=json.loads(p.stdout); f=(r.get('result') or {}).get('failures') or []; msg=(r.get('error') or {}).get('message'); t=(f[0].get('error') or f[0].get('tail') or '') if f else ''; gaps=(r.get('result') or {}).get('parity',{}).get('gaps') if r.get('result') else ''
    except Exception: msg,t,gaps='RAW',p.stderr[-200:],''
    R[k]=[p.returncode,msg,t,gaps]
    if o[k]['ok']!=(p.returncode==0): n+=1; print(k,'| parser',o[k]['ok'],o[k].get('msg','')[:120],'| lci',p.returncode,str(t or msg)[:220].replace('\n',' '))
json.dump({'C':C,'o':o,'R':R},open('x/act.json','w')); print(len(C),n)
