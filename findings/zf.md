# Child ZF findings: `on:` validation at load time, schedule event

lci version (Windows and WSL): `lci 0.0.0-dev+5b2d0a9` (5b2d0a9, main after PR #139).

Method. One workflow file per case (generator `findings/zf_gen.py`). Each file has `push` plus the case, so GitHub
must give a verdict on the push: a failed run with no jobs ("This run likely failed because of a workflow file
issue") = refused; a run with jobs = accepted; no run at all = verdict unknown (c49 below has `push:` and still got no run).
lci verdict per file: `python findings/zf_files.py local <fixture> plan` (Windows; a copy of `y_files.py` that also
records `error.code`) and `findings/y_wsl_plan.sh` in WSL (same verdicts for every diff case). GitHub verdict per file:
`python findings/zf_files.py gh <fixture>`. Fixtures were split by lci verdict (`*-ok` lci accepts, `*-bad` lci
refuses), because #49 makes one refused file stop the whole lci run. Every lci refusal is exit 2,
`error.code: config.workflow_invalid`, for `lci plan --json` and `lci run --json`.

Run URL base: https://github.com/sankalphs/lci-difftest/actions/runs/<id>

Source of most diffs: the strict checks were added for Sathvikar01/lci issues that used actionlint or the
languageservices schema as the reference (#311, #326, #655, #656, #794, #215, #881 there), not a GitHub run. GitHub's
server accepts several of these files on push. No duplicates on sankalphs/lci, nor on Sathvikar01/lci for findings 2 and 4-8 (searched: cron, timezone, schedule,
activity types, Pull_Request, choice, `branches: []`, unknown event, default does not fit, Unexpected value).

Each finding was confirmed with a `zf-min-*` fixture (matrix `ubuntu-latest` + `windows-latest`, plus a planted `red`
job) through `python harness/difftest.py all`. Windows and WSL give the same verdict. Minimal-fixture runs:
cronspace 47707729670, cronq 47707722782, cronstep60 47707734180, schedkey 47707766072, cronnum 47707717133 (`1e1`) /
47707718331 (`0x10`) / control 47707719646, tz 47707777952 (`Bogus/Zone`) / 47707779233 (`america/new_york`) / control
47707780739 (`Asia/Kolkata`), schedempty 47707761077, pushshape 47707758793 / 47707757413 / 47707756385,
branchesempty 47707712257, eventcase 47707739910, types 47707772416, pushkey 47707751155, inputdef 47707745120.

## 1. Cron strings with extra spaces, tabs, `?`, `*/60` or an empty list item: lci refuses the workflow; GitHub runs it

- OS: both (Windows and WSL `lci plan`/`lci run`: exit 2, `config.workflow_invalid`).
- Minimal workflow (`zf-min-cronspace`; same shape for the other forms):
  ```yaml
  name: m1
  on:
    push:
    schedule:
      - cron: ' 0 * * * *'
  jobs:
    ok:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::ran_m1=yes"
  ```
- Steps: `python harness/difftest.py all zf-min-cronspace zf-min-cronq zf-min-cronstep60` (or `lci plan --json` in a repo with the file).
- Expected (GitHub): the file is accepted and the push run passes. Per form (run id):
  - `' 0 * * * *'` leading space: 47707004208; `'0 * * * * '` trailing space: 47707004153
  - `"0\t*\t*\t*\t*"` tabs between fields: 47707004134
  - `'0 0 ? * *'`: 47707004174
  - `'*/60 * * * *'` (step larger than the field range): 47707004086
  - `',0 * * * *'` (empty list item): 47707004130
- Actual (lci): `.github/workflows/m1.yml:5: Invalid cron expression. Expected format: '* * * * *' (minute hour day month weekday)`, exit 2.
- Controls that match (both refuse): `@daily`, 6 fields, `60 * * * *`, `* 24 * * *`, `0 0 32 * *`, `*/0`, `''`, `~`, weekday `7`,
  `0-7`, `5-1`, `FRI-MON`, `6-0`, `MONDAY`, `L`, `15W`, `5L`, `SUN#2`, `1-2-3`, `0/0`, `*/5/2`, `*/1-5`, `1-5/0`, day `0`, month `0`, `-0`, `cron: 5`, `' '`.
- Likely cause: `internal/workflow/events.go:142` `validCron` copies the languageservices editor check (split on single
  spaces, no trim, no `?`, step value checked against the field range, empty list items refused). GitHub's server parser is looser.
- Duplicate check: none on sankalphs/lci. Sathvikar01/lci #326 (closed) added the cron check.

## 2. Cron numbers in JavaScript forms (`1e1`, `0x10`, `1.5`, weekday `0x1`): lci runs the workflow; GitHub refuses the file

- OS: both.
- Minimal workflow (`zf-min-cronnum`):
  ```yaml
  name: n1
  on:
    push:
    schedule:
      - cron: '1e1 * * * *'
  jobs:
    ok:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::ran_n1=yes"
  ```
- Steps: `python harness/difftest.py all zf-min-cronnum`.
- Expected (GitHub): "Invalid workflow file" (failed run, no jobs): `1e1` 47706969258, `0x10` 47706967935, `1.5` 47706966660, `0 0 * * 0x1` 47706970356.
  GitHub accepts `+5 * * * *` (47706971783), `00`/`0007` and lower-case names (`mon-fri`, `jan`, `Mon`), as lci does.
- Actual (lci): `lci plan` exit 0; `lci run` runs the job (success).
- Likely cause: `internal/workflow/events.go:207` `jsNumber` takes JavaScript `Number()` forms (exponent, 0x/0o/0b, decimals).
  Observed on GitHub: accepted `+5`, `00`, `0007`; refused `1.5`, `1e1`, `0x10`, `0x1`.
- Duplicate check: none.

## 3. A schedule entry with an extra key (`foo: bar`): lci refuses the workflow; GitHub runs it

- OS: both.
- Minimal workflow (`zf-min-schedkey`):
  ```yaml
  on:
    push:
    schedule:
      - cron: '0 0 * * *'
        foo: bar
  ```
- Steps: `python harness/difftest.py all zf-min-schedkey` (or `lci plan --json` in a repo with the file).
- Expected (GitHub): accepted, push run passes (47707004213).
- Actual (lci): `.github/workflows/m1.yml:6: on.schedule: Unexpected value 'foo'`, exit 2.
- Likely cause: `internal/workflow/events.go:96-99` (added for Sathvikar01/lci #794, which used actionlint as the reference).
- Duplicate check: none on sankalphs/lci; it reverses Sathvikar01/lci #794.

## 4. Schedule `timezone` is not checked: an unknown or lower-case time zone runs in lci; GitHub refuses the file

- OS: both.
- Minimal workflow (`zf-min-tz`):
  ```yaml
  on:
    push:
    schedule:
      - cron: '0 0 * * *'
        timezone: Bogus/Zone
  ```
- Steps: `python harness/difftest.py all zf-min-tz` (or `lci plan --json` in a repo with the file).
- Expected (GitHub): "Invalid workflow file" for `Bogus/Zone` (47706962439), `america/new_york` (47706964496), `'+05:30'` (47706963374).
  Accepted: `Asia/Kolkata` (47706971789), `UTC` (47706971903), `Etc/GMT+5` (47706971769).
- Actual (lci): exit 0, the job runs. lci checks only that `timezone` is a nonempty string.
- Likely cause: `internal/workflow/events.go:104-113` (no IANA zone name check; GitHub's names are case-sensitive).
- Duplicate check: none.

## 5. `schedule: []` runs in lci; GitHub refuses the file

- OS: both.
- Minimal workflow (`zf-min-schedempty`): `on: {push: , schedule: []}`.
- Steps: `python harness/difftest.py all zf-min-schedempty` (or `lci plan --json` in a repo with the file).
- Expected (GitHub): "Invalid workflow file" (47706965546).
- Actual (lci): exit 0, the job runs.
- Likely cause: `internal/workflow/events.go:91` accepts a sequence with no entries.
- Duplicate check: none (Sathvikar01/lci #759/#883 cover non-list and null schedules only).

## 6. `push: [main]`, `push: main` and `workflow_dispatch: []` run in lci; GitHub refuses the file

- OS: both.
- Minimal workflows (`zf-min-pushshape`): `on: {push: [main]}`, `on: {push: main}`, `on: {push: , workflow_dispatch: []}`.
- Steps: `python harness/difftest.py all zf-min-pushshape` (or `lci plan --json` in a repo with the file).
- Expected (GitHub): "Invalid workflow file": `push: [main]` 47706974386, `push: main` 47706975703, `workflow_dispatch: []` 47706973220.
- Actual (lci): exit 0, the push job runs (lci reads `push: [main]` / `push: main` as push with no filters).
- Likely cause: `internal/workflow/load.go` `parseTriggers` (~1351): an event value that is a sequence or a nonempty
  scalar is not refused; `checkEvent` (`events.go:57`) only checks mappings.
- Duplicate check: none.

## 7. `branches: []` (empty list) skips the push in lci; GitHub runs the workflow

- OS: both.
- Minimal workflow (`zf-min-branchesempty`): `on: {push: {branches: []}}`.
- Steps: `python harness/difftest.py all zf-min-branchesempty` (or `lci plan --json` in a repo with the file).
- Expected (GitHub): the push runs the workflow (47706976920), as if `branches` were absent.
- Actual (lci): the workflow is not run (filter no-match, `branches: fx/... does not match []`).
- Likely cause: `internal/workflow/filter.go:141` and `:187`: an empty, non-nil `Branches` slice counts as a filter that matches nothing.
- Duplicate check: none (#47 is about lists with only `!` patterns).

## 8. Event names in another case (`Pull_Request`, `Push`) make lci refuse the workflow; GitHub accepts the file

- OS: both.
- Minimal workflow (`zf-min-eventcase`): `on: [push, Pull_Request]`.
- Steps: `python harness/difftest.py all zf-min-eventcase` (or `lci plan --json` in a repo with the file).
- Expected (GitHub): accepted, the push runs the workflow (47707007751). `on: Push` alone: no run and no failed run (verdict not shown). A really unknown name (`on: [push, bogus_event]`, `on: bogus_event`) is refused by both (47706978980, 47707003848).
- Actual (lci): `.github/workflows/v1.yml:2: on: unknown event 'Pull_Request'`, exit 2.
- Likely cause: `internal/workflow/load.go:1343` `knownEvent` is case-sensitive.
- Duplicate check: none.

## 9. Unknown or wrong-case activity types and extra event filter keys make lci refuse the workflow; GitHub accepts the file

- OS: both.
- Minimal workflows (`zf-min-types`, `zf-min-pushkey`):
  `on: {push: , pull_request: {types: [opened, bogus]}}` and `on: {push: {unknownkey: x}}`.
- Steps: `python harness/difftest.py all zf-min-types zf-min-pushkey` (or `lci plan --json` in a repo with the file).
- Expected (GitHub): accepted, the push run passes. Per form: `pull_request.types: [opened, bogus]` 47707007904,
  `pull_request.types: Opened` 47707007817, `issues.types: [opened, Opened]` 47707007837, `push.unknownkey` 47707007919,
  `pull_request.tags` 47707007770. Also `push.types: [created]` and `on.push.branches: [~]` (lci refuses both): GitHub gives no run and no failed run
  (verdict not shown).
- Actual (lci): exit 2: `Unexpected value 'bogus'`, `Unexpected value 'Opened'`, `on.push: Unexpected value 'unknownkey'`,
  `on.pull_request: Unexpected value 'tags'`, `on.push: Unexpected value 'types'`, `on.push.branches: must be a glob pattern ...`.
- Likely cause: `internal/workflow/events.go:58-68` (activity types) and the `eventKeys` check (`events.go:45`), added for
  Sathvikar01/lci #311 and #655 (actionlint as the reference).
- Duplicate check: none on sankalphs/lci; it reverses Sathvikar01/lci #311 / #655. Related: #112 (repository_dispatch `types: ~`).

## 10. workflow_dispatch / workflow_call input declarations: lci refuses checks that GitHub does not make on push

- OS: both.
- Minimal workflow (`zf-min-inputdef`):
  ```yaml
  on:
    push:
    workflow_dispatch:
      inputs:
        n:
          type: number
          default: abc
  ```
- Steps: `python harness/difftest.py all zf-min-inputdef` (or `lci plan --json` in a repo with the file).
- Expected (GitHub): accepted, the push run passes. Per form: dispatch `type: number, default: abc` 47707007845; call
  `type: number, default: abc` 47707007779; call `type: boolean, default: abc` 47707007828; dispatch `type: choice` with no
  `options` 47707007821 or `options: []` 47707007794; choice `default: c` not in `[a, b]` 47707007838; an unknown input key
  `bogus: 1` 47707007818.
- Actual (lci): exit 2: `default "abc" does not fit type number`, `Missing 'options' for choice input`,
  `default "c" is not one of the options`, `Invalid key 'bogus'`.
- Note: GitHub may still refuse these when the workflow is dispatched or called; this finding is only about the push
  run, which lci stops for the whole repository (#49).
- Likely cause: `internal/workflow/load.go:1495`, `:1552`, `:1585`, `:1593`, `:1596` (added for Sathvikar01/lci #215, #656, #881).
- Duplicate check: none on sankalphs/lci.

## 11. (enhancement) The schedule event cannot be run or planned

- OS: both.
- Steps: `lci plan --event schedule --json` / `lci run --event schedule --json`.
- Actual (lci): `usage.flag_value`: `flag --event wants one of push, pull_request, workflow_dispatch, workflow_run, got "schedule"`.
- Expected: a way to run `on: schedule` workflows as GitHub's schedule run does. GitHub docs: `github.event_name` = `schedule`, `github.ref`/`github.sha` = the
  default branch and its last commit, `github.event.schedule` = the cron string. A temporary `*/5 * * * *` workflow on
  `main` (commit c990f80, removed in 44a842e) got no schedule run within about 40 minutes, so no payload is shown here.
- Duplicate check: none; same class as #113 (repository_dispatch cannot run).

## Low / notes (not separate findings)

- `cron: '0 0 1-31/0 * *'` with `push`: GitHub made no run at all (neither a failed run nor a push run); `*/0` and
  `1-5/0` give a failed run. lci refuses all three. Not reported (GitHub's own odd case).
- No-run cases (c49, e02 `on: Push`, e05 `push.types`, e36 `branches: [~]`): the workflows API lists `c49.yml` and
  `e36.yml` with the path as the name (as for refused files), but the path may be shared with other fixtures. Verdict not shown.
- `on: [push, schedule]` (schedule with no value): both accept and run (47706971709).

## Ruled out / matched

- Both refuse: `on: bogus_event`, `[push, bogus_event]`, `tags`+`tags-ignore`, `paths`+`paths-ignore`,
  `on:` empty, `on: {}`, `on: []`, `branches: ''`, `paths: ['']`, branches item that is a mapping, `'push, pull_request'` as one string,
  call input `type: strng`, call input without `type`, call output without `value`, call secret `required: maybe`, call input
  `required: maybe`, call choice input, call input default `${{ env.X }}`, dispatch `inputs: []`, dispatch input `required: maybe`,
  dispatch default `[a]`, duplicate input names `X`/`x`, workflow_run without `workflows`, workflow_run `branches`+`branches-ignore`,
  list entry `- workflow_dispatch:` mapping, schedule mapping (not list), `schedule:` null, `- {}` entry, cron with `${{ }}`.
- Both accept: `push: ~`, `[push, push]`, `create: {types: [created]}`, `check_run: {branches: ...}`, `release: {branches: ...}`,
  `page_build: {types: ...}`, `deployment_status: {types: ...}`, `merge_group: {branches: ...}`, `workflow_call: ~` + `workflow_dispatch: ~`,
  `pull_request: {types: []}`, dispatch input names `my input`, `a.b`, `1abc`, `-x`, `über`, `x_-Y9`, `_x`; call input `a.b`;
  environment default `5`; call default `${{ github.ref }}`; call number default `'5'`; `? push` key; `branches: main, dev`
  (one pattern, no match on both); two schedules; a duplicated schedule; `timezone: UTC/Asia/Kolkata/Etc/GMT+5`.

## Fixtures run

| fixture | windows | linux | GitHub |
|---|---|---|---|
| zf-cron-ok (29 files, lci accepts) | MATCH (ubuntu-only jobs, host policy) | 8 diffs (F2, F4, F5) | 29 runs, e.g. 47706971794 |
| zf-cron-bad (42 files, lci refuses; per-file) | lci error (#49); per file: 7 diffs (F1, F3) | same | 41 runs (c49 none) |
| zf-on-ok (27 files) | MATCH (ubuntu-only jobs) | 4 diffs (F6, F7) | 26 runs (e65 none on both) |
| zf-on-bad (41 files; per-file) | lci error (#49); per file: 13 run + 3 no-run diffs (F8, F9, F10) | same | 38 runs |
| zf-min-cronspace | lci error (F1) + 1 diff | lci error (F1) + 2 diffs | 47707729670 |
| zf-min-cronq | lci error (F1) + 1 diff | lci error (F1) + 2 diffs | 47707722782 |
| zf-min-cronstep60 | lci error (F1) + 1 diff | lci error (F1) + 2 diffs | 47707734180 |
| zf-min-schedkey | lci error (F3) + 1 diff | lci error (F3) + 2 diffs | 47707766072 |
| zf-min-cronnum | 2 diffs (F2) | 4 diffs (F2) | 47707717133 |
| zf-min-tz | 2 diffs (F4) | 4 diffs (F4) | 47707777952 |
| zf-min-schedempty | 1 diff (F5) | 2 diffs (F5) | 47707761077 |
| zf-min-pushshape | 3 diffs (F6) | 6 diffs (F6) | 47707758793 |
| zf-min-branchesempty | 1 diff (F7) | 2 diffs (F7) | 47707712257 |
| zf-min-eventcase | lci error (F8) + 1 diff | lci error (F8) + 2 diffs | 47707739910 |
| zf-min-types | lci error (F9) + 1 diff | lci error (F9) + 2 diffs | 47707772416 |
| zf-min-pushkey | lci error (F9) + 1 diff | lci error (F9) + 2 diffs | 47707751155 |
| zf-min-inputdef | lci error (F10) + 1 diff | lci error (F10) + 2 diffs | 47707745120 |
