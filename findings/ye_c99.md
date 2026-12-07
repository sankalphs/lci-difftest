More evidence from differential testing (YE, lci 5b2d0a9, Windows and WSL).

### Runner-made timeout annotations are missing: step timeout, job timeout, and a bad step `timeout-minutes` value

- OS: both. Fixtures `ye-steptm2` (run https://github.com/sankalphs/lci-difftest/actions/runs/47803283235) and `ye-canceltm` (run [47803291276](https://github.com/sankalphs/lci-difftest/actions/runs/47803291276)). Tool: `python findings/o_annot_cmp.py ye-steptm2 ye-canceltm`.
- GitHub makes these error annotations; lci makes none (0 annotations in `result.json`):
  - Step timeout: `The action 'Run sleep 100' has timed out after 1 minutes.` (`real_*`), and `The action 'Run ./.github/actions/sleepy' has timed out after 1 minutes.` (`node_*`, local node action).
  - Job timeout: `The job has exceeded the maximum execution time of 1m0s` (every `ct*` job).
  - A step `timeout-minutes` expression that gives no number (`${{ env.T }}` = `'1'`, `${{ steps.x.outputs.t }}`, `''`, `fromJSON('')`): two errors per step, `The template is not valid. .github/workflows/steptm.yml (Line: 276, Col: 26): Unexpected value '1'` and `An error occurred when attempting to determine the step timeout.`.
- lci finds the same 14 bad values on the same steps and stores the text only in the step `error` field of `result.json` (for example `timeout-minutes: the expression gives the string "1", not a number`, `the step timed out after 1 minutes (timeout-minutes)`). The step results match: the step runs with no step limit, and the outcome is `success`. Only the annotations differ.
- Duplicate check: the body and comments of #99 do not name timeout annotations (`grep "timed out|maximum execution|step timeout"` finds nothing). Add this as new evidence to #99.
