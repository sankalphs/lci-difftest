exec(open('gen1.py').read().split('# --- mj-names')[0])
src=open('gen1.py').read(); s=src.index('names={'); e=src.index("mk='''"); exec(src[s:e])
q=lambda x: json.dumps(x,ensure_ascii=False).replace('\x7f','\\x7f').replace('\u2028','\\L').replace('\x85','\\N').replace('\ufeff','\\uFEFF')
base=F+'mj-lit/'
shutil.rmtree(base,ignore_errors=True)
w(base+'names.json',json.dumps(names)); 
w(base+'mk.py','''import json,os
for k,n in json.load(open('names.json')).items():
    for p in ('flat/'+n,'d/'+n+'/'+k+'.txt'):
        os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w').write(k)
''')
w(base+'ls.py',open('gen1.py').read().split("ls='''")[1].split("'''")[0])
hd='''    runs-on: ubuntu-latest
    timeout-minutes: 6
    steps:
      - uses: actions/checkout@v4
      - run: python3 mk.py
'''
y='name: lit\non: push\njobs:\n'
y+='  wd:\n'+hd
for k,n in names.items():
    y+="      - continue-on-error: true\n        id: w_%s\n        working-directory: %s\n        run: echo \"DIFF::wd_%s=$(ls | tr '\\n' '|') $(basename \"$PWD\" | base64)\"\n"%(k,q('d/'+n),k)
y+='  up:\n'+hd
for k,n in names.items():
    y+="      - continue-on-error: true\n        id: u_%s\n        uses: actions/upload-artifact@v4\n        with: {name: ml-%s, path: %s, if-no-files-found: error, include-hidden-files: true, compression-level: 0}\n"%(k,k,q('flat/'+n))
y+="      - run: |\n"+''.join("          echo 'DIFF::u_%s=${{ steps.u_%s.outcome }}'\n"%(k,k) for k in names)
y+='''      - uses: actions/download-artifact@v4
        with: {pattern: ml-*, path: dl}
      - run: python3 ls.py dl dl_up
'''
y+='  hf:\n'+hd
for k,n in names.items():
    y+="      - continue-on-error: true\n        id: h_%s\n        env: {H: \"${{ hashFiles(format('flat/{0}', fromJSON('%s'))) }}\"}\n        run: echo \"DIFF::hf_%s=$H\"\n"%(k,json.dumps(json.dumps(n)).replace("'","''")[1:-1],k)
y+="      - run: |\n"+''.join("          echo 'DIFF::ho_%s=${{ steps.h_%s.outcome }}'\n"%(k,k) for k in names)
y+='  ca:\n'+hd
for k,n in names.items():
    y+="      - continue-on-error: true\n        id: c_%s\n        uses: actions/cache/save@v4\n        with: {path: %s, key: 'ml-%s-${{ github.run_id }}'}\n"%(k,q('flat/'+n),k)
y+="      - run: mv flat gone1\n"
for k,n in names.items():
    y+="      - continue-on-error: true\n        id: r_%s\n        uses: actions/cache/restore@v4\n        with: {path: %s, key: 'ml-%s-${{ github.run_id }}'}\n"%(k,q('flat/'+n),k)
y+="      - run: |\n          mkdir -p flat; python3 ls.py flat back\n"+''.join("          echo 'DIFF::c_%s=${{ steps.c_%s.outcome }} ${{ steps.r_%s.outcome }} ${{ steps.r_%s.outputs.cache-hit }}'\n"%(k,k,k,k) for k in names)
w(base+'.github/workflows/ci.yml',y)

# --- calls, automatic job names, default step names
s=open('gen4.py').read(); a=s.index('T={'); b=s.index("w(base+'t.json'"); exec(s[a:b])
base=F+'mj-call/'
shutil.rmtree(base,ignore_errors=True)
w(base+'.github/workflows/c.yml','''on:
  workflow_call:
    inputs: {v: {type: string}, k: {type: string}}
    outputs: {o: {value: "${{ jobs.i.outputs.o }}"}, p: {value: "<${{ inputs.v }}>"}}
jobs:
  i:
    name: i ${{ inputs.v }}
    runs-on: ubuntu-latest
    timeout-minutes: 6
    outputs: {o: "${{ steps.s.outputs.o }}", raw: "${{ inputs.v }}"}
    env: {V: "${{ inputs.v }}"}
    steps:
      - id: s
        run: |
          { echo 'o<<MJ_E'; printf '%s\\n' "$V"; echo MJ_E; } >> "$GITHUB_OUTPUT"
          echo "DIFF::v=$(printf %s "$V" | base64 -w0)"
          echo "DIFF::if=${{ inputs.v == github.event.head_commit.message }} ${{ contains(inputs.v, 'DIFF') }} ${{ startsWith(inputs.v, ' ') }}"
''')
K=[k for k in T if k not in('long','nul0','zero','flt','num','tru','date','neg','inf','null')]
y='on: push\njobs:\n'
def yq(v): return q(v).replace('${{','${{ \'${{\' }}')
for k in K:
    y+="  c_%s:\n    uses: ./.github/workflows/c.yml\n    with: {k: %s, v: %s}\n"%(k,k,yq(T[k]))
y+="  end:\n    needs: [%s]\n    if: always()\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n"%', '.join('c_'+k for k in K)
for k in K:
    y+="      - env: {O: \"${{ needs.c_%s.outputs.o }}\", P: \"${{ needs.c_%s.outputs.p }}\"}\n        run: |\n          echo \"DIFF::o_%s=$(printf %%s \"$O\" | base64 -w0)\"\n          echo \"DIFF::p_%s=$(printf %%s \"$P\" | base64 -w0)\"\n"%(k,k,k,k)
w(base+'.github/workflows/call.yml',y)
y='on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    strategy:\n      fail-fast: false\n      max-parallel: 20\n      matrix:\n        k: [z]\n        t:\n'
KK=[k for k in T if k!='nul0']
for k in KK: y+='          - %s\n'%yq(T[k])
y+='''    steps:
      - env: {V: "${{ matrix.t }}", M: "${{ toJSON(matrix) }}"}
        run: |
          echo "DIFF::t=$(printf %s "$V" | base64 -w0)"
          echo "DIFF::m=$(printf %s "$M" | base64 -w0)"
'''
w(base+'.github/workflows/auto.yml',y)
scr={'blank1':'\n\n  echo x\n','tab':'\techo x\n','cmt':'# hello\necho x\n','cr':'echo a\r\necho b\r\n','ls':'echo a\u2028b\n','nel':'echo a\x85b\n','long':'echo '+'y'*400+'\n','cont':'echo a \\\n  b\n','grp':'echo "::group::x"\n','pct':'echo %0A%25\n','emoji':'echo \U0001f600\n','bom':'\ufeffecho x || true\n','cronly':'echo a\recho b\n','colon':'echo a: b\n','trail':'echo x   \n\n\n','nb':'\u00a0\necho x\n','lead':'   echo x\n','ff':'\x0cecho x\n','esc':'echo \x1b[31mr\x1b[0m\n','bidi':'echo \u202eabc\n','two':'echo "a\nb"\n','exp':'echo ${{ \'a\' }}\necho b\n','expnl':'${{ fromJSON(\'"\\necho z"\') }}\n','expml':'echo ${{\n  1 }}\n'}
y='on: push\njobs:\n  s:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n    steps:\n'
for k,v in scr.items():
    y+="      - continue-on-error: true\n        run: %s\n"%q(v).replace('\x0c','\\f')
for k in KK:
    y+="      - name: %s\n        run: 'true'\n"%yq(T[k])
w(base+'.github/workflows/steps.yml',y)
