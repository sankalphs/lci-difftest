# YO findings: runs-on, containers/services, environments, vars, permissions

lci 0.0.0-dev+5b2d0a9 (Windows and WSL). Logs: findings/out_yo_1.log (first run), out_yo_2.log (yo-min-vars).
Cleanup done 2026-12-07: repo variables YO_FLAG/YO_IMG/YO_NAME/YO_SHARED/YO_SVC and environment `yo-env` deleted;
the queued label runs 47844473739 and 47844485273 cancelled; no queued or running runs remain. The repo now has no YO_FLAG, so a rerun of yo-vars / yo-min-vars needs
`gh variable set YO_FLAG -b true` (and YO_NAME, YO_SHARED, environment yo-env with YO_EV=env-only) first.

## 1. vars.X with no local value reads as "" with no report: a job or step gated on a repository variable is skipped and lci posts green

- OS: both, default `--os-policy host` (also strict/all).
- Minimal workflow (`fixtures/yo-min-vars`, branch `fx/yo-min-vars`; repo variable `YO_FLAG=true` on sankalphs/lci-difftest):

```yaml
name: w
on: push
jobs:
  pass:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::pass=ok"
  gated:                      # planted: runs and fails on GitHub
    if: vars.YO_FLAG == 'true'
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::gated=ran"
      - run: exit 3
  stepgate:                   # planted: the step runs only when the variable is set
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::stepgate=[${{ vars.YO_FLAG }}]"
      - if: vars.YO_FLAG == 'true'
        run: exit 4
```

- Steps: `gh variable set YO_FLAG -b true -R <repo>`; `python harness/difftest.py all yo-min-vars`. Guard probe: copy the fixture
  into an empty dir, `git init`, commit, `lci run --json`, `lci status --json --local` (`findings/yo_hand.sh`, `yo_wsl.sh`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47843344428): run failure. `gated` runs and fails
  (exit 3 / exit 1 on Windows) on both legs; `stepgate` prints `[true]` and fails with exit 4.
- Actual (lci, Windows and WSL): exit 0, `ok: true`. `gated` = `skip:if-false`; `stepgate` prints `[]`, its second step is
  `skip:if-false`. `gaps: []`, `parity: complete`, `warnings: []`, `missing_secrets: []`, no field that names `YO_FLAG`.
  `lci status --json --local`: `guard: null`, so `lci push` posts a green `lci` status for a commit that GitHub fails.
- Larger evidence (`fixtures/yo-vars`, https://github.com/sankalphs/lci-difftest/actions/runs/47840241351): a job with
  `env: N: ${{ vars.YO_NAME }}` and `test -n "$N"` is green on GitHub and red in lci; again no gap and no note.
- Docs: ADR 0021 says `.lci.yml` `vars:` is the only source of the `vars` context (`lci help --json` has no vars flag).
  `internal/planner/if.go:46` `isDeferred` defers a `vars` condition when `.lci.yml` has no `vars:`; at run time the value is
  `""` anyway. No ADR says that an unset var is reported. ARCHITECTURE.md:129 covers only environment vars (a warning per job).
  ADR 0034 gives secrets `result.missing_secrets` "so an agent sees why a step got an empty value"; vars have no counterpart.
  The same silence holds when `.lci.yml` has `vars:` but not the name the job reads (scratch run: `vars.YO_NOPE` = `""`,
  `ok: true`, no report). Name lookup ignores case, as on GitHub (`yo_flag` in `.lci.yml` = `vars.YO_FLAG`): match.
- Likely cause: there is no `varRefs` like `secretRefs` (`internal/runner/secrets.go:14`), so read-but-unset vars are never
  collected. Fix idea: `result.missing_vars` (name + jobs), or a gap/note when an `if:` reads an unset var, since the
  skip changes which jobs run. The guard should at least not count such a run as complete.
- Severity: medium (false green; `vars`-gated deploy/release/feature-flag jobs are common).
- Duplicate check: none. Searched "vars", "variables", "repository variable", "missing_vars", "vars context" on
  sankalphs/lci and Sathvikar01/lci. Related: #272 (github.token not in missing_secrets, same diagnosability class),
  XV (`findings/xv.md`: unset vars match GitHub when GitHub also has no variable).

## 2. runs-on labels that no GitHub-hosted runner serves (retired image, hosted label + extra label, padded expression label) run as a full match; GitHub queues the job forever

- OS: both, under `host`, `strict` and `all`.
- Minimal workflow (`fixtures/yo-min-labels-lin`; `fixtures/yo-min-labels-win` is the same with `windows-latest`,
  `windows-2019`, `[windows-latest, windows]`, `'windows-latest '`). Branches `fx/yo-min-labels-lin`, `fx/yo-min-labels-win`.

```yaml
name: w
on: push
jobs:
  ok:
    runs-on: ubuntu-latest
    steps: [{run: echo "DIFF::ok=ran"}]
  old:            # retired image
    runs-on: ubuntu-20.04
    steps: [{run: echo "DIFF::old=ran"}]
  multi:          # no hosted runner has both labels
    runs-on: [ubuntu-latest, linux]
    steps: [{run: echo "DIFF::multi=ran"}]
  pad:            # the expression value keeps its blank on GitHub
    strategy: {matrix: {os: ['ubuntu-latest ']}}
    runs-on: ${{ matrix.os }}
    steps: [{run: echo "DIFF::pad=ran"}]
```

- Steps: WSL `bash findings/yo_wsl.sh yo-min-labels-lin host strict all`; Windows
  `bash findings/yo_hand.sh fixtures/yo-min-labels-win <scratch> <out> host strict all` (scratch git repo, `lci run --json`,
  `lci status --json --local`).
- Expected (GitHub): the job never gets a runner. The runs below (from the first YO run) were cancelled after 7 min with
  `runner_name` empty; jobs with normal labels started in 2-4 s in the same minute. The run never goes green on GitHub.
  - Minimal fixtures (published as `fx/yo-min-labels-lin` / `fx/yo-min-labels-win`, checked at 5 min, then cancelled):
    https://github.com/sankalphs/lci-difftest/actions/runs/47844473739 (`ok` success in seconds; `old` `["ubuntu-20.04"]`,
    `multi` `["ubuntu-latest","linux"]`, `pad (ubuntu-latest )` `["ubuntu-latest "]` still `queued`, `runner_name` empty)
    and https://github.com/sankalphs/lci-difftest/actions/runs/47844485273 (same with `windows-2019`,
    `["windows-latest","windows"]`, `["windows-latest "]`).
  - `ubuntu-20.04` https://github.com/sankalphs/lci-difftest/actions/runs/47840217559,
    `windows-2019` https://github.com/sankalphs/lci-difftest/actions/runs/47840217722,
    `ubuntu-99.99` https://github.com/sankalphs/lci-difftest/actions/runs/47840217626 (fixtures/yo-queue).
  - `[ubuntu-latest, linux]` https://github.com/sankalphs/lci-difftest/actions/runs/47840217564,
    `[ubuntu-latest, x64]` 47840217827, `[ubuntu-latest, ubuntu-24.04]` 47840217595,
    `[windows-latest, windows]` https://github.com/sankalphs/lci-difftest/actions/runs/47840217659.
  - Padded expression label: `pad (ubuntu-latest )` and `pad ( windows-latest)` (job labels `["ubuntu-latest "]`,
    `[" windows-latest"]`) in https://github.com/sankalphs/lci-difftest/actions/runs/47840260546. The literal
    `runs-on: ' windows-latest '` (`padlit`) is trimmed by GitHub and runs (labels `["windows-latest"]`): match.
- Actual (lci, Windows and WSL, every policy): every job `success`, plan reason `""` (full match), no `note`, `gaps: []`,
  `parity: complete`, `guard: null`. So `lci push` posts green. (On the other OS the same labels are
  `run:os-substituted`/`skip:os-mismatch` as usual.)
- Likely cause:
  - `internal/planner/os.go:27` and `:73` `strings.TrimSpace` each label, also when the value comes from an expression.
    GitHub trims only the literal.
  - `internal/planner/os.go:111` `hostedNameRE` accepts any `ubuntu-NN.NN` / `windows-NNNN`, with no list of current images.
  - `os.go:117` `UnknownLabels` checks extra labels only when `self-hosted` is present, so `[ubuntu-latest, linux]` passes
    `matches()` (same root as #190). ADR 0025:21 says "A runner must match all labels"; no GitHub-hosted runner carries
    `linux`/`x64`/`windows` or two image labels.
- Severity: low-medium. The retired-image case is realistic (old workflows on ubuntu-20.04 / windows-2019 pass locally and
  never run on GitHub); the padded and multi-label cases are user mistakes that lci hides.
- Fix idea: treat a hosted-looking runs-on that is not a current hosted label set (more than one label without
  `self-hosted`, an expression value with blanks, an image not in a known list) as a mismatch with a note and a gap,
  like an unknown self-hosted label.
- Duplicate check: #190 (group-only and bare custom labels, same `UnknownLabels` root; it calls the custom-label part a
  design question). #163 (empty label). #189 (strict skips no gap). Searches "runs-on label", "trim runs-on", "whitespace
  label", "retired image", "ubuntu-20.04" on both repos: no match. Verdict: new issue, or a comment on #190 if the
  orchestrator prefers one runs-on issue; the padded-expression part has its own cause (TrimSpace).

Both findings also hold with `--hosted` (Windows hand runs of yo-min-vars and yo-min-labels-win: exit 0, `gaps: []`,
`parity: complete`, `guard: null`).

## Comment candidates

- #190: finding 2 is the same `UnknownLabels` root for hosted-looking label sets; comment there if not filed apart.
- Sathvikar01/lci#629 (container image empty or `""` skips the job on non-Docker hosts): new evidence, safe side.
  `container: ${{ needs.mk.outputs.img }}` with an empty output (fromneeds) and `services:` whose image is `''` (svcempty)
  run on the GitHub host (https://github.com/sankalphs/lci-difftest/actions/runs/47840251399,
  https://github.com/sankalphs/lci-difftest/actions/runs/47840251302); lci makes them `unsupported:container/services` gaps
  (guard incomplete, so no false green). `container: ${{ '' }}` (emptylit) runs on the host in lci: match.
- (low, cosmetic, no issue) The environment warning names the raw expression, one per job: `caller.yml/mx uses environment
  ${{ matrix.env }}` for a matrix `[yo-env, '']`, also for the leg whose environment is empty (fixtures/yo-envcall, local).

## Checked and matching

- runs-on forms: string, `[label]`, `{labels: string}`, `{labels: [..]}`, `${{ fromJSON(format('["{0}"]', matrix.os)) }}`,
  `${{ inputs.os || 'ubuntu-latest' }}`, `${{ vars.YO_NOPE || 'windows-latest' }}`, label case (`Ubuntu-Latest`,
  `WINDOWS-LATEST`, GitHub runs them: https://github.com/sankalphs/lci-difftest/actions/runs/47840260399), literal
  `' windows-latest '` (trimmed on both). yo-runson: harness `strict` on both hosts, hand runs `host`/`strict` on Windows.
- macOS/arm/group (local probe `fixtures/yo-min-oslabels`, not published; host/strict/all on both hosts): `macos-latest`,
  `macos-14`, `ubuntu-24.04-arm`, `windows-11-arm` are `run:os-substituted` gaps under host/all (guard incomplete) and
  `skip:os-mismatch` with no gap under strict (#189). `{group: nosuchgroup, labels: [ubuntu-latest]}` is a full match on
  WSL (guard null under strict) and substituted on Windows: #190.
- container:/services: with Docker down (WSL and Windows): image literal, image from `vars`, `credentials`, services with
  ports, service image from `vars`: each is an `unsupported:container`/`unsupported:services` gap with a warning
  ("GitHub runs it, so this run does not test it"), `parity: incomplete`, `guard.incomplete` under host and strict
  (WSL hand run; Windows harness run lists the same gaps).
  No silent pass/fail.
- vars: name lookup ignores case on Windows and WSL, plain and `--hosted` (`.lci.yml` `yo_flag` = `vars.YO_FLAG` =
  `vars['Yo_Flag']`; scratch probe, GitHub vars are case-insensitive too); values from `.lci.yml` reach
  job `if:` at plan time, step `if:`, `env:`, `run:`.
- environment: string, `{name: ..}`, in a called workflow, from a matrix: each job runs with the documented warning
  (ARCHITECTURE.md:129).
- permissions: not retested; XV covered 61 forms (`findings/xv.md`, #294, #129, #205, #319).

## Ruled out

- Environment-level vars/secrets are empty in lci (`envjob`/`envobj` in yo-vars read `''`; GitHub `env-only`/`env-level`):
  documented (ARCHITECTURE.md:129, a warning per job; warnings do not count for `--strict`).
- `envif` (job `if:` on an environment var): GitHub evaluates job `if:` before the environment, so both skip: match.
- Strict `skip:os-mismatch` with no gap: #189. Group-only / bare custom labels: #190.
- Windows legs of ubuntu-only container fixtures: no GitHub Windows jobs; #179 covers container on windows-latest.

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| yo-min-vars | gated/stepgate: GitHub failure, lci skip/success | same |
| yo-min-labels-lin / -win | published (runs 47844473739, 47844485273, queued then cancelled); lci full match, guard null | same |
| yo-min-oslabels | local probe only: documented gaps / #189 / #190 | same |
| yo-envcall | local only: warnings present, not published | same |
| yo-vars | diffs (repo vars and environment vars empty) | same |
| yo-ctr | MATCH (all container jobs are gaps) | container/services jobs are gaps (unsupported:*) |
| yo-runson | pad leg: GitHub queued forever, lci success | same |
| yo-queue | GitHub queued forever (7 runs, cancelled); lci hand runs | lci hand runs |
