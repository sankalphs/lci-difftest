import os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
h='a'*64
cases={'empty':r'\n\n# c\n','crlf':r'one.txt\r\ndist/app\r\n','file':r'file://one.txt\n','fileup':r'FILE://dist/app\n','dotslash':r'./dist/../one.txt\n','dir':r'dist\n','missing':r'nope\n','eq':r'a=b\n','scheme':r'https://x/y\n','glob':r'dist/*\n',
'oci':rf'ghcr.io/o/a:1@sha256:{h}\n','ociup':rf'oci://ghcr.io/o/a:1@sha256:{h.upper()}\n','ocishort':r'oci://x@sha256:abc\n','ociplainshort':r'x@sha256:abc\n','ocialg':rf'x@SHA256:{h}\n','ocinoref':rf'oci://@sha256:{h}\n',
'dup':r'one.txt\nfile://one.txt\n','conf':r'dist/app\nd2/app\n','partial':r'one.txt\nnope\n','spaces':r'  one.txt  \n','quote':r'"one.txt"\n','nonl':'one.txt','tilde':r'~/x\n','link':r'lnk\n','linkdir':r'lnkd/app\n','abs':r'WSP/one.txt\n','bom':r'\0357\0273\0277one.txt\n','nbsp':r'\0302\0240one.txt\n','fileslash':r'file:///etc/hostname\n','cr':r'one.txt\rdist/app\r','trail':r'one.txt/\n'}
o='''on: push
jobs:
  forms:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        include:
'''
for n,b in cases.items(): o+=f"          - {{n: {n}, b: '{b}'}}\n"
o+=r'''    steps:
      - uses: actions/checkout@v5
      - run: ln -s one.txt lnk; ln -s dist lnkd
      - {id: d, continue-on-error: true, env: {B: "${{ matrix.b }}"}, run: 'printf "%b" "${B/WSP/$PWD}" >> $GITHUB_ARTIFACTS'}
      - run: 'echo "DIFF::${{ matrix.n }}=${{ steps.d.outcome }} $(sed "s#$PWD#WS#g" $GITHUB_ARTIFACTS_LIST)"'
  flow:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: 'echo "DIFF::l0=$(cat $GITHUB_ARTIFACTS_LIST)"; echo junk > $GITHUB_ARTIFACTS_LIST; echo "DIFF::mode=$(stat -c %a $GITHUB_ARTIFACTS_LIST)"'
      - {id: f, continue-on-error: true, run: 'echo one.txt >> $GITHUB_ARTIFACTS; exit 3'}
      - run: 'echo "DIFF::afterfail=${{ steps.f.outcome }} $(cat $GITHUB_ARTIFACTS_LIST)"'
      - {id: b, background: true, run: 'echo dist/app >> $GITHUB_ARTIFACTS'}
      - run: 'sleep 4; echo "DIFF::nowait1=$(cat $GITHUB_ARTIFACTS_LIST)"'
      - run: 'echo "DIFF::nowait2=$(cat $GITHUB_ARTIFACTS_LIST)"'
      - wait: b
      - run: 'echo "DIFF::waited=$(cat $GITHUB_ARTIFACTS_LIST)"'
      - {id: bb, background: true, run: 'echo nope >> $GITHUB_ARTIFACTS'}
      - {id: w, wait: bb, name: waiter}
      - {if: always(), run: 'echo "DIFF::bgbad=${{ steps.bb.outcome }} ${{ job.status }}"'}
  comp:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: ./a/node
      - uses: ./a/comp
      - run: 'echo "DIFF::aftercomp=$(cat $GITHUB_ARTIFACTS_LIST)"'
      - run: 'rm $GITHUB_ARTIFACTS $GITHUB_ARTIFACTS_LIST'
      - run: 'echo "DIFF::cwd=$(cat $GITHUB_ARTIFACTS_LIST)"; echo other-app >> $GITHUB_ARTIFACTS'
        working-directory: dist
      - run: 'echo "DIFF::afterwd=$(cat $GITHUB_ARTIFACTS_LIST)"'
      - run: 'for i in $(seq 500); do echo "r$i@sha256:HHH"; done >> $GITHUB_ARTIFACTS'
      - if: always()
        run: |
          python3 -c 'import json,os;print("DIFF::cap=%d"%len(json.load(open(os.environ["GITHUB_ARTIFACTS_LIST"]))["subjects"]))'
'''.replace('HHH',h)
open(R+'/fixtures/ps-art/.github/workflows/art.yml','w').write(o)
