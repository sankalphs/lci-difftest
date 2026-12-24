import os,json,shutil
F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','fixtures','')
def w(p,s,mode='w'):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    open(p,mode,**({} if 'b' in mode else {'encoding':'utf-8','newline':''})).write(s)
# --- mj-names : odd file names made in the job
names={
 'dash':'-rf','dash2':'--name','sp':'a b.txt','lead':' lead.txt','trail':'trail.txt ','trailsp2':'dir /x.txt','nl':'new\nline.txt','tab':'t\tab.txt','cr':'c\rr.txt',
 'star':'st*r.txt','qm':'q?m.txt','br':'b[a]r.txt','brace':'b{a,b}.txt','dq':'d"q.txt','sq':"s'q.txt",'pct':'p%25q.txt','pctA':'p%0Aq.txt','colon':'a:b.txt','pipe':'a|b.txt','lt':'a<b>.txt',
 'bs':'back\\slash.txt','con':'con','aux':'aux.txt','dots':'...','dotend':'end.','nfc':'\u00e9.txt','nfd':'e\u0301.txt','case1':'Case.txt','case2':'case.txt','emoji':'\U0001f600.txt',
 'long':'L'*200+'.txt','hash':'#x.txt','bang':'!x.txt','tilde':'~x.txt','dollar':'$(echo x).txt','bt':'`x`.txt','amp':'a&b;c.txt','zwsp':'z\u200bw.txt','rtl':'r\u202etxt.exe','bom':'\ufeffb.txt','nbsp':'\u00a0n\u00a0','esc':'e\x1b[31mx.txt','del':'d\x7f.txt','ls':'l\u2028s.txt','nel':'n\x85l.txt','eq':'a=b.txt','plus':'a+b.txt','comma':'a,b.txt','at':'@x.txt','paren':'(x).txt','caret':'^x.txt','semi':'x;y','gitk':'.gitkeep','hid':'.hid den','ds':'a  b','bidi':'\u202a',
}
mk='''import json,os,sys
N=json.load(open('names.json'))
for k,n in N.items():
    for base in ('f/'+k,'all/'+k,'flat'):
        p=os.path.join(base,n); os.makedirs(os.path.dirname(p),exist_ok=True)
        open(p,'w').write(k)
'''
ls='''import os,sys,json
d,pre=sys.argv[1:3]
r=[]
for a,b,c in os.walk(d):
    for x in b+c: r.append(os.path.relpath(os.path.join(a,x),d))
r.sort()
print('DIFF::'+pre+'='+json.dumps(r))
'''
base=F+'mj-names/'
shutil.rmtree(base,ignore_errors=True)
w(base+'names.json',json.dumps(names)); w(base+'mk.py',mk); w(base+'ls.py',ls)
y='name: mj-names\non: push\njobs:\n'
y+='''  hash:
    runs-on: ubuntu-latest
    timeout-minutes: 6
    steps:
      - uses: actions/checkout@v4
      - run: python3 mk.py
      - run: |
          echo 'DIFF::h_all=${{ hashFiles('all/**') }}'
          echo 'DIFF::h_flat=${{ hashFiles('flat/*') }}'
          echo 'DIFF::h_txt=${{ hashFiles('flat/*.txt') }}'
'''
for k,n in names.items():
    y+="          echo 'DIFF::h_%s=${{ hashFiles('f/%s/**') }}'\n"%(k,k)
def group(ks,j):
    global y
    y+='''  %s:
    runs-on: ubuntu-latest
    timeout-minutes: 6
    steps:
      - uses: actions/checkout@v4
      - run: python3 mk.py
'''%j
    for k in ks:
        y+='''      - id: u_%s
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with: {name: mj-%s, path: f/%s, include-hidden-files: true, compression-level: 0}
'''%(k,k,k)
    y+='''      - run: |
          echo start
'''
    for k in ks: y+="          echo 'DIFF::u_%s=${{ steps.u_%s.outcome }}'\n"%(k,k)
    y+='''      - uses: actions/download-artifact@v4
        continue-on-error: true
        id: dl
        with: {pattern: mj-*, path: dl}
      - run: python3 ls.py dl dl_%s
      - run: echo 'DIFF::dl_oc=${{ steps.dl.outcome }}'
'''%j
ks=list(names)
group(ks,'up')
y+='''  cache:
    runs-on: ubuntu-latest
    timeout-minutes: 6
    steps:
      - uses: actions/checkout@v4
      - run: python3 mk.py
      - uses: actions/cache/save@v4
        id: s
        with: {path: all, key: "mj-n1-${{ github.run_id }}"}
      - run: mv all gone1
      - uses: actions/cache/restore@v4
        id: r
        with: {path: all, key: "mj-n1-${{ github.run_id }}"}
      - run: |
          echo 'DIFF::hit=${{ steps.r.outputs.cache-hit }}'
          python3 ls.py all c_all
      - uses: actions/cache/save@v4
        continue-on-error: true
        id: s2
        with:
          path: |
            f/*/*.txt
            f/dash/-rf
          key: "mj-n2-${{ github.run_id }}"
      - run: mv f gone2
      - uses: actions/cache/restore@v4
        continue-on-error: true
        id: r2
        with:
          path: |
            f/*/*.txt
            f/dash/-rf
          key: "mj-n2-${{ github.run_id }}"
      - run: |
          echo 'DIFF::s2=${{ steps.s2.outcome }} ${{ steps.r2.outcome }} ${{ steps.r2.outputs.cache-hit }}'
          mkdir -p f; python3 ls.py f c_f
'''
w(base+'.github/workflows/ci.yml',y)
