# Findings x: `workflow_run` event (GitHub vs lci, Windows + WSL)

lci version: Windows `lci 0.0.0-dev+1bd0c06`, WSL bfbcbe4 (same tree).

## Method

- `fixtures/x-wr` (broad) and `fixtures/x-min-wr` (minimal). Generator: `harness/x_gen.py` (`min` for the second).
  Upstreams run on push (matrix ubuntu/windows). The planted bug is `calc.add`, which returns `a - b`.
- Downstreams `xdn-*.yml` test one filter case per file. They print `github.event.workflow_run.*`, `github.event.*`
  and `github.ref*`, and gate jobs on the conclusion.
- The downstreams were on `main` of sankalphs/lci-difftest only for the test (4173088..a16a519, 565bae6..d69b215).
  They are removed; `git ls-tree origin/main .github` is empty.
- Helper `harness/x_wfrun.py`: `gh` collects the GitHub downstream runs and the payload of each. `lci` replays on both hosts in 3 modes:
  - local: `lci run --workflow <upstream>` (push), then `lci run --workflow-run <lci run id>`. Chain: the replay of that replay.
  - ghid (Windows only, WSL has no gh): `lci run --workflow-run <GitHub upstream run id>`.
  - file: `lci run --event-file <payload that GitHub gave the downstream> --workflow <downstream>`.
  - `compare` writes `out/<fixture>-wfrun/report.md`.

## Matches (no finding)

- Upstream push jobs: MATCH on both hosts (`out/x-wr/report.md`, `out/x-min-wr/report.md`).
- Conclusion of a local upstream run, and the gate jobs on it, match in 3 cases:
  - A failed job gives `failure`.
  - A failed `continue-on-error` job with a passing job gives `success`.
  - All jobs skipped gives `skipped`.
- These fields match: `github.ref`/`GITHUB_REF` (`refs/heads/main`), `ref_name`, `event_name`, `github.workflow`, `action`,
  `status`, `event`, `head_branch`, `head_sha`, `path` and `run_attempt`.
- Filters that match:
  - `branches: ['fx/x-**']`, `branches-ignore: ['fx/**']` and `branches: [main]`.
  - A `workflows:` entry that does not match.
  - The glob `x-up g*`.
  - `branches: ["FX/**"]` does not trigger on GitHub or in lci (branch filters are case-sensitive on both).
- `types: [requested]`, and the event-file activities `requested`, `in_progress` and `completed`.
- An unnamed upstream:
  - Both use the name `.github/workflows/xup-noname.yml`.
  - Neither matches the stem `xup-noname` or `xup-noname.yml`.

## F1: `workflows:` is matched against the run name (`run-name`), not the workflow name; a local replay gives the workflow name as `workflow_run.name`

- OS: both.
- Minimal workflows (`fixtures/x-min-wr`; the matrix and the full print step are shortened here):
  ```yaml
  # .github/workflows/xup-b.yml
  name: x-min b
  run-name: "x-min b run"
  on: push
  jobs:
    fail:
      runs-on: ${{ matrix.os }}   # matrix os: [ubuntu-latest, windows-latest]
      steps:
        - uses: actions/checkout@v4
        - run: python -m unittest -v test_bug
  # .github/workflows/xdn-ab.yml (also on the default branch)
  name: x-dn ab
  on:
    workflow_run:
      workflows: ["x-min b"]
      types: [completed]
  jobs:
    info:
      runs-on: ${{ matrix.os }}
      steps:
        - env:
            NAME: ${{ github.event.workflow_run.name }}
            EVWFNAME: ${{ github.event.workflow.name }}
          run: echo "DIFF::NAME=$NAME" && echo "DIFF::EVWFNAME=$EVWFNAME"
  ```
- Steps: push `fx/x-min-wr`. Then do one of these:
  - `lci run --json --workflow-run <GitHub run id of xup-b.yml>` (Windows).
  - `lci run --json --event-file <payload> --workflow xdn-ab.yml`.
  - `lci run --json --workflow xup-b.yml`, then `lci run --json --workflow-run <that lci run id>`.
- Expected (GitHub): `xdn-ab.yml` runs. `workflow_run.name` is `x-min b run` (the run name), and `github.event.workflow.name` is `x-min b`.
  - Upstream: https://github.com/sankalphs/lci-difftest/actions/runs/47675408593
  - Downstream: https://github.com/sankalphs/lci-difftest/actions/runs/47675445417
  - The broad fixture shows the same: https://github.com/sankalphs/lci-difftest/actions/runs/47673468961
- Actual (lci):
  - ghid and file modes: `xdn-ab.yml` does not run (0 jobs, exit 0). The replay shows `"name": "x-min b run"`, and that name is matched against `["x-min b"]`.
    In the broad fixture, 7 chained runs (`workflows: ["x-dn all"]`) also do not run from their payloads. Their upstream has a `run-name`.
    Example: https://github.com/sankalphs/lci-difftest/actions/runs/47673492221
  - local mode: the downstream runs, but `NAME` = `x-min b` (GitHub `x-min b run`).
- For the `requested` activity, GitHub gives the workflow name as `workflow_run.name`, because the run-name is not evaluated yet. The broad fixture shows the title `xdn x-up red | requested`.
- Likely cause:
  - `internal/cli/replay.go:313` (`upstreamFromObject`) takes `Name` from `obj["name"]`, which is the run name.
  - `internal/planner/replay.go:220` filters on `Upstream.Name`. It should use the workflow name: payload `workflow.name`, or GET `actions/workflows/<workflow_id>`.
  - From the source only (not observed, because no ghid downstream of a run-name upstream ran): `internal/runner/event.go:151` writes that run name into `github.event.workflow.name`.
  - Local mode: `internal/cli/replay.go:452` sets `Name` to the workflow name. GitHub gives the evaluated `run-name`, else the workflow name.
- ADR 0112 says the local upstream takes the "name" of the workflow. It does not say whether that is the run name or the workflow name.
  The ghid/file filter mismatch is not covered by the ADR.
- Duplicates: none found. #85, #918 and #857 cover other parts of the replay.

## F2: `workflows:` names match case-insensitively on GitHub; lci is case-sensitive

- OS: both.
- Minimal workflow (`fixtures/x-min-wr/.github/workflows/xdn-a.yml`). The upstream `xup-a.yml` is `name: x-min a`, without `run-name`, with one passing job.
  ```yaml
  name: x-dn a
  on:
    workflow_run:
      workflows: ["X-MIN A"]
      types: [completed]
  jobs:
    info:
      runs-on: ${{ matrix.os }}
      steps: [{run: echo "DIFF::NAME=${{ github.event.workflow_run.name }}"}]
  ```
- Steps: `lci run --json --workflow xup-a.yml`, then `lci run --json --workflow-run <that run id>`. Also try `--event-file <payload>` and `--workflow-run <GitHub id>`.
- Expected (GitHub): `xdn-a.yml` runs for the upstream `x-min a`.
  - Min fixture: https://github.com/sankalphs/lci-difftest/actions/runs/47675436880
  - Broad fixture (`X-UP RED`), all activities: https://github.com/sankalphs/lci-difftest/actions/runs/47673469033
- Actual (lci): `xdn-a.yml` is not selected in all 3 modes, on both hosts (0 jobs).
- In the same min run, `branches: ["FX/**"]` did not trigger on GitHub (head branch `fx/x-min-wr`). Only the `workflows:` name compare is case-insensitive.
- Likely cause: `internal/workflow/filter.go:134` `MatchList(t.Workflows, in.Upstream.Name)` uses the case-sensitive `Glob` (filter.go:283).
- Duplicates: none found.

## F3: replay of a local `workflow_run` run (chain) uses the checked out branch as `head_branch`; GitHub uses the default branch

- OS: both.
- Minimal workflow (`fixtures/x-min-wr/.github/workflows/xdn-chain.yml`). Its upstream is `xdn-ab.yml` of F1, which runs on `workflow_run`.
  ```yaml
  name: x-dn chain
  on:
    workflow_run:
      workflows: ["x-dn ab"]
      branches: [main]
      types: [completed]
  jobs:
    info:
      runs-on: ${{ matrix.os }}
      steps: [{run: echo "DIFF::HB=${{ github.event.workflow_run.head_branch }}"}]
  ```
- Steps (on branch `fx/x-min-wr`):
  1. `lci run --json --workflow xup-b.yml` gives id A.
  2. `lci run --json --workflow-run A` runs `x-dn ab` and gives id B.
  3. `lci run --json --workflow-run B`.
- Expected (GitHub): the `x-dn ab` run is a `workflow_run` run. The chain downstream prints `HB=main`, `EVENT=workflow_run` and `EVWFNAME=x-dn ab`.
  `branches: [main]` matches, so `x-dn chain` runs.
  - Min fixture: https://github.com/sankalphs/lci-difftest/actions/runs/47675469442
  - Broad fixture: https://github.com/sankalphs/lci-difftest/actions/runs/47673492221 (`HB=main`, `HS` = the main head 4173088, not the fixture commit).
- Actual (lci): the replay has `"event": "workflow_run", "head_branch": "fx/x-min-wr"`. The branch filter does not match, so 0 jobs run on both hosts.
  The name filter is not the cause: in local mode the name is `x-dn ab`.
- Likely cause: `internal/cli/replay.go:452` (`upstreamRuns`) uses `HeadBranch: branch` (the recorded branch) also when `rec.Event` is `workflow_run`.
  For that event, GitHub uses the default branch, as `planner.Options.Ref` (planner/replay.go:185) already does for `github.ref`.
- ADR 0112 says that `head_branch` of a local upstream is the branch of the run. It does not cover a run whose event is `workflow_run`.
- Duplicates: none found. #857 is about a detached HEAD; #918 is about the default branch for `github.ref`.

## F4: `github.event` of a `workflow_run` replay lacks GitHub fields (local: most of `workflow_run`, `pull_requests` null; all modes: no `sender`, `workflow` has only name/path)

- OS: both.
- Minimal check (in `xdn-ab.yml` above): `PRSEMPTY: ${{ toJSON(github.event.workflow_run.pull_requests) == '[]' }}`.
  GitHub gives `true` (https://github.com/sankalphs/lci-difftest/actions/runs/47675445417). A local lci replay gives `false`.
- Local mode (`lci run --json --workflow-run <lci run id>`):
  - Broad fixture, e.g. https://github.com/sankalphs/lci-difftest/actions/runs/47673460283. GitHub has `display_title` (`fixture x-wr`),
    `head_commit.id`/`.message`, `pull_requests` `[]`, `repository.full_name`, `head_repository.full_name` and `workflow_id`.
  - lci has none of these. `pull_requests` is `null`.
  - The `workflow_run` keys in lci are only `conclusion,event,head_branch,head_sha,id,name,path,run_attempt,run_number,status`.
  - ADR 0112 lists these typed fields for a local upstream. The orchestrator may judge this part as design. `pull_requests: null` instead of `[]` and the missing `display_title`/`head_commit` still differ from GitHub.
- ghid mode, and local mode too:
  - The event keys are `action,repository,workflow,workflow_run`. GitHub also has `sender`.
  - `event.workflow` is `{name, path}`. GitHub has `badge_url,created_at,html_url,id,name,node_id,path,state,updated_at,url`.
  - This part does not depend on the local record.
- Likely cause:
  - `internal/cli/replay.go:451-454` (`upstreamRuns`) fills only the typed fields.
  - `internal/runner/event.go:145-151` (`replayWorkflowRun`) adds no `sender` and only `workflow.name`/`path`. The GitHub API run object has `workflow_id` and `workflow_url` for a lookup.
- Duplicates: none found. #85 (closed) added the replay with the typed fields.

## Ruled out / design

- `github.sha` stays HEAD (ADR 0112 consequence). It was not compared.
- One upstream per downstream workflow in a local replay of several workflows (ADR 0112). It was avoided by one push run per upstream.
- A local replay has only the `completed` activity. GitHub also runs `requested` and `in_progress` when `types` is not set (ADR 0112).
- WSL has no `gh`, so ghid mode ran on Windows only (environment gap).
- A skipped matrix job is 1 GitHub job but 1 lci job per leg (#39). These rows are not counted.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| x-wr (push upstreams) | MATCH | MATCH |
| x-wr-wfrun local (4 upstreams + chain) | diffs F1 (name), F2, F3, F4; conclusions/gates/ref/filters MATCH | same |
| x-wr-wfrun ghid (4 upstreams) | diffs F1, F2, F4 (sender/workflow); 3 upstreams MATCH otherwise | not run (no gh) |
| x-wr-wfrun file (25 GitHub payloads) | 13 not run: F1 (8), F2 (5, run-name too); 12 MATCH | same |
| x-min-wr (push upstreams) | MATCH | MATCH |
| x-min-wr-wfrun local / ghid / file | F2 (xdn-a), F1 (xdn-ab), F3 (chain), F4 (PRSEMPTY); xdn-br MATCH | same (no ghid) |
