# VS: local composite actions (nesting, status, data flow)

lci 5b2d0a9 (Windows and WSL Ubuntu-26.04). File:line references are for 5b2d0a9 (main 554ce550 in parentheses). Fixtures: `fixtures/vs-*`, branches `fx/vs-*`. All runs with `--parallel 1`.

## 1. (low) Composite outputs.*.value sees the action's own github.action_path; GitHub uses the caller's (null at job level, the parent action's path when nested)

- OS: both. lci 5b2d0a9 (Windows and WSL). Severity: low (an output that forwards or tests `github.action_path` differs).
- Minimal fixture `fixtures/vs-min-outctx`:

```yaml
# actions/o/action.yml
name: o
outputs:
  ap_set:
    value: ${{ github.action_path != '' }}
  ap_null:
    value: ${{ github.action_path == null }}
  in_step:
    value: ${{ steps.s.outputs.ap_set }}
runs:
  using: composite
  steps:
    - id: s
      shell: bash
      run: echo "ap_set=${{ github.action_path != '' }}" >> "$GITHUB_OUTPUT"
# workflow (matrix ubuntu-latest, windows-latest)
      - uses: actions/checkout@v4
      - id: o
        uses: ./actions/o
      - run: echo "${{ steps.o.outputs.ap_set }} ${{ steps.o.outputs.ap_null }} ${{ steps.o.outputs.in_step }}"
```

- Reproduce: `python harness/difftest.py all vs-min-outctx`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/48111288027, both OSes): `ap_set=false`, `ap_null=true`, `in_step=true`. When the runner evaluates the outputs, `github.action_path` is null (the inner steps see the path).
- Actual (lci, Windows and WSL): `ap_set=true`, `ap_null=false`, `in_step=true`.
- Also seen in `vs-data` (output `o6`, https://github.com/sankalphs/lci-difftest/actions/runs/48110741488).
- Nested case, `fixtures/vs-min-outctx2` (https://github.com/sankalphs/lci-difftest/actions/runs/48113189569, both OSes): job -> `./actions/o` -> `./actions/o2`. Outputs of `o`: GitHub `toJSON(github.action_path) == 'null'` true, `== '""'` false (null, not empty), `endsWith(github.action_path, 'o')` false; lci false/false/true. Outputs of the nested `o2` (forwarded): GitHub `endsWith(github.action_path, 'actions/o')` true and `endsWith(..., 'o2')` false (the parent's path); lci the reverse (`o2`). Inner steps of `o2` see `o2` on both. So GitHub evaluates `outputs.*.value` in the calling step's github context.
- Likely cause: `internal/runner/action.go:332` (main: 351) (`composite`): `oc := cc` keeps `cc.Github.ActionPath = fr.path` (set at line 256, main: 266) when the outputs are interpolated. The caller's value (`saveCtx.Github.ActionPath`: empty/null at job level, the parent frame's path when nested) should be used.
- Duplicate check: searched `github.action_path`, `outputs value context`, `composite outputs github` on sankalphs/lci and Sathvikar01/lci. Related, not the same: #63 (path form), #233 (env in outputs), #249 (output without value).

## 2. Step if: and env: read github.action_repository/action_ref of the step itself (or ''); GitHub reads the values of the previous step (step skipped in lci)

- OS: both. lci 5b2d0a9. Severity: low-medium (an `if:` gate on `github.action_repository` skips a step that GitHub runs; `env:` values differ).
- Second minimal fixture `fixtures/vs-min-envwith2` (GitHub https://github.com/sankalphs/lci-difftest/actions/runs/48111803218, both OSes):

```yaml
      - uses: actions/checkout@v4
      - env:
          E_REPO: ${{ github.action_repository }}
        run: echo "env=$E_REPO script=${{ github.action_repository }}"
        # GitHub: env=actions/checkout script=   lci: env= script=
      - uses: actions/github-script@v8
        with: { github-token: dummy-not-used, script: "console.log('one')" }
      - if: github.action_repository == 'actions/github-script'
        run: echo "DIFF::run_if_prev=yes"
        # GitHub: runs (success)   lci: skipped (skip:if-false)
```

  The `run:` script itself sees `''` on both. So on GitHub the step `if:` and `env:` see the `github.action_repository`/`action_ref` left by the step before; the runner sets the step's own values (empty for run steps, the repository for action steps) only after `if:` and `env:`, before `with:` and the script.
- Minimal fixture `fixtures/vs-min-envwith` (`.lci.yml`: `remote_actions: true`):

```yaml
# workflow (matrix ubuntu-latest, windows-latest)
      - uses: actions/checkout@v4
      - uses: actions/github-script@v8
        env:
          E_REPO: ${{ github.action_repository }}
          E_REF: ${{ github.action_ref }}
        with:
          github-token: dummy-not-used
          script: |
            console.log(`env=${process.env.E_REPO}@${process.env.E_REF}`);
            console.log(`with=${{ github.action_repository }}@${{ github.action_ref }}`);
      - uses: ./actions/w   # composite whose first step is the same github-script step
```

- Reproduce: `python harness/difftest.py all vs-min-envwith`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/48111274238, both OSes): job step: `env=actions/checkout@v4` (the previous step's action), `with=actions/github-script@v8`. Inside the composite (previous step is the local composite step): `env=@` (empty), `with=actions/github-script@v8`.
- Actual (lci, Windows and WSL): `env=actions/github-script@v8` in both places; `with:` matches.
- Also seen in `vs-nest` (`gs_with`, run https://github.com/sankalphs/lci-difftest/actions/runs/48110721368).
- Likely cause: `internal/runner/step.go:662` (main: 683) (`stepEnvIn`) sets `ActionRepository`/`ActionRef` from `s.Uses` on a per-step copy before `evalEnv(s.Env, ...)` at line 673 (main: 691), and the leg context never keeps them, so a later step's `if:` reads `''`. GitHub keeps the last values in the job's github context and sets the step's own values only after `if:` and `env:` (as for `github.env`/`github.path`, #59).
- Duplicate check: searched `action_repository`, `action_ref` on sankalphs/lci and Sathvikar01/lci: #413 (job-level keys, different), #58. Closest: Sathvikar01/lci#210 (closed, "Action inputs cannot read github.action_repository or github.action_ref"): its fix sets the values before the `with:` inputs (correct, matches GitHub) but also before the step `env:` (the code comment at the line above names Sathvikar01/lci#210, `internal/runner/identity_test.go` tests `with:` and `name:` only). This finding is the other side of that rule: `if:` and `env:` must still see the previous step's values. Not filed before.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| vs-nest (5-level chain, same composite 4x incl. `./actions/l1/../count`, composite -> local JS (pre/main/post) + github-script) | 40 diffs: #33, #63, #64, #58-comment noise; `gs_with` (finding 2) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48110721368 |
| vs-status (status functions in `run:`) | refused at load on both (GitHub 0 jobs, lci `config.workflow_invalid`): MATCH | same | https://github.com/sankalphs/lci-difftest/actions/runs/48110731720 |
| vs-data (inputs defaults, env layers, GITHUB_ENV/PATH, outputs, working-directory, dynamic shell, missing shell) | 2 diffs: `d_o6` (finding 1), `noshell_first_ran` (comment #404) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48110741488 |
| vs-status2 (inner status functions after inner failure, after an outer failure, inner/nested continue-on-error, 4-level failure chain with continue-on-error at level 2) | MATCH (exit-code noise only, #494) | MATCH (same) | https://github.com/sankalphs/lci-difftest/actions/runs/48111259716 |
| vs-min-outctx | finding 1 | finding 1 | https://github.com/sankalphs/lci-difftest/actions/runs/48111288027 |
| vs-min-envwith | finding 2 | finding 2 | https://github.com/sankalphs/lci-difftest/actions/runs/48111274238 |
| vs-min-envwith2 | finding 2 (`if:` skip, run-step `env:`) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48111803218 |
| vs-min-noshell | comment #404 | same | https://github.com/sankalphs/lci-difftest/actions/runs/48111297048 |
| vs-misc (`github.action_status`, undeclared `with:` key, `env` in a nested input default) | MATCH (inner action refused at load on both; later steps skipped) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48111814189 |
| vs-misc2 (vs-misc without the bad default; self-recursion with an `if:` guard) | MATCH (exit-code noise, #494) | MATCH (same) | https://github.com/sankalphs/lci-difftest/actions/runs/48113176865 |
| vs-min-outctx2 (finding 1: null vs empty, nested outputs) | finding 1 | finding 1 | https://github.com/sankalphs/lci-difftest/actions/runs/48113189569 |
| vs-defs (16 input defaults, one per action) | 2 diffs: #272 (`github.token`), #94 (`job.container`) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48112145549 |

## Comment candidates

- **#404** (action.yml validated at load on GitHub): also a composite `run:` step without `shell:`. GitHub fails the composite step at load (`action.yml (Line: 7, Col: 7): Required property is missing: shell`, `Failed to load .../action.yml`) and runs no inner step. lci runs the inner steps before the bad step (`noshell_first_ran=yes`), then fails the step. Step outcome matches (failure). Fixture `vs-data` (action `noshell`), run https://github.com/sankalphs/lci-difftest/actions/runs/48110741488; minimal `vs-min-noshell`. Cause: `internal/runner/action.go:310` (main: 324) (`planner.ActionStep` is called per step inside the loop, so validation is lazy).

- **#64** (node action in a composite gets no `GITHUB_ACTION_PATH`): the same holds for a remote node action. `actions/github-script@v8` inside a local composite gets the composite's path on GitHub (`gs_ap=mix`), lci leaves it unset. Fixture `vs-nest` (action `mix`), run https://github.com/sankalphs/lci-difftest/actions/runs/48110721368.

## Notes

- GitHub `GITHUB_ACTION`/`github.action` inside nested composites: every inner step at every level gets the id of the job step (`deep`), or `__self`/`__self_2` for a job step without id (the step log shows `id=o.__run`, `o.__self` as the internal ids). This is more data for #33 part B; no new issue.
- A composite used 4 times in one job, and via `./actions/l1/../count`, behaves the same on both (outputs, env order).
- lci refuses status functions in a workflow `run:` expression at load (`Unknown Function Call success`), as GitHub does (0 jobs).
- Exit-code lists differ for failed inner composite steps (GitHub logs `exit code N`, lci none): #494.
- Not tested: step summary content (not in logs; only per-step file and size checked), inner `timeout-minutes`, `cancelled()` after a real cancel/timeout (#217, #533 cover it), remote composite actions.
- No secrets, variables or environments were created. No `--isolate` runs (no lci-slots entries).

## Checked and matching

vs-status2 (both OS):
- Inner steps after an inner failure: default `if:` skipped; `success()`, `cancelled()` skipped; `failure()`, `always()`, `!cancelled()`, `success() || failure()`, `failure() && steps.f.outcome == 'failure'` run; `always() && job.status == 'failure'` and an `if:` without status function (`steps.f.conclusion == 'failure'`) skipped. `job.status` inside stays `success` after an inner failure (parent job status). Composite step outcome/conclusion with outer `continue-on-error` (`failure|success`), outputs from steps before, from the failed step (`partial|failure|failure`), from skipped and `always()` steps.
- Outer failure before the composite (`if: always()` and `if: failure()` composite steps): inner default and `success()` steps run (they read the action's own steps), `failure()` steps skip, `job.status` = failure inside, `if: job.status == 'failure'` runs.
- Inner `continue-on-error: true` (literal and `${{ inputs.x == 'true' }}`), nested composite with `continue-on-error`: outcome/conclusion `failure|success`, the outer composite succeeds, outputs of the failed and later steps.
- 4-level failure chain (level 4 fails, level 2 has `continue-on-error`): `success()`/`failure()`/`always()` steps and outputs at every level, the job step outcome.

vs-misc2 / vs-defs (both OS):
- `github.action_status`: empty in a job step; inside a composite `success`, still `success` after an inner `continue-on-error` failure, `failure` after an inner failure (in an `always()` step); a nested composite called after the failure sees `success`.
- Undeclared `with:` key: warning on both, `inputs.extra` and `inputs.EXTRA` readable inside and in outputs.
- Nested composite: input default `${{ github.action_path }}` and a forwarded `with: fwd: ${{ github.action_path }}` are the caller's path; `env:` of the calling inner step is seen by the nested steps.
- Self-recursion (`./actions/rec` calls itself with `if: inputs.n != 'xxx'`): 3 levels, skipped innermost call, outputs chain `x>xx>xxx>|skipped`.
- Input defaults: `github.event_name`, `runner.os`, `job.status`, `matrix.*`, `strategy.job-index`, `hashFiles()`, `github.action_path != ''` (false: evaluated in the caller), `github.action_repository` (''), `x-${{ null }}-y`.

vs-nest (both OS):
- 5-level composite chain: `inputs` passed down (`s1234` seeds), outputs passed up (`s12345|deep+4+3+2+1`), `steps.<id>.outcome` of the nested step at every level, `join(steps.*.outcome)` inside each level (only the action's own steps).
- `GITHUB_ENV` and `GITHUB_PATH` written at level 5: seen by the next level-5 step, by every outer level after the nested step, and by the job after the composite; `${{ env.X }}` the same.
- Inner step ids not visible outside (`steps.next`, `steps.pre` empty in the job).
- The same composite used 4 times in one job (3 with ids, 1 without): outputs and `GITHUB_ENV` accumulate in order. `uses: ./actions/l1/../count` runs on GitHub as on lci (outcome success, same outputs).
- Local JS action inside a composite: `pre:` not run (local action) on both; main `INPUT_*`, `GITHUB_OUTPUT` -> composite output, `GITHUB_ENV` seen by the next inner step and the job; post runs with `STATE_*`, `INPUT_*`, and the env of the end of the job.
- github-script inside a composite: `core.exportVariable` seen by the next inner step and after; `outputs.result` mapped through the composite output; `github.action_repository`/`action_ref` in `with:` = `actions/github-script`/`v8`.

vs-data (both OS):
- Input defaults that GitHub refuses at load (`Unrecognized named-value`): `env`, `inputs`, `steps`, `secrets`, `needs`, `vars`. lci refuses them too (step failure, no inner step runs) (vs-data, vs-defs, vs-misc).
- Env layers: inner step `env:` over caller step `env:` over job env; `GITHUB_ENV` written inside does not override a caller step `env:` key inside the composite; after the composite the `GITHUB_ENV` values apply.
- `GITHUB_PATH` inside; `GITHUB_STEP_SUMMARY` file is per inner step (differs between inner steps; size 0 in a new inner step).
- Outputs: from a skipped inner step (`|skipped|skipped`), multi-line heredoc output, `inputs.*`, `env.*` (start env, #233 behaviour matches), `steps.<inner>.outcome`.
- `working-directory` of inner steps: default = workspace (caller `defaults.run.working-directory` not applied), `sub`, `${{ github.action_path }}`, `${{ github.action_path }}/../../sub`; `shell: pwsh` inner step; `shell: ${{ inputs.sh }}` with bash and pwsh.
- Outer step id equal to an inner step id: inner `steps.w` is the inner step; after the composite the job `steps.w` is unchanged.

## Ruled out

- vs-nest `l*_action`, `l*_after_action`, `count_*_action`, `count_*_second`, `gs_action`, `gs_expr` (first field), `js_main_mix` (2nd field): `GITHUB_ACTION`/`github.action` inside composites. GitHub gives every nested step (all levels) the id of the job step (`deep`, `c1`), or `__self` for a job step without id; lci gives the inner step id or `__run_N`. Known: #33.
- `l*_ap`, `count_*_ap`: action path keeps `./` (and `l1/../`) on GitHub: #63.
- `gs_ap`, `js_main_mix` (3rd field): node action (local or remote github-script) inside a composite gets the composite's `GITHUB_ACTION_PATH` on GitHub, unset in lci: #64.
- vs-defs `def_tk` (`github.token != ''` in an input default, lci false): #272. `def_jb` (`job.container == null`, lci false): #94 (`job.container {}`).
- vs-status2 `failing exit codes` lists: #494.
- `l*_repo`, `count_*_repo`, `js_main_*` (last fields): `GITHUB_ACTION_REPOSITORY`/`REF` unset in lci for local actions, GitHub `''`: #58 comment / #388.
