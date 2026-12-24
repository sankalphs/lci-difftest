exec(open('gen1.py').read().split('# --- mj-names')[0])
base=F+'mj-cachetar/'
shutil.rmtree(base,ignore_errors=True)
C={ # key: (path input, file made)
'plain':('c1/x.txt','c1/x.txt'),
'dash':('-d','-d/x.txt'),
'dashfile':('-x.txt','-x.txt'),
'ddash':('--cache','--cache/x.txt'),
'dashglob':('*-v.txt','-v.txt'),
'bst':('c2/*','c2/a\\tb.txt'),
'bsn':('c3/*','c3/dir\\new.txt'),
'bss':('c4/*','c4/a\\slash.txt'),
'bsbs':('c5/*','c5/a\\\\b.txt'),
'bsoct':('c6/*','c6/a\\101.txt'),
'nl':('c7/*','c7/a\nb.txt'),
'lead':('*c8.txt',' c8.txt'),
'trail':('c9*','c9.txt '),
'dq':('c10/*','c10/"a b".txt'),
'dqroot':('"q"*','"q" x'),
'sq':('c11/*',"c11/it's.txt"),
'tabf':('c12/*','c12/a\tb.txt'),
'cr':('c13/*','c13/a\rb.txt'),
'dirnl':('c14','c14/a\nb.txt'),
'dirbs':('c15','c15/a\\tb.txt'),
'exclbs':('c16/**','c16/s\\t/x.txt'),
'dashT':('-T*','-T c1'),
'dashC':('-C*','-C zz'),
'star':('c17/*','c17/a*b.txt'),
'uni':('c18/*','c18/e\u0301\u00e9.txt'),
'tilde':('?c19','~c19'),
'at':('@c20','@c20'),
'eq':('c21=1','c21=1'),
}
w(base+'c.json',json.dumps(C))
w(base+'mk.py','''import json,os
for k,(p,f) in json.load(open('c.json')).items():
    d=os.path.dirname(f)
    if d: os.makedirs(d,exist_ok=True)
    open(f,'w').write(k)
''')
w(base+'mv.py','''import json,os
os.makedirs('/tmp/x' if 0 else 'gone',exist_ok=True)
for i,(k,(p,f)) in enumerate(json.load(open('c.json')).items()):
    os.rename(f,'gone/%d'%i)
''')
w(base+'chk.py','''import json,os
for k,(p,f) in json.load(open('c.json')).items():
    print('DIFF::back_%s=%s'%(k,os.path.exists(f)))
''')
y='name: cachetar\non: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n      - uses: actions/checkout@v4\n      - run: python3 mk.py\n'
for k,(p,f) in C.items():
    y+="      - id: s_%s\n        continue-on-error: true\n        uses: actions/cache/save@v4\n        with: {path: %s, key: 'mj-%s-${{ github.run_id }}'}\n"%(k,json.dumps(p,ensure_ascii=False),k)
y+='      - run: python3 mv.py\n'
for k,(p,f) in C.items():
    y+="      - id: r_%s\n        continue-on-error: true\n        uses: actions/cache/restore@v4\n        with: {path: %s, key: 'mj-%s-${{ github.run_id }}'}\n"%(k,json.dumps(p,ensure_ascii=False),k)
y+='      - run: |\n          python3 chk.py\n'
for k in C: y+="          echo 'DIFF::hit_%s=${{ steps.s_%s.outcome }} ${{ steps.r_%s.outcome }} ${{ steps.r_%s.outputs.cache-hit }}'\n"%(k,k,k,k)
w(base+'.github/workflows/ci.yml',y)
