exec(open('gen1.py').read().split('# --- mj-names')[0])
base=F+'mj-nonutf/'
shutil.rmtree(base,ignore_errors=True)
def steps(): return r'''      - run: |
          python3 - <<'P'
          import os
          for d in ('a','b/s','c','e'): os.makedirs(d,exist_ok=True)
          open(b'a/caf\xe9.txt','w').write('x'); open('a/ok.txt','w').write('y')
          open(b'b/s/caf\xe9.txt','w').write('x'); open('b/s/ok.txt','w').write('y')
          os.makedirs(b'c/d\xff',exist_ok=True); open(b'c/d\xff/f.txt','w').write('x')
          open('e/ok.txt','w').write('y')
          P
      - {id: h1, continue-on-error: true, env: {H: "${{ hashFiles('a/*') }}"}, run: 'echo "DIFF::h1=$H"'}
      - {id: h2, continue-on-error: true, env: {H: "${{ hashFiles('b/**/*.txt') }}"}, run: 'echo "DIFF::h2=$H"'}
      - {id: h3, continue-on-error: true, env: {H: "${{ hashFiles('c/**') }}"}, run: 'echo "DIFF::h3=$H"'}
      - {id: h4, continue-on-error: true, env: {H: "${{ hashFiles('e/**') }}"}, run: 'echo "DIFF::h4=$H"'}
      - {id: h5, continue-on-error: true, env: {H: "${{ hashFiles('**/ok.txt') }}"}, run: 'echo "DIFF::h5=$H"'}
      - {id: s1, continue-on-error: true, uses: actions/cache/save@v4, with: {path: a, key: "nu1-ID-${{ github.run_id }}"}}
      - {id: s2, continue-on-error: true, uses: actions/cache/save@v4, with: {path: "a/*", key: "nu2-ID-${{ github.run_id }}"}}
      - {id: s3, continue-on-error: true, uses: actions/cache/save@v4, with: {path: "**/*.txt", key: "nu3-ID-${{ github.run_id }}"}}
      - run: mkdir gone; mv a b c gone
      - {id: r1, continue-on-error: true, uses: actions/cache/restore@v4, with: {path: a, key: "nu1-ID-${{ github.run_id }}"}}
      - run: 'echo "DIFF::r1=${{ steps.r1.outputs.cache-hit }} $(ls a 2>/dev/null | base64 -w0)"'
      - {id: r2, continue-on-error: true, uses: actions/cache/restore@v4, with: {path: "a/*", key: "nu2-ID-${{ github.run_id }}"}}
      - {id: r3, continue-on-error: true, uses: actions/cache/restore@v4, with: {path: "**/*.txt", key: "nu3-ID-${{ github.run_id }}"}}
      - run: |
          echo "DIFF::hit=${{ steps.r2.outputs.cache-hit }} ${{ steps.r3.outputs.cache-hit }}"
          echo "DIFF::oc=${{ steps.h1.outcome }} ${{ steps.h2.outcome }} ${{ steps.h3.outcome }} ${{ steps.h4.outcome }} ${{ steps.h5.outcome }}"
      - env: {E1: "${{ steps.z.outputs.a }}"}
        run: 'true'
'''
y='on: push\njobs:\n  host:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    steps:\n'+steps().replace('ID','h')
w(base+'.github/workflows/ci.yml',y)
