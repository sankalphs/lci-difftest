git clone -q --single-branch -b fx/lb-min-cachecut https://github.com/sankalphs/lci-difftest.git lb3 && cd lb3
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lb-min-cachecut
lci run --no-cache $M; echo "exit $?"                  # 0
for f in .git/lci/actions-cache/entries/entry-*.tgz; do : > "$f"; done   # what the power cut leaves
lci run --no-cache $M; echo "exit $?"                  # 1, restore cache ...: EOF
lci run --no-cache $M; echo "exit $?"                  # 1 again, and so on
