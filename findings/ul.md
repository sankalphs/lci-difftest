# UL: JavaScript action runtimes and the action input contract (local actions)

lci build: `lci 0.0.0-dev+5b2d0a9` (Windows 11 host and WSL Ubuntu 26.04). Fixtures `fixtures/ul-*`, branches `fx/ul-*`.
Earlier coverage not repeated: XL (`findings/xl.md`), YG (`findings/yg.md`). Marker compare helper:
`python findings/ul_marks.py <fixture> [key-regex]` (GitHub / Windows / Linux side by side).

## 1. action.yml `""` or null values that GitHub refuses (runs.pre/post/pre-if/post-if, composite step id/uses) run in lci (false green)

- Keys: `runs.pre`, `runs.pre-if`, `runs.post`, `runs.post-if` (`""` and `~`), input `deprecationMessage: ~`,
  composite step `id` and `uses` (`""` and `~`), composite step `continue-on-error: ~`.
- OS: both. lci: 5b2d0a9 (Windows and WSL). Severity: medium (a broken action is green locally; GitHub fails the
  step at action load).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/48235157522 (minimal, `ul-min-empty`);
  full matrix https://github.com/sankalphs/lci-difftest/actions/runs/48234739595 (`""`) and
  https://github.com/sankalphs/lci-difftest/actions/runs/48234739654 (`~`) (`ul-empty`); `post: ""` also in
  https://github.com/sankalphs/lci-difftest/actions/runs/48234319653 (`ul-in`, `e_emptypost`).
- Minimal fixture: `ul-min-empty` (one action per case, each step `continue-on-error: true`, outcome markers).

```yaml
# .github/actions/post/action.yml          (same failure for pre: "", pre-if: ~, post-if: "", post: ~, ...)
name: post
description: d
runs:
  using: node24
  main: index.js
  post: ""
# .github/actions/indepr/action.yml
inputs:
  x:
    description: d
    deprecationMessage: ~
# .github/actions/cid/action.yml           (composite; also uses: ~ / uses: "", continue-on-error: ~)
runs:
  using: composite
  steps:
    - shell: bash
      id: ""
      run: echo "DIFF::${UL_CASE}.ran=yes"
```

- Expected (GitHub): the step fails before anything runs, `DIFF::<case>.outcome=failure`, no `ran` marker:
  - `action.yml (Line: 6, Col: 9): Unexpected value ''` then `Failed to load .../action.yml` (`post: ""`, `pre: ""`,
    `pre-if: ""`, `post-if: ""`, composite `id: ""`, `uses: ""`).
  - for `~`: `Unexpected type 'NullToken' encountered while reading 'post'. The type 'StringToken' was expected.`
    (also `pre`, `pre-if`, `post-if`, `input deprecationMessage`, `steps item id`, `steps item uses`,
    `step continue-on-error` with `The type 'BooleanToken' was expected`).
- Actual (lci, Windows and WSL): the action runs, `DIFF::<case>.ran=yes`, `outcome=success`. For `post: ""` / `~`
  there is no post. For composite `uses: ~` / `uses: ""` lci skips that inner step as a gap
  (`unsupported:invalid-step`, `parity: incomplete`) and runs the rest of the action; the run is still `ok: true`.
- Matching (not part of this bug): `""` and `~` for `name`, `description`, `author`, input `description`/`default`,
  output `description`, `branding.icon`, composite output `value`, step `name`, `working-directory`, `env.K`, `run`
  all run on both sides; `inputs: ""`, `outputs: ""`, `inputs.x: ""`, `outputs.o: ""`, `runs.steps: ""`,
  composite `env: ""`, `continue-on-error: ""`, `main: ""` and a missing `main` fail on both sides.
- Repro: `git clone -b fx/ul-min-empty https://github.com/sankalphs/lci-difftest && cd lci-difftest &&
  lci run --json --no-cache --parallel 1`, then read the `DIFF::` lines of each step log (or
  `python harness/difftest.py all ul-min-empty` on the harness repo).
- Likely cause: `internal/workflow/action.go` `fillAction` copies `r.Pre`, `r.Post`, `r.PreIf`, `r.PostIf` and treats
  `""` as "not set"; act's model decodes null as `""`. Main (by source, not run on a main binary): the loader checks
  null keys (`nullKey`, `action.go:244`) but no empty/null values; `stepIDError` (`load.go:1906`) accepts `id == ""`.
  The runner's action schema has non-empty-string for these keys.
- Duplicates: #162 (closed) is the same class for workflow files (step `id: ''`, `uses: ''`, `shell: ''`), not
  action.yml. #247 (closed) is an empty `with:`/`inputs:` key. #281 is null keys. #510 covers a post with no
  `runs.post` at post time. No issue covers empty/null action.yml values.

## 2. (low) Composite step `shell: ""` or `shell: ~` and `branding: ""` fail the step in lci; GitHub runs the action (default shell) (false red)

- OS: both. lci: 5b2d0a9 (Windows and WSL). Severity: low (rare in real actions, but a red step that is green on
  GitHub).
- Minimal fixture: `ul-min-empty` (steps `cshell`, `brand`). GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48235157522; also 48234739595 / 48234739654 (`ul-empty`).

```yaml
# .github/actions/cshell/action.yml
runs:
  using: composite
  steps:
    - shell: ""            # also shell: ~
      run: echo "DIFF::${{ env.UL_CASE }}.ran=yes"
# .github/actions/brand/action.yml (node24)
branding: ""
```

- Expected (GitHub): both run, `outcome=success`, `ran=yes`. For the empty or null shell GitHub logs
  `shell: /usr/bin/bash -e {0}` (Linux) and `shell: C:\Program Files\PowerShell\7\pwsh.EXE -command ". '{0}'"`
  (Windows): the default shell of a run step without `shell:`. `branding: ~` runs on both sides.
- Actual (lci, both hosts), `outcome=failure`, no marker:
  - `config.workflow_invalid: .github/actions/cshell/action.yml:6: step 1: shell is required for a run step of a composite action`
  - `config.workflow_invalid: .github/actions/brand/action.yml:3: unmarshal errors: line 3: cannot unmarshal !!str `` into struct { Color string ...; Icon string ... }`
- Repro: same fixture as the action.yml empty-values issue (`fx/ul-min-empty`), steps `cshell` and `brand`.
- Note: a composite step with no `shell:` key fails on GitHub too (ADR 0043); only an explicit empty or null value
  runs with the default.
- Likely cause: `internal/planner/steps.go` `ActionStep` refuses `strings.TrimSpace(s.Shell) == ""` (main line 320,
  same text, so main still fails it, by source); `branding` is decoded as a struct by act's model
  (`internal/act/model`).
- Duplicates: #162 (closed) is the opposite direction (workflow `shell: ''` refused by GitHub, passed by lci).
  `Sathvikar01/lci#727` is a composite `shell:` expression evaluated before `if:`, not this. No match.

## 3. (low) `runs.main` / `runs.post` with a trailing separator (`index.js/`, `index.js//`, Windows `index.js\`) runs; GitHub fails with `File not found` (false green)

- OS: both (`index.js\` only on Windows; on Linux it is a different file name and fails on both sides).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/48235163206 (`ul-min-trail`),
  https://github.com/sankalphs/lci-difftest/actions/runs/48234753550 (`ul-entry2`), 48234319653 (`ul-in`, `e_trail`).

```yaml
# .github/actions/slash/action.yml
runs:
  using: node24
  main: index.js/
# .github/actions/postslash/action.yml
runs:
  using: node24
  main: index.js
  post: post.js/
```

- Expected (GitHub): `##[error]File not found: '/home/runner/work/lci-difftest/lci-difftest/./.github/actions/slash/index.js/'`
  (Windows: `File not found: 'D:\a\...\slash\index.js/'`); the post fails the same way and fails the job
  (conclusion `failure`).
- Actual (lci, both hosts): `DIFF::slash.index=yes`, `slash.outcome=success`, the post runs, job `success`.
- Repro: `git clone -b fx/ul-min-trail https://github.com/sankalphs/lci-difftest && cd lci-difftest &&
  lci run --json --no-cache --parallel 1` (or `python harness/difftest.py all ul-min-trail`).
- Likely cause: `internal/runner/action.go` builds the script path with `filepath.Join(dir, filepath.FromSlash(script))`
  (5b2d0a9 line 519; main `actionScript`, line 818), and Join removes the trailing separator. The #334 fix on main
  checks `os.Stat` of that cleaned path, so main still runs it. The runner checks `File.Exists` on the uncleaned
  path, which is false for a path with a trailing separator.
- Matching: `nosuch/../index.js`, `.//index.js`, `./././index.js`, `index.js/.` (runs on both), `index.js.` (fails on
  both, also on Windows).
- Duplicates: #334 (closed: a directory or a name without extension) is the same check, a different path form;
  `sub/` (directory with trailing slash) is #334. Could be a comment on #334.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| ul-nodeenv | 24 `major` diffs per OS (8 jobs x node12/16/20): node12/16/20 run on their own major, GitHub on 24 at every level (#62) | same (#62) |
| ul-stdio | MATCH (exit-code list noise only) | MATCH (exit-code list noise only) |
| ul-in | `e_emptypost` (#1), `e_trail` (#3) | same |
| ul-empty | 18 cases (#1, #2) + `e_inreq` (#507) | same |
| ul-entry2 | `t_slash`, `t_slash2`, `t_bs`, `t_postslash` (#3); `t_dirslash` (#334) | `t_slash`, `t_slash2`, `t_postslash` (#3); `t_dirslash` (#334) |
| ul-min-empty | 9 cases (#1, #2, `cif` #104 comment) | same |
| ul-min-trail | conclusion + 3 markers (#3) | same (#3) |

## Comment candidates

- **#507** (`required:` values fail in lci, closed): `required: ""` also fails the step in lci (`ul-empty` `e_inreq`,
  GitHub runs it, https://github.com/sankalphs/lci-difftest/actions/runs/48234739595). `required: ~` matches. Main
  reads `required` loosely (`action.go:362`), so this is probably fixed there (by source).
- **#104** (`if: ~` / `''` rejected, closed): a composite step `if: ~` also fails in lci:
  `step 1 (...) of ./.github/actions/cif failed: if: expression "~": Failed to parse: got unexpected character '~'`.
  GitHub runs the step as `success()` (`ul-min-empty` step `cif`,
  https://github.com/sankalphs/lci-difftest/actions/runs/48235157522, both OS). Composite `if: ""` matches. Not
  checked on main.

## Notes

- #62 (closed, fixed on main after 5b2d0a9) confirmed, no comment needed: GitHub ignores
  `ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION: true` at workflow, job and step `env:` and in `GITHUB_ENV`, also with
  `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24: true`; `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24: false` does not keep node 20. node12,
  node16 and node20 local actions all run on node 24 (`ul-nodeenv`,
  https://github.com/sankalphs/lci-difftest/actions/runs/48234303249 and
  https://github.com/sankalphs/lci-difftest/actions/runs/48234303361). This agrees with the main ADR 0043 text and
  the `runnerNode` constant (not run with a main binary). Every job has one GitHub warning annotation, also with the
  env set: `Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on
  Node.js 24: ./.github/actions/v12, ./.github/actions/v16, ./.github/actions/v20, actions/checkout@v4. ...`
  (node12/node16 actions are listed as "target Node.js 20"). lci makes no annotation (#62 / #99).
- Round 2 lost its WSL legs and the GitHub fetch to a DNS failure (`Could not resolve host: github.com`); they were
  rerun with `difftest.py linux` / `gh` / `compare` (`out_ul_3.log`). `gh api` failed for a few minutes twice.
- No node download: node 12/16/20/24 were in both tool caches. No private `LCI_TOOL_CACHE` was needed.
- Free commit memory before runs: 6653, 3561, 4955 MB.

## Checked and matching

All on both hosts:
- Runtime (`ul-stdio`, https://github.com/sankalphs/lci-difftest/actions/runs/48234310289): stdout/stderr handle type
  (Linux FIFO, Windows "other" pipe), `isTTY` false, `process.execPath` and `argv0` basename `node`, `argv` length 2,
  `argv[1]` basename, cwd = workspace, `process.release.name`. Exit paths: `exit(257)`, `exit(-2)`, `exit(65536)`
  (Linux success, Windows failure), `exitCode = 512` (same), `exitCode = '4'`, SIGTERM to itself, 2 MiB stdout or stderr
  then `exit(0)` (the tail marker is lost on Linux on both sides, kept on Windows on both), `exit(3)` after output,
  last line without newline (with and without `exit`). ESM `.mjs` top-level await: resolves (output set), never
  settles (exit 13, output before it kept), rejects, `exitCode` + unsettled await.
- Node versions (`ul-nodeenv`): node24 at every env level; outcome of every node12-24 step (all success).
- Inputs (`ul-in` `inputs.yml`, run 48234319509): `with:` values `${{ null }}`, `${{ steps.nope.outputs.x }}`,
  `${{ '' }}`, `''` (all give `""`, the default is not used), `${{ true }}`, `${{ 1.0 }}` (`1`), `${{ 0x10 }}` (`16`),
  `${{ 1 == 1 }}`, `${{ fromJSON('1.50') }}` (`1.5`), `${{ -1.5 }}`, `x${{ null }}y${{ true }}z`, literal `yes`/`NO`,
  `0o17` (`15`) and `+1` (`1`). Input names with `=`, tab, newline, leading and trailing blanks (`INPUT_A` = `B=eq`,
  `INPUT_T\tB`, `INPUT_N\nB`, `INPUT__LEAD`, `INPUT_TRAIL_`), with and without `with:`.
- Input defaults (`lazy.yml`, run 48234319731): a default with `env.*`, `steps.*`, `inputs.*`, an unknown context,
  `success()` or an unclosed `${{` fails the step on both sides even when `with:` gives the input (node and composite).
  `github.event_name` default works.
- Node action metadata (`meta.yml`, run 48234319646): `outputs.o.value` on a node action is ignored on both sides
  (`steps.x.outputs` is `{}`); `runs.env`, `runs.args`, `runs.image`, `runs.steps` on a node action fail the step on
  both sides (GitHub `Unexpected value 'env'`).
- Entry files (`ul-in` `entry.yml`, `ul-entry2`): `nosuch/../index.js`, `.//index.js`, `./././index.js`, `index.js/.`,
  `ñü.js`, `a%41.js`, `a#b.js`, Linux symlink `lnk/../index.js` (text-cleaned on both: runs `index.js`), `main: ""`,
  no `main`, `post: " "` (post fails on both), `index.js.`.

## Ruled out

- `ul-nodeenv` `major` diffs: #62 (fixed on main after 5b2d0a9).
- `t_dirslash` (`main: sub/`): #334.
- `e_inreq` (`required: ""`): #507 (comment candidate).
- `failing exit codes GitHub=[] lci=[...]` in node-action jobs: harness noise (GitHub logs no exit code line for
  node actions; see YG).
- Unexpected-input warning text and deprecation annotations were not compared again (#248, #99).
