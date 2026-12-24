exec(open('gen1.py').read().split('# --- mj-names')[0])
base=F+'mj-text/'
shutil.rmtree(base,ignore_errors=True)
T={
'cmd':'$(echo DIFF_a)','bt':'`echo DIFF_a`','sq':"it's; echo DIFF_a",'dq':'say "x" && echo DIFF_a','nlcmd':'title\n::set-output name=x::DIFF_a','nlerr':'title\n::error::DIFF_a','err':'::error file=a.txt,line=1::DIFF_a','grp':'##[group]DIFF_a','eof':'EOF','ghad':'ghadelimiter_x\nEOF\nx=y','pct':'%0A%25%0D::x','trail':'end   ','lead':'   lead','blank':'   ','nlend':'x\n','nls':'\n\nx\n\n','cr':'a\rb','crlf':'a\r\nb','tab':'a\tb','long':'W'*3000,'esc':'\x1b[31mred\x1b[0m','bell':'a\x07b','ls':'a\u2028b','nel':'a\x85b','bom':'\ufeffa','emoji':'\U0001f600','rtl':'\u202eabc','nbsp':'\u00a0x\u00a0','expr':'${{ github.sha }}','expro':'a ${{ b','bs':'a\\nb\\','bang':'!!x','hash':'# x','star':'* [a] {b}','heredoc':'<<EOF','dollar':'$HOME ${X} $1','semi':'; & |','html':'<b>&amp;','comma':'a,b:c=d','nul0':'a\\0b','amp':'&anchor','at':'@x','lt':'<<x','num':'0x1F','tru':'true','null':'null','zero':'007','flt':'1.50','date':'2026-01-02','neg':'-0','inf':'.inf','md':'| a | b |\n|---|---|\n','stop':'::stop-commands::tok','nlstop':'z\n::stop-commands::tok\n::error::x\n::tok::','mask':'z\n::add-mask::qqq','dbg':'z\n::debug::hid','endg':'::endgroup::','setenv':'z\n::set-env name=Q::1','nfd':'e\u0301','sz':'\u00df','tie':'a\u0130b'}
w(base+'t.json',json.dumps(T))
w(base+'ls.py',open('gen1.py').read().split("ls='''")[1].split("'''")[0])
B='| base64 -w0'
inc=json.dumps([{'k':k,'t':v} for k,v in T.items()])
y='name: text\non: push\njobs:\n'
y+='''  gen:
    runs-on: ubuntu-latest
    timeout-minutes: 6
    outputs: {inc: "${{ steps.g.outputs.inc }}"}
    steps:
      - uses: actions/checkout@v4
      - id: g
        run: |
          python3 - <<'P'
          import json,os
          T=json.load(open('t.json'))
          open(os.environ['GITHUB_OUTPUT'],'a').write('inc='+json.dumps([dict(k=k,t=v) for k,v in T.items()])+'\\n')
          P
  t:
    needs: gen
    runs-on: ubuntu-latest
    timeout-minutes: 6
    strategy:
      fail-fast: false
      matrix:
        include: ${{ fromJSON(needs.gen.outputs.inc) }}
    name: t ${{ matrix.k }}
    env:
      JT: ${{ matrix.t }}
    outputs:
      o: ${{ steps.o.outputs.v }}
    steps:
      - uses: actions/checkout@v4
      - name: S ${{ matrix.t }}
        env: {ST: "${{ matrix.t }}"}
        run: |
          printf 'DIFF::jenv=%s\\n' "$(printf %s "$JT" | base64 -w0)"
          printf 'DIFF::senv=%s\\n' "$(printf %s "$ST" | base64 -w0)"
      - name: heredoc
        if: always()
        run: |
          cat > "$RUNNER_TEMP/h.txt" <<'MJ_END'
          ${{ matrix.t }}
          MJ_END
          echo "DIFF::here=$(base64 -w0 "$RUNNER_TEMP/h.txt")"
      - id: o
        if: always()
        run: |
          python3 - <<'P'
          import os
          v=os.environ['JT']
          for f,n in (('GITHUB_OUTPUT','v'),('GITHUB_ENV','GE')):
              open(os.environ[f],'a',newline='').write(n+'<<MJ_D\\n'+v+'\\nMJ_D\\n')
          open(os.environ['GITHUB_STEP_SUMMARY'],'a').write(v)
          P
      - if: always()
        env: {OV: "${{ steps.o.outputs.v }}", H: "${{ hashFiles(matrix.t) }}"}
        run: |
          echo "DIFF::out=$(printf %s "$OV" | base64 -w0)"
          echo "DIFF::ge=$(printf %s "$GE" | base64 -w0)"
          echo "DIFF::hf=$H"
      - id: raw
        name: raw echo
        if: always()
        continue-on-error: true
        run: |
          echo ${{ matrix.t }}
          echo "DIFF::rawend=1"
      - if: always()
        run: |
          echo "DIFF::rawoc=${{ steps.raw.outcome }}"
      - id: loc
        if: always()
        uses: ./act
        with: {v: "${{ matrix.t }}"}
      - id: up
        if: always()
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with:
          name: "mj-${{ matrix.k }}-${{ matrix.t }}"
          path: t.json
      - id: ca
        if: always()
        continue-on-error: true
        uses: actions/cache@v4
        with:
          path: ls.py
          key: "mj-${{ matrix.k }}-${{ matrix.t }}"
      - if: always()
        run: |
          echo "DIFF::up=${{ steps.up.outcome }}"
          echo "DIFF::ca=${{ steps.ca.outcome }}"
'''
w(base+'act/action.yml','''name: a
description: a
inputs: {v: {description: v}}
runs:
  using: composite
  steps:
    - shell: bash
      env: {V: "${{ inputs.v }}"}
      run: |
        echo "DIFF::act=$(printf %s "$V" | base64 -w0)"
    - uses: ./actjs
      with: {v: "${{ inputs.v }}"}
''')
w(base+'actjs/action.yml','name: a\ndescription: a\ninputs: {v: {description: v}}\nruns: {using: node20, main: m.js}\n')
w(base+'actjs/m.js',"console.log('DIFF::js='+Buffer.from(process.env.INPUT_V||'').toString('base64'))\n")
w(base+'.github/workflows/ci.yml',y)
