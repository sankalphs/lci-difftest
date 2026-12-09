Found by differential testing (lci 5b2d0a9): (exclude removes every combination): the same for a run-time matrix. `matrix: ${{ fromJSON(needs.gen.outputs.excall) }}`
  with `{"x":[1,2],"exclude":[{"x":1},{"x":2}]}`: GitHub runs `c_excall` once (`matrix.x` empty, `strategy.job-total` 1,
  `needs.c_excall.result` success; run [48212889179](https://github.com/sankalphs/lci-difftest/actions/runs/48212889179));
  lci skips it (`skip:empty-matrix`, result `skipped`) on both hosts. ADR 0084 states this skip as design. Fixture `ue-dmat`.
