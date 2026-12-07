# Findings: prefix zo (pull_request / pull_request_target filters with real pull requests)

lci version: `lci 0.0.0-dev+5b2d0a9 (5b2d0a9df5d2..., windows/amd64)`; WSL lci = 5b2d0a9 (brief).

Helpers (new): `harness/zo_gen.py` (fixtures), `harness/zo_pub.py` (commit graph with `zl_pub.build`, a real PR, then
activities: base/head pushes, ready, draft, title, label, retarget, close, reopen; it collects ALL pull_request and
pull_request_target runs of the PR, with a `DIFF::action` marker in every workflow), `harness/zo_local.py` (= `pr_local.py`
+ `lci plan --json` with the same flags), `harness/zo_types.py` (per-activity `lci plan --event-file` vs the GitHub runs).
lci legs replay the LAST activity of the PR:
- `--efraw`: Windows `lci run --event-file <real webhook payload>` (`ctl.yml` prints `$GITHUB_EVENT_PATH` as a `PAYLOAD::` line).
- `--ef`: the same payload with `pull_request.merge_commit_sha` set to GitHub's `github.sha` (see finding 1), Windows + WSL.
- `--pr`: Windows `lci run --pr <n>` (last activity `synchronize`).
All in a clone detached at GitHub's `github.sha`. Reproduce: from `D:\Coding\lci-difftest`: `python harness/zo_gen.py`,
`python harness/zo_pub.py all <fixture>`, then `out/<fixture>--{ef,pr,efraw}/report.md` and `out/<fixture>/gh_runs.json`.
PRs: sankalphs/lci-difftest #12-#22 (closed after the run, branches deleted, label `zo-label` deleted).

---

## 1. `--event-file` with a real `pull_request` webhook payload: `opened` is refused, `synchronize` names the previous merge commit (refused; when that old merge commit is in the clone, lci follows it and silently tests the previous head)

- OS: both (shared code; reproduced on Windows, the `--efraw` legs; WSL uses the same replay code).
- lci version: 0.0.0-dev+5b2d0a9.
- Minimal workflow (fixture `zo-min-payload`: base `A`; head `H1` adds `h/a.txt`; PR opened; then head `H2` adds `h/b.txt`):

```yaml
name: ctl
on:
  pull_request:
jobs:
  j:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::sha=${{ github.sha }}"
          echo "DIFF::pr_merge_sha=${{ github.event.pull_request.merge_commit_sha }}"
      - if: runner.os == 'Linux'
        shell: bash
        run: python3 -c "import json,os;print('PAYLOAD::'+json.dumps(json.load(open(os.environ['GITHUB_EVENT_PATH'])),separators=(',',':')))"
```

- Expected (GitHub): the webhook payload that GitHub gives the job does not name the tested merge commit:
  - `opened`: `merge_commit_sha` = null, `mergeable` = null; `github.sha` = `ac32478` (the merge of `H1`).
    https://github.com/sankalphs/lci-difftest/actions/runs/47718405725
  - `synchronize`: `merge_commit_sha` = `ac32478` (the merge of the PREVIOUS head `H1`); `github.sha` = `111e65a` (the merge of `H2`,
    the commit that GitHub tests). https://github.com/sankalphs/lci-difftest/actions/runs/47718486373
  - Same in every synchronize of every zo fixture (`zo-mergein`: 3 synchronize payloads, each `merge_commit_sha` = the `github.sha` of
    the activity before; https://github.com/sankalphs/lci-difftest/actions/runs/47717217037). Other activities (`ready_for_review`,
    `converted_to_draft`, `edited` (title and base retarget), `labeled`, `closed`, `reopened`; `out/zo-types/gh_runs.json`) carry
    `merge_commit_sha` = `github.sha` (checked per run); only `opened` (null) and `synchronize` (previous merge) do not.
- Actual (lci, payload file = the real `$GITHUB_EVENT_PATH`, in a clone with `refs/pull/21/merge` and `/head` fetched):
  - `opened`: `lci plan --json --event-file payload-opened.json` -> `usage.no_merge_commit` "pull request 21 has no merge commit: GitHub
    makes one only for a mergeable pull request, so it may have a conflict"; hint "update the branch". The PR is mergeable and GitHub ran.
  - `synchronize`, work tree at the real merge `111e65a`: `usage.no_merge_commit` "the merge commit ac32478 ... is not in this repository",
    hint `git fetch origin refs/pull/21/merge refs/pull/21/head` (that fetch gives `111e65a`, not `ac32478`). After
    `git fetch origin ac32478`: `usage.flag_value` "the work tree is at 111e65a, not at its merge commit ac32478", hint
    `git checkout --detach ac32478` (details say `"flag": "--pr"` although the flag was `--event-file`).
  - Following that hint (the old merge commit must be local: here fetched by SHA; a clone that fetched `refs/pull/21/merge` before the
    push has it too): `lci run --json --event-file payload-synchronize.json` -> ok, `sha` = `ac32478`, `ctl.yml/j` success. lci tested
    the merge of the previous head: the work tree has no `h/b.txt`, while `github.event.pull_request.head.sha` in the same payload is `H2`.
    A synchronize payload replay never tests the pushed commit.
- `--pr <n>` is not affected (it reads `merge_commit_sha` from the API, which is current). With `merge_commit_sha` replaced by
  `github.sha`, all fixtures match (the `--ef` legs).
- ADR 0111 says `--event-file` reads "a pull_request webhook payload (a fixture)" and a null `merge_commit_sha` is `usage.no_merge_commit`.
  But a real webhook payload of the default activities (opened, synchronize) never names the tested merge commit, so the documented input
  cannot be replayed (opened), or is replayed against the wrong commit (synchronize).
- Likely cause: `internal/cli/replay.go:294` `pullRequestFromObject` takes `MergeSHA` from `merge_commit_sha` as is; `needMergeCommit`
  (`replay.go:236-261`) only checks that the commit exists and sets `HeadSHA` from `merge^2` only when the payload has no head sha. It does
  not check that `merge^2` = `pull_request.head.sha`. A fix: for `--event-file`, when `merge_commit_sha` is null or its second parent is not
  `head.sha`, use `refs/pull/<n>/merge` (fetch it, as `--pr` does) if its second parent is `head.sha`, else refuse with a hint that names
  the stale payload. Minor: `checkReplayWorkspace` (`replay.go:497-499`) names `--pr` in the error details for an `--event-file` run.
- Duplicate check: none. Searched sankalphs/lci and Sathvikar01/lci for "event-file merge commit", "webhook payload merge_commit_sha",
  "no_merge_commit", "event-file pull_request payload": only #76 (`--pr` before/after), #77, #113, S#895 (rerun of a PR replay). k.md
  "Ruled out" saw the stale `merge_commit_sha` value but did not replay the payload (its event file held the API object).

## 2. (scope for #171) `branches:` patterns that GitHub refuses are also accepted: `branches: ['fx/[!q]*']` is a silent no-match

- OS: both. Fixture `zo-mergein` (`bad_br.yml`, `bad_paths.yml`).

```yaml
on:
  pull_request:
    branches: ['fx/[!q]*']      # bad_paths.yml: paths: ['h/[!x].txt']
```

- Expected (GitHub): the workflow file is refused on every push (failed run, no jobs; GitHub lists these runs under `push`, also for an
  `on: pull_request`-only file): https://github.com/sankalphs/lci-difftest/actions/runs/47717210839 (bad_br),
  https://github.com/sankalphs/lci-difftest/actions/runs/47717212046 (bad_paths).
- Actual (lci `plan --event-file`, both hosts): no error; `bad_br` `skip:filter` "branches: fx/zo-mergein-base does not match [fx/[!q]*]",
  `bad_paths` `skip:filter` "paths: no changed file matches [h/[!x].txt]".
- Cause: same as #171 (`internal/workflow/filter.go` `compileGlob` copies `[...]` into a Go regexp; `badPattern` does not refuse `[!`).
  #171 names only `paths`; the same check is missing for `branches`/`branches-ignore` (and `tags`), and for the `pull_request` event.
  Suggest a comment on #171, not a new issue.

---

## Ruled out / matched (no finding)

- Merge base for `paths` on pull_request (all MATCH, `--ef` both hosts and `--pr` Windows):
  - base merged into the head, base moved again after (`zo-mergein`): only `h/**` counts; `b1/**`, `b2/**` not; `paths-ignore: [h/**]` no run.
  - same change on both sides (`zo-same`): GitHub uses the three-dot diff (`s/same.txt` counts although the merge does not change it), as lci.
  - zero net diff (change + revert, `zo-zero`): no path-filtered workflow runs (`**`, `paths-ignore: [nothere/**]`, `z/**`), as lci.
  - forced push that drops a file of the old head (`zo-force`): only the new file counts, as lci (zl finding 1 / #168 does not hit PRs).
  - criss-cross merge, two merge bases (`zo-criss`, `zo-criss2` with swapped dates): GitHub Actions used `H1` in one and `B1` in the other
    (the newer merge base both times); `git diff base...head` picks the same one (git warns "multiple merge bases, using ..."). MATCH.
    Note: the PR files API (`pulls/13/files`) listed `h1/f.txt`, `h3/f.txt` for `zo-criss` while Actions ran `c_b1` (base `H1`): GitHub
    itself differs between the UI file list and the Actions filter. Not lci.
  - 3001 changed files (`zo-many`): files #300, #301, #3000 count, #3001 does not (`m3001`, `mign` not run), as lci's `DiffFileLimit`.
- zl carry-overs on pull_request:
  - root file `HEAD` (zl F2 / #169; `zo-headfile`, head adds `HEAD` + `docs/x.md`): GitHub ran `hf_docs`, not `hf_none`
    (https://github.com/sankalphs/lci-difftest/actions/runs/47719353571); `--ef` both hosts and `--pr` MATCH. Plain
    `lci plan --event pull_request` (default branch pointed at the base with `git remote set-head`): `changed_known: true`, 2 files,
    `hf_docs` match, `hf_none` no-match. The PR path uses explicit SHAs / `base...HEAD`, not the failing `git log HEAD`. Not hit.
  - forced push (zl F1 / #168): not hit (`zo-force`, three-dot diff from the API head sha).
  - new-branch base (zl F3/F6, #170/#172): not applicable; a PR replay diffs `merge^1...head` (`replay.go:478`), `PushBase` is push only.
  - invalid class patterns (#171): hit, also for `branches` (finding 2).
- `types` with real payloads per activity (`zo-types`, `harness/zo_types.py`, draft PR): opened, ready_for_review, converted_to_draft,
  edited (title), labeled, edited (base retarget, `branches` sees the new base), closed, reopened, synchronize; `types: [ready_for_review,
  converted_to_draft]` + `paths`. All 9 activities: same workflow set as GitHub (with `merge_commit_sha` fixed, finding 1).
- `branches: ['refs/heads/<base>']` on pull_request: GitHub does not run it; lci no-match. `branches: [<head branch>]`: neither runs.
- Merge conflict (`zo-conflict`): after the base conflicts, the API has `merge_commit_sha: null`, `mergeable: false`; GitHub runs no
  pull_request workflow for the next head push; `lci run --pr 17` refuses with `usage.no_merge_commit` ("may have a conflict"). Not stale.
- `pull_request_target` (not tested; candidate enhancement, no run URL): GitHub made no pull_request_target runs at all for these PRs
  (`tgt.yml` on the base branch only). Cause: since 2025-12-08 GitHub takes the pull_request_target workflow file and checkout commit
  from the default branch (https://github.blog/changelog/2025-11-07-actions-pull_request_target-and-environment-branch-protections-changes/),
  and since 2026-12-02 public repositories block the trigger by default
  (https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2). `main` of lci-difftest is harness only.
  lci cannot run the event at all: `--event pull_request_target` is `usage.flag_value`, and `--pr` skips such workflows (`skip:event`
  "workflow has no pull_request trigger"), so a red pull_request_target workflow is never tested before `lci push`. Not filed before
  (no issue found for "pull_request_target"; S#553 was about its types filter). Like #113/#160, an enhancement candidate.
- Context markers (`ctl.yml`): ref, ref_name, base_ref, head_ref, sha, number, head/base sha+ref, draft, state, commits, changed_files,
  MATCH for the last activity of every fixture; per activity of zo-types (`harness/zo_types_run.py`: `lci run --event-file` with each
  real payload, merge fixed): action, ref, base_ref (also after the retarget), head_ref, draft, state, label, changes.base/title, number,
  head sha MATCH for all 9 activities. Differences by design/known: `actor`/`triggering_actor` empty (ADR 0032/0085, d.md); `--pr` `sender` empty
  (identity only with `--hosted`, ADR 0085); `--pr` `before`/`after` empty (#76); `--pr` `mergeable` true vs webhook null (API object, ADR 0111); `merge_commit_sha` (finding 1).

## Fixtures run

Columns: `--ef` (fixed payload) windows / linux; `--pr` windows; `--efraw` windows.

| fixture | windows | linux | notes |
|---|---|---|---|
| zo-mergein | MATCH (filters) | MATCH | `--efraw`: F1; bad_br/bad_paths: F2; markers: design |
| zo-criss | MATCH | MATCH | `--efraw`: F1 |
| zo-criss2 | MATCH | MATCH | `--efraw`: F1 |
| zo-zero | MATCH | MATCH | `--efraw`: F1 |
| zo-same | MATCH | MATCH | `--efraw`: F1 |
| zo-force | MATCH | MATCH | `--efraw`: F1 |
| zo-many | MATCH | MATCH | `--efraw`: F1 |
| zo-types | MATCH (9 activities, plan) | MATCH (last activity) | `--efraw`: F1 |
| zo-conflict | MATCH (lci refuses, GitHub runs nothing) | not run | by hand |
| zo-headfile | MATCH | MATCH | `--efraw`: F1; plain plan by hand: MATCH |
| zo-min-payload | MATCH with fixed payload; raw payload F1 | MATCH with fixed payload | F1 minimal |

Markers counted as design in every row: actor, triggering_actor, sender/before/after (`--pr`), mergeable (`--pr`), pr_merge_sha (`--ef`).
