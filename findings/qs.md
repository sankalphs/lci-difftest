# QS findings: payloads and `github.*` of events other than a branch push (lci vs GitHub Actions)

lci: Windows and WSL `lci 0.0.0-dev+138b83f2` (main 138b83f2). The event code (`internal/planner/events.go`,
`internal/planner/replay.go`, `internal/cli/replay.go`) was read on main e363bbc7.

Method:
- Driver: `python findings/qs_tool.py setup|wf|lci|gh|cmp` (docstring in the file). Workflows: `fixtures/qs-ev`
  (`qs-ev.yml`: push `fx/qs-**`, pull_request into `fx/qs-**`, release, pull_request_review, workflow_dispatch;
  `qs-create.yml`: create; `qs-cp.yml`: push with `paths: ['nomatch/**']` + create; `qs-wr.yml`: workflow_run of
  qs-ev). Every job (matrix ubuntu-latest + windows-latest) prints `toJSON()` of the chosen `github.*` values, the
  `GITHUB_*` env vars and chosen fields (and key lists) of the `GITHUB_EVENT_PATH` file.
- Scratch repo `%TEMP%\qs-scratch\r` (origin = sankalphs/lci-difftest, `origin/HEAD` = main). lci runs (`lci run
  --json --parallel 1 --no-cache ...`) on Windows and in WSL (`~/qs-w`, a copy with the same refs) before the
  GitHub action; `--pr` and `--workflow-run <GitHub run>` need `gh` and ran on Windows only (WSL has no gh).
  Event files were built from the GitHub API objects (`gh api .../releases/<id>`, `.../pulls/44`,
  `.../pulls/44/reviews`, `repos/sankalphs/lci-difftest`) with the webhook `action`.
- GitHub ubuntu and windows legs gave the same values in every run; lci Windows and WSL too.

## 1. `--event-file` with a draft release payload (`created`, `edited`, `deleted`) runs the `on: release` workflows; GitHub starts no run for a draft release

- OS: both. lci 138b83f2; main e363bbc7 has no draft check (`internal/planner/replay.go` `Ref()` and
  `internal/planner/events.go` `EventPayload` read only `release.tag_name`; no code reads `release.draft`).
  5b2d0a9 refused every release payload (#186), so not a regression.
- Expected (GitHub; the docs, "Events that trigger workflows", release: "Workflows are not triggered for the
  created, edited, or deleted activity types for draft releases"): no run.
  - Minimal fixture branch `fx/qs-min-draftrel` (commit 5a9a8d4, tag `qs-mdr`): a draft release on `qs-mdr` was
    created, edited (`PATCH body`) and deleted at 06:20 UTC 2026-12-15: GitHub started no run
    (`gh run list -R sankalphs/lci-difftest --commit 5a9a8d4a17b611e499c291957f17d21dc7efcbde` was empty until
    the control).
  - Control, same commit and workflow: a published prerelease on `qs-mdr` starts three runs, `created`
    https://github.com/sankalphs/lci-difftest/actions/runs/49478480359, `prereleased`
    https://github.com/sankalphs/lci-difftest/actions/runs/49478480586, `published`
    https://github.com/sankalphs/lci-difftest/actions/runs/49478480439 (all `draft=false`).
  - Same result with fixture `qs-ev`: drafts on `qs-t1` (created, deleted) and `qs-t2` (created, edited,
    deleted) started no run; the published prerelease on `qs-t2` started 49454912821, 49454912768,
    49454912700, and lci replays of those three payloads match GitHub in every printed value.
- Actual (lci, Windows and WSL, exit 0): the job runs for each draft payload. The payloads are the unmodified API
  release objects with `action` added: `created` prints `draft=true action=created ref=refs/tags/qs-mdr`;
  `edited` and `deleted` print `draft=true action=edited|deleted ref=refs/tags/untagged-43604d1eed2976e5376c`
  (after an edit, the API gives a draft the placeholder `tag_name` `untagged-<hex>`, and lci makes it
  `github.ref`, a tag that does not exist).
- Minimal workflow (fixture `qs-min-draftrel`):
  ```yaml
  name: qs-min-draftrel
  on:
    release:
  jobs:
    show:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::draft=${{ github.event.release.draft }} action=${{ github.event.action }} ref=${{ github.ref }}"
  ```
- Repro:
  ```sh
  git checkout --orphan fx/qs-min-draftrel   # only .github/workflows/rel.yml above
  git commit -m 'qs: min draftrel'; git tag qs-mdr; git push origin fx/qs-min-draftrel refs/tags/qs-mdr
  gh release create qs-mdr --verify-tag --draft --title 'qs-mdr draft' --notes x   # GitHub: no run
  gh api repos/<owner>/<repo>/releases/<id> > rel.json
  python -c "import json;r=json.load(open('rel.json'));json.dump({'action':'created','release':r},open('ev.json','w'))"
  lci run --json --parallel 1 --no-cache --event-file ev.json   # job runs: draft=true action=created
  gh api -X PATCH repos/<owner>/<repo>/releases/<id> -f body=y   # edited: GitHub no run; lci runs
  gh api -X DELETE repos/<owner>/<repo>/releases/<id>            # deleted: GitHub no run; lci runs
  ```
- Minimal fixture: `qs-min-draftrel`.
- Likely cause: the release selection (`types` check in the planner, ADR 0133 "Filters") checks only the activity;
  it has no rule for `release.draft: true` with `created`/`edited`/`deleted`.
- Severity: low (a webhook payload of a draft release replays a run that GitHub never makes; a release workflow
  with side effects runs locally).
- Duplicates: none (`draft` in sankalphs/lci titles). Area of #186 (closed; the event was refused then).

## 2. `--workflow-run` of a local repository_dispatch run or release/create `--event-file` run: `workflow_run.head_branch` is the local branch or ""; GitHub: default branch/tag

- OS: both (Windows and WSL checked). lci 138b83f2; same code on main e363bbc7. 5b2d0a9 could not run these
  events (#113, #186), so not a regression.
- Expected (GitHub run objects, which are the `workflow_run` payload):
  - repository_dispatch run: `head_branch` `main` (the default branch):
    https://github.com/sankalphs/lci-difftest/actions/runs/47666543697 (workflow `q-rd`, an earlier round).
  - release run on tag `qs-t2`: `head_branch` `qs-t2`:
    https://github.com/sankalphs/lci-difftest/actions/runs/49454912768
  - create run of tag `qs-t2`: `head_branch` `qs-t2`:
    https://github.com/sankalphs/lci-difftest/actions/runs/49454910973
- Actual (lci): `lci run --event repository_dispatch` on branch `fx/qs-minwr` runs `qs-rd.yml` with `github.ref`
  `refs/heads/main` (ADR 0133), but `lci run --workflow-run <that run id>` gives
  `github.event.workflow_run.head_branch` `fx/qs-minwr`. With `branches: [main]` under `on.workflow_run`, lci
  skips the downstream workflow (`no job ran: the filters of qs-wr.yml exclude workflow_run`); GitHub's filter sees
  `head_branch` `main` (run object of 47666543697), so it would run it (inferred; a GitHub workflow_run needs files
  on main).
  A release run from `--event-file` (the real `published` payload of `qs-t2`) gives `head_branch`
  `fx/qs-minwr` on a branch checkout and `""` on a detached checkout of `qs-t2`; a create run from an
  `--event-file` with `ref: qs-t2, ref_type: tag` gives `""`. (`--event release --tag qs-t2` and
  `--event create --tag qs-t2` give `qs-t2`, as GitHub.)
- Minimal fixture: `qs-min-wrup` (`qs-rd.yml`: `on: repository_dispatch: types: [qs-ping]`; `qs-rel.yml`:
  `on: release`; `qs-wr.yml`: `on: workflow_run: workflows: [qs-rd, qs-rel]`, prints `workflow_run.*`):
  ```yaml
  name: qs-wr
  on:
    workflow_run:
      workflows: [qs-rd, qs-rel]
      branches: [main]          # with this line lci skips the job; without it, it prints head_branch
  jobs:
    show:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::wr_head_branch=${{ github.event.workflow_run.head_branch }}"
  ```
- Payload recipe: release `{"action": "published", "release": <gh api repos/<o>/<r>/releases/tags/<tag>>,
  "repository": <gh api repos/<o>/<r>>}` (a published release with a name).
- Repro (local only; no push needed):
  ```sh
  git checkout -b fx/qs-minwr            # any branch other than the default branch; commit the fixture
  lci run --json --parallel 1 --no-cache --event repository_dispatch      # note result.run_id
  lci run --json --parallel 1 --no-cache --workflow-run <run_id>          # head_branch=fx/qs-minwr (GitHub: main)
  lci run --json --parallel 1 --no-cache --event-file rel_published.json  # a real release payload, tag qs-t2
  lci run --json --parallel 1 --no-cache --workflow-run <run_id>          # head_branch=fx/qs-minwr (GitHub: qs-t2)
  ```
- Likely cause: `internal/cli/replay.go:749-771` (`upstreamRuns`): the head branch is the branch of the run,
  changed only for a `--tag` replay (tag name), a pull request replay (head branch) and a `workflow_run` run
  (default branch, #126). The events of ADR 0133 that run on the default branch (delete, issues, issue_comment,
  label, milestone, repository_dispatch, schedule, watch) and the release/create replays from an event file
  (`replay.kind: event`, ref `refs/tags/<tag>` from the payload) keep the checked-out branch. Using the ref of the
  upstream run (`o.Ref()`) would match GitHub in every case above.
- Severity: medium (a `workflow_run` chain with a `branches:` filter, the common "deploy after CI on main"
  pattern, is skipped locally for these upstream events; a step that reads `head_branch` sees another branch).
- Duplicates: none open. Area of #474 (closed: `--tag` push replay head_branch, fixed) and #126 (closed:
  workflow_run chain head_branch, fixed); the same rule was not applied to the events that ADR 0133 added later.

## 3. (low) `--workflow-run` of a local release or pull_request_review run: `workflow_run.display_title` is the workflow name; GitHub: release name or PR title

- OS: both (Windows checked; the code is not OS-specific). lci 138b83f2; same code on main e363bbc7. Not a
  regression (5b2d0a9 could not run these events).
- Expected (GitHub run objects): release run `display_title` `qs-t2 rel` (the release name):
  https://github.com/sankalphs/lci-difftest/actions/runs/49454912768; pull_request_review run `display_title`
  `qs: pr1 event payload` (the title of sankalphs/lci-difftest#44):
  https://github.com/sankalphs/lci-difftest/actions/runs/49477031565. (Create and dispatch runs give the
  workflow name, as lci: 49454910973, 49477203558.)
- Actual (lci, `lci run --workflow-run <id>` of a local run of `--event-file` with the real `published` release
  payload, or with the real review payload): `github.event.workflow_run.display_title` = `qs-ev` (workflow name)
  in both cases, although the payload has `release.name` and `pull_request.title`.
- Minimal fixture: `qs-min-wrup` (add `echo "DIFF::wr_display=${{ github.event.workflow_run.display_title }}"`;
  the release case runs with `--event-file` of a release payload whose `release.name` is set).
- Payload recipes: release as in the head_branch finding above (`release.name` set); review `{"action":
  "submitted", "review": <last item of gh api repos/<o>/<r>/pulls/<n>/reviews>, "pull_request": <gh api
  repos/<o>/<r>/pulls/<n>>, "repository": <gh api repos/<o>/<r>>}`, run on a detached checkout of
  `refs/pull/<n>/merge`.
- Repro: `lci run --json --parallel 1 --no-cache --event-file rel_published.json`, then
  `lci run --json --parallel 1 --no-cache --workflow-run <run_id>`: `wr_display=qs-rel` (GitHub: the release name).
- Likely cause: `internal/cli/replay.go:863-878` (`localUpstreamPayload`): the title is the run name, the first
  commit line for a branch push, the pull request title for `pull_request` only, else the workflow name. GitHub
  also uses the pull request title for `pull_request_review` and the release name for
  `release`.
- Severity: low (a downstream that names or gates on `display_title`).
- Duplicates: none open. Area of #127 (closed: workflow_run payload lacked `display_title` for local upstream
  runs; it was added for push and pull_request).

## Fixtures

| case | git / GitHub action | GitHub run | lci command(s) | windows | linux |
|---|---|---|---|---|---|
| newbr | new branch `fx/qs-base` (root commit) | 49454507565 (push), 49454507395 (create) | `lci run` (push + create) | MATCH | MATCH |
| tagcr | lightweight `qs-t1` on a new commit | 49454630576 (create) | `--tag qs-t1`; `--event create --tag qs-t1` | MATCH | MATCH |
| anncr | annotated `qs-t2` on a new commit | 49454910973 (create) | `--tag qs-t2`; `--event create --tag qs-t2` | MATCH | MATCH |
| rel | prerelease on `qs-t2` | 49454912821 / 49454912768 / 49454912700 (created / published / prereleased) | `--event release --tag qs-t2` (synthetic: documented fields only); `--event-file` of each action | MATCH | MATCH |
| draft | draft releases (created / edited / deleted) | none (expected) | `--event-file` | runs (draft release) | runs (draft release) |
| pr1 | PR sankalphs/lci-difftest#44 `fx/qs-ph1` -> `fx/qs-base`, opened | 49455362289 | `--pr 44` (synchronize: ADR 0111); `--event-file` opened (merge_commit_sha null) | MATCH | MATCH |
| pr1 | second commit, synchronize | 49455573151 | `--pr 44`; `--event-file` synchronize | MATCH | MATCH |
| review | comment review on #44 | 49477031565 | `--event-file` review payload | MATCH | MATCH |
| disp | `gh workflow run --ref fx/qs-base` / `--ref qs-t2` (annotated) | 49477199018 / 49477203558 | `--event workflow_dispatch [--tag qs-t2]` | MATCH | MATCH |
| wr | GitHub runs 49455566517 (push), 49455573151 (PR), 49477203558 (dispatch on tag), 49454912768 (release) | API run objects | `--workflow-run <id>` | MATCH | (no gh) |
| cr2 | new branch `fx/qs-cr2`; `qs-cp.yml` push paths exclude it | 49477486090 (create qs-cp), no push run of qs-cp | `lci run` | MATCH | MATCH |
| cr3 | new branch `fx/qs-cr3`, head message `[skip ci]` | 49477521392, 49477521402 (create only) | `lci run` | MATCH | MATCH |
| tagmove | `qs-t1` force-moved to a new commit | no run (create or push) | `--tag qs-t1`: no job | MATCH | MATCH |
| mdr (`qs-min-draftrel`) | draft on `qs-mdr` created/edited/deleted; then published prerelease | none; 49478480359 / 49478480586 / 49478480439 | `--event-file` of each draft payload | runs (draft release) | runs (draft release) |
| wrl (`qs-ev` + local `qs-wr`) | local upstream runs: `--event release --tag qs-t2`, `--event workflow_dispatch --tag qs-t2`, `--event create --tag qs-t2`, review `--event-file`, release `--event-file`, create `--event-file`, `--event repository_dispatch` | API objects of 49454912768, 49477203558, 49454910973, 49477031565, 47666543697 | `--workflow-run <lci run id>` | head_branch (event-file release/create, repository_dispatch), display_title (release, review) | (rd checked) |
| minwr (`qs-min-wrup`) | local branch `fx/qs-minwr` (not pushed) | 47666543697, 49454912768 | `--event repository_dispatch` / release `--event-file`, then `--workflow-run` | head_branch, display_title | head_branch, display_title |

## Comment candidates

(none)

## Notes

- `delete`, `repository_dispatch`, `schedule`, `issues`, `issue_comment` and real `workflow_run` runs start only
  from workflow files on the default branch; lci-difftest main has none and children may not commit there. The
  repository has no scheduled run. Old GitHub runs from earlier rounds were used instead: delete 47723480335 and
  47724637107 (`github.ref` `refs/heads/main`, `event.ref` = the deleted ref) and repository_dispatch
  47666543697 (`action` = event type, `github.ref` `refs/heads/main`, client_payload values). lci (Windows,
  scratch repo with `origin/HEAD` = main) gives the same: `--event delete` (`event.ref` = branch under test, ADR
  0133), `--event-file` delete payload (`event.ref` `zt-rel2`, `ref_type` tag), `--event repository_dispatch`
  (`action` `qs-ping`, `branch` main) and `--event-file` with `client_payload.x` (`qs1`); all `ref`
  `refs/heads/main`, `ref_name` main.
- `pull_request_target` is not an lci event (`lci help --json`); not run.
- Evidence that these events cannot run here: `gh api repos/sankalphs/lci-difftest/contents/.github/workflows?ref=main`
  is 404 (main has no workflows); a `qs-ping` repository dispatch (`gh api repos/sankalphs/lci-difftest/dispatches
  -f event_type=qs-ping`, 06:23 UTC) started no run; deleting `fx/qs-cr2`/`fx/qs-cr3` started no `delete` run.
  The only GitHub `repository_dispatch` run is 47666543697 (an earlier round, workflow since removed); the workflow_run
  head_branch finding uses its run object.
- In the `qs-ev` draft test the second draft (on `qs-t2`, which already had a release) got `tag_name`
  `untagged-...`; its event files were given `tag_name: qs-t2` by hand. The draft release finding rests on the `qs-min-draftrel`
  test, whose payloads are unmodified.
- The workflow_run head_branch finding could also be a comment on #474 (closed): same field, new upstream event
  kinds from ADR 0133. The display_title finding could also be a comment on #127 (closed).
- `qs-min-wrup` has no GitHub run of its own: `workflow_run` and `repository_dispatch` start only from workflow
  files on main. Its GitHub values come from the run objects 47666543697, 49454912768, 49454910973, 49477031565.
- `fixtures/qs-ev` holds the newest files: `fx/qs-base` (published) has `qs-ev.yml` without
  `pull_request_review`, `qs-create.yml`, `qs-wr.yml`; `fx/qs-ph1` adds `pull_request_review`; `qs-cp.yml` was on
  `fx/qs-cr2`/`fx/qs-cr3` (deleted). `qs_tool.py wf` writes all files.
- lci-slots entries in `%TEMP%\lci-slots` were not touched (no `--isolate` run in this round).
- Branches `fx/qs-base`, `fx/qs-ph1`, `fx/qs-min-draftrel` stay (fixture branches; `fx/qs-ph1` is the head of the
  closed sankalphs/lci-difftest#44). `fx/qs-minwr` was never pushed.

## Checked and matching

- create (branch push, lightweight and annotated tag, `--event create`, automatic create beside a push run, create
  when the push filters exclude the push, create under `[skip ci]`): `github.ref/ref_name/ref_type/sha`,
  `workflow_ref`, `workflow_sha`, `event.ref`, `ref_type`, `master_branch`, `pusher_type`, `GITHUB_*` vars;
  the set of runs GitHub starts.
- release payloads (created/published/prereleased): `github.ref` `refs/tags/qs-t2`, `ref_type` tag, `sha` = the
  commit of the annotated tag, `release.*` from the payload, `workflow_ref` `...@refs/tags/qs-t2`.
- pull_request opened/synchronize (`--pr`, `--event-file`) and pull_request_review: `ref`
  `refs/pull/44/merge`, `sha`/`workflow_sha` = merge commit, `head_ref`/`base_ref` (empty for the review, as on
  GitHub), `event.number`, `pull_request.head/base`, `before`/`after`, `workflow_ref` `...@refs/pull/44/merge`.
- workflow_dispatch on a branch and on an annotated tag: `event.ref`, `event.workflow`, `event.inputs`,
  `ref_type`, `workflow_ref`.
- workflow_run of GitHub runs (push, pull_request, dispatch on a tag, release): `workflow_run.name`,
  `conclusion`, `head_branch` (tag name for the tag runs), `event`, `action` `completed`, `github.ref`
  `refs/heads/main`.
- A moved tag starts no create run on either side.
- `github.job_workflow_sha` is empty in every case on both sides.

## Ruled out

- Synthetic payloads (`--event release|pull_request|pull_request_review` without a replay source) hold only the
  ADR 0133 / ADR 0032 fields (`release.prerelease` false, no `release.name`, `pull_request` number 0): documented.
- `--pr` of an open pull request replays `synchronize` with `before` = first parent of the head (ADR 0111).
- `sender` absent and `repository` partial in lci payloads: documented (ADR 0085, ADR 0112).
- `description: null` in create payloads: #697 (open), not retested in detail.
- `--pr` and payloads built from `gh api .../pulls/<n>` have `pull_request.mergeable: true`; the webhook payload
  had `null`. GitHub's value depends on when its background mergeability job finishes, so it is not a stable value
  to compare.
