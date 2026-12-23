Still open on main e0abca6 (Linux, Ubuntu 24.04): when all jobs of the called workflow are skipped, lci drops the outputs of the call; GitHub evaluates them.

Fixture `pi-min-skipout`, run https://github.com/sankalphs/lci-difftest/actions/runs/51246716490. The called workflow has one job `dep` with `if: inputs.deploy` (false) and these outputs:

```yaml
outputs:
  url: {value: "${{ jobs.dep.outputs.url || 'none' }}"}
  res: {value: "${{ jobs.dep.result }}"}
```

- GitHub: `needs.call.result` = `skipped`, `url` = `none`, `res` = `skipped`; a job with `if: always() && needs.call.outputs.url == 'none'` runs.
- lci: both outputs are empty and that job is skipped (`skip:if-false`).

`callConclusion` (`internal/runner/runner.go`) marks the call as skipped, and `callOutputs` is not called. 5b2d0a9 and 138b83f2 do the same.
