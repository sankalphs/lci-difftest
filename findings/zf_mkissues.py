"""Build issues-zf.json from the child ZF findings (findings/zf.md)."""
import json

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'

INTRO = ("Method: each workflow has `push` plus the case, so the push run shows GitHub's verdict: a failed run with no "
         "jobs (\"Invalid workflow file\") = refused; a run with jobs = accepted. Every lci refusal is exit 2, "
         "`config.workflow_invalid`, for `lci plan --json` and `lci run --json`, on Windows and WSL. Because of #49, one "
         "refused file stops the whole lci run.\n\n")

sched_body = INTRO + f"""```yaml
name: m1
on:
  push:
  schedule:
    - cron: ' 0 * * * *'      # the case
jobs:
  ok:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran_m1=yes"
```

## Problem 1: valid cron strings refused

GitHub accepts (run ids): leading space `' 0 * * * *'` {R}47707004208, trailing space {R}47707004153, tabs between fields {R}47707004134, `'0 0 ? * *'` {R}47707004174, `'*/60 * * * *'` {R}47707004086, empty list item `',0 * * * *'` {R}47707004130.
lci: `Invalid cron expression. Expected format: '* * * * *' (minute hour day month weekday)`.
Likely cause: `internal/workflow/events.go:142` `validCron` copies the editor check (single-space split, no trim, no `?`, step checked against the field range, empty items refused).

## Problem 2: JavaScript number forms accepted

GitHub refuses `1e1 * * * *` {R}47706969258, `0x10 * * * *` {R}47706967935, `1.5 * * * *` {R}47706966660, `0 0 * * 0x1` {R}47706970356. (It accepts `+5`, `00`, `0007`, as lci does.)
lci: plan exit 0, the job runs. Likely cause: `events.go:207` `jsNumber` takes `Number()` forms (exponent, 0x/0o/0b, decimals).

## Problem 3: an extra key in a schedule entry refused

```yaml
  schedule:
    - cron: '0 0 * * *'
      foo: bar
```
GitHub accepts ({R}47707004213). lci: `on.schedule: Unexpected value 'foo'` (`events.go:96-99`, added for Sathvikar01/lci#794 with actionlint as the reference).

## Problem 4: `timezone` not checked

GitHub refuses `timezone: Bogus/Zone` {R}47706962439, `america/new_york` {R}47706964496 (names are case-sensitive), `'+05:30'` {R}47706963374; accepts `Asia/Kolkata`, `UTC`, `Etc/GMT+5`. lci accepts any nonempty string (`events.go:104-113`).

## Problem 5: `schedule: []` accepted

GitHub refuses ({R}47706965546); lci runs it (`events.go:91`).

Controls that match (both refuse): `@daily`, 6 fields, `60 * * * *`, `* 24 * * *`, `0 0 32 * *`, `*/0`, `''`, `~`, weekday `7`, `5-1`, `MONDAY`, `L`, `15W`, `SUN#2`, `1-2-3`, `*/5/2`, day `0`, month `0`.

Related: Sathvikar01/lci#326 (added the cron check), #759, #883."""

refuse_body = INTRO + f"""lci refuses these `on:` forms; GitHub accepts the file and runs the push. The strict checks came from Sathvikar01/lci issues that used actionlint or the editor schema as the reference (#311, #655, #215, #656, #881 there), not a GitHub run.

## Problem 1: event names in another case

`on: [push, Pull_Request]`: GitHub accepts ({R}47707007751). lci: `on: unknown event 'Pull_Request'`. (A really unknown name such as `bogus_event` is refused by both.) Likely cause: `internal/workflow/load.go:1343` `knownEvent` is case-sensitive.

## Problem 2: unknown or wrong-case activity types, extra filter keys

```yaml
on:
  push:
  pull_request:
    types: [opened, bogus]
```

GitHub accepts: `pull_request.types: [opened, bogus]` {R}47707007904, `types: Opened` {R}47707007817, `issues.types: [opened, Opened]` {R}47707007837, `push.unknownkey: x` {R}47707007919, `pull_request.tags` {R}47707007770.
lci: `Unexpected value 'bogus'` / `'Opened'` / `on.push: Unexpected value 'unknownkey'` / `on.pull_request: Unexpected value 'tags'`.
Likely cause: `internal/workflow/events.go:45` (`eventKeys`) and `:58-68` (activity types).

## Problem 3: workflow_dispatch / workflow_call input declarations

```yaml
on:
  push:
  workflow_dispatch:
    inputs:
      n:
        type: number
        default: abc
```

GitHub accepts the file on push: dispatch `number` default `abc` {R}47707007845; call `number` default `abc` {R}47707007779; call `boolean` default `abc` {R}47707007828; `choice` with no `options` {R}47707007821 or `options: []` {R}47707007794; choice default not in the options {R}47707007838; unknown input key `bogus: 1` {R}47707007818.
lci: `default "abc" does not fit type number`, `Missing 'options' for choice input`, `default "c" is not one of the options`, `Invalid key 'bogus'`.
GitHub may refuse some of these when the workflow is dispatched or called; the difference here is the push run, which lci stops for the whole repository (#49). Likely cause: `internal/workflow/load.go:1495`, `:1552`, `:1585`, `:1593`, `:1596`.

Fix idea: keep these as warnings (or gaps) instead of load errors, or check them only for the event that uses them."""

shape_body = INTRO + f"""## Problem 1: non-mapping event values accepted

`on: {{push: [main]}}`, `on: {{push: main}}` and `on: {{push: , workflow_dispatch: []}}`.

- Expected (GitHub): "Invalid workflow file": {R}47706974386, {R}47706975703, {R}47706973220.
- Actual (lci): exit 0; `push: [main]` and `push: main` are read as push with no filters, and the job runs.
- Likely cause: `internal/workflow/load.go` `parseTriggers` (~1351) does not refuse a sequence or a nonempty scalar as an event value; `checkEvent` (`events.go:57`) checks only mappings.

## Problem 2: `branches: []` matches nothing in lci

`on: {{push: {{branches: []}}}}`

- Expected (GitHub, {R}47706976920): the push runs the workflow, as if `branches` were absent.
- Actual (lci): not run (`branches: fx/... does not match []`).
- Likely cause: `internal/workflow/filter.go:141`, `:187`: an empty, non-nil `Branches` slice is a filter that matches nothing.

Related: #47 (lists with only `!` patterns)."""

sched_enh = """## Problem

`lci plan --event schedule --json` / `lci run --event schedule --json` give `usage.flag_value`: `flag --event wants one of push, pull_request, workflow_dispatch, workflow_run, got "schedule"`. Workflows that run only on `schedule` cannot be tested locally.

Expected (GitHub docs): `github.event_name` = `schedule`, `github.ref` / `github.sha` = the default branch and its last commit, `github.event.schedule` = the cron string that fired (one run per `cron:` entry). (A temporary `*/5 * * * *` workflow on the default branch of sankalphs/lci-difftest got no schedule run within about 40 minutes, so no real payload is attached.)

Suggestion: `--event schedule` with an optional `--schedule '<cron>'` to pick the entry; plan the workflows whose `on.schedule` has that cron (or all).

Same class as #113 (repository_dispatch cannot run)."""

issues = [
    {'key': 'zf15-schedule-validation', 'fx': 'zf-min-cronspace',
     'title': 'on.schedule validation differs: valid cron forms refused (spaces, tabs, ?, */60, ",0"), 1e1/0x10/1.5 accepted, extra key refused, timezone and schedule: [] not checked',
     'body': sched_body},
    {'key': 'zf8910-on-refused', 'fx': 'zf-min-types',
     'title': 'on: validation refuses files GitHub accepts: event name case (Pull_Request), unknown/wrong-case activity types, extra filter keys, input declaration checks',
     'body': refuse_body},
    {'key': 'zf67-on-shapes', 'fx': 'zf-min-pushshape',
     'title': 'on: push: [main] / push: main / workflow_dispatch: [] accepted (GitHub refuses); branches: [] matches nothing (GitHub runs)',
     'body': shape_body},
    {'key': 'zf11-schedule-event', 'fx': 'zf-min-cronspace', 'label': 'enhancement',
     'title': 'The schedule event cannot be run or planned (--event schedule refused)',
     'body': sched_enh},
]
json.dump(issues, open('issues-zf.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues))
