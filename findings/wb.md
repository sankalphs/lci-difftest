# WB: event replay flags (--rerun/--failed, --inputs, --tag, --pr) vs GitHub

lci 0.0.0-dev+5b2d0a9 on Windows and WSL Ubuntu-26.04 (every finding confirmed on both; logs: findings/out_wb_1.log, out_wb_2.log, out_wb_4.log WSL; out_wb_3.log Windows minimal fixtures). GitHub reruns were made with `gh run rerun <id> [--failed]`.
Tool: `findings/wb_tool.py` (`lci` keeps one clone so lci state survives between runs; `gh <run> <attempt>` shows the jobs and
markers of one GitHub attempt). Fixtures run with `--os-policy all` on Windows (ubuntu-latest jobs; WSL runs them natively).

## 1. `--rerun` and `--failed` drop the workflow_dispatch inputs of the run: the rerun uses the defaults (full green run), or stops on a required input

- OS: both. Severity: high (a planted failure behind `dry_run: false` passes on rerun: `ok=true`, `full=true`).
- Minimal fixture `wb-min-inputs`:
  ```yaml
  on:
    push:
    workflow_dispatch:
      inputs:
        dry_run: {type: boolean, default: true}
  jobs:
    release:
      if: github.event_name == 'workflow_dispatch' && !inputs.dry_run
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: |
            echo "DIFF::release_att=$GITHUB_RUN_ATTEMPT dry_run=${{ inputs.dry_run }}"
            if [ "$GITHUB_RUN_ATTEMPT" = 1 ]; then echo "planted release failure"; exit 9; fi
  ```
- Expected (GitHub) `gh workflow run wb-min-inputs.yml --ref fx/wb-min-inputs -f dry_run=false`:
  https://github.com/sankalphs/lci-difftest/actions/runs/47976265977 attempt 1 `release` fails; attempt 2 (`gh run rerun --failed`) and
  attempt 3 (`gh run rerun`, all jobs) run `release` again with `dry_run=false` (`release_att=2 dry_run=false`, `release_att=3 dry_run=false`).
- Actual (lci), clone of `fx/wb-min-inputs`, both hosts (out_wb_3.log, out_wb_4.log):
  ```
  lci run --json --event workflow_dispatch --inputs '{"dry_run":false}'   # exit 1, release fails (run 1 attempt 1)
  lci run --json --rerun last              # exit 0, ok=true, full=true, run 1 attempt 2, release skip:if-false (dry_run back to true)
  lci run --json --rerun last --failed     # (after another failed dispatch run) exit 0, ok=true, full=false, release skip:if-false
  lci run --json --failed                  # same: exit 0, release skip:if-false (a new run number, attempt 1)
  ```
  With a required input (fixture `wb-disp`, `wb-disp.yml`: `req` required, no default; GitHub run 47973955317 attempt 2 reruns `release`
  with `req=hello`), `--rerun last` and `--rerun last --failed` stop with `usage.flag_value` ".github/workflows/wb-disp.yml: input req is
  required and has no default".
- Likely cause: `restoreRunEvent` (`internal/cli/cmd_run.go:299` at 5b2d0a9) restores `--tag`, the replay payloads and `--event`, not `--inputs`;
  the run record (`internal/cli/record.go:19` `runRecord`) does not store the resolved inputs.
- Duplicate check: none in sankalphs/lci or Sathvikar01/lci (searched `rerun`, `"failed jobs"`, `run_attempt`, `run_id`, `dispatch inputs`,
  `continue-on-error`, limit 100). #188 is the leg cache key under `--rerun`. Same class, fixed for other replays:
  Sathvikar01/lci#755 (tag rerun), Sathvikar01/lci#893 (workflow_run rerun), Sathvikar01/lci#895 (PR rerun), Sathvikar01/lci#917.

## 2. `--failed` reruns every leg of a matrix job; GitHub "re-run failed jobs" reruns only the failed (or cancelled) legs

- OS: both. Severity: medium (passed legs run again; their side effects repeat, their attempt changes).
- Minimal fixture `wb-min-legs`:
  ```yaml
  on: push
  jobs:
    mx:
      strategy: {fail-fast: false, matrix: {k: [a, b]}}
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: |
            echo "DIFF::mx_${{ matrix.k }}_ran_att=$GITHUB_RUN_ATTEMPT"
            if [ "${{ matrix.k }}" = b ] && [ "$GITHUB_RUN_ATTEMPT" = 1 ]; then exit 4; fi
  ```
- Expected (GitHub) https://github.com/sankalphs/lci-difftest/actions/runs/47976215712 attempt 2 (`gh run rerun --failed`): only `mx (b)`
  runs (`mx_b_ran_att=2`); `mx (a)` keeps its attempt-1 result (`mx_a_ran_att=1`). Also seen in wb-rerun (run 47973880615).
- Actual (lci) `lci run --json` then `lci run --json --rerun last --failed`: both legs run (`mx_a_ran_att=2`, `mx_b_ran_att=2`).
- Likely cause: `rerunJobs` (`internal/cli/cmd_run.go:331` at 5b2d0a9) selects job keys, and `--job` has no leg selection. ADR 0097 says
  `--failed` "runs whole jobs again"; ADR 0108 calls `--rerun last --failed` "the rerun of the failed jobs", which GitHub does per leg.
- Duplicate check: none.

## 3. `--failed` skips a failed job that has `continue-on-error: true`; GitHub reruns it

- OS: both. Severity: medium. This contradicts ADR 0097 itself ("runs only the jobs ... that failed").
- Minimal fixture `wb-min-coe`:
  ```yaml
  on: push
  jobs:
    coe:
      continue-on-error: true
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: |
            echo "DIFF::coe_ran_att=$GITHUB_RUN_ATTEMPT"
            if [ "$GITHUB_RUN_ATTEMPT" = 1 ]; then exit 6; fi
    ok:            # fails on attempt 1 too, so the run has a failed job
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: |
            echo "DIFF::ok_ran_att=$GITHUB_RUN_ATTEMPT"
            if [ "$GITHUB_RUN_ATTEMPT" = 1 ]; then exit 1; fi
  ```
- Expected (GitHub) https://github.com/sankalphs/lci-difftest/actions/runs/47976221871: attempt 1 `coe` conclusion `failure`; attempt 2
  (`gh run rerun --failed`) reruns `coe` (`coe_ran_att=2`) and `ok`. In wb-rerun (run 47973880615) the job below it (`after_coe`) reran too.
- Actual (lci): attempt 1 `coe` leg is `failure` with reason `failure:continue-on-error`; `--rerun last --failed` runs `ok` only, `coe` is
  `skip:not-selected` (and `after_coe` in wb-rerun).
- Likely cause: `rerunJobs` (`internal/cli/cmd_run.go:331` at 5b2d0a9) tests the job status; the attempt-1 `result.json` has `coe` job
  `status: success` (only the leg is `failure` with reason `failure:continue-on-error`).
- Duplicate check: none.

## 4. `--failed` does not rerun the jobs below a failed job that ran (`if: always()`, `if: failure()`); GitHub reruns every dependent of a rerun job

- OS: both. Severity: medium (a stale `always()` report job keeps its attempt-1 view; a `failure()` rollback job is not evaluated again).
- Minimal fixture `wb-min-dep2` (also used for finding 5):
  ```yaml
  on: push
  jobs:
    pre:
      runs-on: ubuntu-latest
      outputs: {att: "${{ steps.o.outputs.att }}"}
      steps:
        - id: o
          shell: bash
          run: |
            echo "att=$GITHUB_RUN_ATTEMPT" >> "$GITHUB_OUTPUT"
            echo "DIFF::pre_ran_att=$GITHUB_RUN_ATTEMPT"
    flaky:
      needs: pre
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: |
            echo "DIFF::flaky_ran_att=$GITHUB_RUN_ATTEMPT needs_pre_att=${{ needs.pre.outputs.att }}"
            if [ "$GITHUB_RUN_ATTEMPT" = 1 ]; then exit 3; fi
    report:
      needs: flaky
      if: always()
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: echo "DIFF::report_ran_att=$GITHUB_RUN_ATTEMPT flaky=${{ needs.flaky.result }}"
  ```
- Expected (GitHub) https://github.com/sankalphs/lci-difftest/actions/runs/47976261108 attempt 2: `report` runs again
  (`report_ran_att=2 flaky=success`). In wb-rerun (run 47973880615) an `if: failure()` dependent was evaluated again (skipped in attempt 2).
- Actual (lci) `lci run --json` then `lci run --json --rerun last --failed`: `report` is `skip:not-selected`; its last result is still the
  attempt-1 view (`flaky=failure`).
- Likely cause: `rerunJobs` (`internal/cli/cmd_run.go:331` at 5b2d0a9) adds failed, cancelled and needs-failed/fail-fast jobs, not every job
  downstream of them. ADR 0097 lists exactly those kinds, so this is the documented set; GitHub's set is larger.
- Related: GitHub "Re-run this job" also reruns the dependents. `gh run rerun --job <id1>` on https://github.com/sankalphs/lci-difftest/actions/runs/47975421150
  attempt 3 reran `id1` and `chk` (`needs: id1`); `lci run --rerun last --job id1` runs only `id1`. lci does not claim that `--rerun --job`
  is "re-run this job", so this is a note.
- Duplicate check: none.

## 5. (design question) `--failed` runs the passed needs of a failed job again; GitHub reuses their attempt-1 results (outputs, artifacts)

- OS: both. Severity: low / design (ADR 0097: "with the jobs they need").
- Minimal fixture `wb-min-dep2` (above).
- Expected (GitHub) run 47976261108 attempt 2: `pre` does not run (`pre_ran_att=1`); `flaky` gets `needs_pre_att=1`. wb-rerun (run 47973880615)
  also shows the attempt-1 artifact (`pre-att-1`) and an independent need of a blocked job (`indep`) not rerun.
- Actual (lci): `pre` runs again (`pre_ran_att=2`) and `flaky` gets `needs_pre_att=2`; in wb-rerun `indep` reruns and the artifact is `pre-att-2`.
  A passed need with side effects (a deploy, a publish) runs twice; outputs that differ per run differ.
- Likely cause: `selectFailed` passes the keys as `--job`, which adds every need (`internal/cli/cmd_run.go:256` at 5b2d0a9).
- Duplicate check: none.

## 6. (low) `--job` / `--failed` of one workflow_dispatch workflow fails on a required input of another, unselected workflow

- OS: both. Severity: low. No GitHub run can exist for it: GitHub dispatches one workflow at a time; this is about lci's own selection.
- Fixture `wb-disp` (two dispatch workflows; `wb-disp.yml` has required `req`):
  `lci run --json --event workflow_dispatch --job wb-disp2.yml/release --inputs '{"dry_run":false}'` is `usage.flag_value`
  ".github/workflows/wb-disp.yml: input req is required and has no default", though no job of wb-disp.yml is selected.
  `--workflow wb-disp2.yml` works. `--failed` uses `--job`, so `--rerun last --failed` of a wb-disp2 run fails the same way.
- Expected: only the workflows of the selected jobs resolve their inputs (as `--workflow` does).
- Likely cause: dispatch inputs are resolved for each planned workflow before the `--job` selection (ADR 0106: "Each planned workflow resolves its declared inputs before any job runs").
- Duplicate check: none.

## 7. (low) `--tag` of a moved tag (force-pushed to another commit): `before` is 40 zeros and `created` is true; GitHub gives the old tag value and `created: false`

- OS: both. Severity: low.
- Fixture `wb-tag` (`wb-tag-ctx.yml` prints `github.event.before/created/forced`).
  Minimal workflow (excerpt of `wb-tag-ctx.yml`):
  ```yaml
  on: push
  jobs:
    ctx:
      runs-on: ubuntu-latest
      steps:
        - env:
            BEFORE: ${{ github.event.before }}
            CREATED: ${{ github.event.created }}
            FORCED: ${{ github.event.forced }}
            DELETED: ${{ github.event.deleted }}
          shell: bash
          run: |
            echo "DIFF::before=$BEFORE"
            echo "DIFF::created=$CREATED forced=$FORCED deleted=$DELETED"
  ``` Tag `wb-t1` was pushed at d87691e, then moved with
  `git tag -f wb-t1 && git push -f origin wb-t1` to f02bffb (a commit already pushed to `fx/wb-tag`).
- Expected (GitHub) https://github.com/sankalphs/lci-difftest/actions/runs/47974935712: `before=d87691e...`, `created=false forced=false deleted=false`,
  `commits` has 1 entry.
- Actual (lci) `git checkout wb-t1 && lci run --json --tag wb-t1`: `before=0000000000000000000000000000000000000000`, `created=true`, `commits` empty.
  A workflow that skips `if: github.event.created` (first release only) runs on a moved tag in lci.
- Likely cause: the tag replay payload is fixed (ADR 0110: `before` = 40 zeros, `created: true`); lci does not read the remote tag
  (`refs/tags/<name>` on origin, e.g. `git ls-remote`) for the old value. `commits` empty is #271.
- Duplicate check: #271 covers `base_ref`, `compare`, `commits` of the tag payload, not `before`/`created`. Comment candidate on #271 if the orchestrator prefers.

## 8. (low, enhancement) A workflow_dispatch on a tag cannot be replayed: `--tag` is refused with `--event workflow_dispatch`, and on a detached tag checkout `github.ref` is empty, so a tag-gated dispatch job skips green

- OS: both. Severity: low (silent false green for a "release from tag" dispatch workflow).
- Fixture `wb-tag` (`wb-tag-disp.yml`: `release` has `if: github.event_name == 'workflow_dispatch' && startsWith(github.ref, 'refs/tags/') && !inputs.dry_run`
  and fails, planted).
  ```yaml
  on:
    push:
      branches: ['fx/wb-tag']
    workflow_dispatch:
      inputs:
        dry_run: {type: boolean, default: true}
  jobs:
    release:
      if: github.event_name == 'workflow_dispatch' && startsWith(github.ref, 'refs/tags/') && !inputs.dry_run
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: |
            echo "DIFF::release_for=${{ github.ref_name }}"
            exit 12
  ```
  Repro: push a tag on that commit (`git tag wb-t5 && git push origin wb-t5`), then `gh workflow run wb-tag-disp.yml --ref wb-t5 -f dry_run=false`.
- Expected (GitHub) `gh workflow run wb-tag-disp.yml --ref wb-t5 -f dry_run=false`: https://github.com/sankalphs/lci-difftest/actions/runs/47974993657
  `github.ref=refs/tags/wb-t5`, `ref_type=tag`, `GITHUB_WORKFLOW_REF=...@refs/tags/wb-t5`, `release` fails.
- Actual (lci):
  - `lci run --json --event workflow_dispatch --tag wb-t5 ...` is `usage.flag_value` "--tag replays a push event, not \"workflow_dispatch\"".
  - `git checkout wb-t5 && lci run --json --event workflow_dispatch --workflow wb-tag-disp.yml --inputs '{"dry_run":false}'`: `github.ref`,
    `ref_name`, `ref_type`, `event.ref` and the `GITHUB_WORKFLOW_REF` suffix are empty (ADR 0032: empty when detached); `release` is
    `skip:if-false`; ok=true. `result.gaps` has only the `run:os-substituted` gap of `--os-policy all` on Windows; nothing names the missing ref.
- Same workflow dispatched on the branch (`--ref fx/wb-tag`, run 47974997551): MATCH.
- Likely cause: `--tag` is tied to push (ADR 0110, `internal/cli/cmd_run.go` tag flag check); dispatch takes the ref of the checked-out branch.
- Duplicate check: none (`dispatch tag ref`, `workflow_dispatch --tag`, `detached HEAD github.ref`). #186 is other events.

## 9. `--rerun` gives the rerun a new `github.run_id`; GitHub keeps the run id for every attempt

- OS: both. Severity: medium-low (values keyed on the run id differ between attempts: artifact or cache names
  `x-${{ github.run_id }}`, concurrency groups `${{ github.run_id }}`, deploy/build ids, links to the run).
- Fixture `wb-runid`: `id1` writes `$GITHUB_RUN_ID` and `run_number` to an artifact on attempt 1 only; `chk` (`needs: id1`) downloads it,
  compares, and fails on attempt 1 (planted).
  ```yaml
  name: wb-runid
  on: push
  defaults:
    run:
      shell: bash
  jobs:
    id1:
      runs-on: ubuntu-latest
      steps:
        - if: github.run_attempt == '1'
          run: |
            echo "$GITHUB_RUN_ID" > id.txt
            echo "${{ github.run_number }}" >> id.txt
        - if: github.run_attempt == '1'
          uses: actions/upload-artifact@v4
          with:
            name: ids-1
            path: id.txt
        - run: echo "DIFF::id1_ran_att=$GITHUB_RUN_ATTEMPT"
    chk:
      needs: id1
      runs-on: ubuntu-latest
      steps:
        - uses: actions/download-artifact@v4
          continue-on-error: true
          with:
            name: ids-1
        - run: |
            if [ -f id.txt ]; then
              echo "DIFF::artifact_from_attempt1=yes"
              echo "DIFF::same_run_id=$([ "$(sed -n 1p id.txt)" = "$GITHUB_RUN_ID" ] && echo yes || echo no)"
              echo "DIFF::same_run_number=$([ "$(sed -n 2p id.txt)" = "$GITHUB_RUN_NUMBER" ] && echo yes || echo no)"
            else
              echo "DIFF::artifact_from_attempt1=no"
            fi
            echo "DIFF::chk_att=$GITHUB_RUN_ATTEMPT"
            if [ "$GITHUB_RUN_ATTEMPT" = 1 ]; then echo "planted failure on attempt 1"; exit 14; fi
  ```
- Expected (GitHub) https://github.com/sankalphs/lci-difftest/actions/runs/47975421150 attempt 2 (`gh run rerun --failed`):
  `artifact_from_attempt1=yes`, `same_run_id=yes`, `same_run_number=yes`.
- Actual (lci) `lci run --json` then `lci run --json --rerun last --failed` (and `--rerun last`): `artifact_from_attempt1=yes`,
  `same_run_number=yes`, **`same_run_id=no`** (attempt 1 `20261208T030101Z-c7aa`, attempt 2 `20261208T030102Z-376f`: each rerun is a new lci run id,
  and `GITHUB_RUN_ID` is made from it).
- Likely cause: `NumericRunID` (`internal/runner/env.go:299`) turns the lci run id of the current run into `GITHUB_RUN_ID`; ADR 0108 keeps
  `run_number` and counts `run_attempt` for a rerun but does not keep the run id.
- Duplicate check: none (`run_id`). #194 is one run id shared by all workflows of one lci run; #188 is the leg cache key.

## Fixtures

| fixture | windows | linux | GitHub runs |
|---|---|---|---|
| wb-rerun | F2-F5; full `--rerun last` = attempt 3 MATCH | same (out_wb_1.log) | 47973880615 (attempts 1-3) |
| wb-disp | F1, F6; dispatch attempt 1 MATCH; unicode input via `--inputs @file` MATCH | F1, F6 (out_wb_1.log) | 47973955317, 47973960369 (attempts 1-2), 47975608530 |
| wb-tag | F7, F8; lightweight/annotated/nested tag payloads MATCH except #271 `base_ref`; dispatch on the branch MATCH | F7, F8 (out_wb_2.log) | 47974768471, 47974785368, 47974790085 (wb-t1..3), 47974935712 (moved wb-t1), 47974993657 (dispatch on wb-t5), 47974997551 (dispatch on branch), filters 47974768676 47974785361 47974789985 |
| wb-pr | PR #31 fields MATCH except design (action, sender, actor) | not run | 47975269285 |
| wb-runid | F9; F4 note (single-job rerun) | F9 (out_wb_2.log) | 47975421150 (attempts 1-3) |
| wb-min-inputs | F1 (full rerun ok=true full=true) | F1 | 47976265977 (attempts 1-3) |
| wb-min-legs | F2 | F2 | 47976215712 (attempts 1-2) |
| wb-min-coe | F3 | F3 | 47976221871 (attempts 1-2) |
| wb-min-dep2 | F4, F5 | F4, F5 | 47976261108 (attempts 1-2) |

## Comment candidates

- **#271** (tag payload): a moved tag also differs in `before`/`created` (F7) and GitHub lists 1 commit for a moved tag on a commit
  that the branch already has (lci `commits` empty). Run 47974935712. Use this if F7 is not filed alone.

## Notes

- lci `mxff (slow)` passed on attempt 1 (with `--parallel 1` the slow leg ran before the bad leg, so fail-fast had nothing to cancel). GitHub cancelled it. Not compared.
- `--rerun last` of a run made with `--workflow X` does not keep the selection: it runs every workflow, and the other workflows get a new
  run number (attempt 1) though no job of theirs runs (`--rerun last --failed` of a `--tag ... --workflow wb-tag-ctx.yml` run gave
  `wb-tag-filters.yml` and `wb-tag-only.yml` new run numbers with all jobs `skip:not-selected`). Low; ADR 0108 says a workflow that did not run in the rerun run is a new run.
- Plain `lci run --failed` (no `--rerun`) is a new run (next run number, attempt 1), not an attempt of the failed run (wb-min-inputs d4).
  GitHub has only reruns. ADR 0097/0108 keep them apart; not a finding.
- `fx/wb-tag` has 3 commits: the published fixture (d87691e) and 2 made by hand in a clone (f02bffb drops `tags-ignore`, b14406f adds
  `wb-tag-disp.yml`); `fixtures/wb-tag` matches b14406f. Do not re-publish it (the tag runs point at the hand-made commits).
  `fx/wb-pr` had a hand-made head commit (`src/a.txt` = BAD) that is not in `fixtures/wb-pr`; the branch is deleted (see cleanup).
- `fx/wb-min-dep` was published with a failing `report` gate (it hid F4) and deleted; `wb-min-dep2` replaces it.
- `wb_tool.py lci` keeps one clone per fixture so lci state (run numbers, attempts, artifacts) survives between runs; WSL uses `~/wbwork`.
- zu_cache.py's marker regex `^(?:.*?\s)?DIFF::` can eat the line before a marker (`\s` matches the newline); wb_tool.py uses `[ \t]`.

## Checked and matching

- `--rerun last` (full rerun) against `gh run rerun` (attempt 3, run 47973880615): all 14 legs run, `run_number` 1, `run_attempt` 3,
  `needs` outputs and artifacts of attempt 3, `after_failure` skipped. MATCH.
- `--rerun last --failed`: `run_number` kept, `run_attempt` 2, `github.run_attempt` = `GITHUB_RUN_ATTEMPT`; jobs skipped by the failed need
  (`blocked`, `blocked2`) run; a job whose failed step had `continue-on-error` (`stepcoe`, job success) is not rerun. MATCH.
- Dispatch attempt 1 (`wb-disp`, `wb-disp2`): inputs, `github.event.inputs`, `event_name`. MATCH. Unicode input `ünï 😀 a=b  x`
  (double space) given with `--inputs @file` vs `gh workflow run -f` (run 47975608530): MATCH.
- Artifacts of attempt 1 are there in a rerun (wb-runid `artifact_from_attempt1=yes`) and `run_number` is kept: MATCH. Not tested: whether lci also gives them to a new (non-rerun) run of the clone.
- `--tag` (wb-tag): lightweight `wb-t1`, annotated `wb-t2`, nested annotated `wb-t3` (tag of a tag): `ref`, `ref_name`, `ref_type`, the env vars,
  `sha`/`GITHUB_SHA` (the commit), `event.after` (the tag object for annotated tags, the commit for lightweight), `before` (zeros),
  `created/forced/deleted`, `event.ref`, `head_commit.id/message/tree_id`, `commits` (0), `workflow_sha`, `workflow_ref`, checked-out HEAD
  and subject. MATCH, except `base_ref` of the lightweight tag (GitHub `refs/heads/fx/wb-tag`, lci empty: #271; GitHub gives empty
  `base_ref` for the annotated tags, as lci).
- Path filters are not evaluated for tag pushes: `on.push.paths: [nomatch/**]` runs for every tag and not for the branch push, on both.
  `tags: [wb-t*]` + `paths` runs on GitHub for the moved tag (run 47974935610); lci ran `tag_only` for `wb-t1`..`wb-t3` (file fixed only in the
  work tree, as GitHub refused the committed `tags`+`tags-ignore` version), not for the moved tag.
- lci-only check (no GitHub rerun of a tag or PR run was made): `--rerun last --failed` of a `--tag` run restores the tag
  (`release_for=wb-t5`); of a `--pr --isolate` run it restores the PR replay (merge commit, `run_attempt` 2, `lint` fails again).
- `--pr 31 --isolate` (wb-pr): `event_name`, `number`, `ref`, `head_ref`, `base_ref`, unicode title, body, `user.login/type`,
  `author_association`, head/base `label`, head/base `repo.full_name`, `fork`, `default_branch`, `commits/additions/deletions/changed_files`,
  `state/locked/draft/merged`, `maintainer_can_modify`, `auto_merge`, `html_url`, `diff_url`, labels, assignees, reviewers, milestone,
  `event.repository.full_name`, the merge commit subject in checkout, planted lint failure. MATCH.

## Ruled out

- `tags` + `tags-ignore` in one event: GitHub refuses the file too (runs 47974766991 etc., "wb-tag-only.yml" failure with no jobs); lci refuses
  the whole run, which is #49.
- `--pr` replays `action: synchronize` for a just-opened PR (GitHub `opened`): ADR 0111 (default activity `synchronize`); `--event-file` with the
  real payload is the way to replay `opened`.
- `--pr` `event.sender`, `github.actor`, `triggering_actor` empty: ADR 0085 (no identity offline), yd.md.
- `git cat-file -t refs/tags/wb-t2` is `tag` in lci and `commit` on GitHub (actions/checkout fetches the tag as `+<sha>:refs/tags/<name>`):
  lci tests the user's repository (ADR 0040), not a fresh fetch.
- Dispatch on a detached HEAD: `github.ref` empty is ADR 0032; finding 8 is only about the missing way to give a tag ref.
- `--rerun` does not check the commit (ADR 0108): not tested as a finding.

## Cleanup state

- Closed: PR #31. Deleted: branches `fx/wb-pr`, `fx/wb-pr-base`, `fx/wb-min-dep`; tags `wb-t1`, `wb-t2`, `wb-t3`, `wb-t5`.
- Kept (fixture branches, repro of the findings): `fx/wb-rerun`, `fx/wb-disp`, `fx/wb-tag` (hand-made commits, see Notes), `fx/wb-runid`,
  `fx/wb-min-inputs`, `fx/wb-min-legs`, `fx/wb-min-coe`, `fx/wb-min-dep2`. F7/F8 repro needs new tags: push `wb-*` tags to `fx/wb-tag` again.
- No secrets, variables or environments were created. Local clones (`C:\Users\sanka\AppData\Local\Tempwb`, WSL `~/wbwork`) and the
  Windows lci-slots entry of the `--isolate` PR runs are deleted.
