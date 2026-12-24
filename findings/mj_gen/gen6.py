exec(open('gen1.py').read().split('# --- mj-names')[0])
import subprocess
B1="mj-c1$(echo${IFS}DIFF_b);&'`echo`#%25+é!{a,b}=@x"
B2="mj-c2-error%0A,\u00a0y\u2028z\U0001f600"
B2=B2.replace(':','')
for B in (B1,B2):
    subprocess.run(['git','check-ref-format','--branch','fx/'+B],check=True)
    base=F+B+'/'
    shutil.rmtree(base,ignore_errors=True)
    w(base+'act/action.yml','''name: a
description: a
inputs: {v: {description: v, default: "${{ github.ref_name }}"}}
runs:
  using: composite
  steps:
    - shell: bash
      env: {V: "${{ inputs.v }}"}
      run: echo "DIFF::act=$(printf %s "$V" | base64 -w0)"
''')
    step=lambda k,e:"          echo \"DIFF::%s=$(printf %%s \"$%s\" | base64 -w0)\"\n"%(k,e)
    ex={'ref':'github.ref','rn':'github.ref_name','eref':'github.event.ref','cmp':'github.event.compare','msg':'github.event.head_commit.message','ghr':'github.head_ref','wref':'github.workflow_ref','base':'github.event.base_ref','cid':'toJSON(github.ref_name)','fmt':"format('{0}-{1}', github.ref_name, github.event_name)",'sw':"startsWith(github.ref_name, 'fx/mj-c')",'cr':'github.event.created','hb':"contains(github.event.head_commit.message, 'fixture')",'rurl':'github.event.repository.html_url','turl':'github.event.head_commit.url','hf':'hashFiles(github.ref_name)','an':'github.event.head_commit.author.name'}
    w(base+'.github/workflows/ci.yml','''name: b
run-name: r ${{ github.ref_name }}
on:
  push:
    branches: ['fx/mj-c?*']
concurrency: g-${{ github.ref }}
jobs:
  j:
    name: j ${{ github.ref_name }}
    runs-on: ubuntu-latest
    timeout-minutes: 6
    concurrency: h-${{ github.ref_name }}
    outputs: {o: "${{ github.ref_name }}"}
    steps:
      - uses: actions/checkout@v4
      - name: s ${{ github.ref_name }}
        env:
'''+''.join('          E_%s: ${{ %s }}\n'%(k,v) for k,v in ex.items())+'''        run: |
'''+''.join(step(k,'E_'+k) for k in ex)+step('grn','GITHUB_REF_NAME')+step('gr','GITHUB_REF')+step('gwr','GITHUB_WORKFLOW_REF')+step('gw','GITHUB_WORKFLOW')+'''          echo "DIFF::bsc=$(git branch --show-current | base64 -w0)"
          echo "DIFF::abb=$(git rev-parse --abbrev-ref HEAD | base64 -w0)"
          echo "DIFF::evb=$(jq -r '.ref' "$GITHUB_EVENT_PATH" | base64 -w0)"
      - id: raw
        continue-on-error: true
        run: |
          echo ${{ github.ref_name }}
      - id: q
        continue-on-error: true
        run: |
          echo "${{ github.ref_name }}" | base64 -w0 | sed 's/^/DIFF::dq=/'
          echo
      - id: sq
        continue-on-error: true
        run: |
          echo '${{ github.ref_name }}' | base64 -w0 | sed 's/^/DIFF::sq=/'
      - run: echo "DIFF::oc=${{ steps.raw.outcome }} ${{ steps.q.outcome }} ${{ steps.sq.outcome }}"
      - uses: ./act
      - uses: actions/checkout@v4
        with: {ref: "${{ github.ref_name }}", path: x1}
      - run: echo "DIFF::x1=$(git -C x1 branch --show-current | base64 -w0) $(git -C x1 rev-parse --abbrev-ref HEAD | base64 -w0)"
      - uses: actions/checkout@v4
        with: {ref: "${{ github.ref }}", fetch-depth: 0}
      - run: |
          echo "DIFF::bsc2=$(git branch --show-current | base64 -w0)"
          echo "DIFF::hasrb=$(git branch -r | grep -c fx/mj-c)"
      - uses: actions/cache@v4
        id: c
        with: {path: act, key: "k-${{ github.ref_name }}-${{ github.run_id }}"}
        continue-on-error: true
      - run: echo "DIFF::cache=${{ steps.c.outcome }}"
  n:
    needs: j
    if: contains(needs.j.outputs.o, 'mj-c')
    name: n ${{ needs.j.outputs.o }}
    runs-on: ubuntu-latest
    timeout-minutes: 6
    steps:
      - run: echo "DIFF::o=$(printf %s "$O" | base64 -w0)"
        env: {O: "${{ needs.j.outputs.o }}"}
  k:
    if: @@IF@@
    runs-on: ubuntu-latest
    timeout-minutes: 6
    steps:
      - run: echo DIFF::k=1
'''.replace('@@IF@@',json.dumps("github.ref_name == 'fx/@@' && github.ref == 'refs/heads/fx/@@'".replace('@@',B.replace("'","''")),ensure_ascii=False).replace('\u2028','\\L')))
open('b1','w').write(B1); open('b2','w').write(B2)
