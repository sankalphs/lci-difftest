# Findings r: how workflow YAML is read (Windows + WSL)

lci versions: Windows `lci 0.0.0-dev+1bd0c06`, WSL `lci 0.0.0-20261206102113-bfbcbe4` (same tree).
All findings are on both OSes. Reproduce any fixture with:
`cd D:\Coding\lci-difftest && python harness/difftest.py all <fixture>`, then read `out/<fixture>/report.md`.
Locally: in a clone of branch `fx/<fixture>`, run `lci plan --json` or `lci run --json`.
GitHub error texts come from `https://github.com/sankalphs/lci-difftest/actions/runs/<id>/annotations_partial`
(header `X-Requested-With: XMLHttpRequest`). `gh run view` does not show them.

## 1. A second YAML document makes lci reject the workflow; GitHub runs the first document

- Fixture: `r-min-seconddoc` (first seen in `r-yamlerr` `a-crossdoc.yml`).
```yaml
name: seconddoc
on: push
jobs:
  ok:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
---
note: a second document
```
- Expected (GitHub): the run starts the jobs of the first document; the second document is ignored.
  https://github.com/sankalphs/lci-difftest/actions/runs/47668134415
- Actual (lci): exit 2, `config.workflow_invalid`: `seconddoc.yml:25: a second YAML document; a workflow file must hold one document`.
- Likely cause: `internal/workflow/load.go:330-340`: after the first document it decodes once more and returns
  an error for ANY next document, valid or not.
- Duplicates: none on sankalphs/lci. Related: Sathvikar01/lci#279 (malformed second document accepted), #203 (config file).

## 2. `if: ~` or `if: ''` makes lci reject the workflow; GitHub uses the default `success()`

- Fixture: `r-min-ifnull` (files `ifnull.yml`, `ifempty.yml`).
```yaml
    steps:
      - if: ~          # or: if: ''
        run: echo "DIFF::ifnull=ran"
      - name: fail
        if: ~
        run: exit 1
      - if: always()
        run: echo "DIFF::ifnull_after=${{ job.status }}"
```
- Expected (GitHub): both steps run as with no `if:`; the `exit 1` step fails the job (`ifnull_after=failure`).
  `if: ''` also runs the step. https://github.com/sankalphs/lci-difftest/actions/runs/47668138933 (`~`),
  https://github.com/sankalphs/lci-difftest/actions/runs/47668138861 (`''`)
- Actual (lci): exit 2. `~`: `Failed to parse: got unexpected character '~' while lexing expression`.
  `''`: `Failed to parse: unexpected end of input while parsing variable access ...`.
- Likely cause: `internal/workflow/types.go:132` (`If string // "" if not set`): a null scalar gives the text `~`,
  and an explicit empty string is parsed as an expression. See `unwrapIfLiterals` (`internal/workflow/load.go:1760`).
- Duplicates: none found ("if null", "empty if").

## 3. `timeout-minutes: .inf` makes lci reject the workflow; GitHub runs the job (and the error text is wrong for a step)

- Fixture: `r-min-tmoinf`.
```yaml
  t:
    runs-on: ubuntu-latest
    timeout-minutes: .inf
    steps:
      - run: echo "DIFF::tmoinf=ran"
      - timeout-minutes: .inf
        run: echo "DIFF::tmoinf_step=ran"
```
- Expected (GitHub): the job and both steps run and pass.
  https://github.com/sankalphs/lci-difftest/actions/runs/47668143607
- Actual (lci): exit 2. Job level: `cannot unmarshal !!str `Infinity` into float64`. When `timeout-minutes: .inf`
  (or `.nan`) is the FIRST key of a step, the error is wrong: `tmoinf.yml:36: Unknown Property run (column 9)`
  (the `run:` line is valid). With `.inf` as the second key the error is the unmarshal error again.
- Likely cause: `internal/workflow/scalar.go:59-66` (`literalText` gives `Infinity`/`NaN`) used by `canonScalars`
  (`scalar.go:263`): the rewritten text no longer decodes into the float64 timeout field.
- Duplicates: none on sankalphs/lci. Related: Sathvikar01/lci#552 (canonScalars stringifies `.inf`), #462 (huge timeouts).

## 4. An expression in a step `shell:` makes lci reject the workflow; GitHub evaluates it

- Fixture: `r-min-exprshell`.
```yaml
      - shell: ${{ 'python' }}
        run: |
          import sys
          print("DIFF::exprshell=" + sys.version_info.__class__.__name__)
```
- Expected (GitHub): the step runs under python on both OSes (`exprshell=version_info`).
  https://github.com/sankalphs/lci-difftest/actions/runs/47668148280
- Actual (lci): exit 2: `job t step 1: shell "${{ 'python' }}" is not bash, pwsh, python, sh, cmd or powershell, and has no {0}`.
- Likely cause: `internal/planner/steps.go:106` (`resolveShell` checks the raw text, no evaluation).
- Duplicates: none on sankalphs/lci. Related: Sathvikar01/lci#406, #636 (job `defaults.run.shell` expressions), #727 (composite).

## 5. An expression in `needs:` makes lci reject the workflow; GitHub evaluates it to a job id

- Fixture: `r-min-exprneeds`.
```yaml
  t:
    runs-on: ubuntu-latest
    needs: ${{ 'ok' }}
    steps:
      - run: echo "DIFF::needs_ok=[${{ needs.ok.result }}]"
```
- Expected (GitHub): `t` waits for `ok`; `needs_ok=[success]`.
  https://github.com/sankalphs/lci-difftest/actions/runs/47668153923
- Actual (lci): exit 2: `job t needs "${{ 'ok' }}", which is not a job of this workflow`.
- Likely cause: `internal/planner/dag.go:31` (needs ids are taken as literal text, no evaluation).
- Duplicates: none found.

## 6. Non-boolean YAML 1.1 `continue-on-error` (`yes`, `on`, `${{ 'yes' }}`) runs in lci; GitHub rejects the file

- Fixture: `r-min-coe` (files `coe-yes.yml`, `coe-expr.yml`, `coe-job-on.yml`).
```yaml
      - continue-on-error: yes          # also: ${{ 'yes' }}
        run: exit 5
      - run: echo "DIFF::coe_after=ran"
# job level:
  t:
    continue-on-error: on
```
- Expected (GitHub): workflow file error, no jobs. `(Line: 11, Col: 28): Unexpected value 'yes'` for the step value
  AND for the literal expression `${{ 'yes' }}` (GitHub folds it); `Unexpected value 'on'` for the job.
  https://github.com/sankalphs/lci-difftest/actions/runs/47668159702 (yes),
  https://github.com/sankalphs/lci-difftest/actions/runs/47668158571 (expr),
  https://github.com/sankalphs/lci-difftest/actions/runs/47668160833 (job on)
- Actual (lci): the workflow runs. Step `yes` / `${{ 'yes' }}` is silently false: the step fails, the next step is
  `skip:previous-failure`, no message. Job `on`: each leg fails with `job continue-on-error: "on" is not true or false`.
- Likely cause: `internal/workflow/types.go:221` / `:159` (`ContinueOnError string`, checked only at run time).
- Duplicates: job level is close to sankalphs/lci#84 (non-boolean job continue-on-error per leg). Step level:
  Sathvikar01/lci#238 (string expression enables step continue-on-error) is related. No exact match.

## 7. YAML core tags on plain scalars are ignored: `!!int 017` is `017` in lci, `17` on GitHub

- Fixture: `r-min-tags` (`tag-int-env.yml`; first seen in `r-yamlok` `tag-intenv.yml`).
```yaml
    env:
      I1: !!int 017
      I2: !!int 0x1F
      I3: !!float 1.50
      I4: !!str 017
    steps:
      - run: |
          echo "DIFF::tagint_env=$I1,$I2,$I3,$I4"
          echo "DIFF::tagint_expr=${{ env.I1 }},${{ env.I2 }},${{ env.I3 }}"
```
- Expected (GitHub): `17,31,1.5,017` (env and expression).
  https://github.com/sankalphs/lci-difftest/actions/runs/47668167063
- Actual (lci): `017,0x1F,1.50,017`.
- Likely cause: `internal/workflow/scalar.go:286` (`if n.Style != 0 { return }` in `canonScalars`): yaml.v3 sets
  `TaggedStyle` on an explicitly tagged scalar, so `!!int 017` is skipped and keeps its source text. GitHub
  converts it to the number.
- Duplicates: none. (#82 is expression literals; d-yamlenv/#60 untagged scalars.)

## 8. lci accepts YAML tags that GitHub rejects: custom tags and core tags on quoted scalars

- Fixture: `r-min-tags` (`tag-custom.yml`, `tag-int-quoted.yml`, `tag-bool-quoted.yml`; `r-yamlok` also `tag-null.yml`).
```yaml
    env:
      C1: !foo bar                      # custom tag
    timeout-minutes: !!int "5"          # core tag on a quoted scalar
    continue-on-error: !!bool "true"
    env: { N1: !!null '' }
```
- Expected (GitHub): workflow file error, no jobs: `Unexpected tag '!foo'`;
  `The scalar style 'DoubleQuoted' on line 10 and column 22 is not valid with the tag 'tag:yaml.org,2002:int'`
  (same for `bool`, and `'SingleQuoted' ... 'tag:yaml.org,2002:null'`).
  https://github.com/sankalphs/lci-difftest/actions/runs/47668164465 (custom),
  https://github.com/sankalphs/lci-difftest/actions/runs/47668165696 (int),
  https://github.com/sankalphs/lci-difftest/actions/runs/47668163495 (bool),
  https://github.com/sankalphs/lci-difftest/actions/runs/47667216763 (null, r-yamlok)
- Actual (lci): the workflows run (custom tag value `bar`, timeout 5, continue-on-error true, N1 set to the empty string).
- Likely cause: `internal/workflow/load.go` `parse` (~line 140-170): no tag check next to `DuplicateKey`/`mergeKey`.
- Duplicates: none.

## 9. `timeout-minutes: ~` or empty (job or step) runs in lci; GitHub rejects the file

- Fixture: `r-min-tmonull` (`tmonull.yml` job level, `tmoempty.yml` step level).
```yaml
  t:
    runs-on: ubuntu-latest
    timeout-minutes: ~
    steps:
      - timeout-minutes:
        run: echo hi
```
- Expected (GitHub): `(Line: 10, Col: 22): Unexpected value ''`, no jobs.
  https://github.com/sankalphs/lci-difftest/actions/runs/47668169189 (job ~),
  https://github.com/sankalphs/lci-difftest/actions/runs/47668168080 (step empty)
- Actual (lci): the job runs and passes.
- Likely cause: `internal/workflow/types.go:158` / `:222` (`TimeoutMinutes string`: null and empty are "not set").
- Duplicates: none (#83, #102 are other values).

## 10. Expressions in `env:`/`with:`/matrix keys and in step `id:` are taken literally; GitHub evaluates them

- Fixture: `r-min-exprkey`.
```yaml
  t:
    runs-on: ubuntu-latest
    env:
      ${{ 'JOB_K' }}: job-v
    steps:
      - uses: actions/checkout@v4
      - env:
          ${{ format('STEP_{0}', 'K') }}: step-v
        run: echo "DIFF::envkey=[${JOB_K-unset}][${STEP_K-unset}]"
      - uses: ./.github/actions/say      # composite, input msg (default none)
        with:
          ${{ 'msg' }}: from-expr-key
      - id: ${{ 'x' }}
        run: echo ran
      - run: echo "DIFF::idoutcome=[${{ steps.x.outcome }}]"
  t2:
    strategy:
      matrix:
        ${{ 'k' }}: [v1]
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::matk=[${{ matrix.k }}]"
```
- Expected (GitHub): `envkey=[job-v][step-v]`, `say=from-expr-key`, `idoutcome=[success]`, `matk=[v1]`.
  https://github.com/sankalphs/lci-difftest/actions/runs/47668688765 (first run without id/matrix: 47668172978)
- Actual (lci): `envkey=[unset][unset]`, `say=none`, `idoutcome=[]`, `matk=[]` (no error, no warning). The leg name
  `t2 (ubuntu-latest, v1)` is the same on both sides.
- Likely cause: env/with keys are never evaluated: `internal/runner/env.go:194` (`jobEnv`),
  `internal/runner/step.go:649` (`stepEnv`), the input map of local actions (`internal/runner/action.go`), the step
  id and the matrix keys (`internal/planner`).
- Duplicates: none found.

## 11. `run: ""` (empty script) is skipped as `unsupported:invalid-step`; GitHub runs it as a passing step (low)

- Fixture: `r-min-emptyrun`.
```yaml
    steps:
      - run: ""
      - run: echo "DIFF::emptyrun_after=${{ job.status }}"
```
- Expected (GitHub): step `run` with conclusion success. https://github.com/sankalphs/lci-difftest/actions/runs/47668177901
- Actual (lci): step skipped, reason `unsupported:invalid-step`, listed in `gaps`. The job result is the same.
- Likely cause: `internal/planner/steps.go:104-108` (`s.Run != ""` means "has run"; an empty string falls into
  the invalid case).
- Duplicates: none.

## Ruled out / matched

- Matched (r-anchors, r-yamlok): anchors and aliases for steps, step lists, env maps, matrix lists, whole jobs
  (`d: *jobc`, `github.job` = `d`), `if:` and `continue-on-error:` values, alias as a mapping key, alias as a job id
  (job name = anchor text), anchors inside `on:` filters, `...` document end.
- Matched (r-blocks): `|`, `|-`, `|+`, `>`, `>-`, `|2` in `env:` and `run:`; multi-line plain, double- and
  single-quoted scalars; tabs and trailing spaces in scripts; a 9000-char env value; a 12000-char script line;
  Unicode/emoji in job and step names.
- Matched (r-files): GitHub and lci both run `.yaml`, `.hidden.yml`, `dbl.yml.yml`, `sp ace.yml`, `ünï.yml`;
  both ignore `sub/nested.yml`, `upper.YML`, a file with no extension.
- Matched (r-crlf, r-bom): CRLF workflow file (blob kept CRLF via `-text`, checked) and a UTF-8 BOM.
- Both reject (r-yamlerr, lci verdict from `lci plan`, GitHub error per run): merge key `<<`, duplicate job/env/step
  keys, case-only duplicate env keys, `Runs-On`/`Steps`/`Run` key case, unknown keys, job ids `1job`, `a.b`, `-ab`,
  `jöb`, 101 chars, `runner` in workflow `env:`, a null step, a step with only `name:`, tab indentation,
  `if: yes/no/Off/y`, `fail-fast: yes`, `timeout-minutes: "5"` and `1:30`, a boolean call input `yes`.
- Both accept, same result: `if: True`, `if: 0/1/false/FALSE`, `!!str` values and `if: !!str false`,
  `continue-on-error: True`, `timeout-minutes: 0x10`, job `defaults.run.shell: ${{ 'python' }}` (python ran on
  both, r-min-exprkey `t3`), `name: 123` / `4.50` (shown `4.5`), `name: ~`.
- Variant of #70 (not reported again): reusable call `with: num: 1_0` runs in lci (read as 10); GitHub:
  `Unexpected value '1_0'` (startup_failure, run 47667221739).
- `r-yamlok` / `r-yamlerr` diffs are all covered by findings 6-11 and 1-5 above, plus #49 (one invalid file stops
  the lci run). `y-ifOff.yml` overwrote `y-ifoff.yml` on Windows (case), so lower-case `off` was not tested.

## Fixtures run

| fixture | windows | linux | GitHub runs |
|---|---|---|---|
| r-anchors | MATCH | MATCH | 47667185952 |
| r-blocks | MATCH | MATCH | 47667190923 |
| r-files | MATCH | MATCH | 47667196630 (+4) |
| r-crlf | MATCH | MATCH | 47667202570 |
| r-bom | MATCH | MATCH | 47667207182 |
| r-yamlok | 13 diffs (findings 6-11, #70 variant) | 14 diffs (same) | 34 runs (one per file), e.g. 47667221589 |
| r-yamlerr | 9 diffs (#49 lci error; per-file verdicts above, findings 1-5) | 9 diffs (same) | 32 runs (one per file), e.g. 47667245300 |
| r-min-seconddoc | 3 diffs (finding 1) | 3 diffs | 47668134415 |
| r-min-ifnull | 7 diffs (finding 2) | 7 diffs | 47668138933, 47668138861 |
| r-min-tmoinf | 4 diffs (finding 3) | 4 diffs | 47668143607 |
| r-min-exprshell | 4 diffs (finding 4) | 4 diffs | 47668148280 |
| r-min-exprneeds | 4 diffs (finding 5) | 4 diffs | 47668153923 |
| r-min-coe | 3 diffs (finding 6) | 3 diffs | 47668159702, 47668158571, 47668160833 |
| r-min-tags | 5 diffs (findings 7, 8) | 5 diffs | 47668167063, 47668164465, 47668165696, 47668163495 |
| r-min-tmonull | 2 diffs (finding 9) | 2 diffs | 47668169189, 47668168080 |
| r-min-exprkey | 4 diffs (finding 10) | 4 diffs | 47668688765 (rerun; first 47668172978) |
| r-min-emptyrun | 1 diff (finding 11) | 1 diff | 47668177901 |
