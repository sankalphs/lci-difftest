# Findings zt: events other than push / pull_request / dispatch / workflow_run / schedule

lci version: Windows `lci 0.0.0-dev+5b2d0a9` (windows/amd64), WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (linux/amd64).

## Method

- Temporary workflow `.github/workflows/zt-events.yml` on `main` of sankalphs/lci-difftest (fixture copy:
  `fixtures/zt-events`). One ubuntu job, `permissions: {}`, a job `if:` for the repository and a `zt-` name of the
  ref / tag / issue / label / milestone / PR head. It prints `DIFF::` contexts and `EVENTJSON::` (the payload).
- Triggered with `git push` / `gh`: branch `zt-br`, tags `zt-tag1` (light) and `zt-tag2` (annotated), release `zt-rel1`,
  prerelease `zt-rel2`, label `zt-lbl`, issue #23 (open, label, comment, close), milestone `zt-ms` (create, close,
  delete), PR #24 from `zt-prr` with a comment review, a review edit, then deletes of all of them.
- Collector: `python harness/zt_collect.py` -> `out/zt-events/<run>.json`, `<run>.event.json`, `runs.tsv`.
- lci side: `python harness/zt_lci.py <work tree> out/zt-events <out.json>` (Windows and WSL): `lci plan --json
  --event <name>` and `--event-file <real payload>` for every collected payload. PR review replay:
  `harness/zo_local.py ... ef <payload>` (clone of the head branch, detached at the merge commit, `lci run` + `lci plan`).
- `watch` skipped (starring has public side effects). `public` / `fork` skipped (brief).

Run URL base: https://github.com/sankalphs/lci-difftest/actions/runs/<id>

### GitHub contexts per event (main HEAD at the time = 35fa7f0; all jobs passed except the first review run, see notes)

| event | action | run | github.ref | ref_type | github.sha | head_ref / base_ref | event.ref |
|---|---|---|---|---|---|---|---|
| create (branch) | - | 47723366028 | refs/heads/zt-br | branch | 35fa7f0 (the new ref) | '' / '' | zt-br |
| create (light tag) | - | 47723370279 | refs/tags/zt-tag1 | tag | 35fa7f0 | '' / '' | zt-tag1 |
| create (annotated tag) | - | 47723376431 | refs/tags/zt-tag2 | tag | 35fa7f0 (commit, not tag object) | '' / '' | zt-tag2 |
| create (tag made by `gh release create`) | - | 47723378827 | refs/tags/zt-rel1 | tag | 35fa7f0 | '' / '' | zt-rel1 |
| release | created | 47723378565 | refs/tags/zt-rel1 | tag | 35fa7f0 | '' / '' | - |
| release | published | 47723378423 | refs/tags/zt-rel1 | tag | 35fa7f0 | '' / '' | - |
| release (prerelease) | created / prereleased / published | 47723381334 / 47723381326 / 47723381732 | refs/tags/zt-rel2 | tag | 35fa7f0 | '' / '' | - |
| label | created / deleted | 47723383360 / 47723483574 | refs/heads/main | branch | 35fa7f0 | '' / '' | - |
| milestone | created / closed / deleted | 47723387415 / 47723407637 / 47723481153 | refs/heads/main | branch | 35fa7f0 | '' / '' | - |
| issues | opened / labeled / closed | 47723388351 / 47723399473 / 47723406113 | refs/heads/main | branch | 35fa7f0 | '' / '' | - |
| issue_comment | created | 47723404532 | refs/heads/main | branch | 35fa7f0 | '' / '' | - |
| delete (branch, tags) | - | 47723467997, 47723472086, 47723472171, 47723476648, 47723480335 | refs/heads/main | branch | 35fa7f0 (default branch) | '' / '' | zt-br, zt-tag2, ... |
| pull_request_review | submitted | 47723778066 | refs/pull/24/merge | branch | 250fe87 (merge) | **'' / ''** | - |
| pull_request_review | edited | 47724237271 | refs/pull/24/merge | branch | b635609 (merge) | **'' / ''** | - |
| pull_request (control) | opened / synchronize | 47723433221 / 47723773002 / 47724229222 | refs/pull/24/merge | - | merge | zt-prr / main | - |

Notes: `github.head_ref` / `GITHUB_HEAD_REF` are empty for `pull_request_review` (GitHub sets them only for
`pull_request` / `pull_request_target`; the first review run was skipped because its `if:` used `github.head_ref`).
Of the three types in the filter (`published, created, prereleased`), a normal release gave `created` + `published`
and a prerelease gave `created` + `prereleased` + `published` (`released` was not in the filter).
`gh release create` on a new tag also gives a `create` (tag) run.

## 1. `--event-file` takes any payload with a `pull_request` object as a `pull_request` event: a real `pull_request_review` payload runs the `on: pull_request` workflows and skips the `on: pull_request_review` ones, exit 0

- OS: both (Windows plans the same; its leg is `skip:os-mismatch` only because the job is ubuntu-only under `--os-policy strict`).
- Minimal workflows (`fixtures/zt-min-review`, both were on branch `zt-prr` of PR #24):
  ```yaml
  # zt-review.yml
  on:
    pull_request_review:
      types: [submitted, edited]
  jobs:
    dump:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::event_name=${{ github.event_name }}"
  # zt-pr.yml
  on:
    pull_request:
      branches: [main]
      types: [opened, synchronize, edited]
  jobs:
    pr:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::event_name=${{ github.event_name }}"
  ```
- Steps: open a PR, submit a comment review, edit it (`gh api -X PUT repos/<r>/pulls/<n>/reviews/<id> -f body=...`).
  Save the run's `$GITHUB_EVENT_PATH` (here `fixtures/zt-min-review/review-edited.event.json`). In a clone of the head
  branch detached at the merge commit: `lci run --json --event-file review-edited.event.json` (and `lci plan --json ...`).
- Expected (GitHub): run 47724237271: only the `pull_request_review` workflow runs; `github.event_name` =
  `pull_request_review`, `github.event.action` = `edited`, `github.ref` = `refs/pull/24/merge`, `github.sha` = the merge
  commit, `github.head_ref` = `''`, `github.base_ref` = `''`. No `pull_request` run for a review edit.
- Note: the tested branch had `zt-events.yml` (at 85c171a; its `pull_request_review: types: [submitted, edited]` part
  ran on GitHub) and `zt-pr.yml`. `zt-review.yml` above is a reduction of `zt-events.yml`; it did not run on GitHub
  or in lci by itself.
- Actual (lci, Windows + WSL): exit 0, `replay.kind: pull_request`, `source: event-file`, `action: edited`. Plan:
  `zt-events.yml skip skip:event`, `zt-pr.yml run`. WSL leg of `zt-pr.yml` prints `event_name=pull_request`,
  `action=edited`, `head_ref=zt-prr`, `base_ref=main`. No warning that the payload is not a `pull_request` payload.
  With the `submitted` payload (run 47723778066) lci plans nothing (`zt-pr.yml skip:filter`) and exits 0: a silent
  green with no jobs.
- Same code path by reading (not run on GitHub): `pull_request_review_comment` (actions created/edited/deleted),
  `pull_request_review_thread` and `pull_request_target` payloads (`pull_request_target` would run the `on: pull_request`
  workflows with `event_name=pull_request`). ADR 0111 says `--event-file` reads a `pull_request` payload; a webhook
  payload has no event name, so lci guesses it from the keys.
- Likely cause: `internal/cli/replay.go:93-97` (`replayEvent`: `case req.file["pull_request"] != nil: implied =
  EventPullRequest`). A `review`, `comment` or `thread` key tells the review events apart; lci could refuse them (as it
  refuses other payloads) or replay them as their own event.
- Duplicate check: none on sankalphs/lci or Sathvikar01/lci (searched `pull_request_review`, `event-file`,
  `unsupported event`, `--event`). Related: #177 (real `pull_request` payloads), #113 (repository_dispatch refused).
- Worth an issue: yes (low-medium: a wrong event replays silently green; easy fix).

## 2. (enhancement) The non-push events cannot be run, planned or replayed: release, create, delete, issues, issue_comment, label, milestone, pull_request_review, watch

- OS: both.
- Steps: `lci plan --json --event release` (same for `create`, `delete`, `issues`, `issue_comment`, `label`,
  `milestone`, `pull_request_review`, `watch`); `lci plan --json --event-file <real payload>` for every payload above.
- Actual: `--event`: exit 2, `usage.flag_value`: `flag --event wants one of push, pull_request, workflow_dispatch,
  workflow_run, got "release"`. `--event-file` (25 real payloads of release, create, delete, issues, issue_comment,
  label, milestone): exit 2, `usage.flag_value`: `flag --event-file wants a payload with a pull_request or workflow_run
  object`. A push plan lists such a workflow visibly: `status: skip`, `reason: skip:event`, `filter_notes: ["workflow
  has no push trigger"]` (no silent green).
- Expected: a way to replay these events with GitHub's contexts (table above): `release` and `create` use the tag /
  new ref and its commit; `delete`, `issues`, `issue_comment`, `label`, `milestone` use the default branch and its last
  commit; `pull_request_review` uses `refs/pull/<n>/merge` with empty `head_ref` / `base_ref`. The real payloads are in
  `out/zt-events/*.event.json` for tests.
- Likely cause: `internal/workflow/filter.go:33` (`Events`, the `--event` values) and `internal/cli/replay.go:93-100`.
- Duplicate check: same class as #113 (repository_dispatch) and #160 (schedule); #48 (`on: create` not run on a
  branch-creating push) covers the create case for push. Sathvikar01/lci #61 added `--tag` (push of a tag), not release.
- Worth an issue: one enhancement issue for all of them, or a comment on #113 / #160. Low priority.

## Ruled out / matched

- Load-time checks of these events (`release: {branches}`, `create: {types}`, activity types) were done by zf (both accept).
- A workflow with only non-push events is shown as `skip:event` with a note in `lci plan` (visible).
- `branches` / `tags` filters under `create` / `delete` / `release`: not tested at run time, because lci cannot plan
  these events (nothing to compare). Load-time verdicts: see zf.
- `lci plan` of `--event-file` with a payload of another event (release, issues, ...) refuses it with a clear error:
  not a silent run.

## Pushes to sankalphs/lci-difftest main (orchestrator: your local main is behind)

- 35fa7f0 `zt: temporary event workflow (removed later)` (adds `.github/workflows/zt-events.yml`)
- 42bfacf `zt: remove temporary event workflow` (removes it; main has no workflows again)

## Cleanup (verified)

Releases zt-rel1/zt-rel2 deleted with their tags; tags zt-tag1/zt-tag2 and branches zt-br/zt-prr deleted
(`git ls-remote` has no `zt-`); issue #23 closed; PR #24 closed; label zt-lbl and milestone zt-ms deleted; no
workflow on main; repository not starred.

## Fixtures run

| fixture | windows | linux | GitHub |
|---|---|---|---|
| zt-events (main, 25 non-push payloads; not a harness push fixture) | all refused (finding 2) | all refused (finding 2) | runs in the table (out/zt-events/runs.tsv) |
| zt-min-review (PR #24 replay, `harness/zo_local.py ef`) | plan diff (finding 1), job skip:os-mismatch | diff (finding 1) | 47724237271, 47723778066 |
