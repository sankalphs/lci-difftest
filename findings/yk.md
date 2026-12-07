# YK: platform limits and sizes

lci 0.0.0-dev+5b2d0a9 (Windows and WSL). Prefix `yk`. GitHub load errors read with `python findings/yk_err.py <run id>`.
One-file-per-case fixtures run with `findings/xk_tool.py` (`local <fx> windows all`, `wsl <fx> all`).

## 1. A job with 1000 or more `run:` steps without `id` runs; GitHub refuses the file ("Unable to create a unique name")

- OS: both (load time). Severity: low (false green).
- GitHub gives each step without `id` a default name `__run`, `__run_2`, ... and stops at 999 names.
  A job with 999 such steps runs. A job with 1000 refuses the whole file. Steps with explicit ids have no such
  limit: 1501 steps with ids run (`ids1500`).
- Minimal workflow (`yk-min-steps`, `s1000.yml`):

  ```yaml
  on: push
  jobs:
    many:
      runs-on: ubuntu-latest
      steps:
        - run: echo s1        # ... 1000 run: steps without id
        - run: echo s1000
        - id: last
          run: echo "DIFF::steps=done"
    side:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::side=ran"
  ```

- Expected (GitHub): failure, no jobs: `Invalid workflow file: .github/workflows/s1000.yml#L1 Unable to create a unique name`.
  `s1000` https://github.com/sankalphs/lci-difftest/actions/runs/47829878096, `s1001`
  https://github.com/sankalphs/lci-difftest/actions/runs/47829880784, first seen with `yk-big/steps1001.yml`
  https://github.com/sankalphs/lci-difftest/actions/runs/47829483586. Under the limit: `s999` (999 steps without id)
  https://github.com/sankalphs/lci-difftest/actions/runs/47829883982 success; `ids1500` (1501 steps with ids)
  https://github.com/sankalphs/lci-difftest/actions/runs/47829883899 success.
- Actual (lci, Windows and WSL): `s1000` and `s1001` exit 0, `ok: true`; `many`, `side`, `after` succeed (`steps=done`).
  Minimal `yk-min-steps`: GitHub https://github.com/sankalphs/lci-difftest/actions/runs/47831806180 refused (no jobs);
  lci WSL runs `many` and `side` (success). (Windows host skips the ubuntu-only jobs under os-policy strict.)
  Steps: `python harness/difftest.py all yk-min-steps`.
- Steps: `python findings/xk_tool.py local yk-steps windows all "s100*"`, `python findings/xk_tool.py wsl yk-steps all "s100*"`.
- Likely cause: lci names default steps at run time without a bound (`internal/runner/leg.go:354` `__run_N`); the loader
  (`internal/workflow/load.go`) has no check. Likely GitHub's id builder tries suffixes up to 999 at load (inferred from the 999/1000 bound). Not tested: whether
  `uses:` steps without `id` count toward the same bound.
- Duplicate check: "unique name", "1000 steps" on sankalphs/lci and Sathvikar01/lci: no match.

## 2. GitHub refuses a workflow file with more than about 50,000 YAML nodes ("Maximum YAML nodes exceeded"); lci accepts up to 1,000,000

- OS: both (load time). Severity: medium (false green; it also covers small files with aliases).
- GitHub counts nodes after alias expansion. The bound, in lci's own count (`expandedSize`: document node + every node):
  49,988 nodes run, 49,989 nodes are refused (GitHub probably counts a few more nodes than lci, against a limit of 50,000).
  The same limit holds without aliases (a flow sequence of 150,000 scalars is refused; 40,000 runs).
- lci refuses only over 1,000,000 nodes (`maxParseEvents`, "Maximum events exceeded while evaluating the template").
  Between the two limits lci runs the file and GitHub refuses it.
- Minimal workflow (`yk-min-nodes`, `e49989.yml`, 100 KB): a job under `if: false` whose matrix `include` holds a flow
  sequence of 49,950 scalars `[a,a,...]` (49,989 nodes in all), plus a job `side`. A second file `small.yml` has one job.

  ```yaml
  on: push
  jobs:
    big:
      if: false
      runs-on: ubuntu-latest
      strategy:
        matrix:
          include:
            - k: 1
              big: [a,a,a, ... 49950 items]
      steps:
        - run: echo x
    side:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::side=ran"
  ```

  With aliases the file is 617 bytes (`yk-load/a450k.yml`: `l0: &L0 [a x10]`, `l1: &L1 [*L0 x10]`, ... `big: [*L4, *L4, *L4]`).
- Expected (GitHub): failure, no jobs: `Invalid workflow file: .github/workflows/<file>#L1 Maximum YAML nodes exceeded`.
  Boundary (`yk-nodes5`): `e49988` https://github.com/sankalphs/lci-difftest/actions/runs/47830635932 success,
  `e49989` https://github.com/sankalphs/lci-difftest/actions/runs/47830632864 failure.
  Aliases: `a450k` https://github.com/sankalphs/lci-difftest/actions/runs/47829498465 and `n50000`
  https://github.com/sankalphs/lci-difftest/actions/runs/47829836468 refused; `n45000`
  https://github.com/sankalphs/lci-difftest/actions/runs/47829969446 runs. No alias: `f150000`
  https://github.com/sankalphs/lci-difftest/actions/runs/47829839340 refused. All sweep runs: `findings/out_yk_sweeps.log`.
- Actual (lci, Windows and WSL): `e50000`, `e50001`, `a450k`, `a900k` exit 0, `side` succeeds.
  Minimal `yk-min-nodes`: GitHub runs only `small.yml` (https://github.com/sankalphs/lci-difftest/actions/runs/47831827022);
  `e49989.yml` is refused (https://github.com/sankalphs/lci-difftest/actions/runs/47831823650). lci (WSL) also runs
  `e49989.yml/side` (success), Windows plans `e49989.yml/big`. Steps: `python harness/difftest.py all yk-min-nodes`. `a1010k` and `a2400k`:
  exit 2 `config.workflow_invalid` "Maximum events exceeded while evaluating the template".
- Likely cause: `internal/workflow/load.go:231` `maxParseEvents = 1_000_000` is the only bound; GitHub has a second,
  lower bound on YAML nodes (about 50,000). The comment at load.go:228 names only ParseOptions.MaxParseEvents.
  Related: Sathvikar01/lci#483 (closed; nested aliases slow to reject) added `maxParseEvents`. The message was read for
  both an alias file and a no-alias file (`e49989`).
- Duplicate check: "YAML nodes", "Maximum YAML", "MaxParseEvents", "nodes exceeded": no match. Same family as #134
  (GitHub size limits not enforced); it can go there as a comment.

## 3. Local composite actions nested more than 10 deep fail in lci; GitHub runs them (80 levels tested)

- OS: both (run time). Severity: medium (false red).
- Fixture `yk-cdepth`: actions `c1` ... `c81`; `cK` is a composite whose only step is `uses: ./.github/actions/c(K+1)`, the
  last one runs `echo`. Job `dN` calls the action that starts a chain of N composites.
- Expected (GitHub): every depth passes: 8..12 (`yk-run/cdepth.yml`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/47829517643, ubuntu and windows) and 15, 20, 30, 50, 80
  (`yk-cdepth`, run https://github.com/sankalphs/lci-difftest/actions/runs/47831332127).
- Minimal workflow (`yk-min-cdepth`): actions `c1`..`c11` as above; job `d10` uses `./.github/actions/c3` (10 levels),
  job `d11` uses `./.github/actions/c2` (11 levels), both on `[ubuntu-latest, windows-latest]`, no continue-on-error.

  ```yaml
  # .github/actions/c2/action.yml (c3..c10 the same, each calls the next; c11 runs echo)
  runs:
    using: composite
    steps:
      - uses: ./.github/actions/c3
  # workflow
  on: push
  jobs:
    d11:
      runs-on: ${{ matrix.os }}   # matrix os: [ubuntu-latest, windows-latest]
      steps:
        - uses: actions/checkout@v4
        - id: c
          uses: ./.github/actions/c2
  ```

- Expected (GitHub, `yk-min-cdepth`, https://github.com/sankalphs/lci-difftest/actions/runs/47831835904): `d10` and `d11`
  succeed on both OSes; the leaf prints `DIFF::leaf=ran`.
- Actual (lci, Windows and WSL): `d10` passes; `d11` fails at step `Run ./.github/actions/c2` (lci exit 1), marker
  `d11_<os>=failure`, no `leaf`. The error text is from source (action.go:162, "composite actions are nested more than 10 deep"); the harness record
  keeps no step error.
  `yk-cdepth` on Windows: `d15`, `d20`, `d30`, `d50`, `d80` all `failure`. `yk-run2/cdepth.yml`: d8-d10 match, d11 and
  d12 differ on both OSes.
- Steps: `python harness/difftest.py all yk-min-cdepth`.
- Likely cause: `internal/runner/action.go:23` `maxActionDepth = 10` and the check at action.go:161. GitHub showed no
  bound for local (`./`) composite actions up to 80 levels. (A bound for repository actions, if any, was not tested:
  remote actions are skipped by default in lci.)
- Duplicate check: "composite nested", "nested composite depth", "nested more than": no match (#136 is the reusable
  workflow depth, a different limit).

## 4. A step `timeout-minutes` over 71582 (2^32-2 ms) runs in lci; GitHub fails the job and the step does not run

- OS: both (run time). Severity: low (false green).
- GitHub's runner arms a step timer with the step timeout in milliseconds. Over 4,294,967,294 ms (71582.79 minutes) it
  throws, and the job fails at setup: `##[error]Specified argument was out of the range of valid values. (Parameter 'delay')`.
  The step does not run (in all tested jobs the bad step was the first step; steps before it were not tested).
  A job-level `timeout-minutes: 71583` is fine.
- Minimal workflow (`yk-min-timeout`, both OSes):

  ```yaml
  on: push
  jobs:
    s71583:
      runs-on: ${{ matrix.os }}   # matrix os: [ubuntu-latest, windows-latest]
      steps:
        - id: a
          timeout-minutes: 71583
          shell: bash
          run: echo "DIFF::s71583_${{ runner.os }}=ran"
    # also: j71582 / j71583 (job timeout-minutes), s71582 (step); job after prints needs.*.result
  ```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47831814159): `s71583` fails on both OSes with
  the error above; no step runs. `j71582`, `j71583`, `s71582` succeed; `after` prints `results=success,success,success,failure`.
  The first case was `yk-run2/timeout.yml` (step 100000 and 10000000 minutes; run
  https://github.com/sankalphs/lci-difftest/actions/runs/47831798320 and earlier https://github.com/sankalphs/lci-difftest/actions/runs/47829517812).
- Actual (lci, Windows and WSL): `s71583` succeeds; `results=success,success,success,success`.
- Steps: `python harness/difftest.py all yk-min-timeout`.
- Likely cause: `internal/runner/control.go:124` `withTimeout`: a timeout too large for `time.Duration` is "no limit"
  (Sathvikar01/lci#462 fix), and there is no check against the runner's 2^32-2 ms bound for steps.
- Duplicate check: "timeout-minutes large", "Parameter delay", "timeout delay": Sathvikar01/lci#462 (huge timeout
  overflowed time.Duration; fixed as "no limit") is related, not the same; #83, #102 are other timeout cases.

## Comment candidates

- #99 (runner-made annotations / summary limit): no new evidence. Note: a step summary of exactly 1,048,576 bytes made the
  GitHub job hang until cancelled, twice (`yk-run` run https://github.com/sankalphs/lci-difftest/actions/runs/47829517383,
  force-cancelled after 40 min; `yk-run2/summary.yml` run https://github.com/sankalphs/lci-difftest/actions/runs/47831798102,
  cancelled by its 10 min job timeout). lci passes the step. This looks like a GitHub fault, not an lci bug.
- #134 (GitHub size limits): finding 2 (YAML node count) can be merged there.

## Checked and matching

| case | fixture / file | result |
|---|---|---|
| matrix 7x7x6 = 294 cut to 6 legs by 12 `exclude` entries | yk-load/mxex.yml | both run 6 legs: GitHub counts legs after exclude, as lci (`planner/matrix.go` product) |
| 513 jobs in one run (2 x 256-leg matrices + fan-in) | yk-big/jobs513.yml | GitHub success, 513 jobs (https://github.com/sankalphs/lci-difftest/actions/runs/47829486523); lci plans it (Windows strict, skipped) |
| 301 plain jobs, one job with 300 `needs` | yk-big/fan300.yml | GitHub success, 301 jobs (https://github.com/sankalphs/lci-difftest/actions/runs/47829486617); lci plans it |
| 1501 steps with ids in one job | yk-steps/ids1500.yml | GitHub success (no steps-per-job limit seen) |
| job id 99 chars, step id 99 chars | yk-load/ids99.yml | both run |
| step + job output name of 1000 chars | yk-load/outname.yml | both pass the value |
| matrix key of 1000 chars | yk-load/mxkey.yml | both run |
| env var name of 2000 chars (YAML implicit key over 1024 chars) | yk-load/envname.yml | both refuse the file (YAML syntax error, line 13) |
| 40 KB scripts (over the 32767-char Windows command line) in bash, pwsh, python, sh, cmd, powershell; 40,000-char single line in bash and pwsh | yk-run2/scripts.yml | MATCH both OSes |
| cmd line of 8000 / 8300 chars | yk-run2/scripts.yml | MATCH: 8000 prints `cmdline8000=ok`; 8300: step success, the next line does not print, on both |
| 2000 workflow `env` keys (~90 KB) | yk-run2/envcount.yml | MATCH: `bash_count`, `pwsh_count`, `py_count` = 2000 on GitHub and lci, both OSes |
| dynamic matrix value of 120,000 chars via `fromJSON(needs.a.outputs.m)`, read as an env var (over 32,767 chars on Windows) | yk-run2/mxbig.yml | MATCH `mxval_len=120000 A Z` (Linux harness; Windows via `xk_tool local yk-run2 windows all "mxbig*"`, both legs) |
| local composite depth 8, 9, 10 | yk-run2/cdepth.yml, yk-min-cdepth | MATCH |
| job `timeout-minutes` 71582 and 71583, step 71582 | yk-min-timeout | MATCH |
| alias expansion over 1,000,000 nodes | yk-load/a1010k, a2400k | both refuse (GitHub: nodes, lci: events) |

Already covered by V (not rerun): 256/257 matrix legs (#135), 50/51 called workflows (the "20" limit is old), reusable
depth (#136), job id 100 refused, cache key 512/513, GITHUB_ENV value sizes, job outputs over 1 MiB (#137), workflow file
over 500 KB and expression length/depth (#134), log lines (Sathvikar01 #468/#560). XP: 25/26 dispatch inputs. #203:
annotation caps.

## Ruled out / not tested

- The 1 MiB step-summary hang on GitHub (see comment candidates): GitHub side.
- `yk-run`: my own YAML error in `envcount.yml` (`: ` in a plain scalar) stopped the lci run (#49); GitHub refused only
  that file. Rerun as `yk-run2`.
- `mxbig` Windows rows: the producer job is ubuntu-only and skipped on the Windows host (os-policy strict), job-name noise.
- Not tested: 500/501 artifacts per job (costly on GitHub; lci has `maxJobArtifacts = 500` from upload-artifact docs),
  repository (remote) composite depth, dispatch input values over 65,535 chars, 50 MB outputs per run, number of workflow
  files per push, restore-keys count (lci `maxCacheKeys = 10` follows actions/cache code), env var names under 1024 chars
  but long (only 2000 was tested, which YAML refuses), step summary sizes 1048577 / 600k multibyte / 2 MB (the GitHub job
  hung before these steps), `uses:` steps without id toward the 999-name bound. ADRs: `docs/DECISIONS.md` has no decision
  on composite depth, YAML node count or timeout bounds (ADR 0035/0086 cover timeouts in general).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| yk-run (GitHub only; lci stopped by my YAML error) | - | - |
| yk-run2 | findings 3, 4; summary hang (GitHub) | findings 3, 4; summary hang (GitHub) |
| yk-load (xk_tool) | MATCH except a450k/a900k (finding 2) | same |
| yk-big (GitHub first) | steps1001: finding 1; jobs513, fan300 plan OK | - |
| yk-steps (xk_tool) | s1000/s1001: finding 1 | s1000/s1001: finding 1 |
| yk-nodes, yk-nodes2..5 (GitHub sweeps) | e50000/e50001 run in lci (finding 2) | same |
| yk-cdepth (xk_tool) | finding 3 | - |
| yk-min-steps | ubuntu-only, skipped (MATCH) | finding 1 |
| yk-min-nodes | finding 2 (`big` row only) | finding 2 |
| yk-min-cdepth | finding 3 | finding 3 |
| yk-min-timeout | finding 4 | finding 4 |

Logs: `findings/out_yk_1.log` (harness), `findings/out_yk_sweeps.log` (GitHub sweep run ids), `out/<fixture>/`.
Generators: `findings/yk_gen_*.py` (fixtures, sweeps, minimal fixtures); `findings/yk_err.py` reads GitHub load errors.
Cleanup: run 47829517383 (summary hang) is cancelled. No other GitHub runs left in progress. No environments created.
