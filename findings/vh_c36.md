Found by differential testing (lci 5b2d0a9): (outputs of a failed call lost; the comment there on empty outputs): when every called job is skipped, GitHub still
  evaluates the `workflow_call` outputs, also non-empty ones: `o: x-${{ jobs.a.outputs.x }}` gives `x-` and `lit: literal`
  gives `literal` (`needs.call.result` = `skipped` on both). lci gives `{}`: the call result job is skipped
  (`callConclusion`, `internal/runner/runner.go:992` at 5b2d0a9, "skipped when none ran"; lci lists the call job as `skip:needs-skipped`), so no output is evaluated. So the cause is
  not only the empty-value filter. Run c01 [48081499935](https://github.com/sankalphs/lci-difftest/actions/runs/48081499935),
  minimal `vh-min-callout` skipout.yml [48083167611](https://github.com/sankalphs/lci-difftest/actions/runs/48083167611) (both hosts). Also: an empty output (`emp`, c11) and `${{ null }}` (c12b) are dropped
  from `needs.call.outputs` (GitHub `""`): c11 [48082451917](https://github.com/sankalphs/lci-difftest/actions/runs/48082451917),
  c12b [48082452694](https://github.com/sankalphs/lci-difftest/actions/runs/48082452694) (the case already in the #36 comment).
  Nested form (vh-fuzz3, both hosts): a middle workflow calls a leaf whose only job is skipped (c51) or fails (c52); a
  sibling job of the middle workflow with `needs: n`, `if: always()` reads `needs.n.outputs.o` (leaf output value
  `leafout-${{ jobs.n.outputs.o }}`): GitHub `leafout-` (skipped) / `leafout-vv` (failed), lci empty. The top caller sees
  `{"mo": "", "no": "leafout-", "nr": "skipped"}` (GitHub) against `{"nr": "skipped"}` (lci) for c51, and
  `{"mo": "", "no": "leafout-vv", "nr": "failure"}` against `{}` for c52. Runs c51
  [48083503914](https://github.com/sankalphs/lci-difftest/actions/runs/48083503914), c52
  [48083503867](https://github.com/sankalphs/lci-difftest/actions/runs/48083503867).
