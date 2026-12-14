# RO: display names (run-name, workflow/job/step names) against GitHub

Child RO, 2026-12-14. lci: installed Windows abdb238b, WSL 6a2dd183 (= main 6a2dd183), and a build of main
138b83f2 (Windows and WSL, `--no-cache`) on every fixture. A build of 5b2d0a9 ran ro-min-calledname,
ro-min-jnbytes, ro-min-stepname and ro-min-ifctx on Windows with `--os-policy all --no-cache`; the installed and
main builds ran them that way too, so the ubuntu-only jobs also ran on Windows. Every difference below shows
on both hosts and on the installed and main builds. On 5b2d0a9: the plan-time job `if:`, the called job names,
the job-name byte cut and the #204/#202 step cases differ the same way (run); the default-name trim matches
GitHub there, so that finding is "(main only)". 5b2d0a9 has no `run_names` and no local `workflow_run` replay
(added later by a79c3e9b), so the run-name findings are not regressions (checked by source, not by a run). Names compared: GitHub API (`runs/<id>` `name` and
`display_title`, `runs/<id>/jobs` job and step `name`) against lci `result.json` (`run_names`,
`jobs[].legs[].name`, `legs[].steps[].name`, `failures[].step_name`).

## 1. Job `if:` on `github.retention_days`, `secret_source`, `artifact_cache_size_limit` or `repositoryUrl` sees `''` at plan time: lci skips a job GitHub runs

- OS: both. lci 6a2dd183 (installed), main 138b83f2 and 5b2d0a9 (not a regression). Severity: medium (a job that runs on GitHub is
  `skip:if-false` in lci, so its failures are never seen locally; the run stays green).
- GitHub (ro-min-ifctx, https://github.com/sankalphs/lci-difftest/actions/runs/49265674732, matrix ubuntu and
  windows): all legs of `rd` (`if: github.retention_days == '90'`), `ss` (`if: github.secret_source == 'Actions'`),
  `acl` (`if: github.artifact_cache_size_limit == '10'`) and `ru` (`if: github.repositoryUrl != ''`) run. lci
  (Windows and WSL, installed, main and 5b2d0a9 builds): all four jobs `skipped`, `skip:if-false`. A step `if:` on the same fields runs
  in both (`st_rd`, `st_ss`): only the job `if:` is wrong.
- First seen in ro-min-rnctx (https://github.com/sankalphs/lci-difftest/actions/runs/49254504212): jobs `ji1`
  (`if: github.retention_days == '90'`) and `ji2` (`if: github.secret_source == 'Actions'`) run. The same values
  are in the job name (`jn|...|90|Actions|false`) and the step name of that run.
- Actual (lci, Windows and WSL): `ji1` and `ji2` are `skipped`, reason `skip:if-false`. `ji3`
  (`if: github.workflow_ref != ''`) runs. In the same run the job `name:` and step `name:` show `90` and
  `Actions` (they are evaluated at run time), so only the plan-time `if:` is wrong.
- Minimal fixture: `ro-min-ifctx` (one job per field shown; the fixture has a ubuntu/windows matrix)
  ```yaml
  on: push
  jobs:
    rd:
      if: github.retention_days == '90'      # GitHub: runs; lci: skip:if-false
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::rd=ran"
    ss:
      if: github.secret_source == 'Actions'  # GitHub: runs; lci: skip:if-false
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::ss=ran"
  ```
- Steps: in a git repo with only that file, `lci run --json --parallel 1` (WSL) or with `--os-policy all`
  (Windows): `jobs[]` of `rd`/`ss` have `status: skipped`, `reason: skip:if-false`.
- Likely cause: the runner adds `retention_days`, `secret_source`, `artifact_cache_size_limit`, `repositoryUrl`
  and the other #94 fields to `github` only at job start (`internal/runner/runner.go:657` `base.Github.Extra`).
  The plan context does not have them, and `internal/planner/if.go:135` `runTimeGithub` (`token`, `event_path`,
  `ref_protected`, `action`) and `identityProperties` (`workflow_ref`, `workflow_sha`, ...) do not list
  `retention_days`, `secret_source`, `artifact_cache_size_limit` or `repositoryUrl`, so the plan decides the
  `if:` with `''` and skips the job. ADR 0085 says these fields "are rewritten to literals before act evaluates
  the expression"; the plan-time job `if:` does not get that rewrite.
- Duplicates: Sathvikar01/lci#460 (closed) fixed the plan-time `if:` for `github.token`, `ref_protected`,
  `event_path` and the runner paths, but not for these four fields. #94 (closed) is the same fields empty in
  `run:` (fixed there). #413 (closed) is the opposite case (`github.job`/`workspace` set where GitHub has null).
  No issue for a plan-time `if:` on these four fields (searched `retention_days`, `secret_source`).

## 2. (low) `run-name` is not trimmed: lci keeps end blanks and a block scalar's newline, and uses a blank or `~` run-name; GitHub falls back to the workflow name

- OS: both. lci 6a2dd183 and main 138b83f2 (5b2d0a9 had no run-name support: not a regression). Severity: low (no job changes; the name is visible in `result.json`
  `run_names` and in a local `workflow_run` replay as `github.event.workflow_run.name` and `display_title`).
- GitHub (ro-min-rntrim, one workflow per case; `name` = `display_title` unless the title is given):

  | run-name | GitHub name | GitHub display_title | lci `run_names` | GitHub run |
  |---|---|---|---|---|
  | `"  rt1 padded  "` | `rt1 padded` | same | `  rt1 padded  ` | https://github.com/sankalphs/lci-difftest/actions/runs/49254446709 |
  | `\|` block `rt2 block` | `rt2 block` | same | `rt2 block\n` | https://github.com/sankalphs/lci-difftest/actions/runs/49254446688 |
  | `"   "` | `rt3` (workflow name) | `fixture ro-min-rntrim` (commit title) | `   ` | https://github.com/sankalphs/lci-difftest/actions/runs/49254446650 |
  | `~` | `rt4` (workflow name) | `fixture ro-min-rntrim` | `~` | https://github.com/sankalphs/lci-difftest/actions/runs/49254446641 |
  | `"rt5 "` | `rt5` | same | `rt5 ` | https://github.com/sankalphs/lci-difftest/actions/runs/49254446986 |
  | `"rt6 ${{ github.event_name }}  "` | `rt6 push` | same | `rt6 push  ` | https://github.com/sankalphs/lci-difftest/actions/runs/49254447655 |

  GitHub trims the template text with .NET white space (also U+3000, `\v`, `\f`, NBSP; ro-rn rn21, rn22, rn26,
  rn27), then evaluates it: an expression result keeps its blanks (`${{ '  rn39 padded  ' }}` gives
  `  rn39 padded  `; `rn40 ${{ '' }}` gives `rn40 `; both match in lci). An empty result (`${{ '' }}`, `''`,
  `${{ null }}`, `${{ vars.UNSET }}`, `${{ github.event.nothing }}`) gives the workflow name and the commit title:
  lci matches these (no `run_names` entry).
- Actual (lci, Windows and WSL): the values in the column above. A local replay shows it: with
  `up.yml` (`name: up`, `run-name: "  up title  "`) and a `down.yml` on `workflow_run: {workflows: [up]}` that
  prints `[${{ github.event.workflow_run.name }}]` and `[${{ github.event.workflow_run.display_title }}]`,
  `lci run --json` then `lci run --workflow-run <run id> --json` prints `[  up title  ]` twice; GitHub's run name
  (and so `workflow_run.name`/`display_title`) is `up title`. For `~` the replay would give `~` (from the code:
  `internal/cli/replay.go:851` takes `rec.RunNames`).
- Minimal fixture: `ro-min-rntrim` (6 workflow files, one per case)
  ```yaml
  name: rt1
  on: push
  run-name: "  rt1 padded  "     # also |-block, "   ", ~, "rt5 ", "rt6 ${{ github.event_name }}  "
  jobs:
    j:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::rt1=[${{ github.workflow }}]"
  ```
- Steps: in a git repo with the file, `lci run --json --parallel 1`, then read `run_names` of
  `.git/lci/runs/<id>/result.json` (or replay it with `--workflow-run`).
- Likely cause: `internal/workflow/load.go:884` stores the YAML node text `n.Value` (a null scalar `~` stays
  `~`, a block scalar keeps its last newline), and `internal/runner/event.go:126` `RunName` returns a text
  run-name as it is and an evaluated one without a trim and without the empty check after a template trim.
  GitHub: trim the template (.NET `Trim()`), treat `~`/blank as no run-name, then evaluate.
- Duplicates: #292 (closed) is run-name evaluation errors; #125/#127 (closed) are the workflow_run filter and
  fields. No issue for the run-name text (searched `run-name trim`, `run name blank`, `display_title`).

## 3. (low) Called job names: callee and caller `name:` parts are not trimmed, an empty part does not fall back to the job id, and a long callee name is not cut

- OS: both (also on Windows with `--os-policy all`). lci 6a2dd183 and 5b2d0a9 give the same names; main
  138b83f2 trims only the ends of the whole name. Severity: low (display; tools that
  pair lci jobs with GitHub's jobs API do not find these jobs).
- GitHub (ro-min-calledname, https://github.com/sankalphs/lci-difftest/actions/runs/49254600893; also ro-jn
  `callers.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/49252977195):

  | caller `name:` / callee job `name:` | GitHub | lci 6a2dd183 | lci main 138b83f2 |
  |---|---|---|---|
  | `"  c1 ${{ github.event_name }}  "` / `"  ipad ${{ inputs.v }}  "` | `c1 push / ipad dv` | `  c1 push   /   ipad dv  ` | `c1 push   /   ipad dv` |
  | same caller / `${{ inputs.empty }}` (`''`) | `c1 push / iempty` | `  c1 push   / ` | `c1 push   /` |
  | same caller / `'K' x 110` (text) | `c1 push / ` + 97 K + `...` | `  c1 push   / ` + 110 K | `c1 push   / ` + 110 K |
  | `"   "` / `"  ipad ..."` | `c2 / ipad dv` (caller id) | `    /   ipad dv  ` | `/   ipad dv` |
  | `"   "` / `${{ inputs.empty }}` | `c2 / iempty` | `    / ` | `/` |

  The caller row of lci (`  c1 push  `, `   `) is lci-only (ADR 0136). GitHub does NOT cut the whole name: a
  60-char caller name with a 60-char callee name gives a 123-char job name (`jcall1 / inner` in ro-jn). It cuts the
  callee's own text name to 100 first, then adds `<caller> / `. A caller `name: ${{ '' }}` gives the caller id on
  both sides (`jcall3 / ...`, ro-jn).
- Minimal fixture: `ro-min-calledname`
  ```yaml
  # caller.yml
  on: push
  jobs:
    c1:
      name: "  c1 ${{ github.event_name }}  "
      uses: ./.github/workflows/callee.yml
    c2:
      name: "   "
      uses: ./.github/workflows/callee.yml
  # callee.yml
  on:
    workflow_call:
      inputs:
        v: {type: string, default: dv}
        empty: {type: string, default: ""}
  jobs:
    ipad:
      name: "  ipad ${{ inputs.v }}  "
      runs-on: ubuntu-latest
      steps: [{run: echo "DIFF::ipad=$GITHUB_JOB"}]
    iempty:
      name: ${{ inputs.empty }}
      runs-on: ubuntu-latest
      steps: [{run: echo "DIFF::iempty=$GITHUB_JOB"}]
    ilong:
      name: "KKKK...(110 K)"
      runs-on: ubuntu-latest
      steps: [{run: echo "DIFF::ilong=$GITHUB_JOB"}]
  ```
- Steps: `lci run --json --parallel 1` in WSL; read `jobs[].legs[].name` of `caller.yml/c1/*`, `caller.yml/c2/*`.
- Likely cause: `internal/workflow/call.go:477` builds `callerName + " / " + name` from the raw texts, then
  `internal/planner/matrix.go:585` `legName` evaluates the whole text once: `JobNameValue` trims only the ends
  of the whole result (main) and its id fallback needs the whole name to be empty; `cut` is off for a called job
  (comment at `matrix.go:609`: "no GitHub run shows the rule there"; this run shows it). GitHub names each part
  as a normal job name (trim, empty -> id, text over 100 -> 97 + `...`), then joins them with ` / `.
- Duplicates: #204 (closed, name edge cases; its comments cover non-called job names and the caller row) and #37
  (closed, caller matrix values). No issue for the parts of a called job name.

## 4. (main only) (low) Default step name `Run <script>` loses the script's trailing blanks; GitHub and 5b2d0a9 keep them

- OS: both. lci 6a2dd183 (installed) and main 138b83f2. lci 5b2d0a9 matches GitHub (run on Windows with
  `--os-policy all --no-cache`). Severity: low (display; `failures[].step_name` and tools that pair lci steps with
  GitHub's jobs API by name).
- GitHub (ro-min-stepname, https://github.com/sankalphs/lci-difftest/actions/runs/49254622774, matrix ubuntu and
  windows, `shell: bash`): the step `run: "echo s2   "` (no `name:`) is named `Run echo s2   ` (3 trailing blanks).
- Actual: lci 6a2dd183 and main 138b83f2, Windows and WSL: `Run echo s2`. lci 5b2d0a9: `Run echo s2   `.
- Minimal fixture: `ro-min-stepname` (step `s2`)
  ```yaml
  on: push
  jobs:
    j:
      runs-on: ubuntu-latest
      steps:
        - run: "echo s2   "     # GitHub step name: "Run echo s2   "; lci main: "Run echo s2"
  ```
- Steps: in a git repo with only that file, `lci run --json --parallel 1`; read `jobs[].legs[].steps[].name`.
- Likely cause: commit 89ab5cca ("fix(runner): step names as "Set up job" shows them, ...", ADR 0136) added
  `strings.TrimRight(name, " \t")` to `internal/workflow/types.go:357` `FormatStepName` "for every step". GitHub
  trims only an explicit `name:`; the default `Run <script>` name keeps the script's trailing blanks. The trim
  should apply to the `name:` path only. This run contradicts the ADR 0136 statement "The names that GitHub shows
  have no trailing white space" for default names: GitHub keeps them.
- Duplicates: #204 (closed) is the name edge-case issue whose fix (89ab5cca) added the trim. No issue for a
  default step name that loses trailing blanks (searched `step name trailing`, `default step name`,
  `FormatStepName`, `Run trailing spaces` on sankalphs/lci and Sathvikar01/lci).

## Fixtures

| fixture | windows | linux | notes |
|---|---|---|---|
| ro-rn | MATCH (harness); run names differ (run-name trim, #413/#315 comments) | same | 40 run-name files, jobs `if: false` except rn19 |
| ro-jn | names differ (called job names, #204 comment) | same | job names (bytes cut, blanks, typed scalars, numbers), 6 callers |
| ro-sn | MATCH (harness); step names differ (#204, #202 comments) | docker steps (ADR 0002) + names | 33 step names, failing/docker job |
| ro-min-rntrim | MATCH (harness); run names differ (run-name trim) | same | 6 files |
| ro-min-rnctx | ji1/ji2 skipped (plan-time job `if:`); run name (#413/#315 comments) | same | run-name, job name, job if, step name |
| ro-min-jnbytes | names differ (#204 comment) | same | UTF-8 byte cut |
| ro-min-calledname | names differ (called job names) | same | called job names |
| ro-min-stepname | MATCH (harness); step names differ (default-name trim (main only), #204, #202 comments) | same | uses-step name, NBSP, default-name blanks, job.status |
| ro-min-ifctx | rd/ss/acl/ru skipped (plan-time job `if:`) | same | job/step if: on run-time github fields; step if: match |

## Comment candidates

- **#204** (checked on main 6a2dd183 and on a build of main 138b83f2; job names over 100): GitHub cuts a job name
  by UTF-8 bytes, not characters: a name over 100 bytes becomes the longest prefix of at most 97 bytes (at a
  character boundary) + `...`. lci cuts at 100 characters (runes). GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/49254580061 (ro-min-jnbytes; also ro-jn
  https://github.com/sankalphs/lci-difftest/actions/runs/49252977096):

  | job `name:` (text) | GitHub | lci (both hosts; installed, main and 5b2d0a9 builds) |
  |---|---|---|
  | 60 x `é` (60 chars, 120 bytes) | 48 x `é` + `...` | not cut |
  | 20 x `日本` (40 chars, 120 bytes) | 32 chars + `...` | not cut |
  | 98 x `a` + `😀` (99 chars, 102 bytes) | 97 x `a` + `...` | not cut |
  | 96 x `a` + `😀bbbb` (101 chars) | 96 x `a` + `...` (99 chars) | 96 x `a` + `😀...` |
  | 50 x `😀` + `c` | 24 x `😀` + `...` | not cut |
  | default matrix name `jb3 (` + 60 x `é` + `)` | cut to 97 bytes + `...` | not cut |

  Minimal fixture `ro-min-jnbytes`:
  ```yaml
  on: push
  jobs:
    jb1:
      name: "éééééééééééééééééééééééééééééééééééééééééééééééééééééééééééé"   # 60 x é
      runs-on: ubuntu-latest
      steps: [{run: echo "DIFF::jb1=$GITHUB_JOB"}]
  ```
  Steps: `lci run --json --parallel 1`, read `jobs[].legs[].name`. Likely cause: `internal/planner/matrix.go:710`
  `cutJobName` counts `[]rune`; GitHub counts UTF-8 bytes. Severity: low (display, job pairing by name).

- **#204** (checked on main 6a2dd183 and on a build of main 138b83f2; step names): four step-name cases still
  differ on both hosts and on 5b2d0a9. GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49254622774
  (ro-min-stepname; also ro-sn https://github.com/sankalphs/lci-difftest/actions/runs/49252987512 and
  https://github.com/sankalphs/lci-difftest/actions/runs/49252987606):

  | step | GitHub | lci |
  |---|---|---|
  | `uses: actions/checkout@v4` with `name: ''` (also `~`, `${{ '' }}`; also a local action and `docker://`) | `run` | `Run actions/checkout@v4` |
  | `uses: actions/checkout@v4` with `name: bad ${{ fromJSON('{') }}` (also a local action) | `run` + warning `Encountered an error when evaluating display name ...` | `bad ${{ fromJSON('{') }}` (warning made) |
  | `name: "s1 "` (also leading NBSP, U+3000, `\f`, `\v` at the end) | `s1` | `s1 ` |
  | `run: echo "s3 ${{ job.status }}"` (default name) | `Run echo "s3 "` | `Run echo "s3 success"` |

  Workflow (`ro-min-stepname`, matrix ubuntu/windows, `shell: bash`):
  ```yaml
  steps:
    - name: ''
      uses: actions/checkout@v4
    - name: bad ${{ fromJSON('{') }}
      uses: actions/checkout@v4
    - name: "s1 "
      run: echo "DIFF::s1=ok"
    - run: echo "s3 ${{ job.status }}"
  ```
  Likely cause: `internal/workflow/types.go:338` `DisplayName` gives `run` only to a run step with an empty name,
  and `FormatStepName` (`types.go:357`) trims only `" \t"` at the end of a name; the default name's script is
  evaluated with the job status (ADR 0136 sets `JobStatusUnset` only for `name:`). GitHub trims an explicit name
  with .NET white space and gives `run` for every step whose name is empty or fails to evaluate.

- **#202** (checked on main 6a2dd183 and on a build of main 138b83f2): a default step name whose script fails to
  evaluate still shows the raw `${{ }}` text. `run: echo "g ${{ fromJSON('{') }}"` (no `name:`): GitHub names the
  step `run` and adds the warning `Encountered an error when evaluating display name ${{ format('echo "g {0}"',
  fromJSON('{')) }}. ...` (run https://github.com/sankalphs/lci-difftest/actions/runs/49254622774, job `g`; the step
  fails on both). lci: step name and `failures[0].step_name` = `Run echo "g ${{ fromJSON('{') }}"`, no warning.
  Minimal fixture `ro-min-stepname` job `g`:
  ```yaml
  g:
    runs-on: ubuntu-latest
    steps:
      - run: echo "g ${{ fromJSON('{') }}"
  ```
  Likely cause: the default-name path keeps the raw script when its evaluation fails (no `run` fallback and no
  warning, unlike an explicit `name:` since ADR 0136). Severity: low.

- **#413** (checked on main 6a2dd183 and on a build of main 138b83f2): `run-name` sees `github.workspace` (the
  repository root); GitHub evaluates it as null. `run-name: "rc|${{ github.workspace }}|..."` gives `rc||...` on
  GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/49254504212, ro-min-rnctx) and
  `rc|<repo dir>|...` in lci `run_names` (Windows `%TEMP%\...\fx_ro-min-rnctx-...`, WSL `~/difftest-work/...`).
  In the same run-name `github.workflow_ref`, `github.retention_days`, `github.secret_source` and
  `github.ref_protected` are `''` in lci; GitHub gives
  `sankalphs/lci-difftest/.github/workflows/rc.yml@refs/heads/fx/ro-min-rnctx`, `90`, `Actions`, `false`.
  The empty fields are the opposite direction from #413 (lci has `''` where GitHub has a value): lci adds these
  `github` fields (`runner.go:657` `github.Extra`) only at job start, so a plan-time evaluation does not see them
  (#94 fixed them in `run:` only; a job `if:` on them is skipped the same way). Likely cause: `internal/runner/event.go:126` `RunName` evaluates with
  `planner.JobContext` (workspace set, no run-time `github.Extra` fields). Visible in `result.json` `run_names` and a local
  `workflow_run` replay. Severity: low.

- **#315** (checked on main 6a2dd183 and on a build of main 138b83f2): `run-name` is evaluated on GitHub's server
  too, but lci uses the runner rules there: `run-name: "rc ${{ toJSON('a<b>') }}"` gives `"a<b>"` on GitHub
  (run https://github.com/sankalphs/lci-difftest/actions/runs/49254504212; also `toJSON('a<b>&c')` gives
  `"a<b>&c"` in ro-rn rn28, https://github.com/sankalphs/lci-difftest/actions/runs/49252967890) and
  `"a<b>"` in lci `run_names`. Likely cause: `RunName` (`internal/runner/event.go:126`) and the plan check
  `internal/planner/plan.go:280` `runName` do not use `Server(c)` as `legName` does. Severity: low.

## Notes

- Run names are visible in lci only in `result.json` `run_names` (and `workflow_names`) and in a local
  `workflow_run` replay; `lci run --json` output has no run title (xa.md: design).
- GitHub shows U+0085 in a run or step name as `^E` (`rn32^Ex`, `s21^Etail`); lci keeps U+0085. Not reported
  (GitHub display quirk).
- `failures[].step_name` of a step named 29 x `é` + `😀 tail...` is cut to 28 x `é` + `…` (60-byte rule, ADR 0036,
  at a character boundary): valid UTF-8, design.
- docker:// steps: GitHub adds a `Pull alpine:3.20` step and names the step `Run alpine:3.20` (lci the same
  name); lci skips them (`unsupported:docker-action`, ADR 0002).
- The harness `all` runs the Windows and WSL legs at the same time; RO ran `publish`, `win`, `linux`, `gh`,
  `compare` one by one (memory checked before each leg: always > 20 GB free) and the main build with
  `lci run --json --no-cache --parallel 1` in the same clones.
- Created no secrets, variables or environments.
- Logs: `out_ro_1.log` (driver rounds 1 to 3), `out_ro_2.log` (main-build runs and the progress lines of the
  round with the 5b2d0a9 build on Windows). The per-build names of that round were read from `result.json`
  during the session; those files were not kept.

## Checked and matching

- run-name: number/bool/null formatting (`1.5 true  16 1E+21 1E-07 1.23456789012346E+17`), `false`, `0`, typed
  plain scalars `007`/`0x1F`/`True`/`1e3` (GitHub `7`, `31`, `true`, `1000`, same in lci), unicode and emoji, 300-char
  text and expression values (not cut), a newline inside (`rn24\tx\ty`, `rn25\r\nsecond`, `rn23 tail`, a
  `format` with `\n`), a BOM at the start (kept by both), `GITHUB.EVENT_NAME`, payload fields (`head_commit.message`,
  `created`, `forced`, `repository.default_branch`), `github.ref`/`ref_name`/`ref_type`/`repository`/`server_url`/
  `api_url`/`graphql_url`/`workflow`/`run_attempt`, empty results (`${{ '' }}`, `''`, null, unset vars, missing
  payload field) with the workflow name fallback, no run-name (name = workflow name, or the path without `name:`).
- Job names (text): typed scalars `007`, `0x1F`, `True`, `1e3`, `1.50`; NBSP/U+3000/U+2028/U+FEFF/U+0085/`\f` at the
  ends of a text name; `n ${{ 1e21 }} ${{ 1e-7 }} ${{ 123456789012345678 }} ${{ 1.0 }}`; a name with `﻿` +
  expression. Called jobs: no name (`caller / id`), `name: ''` (`caller / id`), caller `${{ '' }}` (caller id),
  caller matrix `MMM (m1) / snone`, 123-char combined name (not cut by either).
- Job `name:` and step `name:` with `github.workflow_ref`, `retention_days`, `secret_source`, `ref_protected`
  (evaluated at run time in lci: match). Job `if: github.workflow_ref != ''` (match).
- Step names: number/bool/null names (`1E+21`, `run`, `true`, `1.23456789012346E+17`, `s 1E-07 1 16`), typed
  scalars (`7`, `31`, `true`, `1000`), U+2028 inside, U+FEFF at the start (kept), default names with leading
  blanks/tabs, a blank first line, a multi-line `format` script, `${{ '' }}` at the start, `steps.<id>.outputs` and
  a GITHUB_ENV value in the script.
- `jws7` (`"jws7 ${{ github.event_name }} "`): GitHub `jws7 push`; lci 6a2dd183 keeps the NBSP, main 138b83f2
  trims it (fixed by 1078238b).

## Ruled out

- `run-name` with `github.event.repository.private`: GitHub `false`, lci `''`: the push payload repository is
  partial in lci (design, BRIEF).
- docker:// steps skipped (ADR 0002).
- The lci caller row of a reusable call (ADR 0136).
- `--job` by display name: not a key by design (ADR 0026); not tested again.
