exec(open('gen1.py').read().split('# --- mj-names')[0])
q=lambda x: json.dumps(x,ensure_ascii=False)
base=F+'mj-ctr/'
shutil.rmtree(base,ignore_errors=True)
D={'plain':'p','sp':'my app','sq':"it's",'dq':'q"q','dol':'$HOME','cmd':'$(echo x)','bt':'`x`','bs':'b\\s','amp':'a&b;c','uni':'\u00fcn\u00ef','dash':'-d','colon':'c:d','tab':'t\tb','comma':'a,b','eq':'k=v','star':'s*','hash':'#h','excl':'!x','tilde':'~t','nl':'n\nl','dqsp':'"a b"','sqsp':"'a b'",'pct':'p%20q','at':'x@y','bse':'b\\','spd':'a b/c d','lead':'x/ l','trail':'t /y'}
for k,d in D.items():
    w(base+'n/'+d+'/action.yml',"name: x\ndescription: x\ninputs: {k: {description: k}}\noutputs: {o: {description: o}}\nruns: {using: node20, main: 'm n.js', post: post.js}\n")
    w(base+'n/'+d+'/m n.js',"const fs=require('fs');console.log('DIFF::n_'+process.env.INPUT_K+'='+JSON.stringify(require('path').basename(__dirname)));fs.appendFileSync(process.env.GITHUB_OUTPUT,'o=ok\\n')\n")
    w(base+'n/'+d+'/post.js',"console.log('post')\n")
    w(base+'c/'+d+'/action.yml',"name: x\ndescription: x\ninputs: {k: {description: k}}\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: |\n        echo \"DIFF::c_${{ inputs.k }}=$(cat \"$GITHUB_ACTION_PATH/data\")\"\n    - shell: bash\n      working-directory: ${{ github.action_path }}\n      run: |\n        echo \"DIFF::cw_${{ inputs.k }}=$(cat data)\"\n")
    w(base+'c/'+d+'/data',k)
def job(id,ctr):
    y='  %s:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n%s    defaults: {run: {shell: bash}}\n    steps:\n      - uses: actions/checkout@v4\n'%(id,ctr)
    for k,d in D.items():
        y+="      - id: w_%s\n        continue-on-error: true\n        working-directory: %s\n        run: echo \"DIFF::w_%s=$(cat data) $(basename \"$PWD\" | base64)\"\n"%(k,q('c/'+d),k)
        y+="      - id: n_%s\n        continue-on-error: true\n        uses: %s\n        with: {k: %s}\n"%(k,q('./n/'+d),k)
        y+="      - id: c_%s\n        continue-on-error: true\n        uses: %s\n        with: {k: %s}\n"%(k,q('./c/'+d),k)
    y+="      - if: always()\n        run: |\n"+''.join("          echo 'DIFF::oc_%s=${{ steps.w_%s.outcome }} ${{ steps.n_%s.outcome }} ${{ steps.c_%s.outcome }} ${{ steps.n_%s.outputs.o }}'\n"%((k,)*5) for k in D)
    return y
y='on: push\njobs:\n'+job('ctr','    container: debian:12-slim\n')+job('host','')
# quoting of docker options
y+='''  opt:
    runs-on: ubuntu-latest
    timeout-minutes: 6
    container:
      image: ' alpine:3.20 '
      env: {"MY VAR": v1, "A.B": v2, "A-B": v3, "E=F": v4, "Q\\"Q": v5, "\\u00fc": v6}
      volumes: ["/tmp/a b:/x y", "/tmp/mjq:/q$x", "/tmp/it's:/it's"]
    steps:
      - run: |
          i=0; for d in "/x y" '/q$x' "/it's"; do i=$((i+1)); [ -d "$d" ] && echo "DIFF::vol_$i=1"; done; true
          tr '\\0' '\\n' < /proc/self/environ | grep '^MY VAR\\|^A\\.B\\|^A-B\\|^E=\\|^Q\\|^\u00fc' | sort | base64 | tr -d '\\n' | sed 's/^/DIFF::env=/'
          echo
      - env: {"S V": v1, "S.B": v2, "S-B": v3, "S\\"Q": v5}
        run: |
          tr '\\0' '\\n' < /proc/self/environ | grep '^S' | grep v | sort | base64 | tr -d '\\n' | sed 's/^/DIFF::senv=/'
          echo
'''
base2=base
dk=[('a1','a b'),('a2','"a b" c'),('a3',"'a b' c"),('a4','a\\ b c'),('a5','$HOME ${X}'),('a6','`x` ; & |'),('a7','a "" b'),('a8',"a '' b"),('a9','"a\'b" "c\\"d"'),('a10','a\nb'),('a11','  a   b  '),('a12','-n x'),('a13','a\\\\b'),('a14','"unterminated x'),('a15',"it's x"),('a16','a\tb'),('a17','{"k": "v w"}'),('a18','*'),('a19','\u00e9 \U0001f600')]
y+='  args:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n'
for k,a in dk:
    y+="      - continue-on-error: true\n        id: %s\n        uses: docker://alpine:3.20\n        with: {entrypoint: /usr/bin/printf, args: %s}\n"%(k,q('"DIFF::%s=[%%s][%%s][%%s][%%s]\\n" '%k+a) if 0 else q('DIFF::%s=[%%s][%%s][%%s]\\n '%k+a))
y+="      - run: |\n"+''.join("          echo 'DIFF::oc_%s=${{ steps.%s.outcome }}'\n"%(k,k) for k,a in dk)
w(base+'.github/workflows/ci.yml',y)
