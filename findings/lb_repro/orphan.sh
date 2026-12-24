git clone -q --single-branch -b fx/lb-min-orphan https://github.com/sankalphs/lci-difftest.git lb2 && cd lb2
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lb-min-orphan
git config user.name dev && git config user.email dev@example.invalid
echo 100 > price.txt; echo 6 > secs.txt; git commit -qam good      # a good commit, with a slow build
lci run --no-cache $M & p=$!
sleep 2; kill -$S $p; wait $p
git reset -q --hard HEAD~1                                         # the published commit: price 0
lci run --no-cache $M; echo "exit $?"                              # 0; after kill -TERM: 1, as on GitHub
lci logs build                                                     # DIFF::price=100
lci status --local                                                 # post ready
