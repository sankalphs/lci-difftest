# Findings yi: events other than push (closed pull requests, refused events)

lci: Windows `0.0.0-dev+5b2d0a9`, WSL `0.0.0-20261206211229-5b2d0a9df5d2` (same commit 5b2d0a9).

Method: `findings/yi_pr.py` (reuses `harness/zl_pub.py` / `zo_pub.py`). It opens a real PR from `fx/<name>` into `fx/<name>-base`,
then merges it (merge, squash or rebase) or closes it without a merge. It saves the real `closed` payload that GitHub gave
`ctl.yml` (`fixtures/<name>/closed.event.json`) and runs lci in a fresh clone:
- `--closed`: `lci run --event-file closed.event.json`, detached at GitHub's `github.sha` (Windows + WSL).
- `--closediso`: the same with `--isolate`, on the head branch (Windows + WSL for yi-min-merged).
- `--closedpr`: `lci run --pr <n>` (Windows; WSL has no gh).
`findings/yi_local.py` is the lci leg. `findings/yi_nofetch.sh` (+ `yi_wsl.sh`) runs the replays in a clone with no pre-fetch.
Logs: `findings/out_yi_1.log` .. `out_yi_6.log`. Reports: `out/<name>--closed*/report.md`.

## 1. `--isolate` checkout of a merged pull request replay (`closed`, `merged: true`) detaches HEAD; GitHub checks out the base branch

- Severity: low. OS: both.
- lci claims `github.ref` = `refs/heads/<base>` for a merged `closed` activity (ADR 0111, Sathvikar01/lci#856), and that part matches.
  But the fresh checkout of `actions/checkout` (no `ref:`) still detaches HEAD as for `refs/pull/N/merge`.
- Minimal workflow (`fixtures/yi-min-merged`, branch `fx/yi-min-merged`, PR #29 merged into `fx/yi-min-merged-base`):
  ```yaml
  on:
    pull_request:
      types: [closed]
  jobs:
    j:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      steps:
        - uses: actions/checkout@v4
        - shell: bash
          run: |
            echo "DIFF::ref=${{ github.ref }}"
            echo "DIFF::branch=$(git branch --show-current)"
  ```
- Steps:
  1. `git clone -b fx/yi-min-merged https://github.com/sankalphs/lci-difftest && cd lci-difftest`
  2. `lci run --json --no-cache --isolate --event-file <D:\Coding\lci-difftest>/fixtures/yi-min-merged/closed.event.json`
     (the real webhook payload of PR #29, `action: closed`, `merged: true`; it is in the fixture folder, not on the published branch).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47826519013): `ref=refs/heads/fx/yi-min-merged-base`,
  `branch=fx/yi-min-merged-base`. The checkout fetches `refs/heads/<base>` and makes the local branch.
  Same in the broad fixtures for merge, squash and rebase merges: runs 47824800755, 47824802964, 47824805383.
- Actual (lci, Windows and WSL): `ref=refs/heads/fx/yi-min-merged-base` (match), `branch=` (detached HEAD).
- Without `--isolate`, the branch is that of the user's work tree (detached at the merge commit as the lci hint says). This is ADR 0040 design, not part of this finding.
- Likely cause: `internal/shims/checkout.go:124-131` (`checkoutFresh`). When `HeadRef != ""` (any pull_request event), `branch` is cleared
  unless `ref:` names the head branch. That is the fix of Sathvikar01/lci#252 for `refs/pull/N/merge`. It does not cover a merged replay,
  whose `c.Git.Ref` is `refs/heads/<base>` (`planner.Options.Ref`, `internal/planner/replay.go:177`). The fix: when `c.Git.Ref` starts with
  `refs/heads/`, take `refBranch(c.Git.Ref)`.
- Duplicate check: `gh issue list -R sankalphs/lci --search "isolate checkout pull request"` gives #75 and #77 (other cases).
  Sathvikar01/lci#252 (closed) is the detach rule; Sathvikar01/lci#856 (closed) is the merged ref. No issue for their combination. New.

## 2. (low) Closed, unmerged pull request: lci gets the merge commit only from `refs/pull/N/merge`, which GitHub deletes on close; it never tries the SHA, and the hint names the deleted ref

- Severity: low (`types: [closed]` workflows of unmerged PRs; a fetch by SHA by hand works around it). OS: `--event-file` refusal on
  both hosts; `--pr` Windows only (WSL has no gh: `env.tool_missing`).
- Fixture: `fixtures/yi-min-unmerged` (branch `fx/yi-min-unmerged`, same `ctl.yml` as finding 1), PR #30 closed without a merge.
  The real payload is `fixtures/yi-min-unmerged/closed.event.json` (in the fixture folder, not on the published branch).
- Steps:
  1. `git clone -b fx/yi-min-unmerged https://github.com/sankalphs/lci-difftest && cd lci-difftest`
  2. `lci plan --json --pr 30` (or `lci run --json --pr 30 --isolate`)
  3. `git fetch origin refs/pull/30/merge refs/pull/30/head` (the hint)
  4. `git fetch origin e47e3bd0907b689345f8d9f58a0ef0b6640d1f1a && git checkout --detach e47e3bd && lci run --json --event-file <closed.event.json>`
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47826565542): the `closed` workflow runs with
  `ref=refs/pull/30/merge`, `sha=e47e3bd…` (= `pull_request.merge_commit_sha`, the last test merge commit). After the close,
  `git ls-remote origin 'refs/pull/30/*'` lists only `refs/pull/30/head`. `git fetch origin <sha>` works (`fetch-sha-ok commit`,
  `out_yi_5.log`). Caveat: this was observed minutes after the close; the commit has no ref and GitHub may prune it later.
- Actual (lci, fresh clone, `findings/yi_nofetch.sh`, `out_yi_5.log`):
  - Step 2 (Windows) gives `usage.no_merge_commit` "the merge commit e47e3bd of pull request 30 is not in this repository",
    hint `git fetch origin refs/pull/30/merge refs/pull/30/head`.
  - Step 3 fails: `fatal: couldn't find remote ref refs/pull/30/merge` (`out/yi-min-unmerged--closed/windows.json` `notes`; same for PR #27).
  - Step 4 (fetch by SHA): the replay MATCHES GitHub on Windows and WSL (`out/yi-min-unmerged--closed`, `out/yi-close--closed`).
  - `--event-file` + `--isolate` without the commit also refuses with the same hint (Windows and WSL).
- Likely cause: `internal/cli/replay.go:244-249` (`needMergeCommit`) fetches `refs/pull/<n>/merge` and `refs/pull/<n>/head` in ONE `git fetch`.
  The missing merge ref fails the whole fetch, and lci does not try `git fetch origin <merge_commit_sha>`. The hint names the same refs.
  The `--event-file` path does not fetch at all (`replay.go:145`, `fetch=false`). That is ADR 0111 design ("`--event-file` works offline when
  the commits exist") and not specific to closed PRs, so only its hint is part of this finding.
- Duplicate check: #177 (event-file opened/synchronize merge sha) has a different cause. Searches "no_merge_commit", "closed pull request",
  "refs/pull merge deleted" on both repos give nothing else. New.

## 3. (low, design question) `--pr <n>` on a merged or closed pull request replays `synchronize` and pairs `refs/pull/N/merge` with the real merge commit on base

- OS: Windows (`--pr` needs gh).
- ADR 0111 documents the default activity `synchronize` for `--pr`. The question is the combination with a closed PR, which GitHub never produces.
- Fixture: `fixtures/yi-min-merged` (`ctl.yml` with `types: [closed]`, `sync.yml` with no `types`), PR #29 merged.
- Steps: `git clone -b fx/yi-min-merged https://github.com/sankalphs/lci-difftest && cd lci-difftest && git checkout --detach e1fdb5b856e3ff366262771087110b24b79a2e60 && lci run --json --pr 29`
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47826519013): only the `closed` activity, on
  `refs/heads/fx/yi-min-merged-base`. For an unmerged closed PR (#30, run 47826565542): `closed` on `refs/pull/30/merge`.
- Actual: `replay.pull_request.action = synchronize`. `ctl.yml` (`types: [closed]`) does not run. `sync.yml` runs with `action=synchronize`,
  `ref=refs/pull/29/merge` (a ref that GitHub deleted). `github.sha` is the real merge commit on the base branch, and
  `pull_request.state` = `closed`, `merged` = `true` (API object). No warning and no gap; exit 0. Same for squash (#28), rebase (#25) and
  unmerged close (#27) (`out/*--closedpr`).
- Possible lci behavior: for a closed PR, replay `closed` (with the ADR 0111 merged ref), or warn that the PR is not open and point to `--event-file`.
- Likely cause: `internal/cli/replay.go:295` (`pullRequestFromObject` sets `Action: workflow.PullRequestActivity`). `resolvePR` does not read `state`/`merged`.
- Duplicate check: none ("--pr closed", "merged pull request").

## Comment candidates

- Comment on #177 (scope): for `closed` payloads, the stale merge SHA does not occur. In all 6 real `closed` payloads (merge, squash, rebase,
  unmerged), `pull_request.merge_commit_sha` = `github.sha`, and `--event-file` with the raw payload MATCHES. #177 affects opened/synchronize only.
- #186 / #113 / #160 already cover release, repository_dispatch and schedule (see Ruled out). Nothing new to add.

## Checked and matching

`--event-file` with the real `closed` payload, detached at `github.sha`, Windows and WSL (all MATCH except the `branch` marker, which is design here: the detached user work tree, see Ruled out):
| fixture | PR | close kind | windows | linux |
|---|---|---|---|---|
| yi-merge | #26 | merge commit | only `branch` (design) | same |
| yi-squash | #28 | squash | same | same |
| yi-rebase | #25 | rebase | same | same |
| yi-close | #27 | closed, not merged | MATCH | MATCH |
| yi-min-merged | #29 | merge commit | only `branch` (design) | same |
| yi-min-unmerged | #30 | closed, not merged | MATCH | MATCH |

Matched values (`ctl.yml`): `github.event_name`, `action`, `ref`/`GITHUB_REF` (`refs/heads/<base>` merged, `refs/pull/N/merge` unmerged),
`ref_name`, `ref_type`, `base_ref`/`head_ref` and the env vars, `sha`/`GITHUB_SHA` (= `merge_commit_sha`: merge commit, squash commit,
last rebased commit), `workflow_ref`/`workflow_sha` (+ env), `event.number`, `pull_request.number/state/merged/merged_at/merge_commit_sha/
head.sha/head.ref/base.sha/base.ref/draft/labels`, checked-out HEAD = sha, parent count (2 merge, 1 squash, 1 rebase, 2 unmerged test merge),
HEAD subject, files. Filters on `closed`: `types: [closed]` vs no `types` (default types skip closed), `paths: [src/**]` runs and `[b/**]` does not
(the base-only change does not count; squash/rebase too), `branches: ['fx/yi-*-base']` runs and `[main]` does not, step `if:` on
`pull_request.merged` (planted `exit 3` only when merged: failure on GitHub and lci).
`--isolate` legs: same as the plain legs except F1 (`out/*--closediso`; yi-close iso MATCH once the commit was fetched).

Earlier children already matched opened/synchronize contexts and filters (findings/k.md, zo.md: 9 activities, paths/branches/types, merge
parents, draft, labels) and workflow_run fields/filters (findings/x.md, #125-#127). These were not rerun.

## Ruled out

- `pull_request_target`, `release`, `repository_dispatch`, `schedule`, `merge_group`: `lci plan --event <e>` is `usage.flag_value`
  ("wants one of push, pull_request, workflow_dispatch, workflow_run"). `--event-file` with a repository_dispatch or release payload is
  `usage.flag_value` ("wants a payload with a pull_request or workflow_run object"). A plain push run lists such workflows as `skip:event`
  (no gap), the same as GitHub (they do not run on push). Covered by #113 (repository_dispatch), #160 (schedule), #186 (release etc.), and the ZO note
  (pull_request_target blocked by GitHub by default since 2026-12-02). A pull_request_target payload has the same shape as pull_request,
  so `--event-file` takes it as pull_request; that is the #185 root cause, and lci cannot tell them apart. Not a new finding.
- `types:` filters of the refused events: nothing to compare (lci cannot run them). Load-time acceptance of their `on:` keys is #158 / XM.
- merge_group: GitHub needs a merge queue (organization repositories only); sankalphs/lci-difftest is a user repository. Not testable on GitHub.
- workflow_run, repository_dispatch and schedule trigger only from workflow files on the default branch. This child may not commit to `main`,
  so they were not run on GitHub. workflow_run replays are covered by X (#125-#127). To test them, the orchestrator must put the downstream files on `main` for a short time, as X did.
- `branch` marker without `--isolate`: lci tests the user's work tree (detached at the merge commit, as the lci hint says); ADR 0040/0111 design.
- Host `git fetch` OOM (global `http.postBuffer` 1 GB) hit 4 Windows legs of run 1; they were rerun with `-c http.postBuffer=1048576` (out_yi_2.log).
  lci's own `git fetch` in `needMergeCommit` uses the global config. With low memory it can fail the same way (environment).

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| yi-merge (`--closed` / `--closediso` / `--closedpr`) | branch (design) / F1 / F3 | branch (design) |
| yi-squash | branch (design) / F1 / F3 | branch (design) |
| yi-rebase | branch (design) / F1 / F3 | branch (design) |
| yi-close | MATCH / MATCH (pre-fetched) / F3 | MATCH |
| yi-min-merged | branch (design) / F1 / F3 | branch (design) / F1 |
| yi-min-unmerged | MATCH / MATCH (pre-fetched) / F3; no pre-fetch: F2 | MATCH; no pre-fetch: F2 (`--event-file`) |
| probe (local only, scratch repo) | refused events: usage errors (Ruled out) | - |

## Cleanup state

- PRs #25-#30: all closed (#25/#26/#28/#29 merged into their fx/yi-*-base branches, #27/#30 closed). No open PR.
- Branches deleted: fx/yi-{merge,squash,rebase,close}{,-base}. Kept as evidence: fx/yi-min-merged(-base), fx/yi-min-unmerged(-base).
- Label yi-lbl deleted. No releases, tags, dispatch events or schedule workflows were made.
- Note: `zo_pub`-style `git push --delete` cleanup fails on this host (1 GB postBuffer OOM); branches were deleted via `gh api -X DELETE .../git/refs/heads/<b>`.
