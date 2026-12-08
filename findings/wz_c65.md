Found by differential testing (lci 5b2d0a9): (X.* order; this is the event file, not an `X.*` filter, and not ADR 0117 fromJSON/toJSON order): the workflow_dispatch event file has `inputs` with sorted keys in lci; GitHub keeps the
  declaration order (`case, s, b, n, c`), also for inputs not given. github-script `Object.keys(context.payload.inputs)`,
  `JSON.stringify(context.payload.inputs)` and a returned `payload.inputs` (`steps.d.outputs.result`) differ.
  Runs https://github.com/sankalphs/lci-difftest/actions/runs/48028461344 (wzd1), 48028461156 (wzd2); both hosts;
  values and types (all strings) match. Fixture wz-disp, cases findings/wz_cases_disp.json via harness/q_dispatch.py.
