Found by differential testing (lci 5b2d0a9): (`fromJSON` strict): a top-level trailing comma, `fromJSON('1,')`, gives `1` on GitHub (vo-gen3 case `V85F19E9`,
  run https://github.com/sankalphs/lci-difftest/actions/runs/48098349156, both OSes); lci fails the step with
  `Invalid JSON: invalid character ',' after top-level value`. `fromJSONText` patches only a comma inside `[...]`/`{...}`.
  Close to the `fromJSON('1 2')` case already in #81.
