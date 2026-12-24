import os,subprocess,json,shutil
MJ=os.environ['MJ']; b=MJ+'/hp'
if os.path.exists(b): shutil.rmtree(b)
env=dict(os.environ,HOME=os.environ['DT_HOME'])
W='''on: push
jobs:
  h:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: echo "$GITHUB_WORKSPACE" && cat f.txt && test -f "$GITHUB_WORKSPACE/f.txt"
      - run: test -n '${{ hashFiles('**/f.txt') }}'
      - uses: ./a/n
      - uses: ./a/c
      - uses: actions/upload-artifact@v4
        with: {name: x, path: "${{ github.workspace }}/f.txt"}
      - uses: actions/cache@v4
        with: {path: "${{ github.workspace }}/f.txt", key: k}
  c:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - uses: actions/checkout@v4
      - run: cat f.txt && test -f "$GITHUB_WORKSPACE/f.txt"
      - run: test -n '${{ hashFiles('**/f.txt') }}'
      - uses: ./a/c
  d:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: docker://alpine:3.20
        with: {entrypoint: cat, args: f.txt}
      - uses: ./a/d
'''
for n in ['plain','my repo','a,b',"it's",'q"q','$HOME','$(echo x)','a=b','a&b','ünï','n\nl','t\tb','b\\s','[a]','st*r','{a,b}','#h','%20','-dash',' lead','trail ','a;b','😀','a@b','~x','!x','(p)']:
    d=b+'/'+n; os.makedirs(d+'/.github/workflows'); open(d+'/.github/workflows/c.yml','w').write(W); open(d+'/f.txt','w').write('x\n')
    for k,t in (('n','runs: {using: node20, main: m.js}'),('c','runs:\n  using: composite\n  steps: [{run: "test -f $GITHUB_ACTION_PATH/action.yml || test -f \\"$GITHUB_ACTION_PATH/action.yml\\"", shell: sh}]'),('d','runs: {using: docker, image: Dockerfile}')):
        os.makedirs(d+'/a/'+k); open(d+'/a/'+k+'/action.yml','w').write('name: x\ndescription: x\n'+t+'\n')
    open(d+'/a/n/m.js','w').write('console.log(1)\n'); open(d+'/a/d/Dockerfile','w').write('FROM alpine:3.20\nCMD ["cat","f.txt"]\n')
    g=lambda *a: subprocess.run(['git','-C',d,*a],check=True,env=env,capture_output=True)
    g('init','-q','-b','m'); g('add','-A'); g('-c','user.name=x','-c','user.email=x@example.invalid','commit','-qm','x')
    for ex in ([],['--isolate']):
        p=subprocess.run(['lci','run','--json','--no-cache',*ex],cwd=d,env=env,capture_output=True,text=True,timeout=100)
        try: j=json.loads(p.stdout)
        except Exception: print(repr(n),ex,'NOJSON',p.stdout[:200],p.stderr[:200]); continue
        if not j['ok']: print(repr(n),ex,[(f['job'],f['step'],f['step_name'],(f.get('error') or '')[:200],f['tail'][-2:]) for f in j['result']['failures']])
        elif j['result'].get('gaps'): print(repr(n),ex,j['result']['gaps'])
print('done')
