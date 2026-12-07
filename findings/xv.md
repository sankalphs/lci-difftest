# XV: job-level key schema fuzz (permissions, environment, vars, concurrency, defaults, container/services, outputs, timeout-minutes, continue-on-error, run-name)

lci version: `lci 0.0.0-dev+5b2d0a9` on both hosts (Windows and WSL Ubuntu-26.04).
Method: `findings/xv_gen.py` writes one workflow file per case (`on: push`, ubuntu-latest jobs).
`findings/xk_tool.py local|wsl` runs lci per file with `--os-policy all`; `xk_tool.py gh` collects GitHub; `findings/xr_cmp.py errs|cmp`
compares verdicts (refused / ran) and markers. Reports: `out/<fx>/xr-report.md`.

Note for the orchestrator: on the Windows host, case names that differ only in letter case collide (one file). The first
xv-perm publish has `pa-readall.yml` / `pj-readall.yml` with `READ-ALL` content (both sides refuse). The real `read-all` cases are in xv-more (pa-readall, pj-readall: match).

## 1. A literal expression as the level of a newer permission scope (`drives: ${{ 'read' }}`) makes lci refuse the file; GitHub accepts it

- Minimal fixture: `xv-min-permexpr` (`drives: ${{ 'read' }}`, ubuntu + windows legs): GitHub both legs success https://github.com/sankalphs/lci-difftest/actions/runs/47774280453; lci exit 2 `Unknown Property drives` on Windows and WSL.

- OS: both (load; same result on Windows and WSL).
- Minimal workflow (`fixtures/xv-perm/.github/workflows/pv-newexpr.yml`; job-level form `pvj-newexpr.yml`):

```yaml
name: pv-newexpr
on: push
permissions:
  drives: ${{ 'read' }}          # job level: code-quality: ${{ 'read' }}
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::pv-newexpr=ok"
```

- Steps: `python findings/xk_tool.py local xv-perm windows all 'pv*newexpr.yml'` (or `lci run --json` in a repo with the file).
- Expected (GitHub): the file is valid and the job runs (success):
  https://github.com/sankalphs/lci-difftest/actions/runs/47770974832 (workflow level),
  https://github.com/sankalphs/lci-difftest/actions/runs/47770974763 (job level).
- Actual (lci): exit 2, `config.workflow_invalid` `.github/workflows/pv-newexpr.yml:4: Unknown Property drives (column 3)`
  (job level: `Unknown Property code-quality (column 7)`).
- Also `copilot-requests: ${{ 'write' }}` (xv-more pe-copilot): GitHub success https://github.com/sankalphs/lci-difftest/actions/runs/47773149419,
  lci `Unknown Property copilot-requests`. An invalid folded value on a newer scope is refused by both (`drives: ${{ 'bogus' }}`,
  `vulnerability-alerts: ${{ 'write' }}`), so GitHub checks the folded literal against the scope's levels.
- The same literal on an old scope (`contents: ${{ 'read' }}`, `pv-exprlit` / `pvj-exprlit`) passes on both sides, and
  `permissions: ${{ 'read-all' }}` passes on both sides. So only the scopes that act's schema lacks are affected.
- Likely cause: `internal/workflow/load.go:1136` `dropPermissions` removes a newer scope (`newPermissions`, line 1102) only when
  its value is exactly one of the levels. A `${{ ... }}` value stays in the document, and act's schema then refuses the
  unknown key. It should treat an expression the way act treats one on an old scope.
- Duplicate check: no open match (`permissions expression`, `drives`, `code-quality`, `newer permission` on both repos).
  Related: Sathvikar01/lci#795 (newer scopes refused; its fix covers only plain levels), #129 (models: write).

## 2. Null, missing and empty values of required fields pass in lci; GitHub refuses the file (extends #162 and #129, with the shared root cause)

- Minimal fixture: `xv-min-nullconc` (workflow `concurrency: ~`): GitHub failure, no jobs https://github.com/sankalphs/lci-difftest/actions/runs/47774287065 (page text does not load; the job-level form cj-null gives `Unexpected value ''`); lci exit 0, both legs pass, on Windows and WSL.

- OS: both (load; same verdict on Windows and WSL). lci runs the jobs (exit 0); GitHub gives a failed run with no jobs.
- Root cause (most rows): act's schema checker copied into lci does not read two schema rules that GitHub's
  parser enforces. `internal/act/schema/schema.go:90` `StringDefinition` has no `require-non-empty` field, so `checkString`
  (line 291) accepts `''`, `~` and a literal `${{ '' }}`. `MappingProperty.Required` (line 75) is parsed but `checkMapping`
  (line 365) never checks it, so a mapping without its required key passes. lci then reads the value with
  `internal/workflow/load.go:1737` `scalar` (null -> ""), and "" means "not set" (no group, default shell, default directory, no image).
  Exceptions: `cancel-in-progress: ~` is a boolean field (closer to #129/#104 null scalars), and a container/service without an image
  (or with `image: ''`) is GitHub's separate check "Container image cannot be empty" (act's schema has no `required` on `image`).
- Cases (fixture: file; GitHub run; GitHub message):

| fixture: case | yaml | GitHub (all: no jobs) |
|---|---|---|
| xv-conc: cw-null / cj-null | workflow / job `concurrency: ~` | runs [47771276922](https://github.com/sankalphs/lci-difftest/actions/runs/47771276922) / [47771244788](https://github.com/sankalphs/lci-difftest/actions/runs/47771244788): job `Unexpected value ''` (the workflow-level run page does not load its text; no jobs) |
| xv-conc: cw-groupnull | `concurrency: {group: ~}` | [47771236410](https://github.com/sankalphs/lci-difftest/actions/runs/47771236410) `Unexpected value ''` |
| xv-conc: cw-cipnull | `cancel-in-progress: ~` | [47771250013](https://github.com/sankalphs/lci-difftest/actions/runs/47771250013) `Unexpected value ''` |
| xv-conc: cw-nogroup / cj-nogroup | `concurrency: {cancel-in-progress: true}` (no group) | [47771248540](https://github.com/sankalphs/lci-difftest/actions/runs/47771248540) / [47771275067](https://github.com/sankalphs/lci-difftest/actions/runs/47771275067): `Required property is missing: group` |
| xv-conc: cj-exprempty, cw-groupexprempty, cj-groupexprempty, cw-exprempty | `concurrency: ${{ '' }}`, `{group: "${{ '' }}"}` (literal folded at load) | [47771242053](https://github.com/sankalphs/lci-difftest/actions/runs/47771242053), [47771234872](https://github.com/sankalphs/lci-difftest/actions/runs/47771234872): `Unexpected value ''`; also 47771273551, 47771276737 (no jobs; page text does not load) |
| xv-def: dw-shell-null | `defaults: {run: {shell: ~}}` | [47771271529](https://github.com/sankalphs/lci-difftest/actions/runs/47771271529) `Unexpected value ''` |
| xv-def: dw-wd-empty / dw-wd-null | `working-directory: ''` / `~` (workflow defaults) | [47771269848](https://github.com/sankalphs/lci-difftest/actions/runs/47771269848) / [47771262427](https://github.com/sankalphs/lci-difftest/actions/runs/47771262427) `Unexpected value ''` |
| xv-def: dj-wd-exprempty | job `defaults.run.working-directory: ${{ '' }}` | [47771259649](https://github.com/sankalphs/lci-difftest/actions/runs/47771259649) `Unexpected value ''` |
| xv-ctr: k-imgempty / k-imgnull / k-noimage | `container: {image: ''}` / `{image: ~}` / `{options: --cpus 1}` | [47771253131](https://github.com/sankalphs/lci-difftest/actions/runs/47771253131) / [47771275143](https://github.com/sankalphs/lci-difftest/actions/runs/47771275143) / [47771276593](https://github.com/sankalphs/lci-difftest/actions/runs/47771276593): `Container image cannot be empty` |
| xv-ctr: k-svc-imgempty / k-svc-null / k-svc-imgexprempty | `services: {r: {image: ''}}` / `{r: ~}` / `{r: {image: "${{ '' }}"}}` | [47771278135](https://github.com/sankalphs/lci-difftest/actions/runs/47771278135) / [47771282530](https://github.com/sankalphs/lci-difftest/actions/runs/47771282530): `Container image cannot be empty`; 47771279476 |
| xv-ctr: k-ports-empty / k-vols-empty | `ports: ['']` / `volumes: ['']` | [47771258184](https://github.com/sankalphs/lci-difftest/actions/runs/47771258184) / [47771272361](https://github.com/sankalphs/lci-difftest/actions/runs/47771272361) `Unexpected value ''` |
| xv-ctr: k-env-emptykey / k-svc-emptykey | container `env: {'': x}` / `services: {'': {image: redis:7}}` | [47771262256](https://github.com/sankalphs/lci-difftest/actions/runs/47771262256) / [47771266498](https://github.com/sankalphs/lci-difftest/actions/runs/47771266498) `Unexpected value ''` |
| xv-misc: o-emptykey | job `outputs: {'': x}` | [47771299750](https://github.com/sankalphs/lci-difftest/actions/runs/47771299750) (no jobs) |
| xv-env: e-emptymap / e-urlonly | `environment: {}` / `{url: ...}` | [47771228141](https://github.com/sankalphs/lci-difftest/actions/runs/47771228141) / [47771236865](https://github.com/sankalphs/lci-difftest/actions/runs/47771236865): `Required property is missing: name` (already in #129; these are its first GitHub runs) |

- The container/service rows are in `if: false` jobs (Docker is not running); lci skips the job and exits 0, GitHub refuses the whole file.
- Minimal workflow (any row; `fixtures/xv-conc/.github/workflows/cw-null.yml`):

```yaml
name: cw-null
on: push
concurrency: ~
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::cw-null=ok"
```

- Steps: `python findings/xk_tool.py local xv-conc windows all 'cw-null.yml'` (or `lci run --json` in a repo with the file): exit 0, job success.
- Matched (both refuse or both accept): `concurrency: [a]`, `Group:` key, `queue`-free unknown keys; `container: ''`/`~`/`${{ '' }}` (accepted by both);
  `environment: ''`, `{name: ''}`, `{name: ~}`, `${{ '' }}` (accepted and run by both).
- Duplicate check: #162 (the `''` and `{}` forms; its body names `load.go:1725`), #129 (environment without name), #247 (empty with: key),
  #104 (null scalars for if/timeout-minutes), Sathvikar01/lci#866 (empty env name), Sathvikar01/lci#629 (a run-time empty
  image runs the job on the host; GitHub does the same for an evaluated "", but refuses a literal `''`/`~` at load). The null `~`, missing-`group`, literal `${{ '' }}`, container `image: ''/~`,
  ports/volumes `''` item and empty-key forms are not listed there. Suggest a comment on #162 with the root cause above.
- lci version: 0.0.0-dev+5b2d0a9.

## 3. lci never evaluates `run-name`: a run-name that fails to evaluate (array/object result, function error) passes; GitHub refuses the run

- Minimal fixture: `xv-min-runname`: GitHub `startup_failure`, `Error when evaluating 'run-name' ... A sequence was not expected` https://github.com/sankalphs/lci-difftest/actions/runs/47774294578; lci exit 0, both legs pass, on Windows and WSL.

- OS: both (exit 0, job success, no gap on Windows and WSL).
- Minimal workflow (`fixtures/xv-more/.github/workflows/rn-arr.yml`):

```yaml
name: rn-arr
on: push
run-name: "${{ fromJSON('[1]') }}"
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::rn-arr=ok"
```

- Steps: `python findings/xk_tool.py local xv-more windows all 'rn-arr.yml'` (or `lci run --json` in a repo with the file).
- Expected (GitHub): no jobs. `Invalid workflow file ... The workflow is not valid. Error when evaluating 'run-name'. (Line: 3, Col: 11): A sequence was not expected`.
  Runs: rn-arr https://github.com/sankalphs/lci-difftest/actions/runs/47773149391;
  rn-fmterr `${{ format('{1}', 'a') }}` (`Error from function 'format': ... references more arguments than were supplied`) https://github.com/sankalphs/lci-difftest/actions/runs/47773149313;
  r-fnbad `${{ fromJSON('x') }}` https://github.com/sankalphs/lci-difftest/actions/runs/47771317505;
  r-exprobj `${{ github.event }}` (`A mapping was not expected`) https://github.com/sankalphs/lci-difftest/actions/runs/47771317879.
- Actual (lci): exit 0, `ok: true`, job success, no gap; the run-name text is never evaluated (no `run-name` code outside the
  copied act schema: `grep -rniE "run[-_]?name" internal --include=*.go` finds 0 lines). A green `lci push` for a workflow that never starts on GitHub.
- Matched: contexts and functions that GitHub refuses at load (`secrets`, `env`, `matrix`, `needs`, `job`, `runner`, `steps`,
  `strategy`, `hashFiles()`, `always()`, `success()`) are refused by both (act's schema context check). Number, boolean,
  `null`, missing property, `''`, a 1200-character literal and a 1280-character expression value run on both.
- Likely cause: the schema checks only the contexts (`internal/act/schema/schema.go:127` `checkSingleExpression`); nothing
  evaluates the value. A fix: evaluate `run-name` once at plan time with the github/inputs/vars context and fail the
  workflow on an error or a non-scalar result, as for the workflow-level concurrency group.
- Duplicate check: none (`run-name` on both repos: #125, #204, #202 are other run/step-name topics).

## 4. Concurrency groups that evaluate to null, an object, or 400+ characters: GitHub fails the run; lci runs it without a group and without a gap

- Minimal fixture: `xv-min-concgroup` (job `concurrency: ${{ null }}`): GitHub `Error when evaluating 'concurrency' for job 'j'. ... Unexpected value ''`, no jobs https://github.com/sankalphs/lci-difftest/actions/runs/47774301061; lci exit 0, both legs pass, no gap, on Windows and WSL.

- OS: both (exit 0, `ok: true`, no concurrency gap).
- Minimal workflows (`fixtures/xv-more`, `fixtures/xv-conc`):

```yaml
name: cj-nullexpr
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    concurrency: ${{ null }}         # cw-obj: workflow-level  concurrency: ${{ github.event.head_commit }}
    steps:                           # clj-500: job-level group of 500+ characters
      - run: echo "DIFF::cj-nullexpr=ok"
```

- Expected (GitHub, all: failed run with no jobs):
  - cj-nullexpr: `Error when evaluating 'concurrency' for job 'j'. (Line: 6, Col: 18): Unexpected value ''` https://github.com/sankalphs/lci-difftest/actions/runs/47773149329
  - cw-exprnull (workflow `concurrency: ${{ null }}`): no jobs https://github.com/sankalphs/lci-difftest/actions/runs/47771276772 (page text does not load)
  - cw-obj: `Error when evaluating 'concurrency'. (Line: 3, Col: 14): Unexpected value 'author', ... 'committer', ...` https://github.com/sankalphs/lci-difftest/actions/runs/47773149462
  - clj-500 (job, about 548 characters after evaluation) / cw-long (workflow, about 593): `Concurrency group name must be less than 400 characters`
    https://github.com/sankalphs/lci-difftest/actions/runs/47773149616, https://github.com/sankalphs/lci-difftest/actions/runs/47771276923.
    A plain literal workflow group (no expression) of 399 and of 400 characters runs on GitHub (cl-399, cl-400). Every failing case has
    an expression, so the check may apply only on the evaluation path; the exact bound is not pinned.
- Actual (lci): exit 0, job success. `groupName` (`internal/runner/concurrency.go:58`) interpolates the value: null gives ""
  (= no group, `wfconc.go:65` / `concurrency.go:69`), an object likely gives its JSON text (not verified), and there is no length check. No gap is listed.
- Fail-closed already: a group whose expression errors (`fromJSON('x')`, cw-fnerr/cj-fnerr, GitHub runs 47773149295 / 47773149383)
  gives the gap `unsupported:concurrency-expression` (parity incomplete). So only the three forms above are false greens.
- Likely fix: in `groupName`, treat a null/""-from-expression, a non-string result, or a group of more than 400 characters as an
  error (GitHub fails the run; lci could fail the workflow or at least list the gap).
- Duplicate check: none (`concurrency group 400`, `group name length` on both repos). Related: #134 (other GitHub size limits),
  #162 (literal `''` group; see finding 2).

## 5. `concurrency.queue` (`max`, `single`, any case, literal expression) makes lci refuse the file; GitHub accepts it

- Minimal fixture: `xv-min-concqueue` (`queue: single`): GitHub both legs success https://github.com/sankalphs/lci-difftest/actions/runs/47774307312; lci exit 2 `Unknown Property queue` on Windows and WSL.

- OS: both (load).
- Minimal workflow (`fixtures/xv-more/.github/workflows/cq-single.yml`; job-level `cqj-single.yml`):

```yaml
name: cq-single
on: push
concurrency:
  group: "xv-cq-single-xv-${{ github.sha }}"
  queue: single
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::cq-single=ok"
```

- Expected (GitHub): valid, job success. `queue: single` https://github.com/sankalphs/lci-difftest/actions/runs/47773149609,
  `queue: max` https://github.com/sankalphs/lci-difftest/actions/runs/47773149520, `queue: Max` https://github.com/sankalphs/lci-difftest/actions/runs/47773149276,
  `queue: ${{ 'max' }}` https://github.com/sankalphs/lci-difftest/actions/runs/47773149363, job level https://github.com/sankalphs/lci-difftest/actions/runs/47773149471,
  first wave `queue: max` workflow/job https://github.com/sankalphs/lci-difftest/actions/runs/47771276848 / https://github.com/sankalphs/lci-difftest/actions/runs/47771276756.
  GitHub refuses other values: `bogus`, `5`, `true`, `~` (`Unexpected value 'bogus'` etc.; both refuse).
- Actual (lci): exit 2, `config.workflow_invalid` `.github/workflows/cq-single.yml:5: Unknown Property queue (column 3)`.
- Likely cause: act's schema (`internal/act/schema/workflow_schema.json`, `concurrency-mapping`) predates the `queue` key.
  `internal/workflow/load.go:1102` `newPermissions`/`dropNewerKeys` (line 1115) handles other newer keys the same way and
  could drop a valid `queue` (case-insensitive `single`/`max`). How lci's local groups should treat `queue: max` was not tested here.
- Duplicate check: none (`concurrency queue` on both repos).

## 6. A literal expression of the wrong value or type (`${{ 'abc' }}`, `${{ '5' }}`, `${{ 'bogus' }}`) passes lci's load check; GitHub folds the literal at load and refuses the file

- Minimal fixture: `xv-min-litexpr` (step `timeout-minutes: ${{ '5' }}`): GitHub `Invalid workflow file ... (Line: 11, Col: 26): Unexpected value '5'`, no jobs https://github.com/sankalphs/lci-difftest/actions/runs/47774313107; lci exit 0, both legs pass, on Windows and WSL.

GitHub's parser reads a literal-only expression as its value and checks it against the field's type. lci's schema check skips any
value that contains `${{` (`internal/act/schema/schema.go:248` `UnmarshalYAML`: `isExpr` -> `return nil`, from `checkExpression` line 204),
so the value is never type-checked at load. The effect depends on the field:

| case (fixture) | yaml | GitHub (no jobs) | lci |
|---|---|---|---|
| step timeout (xv-misc ts-exprstr, ts-exprbad, ts-exprempty; xv-more tsx-exprstr, tsx-exprbad) | step `timeout-minutes: ${{ '5' }}` / `${{ 'abc' }}` / `${{ '' }}` | `Unexpected value '5'` https://github.com/sankalphs/lci-difftest/actions/runs/47773140944, `'abc'` https://github.com/sankalphs/lci-difftest/actions/runs/47771288751 (tsx-exprbad 47773132345: no jobs, page text does not load), `''` https://github.com/sankalphs/lci-difftest/actions/runs/47771297487 | **exit 0, step and next step run, green** |
| job cancel-timeout-minutes (xv-more tj-cto-exprstr) | `cancel-timeout-minutes: ${{ '5' }}` | `Unexpected value '5'` https://github.com/sankalphs/lci-difftest/actions/runs/47773123524 | **exit 0, green** |
| permissions (xv-more pe-bogus, pe-Read, pe-idtoken-read, pe-models-write, pe-all-bogus, pe-all-read, pe-num) | `contents: ${{ 'bogus' }}`, `contents: ${{ 'Read' }}`, `id-token: ${{ 'read' }}`, `models: ${{ 'write' }}`, `permissions: ${{ 'bogus-all' }}` / `${{ 'read' }}`, `contents: ${{ 1 }}` | `Unexpected value 'Read'` https://github.com/sankalphs/lci-difftest/actions/runs/47773134334, `'read'` https://github.com/sankalphs/lci-difftest/actions/runs/47773137899, `'write'` https://github.com/sankalphs/lci-difftest/actions/runs/47773147150, `'bogus-all'` https://github.com/sankalphs/lci-difftest/actions/runs/47773144098, `'read'` https://github.com/sankalphs/lci-difftest/actions/runs/47773136135, `A template expression is not allowed in this context` https://github.com/sankalphs/lci-difftest/actions/runs/47773118560; pe-bogus https://github.com/sankalphs/lci-difftest/actions/runs/47773145719 (no jobs; page text does not load) | **exit 0, green** |
| job timeout (xv-misc t-exprstr, t-exprbad, t-exprempty) | job `timeout-minutes: ${{ '5' }}` / `${{ 'abc' }}` / `${{ '' }}` | `Unexpected value '5'` https://github.com/sankalphs/lci-difftest/actions/runs/47771264903, https://github.com/sankalphs/lci-difftest/actions/runs/47771263170, https://github.com/sankalphs/lci-difftest/actions/runs/47771302095 | exit 1: the job fails at run time (red on both; lci still runs the other jobs of the file) |
| job continue-on-error (xv-misc ce-exprstr, ce-exprstrfalse, ce-exprempty) | `${{ 'true' }}` / `${{ 'false' }}` / `${{ '' }}` | `Unexpected value 'true'` https://github.com/sankalphs/lci-difftest/actions/runs/47771283417 etc. | exit 1 (job fails); already #106 (`${{ 'yes' }}`) |

- OS: both (same verdicts on Windows and WSL).
- Minimal workflow (`fixtures/xv-more/.github/workflows/tsx-exprstr.yml`):

```yaml
name: tsx-exprstr
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - timeout-minutes: ${{ '5' }}
        run: echo "DIFF::tsx-exprstr=ok"
      - run: echo "DIFF::tsx-exprstr-after=ok"
```

- Steps: `python findings/xk_tool.py local xv-more windows all 'tsx-exprstr.yml'`: exit 0, both markers printed.
- Not folded (run-time values, matched): step `timeout-minutes: ${{ fromJSON('"5"') }}` and `${{ fromJSON('"abc"') }}` run on both
  (tsx-jsonstr / tsx-jsonbad); step `${{ env.T }}` with T='5' runs on both. So only literal-only expressions are checked at load by GitHub.
- The reverse (GitHub accepts a literal that lci refuses): workflow `defaults.run.shell: ${{ 'bash' }}` (xv-def dw-shell-expr,
  https://github.com/sankalphs/lci-difftest/actions/runs/47771274454) is refused by lci with the #105 message; already #105.
  `drives: ${{ 'read' }}` is finding 1.
- Likely fix: in `checkExpression`/`UnmarshalYAML`, when the whole value is one expression made only of a literal (string, number,
  boolean, null), check the literal's value against the definition instead of returning early.
- Duplicate check: #106 (continue-on-error literal `${{ 'yes' }}`: same mechanism, says GitHub folds literals), #70 (literal string
  expression into a number/boolean call input: same mechanism for `with:`), Sathvikar01/lci#685
  (closed: string expression job timeout now fails the job at run time), Sathvikar01/lci#146 (closed: invalid step timeout
  expression lets the step run, correct for run-time values). No issue covers the step/cancel-timeout or permissions literals.
  Suggest one issue "literal expressions are not type-checked at load" that links #106.

## 7. (low) An environment name over 255 characters: GitHub fails the job ("Unable to create environment"); lci runs it

- Minimal fixture: `xv-min-envlen` (256-character name, ubuntu + windows legs): GitHub both legs failure https://github.com/sankalphs/lci-difftest/actions/runs/47774319754; lci exit 0, both legs pass, on Windows and WSL.

- OS: both (exit 0).
- Minimal workflow (`fixtures/xv-more/.github/workflows/e-len256.yml`): a job with `environment: xv-LLL...` (256 characters).
- Expected (GitHub): job failure, annotations `Unable to create environment with name "xv-LLL..."` and `Unable to fetch the information for
  the environment` https://github.com/sankalphs/lci-difftest/actions/runs/47773149497. 255 characters run (e-len255); 303 characters fail (xv-env
  e-name-long https://github.com/sankalphs/lci-difftest/actions/runs/47771251145).
- Actual (lci): exit 0, job success.
- Likely cause: lci does not model environments (protection rules are reported as unevaluated, Sathvikar01/lci#72); there is no name
  length check in `internal/workflow/load.go` `environmentDeployments` (line 880). Low value: a static name check at plan time would do.
- Side effect: the xv-env/xv-more cases created these GitHub environments in sankalphs/lci-difftest: `5`, `push-xv`, `xv e1`, `xv-e1`,
  the 255-character `xv-LLL...`, `xv-m1`, `xv-n1`, `xv-push`, `xv-s1`, `xv/e1` (plus deployments). Delete them if they clutter the repo.
- Duplicate check: none (`environment name` on both repos).

## Known or ruled out (no new issue)

- `permissions: read-all` / `write-all` / `{}` / every scope at read, write, none (minus id-token read, models write): match.
  The first xv-perm publish had a case-collision (see top note); xv-more pa-readall/pj-readall confirm `read-all` runs on both.
- `vars.*` (unset var = `''`, `toJSON(vars)` = `{}`, `vars` in env, run-name, runs-on, if, matrix, concurrency, continue-on-error,
  timeout, job name, step if) and `secrets.NOPE`: all match. `uses: ${{ vars.X }}` and `shell: ${{ vars.X || 'bash' }}` both refused.
- environment: string, `{name, url}`, url with `steps`/`runner`/`job`/`env` contexts, name with `matrix`/`needs`/`strategy`/`vars`/`inputs`,
  name `''`, `~`, `5`, `${{ '' }}`, `${{ null }}`, space, slash, `deployment: false` with expression name: all match. Name with `steps`,
  `env`, `runner`, `job`, `secrets`, `hashFiles()` refused by both.
- Concurrency contexts and functions: workflow level allows only github/inputs/vars and job level adds needs/strategy/matrix on both sides.
- defaults: job `working-directory` with `env`, `matrix`, `needs`, `strategy`, `inputs`, `vars`, `github` contexts run the same; `runner`, `job`,
  `steps`, `secrets`, `hashFiles()` refused by both. Workflow-level `working-directory: ${{ github.event_name }}` got no GitHub run (lci refuses).
- Container/services shapes other than finding 2 (credentials without password/user, `credentials: {}`, numeric ports/options/volumes,
  `env` with steps/secrets contexts, expression image, service `command`/`entrypoint`, service key expression, matrix image): same verdict.
- Job `timeout-minutes: 0`, `-1`, `${{ 0 }}`, `${{ -1 }}` fail in lci and run on GitHub: #102. Fraction: #83.
- Run-time non-number/non-boolean job `timeout-minutes` (`${{ true }}`, `${{ null }}`, `${{ matrix.t }}` = '5') and `continue-on-error`
  (`${{ 1 }}`, `${{ null }}`, `${{ matrix.c }}` = 'true', `${{ needs }}`): GitHub fails the run before jobs ("Error when evaluating ..."),
  lci fails the job. Red on both; #84 / Sathvikar01/lci#685. `continue-on-error: ~` likewise (GitHub `Unexpected value ''`).
- Job output values: `-0` gives `-0` in lci and `0` on GitHub (#60); `${{ steps }}` (object) passes in lci, GitHub fails the job (#235).
  Other literal types (`1.50` -> `1.5`, `0x10` -> `16`, `1e3` -> `1000`, `007` -> `7`, `.5` -> `0.5`, `True` -> `true`, `~`, `''`, `.inf`, big int) match.
- No GitHub run at all (both effectively refuse): `concurrency: {Group: ...}`, workflow `concurrency` with `hashFiles()`,
  `defaults.run: ~` at job level, job `permissions: {contents: ${{ matrix.p }}}`.

## Fixtures run

All cases are one file each; job `j` runs on ubuntu-latest (Windows host with `--os-policy all`). Windows and WSL reports are identical.

| fixture | files | windows (diff lines / matched files) | linux | findings |
|---|---|---|---|---|
| xv-perm | 61 | 3 / 58 | 3 / 58 | 1 |
| xv-env | 52 | 4 / 49 | 4 / 49 | 2 (#129), 7 |
| xv-conc | 49 | 16 / 33 | 16 / 33 | 2, 4, 5 |
| xv-def | 35 | 10 / 25 (3 are workspace-name markers, noise) | same | 2, #105 |
| xv-ctr | 53 | 10 / 43 | 10 / 43 | 2 |
| xv-misc | 90 | 30 / 64 | 30 / 64 | 2, 3, 6, known (#102 #84 #106 #60 #235) |
| xv-more | 45 | 25 / 21 | 25 / 21 | 1, 3, 4, 5, 6, 7 |
| xv-min-permexpr, xv-min-nullconc, xv-min-runname, xv-min-concgroup, xv-min-concqueue, xv-min-litexpr, xv-min-envlen | 1 each (2 legs) | diff (expected, one finding each) | diff (same) | 1-7 |

Reproduce: `python findings/xv_gen.py <fx>`, `python harness/difftest.py publish <fx>` (already published; do not republish),
`python findings/xk_tool.py local <fx> windows all`, `python findings/xk_tool.py wsl <fx> all`, `python findings/xk_tool.py gh <fx>`,
`python findings/xr_cmp.py errs <fx>`, `python findings/xr_cmp.py cmp <fx>`. Logs: `out/xv-logs/`.
Note: `fixtures/xv-perm` must not be regenerated (the generator now names the case-variant files differently than the published branch).
