# WO: context availability and env precedence (lci 5b2d0a9)

Status: done (1 finding, 1 comment candidate).

Baseline (not redone): `m-avail` (64 availability cases), `xh-load1`/`xh-fuzz*` (env precedence, names,
values, load), `yz-*` (contexts per key), `d-yamlenv` (YAML scalar env values).
GitHub's open-source schema (actions/languageservices `workflow-v1.0.json`, main, 2026-12-08) has the same
`context` lists as `internal/act/schema/workflow_schema.json` for every definition, so WO tests the gaps around it:
expression keys, called-workflow files, credentials, `cancel-timeout-minutes`, status-function arguments and
run-time evaluation of job keys.

## 1. Job `if:` status functions with job-name arguments (`success('build')`, `failure('test')`) ignore the arguments; GitHub checks only the named jobs

- OS: both. lci 0.0.0-dev+5b2d0a9.
- Severity: medium. Both directions happen. A job gated on `success('build')` is skipped in lci when an unrelated
  needed job failed; on GitHub it runs (lost deploy/report). A cleanup job gated on `failure('deploy')` runs in lci
  when another needed job failed and `deploy` passed; on GitHub it is skipped (wrong red/green, wrong side effects).
- Minimal fixture `wo-min-statargs` (first seen in `wo-rt` `stat.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/48001787082):
  ```yaml
  name: statargs
  on: push
  jobs:
    p:                     # passes
      runs-on: ubuntu-latest
      steps: [{run: echo ok}]
    f:                     # planted failing test
      runs-on: ubuntu-latest
      steps: [{run: exit 3}]
    mid:
      needs: [p, f]
      if: always()
      runs-on: ubuntu-latest
      steps: [{run: echo mid}]
    succ_p:
      needs: [p, f]
      if: success('p')
      runs-on: ubuntu-latest
      steps: [{run: echo ran}]
    fail_p:
      needs: [p, f]
      if: failure('p')
      runs-on: ubuntu-latest
      steps: [{run: echo ran}]
    succ_anc:              # p is an ancestor, not a direct need
      needs: [mid]
      if: success('p')
      runs-on: ubuntu-latest
      steps: [{run: echo ran}]
  ```
  (The fixture has a matrix `os: [ubuntu-latest, windows-latest]`, `fail-fast: false` on every job and a `report`
  job that prints each `needs.<job>.result`.)
- Steps: `python harness/difftest.py all wo-min-statargs`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/48002186089): the named jobs decide.
  The name is matched without case (`success('P')`), and it can be an ancestor that is not a direct need.
  An unknown name does not match: `failure('nosuchjob')` is skipped (`wo-rt`).
- Actual (lci, Windows and WSL): the arguments are ignored; every call checks all transitive needs.

  | job `if:` (needs) | GitHub | lci |
  |---|---|---|
  | `success('p')` (`[p, f]`) | runs | skipped |
  | `success('P')` (`[p, f]`) | runs | skipped |
  | `failure('p')` (`[p, f]`) | skipped | runs |
  | `success('p')` (`[mid]`, ancestor) | runs | skipped |
  | `failure('f')` (`[p, f]`), `failure('f')` (`[mid]`), `failure()` (`[mid]`) | runs | runs |
  | `success('f')`, `success('nosuch')` (`[p, f]`) | skipped | skipped |

  Also in `wo-rt` (https://github.com/sankalphs/lci-difftest/actions/runs/48001787082): `failure(needs.p)` (an object
  argument) and `failure('nosuchjob')` are skipped on GitHub and run in lci; `success('p', 'p')` runs on both.
- Load: GitHub accepts any number of arguments in job `if:` (`success('a','b','c')` loads, `wo-load`), and refuses
  arguments in a step `if:` (`success(1)`) and `always('x')`; lci matches at load (schema `success(0,MAX)`).
- Likely cause: `internal/act/exprparser/interpreter.go:679-694` calls `jobSuccess()`/`jobFailure()` with no
  arguments; `functions.go:237-266` check every job of `getNeedsTransitive`. The run-time decision is
  `internal/runner/runner.go:566` (`planner.JobIf`); the `skip:needs-failed` reason only labels the skip (`:589`).
- Duplicates: searched "failure( argument", "success( argument", "status function arguments", "failure('job')",
  "status function job name", "success() parameters" on sankalphs/lci and Sathvikar01/lci: no match. #245 (status
  functions stop at a call), #392 (run-time if error), #393 (`!success()` at plan time) are other causes
  (bodies read). Also searched "status function arguments job if", "jobSuccess", "named job success failure": no
  match. No ADR in `docs/decisions` documents status-function arguments.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| `wo-load` (72 one-case files + 13 callees; lci side: `lci plan` per file, `findings/wo_files.py local`) | 72/72 load match (2 rechecked in `wo-load2`); `withkey.yml` run differs (comment #105) | not run (load is OS independent) | 78 runs on fx/wo-load, `out/wo-load/files-gh.json` |
| `wo-load2` (`jobenvkey`, `stepcwdcancelled`, control `runnamegithub`) | refused, refused, ran: match | not run | fx/wo-load2 |
| `wo-rt` | `stat.yml` finding 1; `f` cancelled by fail-fast on GitHub (timing); `needsrt.yml` MATCH | `stat.yml` finding 1; `needsrt.yml` MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48001787082 (stat), https://github.com/sankalphs/lci-difftest/actions/runs/48001786996 (needsrt) |
| `wo-env` (typed YAML env values in expressions, `if: env.X` gate, step `continue-on-error`/`timeout-minutes` from env strings) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48002685860 |
| `wo-min-statargs` | finding 1 (`succ_p`, `succ_upper`, `succ_anc`, `fail_p`) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48002186089 |

## Comment candidates

- **#105** (expression keys taken literally): a `with:` key whose expression gives `''` fails the job on GitHub;
  lci passes it as a literal key (false green).
  - Workflow (`wo-load` `withkey.yml`; `WO_K` is not a secret of the repo):
    ```yaml
    name: withkey
    on: push
    jobs:
      j:
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v4
            with:
              ${{ secrets.WO_K }}: v
    ```
  - GitHub https://github.com/sankalphs/lci-difftest/actions/runs/48001860908: the job fails at start:
    `##[error]The template is not valid. .github/workflows/withkey.yml (Line: 9, Col: 11): Unexpected value ''`.
  - lci (Windows, `python findings/wo_files.py run wo-load withkey.yml`, `--os-policy all`): job `j` success.
  - Related: #247 (a literal `""` key; GitHub refuses at load). Here the key is empty only after evaluation, so
    GitHub fails the job at run time instead.

## Notes

- First `wo-load` push: GitHub made no run for `jobenvkey.yml` and `stepcwdcancelled.yml` (78 runs: 70 case files and
  8 invalid callees). A second push of the two files with a control file (`wo-load2`) gave a refused run for each.
  GitHub behavior with many invalid files in one push, not lci.

- GitHub creates a failed run for each invalid callee file (`on: workflow_call` only) on push (8 runs for the 8
  invalid `called-*.yml` in `wo-load`). lci refuses the whole run for any invalid file (#49), so no new diff.

## Checked and matching

- Load (`wo-load`, GitHub refuses or runs the same file as `lci plan`):
  - Refused on both: forbidden context in a workflow env key (`${{ runner.os }}_K`), matrix key (`env`), job
    outputs key (any expression), callee job `if: env.X`, callee `workflow_call.outputs.value` with `needs`/`steps`,
    callee input `default` with `env`/`secrets`, callee `run-name: env`, callee workflow env `runner`, callee step
    `if: secrets`; call job `with:` `env`/`secrets`/`steps`, call `secrets:` `env`/`runner`, call `if`/`name`/
    `concurrency`/`strategy.max-parallel` with `env`; container `options` `secrets`, credentials `steps`, services
    image/ports `env`; environment url `secrets`, name `runner`/`env`; `cancel-timeout-minutes` `env`/`steps`/
    `hashFiles`; job `defaults.run` `secrets`/`runner`/`steps`; `jobs` in job `if`; `ENV.X` (upper case),
    `toJSON(env)`, `github[env.X]`, block-scalar `if:` with `steps`; second expression in a job name (`runner`);
    `runs-on.labels` `steps`; matrix `include` value `env`; `fail-fast` `matrix`; `always('x')`, `success(1)` in a
    step `if`, `always()` in step `continue-on-error`, `success()` in step `timeout-minutes`, `failure()` in `with:`,
    `always()` in job outputs, `hashFiles` in job `continue-on-error`; workflow `concurrency` with `secrets`;
    `run-name` with `needs`.
  - Accepted on both: callee input default `github.ref`, callee output `jobs.j.result`, container `env` with
    `steps`/`runner`/`job`, container credentials with `env`/`matrix`/`needs` (docs list matrix/needs, the
    languageservices schema does not: GitHub accepts), services credentials `matrix`, services ports `matrix`,
    environment url `steps`, `cancel-timeout-minutes` `matrix`, job `if: success('a','b','c')`, call `with:`
    `matrix`, call `secrets:` `secrets`, step env with `steps`/`job`/`runner`/`secrets`, workflow env `secrets`,
    `run-name` `github`, step `with:` key with `secrets` (load only; at run time GitHub fails the job, see the #105 comment).
- Run time (`wo-rt` `needsrt.yml`, both OS): job `name`, `continue-on-error`, `timeout-minutes`,
  `strategy.fail-fast`/`max-parallel`/`matrix`, `runs-on`, `defaults.run.working-directory`/`shell` and `env` from
  `needs.<job>.outputs` made at run time; step `continue-on-error` from `hashFiles`, `steps.*.outcome`+`job.status`,
  `runner.os`+`env`; step `timeout-minutes` from `fromJSON(env.X)`; step `name` with `steps`/`job`.

- Env values (`wo-env`, both OS, process env and `${{ env.X }}`): workflow/job/step env `1.0`, `1e3`, `0x10`,
  `0o17`, `+1`, `.5`, `2.50`, `3.0` give `1`, `1000`, `16`, `15`, `1`, `0.5`, `2.5`, `3`; `1_000`, `yes`, `on`, `no`,
  `true` stay text; `~` is `''`. Compares (`env.F10 == 1` true, `== '1'` true, `env.U1K == 1000` false,
  `env.YES == true` false, `env.NUL == 0`/`null`/`''` true), `fromJSON(env.X)`, `toJSON(env.F10)`. Planted gate
  `DEPLOY: false` with `if: env.DEPLOY` runs on both (non-empty string). Step `continue-on-error: ${{ env.COE }}`
  with `COE: true` or `'yes'` (a string) does not continue on either side (`failure/failure`); step
  `timeout-minutes` from env `2` and `1.5` runs on both.
- Not redone (covered): env precedence workflow < job < GITHUB_ENV of earlier steps < step `env:` (XH 15 combos), same-level and
  self-reference (XH `SREF`), case-only names (YZ, XH), non-scalar env values and `env:` forms at load (xh-load1).

## Ruled out

- `wo-rt` `stat.yml/f (windows-latest)` cancelled on GitHub, failure in lci: fail-fast cancelled the slower leg
  after the ubuntu leg failed (timing; `wo-min-statargs` sets `fail-fast: false`).
