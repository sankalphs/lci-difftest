"""mb-t1: hand-written timelines. python3 findings/mb_hand1.py"""
import os
R=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'fixtures','mb-t1')
W=os.path.join(R,'.github','workflows'); os.makedirs(W,exist_ok=True)
G="mb-%s-${{ github.run_id }}"
def w(n,b): open(os.path.join(W,n+'.yml'),'w').write(f'name: {n}\non: push\njobs:\n'+b)
def gates(*secs):
    o='';p=None
    for i,s in enumerate(secs,1):
        o+=f'  g{i}: {{runs-on: ubuntu-latest, timeout-minutes: 5, {"needs: g%d, "%(i-1) if i>1 else ""}steps: [{{run: sleep {s}}}]}}\n'
    return o
def rep(needs): 
    n=','.join(needs)
    return f'''  rep:
    needs: [{n}]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - env: {{N: "${{{{ toJSON(needs) }}}}"}}
        run: echo "DIFF::needs=$(echo "$N" | tr -d ' \\n')"
'''
CL='''      - if: always()
        run: echo "DIFF::st_always=${{ job.status }}"; echo "p=late" >> $GITHUB_OUTPUT
        id: p
      - if: cancelled()
        run: echo "DIFF::st_cancelled=1"
      - if: failure()
        run: echo "DIFF::st_failure=1"
      - if: ${{ !cancelled() }}
        run: echo "DIFF::st_notcancelled=1"
'''
OUT='    outputs: {o: "${{ steps.o.outputs.o }}", p: "${{ steps.p.outputs.p }}"}\n'
def job(id,extra,sleep,fail=False,o='x'):
    return f'''  {id}:
    runs-on: ubuntu-latest
{extra}{OUT}    steps:
      - id: o
        run: echo "DIFF::start=1"; date +%s; echo "o={o}" >> $GITHUB_OUTPUT
      - run: sleep {sleep}; date +%s; echo "DIFF::slept=1"{"; exit 1" if fail else ""}
{CL}'''
T='    timeout-minutes: 5\n'
def deps(id): return ''.join(f'''  d_{n}: {{needs: {id}, {'if: "%s", '%c if c else ''}runs-on: ubuntu-latest, timeout-minutes: 5, steps: [{{run: "echo DIFF::ran=${{{{ needs.{id}.result }}}}"}}]}}
''' for n,c in (('def',''),('alw','always()'),('can','cancelled()'),('fail','failure()'),('ncan','${{ !cancelled() }}')))
DN=['d_def','d_alw','d_can','d_fail','d_ncan']
def canc(g,sec=5): return f'  x: {{needs: g1, runs-on: ubuntu-latest, timeout-minutes: 5, concurrency: {{group: "{g}", cancel-in-progress: true}}, steps: [{{run: "echo DIFF::x=1; sleep {sec}"}}]}}\n'
for n,coe in (('w01concff',''),('w02concffcoe','    continue-on-error: true\n')):
    g=G%n
    w(n,gates(30)+job('m',T+coe+'    strategy: {matrix: {k: [a, b, c]}}\n    concurrency: "%s-${{ matrix.k }}"\n'%g,90,o='${{ matrix.k }}')+canc(g+'-b')+deps('m')+rep(['m','x']+DN))
w('w03tmoff',job('m','    strategy: {matrix: {k: [1, 5]}}\n    timeout-minutes: ${{ matrix.k }}\n',120,o='${{ matrix.k }}')+deps('m')+rep(['m']+DN))
w('w04tmocoe',job('m','    continue-on-error: true\n    timeout-minutes: 1\n',120)+deps('m')+rep(['m']+DN))
w('w05tmocoemx',job('m','    strategy: {matrix: {k: [1, 5]}}\n    continue-on-error: ${{ matrix.k == 1 }}\n    timeout-minutes: ${{ matrix.k }}\n',100,o='${{ matrix.k }}')+deps('m')+rep(['m']+DN))
g=G%'w06'
w('w06maxpar',job('m',T+'    strategy: {max-parallel: 2, fail-fast: false, matrix: {k: [a1, a2, b1, c1]}}\n    concurrency: "%s-${{ startsWith(matrix.k, \'a\') && \'a\' || matrix.k }}"\n'%g,60,o='${{ matrix.k }}')+rep(['m']))
g=G%'w07'
w('w07pendff',gates(20)+job('h',T+'    concurrency: "%s"\n'%g,120)
 +job('m',T+'''    needs: g1
    strategy: {matrix: {include: [{k: p, s: 1, g: "%s", bad: 0}, {k: f, s: 15, g: "%s-f", bad: 1}]}}
    concurrency: ${{ matrix.g }}
'''%(g,g),'${{ matrix.s }}; exit ${{ matrix.bad }}')
 +f'  stop: {{needs: m, if: failure(), runs-on: ubuntu-latest, timeout-minutes: 5, concurrency: {{group: "{g}", cancel-in-progress: true}}, steps: [{{run: "echo DIFF::stop=1"}}]}}\n'+rep(['h','m','stop']))
g=G%'w08'
w('w08conccoe',gates(30)+job('m',T+'    continue-on-error: true\n    concurrency: "%s"\n'%g,90)+canc(g)+deps('m')+rep(['m','x']+DN))
g=G%'w09'
w('w09pendcoe',gates(10,10,10)+job('h',T+'    concurrency: "%s"\n'%g,100)+job('m',T+'    needs: g1\n    continue-on-error: true\n    concurrency: "%s"\n'%g,5)
  +job('z',T+'    needs: g3\n    concurrency: "%s"\n'%g,5)+deps('m')+rep(['h','m','z']+DN))
w('w10ffcoeleg',job('m',T+'''    strategy: {max-parallel: 3, matrix: {include: [{k: exp, s: 5, c: true, bad: 1}, {k: bad, s: 50, c: false, bad: 1}, {k: slow, s: 150, c: false, bad: 0}, {k: slow2, s: 151, c: true, bad: 0}, {k: queued, s: 1, c: false, bad: 0}]}}
    continue-on-error: ${{ matrix.c }}
''','${{ matrix.s }}; exit ${{ matrix.bad }}',o='${{ matrix.k }}')+deps('m')+rep(['m']+DN))
w('w11fflate','''  m:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    strategy: {matrix: {k: [early, other]}}
    steps:
      - if: matrix.k == 'early'
        run: exit 1
      - if: always() && matrix.k == 'early'
        run: sleep 70
      - run: sleep 35; echo "DIFF::other=done"
      - run: sleep 90; echo "DIFF::other=done2"
'''+rep(['m']))
import json; open(os.path.join(R,'difftest.json'),'w').write(json.dumps({"lci_args":["--parallel","40"]})); open(os.path.join(R,'README.txt'),'w').write('mb-t1\n')
