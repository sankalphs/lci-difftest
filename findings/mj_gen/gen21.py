exec(open('gen1.py').read().split('# --- mj-names')[0])
q=lambda x: json.dumps(x,ensure_ascii=False)
base=F+'mj-artpat2/'
shutil.rmtree(base,ignore_errors=True)
N=['a[1]','{b,c}','!neg','#hash','p+(x)','@(z)',' lead','trail ','.dot','é','e\u0301','A[1]','x y','-d','a$b','%41','~t','a(b)','w^','b','c','a1','..','...','[!q]','a,b','a;b','(1)']
P=['a[1]','a\\[1\\]','{b,c}','\\{b,c\\}','!neg','!*','\\!neg','#hash','\\#hash','p+(x)','p*','@(z)','@(b|c)','*','.*','é','e\u0301','?','[a-c]*','[!a]*','[^a]*',' lead','trail ',' *','* ','~*','%41','-*','a(b)','+(a|b)*','!(a*)','w^','[[:alpha:]]','..','...','.+(.)','[!q]','(1)','**','x y','x*y','','?(b)','{a,b}*','{1..3}','*[1]','a\\$b']
y='on: push\njobs:\n  up:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    strategy:\n      fail-fast: false\n      matrix:\n        n: %s\n    steps:\n      - run: echo x > f.txt\n      - uses: actions/upload-artifact@v4\n        with: {name: "${{ matrix.n }}", path: f.txt}\n'%q(N)
for g in range(0,len(P),16):
    y+='  dl%d:\n    needs: up\n    if: always()\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n'%(g//16)
    for i,p in enumerate(P[g:g+16]):
        y+="      - {id: s%d, continue-on-error: true, uses: actions/download-artifact@v4, with: {pattern: %s, path: 'd%d_%d'}}\n"%(i,q(p),g//16,i)
        y+="      - run: echo \"DIFF::p%d=${{ steps.s%d.outcome }} $(ls -A1 d%d_%d 2>/dev/null | sort | base64 -w0)\"\n"%(g+i,i,g//16,i)
y+="  one:\n    needs: up\n    if: always()\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n"
for i,n in enumerate(N):
    y+="      - {id: s%d, continue-on-error: true, uses: actions/download-artifact@v4, with: {name: %s, path: 'o%d'}}\n      - run: echo \"DIFF::n%d=${{ steps.s%d.outcome }} $(ls -A1 o%d 2>/dev/null)\"\n"%(i,q(n),i,i,i,i)
w(base+'.github/workflows/ci.yml',y)
base=F+'mj-ctrup/'
shutil.rmtree(base,ignore_errors=True)
w(base+'my app/f 1.txt','x\n'); w(base+'f.txt','x\n')
y='on: push\njobs:\n'
D=['my app','-d',"it's",'a$b','é','(x)','a;b','[z]','.h',' l']
for j,c in (('host',''),('ctr','    container: node:22-bookworm-slim\n')):
    y+='  %s:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n%s    steps:\n'%(j,c)
    for i,d in enumerate(D):
        y+="      - {id: c%d, env: {D: %s}, run: 'mkdir -p \"co/$D/my app\"; echo x > \"co/$D/my app/f 1.txt\"; echo y > \"co/$D/f.txt\"'}\n"%(i,q(d))
        y+="      - {id: h%d, continue-on-error: true, env: {H: \"${{ hashFiles(%s) }}\", D: %s}, run: 'echo \"DIFF::h%d=$H ${{ steps.c%d.outcome }} $(ls \"co/$D\" | wc -l)\"'}\n"%(i,"'co/%s/**/*.txt'"%d.replace("'","''"),q(d),i,i)
        y+="      - {id: u%d, continue-on-error: true, uses: actions/upload-artifact@v4, with: {name: %s, path: %s, include-hidden-files: true}}\n"%(i,q('%s-%d'%(j,i)),q('co/'+d+'/my app'))
        y+="      - {id: a%d, continue-on-error: true, uses: actions/cache/save@v4, with: {path: %s, key: \"%s-%d-${{ github.run_id }}\"}}\n"%(i,q('co/'+d+'/my app'),j,i)
        y+="      - {id: q%d, continue-on-error: true, uses: actions/cache/restore@v4, with: {path: %s, key: \"%s-%d-${{ github.run_id }}\"}}\n      - {continue-on-error: true, uses: actions/download-artifact@v4, with: {name: %s, path: %s}}\n      - env: {D: %s}\n        run: 'echo \"DIFF::q%d=${{ steps.q%d.outputs.cache-hit }} $(ls -A \"dl/$D\")\"'\n"%(i,q('co/'+d+'/my app'),j,i,q('%s-%d'%(j,i)),q('dl/'+d),q(d),i,i)
        y+="      - run: 'echo \"DIFF::r%d=${{ steps.u%d.outcome }} ${{ steps.a%d.outcome }}\"'\n"%(i,i,i)
w(base+'.github/workflows/ci.yml',y)
