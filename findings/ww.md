# WW findings: workflow commands on stdout (effects and annotations)

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL same commit 5b2d0a9. Every finding below also holds on lci main
(eb984809): the code paths named are unchanged there.

Method: fixture `fixtures/ww-cmds2` (branch fx/ww-cmds2) with planted bugs (a configure step that relies on
`::set-env` without the flag, a linter with 60 annotations in one job), a passing job, and jobs for gaps not in
the o.md / xj.md / ym.md / wd.md "Checked" lists: `ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS` value forms and
sources, flag changes by `::set-env` inside the same step, stop tokens that are command names, the empty stop
token with the flag, a masked stop token, set-env/add-path/save-state from composite and node actions (main and
post), and annotation line/column rules not yet covered. Runner source read: actions/runner
`src/Runner.Worker/ActionCommandManager.cs` (main) and `src/Runner.Sdk/Util/StringUtil.cs`. Each finding has a
minimal fixture with a GitHub run.

## 1. `ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS`: lci accepts only `true` (trimmed); GitHub accepts `1`, `$true`, `true` in any case, and refuses ` true` / `true `

- OS: both. Severity: medium (a workflow that opts in with `1` is green on GitHub, red in lci; ` true` the other way).
- Minimal fixture `fixtures/ww-min-stopflag`:
  ```yaml
  on: push
  jobs:
    t:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      defaults: {run: {shell: bash}}
      steps:
        - id: one
          continue-on-error: true
          env: {ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS: '1'}     # also '$true'; ' true' for the reverse
          run: |
            echo "::stop-commands::pause-logging"
            echo "a=1" >> "$GITHUB_OUTPUT"
            echo "::pause-logging::"
        - if: always()
          run: echo "DIFF::one=${{ steps.one.outcome }}"
  ```
- Reproduce: `python harness/difftest.py all ww-min-stopflag`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/48023448928, both legs): `one=success`,
  `dollar=success` (`$true`), `spaced=failure` (` true`).
- Actual (lci, Windows and WSL): `one=failure`, `dollar=failure`, `spaced=success`; lci logs "You cannot use a
  endToken that is an empty string, the string 'pause-logging', ...".
- More evidence (`fixtures/ww-cmds2`, run https://github.com/sankalphs/lci-difftest/actions/runs/48022884111, job
  `stoptok`): `TRUE`, `True`, `${{ true }}` match (accepted); `true ` (trailing blank) is refused on GitHub, accepted in
  lci; `yes`, `0` refused on both. The same `1` from job `env:` (job `stoptokjob`) and from `GITHUB_ENV` of an earlier
  step (`g_env1`) differ the same way.
- Likely cause: the runner reads this flag with `StringUtil.ConvertToBoolean` (`1`/`true`/`$true` after
  `ToLowerInvariant`, no trim; ActionCommandManager.cs `ValidateStopToken`), but `ACTIONS_ALLOW_UNSECURE_COMMANDS`
  with `bool.TryParse` (trims, refuses `1`). lci uses one helper for both: `envTrue`
  (internal/runner/step.go:443-450 at 5b2d0a9: `strings.EqualFold(strings.TrimSpace(v), "true")`), called at
  step.go:439. `ACTIONS_ALLOW_UNSECURE_COMMANDS` is right as it is (ym: ` True ` accepted, `1` refused).
- Duplicates: none (`STOPCOMMAND`, `unsecure`, `stop-commands`, `stop token` on sankalphs/lci and Sathvikar01/lci).
  Related: #97 (refused tokens), #360 (flag key case), Sathvikar01/lci#596 (closed; stop state per step and empty
  token without the flag, not the flag values).

## 2. A `::set-env` of `ACTIONS_ALLOW_UNSECURE_COMMANDS` or `ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS` takes effect at once on GitHub (same step); lci reads both flags once at step start

- OS: both. Severity: medium (low frequency; but lci applies env/PATH that GitHub refuses, and fails a step that
  GitHub passes).
- Minimal fixture `fixtures/ww-min-sameflag`:
  ```yaml
  on: push
  jobs:
    t:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      defaults: {run: {shell: bash}}
      steps:
        - id: off
          continue-on-error: true
          env: {ACTIONS_ALLOW_UNSECURE_COMMANDS: 'true'}
          run: |
            echo "::set-env name=WW_A::a1"
            echo "::set-env name=ACTIONS_ALLOW_UNSECURE_COMMANDS::false"
            echo "::set-env name=WW_B::b1"
        - id: on
          continue-on-error: true
          env: {ACTIONS_ALLOW_UNSECURE_COMMANDS: 'true'}
          run: |
            echo "::set-env name=ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS::true"
            echo "::stop-commands::pause-logging"
            echo "::pause-logging::"
        - if: always()
          run: |
            echo "DIFF::off=${{ steps.off.outcome }}"
            echo "DIFF::on=${{ steps.on.outcome }}"
            echo "DIFF::WW_A=${WW_A-unset}"
            echo "DIFF::WW_B=${WW_B-unset}"
  ```
- Reproduce: `python harness/difftest.py all ww-min-sameflag`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/48023457080, both legs): `off=failure`
  ("The `set-env` command is disabled" for `WW_B`), `WW_A=a1`, `WW_B=unset`; `on=success` (the stop token is
  accepted in the same step).
- Actual (lci, Windows and WSL): `off=success`, `WW_B=b1`; `on=failure` (token refused). In `ww-cmds2` job
  `samestep` an `::add-path::` after the flag change is applied too (`path_ww=["/wwp-u-off"]`, GitHub `[]`).
- Likely cause: the runner's set-env handler calls `context.SetEnvContext(name, value)`, which updates the step's
  `env` context, and the set-env / add-path / stop-commands handlers read the flag from that context for each
  command (ActionCommandManager.cs `SetEnvCommandExtension`, `AddPathCommandExtension`, `ValidateStopToken`). lci sets
  `out.unsecure` / `out.unsecureStop` once in `setUnsecure` (internal/runner/step.go:434-439) and never updates them
  when `case "set-env"` (internal/runner/output.go:370-383) sets one of the two names.
- Duplicates: none found. A `GITHUB_ENV` write of the flag in the same step matches (not applied until the step
  ends, on both: `u_file_same` in ww-cmds2).

## 3. With `ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS=true`, `::stop-commands::` with an empty token stops commands for the rest of the step on GitHub; lci keeps processing them

- OS: both. Severity: low-medium (opt-in flag; lci sets outputs and annotations GitHub never sees).
- Minimal fixture `fixtures/ww-min-stopempty`:
  ```yaml
  on: push
  jobs:
    t:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      defaults: {run: {shell: bash}}
      env: {ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS: 'true'}
      steps:
        - id: e
          run: |
            echo "::stop-commands::"
            echo "::set-output name=a::1"
            echo "::warning::ww-after-empty-stop"
        - id: next
          run: echo "::set-output name=b::1"
        - if: always()
          run: |
            echo "DIFF::e=${{ steps.e.outcome }}"
            echo "DIFF::a=${{ steps.e.outputs.a }}"
            echo "DIFF::b=${{ steps.next.outputs.b }}"
  ```
- Reproduce: `python harness/difftest.py all ww-min-stopempty`; `python findings/o_annot_cmp.py ww-min-stopempty`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/48023465577, both legs): `e=success`,
  `a=` (empty), no `ww-after-empty-stop` annotation; the next step works again (`b=1`).
- Actual (lci, Windows and WSL): `a=1` and a `warning` annotation `ww-after-empty-stop`.
- Likely cause: the runner sets `_stopProcessCommand = true` with `_stopToken = ""`, and the resume check needs a
  non-empty token, so nothing resumes it in that step. lci keeps the stop state as the token string
  (`*o.stop = tok`, internal/runner/output.go:348) and treats `""` as "not stopped" (output.go:313, 423, 507).
- Duplicates: none. #97 is the refused-token case (no flag); #234 is stop state across steps;
  Sathvikar01/lci#596 (closed) covers an empty token without the flag.

## 4. (low) A stop token that is a command name (accepted with the flag) unregisters that command after the resume on GitHub; lci keeps it

- OS: both. Severity: low (needs the unsecure stop-token flag).
- Minimal fixture `fixtures/ww-min-unreg`:
  ```yaml
  on: push
  jobs:
    t:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      defaults: {run: {shell: bash}}
      env: {ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS: 'true'}
      steps:
        - id: so
          continue-on-error: true
          run: |
            echo "::stop-commands::set-output"
            echo "::set-output name=a::1"     # resumes (it is the token)
            echo "::set-output name=b::1"     # GitHub: no longer a command
        - id: so_next
          run: echo "::set-output name=c::1"
        - id: wa
          run: |
            echo "::stop-commands::error"
            echo "::error::ww-resume"
            echo "::error::ww-unreg-after"
        - if: always()
          run: |
            echo "DIFF::a=${{ steps.so.outputs.a }}"
            echo "DIFF::b=${{ steps.so.outputs.b }}"
            echo "DIFF::c=${{ steps.so_next.outputs.c }}"
  ```
- Reproduce: `python harness/difftest.py all ww-min-unreg`; `python findings/o_annot_cmp.py ww-min-unreg`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/48023472309, both legs): `a=`, `b=`
  (empty), `c=1` (the next step works again); no `error` annotation `ww-unreg-after`.
- Actual (lci, Windows and WSL): `b=1`; an `error` annotation `ww-unreg-after`. In `ww-cmds2` (`unreg`, `r_so`) a
  `::set-output::x` line after the resume fails the step in lci ("Required field 'name' is missing"); GitHub ignores
  it (`success`).
- The command is resumed, not left stopped: in `ww-cmds2` step `r_warn` (`::stop-commands::warning`, resume with
  `::warning::...`, then `::set-output name=b::1`, then `::warning::ww-unreg-after-warning`) GitHub gives `b=1` and no
  annotation for the last warning; lci gives `b=1` and the annotation. The next steps (`r_so_next`, `r_warn_next`,
  `so_next`) process `set-output` and `warning` again on GitHub (`c=1`, annotation `ww-plain-after-warn`).
- Likely cause: the runner adds the token to `_registeredCommands` on stop and removes it on resume
  (ActionCommandManager.cs `TryProcessCommand`: `_registeredCommands.Remove(_stopToken)`); when the token is a
  command name this removes the real command for the rest of the step. lci has fixed command tables
  (`workflowCommands`, internal/runner/output.go:406-409) and resumes without changing them (output.go:313-319).
- Duplicates: none. Related: Sathvikar01/lci#596 (closed, stop-token handling).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| ww-cmds (YAML step-id clash `v_TRUE`/`v_True`, refused on both; renamed) | - | - | (no jobs) |
| ww-cmds2 | findings 1-4 + #97 (refused tokens keep a/b) + exit-code noise; annotations: #203 (lint 60 vs 50), #99, finding 3/4 annotations, comment #244 | same | 48022884111 |
| ww-min-stopflag | 3 diffs (finding 1) + exit-code noise | same | 48023448928 |
| ww-min-sameflag | 3 diffs (finding 2) + exit-code noise | same | 48023457080 |
| ww-min-stopempty | 1 diff + 1 annotation (finding 3) | same | 48023465577 |
| ww-min-unreg | 1 diff + 1 annotation (finding 4) | same | 48023472309 |
| ww-cmds3 | 3 diffs (comment #360) + exit-code noise | exit-code noise only (k_stop_lower refused on both) | 48023639511 |

## Comment candidates

- **#360** (flag key case, Windows): the same holds for `ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS`. Step env
  `actions_allow_unsecure_stopcommand_tokens: 'true'` + `::stop-commands::pause-logging`: GitHub Windows `success`,
  lci Windows `failure` (Linux: refused on both). And with finding 2: `::set-env name=actions_allow_unsecure_commands::false`
  then `::set-env name=WW_K1::k1` in one step: GitHub Windows refuses `WW_K1` (step `failure`, env context ignores
  key case), lci Windows sets it. `fixtures/ww-cmds3` job `keycase`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48023639511. Root: `envTrue` compares `k == name`
  (internal/runner/step.go:445).

- **#244** (annotation int32 line): `line=` with a leading Unicode blank (` 3`, `　3`) gives no line on
  GitHub (`start_line` 0); lci gives line 3 (`annotationRange` uses `strings.TrimSpace`, internal/runner/annotation.go:101-103).
  A trailing NBSP (`3 `) gives 3 on both. ww-cmds2 job `ann`, run 48022884111, both legs. Low. Another root
  than #244's int32 range (Unicode `TrimSpace` before `Atoi`); a separate low issue is also fine.
- **#203** (annotation caps): seen again with the planted linter (`lint`: 60 in lci result.json, 50 on GitHub).

## Notes

- Not tested: stop state across composite inner steps and from node `main` to `post` (likely the #234 root);
  workflow-level `env:` as a flag source (job `env:` and GITHUB_ENV were tested); a real repository secret as the stop
  token (`::add-mask::` was used; no secret made). `::echo::` and `::debug::` (log only, xj/#241).

- Planted bugs: `build` relies on `::set-env name=APP_MODE::release` without the flag: red on both (set-env refused,
  then `app.py` exits 3). `lint` emits 30 annotations per step in 2 steps and fails: red on both.
- After a stop token of more than 6 characters, GitHub masks it in its own later messages for the job (the
  deprecation warning reads "The `***` command is deprecated" after `::stop-commands::set-output`). lci masks it too.
- The first fixture had the step ids `v_TRUE` and `v_True`: GitHub and lci both refuse the file (ids ignore case).

## Checked and matching

- Stop-token flag (GitHub values, lci the same): `TRUE`, `True`, `${{ true }}` accepted (`success|{"b"="1"}`, `a`
  not set while stopped); `yes`, `0` refused (`failure`); step `env: no` over a job `1` refused (`failure`). The refused
  ones differ only by #97.
- A masked stop token (`::add-mask::wwtok1234567` then stop/resume with it): `success|{"b"="1"}` on both.
- `samestep` controls: a step without step env after `u_off` (flag `false` from set-env): `::set-env name=WW_C` refused
  on both (`failure`, `WW_C` unset); `WW_A=a1` (set before the flag change) on both; `u_file_same` (flag `false` written
  to GITHUB_ENV, then set-env in the same step): `success`, `WW_D=d1` on both.
- Stop state after the step: `e_2` after the empty-token step works again on both (`c=1`).
- Annotations: `endColumn` alone (col = endColumn), `endLine` + `col` without `line`, `line != endLine` with
  columns (columns dropped), `endColumn < col`, `endLine=03` and `endLine= 3` (string compare: columns dropped),
  single point `line=endLine, col=endColumn`: same ranges on both.
- Node action (node24, local): `::set-output`, `::save-state` (read as `STATE_st` in post), `::set-env` and
  `::add-path` with the flag on the `uses:` step env (post sees the flag too); without the flag main and post
  set-env refused, step `failure`, job still green: same on both.
- Composite with an invalid `action.yml` (plain scalar with `:: ` in `description`): refused on both (lci gives no
  annotation, #99).
- A `GITHUB_ENV` write of the flag inside the same step: not used by that step on both.
- Stop token as a secret for later jobs (ww-cmds3 `tokmask`/`tokread`): after `::stop-commands::wwstoptok9`, a job
  output equal to the token or holding it is dropped on both (`o_tok=`, `o_part=`), a plain one passes; the step
  output prints as `***` in the same job on both.
- Composite (ww-cmds3 `comp`): inner step set-env with the flag only on the outer `uses:` env (applied), with the flag
  in inner `env:` (applied); an inner `::set-env name=ACTIONS_ALLOW_UNSECURE_COMMANDS::false` does not stop a later
  inner step or a later job step whose own scope has the flag `true` (`WW_CMP4`, `WW_AFTER` set on both).

## Ruled out

- `failing exit codes GitHub=[] lci=[1]`: steps failed by a refused command; harness noise (d.md:155).
- Refused stop tokens keep `a`/`b` outputs in lci: #97.
- Missing runner-made annotations (deprecation, "Unable to process command", "Failed to load"): #99.
