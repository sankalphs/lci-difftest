# VX: event filters (which workflows a push or pull request starts)

lci version: `0.0.0-dev+5b2d0a9` (Windows and WSL Ubuntu-26.04). Source checked at 5b2d0a9 and at main (554ce550).

Method (push): `findings/vx_tool.py` builds a scratch repository per scenario in `%TEMP%\vx`, pushes the refs of the scenario to
sankalphs/lci-difftest in order, and before each measured push runs `findings/vx_probe.py` (`lci plan --json`, then
`lci run --json --parallel 1 --no-cache`) in that repository (Windows) and in a copy of it in WSL (`out/vx/<scn>/repo-<label>`).
Then it lists the GitHub runs of each pushed SHA (`gh api repos/sankalphs/lci-difftest/actions/runs?head_sha=`), reads the `DIFF::`
markers of `ctl.yml`, and writes `out/vx/<scn>/report.md`. Workflows: `findings/vx_gen.py` -> `fixtures/vx-push` (one-job ubuntu echo
workflows, one filter each, all with `branches: ['fx/vx-*', '!fx/vx-*-base']`).
Method (pull request): `harness/pr_k.py all vx-prt1` (real sankalphs/lci-difftest#38 between `fx/vx-prt1` and `fx/vx-prt1-base`, synchronize run against
`lci run --pr 38` on Windows and `--event-file` in WSL). Workflows: `python findings/vx_gen.py prt vx-prt1`.

## 1. `pull_request` with `types: []` or `types: ~`: GitHub runs the workflow for opened and synchronize (default types); lci skips it (false green)

- OS: both. Severity: medium (a workflow that GitHub runs for every PR push is silently not tested; the run is green).
- Minimal fixture: `fixtures/vx-min-prtypes` (`pr_ctl`, `pr_te`, `pr_tn`; the head changes `a/a.txt`), sankalphs/lci-difftest#39. First seen in
  `fixtures/vx-prt1` (sankalphs/lci-difftest#38, 13 workflows). Workflow (`base/.github/workflows/pr_te.yml`):

```yaml
name: pr_te
on:
  pull_request:
    branches: ['fx/vx-min-prtypes*-base']
    types: []          # pr_tn: types: ~
jobs:
  j:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::ran=pr_te"
```

- Steps: `python findings/vx_gen.py min`, then `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576 python harness/pr_k.py all vx-min-prtypes`
  (it opens a new PR; `python harness/pr_k.py cleanup vx-min-prtypes` closes it). sankalphs/lci-difftest#38 and sankalphs/lci-difftest#39 are closed and their branches deleted.
- Expected (GitHub): both run for `synchronize` and for `opened`, as the control `pr_ctl` (no `types:`). sankalphs/lci-difftest#39 synchronize: pr_te
  https://github.com/sankalphs/lci-difftest/actions/runs/48203959432, pr_tn https://github.com/sankalphs/lci-difftest/actions/runs/48203959318,
  pr_ctl https://github.com/sankalphs/lci-difftest/actions/runs/48203959303. sankalphs/lci-difftest#39 opened: pr_te 48203922107, pr_tn 48203922271.
  sankalphs/lci-difftest#38: synchronize pr_te 48120080229, pr_tn 48120080185; opened pr_te 48120016836, pr_tn 48120016705. Closing sankalphs/lci-difftest#38 started no
  pr_te/pr_tn run, so the empty list is not "all types"; it reads as no `types:` (default opened, synchronize, reopened; reopened not measured).
- Actual (lci, Windows `--pr 39`/`--pr 38` and WSL `--event-file`): both `skip:filter`, filter `no-match`,
  `types: local pull_request activity synchronize is not selected`. Same with plain `--event pull_request`.
  `pr_ctl` matched; in sankalphs/lci-difftest#38 the other 11 workflows matched too (`out/vx-min-prtypes--pr/report.md`, `out/vx-prt1--pr/report.md`).
- Likely cause (code reading at main; 5b2d0a9 measured): `internal/workflow/load.go:1551-1570`: the "null or empty filter is no filter" rule covers only `filterKeys`
  (`filterlist.go:89`, the six glob keys), so `types` gets `stringList(~)` / `[]` = a non-nil empty slice; `internal/workflow/filter.go:119`
  (`t.Types != nil && !slices.Contains(...)`) then says no-match. Same on 5b2d0a9. The same code path applies to
  `pull_request_target` and `workflow_run` `types` (code reading only; not measured on GitHub).
- Duplicate check: none. Related, different: #158 (types refused at load), #256/#159 (null/empty glob filters, fixed for glob keys only),
  #112/#473 (repository_dispatch types), Sathvikar01/lci#684 (mapping under types), Sathvikar01/lci#553.

## 2. Branch whose upstream has another name (`git checkout -b feat origin/main`): push paths diff against that upstream, not `origin/<branch>` (false green)

- OS: both. Severity: medium. `git checkout -b <b> origin/<base>` sets `<b>`'s upstream to `origin/<base>` (git's default
  `branch.autoSetupMerge`). `lci push` without arguments keeps it: it adds `-u` only when there is no upstream (`cmd_push.go:235`).
  So every later push of the branch diffs against the base branch. GitHub diffs a push to an existing branch from its old tip (`before`).
- Minimal fixture: `fixtures/vx-min-upstream` (`ctl`, `p_a` `paths: ['a/**']`, `p_c` `paths: ['c/**']`), scenario `upm` of
  `findings/vx_tool.py`: `python findings/vx_gen.py min; python findings/vx_tool.py all upm2` (a new digit gives fresh branches).
  It is the steps below without `C2`, plus a control probe. First seen with `fixtures/vx-push`, scenario `up1` (with `C2`, `b/b.txt`).
- Steps (what the scenario does):
  1. `B0` (all files) pushed to `fx/vx-up1-base`.
  2. `git checkout -b fx/vx-up1 origin/fx/vx-up1-base` (upstream = `origin/fx/vx-up1-base`); commit `C1` changes `a/a.txt`; `git push origin fx/vx-up1`.
  3. The base moves: `X` (child of `B0`, changes `c/c.txt`) pushed to `fx/vx-up1-base`.
  4. On `fx/vx-up1`: `git merge --no-ff origin/fx/vx-up1-base` (what `git pull` does with this upstream), commit `C2` changes `b/b.txt`.
  5. `lci plan --json` / `lci run --json`, then `git push origin fx/vx-up1` (before = `C1`).
- Minimal (`upm1`, push of the merge `M` only, before `C1`): GitHub runs `ctl`, `p_c` (https://github.com/sankalphs/lci-difftest/actions/runs/48203728955,
  SHA `be58cd4f16`). lci (Windows and WSL) runs `ctl`, `p_a`: `p_c` is skipped (`no-match`), `p_a` runs. Control: the same commit after
  `git branch --set-upstream-to=origin/fx/vx-upm1` gives `ctl`, `p_c` on both hosts (MATCH). So the upstream name is the cause.
- Expected (GitHub, `up1`, push of `C2`, before `C1`): `ctl`, `p_b`, `p_c`, `pi_a` (the push brings `c/c.txt` from the merge and `b/b.txt`).
  https://github.com/sankalphs/lci-difftest/actions/runs/48119762341 (ctl; SHA `3a00346d93`).
- Actual (lci, Windows and WSL): `ctl`, `p_a`, `p_b`, `pi_a`. `p_c` does not run (false green: the changed `c/` code is never tested),
  `p_a` runs although the push does not change `a/`. Plan: `git.upstream = origin/fx/vx-up1-base`, `diff_base = origin/fx/vx-up1-base`,
  `p_c` `no-match` "paths: no changed file matches [c/**]". The push payload in the same run uses `origin/fx/vx-up1` (`before = C1`, as GitHub),
  so the path diff and `github.event.before` disagree.
- First push (step 2, new branch) matched: GitHub and lci both ran `ctl`, `p_a`
  (https://github.com/sankalphs/lci-difftest/actions/runs/48119725723).
- ADRs: ADR 0023's table says a push diffs `<upstream>...HEAD`, and ADR 0077 covers only a branch with no upstream. Neither says what
  happens when the upstream is another branch, and neither lists it as a known gap; GitHub's rule ("pushes to existing branches: diff with
  the old tip") is the one ADR 0023 means to follow. So this is a bug, not a documented gap.
- Likely cause (code reading at main; 5b2d0a9 measured): `internal/git/git.go` `Refs` (main :466, 5b2d0a9 :453) returns `in.Upstream` as the push diff base for any upstream; `PushBase`
  (`origin/<branch>`, else the new-branch base) is used only when there is no upstream (`internal/cli/cmd_plan.go:298-319`). `PushRange` uses
  `refs/remotes/<remote>/<branch>`. A fix: for push, diff against `<remote>/<branch>` when it exists, else the new-branch base, whatever the
  upstream is (code reading: `lci push -- origin <b>` sets `pushBranch`, `cmd_push.go:276`, and so already gets this base; not measured). The same holds for an upstream on another
  remote or a local branch (`branch.<b>.remote = .`; code reading).
- Duplicate check: none ("upstream", "tracking branch", "diff base", "@{upstream}"). Sathvikar01/lci#41 and Sathvikar01/lci#10 (closed) set the upstream and
  no-upstream rules; they do not cover an upstream with another name.

## Fixtures

| fixture / scenario | windows | linux | notes |
|---|---|---|---|
| vx-prt1 (`pr_k.py`, sankalphs/lci-difftest#38, `--pr`) | 2 diffs (pr_te, pr_tn: F1) | same (`--event-file`) | 13 workflows; the other 11 MATCH |
| vx-prt1 `--plain` | base = main (ADR 0032 design) | same | not a finding |
| vx-min-prtypes (`pr_k.py`, sankalphs/lci-difftest#39, `--pr`) | 2 diffs (pr_te, pr_tn: F1) | same | pr_ctl MATCH |
| vx-min-upstream `upm1` merged | p_a extra, p_c missing (F2) | same | |
| vx-min-upstream `upm1` control (upstream = origin/<branch>) | MATCH | MATCH | distinct marker = #119 |
| vx-push `up1` p1 (new branch, upstream origin/base) | MATCH | MATCH | |
| vx-push `up1` p2 (second push after merging the moved base) | p_a extra, p_c missing (F2) | same | distinct marker = #119 |
| vx-push `tg1` on-tag (new branch on a commit that only a pushed tag has) | MATCH (paths) | MATCH | commits list = #119 |
| vx-push `tg1` at-tag (new branch exactly at a tag-only commit) | MATCH | MATCH | |
| vx-push `mg1` merge-only (new branch = merge of two pushed branches) | p_a missing | same | #172 (closed), main's rule matches |
| vx-push `mg1` merge-then-d | p_a missing | same | #172 (closed); commits list = #119 |

## Comment candidates

- **#172** (closed): one more shape for its regression test, measured on GitHub. A new branch whose only new commit is a merge of two pushed
  branches (`L1` adds `a/`, `R1` adds `b/`, both children of `B0`): GitHub runs `paths: a/**` and `b/**`
  (https://github.com/sankalphs/lci-difftest/actions/runs/48119909503, ctl), so it diffs from `merge-base(L1, R1)` = `B0`, not from the first
  parent. 5b2d0a9 diffs from `M~1` = `L1` and skips `a/**`. main's `PushBase` (`merge-base --octopus` of the boundary commits) gives `B0`:
  expected to match. Same with a commit after the merge (run 48119939665).

## Notes

- GitHub counts commits that only a pushed tag has as part of a new-branch push: for `fx/vx-tgb1` (tag-only `T1` + new `C2`) it ran `p_a`
  (the file of `T1`) and listed `T1` and `C2` in `commits` (both `distinct: true`); for `fx/vx-tgz1` (exactly at a tag-only commit) it ran
  `p_c`. lci's `--not --remotes` rule (tags are not remotes) gives the same paths result. The commits list of 5b2d0a9 has only HEAD (#119,
  fixed on main, where `news` includes `T1`).
- For the `up1` p2 push GitHub sends `distinct: false` for `X` (already on `fx/vx-up1-base`); 5b2d0a9 sends `true` (#119; main reads
  `distinct` from `--not --remotes`, expected to match).
- `push: types: []` / `types: ~` are refused at load by 5b2d0a9 (#158 scope); not run on GitHub here.
- The `pr_k.py` plain variant uses `main` as base (ADR 0032): every base-filtered workflow differs; design, not compared.

- Left behind: branches `fx/vx-up1`, `fx/vx-up1-base`, `fx/vx-upm1`, `fx/vx-upm1-base` (F2 evidence). sankalphs/lci-difftest#38 and sankalphs/lci-difftest#39 are closed and
  their branches are deleted (pr_k cleanup).
  Tags `fxtag-vx-tg1a`/`fxtag-vx-tg1c` and the tg/mg branches are deleted (their runs stay queryable by SHA). Local scratch
  (`%TEMP%\vx`, `%TEMP%\lci-difftest-work\*vx*`, `%TEMP%\fxpr-*` of my PR runs, WSL `/tmp/vx-work` and `~/difftest-work/*vx*`) is deleted. No `--isolate` run, so no lci-slots entries.
  No secrets, variables or environments were created.

## Checked and matching

- pull_request (`--pr` and `--event-file`, synchronize): `types: synchronize` (a scalar), `types: [synchronize, synchronize]`,
  `paths: ['c/**']` where only the base changed `c/` after the fork (no run), `paths: ['.github/workflows/**']` (no run),
  `branches` matched against the base, not the head (`['fx/vx-prt?']`, no run), `paths` + `branches`.
- pull_request changed-file limit: the head changes 302 files (`a/a.txt`, `z/f001..f300`, `zz/t.txt`). GitHub ran `paths: z/f299.txt` (file 300),
  `z/f300.txt` (file 301) and `zz/**` (file 302); lci too. So there is no 300-file limit for pull_request paths (lci limit 3000, as push).
- push: `tags-ignore` + `paths` on a branch push: no run on either side; `paths: ['.github/workflows/**']` with no workflow change: no run.

## Ruled out

- `mg1` diffs: #172 (closed, fixed on main by `merge-base --octopus`). Commit list / `distinct` diffs: #119 (closed).
- Plain `--event pull_request` base = default branch: ADR 0032/0023 design.
