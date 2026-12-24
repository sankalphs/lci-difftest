import os,subprocess,json,shutil,base64
MJ=os.environ['MJ']; d=MJ+'/cm'
if os.path.exists(d): shutil.rmtree(d)
os.makedirs(d+'/.github/workflows'); env=dict(os.environ,HOME=os.environ['DT_HOME'],LCI_DOCKER='0')
open(d+'/.github/workflows/c.yml','w').write('''on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - env: {M: "${{ github.event.head_commit.message }}", A: "${{ github.event.head_commit.author.name }}", N: "${{ github.event.commits[0].message }}", E: "${{ github.event.head_commit.author.email }}"}
        run: |
          python3 -c "import os,json,base64; print('R::'+base64.b64encode(json.dumps([os.environ[k] for k in 'MANE']).encode()).decode())"
      - if: contains(github.event.head_commit.message, '[skip lint]')
        run: echo SKIPLINT
''')
def g(*a,inp=None,e={}): return subprocess.run(['git','-C',d,*a],check=True,env=dict(env,**e),capture_output=True,input=inp).stdout
g('init','-q','-b','m'); g('add','-A'); tree=g('write-tree').strip().decode()
msgs=[b'plain\n',b'"; echo DIFF; "\n',b"$(echo DIFF) `echo x` 'q' \\n %25 %0A\n\nbody\n\nTrailer: x\n",b'\n\nlead blank\n',b'trail   \n\n\n',b'::error::DIFF\n',b'title\n::set-output name=x::DIFF\n',b'tab\there \x1b[31mred\x1b[0m\n',b'crlf\r\nbody\r\n',b'\xe2\x80\xa8ls \xf0\x9f\x98\x80 e\xcc\x81\n',b'caf\xe9 latin\n',b'',b'no newline',b'${{ github.sha }}\n',b'# hash\n',b'x'*20000+b'\n',b'\x01\x7f ctl\n',b'EOF\nghadelimiter_1\n',b'fix [skip lint]\n',b' \n',b'--- a\n+++ b\n',b'\xef\xbb\xbfbom\n']
auth=[b'difftest',b'O\'Br"ien $(x)',b'dependabot[bot]',b'\xc3\x9cn\xc3\xaf \xf0\x9f\x98\x80',b'a, b; c',b'caf\xe9',b'::error::x','‮rtl'.encode()]
par=None
for i,m in enumerate(msgs):
    a=auth[i%len(auth)]
    raw=b'tree '+tree.encode()+b'\n'+(b'parent '+par.encode()+b'\n' if par else b'')+b'author '+a+b' <x@example.invalid> 1766500000 +0000\ncommitter '+a+b' <x@example.invalid> 1766500000 +0000\n\n'+m
    par=g('hash-object','-t','commit','-w','--stdin','--literally',inp=raw).strip().decode(); g('update-ref','refs/heads/m',par)
    p=subprocess.run(['lci','run','--json','--no-cache'],cwd=d,env=env,capture_output=True,text=True,timeout=60)
    try: j=json.loads(p.stdout)
    except Exception: print(repr(m[:40]),'NOJSON',p.stdout[:300],p.stderr[:300]); continue
    if not j['ok']: print(repr(m[:40]),str(j.get('error'))[:200],str(j['result']['failures'])[:500] if j.get('result') else ''); continue
    t=subprocess.run(['lci','logs','c.yml/j','--step','1','--tail','0'],cwd=d,env=env,capture_output=True,text=True).stdout
    r=[x for x in t.splitlines() if 'R::' in x and 'python3' not in x][0].split('R::')[1]
    v=json.loads(base64.b64decode(r)); 
    ex=m.decode('utf-8','replace').rstrip('\n')
    if v[0]!=ex or v[2]!='plain' or v[1]!=a.decode('utf-8','replace'): print('DIFF',repr(m[:50]),repr(v)[:300])
    for c in (['status'],['trace'],['list'],['plan'],['logs'],['run']):
        o=subprocess.run(['lci',*c],cwd=d,env=env,capture_output=True).stdout
        if b'\x1b' in o or b'\x7f' in o: print('ESC in',c,repr(m[:20]))
print('done')
