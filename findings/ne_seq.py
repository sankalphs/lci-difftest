import random,sys,glob,re
from ne_w import *
MODE=sys.argv[1]; SEED=int(sys.argv[2]); LIM=float(sys.argv[3]); REPLAY=sys.argv[4].split(',') if len(sys.argv)>4 else None
TREE=r'''import subprocess,os,hashlib
o=[]
for f in sorted(set(subprocess.run(["git","ls-files","-z","-c","-o","--exclude-standard"],capture_output=True).stdout.split(b"\0"))):
    if not f: continue
    f=os.fsdecode(f)
    if os.path.islink(f): o.append(f+" L "+os.readlink(f))
    elif os.path.isfile(f): o.append(f+" %d "%bool(os.stat(f).st_mode&0o100)+hashlib.md5(open(f,"rb").read()).hexdigest()[:6])
    else: o.append(f+" gone")
print("DIFF::"+"|".join(o))
'''
U='    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v5\n'
FILES={
'.github/workflows/ci.yml':'on: push\njobs:\n  tree:\n    outputs: {o: "${{ steps.x.outputs.o }}", m: "${{ steps.x.outputs.m }}"}\n'+U+'''      - id: x
        run: |
          python3 tree.py; mkdir -p build; cat src/a.txt > build/out; echo "o=$(cat src/a.txt | tr -d '\\r')" >> $GITHUB_OUTPUT; echo "m=[$(cat src/m.txt)]" >> $GITHUB_OUTPUT
  git:
'''+U+'''        with: {fetch-depth: 0}
      - run: echo "DIFF::$(git log -3 --format='%h %s %an %P' | tr '\\n' '|') $(git branch --show-current) $(git status --porcelain | tr '\\n' '|') $(git describe --tags --always) $(git tag | tr '\\n' ' ')"
  ctx:
'''+U+'''      - run: echo "DIFF::${{ github.sha }} ${{ github.ref }} ${{ github.event.before }} ${{ github.event.created }} ${{ github.event.forced }}  ${{ github.event.head_commit.message }} v=${{ vars.V }} s=${{ secrets.S == 'one' }} e=$E ${{ hashFiles('src/**') }}"
  need:
    needs: tree
'''+U+'''      - run: echo "DIFF::${{ needs.tree.outputs.o }} $(cat build/out 2>/dev/null)"
  mat:
    needs: tree
    strategy: {matrix: {m: "${{ fromJSON(needs.tree.outputs.m) }}"}}
'''+U+'''      - run: echo "DIFF::${{ matrix.m }} $(cat src/b.txt)"
  t1:
'''+U+'''      - run: ./scripts/x.sh
      - run: python3 scripts/y.py src
  t2:
'''+U+'''      - run: cat data.txt | sed s/^/DIFF::/; ls | sed s/^/DIFF::/
  act:
'''+U+'''      - uses: ./act
      - run: test ! -e FAIL
''',
'.github/workflows/paths.yml':'on:\n  push:\n    paths: ["src/**"]\njobs:\n  p:\n'+U+'      - run: echo "DIFF::$(cat src/a.txt)"\n',
'.github/workflows/call.yml':'on:\n  push:\n    branches: [main, "b*"]\njobs:\n  c:\n    uses: ./.github/workflows/callee.yml\n    with: {v: "${{ vars.V }}"}\n',
'.github/workflows/callee.yml':'on:\n  workflow_call:\n    inputs: {v: {type: string}}\njobs:\n  z:\n'+U+'      - run: echo "DIFF::${{ inputs.v }} $(cat src/b.txt) ONE"\n',
'act/action.yml':'runs:\n  using: composite\n  steps:\n    - run: echo "DIFF::act one"\n      shell: bash\n',
'tree.py':TREE,'src/a.txt':'a1\n','src/b.txt':'b1\n','src/m.txt':'1,2','data.txt':'d\n','README':'r\n','scripts/x.sh':'#!/bin/sh\necho DIFF::x1 $(cat src/a.txt)\n','scripts/y.py':'import sys,os\nfor f in sorted(os.listdir(sys.argv[1])): print("DIFF::"+f, repr(open("src/"+f,"rb").read()) if os.path.isfile("src/"+f) else "dir")\n',
}
LY='secret_file: .env\nenv: {E: e1}\nvars: {V: v1}\n'
if 'task' in MODE: LY+='task_cache:\n  - job: ci.yml/t1\n    inputs: ["src/**","scripts/**"]\n  - job: ci.yml/t2\n    inputs: ["data.txt","*"]\n'
if 'iso' in MODE: LY+='isolate: true\n'
if 'dup' in MODE: LY+='reuse: [duplicate-legs]\n'
IGLY='ign' in MODE
FILES['.lci.yml']=LY; FILES['.gitignore']='build/\n.env\n__pycache__/\n'+('.lci.yml\n' if IGLY else '')
FILES['.env']='S=one\n'
ALLF=['src/a.txt','src/b.txt','data.txt','README','scripts/x.sh','scripts/y.py','act/action.yml','.github/workflows/callee.yml','.github/workflows/ci.yml']
def tog(p,a,b): return f'if grep -q "{a}" {p}; then sed -i "s/{a}/{b}/" {p}; else sed -i "s/{b}/{a}/" {p}; fi'
OPS={
 'ea':tog('src/a.txt','a1','a2'),'eb':tog('src/b.txt','b1','b2'),'em':tog('src/m.txt','1,2','2,3'),'ed':tog('data.txt','d','D'),'er':'echo r >> README',
 'ex':tog('scripts/x.sh','x1','x2'),'eact':tog('act/action.yml','one','two'),'ecal':tog('.github/workflows/callee.yml','ONE','TWO'),
 'ewf':tog('.github/workflows/ci.yml','test ! -e FAIL','test ! -e  FAIL'),
 'ca':'git add -A; git commit -qm m$RANDOM --allow-empty','cb':'git add -A; git commit -qm same --allow-empty','cu':'git commit -qam u','cp':'git add src; git commit -qm partial',
 'am':'git commit -q --amend --allow-empty -m amended','ama':'git add -A; git commit -q --amend --allow-empty --no-edit','stage':'git add src/a.txt',
 'rv':'git checkout -q -- .','rh':'git reset -q --hard','rh1':'git reset -q --hard HEAD~1','rs1':'git reset -q --soft HEAD~1','rm1':'git reset -q HEAD~1','revert':'git revert --no-edit HEAD',
 'swb':'git switch -q b1 || git switch -qc b1','swm':'git switch -q main','swd':'git checkout -q --detach','reb':'git rebase -q main || git rebase --abort','mrg':'git merge -q --no-edit main || git merge --abort',
 'new':'echo n > src/new.txt','new2':'echo n > "src/n é.txt"','fail':'if [ -e FAIL ]; then rm FAIL; else echo > FAIL; fi','rmn':'rm -f src/new*.txt "src/n é.txt"','clean':'git clean -qfd',
 'chm':'if [ -x scripts/x.sh ]; then chmod -x scripts/x.sh; else chmod +x scripts/x.sh; fi','chx':'git update-index --chmod=-x scripts/x.sh; git commit -qm chx',
 'case':'if [ -e data.txt ]; then git mv data.txt Data.txt; else git mv Data.txt data.txt; fi','crlf':'sed -i "s/\\r*$/\\r/" src/a.txt','lf':'sed -i "s/\\r$//" src/a.txt',
 'del':'rm src/b.txt','link':'rm -f src/b.txt; ln -s a.txt src/b.txt','dir':'rm src/b.txt; mkdir src/b.txt; echo x > src/b.txt/q',
 'tag':'git tag -f v$((RANDOM%3))','tagd':'git tag | head -1 | xargs git tag -d','orgd':'git update-ref -d refs/remotes/origin/main',
 'ups':'git branch -u origin/main','upsd':'git branch --unset-upstream',
 'ev':tog('.lci.yml','V: v1','V: v2'),'ee':tog('.lci.yml','E: e1','E: e2'),'es':tog('.env','one','two'),'stash':'git stash -q -u','pop':'git stash pop -q',
 'build':'echo junk > build/out','buildrm':'rm -rf build','acrlf':'git config core.autocrlf true; rm -f src/a.txt; git checkout -q src/a.txt','acrlfd':'git config --unset core.autocrlf; rm -f src/a.txt; git checkout -q src/a.txt',
 'attr':'echo "*.txt text eol=crlf" > .gitattributes','attrd':'rm .gitattributes','renorm':'git add --renormalize .; git commit -qm renorm','fm':'git config core.fileMode false','fmd':'git config core.fileMode true',
 'aut':'git config user.name u$((RANDOM%2))','gc':'git gc -q','touch':'touch src/a.txt','swp':'cp -p src/a.txt .git/a; mv .git/a src/a.txt',
}
if 'task' in MODE:
    for k in ('acrlf','acrlfd'): del OPS[k]
NOTES=set()
def digest(d,rid,key,leg):
    out=[]
    for i in range(1,9):
        p=f'{d}/.git/lci/runs/{rid}/{key}/{leg}/{i}.log'
        if os.path.exists(p): out+= [l[l.index('DIFF::'):] for l in open(p,errors='replace') if 'DIFF::' in l and 'echo' not in l]
    return ''.join(out)
SAVE={}
def legs(d,r):
    o={}
    for j in r['result']['jobs']:
        for l in j['legs']:
            rid=l.get('cached_from') or r['result']['run_id']
            k=(rid,j['key'],l['index'])
            if not l.get('cached'): SAVE[k]=digest(d,*k)
            o[j['key']+'#'+l['name']]=(l['status'],SAVE.get(k,'?LOST'),l.get('cached'))
        if not j['legs']: o[j['key']]=(j['status'],'',False)
    return o
CNT=[0]
def play(ops,name,verbose=False,stop=True):
    shutil.rmtree(f'{NE}/t/{name}x{CNT[0]}',ignore_errors=True); CNT[0]+=1
    d=repo(f'{name}x{CNT[0]}',FILES,modes=['scripts/x.sh'],commit=False)
    sh('git config user.email a@example.invalid; git config user.name u0; git add -A; git commit -qm init; git commit -q --allow-empty -m second',d)
    hits=0
    def check():
        nonlocal hits
        if MODE.startswith('slot'):
            os.environ.pop('LCI_SLOTS',None); a=run(d,'--no-cache','--isolate'); hits+=1
            os.environ['LCI_SLOTS']='0'; b=run(d,'--no-cache','--isolate'); os.environ.pop('LCI_SLOTS')
            if not a.get('result') or not b.get('result') or 'jobs' not in a['result']: return ('NORUN' if (a.get('error') or {}).get('code')==(b.get('error') or {}).get('code') else [('err',a.get('error'),b.get('error'))]),0
            A=legs(d,a);B=legs(d,b); return ([(k,A.get(k),B.get(k)) for k in sorted(set(A)|set(B)) if (A.get(k) or (0,0))[:2]!=(B.get(k) or (0,0))[:2]] or None),0
        a=run(d)
        if 'result' not in a or a.get('result') is None: return 'NORUN '+json.dumps(a.get('error'))[:200],0
        A=legs(d,a)
        c=[k for k in A if A[k][2]]; hits+=len(c)
        if not c: return None,0
        st0=sh('git status --porcelain; git rev-parse HEAD',d)
        b=run(d,'--no-cache'); B=legs(d,b)
        diff=[(k,A.get(k),B.get(k)) for k in sorted(set(A)|set(B)) if (A.get(k) or (0,0))[:2]!=(B.get(k) or (0,0))[:2]]
        return (diff or None),len(c)
    check()
    for i,o in enumerate(ops):
        r=subprocess.run(['bash','-c',OPS[o]],cwd=d,capture_output=True,text=True)
        e,n=check()
        if verbose: print(i,o,r.returncode,n,'' if not e else e)
        if e and not (isinstance(e,str)): return i,e,hits
    return None,None,hits
if REPLAY: print(play(REPLAY,f'sq{MODE}{SEED}',True)); sys.exit()
R=random.Random(SEED); t0=time.time(); n=steps=H=0; sigs={}
W_=list(OPS)+['ca']*10+['rh1']*2+['ama']*2+['rv']*2+['cu']*2+['swm']*3+['swb']*3
while time.time()-t0<LIM:
    ops=[R.choice(W_) for _ in range(20)]; n+=1
    i,e,h=play(ops,f'sq{MODE}{SEED}'); H+=h; steps+=20 if i is None else i+1
    if i is None: continue
    ops=ops[:i+1]; key=lambda e:tuple(sorted({x[0] for x in e}))
    k0=key(e)
    if k0 in sigs and sigs[k0]>1: sigs[k0]+=1; continue
    # shrink
    ch=True
    while ch and time.time()-t0<LIM+25:
        ch=False
        for j in range(len(ops)-1):
            c=ops[:j]+ops[j+1:]; i2,e2,_=play(c,f'sq{MODE}{SEED}')
            if i2 is not None: ops,e,ch=c[:i2+1],e2,True; break
    sigs[k0]=sigs.get(k0,0)+1
    print('FOUND',','.join(ops)); [print('   ',x[0],'cached:',repr(x[1])[:230],'fresh:',repr(x[2])[:230]) for x in e[:3]]; sys.stdout.flush()
print(MODE,SEED,'histories',n,'steps',steps,'cached legs',H)
