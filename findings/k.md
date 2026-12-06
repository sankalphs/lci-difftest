# Findings k: the `pull_request` event (real pull requests)

Method: helper `harness/pr_k.py` (+ `harness/pr_local.py`). Per fixture: base branch `fx/k-<name>-base`
(B0), head branch `fx/k-<name>` = B0 + one change commit (H1), optional base update after the fork (B1),
PR head -> base (`gh pr create`), then an empty commit H2 on the head (activity `synchronize`, the
default activity of `--pr`). Compared against the GitHub runs with `event=pull_request, head_sha=H2`.
lci runs in a fresh clone of the head branch, after `git fetch origin refs/pull/<n>/merge refs/pull/<n>/head`
and `git checkout --detach <merge sha>`:
- `--pr` variant: Windows `lci run --pr <n>`; WSL `lci run --event-file event.json` (WSL has no `gh`).
  event.json = `{action: synchronize, number, before: H1, after: H2, pull_request: <API pulls/n>, repository}`.
- `--plain` variant: on the head branch, `lci run --event pull_request` (synthetic, ADR 0032).
lci versions: Windows `lci 0.0.0-dev+1bd0c06`, WSL `lci 0.0.0-20261206102113-bfbcbe4` (same tree).
PRs: sankalphs/lci-difftest #1, #4-#11 (all closed, branches deleted) (#2, #3 were replaced after a harness push failure).

## 3. `lci run --pr <n>` on an up-to-date head branch: every `actions/checkout` fails ("the work tree changed during the run")

- OS: windows (the only side with `gh` for `--pr`; the check is OS-independent code).
- lci version: 0.0.0-dev+1bd0c06.
- Minimal workflow (fixture `k-min-pr-headtree`: base app.txt `v1`, head changes it to `v2`, the base did not move):
```yaml
name: co
on: pull_request
jobs:
  build:
    runs-on: windows-latest   # matrix ubuntu/windows in the fixture
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: echo "DIFF::app=$(cat app.txt)"
```
- Steps: open a PR head -> base. In a clone of the head branch (checked out on the branch, the usual developer
  state, no other step): `lci run --json --pr <n>`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47650416642): job success, `app=v2`.
  lci itself accepts this work tree: ADR 0111 and `checkReplayWorkspace` (`internal/cli/replay.go:486`) allow a
  work tree whose TREE equals the merge commit's tree (it refuses with `usage.flag_value` only when the tree
  differs; seen for `k-merge`, where the base moved).
- Actual (lci `--pr 11`): the run starts, then the checkout step fails in every job:
  `checkout: the workspace HEAD is dc25a11c66ce, not the tested commit b85cee2cb929 (the work tree changed during the run)`.
  Job failure, next steps `skip:previous-failure`, lci exit 1. Same in `k-ctx` (`--pr 1`, both jobs).
  The same PR passes after `git checkout --detach <merge>` or with `--isolate` (MATCH).
- Likely cause: `internal/shims/checkout.go:56` compares the HEAD commit with `c.Git.SHA` (= the merge commit in a
  PR replay), while `internal/cli/replay.go:494` admits a work tree by tree equality (HEAD = head commit). The two
  checks disagree; the shim should accept HEAD when its tree is the merge tree in a PR replay (or the pre-check
  should require the merge commit).
- Duplicate check: none. Searched "work tree changed during the run", "checkout workspace HEAD tested commit",
  "pr head branch merge tree checkout" in sankalphs/lci and Sathvikar01/lci: only #62. findings/h.md mentions the
  same message for a `git commit` inside a job (different cause, ADR 0040).

## 1. `--pr`: `github.event.after` (and `before`) are empty for a synchronize replay

- OS: both (seen on Windows, the only side with `gh`; the code is shared).
- lci version: 0.0.0-dev+1bd0c06.
- Minimal workflow (fixture `k-min-pr-event`):
```yaml
name: ev
on: pull_request
jobs:
  ev:
    runs-on: ubuntu-latest   # matrix ubuntu/windows in the fixture
    steps:
      - shell: bash
        run: |
          echo "DIFF::before=${{ github.event.before }}"
          echo "DIFF::after=${{ github.event.after }}"
          echo "DIFF::after_is_head=${{ github.event.after == github.event.pull_request.head.sha }}"
      - if: github.event.before != ''
        shell: bash
        run: echo "DIFF::has_before=yes"
```
- Steps: open a PR, push one more commit to its head (synchronize). In a clone at the merge commit:
  `git fetch origin refs/pull/<n>/merge refs/pull/<n>/head; git checkout --detach <merge>; lci run --pr <n>`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47649871776): the activity is
  `synchronize`, so the payload has `before` = the old head sha and `after` = the new head sha.
  `before=5975505…`, `after=2c7b08c…` (= head.sha), `after_is_head=true`, step `has_before` runs.
- Actual (lci `--pr 10`): `before=''`, `after=''`, `after_is_head=false`, step `has_before` skipped (`skip:if-false`).
  lci itself sets `action: synchronize` (ADR 0111 default), so the payload is a synchronize payload without its
  two synchronize fields. `after` is known (the head sha), so at least `after` should be set. `before` is not in
  the API object (lci cannot know it). With `--event-file` the fields of the file are used (matches).
  Borderline design: ADR 0032 lists the small synthetic payload, and ADR 0111 says the API object wins; neither
  names `before`/`after`. Low severity, but `if: github.event.before != ''` / `after` logic differs.
- Also seen in `k-ctx` (https://github.com/sankalphs/lci-difftest/actions/runs/47649007697): markers
  `before`, `after`, `ev_before` (event file `before` = None).
- Likely cause: `internal/runner/event.go:125` `replayPullRequest` builds `action`, `number`, `pull_request`,
  `repository` only; no `after` (= `pr.HeadSHA`) and no `before`.
- Duplicate check: none. Searched sankalphs/lci and Sathvikar01/lci for "pull_request before after",
  "--pr payload", "pr replay event": only #62 (the PR replay feature) and #895 (rerun of a PR replay), not this.

## 2. PR replay: `actions/checkout` with `ref: ${{ github.head_ref }}` keeps the merge commit tree

- OS: both.
- lci version: 0.0.0-dev+1bd0c06 (Windows), bfbcbe4 (WSL).
- Minimal workflow (fixture `k-min-headref-checkout`; base.txt is `base v1` at the fork, the base branch then
  changes it to `base v2`, the head adds head.txt):
```yaml
name: co
on: pull_request
jobs:
  head-branch:
    runs-on: ubuntu-latest   # matrix ubuntu/windows in the fixture
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{ github.head_ref }}
      - shell: bash
        run: |
          echo "DIFF::is_head_sha=$([ "$(git rev-parse HEAD)" = "${{ github.event.pull_request.head.sha }}" ] && echo yes || echo no)"
          echo "DIFF::base_txt=$(cat base.txt)"
          test "$(cat base.txt)" = "base v1"
```
- Steps: as above, `lci run --pr <n>` (Windows) or `lci run --event-file event.json` (WSL), in a clone
  detached at the merge commit.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47649847261): checkout gets the
  head branch: `is_head_sha=yes`, `base_txt=base v1`, job success.
- Actual (lci): the checkout step is `success` with no gap and no note, but the work tree stays the merge
  commit: `is_head_sha=no`, `base_txt=base v2`, the test step fails (exit 1), job failure.
  For comparison, `ref: ${{ github.event.pull_request.head.sha }}` and `ref: ${{ github.event.pull_request.base.ref }}`
  are reported as the gap `unsupported:checkout-ref` (fixture `k-checkout`, run 47649399401). The head branch
  name is a silent wrong result instead of a gap.
- Likely cause: `internal/shims/checkout.go:247` `sameRef` counts `g.HeadRef` (the PR head branch) as a name
  of the tested commit. That holds for the synthetic `--event pull_request` (tested commit = HEAD = head
  branch), but not for a PR replay, where the tested commit is the merge commit (`refBranch` line 267 has
  the same assumption). Used at checkout.go:61 (shared work tree) and :147 (fresh checkout): both confirmed,
  the second with `lci run --pr 9 --isolate` (same diff). ADRs 0040, 0082, 0111 do not mention `head_ref`.
- Duplicate check: none. Searched "checkout head_ref", "checkout ref pull request merge", "sameRef" in both
  repos: only #519 (short SHA ref) and #62.

## Ruled out
- `github.event.pull_request.merge_commit_sha` (k-ctx): GitHub's webhook payload holds the merge commit of the
  previous head (`eeb5c40`), while `GITHUB_SHA` is the new one. lci uses the API value (= `GITHUB_SHA`). A GitHub
  quirk, not an lci bug.
- `k-ctx` linux `fail (ubuntu-latest)`: GitHub `cancelled` = fail-fast race with the Windows leg (no
  `fail-fast: false`). Not lci.
- `k-if` job `job-ready-only` (matrix job skipped by `if:`): GitHub shows one job, lci one per leg = #39.
- `k-checkout`: `ref:` = head sha / base branch → `unsupported:checkout-ref` gap (ADR 0040 / documented).
- `--plain` (`--event pull_request` without `--pr`): number 0, `refs/pull/0/merge`, sha = HEAD, base = the
  default branch `main`, small payload (no title/draft/state/fork), `git branch` = head branch: all per ADR 0032.
  So base-branch filters use `main`, and path filters run (the fixture branches share no history with `main`).
  `k-merge`: the merge-only failure passes in plain mode (tests the head alone) = the reason for `--pr`.
- Matched with `--pr`/`--event-file`: github.ref/ref_name/ref_type, head_ref/base_ref and GITHUB_HEAD_REF/BASE_REF,
  github.sha = merge commit, event.number/action, pull_request.head/base sha+ref, title, draft (draft PR), fork,
  state, merged, labels, workflow_ref/workflow_sha, GITHUB_REF_PROTECTED, merge parents, files from both sides,
  `branches`/`branches-ignore` (base filter, globs), `paths`/`paths-ignore` (three-dot diff: base-only changes do
  not count; deleted file, rename, `!` negation, `*.md` vs `**.md`), `types` (opened/synchronize/labeled/closed/
  [synchronize, edited] with workflow_dispatch), `on: push` only not run, `pull_request_target` not run,
  the merge-only test failure (k-merge) and job/step `if:` on PR fields.

## Fixtures

Columns: `--pr` variant (Windows `--pr`, linux `--event-file`). Plain variant: only design diffs (see Ruled out).

| fixture | windows | linux |
|---|---|---|
| k-ctx | 4 diffs: before/after (#1), ev_merge_sha (ruled out) | 2 diffs: ev_merge_sha, fail-fast race (ruled out) |
| k-filter | MATCH | MATCH |
| k-paths | MATCH | MATCH |
| k-merge | MATCH | MATCH |
| k-if | 1 diff: #39 | 1 diff: #39 |
| k-checkout | checkout-ref gap (design) + head_ref checkout (#2) | same |
| k-min-headref-checkout | #2 | #2 |
| k-min-pr-event | #1 | MATCH |
| k-min-pr-headtree | MATCH (detached at merge); head branch `--pr`: #3 | MATCH |

Extra Windows legs (head branch, no prefetch): `k-ctx` `--pr` = #3; `k-merge` `--pr` = `usage.flag_value`
refusal (design, ADR 0111); `k-merge --pr --isolate` = MATCH; `k-min-headref-checkout --pr --isolate` = #2;
`k-filter` `--event-file` with `action: opened` vs the opened runs (head sha H1) = MATCH (types opened ran,
synchronize-only did not). Host memory errors (`git clone` malloc failed) hit 3 legs; they were rerun.
