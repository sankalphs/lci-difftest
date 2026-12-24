exec(open('gen1.py').read().split('# --- mj-names')[0])
src=open('gen1.py').read(); s=src.index('names={'); e=src.index("mk='''"); exec(src[s:e])
for v in ('mj-tree2','mj-tree2-iso'):
    base=F+v+'/'
    shutil.rmtree(base,ignore_errors=True)
    for k,n in names.items():
        w(base+'t/'+k+'/'+n,k+'\n'); w(base+'flat/'+n,k+'\n')
    w(base+'.gitattributes','''* -text
crlf/* text eol=crlf
lf/* text eol=lf
auto/* text=auto
bin/* binary
exp/* export-ignore
sub/* export-subst
id/* ident
u16/* text working-tree-encoding=UTF-16LE eol=crlf
"q \\"x\\".txt" text eol=crlf
foo/* filter=nofilter
''')
    for d in ('crlf','lf','auto','bin'):
        w(base+d+'/a.txt','a\nb\n'); w(base+d+'/c.txt','a\r\nb\r\n'); w(base+d+'/m.txt','a\r\nb\nc\r')
    w(base+'exp/a.txt','x\n'); w(base+'sub/a.txt','$Format:%an$\n'); w(base+'id/a.txt','$Id$\n$Id: foo $\n'); w(base+'q "x".txt','a\nb\n')
    w(base+'u16/a.txt','a\u00e9\r\n'.encode('utf-16-le'),'wb')
    w(base+'foo/a.txt','x\n')
    w(base+'.gitignore','ign/*\n!ign/keep.txt\n*.log\n')
    w(base+'ign/keep.txt','k\n'); w(base+'empty.txt',''); w(base+'sparse.bin',b'\0'*200000,'wb')
    w(base+'run.sh','#!/bin/sh\necho ran\n'); w(base+'no.sh','#!/bin/sh\necho ran\n'); w(base+'my run.sh','#!/bin/sh\necho ran\n')
    w(base+'dirt/x.txt','x\n')
    links={'l/abs':'/etc/hostname','l/dang':'nope','l/loop':'loop','l/up':'../../outside','l/dir':'../t','l/dirslash':'../t/','l/dot':'.','l/self':'../l','l/sp':'../flat/a b.txt','l/nl':'../flat/new\nline.txt','l/ note':'x y ','l/thr/x':'../dir/sp','l/abs dir':'/usr','l/long':'x'*300,'l/uni':'../flat/\u00e9.txt','l/trail ':'../empty.txt','root':'.','-l':'empty.txt'}
    cfg={'exec':['run.sh','my run.sh','t/dash/-rf'],'symlinks':links,'ignore_markers':[]}
    if v.endswith('iso'): cfg['lci_args']=['--isolate']
    w(base+'difftest.json',json.dumps(cfg))
    w(base+'tree.py','''import os,sys,json,hashlib,stat
def ent(p):
    s=os.lstat(p)
    if stat.S_ISLNK(s.st_mode): return 'L '+os.readlink(p)
    if stat.S_ISDIR(s.st_mode): return 'D '+oct(s.st_mode&0o777)
    return 'F %o %d %s'%(s.st_mode&0o777,s.st_size,hashlib.md5(open(p,'rb').read()).hexdigest()[:8])
r={}
for a,b,c in os.walk('.'):
    if a=='.': b[:]=[x for x in b if x!='.git']
    for x in b+c:
        p=os.path.join(a,x); r[p]=ent(p)
import collections
g=collections.OrderedDict()
for p in sorted(r):
    k=p.split('/')[1]; g.setdefault(k,{})[p]=r[p]
for i,(k,v) in enumerate(g.items()):
    print('DIFF::tr_%s=%s'%(''.join(c if c.isascii() and c.isalnum() else '_' for c in k),json.dumps(v)))
''')
    w(base+'.github/workflows/ci.yml','''name: tree
on:
  push:
    paths: ['t/**']
jobs:
  tree:
    runs-on: ubuntu-latest
    timeout-minutes: 6
    steps:
      - uses: actions/checkout@v4
      - run: python3 tree.py
      - run: |
          echo "DIFF::status=$(git status --porcelain | base64 -w0)"
          echo "DIFF::lsf=$(git ls-files | base64 -w0)"
          echo "DIFF::lsfs=$(git ls-files -s | md5sum)"
          echo "DIFF::eol=$(git ls-files --eol crlf lf auto bin u16 'q*' | base64 -w0)"
          echo "DIFF::qp=$(git config core.quotepath)"
          echo "DIFF::fm=$(git config core.filemode) $(git config core.symlinks) $(git config core.ignorecase) $(git config core.precomposeunicode)"
          ./run.sh | sed 's/^/DIFF::runsh=/'
          ./my\\ run.sh | sed 's/^/DIFF::myrun=/'
          ./no.sh 2>&1 | grep -c denied | sed 's/^/DIFF::nosh=/'
      - continue-on-error: true
        id: h_t
        run: echo 'DIFF::h_t=${{ hashFiles('t/**') }}'
      - continue-on-error: true
        id: h_flat
        run: echo 'DIFF::h_flat=${{ hashFiles('flat/*') }}'
      - continue-on-error: true
        id: h_eol
        run: echo 'DIFF::h_eol=${{ hashFiles('crlf/*', 'u16/*', 'lf/*', 'auto/*') }}'
      - continue-on-error: true
        id: h_sp
        run: echo 'DIFF::h_sp=${{ hashFiles('l/sp') }}'
      - continue-on-error: true
        id: h_nl
        run: echo 'DIFF::h_nl=${{ hashFiles('l/nl') }}'
      - continue-on-error: true
        id: h_dir
        run: echo 'DIFF::h_dir=${{ hashFiles('l/dir/**') }}'
      - continue-on-error: true
        id: h_uni
        run: echo 'DIFF::h_uni=${{ hashFiles('l/uni') }}'
      - continue-on-error: true
        id: h_dang
        run: echo 'DIFF::h_dang=${{ hashFiles('l/dang') }}'
      - continue-on-error: true
        id: h_l
        run: echo 'DIFF::h_l=${{ hashFiles('l/*') }}'
      - continue-on-error: true
        id: h_loop
        run: echo 'DIFF::h_loop=${{ hashFiles('l/loop') }}'
      - continue-on-error: true
        id: h_root
        run: echo 'DIFF::h_root=${{ hashFiles('root/lf/*') }}'
      - continue-on-error: true
        id: h_long
        run: echo 'DIFF::h_long=${{ hashFiles('l/long') }}'
      - continue-on-error: true
        id: h_thr
        run: echo 'DIFF::h_thr=${{ hashFiles('l/thr/x/*') }}'
      - continue-on-error: true
        id: h_note
        run: echo 'DIFF::h_note=${{ hashFiles('l/ note') }}'
      - continue-on-error: true
        id: h_dash
        run: echo 'DIFF::h_dash=${{ hashFiles('-l') }}'
      - continue-on-error: true
        id: h_all
        run: echo 'DIFF::h_all=${{ hashFiles('*.txt') }}'
      - run: |
          echo 'DIFF::ho_t=${{ steps.h_t.outcome }}'
          echo 'DIFF::ho_flat=${{ steps.h_flat.outcome }}'
          echo 'DIFF::ho_eol=${{ steps.h_eol.outcome }}'
          echo 'DIFF::ho_sp=${{ steps.h_sp.outcome }}'
          echo 'DIFF::ho_nl=${{ steps.h_nl.outcome }}'
          echo 'DIFF::ho_dir=${{ steps.h_dir.outcome }}'
          echo 'DIFF::ho_uni=${{ steps.h_uni.outcome }}'
          echo 'DIFF::ho_dang=${{ steps.h_dang.outcome }}'
          echo 'DIFF::ho_l=${{ steps.h_l.outcome }}'
          echo 'DIFF::ho_loop=${{ steps.h_loop.outcome }}'
          echo 'DIFF::ho_root=${{ steps.h_root.outcome }}'
          echo 'DIFF::ho_long=${{ steps.h_long.outcome }}'
          echo 'DIFF::ho_thr=${{ steps.h_thr.outcome }}'
          echo 'DIFF::ho_note=${{ steps.h_note.outcome }}'
          echo 'DIFF::ho_dash=${{ steps.h_dash.outcome }}'
          echo 'DIFF::ho_all=${{ steps.h_all.outcome }}'
      - id: m
        run: |
          echo "m=$(ls flat | jq -Rsc 'split("\\n")|map(select(.!=""))')" >> "$GITHUB_OUTPUT"
          echo "f=$(find flat -type f -print0 | sort -z | jq -Rsc 'split("\\u0000")|map(select(.!=""))')" >> "$GITHUB_OUTPUT"
      - run: |
          echo "DIFF::mm=$(base64 -w0 <<< "$M")"
          echo "DIFF::ff=$(base64 -w0 <<< "$FF")"
        env: {M: "${{ steps.m.outputs.m }}", FF: "${{ steps.m.outputs.f }}"}
      - name: ann
        run: |
          for f in flat/*; do echo "::notice file=$f,line=1::x"; done
      - run: echo x > made.txt; chmod 000 empty.txt; chmod +x no.sh; ln -sfn t l/dang; touch "$(printf 'u\\nv')"
      - uses: actions/checkout@v4
      - run: |
          python3 tree.py | sed 's/^DIFF::tr/DIFF::again/'
          echo "DIFF::status2=$(git status --porcelain | base64 -w0)"
''')
