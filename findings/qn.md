# QN findings: the `vars` context and `workflow_dispatch` inputs

lci 0.0.0-dev+138b83f2 (Windows and WSL Ubuntu-26.04). Main source checked: e363bbc7 (no commit after 138b83f2 touches
`internal/runner/secrets.go`, `internal/runner/runner.go`, `internal/config`, `internal/planner` or `internal/expr`).
Logs: `out_qn_1.log` (vars runs), `out_qn_2.log` (dispatch runs), `out_qn_3.log` (WSL guard probes: qn-min-vargap
guard null; qn-vals environment warning).

No new findings for a separate issue. The one false green is in the area of the closed #372; see Comment candidates.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| qn-gap, qn-gap2 | both refuse the file (step `shell: ${{ vars.X }}`): MATCH | MATCH |
| qn-gapb (no `.lci.yml` vars) | vars gap holes: dyn, fmt, star, whole, mx, defsh green in lci, red on GitHub (run 49448460107) | same, plus callee jobs (they get a gap) |
| qn-gapb2 (`.lci.yml` `vars: {QN_OTHER: x}`) | same as qn-gapb (run 49448468023) | same |
| qn-min-vargap | ubuntu-only: no GitHub Windows jobs | dyn, whole, mx (b), defsh: GitHub failure, lci green, guard null (run 49448787463) |
| qn-vals (`.lci.yml` mirrors 19 repo vars) | 48 value markers MATCH; `shadow` = documented env-level gap (run 49448044285) | same |
| qn-disp (push) | MATCH (run 49448052511) | MATCH |
| qn-disp (7 dispatch cases + `c=Red`) | MATCH; `Red` refused by both | MATCH |
| qn-disp batch 2 (`cases2.json`: b=TRUE, yes, ''; n=''; unknown environment) | MATCH; unknown environment runs in lci (ADR 0106) | same |

## Comment candidates

- **#372** (checked on main 138b83f2): both hosts; the source of the gap scan (`secrets.go`, `runner.go:323`, `gaps.go`)
  is unchanged on e363bbc7. The fix (ADR 0090, `vars:<NAME>` gap) finds only
  constant reads (`vars.X`, `vars['X']`) in the fields that `contextReads` (`internal/runner/secrets.go:39`) scans. These
  reads of a repository variable that `.lci.yml` does not set still read `""` with no gap; the run is `ok: true`,
  `parity: complete`, `gaps: []`, and `lci status --json --local` gives `guard: null` (WSL hand run), so `lci push` posts green
  for a commit that GitHub fails:
  1. a non-constant index or the whole context: `vars[matrix.k]`, `vars[format('QN_{0}', 'X')]`, `vars.*`,
     `toJSON(vars)` (also in a job `if:` decided at plan time). `contextReads` sets `whole` for them, but `varRefs`
     (`contextRefs`) drops it;
  2. fields that are not scanned: `strategy` (`matrix:` values such as `v: ${{ fromJSON(vars.L || '["a"]') }}`, also
     `fail-fast`, `max-parallel` and a whole `strategy:` expression by source reading) and job `defaults.run.shell`
     (only `defaults.run.working-directory` is scanned). Not observable but also unscanned by source reading: workflow-level
     `concurrency` and `environment.url`.

  Minimal fixture: `qn-min-vargap` (repo vars `QN_X=hello`, `QN_LIST=["a","b"]`, `QN_SH=python`; no `.lci.yml`):

  ```yaml
  name: w
  on: push
  jobs:
    dyn:
      strategy: {matrix: {k: [QN_X]}}
      runs-on: ubuntu-latest
      steps:
        - if: vars[matrix.k] == 'hello'
          run: exit 3
    whole:
      if: contains(toJSON(vars), '"QN_X"')
      runs-on: ubuntu-latest
      steps:
        - run: exit 3
    mx:
      strategy:
        fail-fast: false
        matrix:
          v: ${{ fromJSON(vars.QN_LIST || '["a"]') }}
      runs-on: ubuntu-latest
      steps:
        - if: matrix.v == 'b'
          run: exit 3
    defsh:
      runs-on: ubuntu-latest
      defaults: {run: {shell: "${{ vars.QN_SH || 'bash' }}"}}
      steps:
        - run: exit 0          # python: SyntaxError
  ```

  GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/49448787463): failure; `dyn (QN_X)` exit 3, `whole` exit 3,
  `mx (a)` ok and `mx (b)` exit 3, `defsh` exit 1. lci (WSL, `lci run --json --parallel 1` in a clone of `fx/qn-min-vargap`):
  exit 0, `ok: true`, `parity: complete`, `gaps: []`, `warnings: []`; `dyn` step `skip:if-false`, `whole` `skip:if-false`,
  only leg `mx (a)`, `defsh` runs bash. `lci status --json --local`: `guard: null`.
  Windows (qn-gapb, https://github.com/sankalphs/lci-difftest/actions/runs/49448460107, leg windows-latest): `dyn`, `fmt`
  (`vars[format(...)]`), `star` (`vars.*`), `whole`, `mx`, `defsh` give the same greens and no vars gap. A `.lci.yml` with `vars:` that lacks the
  name (`qn-gapb2`) gives the same. Control in the same run: `if: vars.QN_X == 'hello'` gets the gap `vars:QN_X`, and a
  called workflow's input default `${{ vars.QN_X }}` and its workflow `env:` get it too (qn-gapb, linux).
  Fix idea: give `varRefs` the `whole` flag (a non-constant read could list a `vars:*` gap), and scan `j.Strategy` and
  `j.Defaults.Shell`. Severity: medium (false green; matrix lists, feature flags and shells from repository variables are common).

## Notes

- lci has no `--var`, `--var-file` or `--input` flag (`lci help --json`). The `vars` context comes only from `.lci.yml`
  `vars:` (ADR 0021); lci does not fetch repository variables from GitHub. Dispatch inputs are `--inputs <json|@file>`
  with `--event workflow_dispatch` (ADR 0106). The QN tests used these documented forms.
- A var that a job reads and `.lci.yml` does not set is a `vars:<NAME>` gap (ADR 0021, ADR 0090, #372).
- Environment-level vars are not applied: documented (ARCHITECTURE.md:129, one warning per job).
- GitHub refuses an empty variable value (HTTP 422 "Variable value cannot be empty."). Values set through
  `gh api .../actions/variables --input <json>` kept leading/trailing blanks, a tab, a trailing LF, an inner LF and
  U+1F600 byte for byte (read back and compared: 20 of 20).
- Cleanup done 2026-12-15: all 20 `QN_*` repository variables and the environment `qn-env` deleted (verified: 0 left).
  To rerun qn-vals / qn-gapb* / qn-min-vargap on GitHub, set the repository variables again with the values in
  `fixtures/qn-vals/.lci.yml` plus `QN_SH=python`, and `qn-env` with `QN_SHADOW=env`; then delete them. Use
  `gh api -X POST repos/<repo>/actions/variables --input <json>` so blanks, tab and LF stay exact.
- The orchestrator may prefer a new issue for the #372 holes (the #372 fix added the scanner; these forms were never
  reported). The text above is self-contained for either use.

## Checked and matching

- Values from `.lci.yml` `vars:` (written as JSON-style double-quoted YAML) against the same repository variables, both
  hosts (qn-vals, 48 markers): `toJSON` of `"  pad  "`, `"l1\nl2"`, `"é😀ü"`, `"${{ github.event_name }}"` (not evaluated, also
  not in `.lci.yml`), `"\t7\n"`, `" 42 "`; string-to-number compares `'true' == true` false, `'1e3' == 1000`, `' 42 ' == 42`,
  `'0x1A' == 26`, `'-0' == 0`, `'.5' == 0.5`, `'+7' == 7`, `'0o17' == 15`, `'\t7\n' == 7` true, `'1_000' == 1000` false,
  `' 42 ' < 100`, `'1e3' > 999`, `'0x1A' < 27`; `'-0' && 'y'` = y; `!'  pad  '`; `startsWith`; `'true' == fromJSON('true')`
  false; case-insensitive string compares; `vars.qn_x`, `vars['QN_X']`, `vars['qN_x']`; missing var `toJSON` null,
  `== ''` and `== null` true; `fromJSON` of JSON text, `1e3` (1000), `-0` (0), `true`, `" 42 "` (42), `"\t7\n"` (7);
  `format`, `join`, `contains`; workflow `env:` from vars; job `name:` with vars (`vals-hello-<os>`), job `timeout-minutes`
  and step `timeout-minutes` from `fromJSON(vars.QN_TO)`, step `if:`, step `continue-on-error` from a vars compare.
- `vars:QN_MISSING` gap listed for the job that reads it (qn-vals).
- Step `shell: ${{ vars.QN_SH }}`: GitHub refuses the file (run 49448027166, no jobs) and lci refuses it
  (`config.workflow_invalid` "A template expression is not allowed in this context", gap.yml:110): match.
- Job `defaults.run.shell: ${{ vars.QN_SH || 'bash' }}` is valid on GitHub (runs python): only the gap is missing (above).
- workflow_dispatch (qn-disp, `harness/q_dispatch.py`, `fixtures/qn-disp/cases.json`; inputs `n` number, `b` boolean,
  `c` choice [red, green], `e` environment, `s` string, none with a default; lci `--event workflow_dispatch --inputs @file
  --parallel 1`): all 7 dispatched cases MATCH on both hosts, 23-25 markers each. GitHub runs: n=1.50 49449017363,
  n=1e2 49449017469, n=0x10 49449017442, n=-0 49449017436, n=abc 49449017501, n=.5 49449078331, no inputs 49449078565.
  Compared: `toJSON(inputs.n)` = `toJSON(github.event.inputs.n)` = the given text (`"1.50"`, `"1e2"`, `"0x10"`, `"-0"`,
  `"abc"`, `".5"`; `null` when not given); `inputs.n == 1.5/100/16/0/0.5` true for the matching text, `'abc'` all false;
  `inputs.n > 1`; `inputs.n && 'T'` (`'-0'` truthy, null falsy); `format('[{0}]', inputs.n)`; `fromJSON(inputs.n)` (1.5,
  100, 16 for `0x10`, 0 for `-0`, 0.5 for `.5`; `abc` and null fail the step on both); `toJSON(inputs.b)` boolean,
  `toJSON(github.event.inputs.b)` string (`"false"` also when not given), `inputs.b == true`, `github.event.inputs.b == true`
  false, `== 'true'`, `inputs.b == github.event.inputs.b` false; step `if: inputs.b`; choice and environment inputs not
  given: `null` in both contexts; string not given `null`.
- Choice value in another case (`c=Red` for options `red, green`): GitHub 422 "Provided value 'Red' for input 'c' not in
  the list of allowed values"; lci exit 2 `usage.flag_value` "input c is choice: \"Red\" is not one of red, green": match.
- The help text "a value of the wrong type ... [is an error]" does not refuse number inputs on 138b83f2: `abc`, `0x10`,
  `1e2`, `-0`, `.5` run with the text, as on GitHub (ADR 0106; the help sentence means booleans and choices).

## Ruled out

- Environment input with a name that does not exist (`e=qn-nosuch-env`): GitHub 422 "Provided environment
  'qn-nosuch-env' does not exist in the repository"; lci runs the workflow (both hosts). Documented: ADR 0106
  ("`environment` inputs take any string: lci has no environments to check").
- Rechecked on 138b83f2 (qn-disp batch 2): boolean `TRUE` and `yes` refused by both (GitHub 422 "not in the list of
  allowed values", lci `usage.flag_value`); `b=""` and `n=""` MATCH (runs 49450299448, 49450299457: no value, `null` /
  boolean `false`). Not retested here: required input not given (#110, #457, verified fixed on 4b225af1), whitespace
  values (#635).

- `environment: qn-env` job: GitHub reads the environment variable `QN_SHADOW=env`, lci the repository value `repo`
  (both hosts, qn-vals `envjob`); `vars.QN_X` (repository only) matches. Documented: ARCHITECTURE.md:129 and
  Sathvikar01/lci#72. The run has the warning "vals.yml/envjob uses environment qn-env: protection rules (...),
  environment secrets and vars are not applied locally; the job ran without them" (WSL, 138b83f2).
- Not tested on this build: a variable value near the 48 KB limit (UZ did 48000 chars on 5b2d0a9); `strategy.matrix`
  and job `if:` on a set variable (UZ matched them on 5b2d0a9; qn-vals used job `name:`, `timeout-minutes`, step `if:`).
