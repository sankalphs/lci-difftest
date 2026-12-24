exec(open('gen1.py').read().split('# --- mj-names')[0])
base=F+'mj-act/'
shutil.rmtree(base,ignore_errors=True)
dirs={'plain':'p','sp':'a b','sp2':'a b/c d','lead':' l','trail':'t ','dol':'$(echo x)','sq':"it's",'dq':'q"q','at':'x@y','hash':'#h','dash':'-d','uni':'\u00fcn\u00ef','pct':'p%20q','bs':'b\\s','colon':'c:d','bt':'`x`','amp':'a&b;c','nl':'n\nl','tab':'t\tb','star':'s*','emoji':'\U0001f600','brace':'{a}','excl':'!x','tilde':'~t','dots':'...','lt':'<x>','esc':'e\x1b[31m','comma':'a,b','eq':'k=v','q':'q?','br':'[z]','bar':'a|b'}
js='''const fs=require('fs'),path=require('path');
const ap=process.env.GITHUB_ACTION_PATH||'';
console.log('DIFF::'+process.env.INPUT_K+'_js='+JSON.stringify([path.basename(__dirname),process.env.INPUT_K]));
'''
y='name: act\non: push\njobs:\n  loc:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n      - uses: actions/checkout@v4\n'
for k,d in dirs.items():
    w(base+'act/'+d+'/action.yml','''name: x
description: x
inputs:
  k: {description: k}
outputs:
  o: {description: o, value: "${{ steps.s.outputs.o }}"}
runs:
  using: composite
  steps:
    - id: s
      shell: bash
      env:
        AP: ${{ github.action_path }}
      run: |
        echo "o=$(cat "$GITHUB_ACTION_PATH/data.txt")" >> "$GITHUB_OUTPUT"
        echo "DIFF::${{ inputs.k }}_ap=${AP#"$GITHUB_WORKSPACE"}"
        echo "DIFF::${{ inputs.k }}_gap=${GITHUB_ACTION_PATH#"$GITHUB_WORKSPACE"}"
''')
    w(base+'act/'+d+'/data.txt','data-'+k)
    w(base+'js/'+d+'/action.yml',"name: x\ndescription: x\ninputs:\n  k: {description: k}\nruns:\n  using: node20\n  main: 'm n.js'\n")
    w(base+'js/'+d+'/m n.js',js)
    for t in ('act','js'):
        y+='''      - id: %s_%s
        continue-on-error: true
        uses: %s
        with: {k: %s}
      - if: always()
        run: echo 'DIFF::%s_%s_oc=${{ steps.%s_%s.outcome }} ${{ steps.%s_%s.outputs.o }}'
'''%(t,k,json.dumps('./'+t+'/'+d),k,t,k,t,k,t,k)
w(base+'.github/workflows/act.yml',y)
# reusable workflows with odd file names
rf={'plain':'r plain.yml','sp':'r a b.yml','dol':'r$(echo x).yml','sq':"r'it.yml",'hash':'r#x.yml','uni':'r\u00fcn\u00ef.yml','pct':'rp%20q.yml','amp':'ra&b;c.yml','upper':'rUP.YML','dot':'.rhidden.yml','bs':'rb\\s.yml','at':'rx@y.yml','colon':'rc:d.yml','brace':'r{a}.yml','emoji':'r\U0001f600.yml','excl':'!rx.yml','star':'rs*.yml','lt':'r<x>.yml','trail':'rt.yml ','q':'rq?.yml'}
for k,n in rf.items():
    w(base+'.github/workflows/'+n,'''on:
  workflow_call:
    outputs:
      o: {value: "${{ jobs.i.outputs.o }}"}
jobs:
  i:
    runs-on: ubuntu-latest
    timeout-minutes: 6
    outputs: {o: "${{ steps.s.outputs.o }}"}
    steps:
      - id: s
        env: {J: "${{ job.workflow_file_path }}", R: "${{ job.workflow_ref }}"}
        run: |
          echo "o=v-%s" >> "$GITHUB_OUTPUT"
          echo "DIFF::j=$J"
          echo "DIFF::r=$R"
'''%k)
    w(base+'.github/workflows/call-%s.yml'%k,'''on: push
jobs:
  c:
    uses: %s
  after:
    needs: c
    runs-on: ubuntu-latest
    timeout-minutes: 6
    steps:
      - run: echo 'DIFF::o=${{ needs.c.outputs.o }}'
'''%json.dumps('./.github/workflows/'+n))
