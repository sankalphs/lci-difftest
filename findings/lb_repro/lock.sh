git init -q lock && cd lock && git config user.name dev && git config user.email dev@example.invalid
mkdir -p .github/workflows && printf 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: "true"\n' > .github/workflows/ci.yml
for i in $(seq 400); do mkdir -p "src/d$i"; for j in $(seq 20); do echo "$j" > "src/d$i/f$j"; done; done
git add -A && git commit -qm x && touch src/*/f1
lci run --no-cache & p=$!
until [ -e .git/index.lock ]; do kill -0 $p || break; done; kill -$S $p; wait $p; echo "exit $?"     # 130
ls .git/index.lock                                     # still there
lci run --no-cache; echo "exit $?"                     # 0, no word about it
git commit --allow-empty -m y                          # fatal: Unable to create '.../.git/index.lock': File exists.
