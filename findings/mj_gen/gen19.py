exec(open('gen1.py').read().split('# --- mj-names')[0])
base=F+'mj-min-hashname/'
shutil.rmtree(base,ignore_errors=True)
w(base+'.github/workflows/ci.yml',r'''on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: |
          mkdir -p data lock; echo 1 > lock/ok.txt
          echo 2 > "$(printf 'data/caf\351.txt')"
      - run: echo "DIFF::narrow=${{ hashFiles('lock/*.txt') }}"
      - run: echo "DIFF::all=${{ hashFiles('**/ok.txt') }}"
''')
w(base+'.github/workflows/cache.yml',r'''on: push
jobs:
  cache:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: |
          mkdir -p a; echo 1 > a/ok.txt
          echo 2 > "$(printf 'a/caf\351.txt')"
      - {uses: actions/cache/save@v4, with: {path: "a/*.txt", key: "b2-${{ github.run_id }}"}}
      - run: mv a gone
      - {id: r2, uses: actions/cache/restore@v4, with: {path: "a/*.txt", key: "b2-${{ github.run_id }}"}}
      - run: mkdir -p a; echo "DIFF::glob=${{ steps.r2.outputs.cache-hit }} $(ls a | wc -l)"
''')
