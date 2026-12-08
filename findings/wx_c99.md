Found by differential testing (lci 5b2d0a9): setup-go warns `Both go-version and go-version-file inputs are specified, only go-version will be used`
  (v5-v7; annotation on GitHub); the lci shim gives no warning or note (no such text in internal/ on main). A
  missing `go-version-file` fails on both sides, but only GitHub has the error annotation (`The specified go
  version file at: nosuch/go.mod does not exist`). wx-inputs, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48024331900 (fixture `fixtures/wx-inputs` on branch `fx/wx-inputs` of sankalphs/lci-difftest).
