exec(open('gen1.py').read().split('# --- mj-names')[0])
q=lambda x: json.dumps(x,ensure_ascii=False).replace('\x7f','\\x7f').replace('\u2028','\\L').replace('\x85','\\N').replace('\ufeff','\\uFEFF')
s=open('gen4.py').read(); a=s.index('T={'); b=s.index("w(base+'t.json'"); exec(s[a:b])
def yq(v): return q(v).replace('${{','${{ \'${{\' }}')
base=F+'mj-dock/'
shutil.rmtree(base,ignore_errors=True)
K=[k for k in T if k not in('long','nul0','zero','flt','num','tru','date','neg','inf','null','sz','nfd','tie','at','amp','comma','star','bang','hash','stop','nlstop','dbg','endg','setenv')]
dirs={'plain':'p','sp':'a b','uni':'\u00fcn\u00ef','up':'UP','dol':'$(echo x)','sq':"it's",'colon':'c:d','comma':'a,b','at':'x@y','dash':'-d','dq':'q"q','eq':'k=v'}
for k,d in dirs.items():
    w(base+'act/'+d+'/action.yml','''name: x
description: x
inputs: {v: {description: v}, "in put": {description: x, default: d}}
runs:
  using: docker
  image: Dockerfile
  args: ["${{ inputs.v }}", "second"]
  env: {AV: "${{ inputs.v }}"}
''')
    w(base+'act/'+d+'/Dockerfile','FROM alpine:3.20\nCOPY e.sh /e.sh\nENTRYPOINT ["sh","/e.sh"]\n')
    w(base+'act/'+d+'/e.sh','''b() { printf %s "$1" | base64 | tr -d '\\n'; }
echo "DIFF::${K}_n=$#"
echo "DIFF::${K}_1=$(b "$1")"
echo "DIFF::${K}_2=$(b "$2")"
echo "DIFF::${K}_in=$(b "$INPUT_V")"
echo "DIFF::${K}_av=$(b "$AV")"
echo "DIFF::${K}_se=$(b "$SE")"
echo "DIFF::${K}_ge=$(b "$GE")"
''')
y='on: push\njobs:\n  c:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    container:\n      image: debian:12-slim\n      env:\n'
for k in K: y+='        CE_%s: %s\n'%(k,yq(T[k]))
y+='    env:\n'
for k in K: y+='      JE_%s: %s\n'%(k,yq(T[k]))
y+='    steps:\n      - id: s\n        env:\n'
for k in K: y+='          SE_%s: %s\n'%(k,yq(T[k]))
y+='        run: |\n          b() { printf %s "$1" | base64 -w0; }\n'
for k in K:
    y+=''.join('          echo "DIFF::%s_%s=$(b "$%s_%s")"\n'%(p.lower(),k,p,k) for p in ('CE','JE','SE'))
    y+="          { echo 'GE_%s<<MJ_D'; printf '%%s\\n' \"$SE_%s\"; echo MJ_D; } >> \"$GITHUB_ENV\"\n          { echo 'o_%s<<MJ_D'; printf '%%s\\n' \"$SE_%s\"; echo MJ_D; } >> \"$GITHUB_OUTPUT\"\n"%(k,k,k,k)
y+='      - env:\n'
for k in K: y+='          O_%s: ${{ steps.s.outputs.o_%s }}\n'%(k,k)
y+='        run: |\n          b() { printf %s "$1" | base64 -w0; }\n'
for k in K: y+=''.join('          echo "DIFF::%s_%s=$(b "$%s_%s")"\n'%(p.lower(),k,p,k) for p in ('GE','O'))
y+='      - run: |\n          mkdir -p "/tmp/a b" && cd "/tmp/a b" && echo "DIFF::cwd=$PWD"\n      - working-directory: /tmp/a b\n        run: echo "DIFF::wd=$PWD"\n'
y+='  d:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n      - uses: actions/checkout@v4\n'
for k in K:
    y+="      - run: |\n          { echo 'GE<<MJ_D'; printf '%%s\\n' \"$X\"; echo MJ_D; } >> \"$GITHUB_ENV\"\n        env: {X: %s}\n      - uses: ./act/p\n        continue-on-error: true\n        env: {K: v_%s, SE: %s}\n        with: {v: %s}\n"%(yq(T[k]),k,yq(T[k]),yq(T[k]))
y+='  e:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n      - uses: actions/checkout@v4\n'
for k,d in dirs.items():
    y+="      - uses: %s\n        id: a_%s\n        continue-on-error: true\n        env: {K: a_%s}\n        with: {v: x}\n"%(q('./act/'+d),k,k)
y+="      - run: |\n"+''.join("          echo 'DIFF::oc_%s=${{ steps.a_%s.outcome }}'\n"%(k,k) for k in dirs)
w(base+'.github/workflows/ci.yml',y)

# sparse checkout and submodules with odd names
src=open('gen1.py').read(); s=src.index('names={'); e=src.index("mk='''"); exec(src[s:e])
for v in ('mj-sparse',):
    base=F+v+'/'
    shutil.rmtree(base,ignore_errors=True)
    ds={k:n.split('/')[0] for k,n in names.items() if '\n' not in n and '\r' not in n and k!='tab'}
    for k,n in ds.items():
        w(base+n+'/f.txt',k+'\n'); w(base+'p/'+n+'/g.txt',k+'\n')
    w(base+'ls.py',open('gen1.py').read().split("ls='''")[1].split("'''")[0].replace("for a,b,c in os.walk(d):","for a,b,c in os.walk(d):\n    if '.git' in b: b.remove('.git')"))
    w(base+'difftest.json',json.dumps({'lci_args':['--isolate']}))
    y='on: push\njobs:\n'
    def job(id,extra):
        return "  %s:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n      - id: c\n        continue-on-error: true\n        uses: actions/checkout@v4\n        with:\n%s      - run: |\n          echo 'DIFF::oc=${{ steps.c.outcome }}'\n          echo \"DIFF::sp=$(cat .git/info/sparse-checkout | base64 -w0)\"\n          echo \"DIFF::ls=$(find . -name '?.txt' -print0 | sort -z | tr '\\0' '|' | base64 -w0)\"\n"%(id,extra)
    al=[n for n in ds.values()]
    def lst(xs): return '          sparse-checkout: '+q('\n'.join(xs))+'\n'
    y+=job('cone',lst([n for n in al if not n.startswith('-')]))+job('conep',lst(['p/'+n for n in al]))
    y+=job('nocone',lst(['/p/'+n+'/' for n in al])+'          sparse-checkout-cone-mode: false\n')
    grp={'g1':['sp','ds','nbsp','lead','trail'],'g2':['star','qm','br','brace'],'g3':['dq','sq','bs'],'g4':['hash','bang','tilde'],'g5':['uni' if 'uni' in ds else 'nfc','nfd','emoji','zwsp','bom'],'g6':['colon','pipe','lt','dollar','bt','amp','semi'],'g7':['dots','dotend','con'],'g8':['esc','del','ls','nel']}
    for g,ks in grp.items():
        y+=job('c_'+g,lst([ds[k] for k in ks]))
        y+=job('n_'+g,lst(['/'+ds[k]+'/' for k in ks])+'          sparse-checkout-cone-mode: false\n')
        y+=job('r_'+g,lst([ds[k] for k in ks])+'          sparse-checkout-cone-mode: false\n')
    w(base+'.github/workflows/ci.yml',y)
