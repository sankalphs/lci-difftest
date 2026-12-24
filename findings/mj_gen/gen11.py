exec(open('gen1.py').read().split('# --- mj-names')[0])
base=F+'mj-min-ctrblank/'
shutil.rmtree(base,ignore_errors=True)
w(base+'my app/test.sh','echo tested\n')
for d,m in (('my act','index.js'),('act','main file.js')):
    w(base+'.github/actions/'+d+'/action.yml',"name: x\ndescription: x\nruns: {using: node20, main: '%s'}\n"%m)
    w(base+'.github/actions/'+d+'/'+m,"console.log('DIFF::node_%s=ran')\n"%('dir' if 'my' in d else 'main'))
def j(id,ctr): return '''  %s:
    runs-on: ubuntu-latest
    timeout-minutes: 5
%s    steps:
      - uses: actions/checkout@v4
      - id: wd
        continue-on-error: true
        working-directory: my app
        run: sh test.sh
      - id: dir
        continue-on-error: true
        uses: ./.github/actions/my act
      - id: main
        continue-on-error: true
        uses: ./.github/actions/act
      - run: echo "DIFF::outcome=${{ steps.wd.outcome }} ${{ steps.dir.outcome }} ${{ steps.main.outcome }}"
'''%(id,ctr)
w(base+'.github/workflows/ci.yml','on: push\njobs:\n'+j('container','    container: debian:12-slim\n')+j('host',''))
base=F+'mj-min-cachetar/'
shutil.rmtree(base,ignore_errors=True)
C={'dash':('-cache','-cache/x.txt'),'backslash':('d1/*','d1/a\\tb.txt'),'newline':('d2/*','d2/a\nb.txt'),'control':('d3/*','d3/ab.txt')}
y='''on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: |
          mkdir -p ./-cache d1 d2 d3
          echo x > ./-cache/x.txt; echo x > 'd1/a\\tb.txt'; echo x > "d2/$(printf 'a\\nb.txt')"; echo x > d3/ab.txt
'''
for k,(p,f) in C.items(): y+="      - uses: actions/cache/save@v4\n        with: {path: '%s', key: '%s-${{ github.run_id }}'}\n"%(p,k)
for k,(p,f) in C.items(): y+="      - id: %s\n        uses: actions/cache/restore@v4\n        with: {path: '%s', key: '%s-${{ github.run_id }}'}\n"%(k,p,k)
y+='      - run: |\n'+''.join("          echo 'DIFF::%s=${{ steps.%s.outputs.cache-hit }}'\n"%(k,k) for k in C)
w(base+'.github/workflows/ci.yml',y)
base=F+'mj-min-artnames/'
shutil.rmtree(base,ignore_errors=True)
w(base+'.github/workflows/ci.yml','''on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: |
          mkdir out
          echo x > 'out/ns\\Class.html'
          echo x > "out/$(printf 'a\\tb.txt')"
          echo x > "out/$(printf 'c\\033d.txt')"
          echo x > "out/$(printf 'e\\177f.txt')"
          echo x > out/plain.txt
      - uses: actions/upload-artifact@v4
        with: {name: names, path: out}
      - uses: actions/download-artifact@v4
        with: {name: names, path: back}
      - run: |
          echo "DIFF::back=$(cd back && find . -type f -print0 | sort -z | tr '\\0' '|' | base64 -w0)"
          for v in 'ns\\Class.html' ns/Class.html plain.txt; do [ -f "back/$v" ] && echo "DIFF::has_$(echo "$v" | tr -c 'a-zA-Z\\n' _)=1"; done; true
  many:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    strategy:
      matrix: {v: [v4, v5, v6, v7, v8]}
    needs: test
    steps:
      - uses: actions/download-artifact@v4
        if: matrix.v == 'v4'
        with: {path: back}
      - uses: actions/download-artifact@v5
        if: matrix.v == 'v5'
        with: {path: back}
      - uses: actions/download-artifact@v6
        if: matrix.v == 'v6'
        with: {path: back}
      - uses: actions/download-artifact@v7
        if: matrix.v == 'v7'
        with: {path: back}
      - uses: actions/download-artifact@v8
        if: matrix.v == 'v8'
        with: {path: back}
      - run: |
          echo "DIFF::back=$(cd back && find . -type f -print0 | sort -z | tr '\\0' '|' | base64 -w0)"
''')
base=F+'mj-min-wfctl/'
shutil.rmtree(base,ignore_errors=True)
for n,k in (('plain.yml','plain'),('tab\tb.yml','tab'),('nl\nb.yml','nl'),('del\x7fb.yml','del'),('esc\x1bb.yml','esc'),('nel\x85b.yml','nel'),('ls\u2028b.yml','ls')):
    w(base+'.github/workflows/'+n,'on: push\njobs:\n  j_%s:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    steps:\n      - run: echo DIFF::ran=1\n'%k)
base=F+'mj-min-cachecmd/'
shutil.rmtree(base,ignore_errors=True)
w(base+'.github/workflows/ci.yml','''on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    env:
      TITLE: |-
        line 1
        ::error title=from-key::DIFF marker from the key
    steps:
      - run: mkdir c && echo x > c/x
      - id: miss
        uses: actions/cache/restore@v4
        with: {path: c, key: "miss-${{ github.run_id }}-${{ env.TITLE }}"}
      - id: save
        uses: actions/cache/save@v4
        with: {path: c, key: "save-${{ github.run_id }}-${{ env.TITLE }}"}
      - id: hit
        uses: actions/cache/restore@v4
        with: {path: c, key: "save-${{ github.run_id }}-${{ env.TITLE }}"}
      - id: seterr
        continue-on-error: true
        env: {T: "x\\n::set-env name=Q::1"}
        uses: actions/cache/restore@v4
        with: {path: c, key: "m2-${{ github.run_id }}-${{ env.T }}"}
      - id: up
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with: {name: ok, path: "c/x\\n::error title=from-path::DIFF marker from the path"}
      - run: echo "DIFF::oc=${{ steps.miss.outcome }} ${{ steps.save.outcome }} ${{ steps.hit.outcome }} ${{ steps.hit.outputs.cache-hit }} ${{ steps.seterr.outcome }} ${{ steps.up.outcome }}"
''')
