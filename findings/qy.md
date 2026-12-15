# QY findings: regressions next to recent fixes (5b2d0a9..138b83f2)

lci: Windows `lci 0.0.0-dev+138b83f2`, WSL `~/.local/bin/lci` 138b83f2. Old build for "(main only)" checks: 5b2d0a9
(built from source in a scratch clone, Windows and linux/amd64). Newest main source checked: e363bbc7 (its 13 commits
after 138b83f2 change only setup-java, the step process start (`internal/executor`), a deprecationMessage check and
the leg cache; none touches the code of the findings below).

## 1. A strategy expression value error found at plan time stops the whole run (exit 2); GitHub fails only that job and runs the rest

- Examples: `strategy: ${{ fromJSON('null') }}`, `fail-fast: ${{ fromJSON('"false"') }}`, a matrix `include: [{}]`
  from an expression.
- OS: both. Severity: medium (false red for every workflow of the repository: no job of any file runs, exit 2).
- Commit: 4eef9376 "fix(workflow): a whole strategy given as one expression runs" (Fixes #573). Its message says "A
  value error fails only the job, with no legs", but that holds only when the expression reads `needs` (run time).
  An expression that the plan evaluates and that gives a bad value makes `lci run` fail with
  `config.expression_invalid` before any job starts. The field forms (`fail-fast:` or `matrix:` as one expression)
  and an include `[{}]` from an expression stop the run in the same way, and also on 5b2d0a9, so this is not a
  regression of the fix; the fix added one more form of an old pattern. Same class as open #692 (empty `runs-on`
  label from an include leg), other fields.
- GitHub: the run gets an annotation `Error when evaluating 'strategy' for job '<job>'` and that job gets no legs;
  the other jobs and the other workflow files run.
  - https://github.com/sankalphs/lci-difftest/actions/runs/49482793535 (a.yml): `Error when evaluating 'strategy' for
    job 'bad'. .github/workflows/a.yml (Line: 13, Col: 15): Unexpected value ''`; job `ok` runs on both OSes.
  - https://github.com/sankalphs/lci-difftest/actions/runs/49482793452 (b.yml): `Error when evaluating 'strategy' for
    job 'field'. .github/workflows/b.yml (Line: 14, Col: 18): Unexpected value 'false'`; job `other` runs.
  - More values (fixture qy-strat, run https://github.com/sankalphs/lci-difftest/actions/runs/49481817260): each job
    fails alone: `{"matrix":null}` and `{"max-parallel":null,...}` "Unexpected value ''", `{"matrix":{}}` "matrix must
    define at least one vector", `{"fail-fast":"false"}` "Unexpected value 'false'", `{"max-parallel":"2"}`
    "Unexpected value '2'", `{"Matrix":...}` "Unexpected value 'Matrix'"; 10 other jobs of the file run green.
  - qy-mxnull, run https://github.com/sankalphs/lci-difftest/actions/runs/49482773927: `matrix: ${{
    fromJSON('{"include":[{}]}') }}` gives `Error when evaluating 'strategy' for job 'rtincl'. .github/workflows/m.yml
    (Line: 16, Col: 15): Matrix include mapping does not contain any values`; the 7 other jobs run.
- Actual (lci 138b83f2, both hosts, `lci run --json --parallel 1`): exit 2, no job runs:
  `{"code": "config.expression_invalid", "message": ".github/workflows/a.yml:13: job bad: strategy expression gives
  null, want an object", ...}`. With a.yml removed, b.yml gives `job field: fail-fast: Unexpected value 'false'`; the
  include case gives `job rtincl: Matrix include mapping does not contain any values`. Each value of the list above
  gives its own plan error (`strategy.matrix expression gives null`, `Matrix must define at least one vector`,
  `max-parallel: expression gives a string "2", want a number`, `strategy: Unexpected value 'Matrix'`).
- The same values from `needs` (run time) fail only that job in lci, as on GitHub (`rtnul`/`rtffs` checked locally:
  `f3.yml/rtnul failure strategy: strategy expression gives null, want an object`, the other jobs run).
- Repro: `lci run --json --parallel 1` on the minimal fixture.
- Minimal fixture: `qy-min-stratplan`

  ```yaml
  # .github/workflows/a.yml
  on: push
  jobs:
    ok:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      steps:
        - run: echo "DIFF::ok=ran"
    bad:
      strategy: ${{ fromJSON('null') }}
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::bad=ran"
  # .github/workflows/b.yml: job other (as ok) and job field with
  #   strategy: {fail-fast: ${{ fromJSON('"false"') }}, matrix: {qv: [1]}}
  ```
- Likely cause: `internal/planner/plan.go` (`strategyFields` and the matrix expansion return an error that the plan
  turns into `config.expression_invalid` for the whole run); the run-time path keeps it per job.

## 2. An `env:` key expression that gives the name of another key of the same `env:` (any case) runs; GitHub fails with "'QE' is already defined"

- OS: both. Severity: medium (false green; which value wins depends on the key order and, on Windows, on the case).
- Commit: 3ee6bd15 "fix(runner): evaluate an expression key of env" (Fixes #105). evalEnv now evaluates a key such
  as `${{ format('Q{0}', 'E') }}` and sets the variable, but it does not check the result against the other keys of
  that mapping. GitHub checks the evaluated keys without case. 54106c2c (#569) checks only keys that are one string
  literal, at load. On 5b2d0a9 the key was not evaluated (a variable named `${{ ... }}`), so the step also ran green
  (`samedup=[lit]`); the fix changed which value wins, not the result. Not "(main only)".
- GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/49483449251), both OSes, each job fails, job `ok`
  passes:
  - step `env: {QE: lit, "${{ format('Q{0}', 'E') }}": expr}`: `The template is not valid. .github/workflows/d.yml
    (Line: 22, Col: 11): 'QE' is already defined` (step fails, no output);
  - step `env: {QD: lit, "${{ format('q{0}', 'd') }}": expr}`: `(Line: 34, Col: 11): 'qd' is already defined`;
  - job `env: {QJ: lit, "${{ format('Q{0}', 'J') }}": expr}`: `(Line: 45, Col: 7): 'QJ' is already defined`, the job
    fails before its steps.
  - The same for the key first and the literal second (fixture qy-envkey, run
    https://github.com/sankalphs/lci-difftest/actions/runs/49482762873: `'QF' is already defined`).
- Actual (lci 138b83f2): all jobs green. Linux: `samedup=[expr]`, `casedup=[lit][expr]` (two variables), `jobdup=[expr]`;
  Windows: `samedup=[expr]`, `casedup=[expr][unset]`, `jobdup=[expr]`. Key first, literal second: `[lit]` (last wins).
- Repro: `lci run --json --parallel 1` on the minimal fixture (Windows and WSL).
- Minimal fixture: `qy-min-envkeydup`

  ```yaml
  on: push
  jobs:
    samedup:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      defaults: {run: {shell: bash}}
      steps:
        - env:
            QE: lit
            ${{ format('Q{0}', 'E') }}: expr
          run: echo "DIFF::samedup=[${QE-unset}]"
  ```
- Likely cause: `internal/runner/env.go` `evalEnv`: `into.set(name, ...)` after `InterpolateString(k)` with no check
  of `name` against the names already set from this block (case-insensitive).
- Duplicates: #569 (closed, literal keys at load) and #105 (closed, keys not evaluated) are the neighbours; no issue for
  evaluated keys.

## 3. `env:` given as one expression: an object member with an empty name (`{"": "e", "QK": "k"}`) runs on Linux; GitHub fails with "Unexpected value ''"

- OS: Linux (on Windows lci fails the step too, but only because CreateProcess refuses the `=e` entry: `shell bash ...
  could not start: ... The parameter is incorrect`). Severity: low (false green for a rare value).
- Commit: 4dcbbe19 "fix(workflow): set the variables of an env: given as one expression" (Fixes #230). `evalEnvExpr`
  refuses a non-object result and array/object members, but sets a member with the name `""`. The env key path
  (3ee6bd15, `the key is empty`) refuses an empty key, so the two env forms differ. On 5b2d0a9 the expression was
  ignored (green, `QK` unset), so not "(main only)".
- GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/49483440445): step
  `env: ${{ fromJSON('{"":"e","QK":"k"}') }}` fails on both OSes: `The template is not valid. .github/workflows/e.yml
  (Line: 20, Col: 14): Unexpected value ''`. A job-level `env:` expression with the same value fails the job before its
  steps (fixture qy-envx2, run https://github.com/sankalphs/lci-difftest/actions/runs/49482743989, `(Line: 42, Col:
  10): Unexpected value ''`). A blank name `" "` runs on GitHub, as in lci.
- Actual (lci 138b83f2, WSL): the job is green, `emptykey=[k]`; job-level form also green (`jobemptykey=[k]`).
- Repro: `lci run --json --parallel 1` in WSL on the minimal fixture.
- Minimal fixture: `qy-min-envemptykey`

  ```yaml
  on: push
  jobs:
    emptykey:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      defaults: {run: {shell: bash}}
      steps:
        - env: ${{ fromJSON('{"":"e","QK":"k"}') }}
          run: echo "DIFF::emptykey=[${QK-UNSET}]"
  ```
- Likely cause: `internal/runner/env.go` `evalEnvExpr`: no check for `k == ""` in the member loop.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| qy-min-stratplan | strategy plan error stops the run (exit 2) | same |
| qy-min-envkeydup | `samedup`/`casedup`/`jobdup` green, GitHub fails | same |
| qy-min-envemptykey | MATCH (both red; lci only by CreateProcess) | `emptykey` green, GitHub fails |
| qy-min-needsunknown | unknown `needs` stops the run (comment #49) | same |
| qy-strat | strategy plan errors stop the run | same |
| qy-strat2 | MATCH | MATCH |
| qy-mxnull | `rtincl` include `[{}]` stops the run | same |
| qy-mxnull2 | MATCH except matrix caller of a matrix callee (ADR 0086) | same |
| qy-envx | fixture errors (`envx-w`, no checkout), redone in qy-envx2; value cases MATCH | same |
| qy-envx2 | MATCH except `jobemptykey` step list | `emptykey`, `jobemptykey` green |
| qy-envcall | MATCH (only reusable-call job naming) | MATCH |
| qy-envkey | duplicate evaluated keys run | same |
| qy-envkey2 | `with:` key expression not evaluated (comment #105) | same |
| qy-ghnull | actor/ids/token (environment), `action_path` "" vs null (comment #207) | same |
| qy-ghnull2 | MATCH except actor/ids/token | same |
| qy-jobout | MATCH | `github.action*` after checkout post (comment #414) |
| qy-inputs | MATCH except toJSON(inputs) key order (ADR 0117) | same |
| qy-trim | `needs-us.yml` error stops the run (comment #49) | same |
| qy-evnel | GitHub leg cancelled by fail-fast; no compare | U+0085 raw in event file (comment #626) |

## Comment candidates

- **#49** (checked on main 138b83f2): a `needs:` that names a job that is not in the file still stops the whole run.
  693febe5 made `lci run` run the valid workflows beside an invalid file (an invalid job id now goes to
  `result.invalid_workflows`, and the other files run). But the unknown `needs` check is in the planner
  (`internal/planner/dag.go:31`, also in e363bbc7), after the per-file split, and gives exit 2
  `config.workflow_invalid` `.github/workflows/bad.yml:9: job b needs "nope", which is not a job of this workflow`;
  no job of any file runs. GitHub fails only that file (run https://github.com/sankalphs/lci-difftest/actions/runs/49484836764,
  no jobs) and runs the other workflow (https://github.com/sankalphs/lci-difftest/actions/runs/49484839025, `ok`
  success). The same for `needs: "a\x1f"` (a control character; fixture qy-trim, GitHub runs 8 jobs of the valid files).
  5b2d0a9 also stops the run (before 693febe5 every invalid file did). Minimal fixture `qy-min-needsunknown`:
  `ok.yml` (one job) and `bad.yml` with jobs `a` and `b: {needs: nope, ...}`. Repro: `lci run --json --parallel 1`.
- **#105** (checked on main 138b83f2): a `with:` key expression is still not evaluated. A step
  `uses: ./.github/actions/say` with `with: {"${{ format('m{0}','sg') }}": from-expr-key}` gives GitHub
  `say=[from-expr-key]` on both OSes (run https://github.com/sankalphs/lci-difftest/actions/runs/49483431558, fixture
  qy-envkey2, job `withkey`); lci gives `say=[none]` (input `msg` not set). 3ee6bd15 evaluates `env:` keys only. Same on
  5b2d0a9.
- **#414** (checked on main 138b83f2): low. Job outputs that read `github.action`, `github.action_repository` and
  `github.action_ref` in a job with an `actions/checkout@v4` step. GitHub gives the values of the checkout post step,
  which runs last: `[__actions_checkout][actions/checkout][v4]` for a job whose last main step is a `run` step, and
  `[__actions_checkout][actions/checkout][false]` for a job whose last step is a local node action with a `post:`. lci
  gives `[__run][][]` and `[__self][][false]`, because the checkout shim has no post step. Run
  https://github.com/sankalphs/lci-difftest/actions/runs/49482784592 (fixture qy-jobout, jobs `runlast`/`localpost`;
  the `uselast` case matches).
- **#207** (checked on main 138b83f2): low. `toJSON(github.action_path)` in a `run` step gives `null` on GitHub and
  `""` in lci (run https://github.com/sankalphs/lci-difftest/actions/runs/49481825804, fixture qy-ghnull). The context
  field `ActionPath` is a plain `string` in both 138b83f2 and 5b2d0a9.
- **#626** (checked on main 138b83f2): very low. The event file bytes still differ for U+0085 (NEL). In a commit
  message `qy nel<U+0085>a ...`, GitHub writes `\u0085` in `$GITHUB_EVENT_PATH`; lci writes the raw character (Go's
  encoder escapes only U+2028/U+2029). All other checked characters match: U+2028/U+2029 (` `), `\b`, `\f`,
  `\u001f`, DEL raw, NBSP raw, BOM raw, `&<>` raw. The parsed value is the same. Run
  https://github.com/sankalphs/lci-difftest/actions/runs/49485025859 (fixture qy-evnel, Linux leg). 5b2d0a9 also
  wrote it raw (`json.MarshalIndent`).

## Notes

- Commits examined in depth (diff, issue, neighbour cases on GitHub and lci):
  - 4dcbbe19 (#230, `env:` as one expression): value types, precedence, contexts, non-object results, member arrays,
    `Q=A` names, case duplicates, composite and action.yml forms, workflow level, callee. Empty member name differs.
  - 3ee6bd15 (#105, env key expressions): same-name and other-case duplicates (step, job), spaced key, inner composite
    key, action env key, `with:` key.
  - 4eef9376 (#573, whole strategy expression): null, `{}`, string fields, `Matrix` key, field forms, run-time forms.
  - 156c58bc and 06a738fa (matrix null / exclude-all): exclude-all at load and at run time, `include: [{}]` from an
    expression, matrix and plain reusable callers.
  - d0a27ac4 (missing property is null): toJSON of unknown/empty fields of github, job, runner, strategy, steps in run
    and composite steps.
  - b9796017 (#414, job outputs github.action): last step `run`, `uses`, local node action with post, checkout post.
  - 2db686df, d1a82eb3, d6380204 (action input names, case, `__self`): composite and node inputs with case variants,
    defaults, INPUT_ variables.
  - 094e56a5 (id/needs trimming): NEL, NBSP, U+3000, U+001F, U+001C, VT, ZWSP in ids and `needs`.
  - 25403d7d (#626, event file bytes): NEL, LS, PS, control characters, `&<>`, NBSP, BOM.
  - 693febe5 (#49, invalid file beside valid files): invalid id against unknown `needs`.
- Diffs read with no new neighbour case, or the neighbour already in another child's findings: 20c8659a, 8dd62fb7,
  a630d741 (hex-float numbers), eaec43f9, f1036054, 068d8cd7 (blank dispatch inputs), 6bf9ed42, 02031af5 (mask
  trimming), 54106c2c, 6a2ef45f, e63bca7a, 9fbbe224 (UTF-16 lengths), ea5945cc, 2de17b87.
- No finding is "(main only)": 5b2d0a9 gives the same result for each (it did not evaluate the forms at all, or also
  stopped the run).
- Classification choice: the strategy plan error is a finding (new form added by 4eef9376, no issue covers it; the
  neighbours are closed #298, closed #49 and open #692). The unknown `needs` whole-run stop is the same class, but it
  is a comment on #49, because 693febe5 claims to fix exactly that case (an invalid file beside valid files). Either
  can be moved to the other section.
- Duplicate search (fresh `gh issue list --state all` and other findings files): "not a job of this workflow",
  `u0085`, "already defined", empty `env:` member name. No issue or other finding covers the three findings or the
  #49 and #626 comments (#93 is NEL in `toJSON`, not in the event file).
- e363bbc7: the 13 commits after 138b83f2 do not touch `internal/runner/env.go`, `internal/planner/plan.go` or the
  event file writer.
- qy-evnel ran with the test-commit tool (`findings/qy_tool.py run qy-evnel`), which publishes a commit with a set
  message. Its GitHub Windows leg was cancelled by fail-fast (the planted failure on Linux ended first), so only the
  Linux leg compares.

## Checked and matching

- `env:` as one expression: formatting of each type (`A[] B[true] C[1.5] D[1E+21] E[0.1] F[0] G[] H[x y]`),
  precedence with a step `env:` mapping and `GITHUB_ENV`, `env`/`steps`/`matrix` reads, null/""/string/number/array
  results fail, array/object members fail, a `Q=A` name runs, other-case keys `[upper][UNSET][upper]`, composite step
  and action.yml `env:` expressions, workflow-level `env:` expression `[wf-push][7][wf-push]`, a callee workflow `env:`
  expression with `inputs`, caller env does not reach the callee.
- Strategy expression valid forms: no matrix (matrix null, job-total 1, max-parallel 1), include, run-time `needs`
  forms; run-time value errors fail only that job.
- Matrix exclude-all at load and at run time, plain reusable caller.
- Composite contexts (github, job, runner, strategy, steps) except actor, ids and token.
- Env key: spaced key `" QS "` kept, inner composite key expression, action env key expression.
- Action inputs: values and INPUT_ variables for each case variant.
- id/needs whitespace: lci refuses and accepts the same files as GitHub (refused: U+001F, U+001C, ZWSP ids, U+001F
  needs; accepted: NEL, NBSP, U+3000, VT ids, NBSP and NEL needs).
- Event file: U+2028/U+2029, control characters, `&<>`, NBSP, BOM.

## Ruled out

- A matrix caller of a callee that has its own matrix: `unsupported:reusable-workflow` (ADR 0086; same in 5b2d0a9).
- `toJSON(inputs)` and `toJSON(matrix)` key order (ADR 0117).
- `github.actor`, `actor_id`, `repository_id`, `repository_owner_id`, `triggering_actor` empty and `github.token`
  empty (no actor information locally; #272).
- Reusable caller jobs shown as `only in lci` by the harness (GitHub names them `call / inner`; same results).
- First runs with fixture errors (local actions without checkout, `env.X` in a job `env:`, fail-fast cancels,
  multi-line toJSON in `echo`): fixed in the later fixtures; not lci differences.
