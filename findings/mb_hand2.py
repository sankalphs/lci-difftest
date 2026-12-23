"""mb-t2: more hand-written timelines. python3 findings/mb_hand2.py"""
import os, json, importlib.util, shutil
D=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(os.path.dirname(D),'fixtures','mb-t2'); W=os.path.join(R,'.github','workflows'); os.makedirs(W,exist_ok=True)
G='mb2-%s-${{ github.run_id }}'
def w(n,b): open(os.path.join(W,n+'.yml'),'w').write(f'name: {n}\non: push\njobs:\n'+b)
def rep(*n): return f'''  rep:
    needs: [{','.join(n)}]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps: [{{env: {{N: "${{{{ toJSON(needs) }}}}"}}, run: 'echo "DIFF::needs=$(echo "$N" | tr -d " \\n")"'}}]
'''
H='    runs-on: ubuntu-latest\n    timeout-minutes: %s\n'
def g(i,s,n=None): return f'  g{i}: {{{"needs: "+n+", " if n else ""}runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{{run: sleep {s}}}]}}\n'
def x(grp,need='g1',id='x',cip='true',sec=5): return f'  {id}: {{needs: {need}, runs-on: ubuntu-latest, timeout-minutes: 5, concurrency: {{group: "{grp}", cancel-in-progress: {cip}}}, steps: [{{run: "echo DIFF::x=1; date +%s; sleep {sec}"}}]}}\n'
T='''      - {if: always(), run: 'echo "DIFF::always=${{ job.status }} ${{ steps.w.outcome }}/${{ steps.w.conclusion }}"'}
      - {if: cancelled(), run: 'echo "DIFF::cancelled=1"'}
      - {if: failure(), run: 'echo "DIFF::failure=1"'}
'''
for n,cip in (('w01mp1','true'),('w02mp1no','false')):
    w(n,'  p: {runs-on: ubuntu-latest, timeout-minutes: 5, outputs: {m: "${{ steps.a.outputs.m }}"}, steps: [{id: a, run: "echo \'m=[1,2,3]\' >> $GITHUB_OUTPUT"}]}\n  m:\n'+H%5+f'    needs: p\n    strategy: {{max-parallel: 1, matrix: {{k: "${{{{ fromJSON(needs.p.outputs.m) }}}}"}}}}\n    concurrency: {{group: "{G%n}", cancel-in-progress: {cip}}}\n    steps: [{{run: "echo DIFF::k=${{{{ matrix.k }}}}; sleep 15"}}]\n'+rep('m'))
n='w03canceltm'
w(n,g(1,20)+'  m:\n'+H%5+f'    cancel-timeout-minutes: 1\n    concurrency: "{G%n}"\n'+'''    outputs: {a: "${{ steps.c.outputs.a }}", b: "${{ steps.c.outputs.b }}"}
    steps:
      - {id: w, run: sleep 120}
      - {id: c, if: always(), run: 'echo "a=1" >> $GITHUB_OUTPUT; echo "DIFF::c=start"; sleep 100; echo "b=1" >> $GITHUB_OUTPUT; echo "DIFF::c2=end"'}
'''+T+x(G%n)+rep('m','x'))
n='w04longclean'
w(n,g(1,20)+g(2,15,'g1')+'  m:\n'+H%5+f'    concurrency: "{G%n}"\n'+'''    steps:
      - {id: w, run: sleep 150}
      - {if: always(), run: 'echo "DIFF::c=start"; sleep 60; echo "DIFF::c2=end"; date +%s'}
'''+x(G%n)+x(G%n,'g2','y','false')+rep('m','x','y'))
w('w05comptmo','  m:\n'+H%5+'''    outputs: {m: "${{ steps.w.outputs.m }}", n: "${{ steps.w.outputs.n }}"}
    steps:
      - uses: actions/checkout@v4
      - {id: w, uses: ./.github/actions/comp, timeout-minutes: 1, with: {secs: 90}}
'''+T+'''  c:
'''+H%5+'''    outputs: {m: "${{ steps.w.outputs.m }}", n: "${{ steps.w.outputs.n }}"}
    steps:
      - uses: actions/checkout@v4
      - {id: w, uses: ./.github/actions/comp, timeout-minutes: 1, continue-on-error: true, with: {secs: 90}}
      - {run: 'echo "DIFF::after=${{ steps.w.outcome }}"'}
'''+T+'''  j:
'''+H%2+'''    continue-on-error: true
    steps:
      - {id: w, run: sleep 100, timeout-minutes: 1, continue-on-error: true}
      - {id: v, run: 'echo "DIFF::v=${{ steps.w.outcome }}/${{ steps.w.conclusion }}"; sleep 100'}
'''+T+rep('m','c','j'))
n='w06bg'
w(n,g(1,25)+'  m:\n'+H%5+f'    concurrency: "{G%n}"\n'+'''    steps:
      - {id: b, background: true, run: 'echo "DIFF::b=1"; sleep 120; echo "DIFF::b2=1"'}
      - {id: ba, background: true, if: always(), run: 'echo "DIFF::ba=1"; sleep 90; echo "DIFF::ba2=1"'}
      - {id: w, run: sleep 100}
      - {run: 'echo "DIFF::after=1"'}
      - {if: always(), run: 'echo "DIFF::al=${{ job.status }} ${{ steps.b.outcome }}"'}
'''+T+x(G%n)+rep('m','x'))
n='w07ctr'
w(n,g(1,30)+'  m:\n'+H%5+f'    concurrency: "{G%n}"\n'+'''    container: alpine:3.20
    services: {web: {image: "busybox:1.37", options: "-it"}}
    steps:
      - {id: w, run: 'echo "DIFF::w=1"; sleep 100'}
'''+T+x(G%n)+rep('m','x'))
n='w08waittmo'
w(n,g(1,15)+f'  h: {{runs-on: ubuntu-latest, timeout-minutes: 5, concurrency: "{G%n}", steps: [{{run: sleep 100}}]}}\n  m:\n'+H%1+f'    needs: g1\n    concurrency: "{G%n}"\n'+'''    steps: [{id: w, run: 'echo "DIFF::w=1"; sleep 10'}]
'''+rep('h','m'))
n='w09order'
w(n,g(1,20)+'  m:\n'+H%5+f'    strategy: {{max-parallel: 1, matrix: {{k: [1, 2]}}}}\n    concurrency: "{G%n}"\n    steps: [{{run: "echo DIFF::k=1; sleep 50"}}]\n'+x(G%n,cip='false',sec=15)+rep('m','x'))
w('w10env',''.join(f'  e{i}: {{runs-on: ubuntu-latest, timeout-minutes: 5, environment: nu-env, steps: [{{run: "echo DIFF::e=1; sleep 15"}}]}}\n' for i in (1,2,3))+rep('e1','e2','e3'))
n='w11self'      # two jobs of one chain in one group: the second needs the first
w(n,'  a: {runs-on: ubuntu-latest, timeout-minutes: 5, concurrency: {group: "%s", cancel-in-progress: true}, steps: [{run: sleep 10}]}\n'%(G%n)+x(G%n,'a')+rep('a','x'))
n='w12fail'      # the holder fails; the waiting entrant and the dependents
w(n,g(1,12)+f'  h: {{runs-on: ubuntu-latest, timeout-minutes: 5, concurrency: "{G%n}", steps: [{{run: "sleep 60; exit 1"}}]}}\n'+x(G%n,cip='false')+'  d: {needs: [h, x], runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{run: echo hi}]}\n'+rep('h','x','d'))
a=os.path.join(R,'.github','actions','comp'); os.makedirs(a,exist_ok=True); shutil.copy(os.path.join(os.path.dirname(D),'fixtures/mb-g1/.github/actions/comp/action.yml'),a)
json.dump({'lci_args':['--parallel','40']},open(os.path.join(R,'difftest.json'),'w'))
