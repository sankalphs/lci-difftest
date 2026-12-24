exec(open('gen1.py').read().split('# --- mj-names')[0])
base=F+'mj-long/'
shutil.rmtree(base,ignore_errors=True)
A='a'*255; U='\u00e9'*127; E='\U0001f600'*63; J='J'*100
w(base+'ls.py',open('gen1.py').read().split("ls='''")[1].split("'''")[0])
for n in (A,U,E): w(base+'tr/'+n,'x\n')
w(base+'.github/actions/'+'d'*255+'/action.yml',"name: x\ndescription: x\nruns:\n  using: composite\n  steps: [{run: 'echo DIFF::longact=1', shell: bash}]\n")
w(base+'.github/workflows/'+'w'*251+'.yml','on: push\njobs:\n  %s:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    steps:\n      - run: echo DIFF::x=1\n'%J)
def deep(n): return '/'.join(['p'*200]*n)
w(base+'.github/workflows/ci.yml','''on: push
jobs:
  t:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/%(d)s
        continue-on-error: true
      - run: |
          python3 - <<'P'
          import os
          A='a'*255; U='\u00e9'*127; E='\U0001f600'*63
          for r in ('c','n/'+'m'*255,'u'):
              os.makedirs(r,exist_ok=True)
              for n in (A,U,E,'.'+'h'*254): open(r+'/'+n,'w').write(n[:1])
          P
      - uses: actions/upload-artifact@v4
        id: u
        continue-on-error: true
        with: {name: ln, path: "u\\nn", include-hidden-files: true}
      - uses: actions/upload-artifact@v4
        id: u2
        continue-on-error: true
        with: {name: %(n)s, path: u}
      - uses: actions/download-artifact@v4
        id: d
        continue-on-error: true
        with: {name: ln, path: back}
      - uses: actions/download-artifact@v4
        id: d2
        continue-on-error: true
        with: {name: %(n)s, path: back2}
      - uses: actions/cache/save@v4
        id: s
        continue-on-error: true
        with: {path: "c\\nn", key: "k-${{ github.run_id }}"}
      - run: mv c gone; mv n gone2
      - uses: actions/cache/restore@v4
        id: r
        continue-on-error: true
        with: {path: "c\\nn", key: "k-${{ github.run_id }}"}
      - uses: actions/cache/save@v4
        id: s3
        continue-on-error: true
        with: {path: u, key: "%(k)s"}
      - run: |
          mkdir -p back back2 c n
          python3 ls.py back back; python3 ls.py back2 back2; python3 ls.py c c; python3 ls.py n n; python3 ls.py tr tr
          echo 'DIFF::oc=${{ steps.u.outcome }} ${{ steps.u2.outcome }} ${{ steps.d.outcome }} ${{ steps.d2.outcome }} ${{ steps.s.outcome }} ${{ steps.r.outcome }} ${{ steps.r.outputs.cache-hit }} ${{ steps.s3.outcome }}'
          echo 'DIFF::hf=${{ hashFiles('u/**') }} ${{ hashFiles('n/**') }}'
          echo 'DIFF::glob=${{ hashFiles('u/a*') }}'
      - name: %(s)s
        run: echo DIFF::long=1
      - run: |
          n="$(printf 'o%%.0s' $(seq 1 3000))"
          echo "$n=v" >> "$GITHUB_OUTPUT"
          echo "$n=v" >> "$GITHUB_ENV"
      - run: echo "DIFF::le=$(env | grep -c '^ooooooo')"
'''%dict(d='d'*255,n='N'*255,s='S'*3000,k='K'*512))
