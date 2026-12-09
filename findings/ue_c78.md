Found by differential testing (lci 5b2d0a9): (include/exclude match exactly): the run-time form. `{"x":[1,2],"y":["a","b"],"exclude":[{"x":"1"}]}`: GitHub
  removes the two `x: 1` legs (`job-total` 2); lci keeps 4 legs. Run
  [48214307664](https://github.com/sankalphs/lci-difftest/actions/runs/48214307664), fixture `ue-dmore2` job `excpart`.
