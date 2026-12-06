# Child ZK findings: job and step keys (runs-on, needs, ids, step keys, job keys)

lci version: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (both 5b2d0a9, main after PR #139).

Method (as in zf.md). Generator `findings/zk_gen.py` writes one workflow file per case: `on: push`, the case jobs, and a
job `z` that prints `DIFF::ran_<stem>=yes`. runs-on cases that could wait for a runner that does not exist get `if: false`
on the case job, so GitHub parses the file but never queues the job. 140 cases, split by the lci `lci plan --json`
verdict (`python findings/zf_files.py local <fx> plan`) into `zk-ok` (66 files, lci accepts) and `zk-bad` (74 files, lci
refuses; #49). GitHub verdict per file: `python findings/zf_files.py gh <fx>`; join: `python findings/zk_join.py zk-ok zk-bad`.
GitHub verdicts: a failed run with no jobs ("This run likely failed because of a workflow file issue") = refused; a run with
jobs = accepted; no run = unknown. GitHub refusal texts come from `runs/<id>/annotations_partial` (see r.md).
WSL `findings/y_wsl_plan.sh` gives the same verdicts as Windows for every diff file. Each finding was confirmed with a
`zk-min-*` fixture (matrix `ubuntu-latest` + `windows-latest` job `ok`, planted `red` job) through `python harness/difftest.py all`.

Run URL base: https://github.com/sankalphs/lci-difftest/actions/runs/<id>

## 1. Empty-string values for concurrency, shell, step id and step uses pass in lci; GitHub refuses the file

- OS: both (`lci plan` exit 0; `lci run` runs the jobs, success).
- Minimal workflow (`zk-min-concurrency/.github/workflows/c1.yml`, as pushed). The other files change only the case key:
  c3 `concurrency: {group: ''}`; e1 job `defaults: {run: {shell: ''}}`; e2 step `shell: ''`; e3 step `id: ''`;
  `zk-min-usesempty` u1 / zk-ok s26 `steps: [{uses: ''}]`.
  ```yaml
  name: c1
  on: push
  jobs:
    a:
      strategy:
        matrix:
          os: [ubuntu-latest, windows-latest]
      runs-on: ${{ matrix.os }}
      concurrency: ''
      steps:
        - run: echo "DIFF::a_${{ matrix.os }}=yes"
          shell: bash
    ok:
      strategy:
        fail-fast: false
        matrix:
          os: [ubuntu-latest, windows-latest]
      runs-on: ${{ matrix.os }}
      steps:
        - run: echo "DIFF::ran_c1=yes"
          shell: bash
    red:
      runs-on: ubuntu-latest
      steps:
        - run: exit 3
  ```
- Steps: `python harness/difftest.py all zk-min-concurrency zk-min-emptyval zk-min-usesempty` (or `lci plan --json` in a repo with the file).
- Expected (GitHub): "Invalid workflow file ... Unexpected value ''" for each form:
  job `concurrency: ''` 47713893434 (L9 C18); `concurrency: {group: ''}` 47713894554; job `defaults.run.shell: ''` 47713902774;
  step `shell: ''` 47713900394; step `id: ''` 47713899136; step `uses: ''` 47714755117 (zk-min-usesempty u1; also zk-ok s26 47712691423).
- Actual (lci): exit 0. The jobs run and pass: empty concurrency means no group, empty shell means the default shell, empty
  id means no id. `uses: ''` becomes a gap (`unsupported:invalid-step`, the step is skipped) and the job passes.
- Note: `zk-min-emptyval` e4 (`- uses: ''` before a run step) got no GitHub run at all; u1 and s26 (`uses: ''` as the only step) give the refused runs above.
- Likely cause: `internal/workflow/load.go:1725` `concurrency` (scalar `''` = group ''; no check); `load.go:1325`
  `stepIDError` returns "" for an empty id; `internal/planner/steps.go:107` makes `uses: ''` an invalid-step gap, not a
  load error; empty `shell` values are read as not set.
- Duplicate check: none on sankalphs/lci (searched "concurrency empty", "step id empty", "uses empty", "shell"). Related: #108 (`run: ""`).

## 2. Empty runs-on labels and groups: lci checks them only for a job that runs, and never a literal `group: ''`; GitHub refuses the file

- OS: both.
- Minimal workflow (`zk-min-runsonempty`, o1-o4):
  ```yaml
  name: o4
  on: push
  jobs:
    a:
      if: false
      runs-on: {group: ''}     # o1: ''   o2: [ubuntu-latest, '']   o3: ~
      steps:
        - run: echo ok
  ```
- Steps: `python harness/difftest.py all zk-min-runsonempty`.
- Expected (GitHub): "Invalid workflow file ... Unexpected value ''": `''` 47713928643, `[ubuntu-latest, '']` 47713927068,
  `~` 47713925820, `{group: ''}` 47713924561. GitHub checks the file before `if:`.
- Actual (lci): exit 0, job `a` is `skip:if-false`, the rest of the workflow runs.
  Without `if: false` (local only, not pushed): `''`, `[x, '']` and `~` are refused at plan time
  (`config.expression_invalid`, "runs-on expression gives an empty label"), but `runs-on: {group: ''}` still plans as
  `run` (empty `label_os`) and starts.
- Likely cause: the check is in the planner (`internal/planner/plan.go:931` group, `:963` label), and it runs only on
  jobs that are planned to run; the group check reads only expression results ("#681"), not a literal mapping.
- Duplicate check: none on sankalphs/lci. Related: #150 (another check skipped under `if: false`), Sathvikar01/lci #681
  (empty computed runner selector, closed). No ADR documents the skip (grep of docs/decisions for `if: false`).

## 3. `concurrency: {}`, `container: {}` and `matrix.include: [{}]` pass in lci; GitHub refuses the file

- OS: both.
- Minimal workflows: `zk-min-concurrency` c2 (`concurrency: {}`), `zk-min-containerempty` k1 (`container: {}`),
  `zk-min-includeempty` x1:
  ```yaml
  strategy:
    matrix:
      os: [ubuntu-latest, windows-latest]
      include: [{}]
  runs-on: ${{ matrix.os }}
  ```
- Steps: `python harness/difftest.py all zk-min-concurrency zk-min-containerempty zk-min-includeempty`.
- Expected (GitHub): "Invalid workflow file": `concurrency: {}` "Required property is missing: group" 47713895866;
  `container: {}` "Container image cannot be empty" 47713913722; `include: [{}]` "Matrix include mapping does not contain any values" 47713919081.
- Actual (lci): exit 0. `concurrency: {}` and `include: [{}]` run as if absent (2 legs); `container: {}` runs the job on
  the host (Linux leg success; no container).
- Likely cause: `internal/workflow/load.go:1732` (mapping without `group` gives group ""), the matrix expand in
  `internal/planner/matrix.go` (an empty include entry adds nothing), and the container parse (empty image not checked;
  compare Sathvikar01/lci #629 which treats an empty image as no container).
- Duplicate check: none on sankalphs/lci. Related: #129 (other validation gaps); Sathvikar01/lci #629 (empty container image), #328 (empty matrix).

## 4. `strategy.max-parallel` 0, negative or fractional: lci refuses the workflow; GitHub runs it

- OS: both (`lci plan`/`lci run`: exit 2, `config.expression_invalid`).
- Minimal workflow (`zk-min-maxpar`, m1-m3):
  ```yaml
  name: m1
  on: push
  jobs:
    a:
      runs-on: ubuntu-latest
      strategy:
        max-parallel: 0        # m2: -1   m3: 1.5
        matrix:
          v: [1, 2]
      steps:
        - run: echo ok
  ```
- Steps: `python harness/difftest.py all zk-min-maxpar`.
- Expected (GitHub): accepted; both legs `a (1)`, `a (2)` pass: `0` 47713881456, `-1` 47713881494, `1.5` 47713881484.
- Actual (lci): `.github/workflows/m1.yml:7: job a: max-parallel: "0" must be greater than zero`; `"-1" is not a whole
  number`; `"1.5" is not a whole number`. Exit 2; with #49 no workflow of the repository runs.
- Likely cause: `internal/planner/plan.go:1096-1105` (literal value checks). Added for Sathvikar01/lci #369 (0 was
  unlimited) and #586 (fractions); GitHub accepts these literals at load.
- Duplicate check: none on sankalphs/lci (#34 is the default value). Reverses part of Sathvikar01/lci #369 / #586.

## 5. A shell that is not a built-in name and has no `{0}` (`bogus`, `perl`): lci refuses the workflow at load; GitHub fails only that step

- OS: both.
- Minimal workflows (`zk-min-shellbogus` b1: `defaults: {run: {shell: bogus}}`; `zk-min-shellperl` b2):
  ```yaml
  name: b2
  on: push
  jobs:
    a:
      strategy:
        matrix:
          os: [ubuntu-latest, windows-latest]
      runs-on: ${{ matrix.os }}
      steps:
        - shell: perl
          run: print "DIFF::perl_${{ matrix.os }}=yes\n";
    # plus the `ok` matrix job and the `red` job, as in finding 1
  ```
- Steps: `python harness/difftest.py all zk-min-shellbogus zk-min-shellperl`.
- Expected (GitHub): the file is accepted; the other jobs (`ok`, `red`) run as usual. Only the step fails, at run time:
  `perl`: "##[error]Invalid shell option. Shell must be a valid built-in (bash, sh, cmd, powershell, pwsh) or a format
  string containing '{0}'" on both OSes (47713875952); `bogus`: "##[error]bogus: command not found" (47713870606;
  the ubuntu leg was cancelled by fail-fast).
- Actual (lci): `.github/workflows/b2.yml:10: job a step 1: shell "perl" is not bash, pwsh, python, sh, cmd or
  powershell, and has no {0}`, exit 2 (`config.workflow_invalid`); no job of any workflow runs (#49).
- Likely cause: `internal/shell/command.go:56` `Resolve` error is raised while the plan is built
  (`internal/planner/steps.go:106` `resolveShell`); GitHub resolves the shell when the step starts.
- Duplicate check: none on sankalphs/lci or Sathvikar01/lci ("unknown shell", "shell bogus"). Related: #105 (an
  expression in `shell:` refused with the same message); zg.md covers custom templates with `{0}` only.

## 6. The service image shorthand (`services: {redis: redis:7}`) makes lci refuse the workflow; GitHub starts the service and runs the job

- OS: both (`lci plan`/`lci run`: exit 2, `config.workflow_invalid`).
- Minimal workflow (`zk-min-svcimage/.github/workflows/w1.yml`; plus the `ok` matrix job and the `red` job, as in finding 1):
  ```yaml
  name: w1
  on: push
  jobs:
    a:
      runs-on: ubuntu-latest
      services:
        s: redis:7
      steps:
        - run: echo "DIFF::svc=yes"
  ```
- Steps: `python harness/difftest.py all zk-min-svcimage` (or `lci plan --json` in a repo with the file).
- Expected (GitHub): accepted; job `a` passes, the service container `redis:7` starts (47714749856). A scalar service
  value is the image name: `services: {s: 5}` gives `docker pull 5` in "Initialize containers" and job `a` fails, the
  other jobs run (47713886700).
- Actual (lci): `.github/workflows/w1.yml:7: cannot unmarshal !!str `redis:7` into model.ContainerSpec`, exit 2; with #49
  no workflow of the repository runs (also on a Windows host, where the job would only be a gap). The message shows an
  internal Go type.
- Likely cause: the copied act model (`internal/act/model`) unmarshals each `services` entry into `ContainerSpec`, which
  takes only a mapping; GitHub also takes a string (the image), as for `container:`.
- Duplicate check: none on sankalphs/lci or Sathvikar01/lci ("services image", "service string", "ContainerSpec").

## 7. (low) Wrong key and line in the error for a wrong-typed step key: lci says "Unknown Property run"; GitHub names the real key

- OS: both.
- Workflows (zk-bad): step `env: [A=1]` (s13), `name: {a: b}` (s12), `timeout-minutes: '5'` (s17), `continue-on-error: 1`
  (s38), `env: ~` (s23), `continue-on-error: 'true'` (s25); a step with both `uses` and `run` (s01); a uses step with
  `with: [a]` / `with: x` (s36, s37: lci "Unknown Property steps").
- Expected (GitHub) / Actual (lci), both refuse:
  - s13 `env: [A=1]`: GitHub "(Line: 7, Col: 14): A sequence was not expected" (47712741914); lci "s13.yml:8: Unknown Property run (column 9)".
  - s12 `name: {a: b}`: GitHub "(Line: 7, Col: 15): A mapping was not expected" (47712725367); lci ":8: Unknown Property run".
  - s17 `timeout-minutes: '5'`: GitHub "(Line: 7, Col: 26): Unexpected value '5'" (47712747593); lci ":8: Unknown Property run".
  - s38 `continue-on-error: 1`: GitHub "(Line: 7, Col: 28): Unexpected value '1'" (47712695262); lci ":8: Unknown Property run".
  - s01 `uses` + `run`: GitHub "(Line: 8, Col: 9): Unexpected value 'run'" (47712745704); lci "s01.yml:6: Unknown Property steps (column 5)".
- Impact: the error points at the next line (`run:`), or at the job's `steps:` key, not at the bad value. An agent that
  follows `error.details.line` edits the wrong line.
- Likely cause: `internal/workflow/load.go:385-397` `actError` keeps the message with the highest line among the
  schema alternatives; the uses-step alternative's "Unknown Property run" (next line) wins over the real error.
- Duplicate check: none on sankalphs/lci for wrong-typed values. Related: #104 (r.md finding 3 notes the same wrong text
  for `timeout-minutes: .inf` as the first step key); Sathvikar01/lci #2 (closed: the same noise for a bad `${{ }}`,
  load.go:383). Searched "Unknown Property", "error line", "wrong line".

## Notes (not separate findings)

- Job `timeout-minutes: -1`: GitHub runs the job (success, zk-ok j09 run 47712693297); lci fails the job
  ("job timeout-minutes: "-1" is not a positive number of minutes"). Same code as #102 (`internal/runner/control.go:68`
  `m <= 0`): add negative values to #102. Step `timeout-minutes: -1` matches (both run).
- No GitHub run (verdict unknown; lci refuses): `needs: [[a]]` (n11), `needs: [a, '']` (n14), and zk-min-emptyval e4.
- runs-on forms that GitHub parses (with `if: false`) and lci accepts: `[self-hosted, foo]`, `{group: x}`,
  `{labels: [ubuntu-latest]}`, `{labels: ubuntu-latest}`, `{group, labels}`, `[]`, `5`, `true`, unknown label, `{}`,
  `{labels: []}`. Not run (they would queue). Without `if: false`, `lci plan` gives exit 0 for `[]`, `{}` and
  `{labels: []}` (local only; plan contents not inspected). Not reported: GitHub's run-time behavior is not shown.
- Reproduce the per-file lci verdicts (local only, never push `zk-all`): `python findings/zk_gen.py zk-all`, then
  `python findings/zf_files.py local zk-all plan` (writes `out/zk-all/files-plan.json`, read by `zk_join.py`), then
  delete `fixtures/zk-all`. `ZK_NOIF=1 python findings/zk_gen.py <fx> <stems>` drops `if: false` for the local check.

## Matched (same verdict, and same job results where both run; job results are from the Linux legs only, because every case job is ubuntu-latest and the Windows host runs no ubuntu-only job)

- Both refuse: job ids `a b`, `123`, `~`, `Build`+`build`; `steps: []`; no `steps`; `uses` + `steps`; outputs value a
  mapping; job `env` list/string/null; `defaults.run.foo`; `defaults.shell`; matrix `{}`, `v: []`, `v: 5`, `include: 5`,
  `include: x`, `include: [5]`, `exclude: 5`, `matrix: x`; `fail-fast: 'false'` / `1`; `max-parallel: '2'`; `services: []`;
  `outputs: []`; job `name` mapping; job `a: ~`; unknown keys in job, strategy, runs-on (`bogus`, `Labels`, `a`);
  runs-on `[[x]]`, `{labels: [x], group: [y]}`; no runs-on; `needs` unknown, `''`, `~`, `5`, mapping; `needs: b` on itself;
  step `uses`+`run`, `shell` only, `with` on run, `shell`/`working-directory`/`with: [a]`/`with: x` on uses; step ids `1abc`,
  `a.b`, `a b`, `-a`, `5`, duplicate `x`/`x`, `X`/`x`; step `env` list/string/null/mapping value; step name mapping;
  `timeout-minutes: '5'`; `continue-on-error: 'true'`/`1`; `run: [echo]`; unknown step key; env value list.
- Both accept, same job results: job ids `_job`, `job-x`+`job_x`, `job-`, `true`, `a__-`, `A-1`, `_`; `needs: a`/`[a]`/
  `[a, a]`/`[]`/`A` (case)/`[a, A]`/`aB` for job `Ab`; runs-on `[ubuntu-latest]`, expression, `["${{ }}"]`; step `id: a-b`,
  `_a`; step `name: 5`; `if: 5`, `if: true`, `if: 1.5`; step `timeout-minutes` `${{ 5 }}`, `-1`, `0`; step
  `continue-on-error: ${{ true }}`; `working-directory: 5` (both fail the step); job outputs `5`/`true`/`'a b'` key;
  `timeout-minutes: ${{ 5 }}`; `strategy: {fail-fast: false}` / `{}`; `container: ''` / `~`; `services: {}`; `defaults: {}` /
  `run: {}`; job `name: ''`; `matrix v: [1, 1]` (one leg on both).

## Fixtures run

| fixture | windows | linux | GitHub |
|---|---|---|---|
| zk-ok (66 files, lci accepts) | 4 diffs (F2; other jobs ubuntu-only, host policy) | 28 diffs (F1, F2, F3, #102 variant) | 66 runs, e.g. 47712693389 |
| zk-bad (74 files, lci refuses; per file) | lci error (#49); per file: 5 diffs (F4, F5, F6) + 2 unknown | same | 72 runs (n11, n14 none) |
| zk-min-shellbogus | lci error (F5) + 2 diffs | lci error (F5) + 3 diffs | 47713870606 |
| zk-min-shellperl | lci error (F5) + 2 diffs | lci error (F5) + 3 diffs | 47713875952 |
| zk-min-maxpar | lci error (F4) + 3 diffs | lci error (F4) + 12 diffs | 47713881456 |
| zk-min-svcscalar | lci error (F6) + 1 diff | lci error (F6) + 3 diffs | 47713886700 |
| zk-min-svcimage | lci error (F6) + 1 diff | lci error (F6) + 3 diffs | 47714749856 |
| zk-min-usesempty | 1 diff (F1) | 3 diffs (F1) | 47714755117 |
| zk-min-concurrency | 6 diffs (F1, F3) | 9 diffs (F1, F3) | 47713893434 |
| zk-min-emptyval | 8 diffs (F1) | 12 diffs (F1) | 47713902774 (e4: no run) |
| zk-min-containerempty | 1 diff (F3) | 3 diffs (F3) | 47713913722 |
| zk-min-includeempty | 2 diffs (F3) | 3 diffs (F3) | 47713919081 |
| zk-min-runsonempty | 8 diffs (F2) | 12 diffs (F2) | 47713928643 |

Per-file verdicts: 120 of 140 cases match; 18 differ (findings 1-6); 2 unknown (no GitHub run).
