git clone -q --single-branch -b fx/lb-min-orphan https://github.com/sankalphs/lci-difftest.git lb4 && cd lb4
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lb-min-orphan
lci run --no-cache; echo "exit $?"                     # 1, as on GitHub
for f in .git/lci/runs/*/result.json; do : > "$f"; done   # what the power cut leaves
lci status --local                                     # failed locally
lci logs build; echo "exit $?"                         # 10, unexpected end of JSON input
lci trace; echo "exit $?"                              # 10
lci run --failed; echo "exit $?"                       # 10
lci run --rerun last; echo "exit $?"                   # 10
lci run --no-cache > /dev/null 2>&1; lci logs build    # good again after a full run
