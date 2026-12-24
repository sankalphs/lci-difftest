exec(open('gen1.py').read().split('# --- mj-names')[0])
q=lambda x: json.dumps(x,ensure_ascii=False)
base=F+'mj-ctr2/'
shutil.rmtree(base,ignore_errors=True)
P={'sp':'my tools','dol':'$HOME','sq':"it's",'dq':'q"q','col':'c:d','bs':'b\\s','uni':'\u00fcn\u00ef','nlx':'a;b','bt':'`x`','cmd':'$(echo z)','lead':' l','trail':'t ','star':'s*'}
def body(ctr):
    y=''
    for k,d in P.items():
        y+="      - env: {D: %s}\n        run: |\n          mkdir -p \"/tmp/pp/$D\"; printf '#!/bin/sh\\necho %s\\n' > \"/tmp/pp/$D/mjt_%s\"; chmod +x \"/tmp/pp/$D/mjt_%s\"; echo \"/tmp/pp/$D\" >> \"$GITHUB_PATH\"\n"%(q(d),k,k,k)
    y+='      - run: |\n'+''.join('          echo "DIFF::path_%s=$(mjt_%s 2>/dev/null)"\n'%(k,k) for k in P)
    y+='''      - run: |
          mkdir -p "/tmp/my sh"; printf '#!/bin/sh\\necho "n=$#"; for a in "$@"; do echo "[$a]" | sed "s#/.*/##;s#[0-9a-f-]*\\\\.sh##"; done; exit 0\\n' > "/tmp/my sh/s"; chmod +x "/tmp/my sh/s"; cp "/tmp/my sh/s" /tmp/s1; mkdir -p /tmp/o
'''
    for i,(sh) in enumerate(['/tmp/s1 {0}','/tmp/s1 "a b" {0}',"/tmp/s1 'a b' {0}",'/tmp/s1 a\\ b {0}','/tmp/s1 "{0}"','/tmp/s1 "a\\"b" {0}','"/tmp/my sh/s" {0}','/tmp/s1 $HOME {0}','/tmp/s1 -x "" {0}','/tmp/s1 a  b {0} c','/tmp/s1 `x` {0}','/tmp/s1 {0} "x{0}y"']):
        y+="      - id: sh%d\n        continue-on-error: true\n        shell: %s\n        run: hello\n"%(i,q(sh))
    y+='      - run: |\n'+''.join("          echo 'DIFF::sh%d=${{ steps.sh%d.outcome }}'\n"%(i,i) for i in range(12))
    return y
y='on: push\njobs:\n'
y+='  ctr:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    container: {image: "debian:12-slim"}\n    steps:\n'+body(1)
y+='  host:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n'+body(0)
O={'o1':'--env "OX=a b"','o2':"--env 'OX=a b'",'o3':'-e OX=a\\ b','o4':'-e "OX=a\\"b"','o5':'-e OX=$HOME','o6':'-e OX="a b"','o7':'-e "OX=it\'s"','o8':'  -e   OX=1  ','o9':'-e OX=a\n-e OY=b','o10':'-e "OX=\u00fc \U0001f600"','o11':'-e "OX=a,b" --label "x y=z w"','o12':'-e OX=a;b','o13':'-e "OX=`x`"','o14':'-e "OX=a\\\\b"','o15':'-e OX=\'"a"\'','o16':'-e "OX="'}
for k,o in O.items():
    y+='''  %s:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    container: {image: "alpine:3.20", options: %s}
    services:
      s: {image: "alpine:3.20", options: %s, command: "sleep 60"}
    steps:
      - run: echo "DIFF::ox=$(printf %%s "$OX" | base64 | tr -d '\\n') $OY"
      - run: echo done
'''%(k,q(o),q(o))
# docker actions
A={'ent':('entrypoint: "/my dir/e.sh"','Dockerfile'),'file':('','My Dockerfile'),'ent2':("entrypoint: '/e2$x.sh'",'Dockerfile'),'pre':('pre-entrypoint: "/my dir/e.sh"\n  entrypoint: /e.sh\n  post-entrypoint: "/my dir/e.sh"','Dockerfile'),'envk':('env: {"MY VAR": v1, "A.B": v2, "E=F": v3, "\u00fc": v4}','Dockerfile'),'lower':('','dockerfile'),'uni':('','D\u00fc.Dockerfile'),'dotd':('','./sub dir/Dockerfile')}
for k,(ex,df) in A.items():
    d=base+'d/'+k+'/'
    w(d+'action.yml','name: x\ndescription: x\ninputs: {"in put": {description: x, default: "d e"}, "a.b-c": {description: x, default: z}}\nruns:\n  using: docker\n  image: %s\n  %s\n'%(q(df),ex))
    dd=os.path.dirname(df)
    w(d+df,'FROM alpine:3.20\nCOPY e.sh /e.sh\nCOPY e.sh "/my dir/e.sh"\nCOPY e.sh \'/e2$x.sh\'\nRUN chmod +x /e.sh "/my dir/e.sh" \'/e2$x.sh\'\nENTRYPOINT ["/e.sh"]\n'.replace('COPY e.sh "/my dir/e.sh"','COPY ["e.sh","/my dir/e.sh"]').replace("COPY e.sh '/e2$x.sh'",'COPY ["e.sh","/e2\\\\$x.sh"]').replace("RUN chmod +x /e.sh \"/my dir/e.sh\" '/e2$x.sh'",'RUN chmod +x /e*.sh "/my dir/e.sh"'))
    w(d+(dd+'/' if dd else '')+'e.sh','#!/bin/sh\necho "DIFF::d_$K=$(basename "$0") $(tr \'\\0\' \'\\n\' < /proc/self/environ | grep \'^INPUT\\|^MY VAR\\|^A\\.B\\|^E=\\|^\u00fc\' | sort | base64 | tr -d \'\\n\')"\n')
y+='  act:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n      - uses: actions/checkout@v4\n'
for k in A: y+="      - id: d_%s\n        continue-on-error: true\n        uses: ./d/%s\n        env: {K: %s}\n"%(k,k,k)
y+='      - run: |\n'+''.join("          echo 'DIFF::oc_%s=${{ steps.d_%s.outcome }}'\n"%(k,k) for k in A)
w(base+'.github/workflows/ci.yml',y)
