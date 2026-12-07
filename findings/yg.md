# YG: node (JavaScript) action metadata and runtime, local actions

lci 5b2d0a9 on both hosts (Windows `0.0.0-dev+5b2d0a9`, WSL `0.0.0-20261206211229-5b2d0a9df5d2`).
Fixtures are plain JS, no npm. `yg-*/.github/actions/lib/core.js` is a small hand-written @actions/core subset.

## 1. `runs.main` / `runs.post` that is not a file runs with node module resolution; GitHub fails the step with `File not found` (false green)

- OS: both. Severity: medium (false green; a typo in `main:` or a missing build step passes locally).
- Evidence (GitHub):
  - `main: lib` (a directory that holds `lib/index.js`): https://github.com/sankalphs/lci-difftest/actions/runs/47819752977
    (`yg-min-maindir`), log `##[error]File not found: '/home/runner/work/lci-difftest/lci-difftest/./.github/actions/d/lib'`.
    Also in `yg-life` (`mains.yml`, step `main-dir`), https://github.com/sankalphs/lci-difftest/actions/runs/47819085244.
  - `main: index` and `post: cleanup` with only `index.js` and `cleanup.js` on disk:
    https://github.com/sankalphs/lci-difftest/actions/runs/47820323963 (`yg-min-mainext`); the step outcome is `failure`.
    The log has `File not found: '.../.github/actions/d/index'` for the main step. It also has
    `File not found: '.../.github/actions/d/cleanup'` for the post step, which GitHub registers even when main fails.
- Actual (lci, Windows and WSL): the step passes. `node <dir>/lib` loads `lib/index.js`, and `node <dir>/index` loads
  `index.js`. Both the main script and the post script run (`DIFF::main.ran=yes`, `DIFF::post.ran=yes`).
  - `yg-min-maindir`: job `t` is `success` in lci and `failure` on GitHub, on both OSes.
  - `yg-min-mainext`: `DIFF::outcome` is `success` in lci and `failure` on GitHub.
- Minimal fixture `yg-min-maindir` (branch `fx/yg-min-maindir`):

```yaml
# .github/actions/d/action.yml      (and .github/actions/d/lib/index.js exists)
runs:
  using: node24
  main: lib
# .github/workflows/maindir.yml
jobs:
  t:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/d
```

  `yg-min-mainext`: `main: index`, `post: cleanup`, files `index.js` and `cleanup.js`.
- Steps: `python harness/difftest.py all yg-min-maindir yg-min-mainext`.
- Expected (GitHub): the runner checks that `<action dir>/<main>` is an existing file before it starts node. A directory
  or a path without the extension fails the step with `File not found: '<path>'`.
- Likely cause: `internal/runner/action.go:518-520` (`runNode`) passes `filepath.Join(dir, script)` to node with no
  file check. `nodeAction` (`action.go:382`) only checks that `runs.main` is not empty. A missing file fails on both
  sides only because node fails (`Cannot find module`). Fix: stat the script and require a regular file (main, pre and post).
- Duplicate check: `gh issue list -R sankalphs/lci --search "runs.main"` and `"directory main"` find only #250 (absolute
  `runs.main`, another code path). Sathvikar01/lci: none. New.

## 2. (low) Two input names that map to one `INPUT_` variable (`a b` and `a_b`): lci picks the winner from Go map order; GitHub uses the `with:` order, then the defaults

- OS: both. Severity: low (needs two declared names that differ only in space against underscore).
- Evidence (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/47820097093 (`yg-min-inputcoll`), and
  `yg-inputs2` (`coll*` steps), https://github.com/sankalphs/lci-difftest/actions/runs/47819559246.
- Minimal fixture `yg-min-inputcoll` (branch `fx/yg-min-inputcoll`):

```yaml
# .github/actions/c/action.yml
inputs:
  a b: { description: d, default: dflt }
  a_b: { description: d }
runs: { using: node24, main: index.js }   # index.js prints process.env.INPUT_A_B
# steps (4 copies of each)
      - { uses: ./.github/actions/c, env: { YG_CASE: def1 }, with: { a_b: given } }
      - { uses: ./.github/actions/c, env: { YG_CASE: both1 }, with: { a_b: under, a b: space } }
```

- Expected (GitHub, both OSes, all 4 copies): `def*` = `dflt` (the default of `a b` comes after the `with:` values
  and wins), `both*` = `space` (the later `with:` key wins).
- Actual (lci): `both1-4` = `under` on both hosts. `def*` = `dflt`, but one of the 4 copies gives `given`
  (`def3` on WSL, `def4` on Windows; in `yg-inputs2`, `coll0/coll1` on Windows). Identical steps in one run give
  different values.
- Steps: `python harness/difftest.py all yg-min-inputcoll`.
- Likely cause: `internal/runner/action.go:488-490` ranges over the `inputs` map. Go map order is random, so the last
  write to `INPUT_A_B` is not stable. `withInputs` (`internal/runner/shim.go:77`) also inserts the `with:` keys
  sorted, not in file order. Fix: build the `INPUT_*` variables in `with:` file order, then the defaults in
  `action.yml` order.
- Duplicate check: `--search "INPUT_"` finds #248 (keys lower-cased), which is a different defect. Sathvikar01/lci: none. New.

## Comment candidates

- **#248** (input keys lower-cased): the `INPUT_` name is also wrong for names that do not round-trip through
  lower-case and upper-case. Input `İdot` (U+0130): GitHub `INPUT_İDOT`, lci `INPUT_IDOT`. Input `Kelvin` with
  KELVIN SIGN U+212A: GitHub `INPUT_` + U+212A + `ELVIN`, lci ASCII `INPUT_KELVIN`. The action's
  `process.env['INPUT_İDOT']` is unset in lci. `yg-inputs2`,
  https://github.com/sankalphs/lci-difftest/actions/runs/47819559246, markers `a.INPUT__xc4b0DOT`,
  `a.INPUT__xe284aaELVIN`. Cause: `shim.go:86` and `workflow/action.go:220` lower-case first, then `action.go:489`
  calls `ToUpper`. GitHub only replaces spaces and calls `ToUpperInvariant`. The GitHub `Unexpected input(s)` warning
  also keeps the original case (`'UPPER-Unknown'`) and quotes the valid names: `['plain', 'my input', ...]`.
- **#161** (no toolkit cache service): a local node action also gets no `ACTIONS_RUNTIME_URL`, `ACTIONS_RUNTIME_TOKEN`,
  `ACTIONS_CACHE_URL`, `ACTIONS_RESULTS_URL`, `ACTIONS_CACHE_SERVICE_V2` or `ACTIONS_CACHE_MODE`. On GitHub, node
  actions get these and `run:` steps do not. `yg-rt` (`rt.env_only_node`),
  https://github.com/sankalphs/lci-difftest/actions/runs/47819095802. Probably design; note it only.
- **#99** (runner-made annotations): GitHub makes `error` annotations when it cannot load an action.yml:
  `Unrecognized named-value: 'env'` in an input default, `Unrecognized function: 'success'` in `post-if: ${{ success() }}`,
  and `Failed to load .../action.yml`. lci fails the same steps without annotations (`yg-inputs2`, `yg-life`).
- **#130** confirmed again: a local node action step without `id` has `GITHUB_ACTION=__self` on GitHub and no
  `GITHUB_ACTION` in lci (`yg-rt`, `rtnoid.*`).

## Checked and matching

All on both hosts, against GitHub runs 47819073242, 47819559246 (inputs), 47819085263/193/244 and 47819744687/745550
(lifecycle), 47819095802 and 47820105413 (runtime):

- `INPUT_` names with spaces, `-`, `.`, mixed case, `ü ï ß ſ µ ǅ`. Values: empty, padded, `|`, `|-`, `|+`, `>`,
  trailing `\n`, CRLF, `k=v`, expression values. Unknown `with:` keys are still exported as `INPUT_*`. A declared input
  with no default and no `with:` value is exported as `""`. `required: true` without a value: no warning, step passes.
  `with: { MIXEDCASE2: x }` for the declared `mixedcase2` is matched case-insensitively.
- Input defaults: `github.*`, `runner.os`, `job.status`, `matrix.*`, `strategy.*`, `hashFiles()`, `format()`/`fromJSON()`,
  `github.action`, `github.action_path` work. `env`, `steps`, `inputs`, `secrets`, `vars`, `needs`, `success()`,
  `always()` and unknown contexts fail the step on both sides (GitHub: `Failed to load action.yml`).
- `runs.main` forms: `./index.js`, `dist/sub/main.js`, `.mjs`, `.cjs`, a file without an extension that exists,
  `../other/index.js`, a name with a space, `"type": "module"` and `"type": "commonjs"` package.json. Failures on both:
  missing file, backslash path on Linux, trailing space, wrong case on Linux. `argv[1]` and `__filename` match.
- `post-if`: default, `always()`, `success()`, `failure()`, `cancelled()`, `!failure()`, `'false'` (a non-empty string,
  so the post runs), `false`, `''`, `0`, `'yes'`, `runner.os`, `github.*`, `matrix.*`, `env.*`, `steps.<job step>`,
  `job.status`, `hashFiles()`, `true && 'x' || 'y'`, `inputs.*` and `strategy.*` (both: no post). Wrapped
  `${{ ... }}` forms fail the step at action load on both sides. GitHub's errors: `${{ success() }}` and `${{ always() }}`
  give `Unrecognized function`, `${{ inputs.tag == 'yes' }}` gives `Unrecognized named-value: 'inputs'`, and
  `${{ true }}` gives `A template expression is not allowed in this context`. All in passing jobs, jobs with a failed last
  step, and jobs with a `continue-on-error` failure.
- Posts after a failed main (with `continue-on-error`), after a missing main file (post still runs), a missing post
  file, a post that exits 1 (with and without `continue-on-error`), a step skipped by `if:` (no post), the same action
  used twice (separate state), `runs.pre` on a local action (not run on either side).
- A post sees `GITHUB_ENV` and `GITHUB_PATH` written by later steps, the `env:` of its own main step, and `with:`
  values evaluated again with later `env`/`steps` values (`yg-life2`, `later.yml`).
- State: `GITHUB_STATE` single-line and heredoc forms, `a=b=c`, key case, keys with spaces, `-` and `ü`, duplicate
  keys (last wins), empty values, `::save-state::` (also empty and `%0A`). Main does not see its own state.
- Runtime: node 24 major, `argv` length and names, `execArgv`, cwd = workspace, presence of `GITHUB_*`, `RUNNER_*`,
  `CI`, `NODE_OPTIONS`, `GITHUB_ACTION` = step id, no `GITHUB_ACTION_PATH`, stdout not a TTY.
- Exit paths (outcome): `process.exitCode = 3`, `exitCode = 256` (Linux success, Windows failure on both sides),
  `process.exit(-1)`, `throw`, `process.exit(2)`, `process.exit(0)`, an unhandled rejection, `::error::` with exit 0
  (success), `::error::` on stderr, a late timer that sets the exit code, an `exit` handler. Outputs and `GITHUB_ENV`
  written before a throw are kept. `::set-env::` fails the step and sets nothing. `::add-path::` fails the step.
  With `ACTIONS_ALLOW_UNSECURE_COMMANDS: 'true'` they work. `::set-output::` works, also without a trailing newline.
  A `::set-output::` or `::save-state::` with no name fails the step.
- Outputs: declared, undeclared, `a-b`, `a.b`, `A_UP` (read as `a_up`), `ü`, `sp ace`, empty, multiline, `a=b`,
  duplicates (last wins), `Case`/`case`, `trail =t`, `bad$name`; the `toJSON(steps.o.outputs)` key set and values.
- Env precedence (`yg-rt2`): step and job `env:` against `INPUT_*` from `with:` and defaults, `STATE_*`, `GITHUB_ACTION`,
  `GITHUB_ACTION_PATH`, `GITHUB_STATE`/`GITHUB_OUTPUT`/`GITHUB_WORKSPACE`/`RUNNER_TEMP`/`CI`/`GITHUB_ACTIONS` overrides,
  `NODE_OPTIONS`, and `INPUT_PLAIN`/`GITHUB_ACTION` written to `GITHUB_ENV`. All markers match. GitHub behavior:
  `INPUT_*` from `with:` and defaults wins over `env:` and `GITHUB_ENV`, and the step id wins for `GITHUB_ACTION`.
  The runner's file paths, `GITHUB_WORKSPACE` and `RUNNER_TEMP` win. A step `env:` `CI`, `NODE_OPTIONS` or
  `GITHUB_ACTION_PATH` is kept, and an `INPUT_EXTRA` or `STATE_PRE` set in `env:` passes through.

## Ruled out

- `failing exit codes GitHub=[] lci=[...]` in every node-action job: GitHub logs no `Process completed with exit code`
  for node actions. The harness does not match the GitHub message, so this is noise.
- `yg-inputs` (first version): `env.*` in an input default makes GitHub refuse the whole `in` action, and lci refuses
  it too, so most cases were skipped. Rerun as `yg-inputs2`, with each context default in its own action.
- `rt.has.ACTIONS_*` / `env_only_node`: see the #161 comment. `rtnoid.GITHUB_ACTION`: #130.
- `GITHUB_ACTION_REPOSITORY`/`REF` and `stdin_tty` are ignored in `yg-rt` (known: #58 comment, #61).
- node12/node16/node20 runtime versions: #62. Unknown `using` values and `deprecationMessage`: XL (#99 comment).
  Post order across actions: #199. stdout/stderr interleaving: #308. These were not tested again.
- Every GitHub job was checked for vacuous matches (a failed step that hides markers on both sides). Only the
  `yg-life` `posts.yml` jobs stopped early, at `p-wrapped`. `yg-life2` reran those cases with `continue-on-error`.
- Local legs that failed with `cannot spawn git` (low memory) or a WSL `E_UNEXPECTED` crash were rerun leg by leg.
  Results above are from the reruns.

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| yg-inputs | MATCH (action refused on both sides, see Ruled out) | MATCH (same) |
| yg-inputs2 | İ/Kelvin `INPUT_` names (#248 comment), collision (#2) | same |
| yg-life | `main-dir` (#1); exit-code noise | `main-dir` (#1); exit-code noise |
| yg-life2 | MATCH (exit-code noise only) | MATCH (exit-code noise only) |
| yg-rt | `ACTIONS_*` (#161 comment), #130 | same |
| yg-rt2 | MATCH | MATCH |
| yg-min-maindir | job conclusion differs (#1) | same (#1) |
| yg-min-mainext | outcome differs (#1) | same (#1) |
| yg-min-inputcoll | `both*`, `def4` (#2) | `both*`, `def3` (#2) |
