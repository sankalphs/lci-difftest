# UZ findings: the vars context (configuration variables)

lci 0.0.0-dev+5b2d0a9 (Windows and WSL). Logs: findings/out_uz_1.log (uz-vars), out_uz_2.log (uz-min-jobto, uz-compvars),
out_uz_3.log (uz-min-jobto2, uz-wfdefs, uz-perm), out_uz_4.log (uz-min-varcase).

Repository variables created on sankalphs/lci-difftest for these runs (dummy values; all deleted at the end, see Notes):
UZ_FLAG, UZ_ML, UZ_CRLF, UZ_SP, UZ_UNI, UZ_EXPR, UZ_JSON, UZ_MATRIX, UZ_NUM, UZ_HEX, UZ_TO, UZ_OS, UZ_LOWER (set as
`uz_lower`), UZ_TAB, UZ_LONG, UZ_WD, UZ_MXEXPR, UZ_INC, UZ_GLOB. No secrets and no environments were created.

## 1. `.lci.yml` `vars:` names keep their case: `toJSON(vars)` shows `uz_lower` (GitHub `UZ_LOWER`), and two names that differ only in case give a random value per run

- OS: both (Windows and WSL, same code).
- GitHub stores every variable name in upper case: `gh variable set uz_lower --body low` creates `UZ_LOWER` (the API and
  `toJSON(vars)` show `UZ_LOWER`). Names are unique without case, so two names that differ only in case cannot exist.
- lci keeps the `.lci.yml` key text as the map key (`internal/config/config.go:66` `Vars map[string]string`, no
  normalization at load). Two effects:
  1. `toJSON(vars)` (and anything that reads its keys, e.g. `jq .UZ_LOWER` or Python `json.loads(...)["UZ_LOWER"]`) sees
     `uz_lower`. Direct reads (`vars.UZ_LOWER`, `vars['Uz_Lower']`) match without case, as on GitHub.
  2. With `UZ_D: one` and `uz_d: two` in `.lci.yml`, `vars.UZ_D` is `one` or `two` at random: the act interpreter walks the Go
     map with `MapRange` and returns the first key that matches with `strings.EqualFold`
     (`internal/act/exprparser/interpreter.go:285`). No error and no warning. Windows: 6 runs with `--no-cache` gave
     `one one one one one two`; WSL: 8 runs gave `one two one one one one one one`. ADR 0021 says "A typo in a config key must
     not change a run silently"; here the run result changes between runs.
- Evidence (effect 1): `fixtures/uz-vars`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48247897607,
  marker `s_all` (sorted UZ_ keys of `toJSON(vars)`): GitHub `["UZ_LOWER", "low"]`, lci `["uz_lower", "low"]` on both hosts;
  every other key and value is equal. Minimal fixture `fixtures/uz-min-varcase`, GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48248989279: job `keys` is green on GitHub (`lookup=low`) and red in
  lci on both hosts (`lookup=None`, exit 1; `keys` marker lists `uz_lower`). Direct reads and a job `name:` with
  `vars.UZ_LOWER` / `vars['Uz_Lower']` match.
- Minimal workflow (`fixtures/uz-min-varcase`, `.lci.yml` `vars: {uz_lower: low}`, repo variable set with
  `gh variable set uz_lower --body low`):

```yaml
name: uzvarcase
on: push
jobs:
  keys:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    env:
      ALL: ${{ toJSON(vars) }}
    steps:
      - name: lookup
        run: |
          V=$(python -c "import json,os; print(json.loads(os.environ['ALL']).get('UZ_LOWER'))")
          echo "DIFF::lookup=$V"
          test "$V" = low
```

- Duplicate-name repro (local only; GitHub cannot hold both names): `.lci.yml` `vars: {UZ_D: one, uz_d: two}`, one step
  `run: echo "D=${{ vars.UZ_D }}"`, then `lci run --json --no-cache` several times and read the step log.
- Expected: names upper-cased at load (as GitHub stores them), and a load error (`config.invalid`) for two names that differ
  only in case.
- Fix idea: in `internal/config`, upper-case the `vars` keys after decode and refuse a duplicate. The same place could
  refuse names that GitHub refuses (see Notes).
- Severity: low (false red for scripts that read `toJSON(vars)` by the GitHub name; the duplicate case needs a config
  mistake, but then the run is not repeatable).
- Steps: `gh variable set uz_lower --body low -R sankalphs/lci-difftest`; `python harness/difftest.py all uz-min-varcase`;
  then `gh variable delete UZ_LOWER -R sankalphs/lci-difftest`.
- main (4e2d132b): `internal/config/config.go` still has no upper-casing or duplicate check for `vars` keys (grep for
  upper/fold/dup); not run on main.
- Duplicate check: `gh issue list --state all --search` with "toJSON(vars)", "vars case", "vars upper", "duplicate vars",
  "lci.yml vars", "repository variable" on sankalphs/lci and Sathvikar01/lci: no match. Related: #372 (unset vars), #313
  (fromJSON case-variant keys), #335 (INPUT_ name collision in Go map order), Sathvikar01/lci#334 (Linux env expression
  lookups return the wrong case variant: same map-order pattern for `env`).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| uz-vars (run 48247897607) | `s_all` key case (finding 1); `inc` job name order (#80); `call` pairing only | same + `ro` (GitHub creates no job: string job timeout; lci fails the job: match in effect) |
| uz-compvars (run 48248232131) | `cv (windows-latest)` cancelled by fail-fast on GitHub (lci runs only the host leg): host OS | `callee_s`: GitHub `***`, lci `true` (#175) |
| uz-min-jobto (run 48248225493) | broken: 0 GitHub jobs (literal `${{ '5' }}` timeout, #293) | same |
| uz-min-jobto2 (run 48248569883) | MATCH (no Windows jobs) | `tostr`/`coestr`: GitHub creates no job, lci fails the job; `after` = `failure` on both: match in effect |
| uz-wfdefs (run 48248576628) | MATCH (GitHub invalid file, lci `config.workflow_invalid`) | same |
| uz-perm (run 48248582703) | MATCH (same) | same |
| uz-min-varcase (run 48248989279) | `keys`: GitHub success, lci failure (finding 1) | same |

## Comment candidates

- **#175** (call-passed secrets not masked): also when the secret value comes from `vars`: `secrets: {s: ${{ vars.UZ_FLAG }}}`
  prints `***` on GitHub and `true` in lci (`fixtures/uz-compvars`, job `call / inner`, run 48248232131). Closed issue;
  only a note if the fix did not cover expression values.

## Notes

- GitHub refuses an empty variable value (HTTP 422 "object is missing required key: value") and a value over 48 KB
  (49153 bytes: HTTP 422 "Value is too large"; 48000 bytes is accepted). It keeps CR LF, tabs and leading/trailing blanks,
  and upper-cases the name. It refuses the names `GITHUB_X` ("must not start with GITHUB_"), `UZ-DASH`, `1UZ`, `UZ SP`,
  `UZ_É` (alphanumeric or `_`, not a leading digit). lci accepts all of these names in `.lci.yml` with no warning (local
  probe: `vars.GITHUB_X`, `vars['1ABC']`, `vars['A B']` read their values). Not a GitHub difference by itself (the names
  cannot exist on GitHub); add it to the fix of finding 1 if wanted.
- `.lci.yml` vars values: YAML scalars keep their source text (`1.50`, `yes`, `0o17`, `007`, `0x10`, `true`,
  `12345678901234567890`, `2001-12-14`), `~` gives `""`, `!!binary aGk=` gives `hi`, a list or map is `config.invalid`
  (`cannot unmarshal !!seq into string`). Block scalars with CR LF line ends give LF (`|` -> `a\nb\n`).
- Sources of `vars` at 5b2d0a9: only `.lci.yml` `vars:` (`internal/planner/plan.go:315`); no flag or env var
  (`lci help --json`), as ADR 0021 says.
- Cleanup done 2026-12-09: all 19 UZ_ repository variables deleted (`gh variable list` shows no UZ_ name); Windows and WSL
  harness clones `fx_uz-*`, scratch repos, and %TEMP% files removed; no `lci-slots` entries (no --isolate runs).
  Branches fx/uz-vars, fx/uz-compvars, fx/uz-min-jobto, fx/uz-min-jobto2, fx/uz-wfdefs, fx/uz-perm, fx/uz-min-varcase stay.
- Rerun of uz-vars on GitHub needs the variables again: `gh variable set NAME --body VALUE -R sankalphs/lci-difftest` with the
  values in `fixtures/uz-vars/.lci.yml` (UZ_CRLF via `$'a\r\nb'`, UZ_ML/UZ_TAB via `$'...'`; UZ_LONG = the first 48000 chars
  of `'0123456789abcdef'*4000`, set from a file on stdin because the argument is too long).

## Checked and matching

Against GitHub (uz-vars, uz-compvars, uz-min-jobto2, uz-wfdefs, uz-perm). The Windows host skipped ubuntu-only jobs
(`skip:os-mismatch`), so `gated`, `notgated`, `out`, `mxe`, `ro`, `after-ro`, `call`/callee, `after-call` and all of
uz-min-jobto2 were compared on WSL only; `ctx`, `mx`, `inc`, `cv`, `defs`, `keys` on both hosts.
- Values reach `env:` at workflow, job and step level unchanged: multi-line, CR LF, tab, leading/trailing blanks, unicode
  (incl. U+1F600), JSON text, `${{ github.event_name }}` text, 48000-char value (len and sha256 equal; also through `format()`).
- A `${{ }}` inside a value is never evaluated again: step env, `run:` text, step `name:`, job outputs and `needs.*.outputs`,
  matrix values from `fromJSON(vars.X)` (job name `mxe ${{ github.event_name }}` on both), composite `with:`, reusable
  `with:`, callee job outputs and `on.workflow_call.outputs` value.
- Expressions: `vars.UZ_NUM == 7` (`007`) true, `vars.UZ_HEX == 16` true, `vars.UZ_FLAG == true` false, `== 'TRUE'` true,
  `fromJSON(vars.UZ_JSON).b[1]`, `contains(vars.UZ_JSON, '"C"')`, `toJSON` of multi-line/CR LF/unicode values, missing var:
  `toJSON(vars.UZ_MISSING)` `null`, `== null` true, `== ''` true (all marker values equal), `vars.uz_lower` and `vars['Uz_Lower']`, `secrets.UZ_FLAG` (no secret) `''`,
  `hashFiles(vars.UZ_GLOB)`.
- Places: job and step `if:` (incl. `if: ${{ vars.UZ_EXPR }}` truthy, missing var falsy, blanks kept in comparison),
  `runs-on: ${{ vars.UZ_OS }}`, `strategy.matrix` from `fromJSON(vars)` (sequence and `include:`), `fail-fast`, `max-parallel`,
  job `timeout-minutes: ${{ fromJSON(vars.UZ_TO) }}`, workflow and job `concurrency` (group with a `${{ }}` text value),
  job `defaults.run.working-directory`, step `working-directory`, step `continue-on-error` and `timeout-minutes`,
  reusable `with:`, callee `inputs` default `${{ vars.UZ_FLAG }}`, callee job `if:` and step env (callee sees the vars).
- A string from `vars` where GitHub wants a number/boolean: job `timeout-minutes: ${{ vars.UZ_TO }}` ('5') and job
  `continue-on-error: ${{ vars.UZ_FLAG }}` ('true'): GitHub creates no job and fails the run; lci fails the job with
  "the expression gives the string ..." (Sathvikar01/lci#685 fix); `needs.<job>.result` is `failure` on both. Step
  `timeout-minutes` ('5') runs on both (GitHub adds an error annotation, #99 class); step `continue-on-error` ('true') on a
  failing step fails the job on both.
- `vars` inside a composite action.yml: GitHub "Unrecognized named-value: 'vars'", lci `Unknown Variable Access vars`; the
  step fails on both.
- `vars` in workflow-level `defaults.run.working-directory` and in job `permissions`: GitHub invalid file (no jobs), lci
  `config.workflow_invalid` "expressions are not allowed here".
- Leg cache: a changed `vars` value in a git-ignored `.lci.yml` gave the new value in the next run (local probe), but the
  probe tree was dirty (tracked output files), so a cache hit was not shown: not confirmed here; YP covers it.

## Ruled out

- Unset repository variable reads `""` with no report: #372 (YO).
- `inc` job name key order with `include: ${{ fromJSON(vars.X) }}`: #80.
- `run-name:` with vars: #292 (not retested). `environment:` from vars: not created (YO covered environments; it would
  create a GitHub environment).
- Not tested: a callee in another repository (the vars of the caller repo; the only repo here is lci-difftest), a secret
  and a variable with the same name (separate contexts), `with:` of a remote JavaScript action.
