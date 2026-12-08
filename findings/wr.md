# Findings wr: `pull_request` runs (real PRs between fx/wr-base-N and fx/wr-head-N)

lci 5b2d0a9 (Windows `lci`, WSL `~/.local/bin/lci`). Driver: `findings/wr_pr.py` (own branch names, postBuffer 1 MiB,
`harness/pr_local.py` unchanged with `--parallel 1`). Legs: Windows `--pr <n>` (detached at the merge), WSL `--event-file`
(API payload, action synchronize), Windows `--pr <n> --isolate` (on the head branch). Race probe: `findings/wr_race.py`.

Status: done (2026-12-08). 1 new finding, 1 comment candidate.

## 1. `--pr <n>` right after a push to the head tests the merge commit of the PREVIOUS head (no `merge^2 == head.sha` check; `mergeable: null` ignored): false green / false red

- OS: windows (shown). The code is OS-independent; WSL has no `gh`, so `--pr` cannot run there. lci 5b2d0a9; main has the
  same code (`resolveReplay` calls `payloadMergeCommit` only for `--event-file`, `internal/cli/replay.go:164-171`).
- Severity: high (orchestrator to rate; window below). `lci run --pr <n> --isolate` just after `git push` is the normal "test the merge before review" step. The
  run is green while GitHub's run for the same head is red. Nothing in the result says the merge is stale:
  `result.replay.pull_request.head_sha` is the new head, `merge_sha` the merge of the old head.
- Measured window: lci called the API about 1 s after `git push` (whole lci run 3-8 s). In all 11 rounds (6 run + 5 plan) the
  first poll right after the push was not yet consistent (old head or `mergeable: null`); the next poll, 2.3-7.9 s after the
  first, was consistent (new head, `mergeable: true`). So the stale state lasts a few seconds after each push.
- Cause on GitHub's side: after a push to the head, `GET repos/{repo}/pulls/{n}` returns the new `head.sha` some seconds
  before it returns the new `merge_commit_sha`. During that time `mergeable` is `null` and `merge_commit_sha` is still the
  merge of the previous head (GitHub docs: null `mergeable` = the background job is still running).
- Minimal fixture `fixtures/wr-min-stale` (PR sankalphs/lci-difftest#35, https://github.com/sankalphs/lci-difftest/pull/35, fx/wr-base-4 <- fx/wr-head-4):
  ```yaml
  name: check
  on: pull_request
  jobs:
    check:
      runs-on: windows-latest
      defaults:
        run:
          shell: bash
      steps:
        - uses: actions/checkout@v4
          with:
            fetch-depth: 2
        - run: |
            echo "DIFF::p2_is_head=$( [ "$(git rev-parse HEAD^2)" = "${{ github.event.pull_request.head.sha }}" ] && echo y || echo n)"
            echo "DIFF::bad=$( [ -f bad.txt ] && echo y || echo n)"
        - name: planted check (fails while bad.txt is in the head)
          run: test ! -f bad.txt
  ```
- Steps: open the PR; in a clone of the head branch, per round: commit that adds (or removes) `bad.txt`, `git push`, then at once
  `lci run --pr 35 --isolate --json --parallel 1 --no-cache` (`python findings/wr_race.py wr-min-stale 6 run`; results in
  `out/wr-min-stale--race/race-run.json`; lci result.json and marker logs of rounds 1, 3, 4, 5 in
  `out/wr-min-stale--race/lci-runs/`, round 4 = `20261208T080813Z-9331`).
- Expected (GitHub): round 4, head `6557bcb` adds `bad.txt`: https://github.com/sankalphs/lci-difftest/actions/runs/48016741384
  = failure. Round 1, head `4a04ac6` removes it: https://github.com/sankalphs/lci-difftest/actions/runs/48016511186 = success.
- Actual (lci), 6 rounds:
  | round | pushed head | bad.txt in head | API right after push (head, merge, mergeable) | lci replay head_sha / merge_sha (merge^2) | lci result | markers |
  |---|---|---|---|---|---|---|
  | 1 | 4a04ac6 | no | d9e7110, c63c49e, true (then head 4a04ac6 + old merge) | 4a04ac6 / c63c49e (^2 = d9e7110, previous head) | exit 1, failure (**false red**) | p2_is_head=n, bad=y |
  | 4 | 6557bcb | yes | a4c394d, d1f19f8, null | 6557bcb / d1f19f8 (^2 = a4c394d, previous head) | exit 0, `ok: true` (**false green**) | p2_is_head=n, bad=n |
  | 0, 2 | d9e7110, cb06b24 | yes | old head, merge of old head, null | - | exit 2 `usage.no_merge_commit` "the merge commit 27c0a64 of pull request 35 is not in this repository" (round 2: de9f66b) (the stale merge sha was never fetched; message misleading) | - |
  | 3, 5 | a4c394d, 243a96a | no | - | consistent | correct | p2_is_head=y |
  The plan-only probe (`out/wr-race--race/race-plan.json`, sankalphs/lci-difftest#34) showed the same: 2 of 4 rounds had `head_sha` = new head
  and `merge_sha` = merge of the previous head.
- Likely cause: `internal/cli/replay.go` `resolvePR` / `needMergeCommit` (5b2d0a9 lines 208-265; main lines 285-338) take
  `merge_commit_sha` from the API as it is. They do not check that `merge^2` is `head.sha` and do not look at `mergeable`.
  `payloadMergeCommit` (main, the #177 fix for `--event-file`) has the check (`merge^2 == head.sha`, else fetch
  `refs/pull/<n>/merge`), but only for event files. Fix: apply the same check for `--pr`; when it fails or `mergeable` is
  null, fetch `refs/pull/<n>/merge` and use it if its `^2` is `head.sha`, else wait/retry the API or refuse with a hint.
- Duplicate check: sibling of #177 (`--event-file` payload names the previous merge; fixed on main for event files only).
  No issue for `--pr` (searched "merge_commit_sha", "--pr stale", "mergeable", "pr replay merge commit head" in sankalphs/lci
  and Sathvikar01/lci). zo.md said "`--pr` is not affected (it reads merge_commit_sha from the API, which is current)": true
  only after GitHub's background job ends.

## Fixtures

| fixture | PR (sankalphs/lci-difftest) | windows --pr | linux --event-file | windows --pr --isolate |
|---|---|---|---|---|
| wr-ctx | sankalphs/lci-difftest#32 | known only (see Ruled out) | known only | #120 (gate false green), #67, #76, pull ref (Notes) |
| wr-docs | sankalphs/lci-difftest#33 | ADR 0040 shallow only | ADR 0040 shallow only | #120 (gate result same by chance) |
| wr-race | sankalphs/lci-difftest#34 | plan probe: finding 1 | - | - |
| wr-min-stale | sankalphs/lci-difftest#35 | - | - | finding 1 (rounds 1, 4) |
| wr-conflict | sankalphs/lci-difftest#36 | MATCH (refused, see Checked) | - | MATCH (refused) |

## Comment candidates

- **#120** (isolate `fetch-depth: 0` without `origin/*`): it also hits PR replays. `wr-ctx` `gate.yml`
  (`git diff --name-only origin/$GITHUB_BASE_REF...HEAD`, a gate that runs the tests only when `src/` changed): GitHub
  https://github.com/sankalphs/lci-difftest/actions/runs/48015977225 (gate windows: tests run and fail, exit 1);
  `lci run --pr 32 --isolate` (sankalphs/lci-difftest#32): the diff fails (`origin/fx/wr-base-1` unknown), the gate skips the tests, job green
  (false green). The shared `--pr` leg matches.

## Notes

- Not rerun here (k.md, zo.md, yi.md matched them): draft PR, real labels, `types`/`labeled`, `branches`/`branches-ignore`/
  `paths` filters; checkout `ref: ${{ github.head_ref }}` (#77).
- The conflict case output (`findings/wr_conflict.sh`) was not saved to a log file; it is quoted in Checked and matching.
  The branches of sankalphs/lci-difftest#36 are deleted. The API payload is in `out/wr-conflict-pr.json` / `out/wr-conflict-ev.json`.
- wr-ctx / wr-docs were made by a scratch generator (deleted); the folders in `fixtures/` are the source.
- `--isolate` PR replay has no `refs/remotes/pull/<n>/merge`; GitHub's checkout makes it (`has_pull_ref` y vs n). Low; also in
  shared mode (ADR 0040). Not filed alone.

## Checked and matching

(`--pr` Windows, `--event-file` WSL, sankalphs/lci-difftest#32/#33, GitHub runs listed in `out/wr-ctx--pr/report.md`)
- ctx: event_name (+ env), ref/GITHUB_REF `refs/pull/N/merge`, ref_name/GITHUB_REF_NAME `N/merge`, GITHUB_REF_TYPE, head_ref/
  base_ref and GITHUB_HEAD_REF/BASE_REF, event.number, pull_request.number, action, GITHUB_SHA = github.sha, sha != head.sha,
  checkout HEAD = github.sha, head.label/base.label, head.repo.full_name == github.repository, repository.default_branch/
  full_name, draft, state, title with `"`, `&`, `$()`, labels (empty), workflow_ref ends with `@refs/pull/N/merge`.
- `--event-file` (WSL): `has_before`/`after_is_head` match (the file has them).
- gate (`fetch-depth: 0`, shared): three-dot vs `origin/<base>`, two-dot, `HEAD^1 HEAD`, `base.sha...head.sha`, parents 2,
  `^1` = base.sha, `^2` = head.sha, origin/<base> = `^1`, detached (no branch), origin/<head> exists, head commits count,
  not shallow, merge subject; the src gate (wr-ctx runs the failing tests; wr-docs docs-only skips the planted broken test,
  base-only `src/extra.py` not counted); `if: github.base_ref == 'main'` release step skipped; preview step on head_ref.
- Reusable workflow in a PR replay (`call.yml` -> `reuse.yml`, matrix): event, ref, GITHUB_REF, head_ref, GITHUB_HEAD_REF/
  BASE_REF, number, action, number input, sha != head. Local composite action: head_ref, GITHUB_BASE_REF, number, ref, event.
- checkout `ref: ${{ github.ref }}`, `${{ github.sha }}`, `refs/pull/N/merge` in a replay: HEAD = github.sha, `src/` present
  (only `outputs.ref` for the SHA = #67).
- `--isolate` with default `fetch-depth` (gate1): shallow true, 0 parents, count 1, no `HEAD^1`, no origin/<base>,
  `git diff HEAD^1 HEAD` fails with 128 as on GitHub (MATCH).

- Merge conflict (`wr-conflict`, sankalphs/lci-difftest#36 opened already conflicting, API `mergeable: false`, `mergeable_state: dirty`,
  `merge_commit_sha: null`, no `refs/pull/36/merge`): GitHub made no pull_request run for the head `0efa159`; only the push
  control ran (https://github.com/sankalphs/lci-difftest/actions/runs/48017096204). lci (Windows): `plan --pr 36`,
  `run --pr 36` (shared and `--isolate`), `run --event-file <API payload, opened>` (shared and `--isolate`): all exit 2
  `usage.no_merge_commit` "has no merge commit ... may have a conflict". No job ran. MATCH (zo checked only shared `--pr`).

## Ruled out

- Shared `--pr` legs, default `fetch-depth: 1`: GitHub's checkout is shallow (`is-shallow` true, 0 parents, count 1, no
  origin/<base>), so a planted `git diff HEAD^1 HEAD` fails (exit 128); lci uses the user clone (full history), green.
  ADR 0040 (checkout fetches nothing in the shared workspace); `--isolate` matches.
- `has_before` n / `after_is_head` false on Windows `--pr`: #76 (fixed on main 6092dccf).
- checkout `outputs.ref` = SHA for `ref: ${{ github.sha }}`: #67.
- `call.yml/call` "only in lci": the harness pairs by job name; the called jobs `call / inner (...)` matched.
- Plain `lci plan --event pull_request` on the conflicting head: ok, tests the head alone (ADR 0032 synthetic mode, design).
- `pull_request_target`: not run (GitHub blocks it by default since 2026-12-02, see zo.md). Load-only: lci 5b2d0a9 has the
  same `eventKeys` and activity `types` lists for `pull_request` and `pull_request_target` (`internal/workflow/events.go`), and
  XM matched the `pull_request` filter loading, so no separate test (source reading only; no GitHub or lci run).

## Cleanup state

- PRs sankalphs/lci-difftest#32-#36: all closed, none merged.
- Branches deleted: fx/wr-base-1/2/3/5, fx/wr-head-1/2/3/5. Kept for the finding 1 repro: fx/wr-base-4, fx/wr-head-4 (sankalphs/lci-difftest#35;
  reopen it, then `python findings/wr_race.py wr-min-stale 6 run`; the state file is `out/wr-min-stale/pr_state.json`).
- Deleted: `%TEMP%\lci-difftest-work\pr-fx_wr-*`, `%TEMP%\wr-*`, `%TEMP%\wrpr-*`, 12 `%TEMP%\lci-slots` entries of wr runs,
  WSL `~/difftest-work-wr`. lci run logs of the race (result.json + marker logs) are copied to `out/wr-min-stale--race/lci-runs/`.
- No labels, secrets, variables or environments were created.
