
## Measured GitHub facts

| Question | GitHub | Run | lci |
| --- | --- | --- | --- |
| Matrix leg cancelled by a job in its `concurrency:` group: does fail-fast stop the other legs? | no | 51458242048, 51458242131 | the same |
| Matrix leg cancelled by its `timeout-minutes`: does fail-fast stop the other legs? | no | 51458242187 | the same |
| Job with `continue-on-error: true` that is cancelled (time limit, newer job, replaced while it waits) | `needs.<id>.result` is `cancelled`, a job with the default `if:` is skipped, the run is `cancelled` | 51458241982, 51458242083, 51458242076, 51458242434 | the same |
| Job behind a cancelled job: `cancelled()`, `failure()`, `!cancelled()`, `always()` | false, false, true, true | the same runs | the same |
| Does a leg that waits in its group count for `max-parallel`? | yes | 51458241960 (start times) | the same |
| Fail-fast: does it start when the step fails or when the leg ends (long `always()` step)? | when the leg ends | 51458242045 | the same |
| Fail-fast: leg with `continue-on-error` that fails, leg that waits for a `max-parallel` slot, leg with `continue-on-error` that runs | no cancel; cancelled; cancelled | 51458242192 | the same |
| Fail-fast and a leg that waits in a concurrency group | cancelled at once, no step runs | 51458242121, 51460325458 | mb5 |
| `needs.<id>.result` of a matrix with failed and cancelled legs | the leg that ends first without success | 51461564755, 51461564782, 51461564774, 51461564693, 51463778380 | mb2 |
| `needs.<call>.result` of a called workflow with a cancelled and a failed job | the job that ends first without success | 51465397509 | mb2 |
| A job ends: do its dependents or the waiting entrant get the group? | the dependents and next legs enter first | 51461469504, 51461469440, 51463180719 | mb1 |
| `max-parallel: 1` with one group for all legs, with and without `cancel-in-progress` | no leg is cancelled | 51460819595, 51460819268, 51461655529 | right; mb6 for the gap |
| Holder cancelled while it has a long `always()` step; a third job arrives in that time | the third one replaces the waiting one, and starts after the cleanup | 51460819578 | the same |
| Does time in the group count for `timeout-minutes`? | no | 51460819212 | the same |
| Outputs of a cancelled leg (set before the cancel, or in an `always()` step after it) | they reach `needs` | 51458242076, 51458241982 | the same |
| Outputs of a job that `cancel-timeout-minutes` ends | none | 51462174837, 51460819213 | mb7 |
| Composite action with a step `timeout-minutes`, inner `always()` / `cancelled()` / `failure()` steps, `continue-on-error`; step limit then job limit | see run | 51460819293 | the same |
| Job with `container:` and `services:` cancelled by a newer job | later `always()` and `cancelled()` steps run in the container | 51460819403 | the same, no container is left |
| Four workflows of one push with one workflow group, no `cancel-in-progress` | two succeed, two are cancelled (which ones changes) | 51458818149, 51458817992, 51458818260, 51458818050 | two and two |
| Three workflows, one group, `cancel-in-progress: true` | one succeeds, two are cancelled | 51458818171, 51458818089, 51458818134 | the same |
| Group from `github.head_ref \|\| github.run_id`, or with `github.workflow` | no cancel | 51458818055, 51458818002 | the same |
| Job groups across three workflows of one push (runs, waits, newer) | the waiting job is cancelled, the other two succeed | 51463778207, 51463778292, 51463778298 | the same |
| Three jobs with one `environment:` at the same time, no `concurrency:` | they run at the same time | 51460819173 | the same |
| Run with a failed job and a cancelled job | the run is `cancelled` or `failure`; in the measured runs the first one that `continue-on-error` does not tolerate decides | 51463180774 (`failure`), 51461853643 (`cancelled`) | lci has no run conclusion, exit 1 in both |

## Fixtures

| Fixture | Seed | Files | GitHub |
| --- | --- | --- | --- |
| mb-g1 | 11 | 9 | matched, but `w00conc`, `w03conc` (events too close: first version of the generator) |
| mb-g2 | 22 | 12 | matched, but mb1 and mb2 in `w05mix` |
| mb-g3 | 333 | 16 | matched, but mb2 in `w09mix` |
| mb-g4 | 4444 | 14 | matched, but mb2 in `w00conc`, `w01mix`, `w13conc`, #945 in `w03tmo`, and an entrant that came while the cleanup of the older one was running (`w00conc`, `w02conc`, `w07conc`) or legs that came at the same time (`w08mix`): another order on GitHub, no finding |
| mb-t1, mb-t2, mb-t3 | by hand | 11, 12, 8 | see the table |
| mb-wf1 | by hand | 13 | workflow groups |
| mb-order2 | by hand | 7 | forms of mb1 |
| mb-callres | by hand | 2 | mb2 for a call |

Minimal: mb-min-order, mb-min-mxresult, mb-min-group, mb-min-ffwait, mb-min-mp1gap, mb-min-canceltmo. The generator changed after mb-g1, mb-g2 and mb-g3 were published: their seeds do not give the same files today.

## What matched

- Everything in the table without an mb key, and the rest of the generated files: 3 to 5 entrants with and without `cancel-in-progress` (literal and from an expression), groups from matrix values, needs outputs and `github.*`, step results, `job.status`, `steps.<id>.outcome` / `conclusion`, job outputs, posts of a node action, composite actions, cleanup steps after a time limit.
- lci with other options on mb-g1, mb-g2 and mb-g3 (sleeps / 10, `findings/mb_modes.py`): `--isolate` gives the values of the default mode; second run with the cache and `--parallel 2` / `3` differ only by mb3, mb4 and mb5, and by legs that end at the same moment.
- A leg that ends at the moment of the cancel (32 runs of a workflow with 10 pairs, the arrival moved in steps of 20 ms around the end of the running leg): each leg is `success` or `cancelled`, the newer legs and the last job always run, no run hangs, no process is left.
- Three lci processes with one job group: running, waiting, newer: the waiting one is cancelled; with `cancel-in-progress: true` only the newest one passes (GitHub does this for three pushes; not measured here).
- Default mode (`--parallel 1`) on mb-g1 and mb-g2: each workflow that is `cancelled` with free slots and green there has the gap `unsupported:concurrency-parallel-1`; no other silent green workflow.
- `--failed` after a run with a cancelled leg runs that leg only and keeps the others.

## Known differences seen again (no new comment)

#945 (an `always()` step that reaches its own `timeout-minutes` after the job was cancelled: `cancelled` on GitHub, `failure` in lci: mb-g2 `w03tmo`, `w07tmo`; mb-g3 `w03tmo`, `w11tmo`), #868 (background step with `always()` after a concurrency cancel: mb-t2 `w06bg`), #985 (`queue: max`, not tested again), #1225.

## Not verified

- mb1 between two pushes (a job of the older run against a waiting job of the newer run): needs two pushes, not run.
- mb2 for a matrix of reusable calls.
- The default `cancel-timeout-minutes` of 5 minutes.
- Windows.
- `mb-t2/w10env.yml` uses the environment `nu-env` of an earlier child; no new environment was made.

## GitHub leftovers and rule slips

- Branches: `fx/mb-t1`, `fx/mb-t2`, `fx/mb-t3`, `fx/mb-g1` to `fx/mb-g4`, `fx/mb-wf1`, `fx/mb-order2`, `fx/mb-callres`, `fx/mb-min-*`. No tags, no other branches.
- One helper script was for some minutes in the scratchpad root instead of dt/mb (removed).
- One API path (`/environments`) was refused by the proxy; not tried again.
