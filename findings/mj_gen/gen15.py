exec(open('gen1.py').read().split('# --- mj-names')[0])
q=lambda x: json.dumps(x,ensure_ascii=False)
base=F+'mj-ctr3/'
shutil.rmtree(base,ignore_errors=True)
P={'sp':'my tools','dol':'$HOME','sq':"it's",'col':'c:d','bs':'b\\s','uni':'\u00fcn\u00ef','nlx':'a;b','bt':'`x`','cmd':'$(echo z)','lead':' l','trail':'t ','star':'s*'}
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
y+="  dq:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    container: debian:12-slim\n    steps:\n      - run: |\n          mkdir -p '/tmp/q\"q'; echo '/tmp/q\"q' >> $GITHUB_PATH\n      - run: echo \"DIFF::after=1\"\n"
w(base+'.github/workflows/ci.yml',y)
