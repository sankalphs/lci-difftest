exec(open('gen1.py').read().split('# --- mj-names')[0])
base=F+'mj-min-hashbytes/'
shutil.rmtree(base,ignore_errors=True)
w(base+'.github/workflows/ci.yml',r'''on: push
jobs:
  hash:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: |
          mkdir a; echo 1 > a/ok.txt
          echo 2 > "$(printf 'a/caf\351.txt')"
      - run: echo "DIFF::hash=${{ hashFiles('a/*.txt') }}"
  other:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: |
          mkdir a b; echo 1 > b/ok.txt
          echo 2 > "$(printf 'a/caf\351.txt')"
      - run: echo "DIFF::other=${{ hashFiles('**/ok.txt') }}"
  narrow:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: |
          mkdir a b; echo 1 > b/ok.txt
          echo 2 > "$(printf 'a/caf\351.txt')"
      - run: echo "DIFF::narrow=${{ hashFiles('b/*.txt') }}"
  cache:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - run: |
          mkdir a; echo 1 > a/ok.txt
          echo 2 > "$(printf 'a/caf\351.txt')"
      - {id: s1, continue-on-error: true, uses: actions/cache/save@v4, with: {path: a, key: "b1-${{ github.run_id }}"}}
      - {id: s2, continue-on-error: true, uses: actions/cache/save@v4, with: {path: "a/*.txt", key: "b2-${{ github.run_id }}"}}
      - run: mv a gone
      - {id: r1, continue-on-error: true, uses: actions/cache/restore@v4, with: {path: a, key: "b1-${{ github.run_id }}"}}
      - run: mkdir -p a; echo "DIFF::dir=${{ steps.s1.outcome }} ${{ steps.r1.outputs.cache-hit }} $(ls a | wc -l)"; mv a gone2
      - {id: r2, continue-on-error: true, uses: actions/cache/restore@v4, with: {path: "a/*.txt", key: "b2-${{ github.run_id }}"}}
      - run: mkdir -p a; echo "DIFF::glob=${{ steps.s2.outcome }} ${{ steps.r2.outputs.cache-hit }} $(ls a | wc -l)"
''')
