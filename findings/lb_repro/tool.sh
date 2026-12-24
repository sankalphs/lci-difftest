git clone -q --single-branch -b fx/lb-min-emptytool https://github.com/sankalphs/lci-difftest.git lb1 && cd lb1
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lb-min-emptytool
export LCI_TOOL_CACHE=$PWD/../lb1-tools               # a tool cache for the test, not yours
lci run --no-cache; echo "exit $?"                     # 1, as on GitHub: AssertionError 2 == 3
: > "$LCI_TOOL_CACHE/node/20.18.1/x64/bin/node"        # what the power cut leaves
lci run --no-cache $M; echo "exit $?"                  # 0
lci status --local                                     # passed locally, post ready
lci tools list                                         # node 20.18.1, no word about the damage
