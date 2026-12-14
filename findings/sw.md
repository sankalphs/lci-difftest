# SW findings: step-level keys and the step environment on main

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Selected fixtures
were also run with a build of source main 138b83f2 (Windows and WSL, built in a scratch clone, deleted after).

Method: fixtures `sw-*`, matrix ubuntu-latest + windows-latest, one job or leg per case, a final `if: always()` step
prints `steps.<id>.outcome/conclusion`, `job.status` and the values as `DIFF::` markers. A sequential driver
(publish, lci Windows, lci WSL, one lci run at a time, `--parallel 1`, then GitHub, then compare) and a second
driver for the 138b83f2 build. Files that GitHub refuses at startup were put one case per workflow file; for each
fixture the number of refused files on GitHub was compared with lci's "N invalid workflow file(s)" and the jobs of
the remaining files (all equal). Logs: `out_sw_1.log` to `out_sw_N.log`.

Result: no new lci bug in this area on main 6a2dd183 or on a 138b83f2 build. Every difference was a closed issue
fixed after the build (#628), a known design gap (ADR 0032/0085/0117/0138, already in a #58 comment) or a host
environment difference. 18 fixtures, about 30 workflow files, both OSes.

## Fixtures

| fixture | GitHub run | windows | linux |
|---|---|---|---|
| sw-coe | 49219888177 | MATCH | MATCH |
| sw-tmo | 49219899717 (+5 one-case files) | MATCH | MATCH |
| sw-tmo2 | 49221853614 | MATCH | MATCH |
| sw-env | 49219906223, 49219904722 (both refused) | refused as on GitHub | refused as on GitHub |
| sw-env3 | 49221861356 | MSYSTEM diff only (environment) | MATCH |
| sw-env2 | 49221871740 (+2 refused files) | MATCH | MATCH |
| sw-wd | 49219913194 | `/tmp` diff (host has C:\tmp: environment) | MATCH |
| sw-wd2 | 49222601378 (+1 refused file) | MSYSTEM/home diffs only (environment) | MATCH |
| sw-dv | 49219921215 | known (#58 comment, ADR 0032/0138) | known |
| sw-ids | 49219942352 (+8 refused files) | MATCH | MATCH |
| sw-skeys | 49221881705, 49221881704, 49221881712, 49221881703, 49221881729; refused: 49221878548, 49221880063, 49221877181, 49221875727 | MATCH | MATCH |
| sw-selfenv | 49222606659 | MATCH | MATCH |
| sw-misc | 49222822523 | MATCH | MATCH |
| sw-coe2 | 49222828751 | #628 only (fixed on 138b83f2: MATCH) | #628 only (138b83f2: MATCH) |
| sw-comp | 49225496576 | MATCH | MATCH |
| sw-envcase | 49225503525 | toJSON(env) key order only (design) | toJSON(env) key order only (design) |
| sw-min-envorder | 49225717752 | MATCH | MATCH |
| sw-tmo3 | 49225897734 | MATCH | MATCH |
| 138b83f2 build: every fixture above except sw-env | (same runs) | same verdicts as 6a2dd183 (sw-coe2 #628 case now MATCH) | same |

## Comment candidates

None. (`toJSON(env)` key order was checked against #65: `env.*` order is fixed on main; the toJSON order is
ADR 0117 design. GITHUB_RETENTION_DAYS is already in the 2026-12-13 comment on #58.)

## Notes

- 138b83f2 build: all 17 fixtures (all but the refused sw-env) gave the same verdicts as 6a2dd183, sw-coe2's #628
  case now matches. This covers 5f35c0a1 (continue-on-error own outputs: sw-coe2), 6ca41090 (Windows Ctrl-Break
  at a step stop: sw-tmo, sw-tmo3), a567e558/a62551bd (RUNNER_TEMP: sw-dv, sw-comp) and 50734ab1 (`__` ids:
  sw-ids). 9e91f217 (drive-relative working-directory, #631) was not tested: its result is host data.
- Step timeouts (sw-tmo3): a bash step with a background `sleep 200 &` ends within 90 s on both; python, pwsh and
  cmd steps time out as failure/success with continue-on-error.
- First fixtures `sw-env` (job `env:` reading `env.X` and `${{ 0.1 + 0.2 }}`) and the `realc`/`inner` jobs of
  `sw-tmo` (no checkout) had fixture errors; `sw-env3` and `sw-tmo2` are the fixed copies.

## Checked and matching

- Step `continue-on-error` from matrix (bool true, string 'true', 1, 0, 'false', missing, '', 'abc'), workflow env
  string, steps output string, `fromJSON('true')`, own step `env:`, comparisons. GitHub accepts only a Boolean;
  every non-Boolean is "false" with the step failed; lci the same. A passing step with a non-Boolean value passes.
- What `continue-on-error` sees at evaluation time (sw-coe2): `job.status` is still `success`, own outcome and
  conclusion are null, own `env:` is visible, a `GITHUB_ENV` line that the failing step wrote is visible,
  `contains(steps.*.outcome, 'failure')` is false, `toJSON(steps)` is not `{}`. lci matches (own outputs: #628).
- Step `timeout-minutes`: `0.05`, `${{ 0.05 }}`, matrix 0.05 (no timeout: whole minutes), 0, -1, `${{ null }}`,
  `${{ true }}`, `${{ env.X }}` string, `${{ fromJSON('x') }}` (all run, no timeout); `'1'` and `${{ '1' }}`
  refused at load; 1 and 1.9 (1 minute) time out: outcome failure, conclusion success with continue-on-error;
  a local composite `uses:` step with `timeout-minutes: 1`; a step timeout over the job timeout (job timeout
  wins: step cancelled/cancelled, next step skipped, `if: always()` step runs, job cancelled); `timeout-minutes`
  inside a composite action step; after a step timeout without continue-on-error: `failure()` runs,
  `cancelled()` skipped, `success()` skipped, job.status failure.
- Step `env:` precedence (workflow < job < GITHUB_ENV < step), a step env value that reads `env.X` of the same
  step (empty; reads the job value), `steps.*.outputs` in env, env values 1.0, true, null, 010, 0x1F, 1e3, .5, ~,
  block scalar, -0, 0o17, TRUE, 1.50, '', .inf, `${{ 1.0 }}`, `${{ null }}`, `${{ true }}`, `${{ 1e21 }}`,
  20-digit int, +12, 1_000, names with `-` and `.`, blanks, `=`, quotes, `$HOME`, `%PATH%` (also in cmd),
  backslashes, non-ASCII, tab, CRLF. Case-variant names: one `env:` mapping with `FOO` and `foo` is refused
  ("'foo' is already defined") as on GitHub; across levels on Linux and Windows the values match.
- Job-level `env:` reading `env.X` and `${{ 1 + 2 }}` are refused at load as on GitHub.
- Step keys that see the step's own `env:` (sw-selfenv): `if:`, `continue-on-error`, `working-directory`,
  `name:`, `with:` (GitHub: all of them); composite inner steps the same.
- `working-directory`: defaults.run (literal and `${{ env.X }}` at job level), step override, expression with
  `..`, `../`, `./a/./b/`, `${{ github.workspace }}/x`, cmd/pwsh/python shells, missing dir and file-as-dir
  (step fails), `a/../missing/../b`, backslash on Linux (fails), `.\sub` and `SUB2` on Windows, trailing `//`,
  `~/` and `$RUNNER_TEMP` (literal, fail), dirs with a space, `ü`, `&` and `%` (bash, cmd, pwsh), a dir made by
  an earlier step, `${{ runner.temp }}`; workflow-level `defaults.run.working-directory: ${{ env.X }}` refused.
- `uses:` with `working-directory:`, `uses:` with `shell:`, `uses:` + `run:` and `continue-on-error: 'true'`
  refused at load; env keys `A=B` and `A B` set as written; bad env/working-directory expressions fail the step.
- A step `if: false` with bad `timeout-minutes`/`continue-on-error`/`working-directory`/`env` expressions fails
  the job on GitHub; lci the same.
- Step ids: `_x`, `a-b`, 99 chars, `A1` (read as `steps.a1`) valid; `1abc`, `äbc`, `a٣b`, `Foo`+`foo`, 100 chars,
  `123`, `a.b`, `-ab` refused on both.
- Composite action (sw-comp, GitHub values): inner step `env:` wins over the caller step `env:`, the next inner
  step sees the caller value; no `INPUT_*` variables in composite steps; GITHUB_ACTION_PATH = action dir,
  GITHUB_ACTION_REPOSITORY/REF set and empty; a GITHUB_ENV line of an inner step is seen by the next inner step and
  after the action; each inner step gets its own GITHUB_STEP_SUMMARY/OUTPUT/ENV file; `outputs.*.value` reads the
  caller step `env`.
- Windows env names that differ only in case across workflow/job/GITHUB_ENV/step (sw-envcase): the process
  names, values and `env.X` lookups match on both OSes; `env.*` keeps declaration order (sw-min-envorder).
- Failing step `name:` expression: step named `run` with a warning on both.
- `GITHUB_ACTION` / `github.action` for steps with and without id and inside composite actions.
- Default variables: CI, GITHUB_ACTIONS, RUNNER_ARCH, RUNNER_OS, GITHUB_RUN_ATTEMPT, GITHUB_REF_PROTECTED,
  GITHUB_REF_TYPE/NAME, file-command paths (exist, empty, under RUNNER_TEMP, name prefix), RUNNER_WORKSPACE =
  parent of the workspace, GITHUB_WORKFLOW_REF shape, GITHUB_WORKFLOW_SHA = GITHUB_SHA; which names a step
  `env:` or `GITHUB_ENV` can override (all runner names that lci sets).

## Ruled out

- `toJSON(env)` writes the names sorted in lci; GitHub keeps insertion order (workflow, job, GITHUB_ENV, step).
  ADR 0117 documents it: "`toJSON` of a context still sorts its keys." `join(env.*, ',')` keeps GitHub's order.

- Windows `working-directory: /tmp`: GitHub fails (no `\tmp` on the runner's drive). lci maps a rooted path
  without a drive to its current drive (`joinWorkDir`, internal/runner/step.go:1208, #90); the clone is on C: and
  `C:\tmp` exists on this host, so the step runs. Host data, not a bug.
- Windows Git bash PATH head `/mingw64/bin` vs `/ucrt64/bin`: host Git 2.55 vs GitHub Git 2.56.1 (BRIEF).
- sw-dv: GITHUB_RETENTION_DAYS unset (already in a comment on #58 on main 6a2dd183); GITHUB_ACTOR,
  GITHUB_TRIGGERING_ACTOR, GITHUB_ACTOR_ID, GITHUB_REPOSITORY_ID, GITHUB_REPOSITORY_OWNER_ID unset without
  `--hosted` (ADR 0032/0085, listed in the #58 comment); ImageOS/ImageVersion only with `--hosted` (ADR 0138).
