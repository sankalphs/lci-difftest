# Findings: prefix e (which workflows run for a push, ref contexts)

lci version for all findings: `lci 0.0.0-dev+1bd0c06 (1bd0c06512a03d9ca4c49d5c8c7456fe50a05297, 2026-12-06T09:55:32Z, go1.27.4, windows/amd64)` (WSL: bfbcbe4, same tree).

Steps to reproduce (all findings): from `D:\Coding\lci-difftest`, run `python harness/difftest.py all <fixture>`, then read `out/<fixture>/report.md`.
By hand: clone branch `fx/<fixture>` of sankalphs/lci-difftest and run `lci plan --json` / `lci run --json --os-policy strict --no-cache`.

Harness note: `local.py` clones the pushed branch, so lci sees an upstream equal to HEAD (an "already pushed" branch).
GitHub sees a push that CREATES the branch. Where that matters (path filters, `event.created`, `event.before`), I re-ran lci
on an UNPUSHED copy (upstream unset, remote-tracking ref deleted):

```sh
git clone -q --single-branch --branch fx/<fixture> https://github.com/sankalphs/lci-difftest.git w && cd w
git branch --unset-upstream
git update-ref -d refs/remotes/origin/fx/<fixture>
lci plan --json          # result.git.changed_known, workflows[].filter
lci run --json --os-policy strict --no-cache
```

Note: the GitHub default branch of sankalphs/lci-difftest is `fx/py-basic`, not `main` (`gh api repos/sankalphs/lci-difftest -q .default_branch`).

---

## 1. `!` patterns in `branches-ignore` / `paths-ignore` are literal globs; GitHub applies them as re-includes

- OS: both
- Minimal fixture: `e-min-ignore-neg` (branch `fx/e-min-ignore-neg`)

```yaml
on:
  push:
    branches-ignore: ['fx/**', '!fx/e-min-ignore-neg']
jobs:
  ign:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran_ign=yes"
```

- Expected (GitHub): the workflow runs. The later `!` pattern takes the branch back out of the ignore list.
  Run: https://github.com/sankalphs/lci-difftest/actions/runs/47644836149 (success). Also `e-edge` x02: https://github.com/sankalphs/lci-difftest/actions/runs/47644074272
- Same for `paths-ignore`: `paths-ignore: ['**', '!src/**']` ran on GitHub for a push that changes `src/` files
  (`e-paths` p15: https://github.com/sankalphs/lci-difftest/actions/runs/47644054874). `paths-ignore` with all files ignored
  (p17) did not run, so GitHub evaluated the filter.
- Actual (lci): `ign.yml: skip/no-match`, note `branches-ignore: fx/e-min-ignore-neg is ignored`. report: `ign.yml/ign: only on GitHub (success)`.
  For `paths-ignore`, a local repo with upstream at commit A and commit B adding `src/app.py` gives
  `pi.yml skip no-match ['paths-ignore: every changed file is ignored']`. Steps:

```sh
git init -q -b fx/pi pi && cd pi && mkdir -p .github/workflows
printf 'name: pi\non:\n  push:\n    paths-ignore: ["**", "!src/**"]\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n' > .github/workflows/pi.yml
echo a > README.md && git add -A && git commit -qm A
git update-ref refs/remotes/origin/fx/pi HEAD
git config remote.origin.url https://example.invalid/x.git
git config branch.fx/pi.remote origin && git config branch.fx/pi.merge refs/heads/fx/pi
mkdir src && echo x > src/app.py && git add -A && git commit -qm B
lci plan --json   # pi.yml: skip, no-match
```

- Likely cause: `internal/workflow/filter.go:194` (branches-ignore) and `firstNotIgnored` `:272` (paths-ignore)
  use `MatchAny`, which treats `!x` as a literal glob. The positive lists use the ordered `MatchList`.
  `tags-ignore` (`:161`) uses the same `MatchAny`; code reading only, not tested (a branch push cannot test it).
- Duplicate check: no open match. Related: Sathvikar01/lci#553 (closed) said "`*-ignore` filters do not reject `!` patterns ... as GitHub does".
  The GitHub runs above show GitHub accepts `!` in `branches-ignore`/`paths-ignore` and honors it. Neither rejects nor literal is correct.

## 2. A `branches` list of only `!` patterns runs the workflow; GitHub never runs it

- OS: both
- Minimal fixture: `e-min-only-neg`

```yaml
on:
  push:
    branches: ['!main']
```

- Expected (GitHub): no run for `neg.yml`. There is no workflow-file error either. Only `base.yml` ran:
  https://github.com/sankalphs/lci-difftest/actions/runs/47644840085. Also `e-edge` x13 (same filter): no run.
- Actual (lci): `neg.yml: run/unknown`, note `branches: [!main] has no positive pattern; GitHub requires one before a ! pattern`.
  report: `neg.yml/neg: only in lci (success)`.
- Likely cause: `internal/workflow/filter.go:185` (`onlyNegated(t.Branches)` gives `FilterUnknown`, and unknown includes the workflow).
  The same rule exists for `tags` (`:152`) and `paths` (`:213`). GitHub treats the list as "match nothing", so `no-match` is the GitHub result.
- Duplicate check: related Sathvikar01/lci#305 (closed), "The planner silently skips push filters that contain only exclusions".
  That issue asked to flag such lists as invalid, citing the docs ("GitHub requires at least one positive pattern"). lci now marks them
  `unknown` and runs the workflow. The GitHub run above shows GitHub neither errors nor runs: the pre-#305 `skip:filter` was the GitHub result.

## 3. `on: create` workflows do not run for a push that creates the branch

- OS: both
- Minimal fixture: `e-min-create`

```yaml
on:
  create:
jobs:
  created:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran_created=yes"
```

- Expected (GitHub): pushing the new branch `fx/e-min-create` starts a `create` run next to the `push` runs:
  https://github.com/sankalphs/lci-difftest/actions/runs/47644843966 (success). Also `e-events` v06: https://github.com/sankalphs/lci-difftest/actions/runs/47644050753
- Actual (lci): `created.yml: skip/none` (reason `skip:event`), also on an unpushed new branch, where lci itself sets `github.event.created: true`.
  report: `created.yml/created: only on GitHub (success)`.
- Likely cause: `internal/planner/plan.go:193`. Only the single local event (`push`) selects workflows. A new branch push on GitHub
  also fires `create`.
- Severity: feature gap. A green `lci push` of a new branch does not cover `create` workflows. No ADR mentions `create`.
- Duplicate check: none found (`create event`).

## 4. One invalid workflow file stops the whole run; GitHub still runs the other workflows

- OS: both
- Minimal fixture: `e-min-invalid-other`

```yaml
# bad.yml
name: bad ${{ github.ref_name }}
on: push
jobs:
  bad:
    runs-on: ubuntu-latest
    steps:
      - run: echo bad
# base.yml: a normal `on: push` workflow (job ok passes, job red fails)
```

- Expected (GitHub): `bad.yml` fails as "Invalid workflow file: (Line: 1, Col: 7): Unrecognized named-value: 'github'"
  (https://github.com/sankalphs/lci-difftest/actions/runs/47644856154). `base.yml` runs normally
  (https://github.com/sankalphs/lci-difftest/actions/runs/47644857345: ok success, red failure).
- Actual (lci): exit 2, `config.workflow_invalid` `.github/workflows/bad.yml:1: expressions are not allowed here (column 7)`. No job runs.
- lci finds the same file error as GitHub (good). The difference is the scope: the error aborts every workflow.
  This can be intended (fail closed, ADR 0022/0087). Report it so the orchestrator can decide. With `--json`, an agent sees no results
  for the valid workflows, so it cannot fix them in the same loop.
- Likely cause: `internal/workflow/load.go:97` (`Load` returns no workflows when any file is bad; its comment says so).
- Duplicate check: none found (`invalid workflow other workflows`).

## 5. A root commit on a new branch gives `unknown` path filters; GitHub diffs it against the empty tree

- OS: both
- Fixture: `e-paths` (a new branch whose only commit is a root commit; the harness always pushes one). Files: `src/*.py`, `docs/readme.md`,
  `README.md`, `.gitattributes`, `.github/workflows/*`.
- Expected (GitHub): every file of the commit counts as changed. Ran: `paths: ['src/**']`, `['*.md']`, `['**.py']`,
  `paths-ignore: ['docs/**']`, and p18 `paths-ignore: ['**/*.md', '**/*.py', '.github/**']` (only `.gitattributes` is left).
  Did NOT run: `paths: ['nothere/**']` (p02), `paths-ignore: ['**']` (p03), `branches: fx/** + paths: nothere/**` (p09),
  p17 (p18 plus `.gitattributes`). p18 shows the base is the empty tree, not the default branch `fx/py-basic`:
  `.gitattributes` is the same on both branches, so a diff against `fx/py-basic` leaves no unignored file and p18 would not run.
  Runs: https://github.com/sankalphs/lci-difftest/actions/runs/47644054873 (p01), .../47644054854 (p13), .../47644054859 (p18).
- Actual (lci, unpushed copy, `noup.py e-paths --plan-only`): `changed_known: false`; every path-filtered workflow is `run/unknown`,
  so p02, p03, p06, p09, p17 run locally but not on GitHub.
- Likely cause: ADR 0077 diff base: "else the parent of the oldest commit no remote has ... only when neither exists are the changed files unknown".
  For a root commit, git's empty tree (`4b825dc642cb6eb9a060e54bf8d69288fbee4904`) is the base GitHub uses.
  Code: `internal/git/git.go:471` `PushBase` returns "" when "the oldest new commit is a root commit (issue #10)"; caller `internal/cli/cmd_plan.go:308`.
- No `e-min-*` fixture: the harness always clones the pushed branch, so lci never sees the unpushed state there. Repro: the
  unpushed-copy steps at the top with `<fixture>` = `e-paths`.
- Severity: low (orphan branches are rare); this is documented as `unknown` in ADR 0077, but the GitHub result is known.
- Duplicate check: none found.

## 6. (probable duplicate) `GITHUB_HEAD_REF` / `GITHUB_BASE_REF` are unset on push; GitHub sets them to empty

- OS: both. Fixture `e-refctx2` (`echo "[${GITHUB_HEAD_REF-unset}]"`): GitHub `[]`, lci `[unset]`.
  Run: https://github.com/sankalphs/lci-difftest/actions/runs/47644852068 (ctx job).
- Child d already has fixture `d-min-headref-unset` for this. Not reported again here.

---

## Ruled out (not reported)

- `e-conc`: with the default `--parallel 1`, lci never cancels a pending job (`jb`) or a running job with `cancel-in-progress` (`ka`); GitHub does.
  ADR 0113 documents it ("With `--parallel 1` two legs never overlap"). `e-min-conc` with `--parallel 4`: Windows MATCH, Linux same conclusions
  (`ka` cancelled before its step started, so the step list is empty; GitHub cancelled it during `sleep`). Timing only.
- Path filters in the harness state (upstream == HEAD): lci gives `no-match` ("no changed files versus the base"), GitHub runs them for the
  branch-creating push. ADR 0077 says this is intended for an already pushed branch. Same cause for `e-edge` x06.
- `e-event` / `e-ifref` in the harness state: `event.created` false, `event.before` = HEAD sha, `commits` empty. On an unpushed copy lci gives
  `created: true`, `before` all zeros, `forced: false`, `base_ref: null`, `commits[0].id == sha`, same `head_commit.message`/`tree_id`/`added`(empty),
  and job `if: startsWith(github.ref, 'refs/heads/fx/') && github.event.created` runs, as on GitHub. Remaining diffs are token-only fields
  (ADR 0085): no `sender`, no `repository.private`/`fork`; `author.username: ""` where GitHub omits the key.
  (`repository.default_branch` matches in the full harness clone; it was empty only in my `--single-branch` copy, which has no `origin/HEAD`.)
- Workflow `name:` with an expression and `branches` + `branches-ignore` together: GitHub and lci both reject the file (see finding 4 for the scope).
- Job-level `env` that reads `env.*`: lci rejects it at plan time; GitHub's context table also does not allow `env` there.
- `?` in branch filters is "zero or one of the previous character" on GitHub; lci agrees (`fx/e-branche?` does not match `fx/e-branches`).

## Fixtures run

| fixture | windows | linux | GitHub run (one) |
|---|---|---|---|
| e-branches (22 filter variants: `**`, `*`, `?`, `+`, `[a-c]`, `[!a]`, `!` re-include, branches-ignore, tags-only, tags-ignore-only, branches+tags) | MATCH | MATCH | see out/e-branches/report.md |
| e-events (push, lists, pull_request, dispatch, schedule, create, call, release, delete, workflow_run, ...) | 1 diff (F3) | 1 diff (F3) | 47644050753 |
| e-paths | 10 diffs (harness state; F5 on unpushed copy) | 10 diffs (same) | 47644054874 |
| e-refctx | lci error (name expression; F4) | lci error (same) | 47644058995 |
| e-event | 27 diffs (harness state; unpushed copy matches, see Ruled out) | 27 diffs (same) | see out/e-event |
| e-ifref | 11 diffs (harness state; unpushed copy: only `sender.login`) | 11 diffs (same) | see out/e-ifref |
| e-conc | 6 diffs (`--parallel 1`, ADR 0113) | 6 diffs (same) | see out/e-conc |
| e-edge | 3 diffs (F1 x02, F2 x13, x06 harness state) | 3 diffs (same) | 47644074272 |
| e-invalid | lci error = GitHub invalid file (match in substance) | same | see out/e-invalid |
| e-min-ignore-neg | 1 diff (F1) | 1 diff (F1) | 47644836149 |
| e-min-only-neg | 1 diff (F2) | 1 diff (F2) | 47644840085 |
| e-min-create | 1 diff (F3) | 1 diff (F3) | 47644843966 |
| e-min-conc (`--parallel 4`) | MATCH | 1 diff (timing, Ruled out) | 47644848431 |
| e-refctx2 | 2 diffs (F6, dup of d) | 2 diffs (same) | 47644852068 |
| e-min-invalid-other | F4 | F4 | 47644856154 |
