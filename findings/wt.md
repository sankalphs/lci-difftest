# WT findings: events other than push / pull_request / workflow_dispatch

lci: Windows `lci 0.0.0-dev+5b2d0a9` (WSL: same commit). lci source read at main eb984809 (224 commits after 5b2d0a9).

Method:
- Load validation: `findings/wt_cases.py` writes one workflow per case (`push` + an `on:` form of repository_dispatch,
  release, issues, issue_comment, create, delete, workflow_run, merge_group, schedule). lci verdict: `lci plan --json`
  per case in a scratch repo (`python findings/wt_cases.py lci`). GitHub verdict: the push run of fixture `wt-load`
  (branch fx/wt-load, sha 53115df): a failed run with no jobs ("workflow file issue") = refused; a run with jobs =
  accepted. Run URL base: https://github.com/sankalphs/lci-difftest/actions/runs/<id>
- workflow_run: fixture `wt-wr`, upstream push workflows with edge conclusions, one downstream per upstream.
  GitHub truth = the API run object of each upstream push run (the `workflow_run` payload is that object).
  lci: `lci run` (push), then `lci run --workflow-run <lci run id>`.
- release, issues, issue_comment, delete, repository_dispatch, schedule run only from main on GitHub (no
  workflows there; I may not commit to main). lci refuses them (#186, #113, #160). Only load validation here.

## 1. `on.workflow_run: ~` (null) and `workflows: []` pass; GitHub refuses the file (false green push run)

- OS: both (lci logic in internal/workflow; checked on Windows). lci 5b2d0a9; same code on eb984809.
- Expected (GitHub): "This run likely failed because of a workflow file issue", no jobs:
  `workflow_run:` (null) https://github.com/sankalphs/lci-difftest/actions/runs/48017704437,
  `workflow_run: {workflows: []}` https://github.com/sankalphs/lci-difftest/actions/runs/48017700854.
  Control: `workflow_run: {types: [completed]}` (no workflows) is refused by both
  (https://github.com/sankalphs/lci-difftest/actions/runs/48017702688).
- Actual (lci): minimal fixture `wt-min-wrnull` (both files, job matrix ubuntu/windows), harness `lci run`: exit 0,
  `ok` legs pass on Windows and WSL (out/wt-min-wrnull/report.md: "only in lci (success)"). GitHub on the same push:
  `wr_emptylist.yml` failed with no jobs (https://github.com/sankalphs/lci-difftest/actions/runs/48020407469);
  `wr_null.yml` got no run at all this time (GitHub does not always make a failed run for an invalid file; in
  `wt-load` it did: 48017704437). So the lci run is green where GitHub has a failed or no run (by the ADR 0006 meaning
  of green, a `lci push` would post success; not run, as the guard needs a real push).
- Minimal fixture (case files `wr_null.yml`, `wr_emptylist.yml` in fixtures/wt-load):

```yaml
name: wr_null
on:
  push:
  workflow_run:          # or: workflow_run: {workflows: []}
jobs:
  ok:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran_wr_null=yes"
```

- Repro: `python findings/wt_cases.py lci` (lines `wr_null ACCEPT`, `wr_emptylist ACCEPT`).
- Likely cause: `internal/workflow/events.go:68` checks for a missing `workflows` key only when the value is a mapping
  (null skips it); `nonEmptyNames` (`events.go:225`) returns true for an empty sequence.
- Duplicate check: Sathvikar01/lci#758 (closed) reported exactly these forms (null, `workflows: []`); the fix covers
  only a scalar. Sathvikar01/lci#327 and Sathvikar01/lci#861 (closed) are other forms. No sankalphs/lci issue.
- Severity: medium (false green for the push; low real-world frequency).

## 2. `on.repository_dispatch.types: deploy` (one name, not a list) is refused; GitHub accepts it

- OS: both. lci 5b2d0a9; same code on eb984809 (`events.go:80`).
- Expected (GitHub): the file is valid, push run passes: https://github.com/sankalphs/lci-difftest/actions/runs/48017708264.
  Every other event takes `types: <one name>` (`release.types: published` accepted by both,
  https://github.com/sankalphs/lci-difftest/actions/runs/48017708336).
- Actual (lci): exit 2, `config.workflow_invalid`:
  `rd_scalar.yml:5: on.repository_dispatch.types: must be a list of nonempty activity types`. With #49, no job of
  any workflow runs.
- Minimal fixture `wt-min-rdscalar` (`rd_scalar.yml` + plain `ci.yml`, matrix ubuntu/windows): GitHub runs both green
  (https://github.com/sankalphs/lci-difftest/actions/runs/48020415872,
  https://github.com/sankalphs/lci-difftest/actions/runs/48020416091); lci on Windows and WSL: exit 2,
  `config.workflow_invalid`, no job (also `ci.yml`, #49). `rd_scalar.yml`:

```yaml
name: rd_scalar
on:
  push:
  repository_dispatch:
    types: deploy
jobs:
  ok:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran_rd_scalar=yes"
```

- Likely cause: `internal/workflow/events.go:76-83`: the rule from Sathvikar01/lci#884 (based on the editor schema
  of `@actions/workflow-parser`, not a GitHub run) wants a sequence.
- Duplicate check: #112 (closed) was `types: ~`; Sathvikar01/lci#884 (closed) added this refusal. `types: ['']` is
  refused by both (match, https://github.com/sankalphs/lci-difftest/actions/runs/48017706330).
- Severity: low-medium (whole run stops for a valid file).

## 3. workflow_run replay of a local `--tag` run: `github.event.workflow_run.head_branch` is the checked-out branch; GitHub gives the tag name

- OS: both. lci 5b2d0a9; same code on eb984809. ADR 0110 (tag replay) and ADR 0112 do not cover a tag upstream.
- Expected (GitHub, observed): the run object of a tag push has `head_branch` = the tag name:
  https://github.com/sankalphs/lci-difftest/actions/runs/48018289501 (`wt up tag`, tag `wt-v1`) has
  `"head_branch": "wt-v1"`; https://github.com/sankalphs/lci-difftest/actions/runs/48019648427 has `wt-min1`
  (the branch push of the same commit, 48018217821, has `fx/wt-wr`). The `workflow_run` payload is this run object.
- Expected (by docs, NOT run on GitHub: downstreams run only from main): `branches:` / `branches-ignore:` of
  `workflow_run` see `head_branch`, so `branches: ['wt-*']` selects the downstream and `branches-ignore: ['wt-*']`
  does not. lci itself does this with the GitHub run (`lci run --workflow-run 48018289501`: `head_branch=wt-v1`,
  runs `wt dn tagbr`, skips `wt dn tagign`); that is lci behaviour, not a GitHub observation.
- Actual (lci, Windows and WSL): `lci run --tag wt-v1` (run C), then `lci run --workflow-run C`:
  `github.event.workflow_run.head_branch` = `fx/wt-wr`; so `wt dn tagbr` (`branches: ['wt-*']`) is not selected (the
  release downstream never runs locally) and `wt dn tagign` (`branches-ignore: ['wt-*']`) runs.
- Minimal fixture: `wt-min-wr` (`up-tag.yml` on `push: tags: ['wt-*']`, `dn-tag.yml` with `branches: ['wt-*']`):

```yaml
# up-tag.yml
name: wt min up tag
on:
  push:
    tags: ['wt-*']
jobs:
  ok:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::up_ref=$GITHUB_REF"
# dn-tag.yml
name: wt min dn tag
on:
  workflow_run:
    workflows: ["wt min up tag"]
    types: [completed]
    branches: ['wt-*']
jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::dn_tag_head_branch=${{ github.event.workflow_run.head_branch }}"
```

- Minimal confirmation (both hosts, out_wt_6.log / out_wt_7.log): GitHub tag run
  https://github.com/sankalphs/lci-difftest/actions/runs/48019648427 has `head_branch: wt-min1`;
  `lci run --workflow-run 48019648427` selects `dn-tag.yml/release` (passes); `lci run --tag wt-min1` then
  `--workflow-run <that id>` selects no job (exit 0, ok true).
- Repro: clone fx/wt-min-wr, `git tag wt-x1` (any `wt-*` tag at HEAD), `lci run --json --tag wt-x1`, then
  `lci run --json --workflow-run <run_id>`: 0 jobs selected (by docs GitHub runs `dn-tag`). Driver: `python findings/wt_wr.py
  <clone> lci <tag>` (Windows), `bash findings/wt_wr_wsl.sh <log> <branch> <tag>` (WSL). Logs: out_wt_3.log, out_wt_4.log.
- Likely cause: `internal/cli/replay.go:519` `upstreamRuns` sets `HeadBranch` from `rec.Git.Branch` and ignores the
  tag replay of the record (`runner.Result.Replay`, `internal/runner/result.go:110`; the record of run C has
  `replay: {kind: tag, tag: {name: wt-min1, ref: refs/tags/wt-min1}}`). By code reading, a `--pr` upstream has the same problem (GitHub:
  the PR head branch; lci: the checked-out branch, or "" on the detached merge checkout); not run.
- Duplicate check: none (#126 is the workflow_run-chain case, fixed; #421/#422 are other `--tag` points).
- Severity: medium (release pipelines chained on tag builds are not testable; `branches-ignore` gives a false run).

## 4. (design question, low) workflow_run replay of a local run with an unsupported job (container on a host without docker): conclusion `skipped` with no gap or warning, GitHub `success`

- ADR 0112 line 12 documents the rule ("conclusion from its jobs: failure, else cancelled, else success, else
  skipped"), so `skipped` follows the ADR. The question is whether an upstream whose jobs were not tested should
  give a conclusion with no gap/warning on the downstream run. File as a design question, not as a bug.

- OS: both (Windows; WSL without docker). lci 5b2d0a9; same code on eb984809.
- Expected (GitHub): upstream `wt up ctr` (one `container: alpine:3.20` job) concludes `success`
  (https://github.com/sankalphs/lci-difftest/actions/runs/48018217596); a downstream gated on
  `conclusion == 'success'` runs.
- Actual (lci): the push run has the job as `unsupported` (gap `job:wt-up-ctr.yml/inbox`, documented); the replay
  `--workflow-run <id>` gives `conclusion=skipped` with no warning, and the gated `deploy` job is skipped. The replay
  plan/result does not say that the upstream conclusion is made up from an untested job.
- Minimal fixture: `wt-min-wr` (`up-ctr.yml`, `dn-ctr.yml`): GitHub
  https://github.com/sankalphs/lci-difftest/actions/runs/48019448048 = `success`; lci (both hosts)
  `dn_ctr_conclusion=skipped`, `deploy` skipped (out_wt_6.log, out_wt_7.log).
- Likely cause: `internal/cli/replay.go:570-589`: `unsupported` (and gap) jobs count as nothing, so the conclusion
  falls to `skipped`. Better: keep the gap visible in the replay (a warning or a gap on the downstream).
- Duplicate check: none; #179 / #180 (closed) are other container gap points.
- Severity: low (the upstream run already shows the gap; the downstream run is ok: true without one).

## Fixtures

| fixture | windows | linux | GitHub |
|---|---|---|---|
| wt-load (36 load cases, `lci plan` per case) | 26 match, 10 differ (findings 1, 2; rest dup #158/#159) | same verdicts as Windows (out_wt_8.log) | sha 53115df |
| wt-load2 (7 empty-value cases) | MATCH | MATCH | sha de316be |
| wt-wr (7 upstreams, 9 downstreams; push via harness) | push MATCH (container gap = ADR); replays: findings 3, 4 | same | sha 2a72a6d, tag wt-v1 |
| wt-min-wr (findings 3, 4) | push MATCH; replays confirm 3, 4 | same | sha 4a7904e, tag wt-min1 |
| wt-min-wrnull (finding 1) | lci green, GitHub failed / no run | same | harness |
| wt-min-rdscalar (finding 2) | lci exit 2, GitHub green | same | harness |
| wt-min-wrmap | MATCH (both invalid) | MATCH | harness |
| wt-rel (release on a non-default-branch tag) | publish only (lci cannot run release, #186) | - | sha 1a54da9, release run 48019137590 |

Logs: out_wt_1 (wt-load publish), out_wt_2 (wt-wr harness), out_wt_3 / out_wt_4 (wt-wr replays Windows / WSL),
out_wt_5 (wt-min-wr harness), out_wt_10 (wt-min-wrnull, wt-min-rdscalar, wt-min-wrmap harness), out_wt_6 / out_wt_7 (wt-min-wr replays Windows / WSL), out_wt_8 / out_wt_9 (load cases
WSL / Windows). Drivers: findings/wt_cases.py, wt_cases_wsl.sh, wt_wr.py, wt_wr_wsl.sh.

## Comment candidates

- **#186** A `release` workflow runs from the tag's commit, also when the tag is not on the default branch: draft
  release on tag `wt-rel1` (commit of fx/wt-rel, not on main, which has no workflows) published ->
  https://github.com/sankalphs/lci-difftest/actions/runs/48019137590 (`event_name=release`, `action=published`,
  `GITHUB_REF=refs/tags/wt-rel1`, `ref_name=wt-rel1`, `ref_type=tag`, `release.draft=false`; the draft itself gave no
  `created` run). So a user can test a release workflow on GitHub from a branch, but not with lci: the planted bug
  (`publish` reads `GITHUB_REF_NAME` as a semver version, fails) is found only on GitHub. Fixture `wt-rel`.
- **#127** (or with finding 3) A local upstream of a `--pr` replay: by code reading `head_branch` is the checked-out
  branch, not the PR head branch (`replay.go:519`); not run.

## Notes

- `create: {branches: [main]}` on GitHub: the push of new branch fx/wt-load started a `create` run although the branch
  is not `main` (https://github.com/sankalphs/lci-difftest/actions/runs/48017697790): GitHub ignores filter keys under
  `create`. `create: {types: [branch]}` got no create run. lci runs no `create` workflow at all (#48).
- Not tested on GitHub: issues / issue_comment / repository_dispatch / delete / schedule / workflow_run downstreams,
  because GitHub runs them only from main, which has no workflows (I may not commit there). No issue was opened in
  lci-difftest for this reason (it would trigger nothing). To compare them, the orchestrator must put a downstream
  workflow on main for a short time (as X and ZT did). Ask: put fixtures/wt-min-wr `dn-tag.yml` (and a copy with
  `branches-ignore: ['wt-*']`) on main, push a `wt-*` tag of fx/wt-min-wr, and check that GitHub runs `dn-tag` and
  not the ignore copy (confirms the filter half of finding 3).
- With `--os-policy strict` on Windows, an ubuntu-only upstream is `skip:os-mismatch`, so a replay gives
  `conclusion=skipped` (policy, not reported; the drivers use the default host policy).
- A local `--workflow-run` replay that selects no job exits 0 with `ok: true` and the ADR 0070 warning
  `no job ran: the filters of dn-ctr.yml, dn-tag.yml exclude workflow_run` (fine).
- Harness pairs runs by sha: the tag pushes (wt-v1) add a second run of `wt up tag` / `wt up tmo`; compared by hand.

## Checked and matching

- Load verdicts that match (lci = GitHub): accepted: `repository_dispatch.types` with odd names
  (`'a b'`, `'x/y:z'`, non-ASCII, `'*'`, 120 chars), `release.types` list/scalar, `release.tags`, `issues.types`
  scalar, `issue_comment.types` list and `.branches`, `create.branches`/`.types`, `delete.tags`,
  `workflow_run.workflows` scalar / 8 names / `'!x'` / glob / numbers / duplicates, `types: [in_progress]`,
  `merge_group` types/branches/paths/null, two equal schedule crons. Refused by both: `repository_dispatch.types: ['']`,
  `workflow_run` without `workflows`, `branches` + `branches-ignore` together.
- wt-load2: accepted by both: `workflow_run.types: []`, `workflow_run.branches: []`, `repository_dispatch.types: []`,
  `release.types: []`, `repository_dispatch: {}`. Refused by both: `workflow_run.workflows: ''`
  (https://github.com/sankalphs/lci-difftest/actions/runs/48019865183). `workflow_run: {}`: lci refuses; in wt-load2
  GitHub made no run (registry name = path), so it was rerun alone as `wt-min-wrmap`: GitHub failed run with no jobs
  https://github.com/sankalphs/lci-difftest/actions/runs/48020425751 -> match (lci stopping `ci.yml` too is #49).
  Note: fx/wt-load2 was published twice (first publish was empty after a script error; it started no run).
- workflow_run conclusion of a local upstream (Windows and WSL) = GitHub API run conclusion for: job timeout
  (`cancelled`, GitHub run 48018217715; both jobs `cancelled`), fail-fast cancel (`failure`, 48018217592), matrix
  `continue-on-error: ${{ matrix.exp }}` failing leg + step `continue-on-error` (`success`, 48018217630), failed job +
  `if: always()` job (`failure`, 48018217725), all matrix legs skipped by job `if:` (`skipped`, 48018217692).
  The gate `if: github.event.workflow_run.conclusion == 'success'` follows. Also matching: `status=completed`,
  `action=completed`, `event=push`, `github.event.workflow.name`, `GITHUB_REF=refs/heads/main`, `ref_name=main`,
  `event_name=workflow_run`, `head_branch` of a branch upstream.
- `--workflow-run <GitHub run id>` reads `head_branch` (tag name) and `conclusion: cancelled` right (Windows; WSL has no gh).
- GitHub contexts of create / release / issues / issue_comment / delete / label / milestone runs: see findings/zt.md
  (not repeated; release confirmed above).

## Ruled out

- Refused by lci 5b2d0a9, accepted by GitHub, but already filed and fixed on main (commit 334c180f, #158 problem 2):
  unknown activity types (`release.types: [publish]`, `merge_group.types: [foo]`, `workflow_run.types: [success]`),
  extra filter keys (`repository_dispatch.branches`, `workflow_run.paths`, `workflow_run.tags`). Runs: 48017708458,
  48017708237, 48017708479, 48017708520, 48017708323, 48017708322.
- `create: []` accepted by lci 5b2d0a9, refused by GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/48017696520):
  #159 (event value as a list), refused on main (`load.go:1537`).
