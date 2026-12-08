# Findings: prefix we (which workflows a push starts, and its payload)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows) and `lci 0.0.0-20261206211229-5b2d0a9df5d2` (WSL Ubuntu-26.04). Both hosts were tested.
lci main at the time of writing: `a3405dea` (after PR #426, which fixed #168 and #119 with a three-dot push diff). For each finding, "main"
below says whether the cause is still in `origin/main`. That comes from reading the code and from running the same `git diff` in the work
tree, not from a build of main.

Helpers (all in `findings/`):
- `we_skip.py pub|gh|report`: builds exact commit messages with `commit-tree`, pushes each case to `fx/we-sk` (fast-forward, one head SHA per push),
  then pushes a control commit with no marker. New-branch and tag cases follow. `gh` lists the runs per head SHA from `actions/runs?head_sha=`.
  Results: `findings/we_skip.json`.
- `we_plan.sh <dir>`: `lci plan --json` at the skip-marker heads (the same script runs on Windows with `PY=python`, and in WSL).
- `we_gen.py`: writes the push-shape fixtures `fixtures/we-*` (commit graphs for `harness/zl_pub.py`).

---

## 1. lci ignores commit-message skip markers: a push whose head commit has `[skip ci]` (and the other markers) runs every workflow; GitHub starts none

- OS: both. Severity: low (design question). lci runs more than GitHub. This gives a false red or a blocked `lci push`, not a false green.
- Expected (GitHub): no workflow run for the `push` when the **head commit** message has one of the markers below. The control push after
  each case ran. Two queries, minutes apart, gave the same counts (16 pushes with no run, 51 with a run).

| case (head message) | GitHub | lci plan (Win + WSL) |
|---|---|---|
| `[skip ci] title`, `title [ci skip]`, `title [no ci]`, `title [skip actions]`, `title [actions skip]` | no run | `match` / `run` (tested `[skip ci]`) |
| each of the 5 markers in the body (`t: change\n\n...[no ci]...`) | no run | `match` / `run` (tested `[no ci]`) |
| `foo[skip ci]bar` (in a word) | no run | not tested (same code path) |
| `t: change\n\n\nskip-checks: true` (two blank lines before the trailer) | no run | `match` / `run` |
| head `head [skip ci]`, older commit plain (2-commit push) | no run | `match` / `run` |
| merge head `Merge side [skip ci]` | no run | `match` / `run` |
| new branch `fx/we-sk-new1`, head `[skip ci] new branch` | no run | `match` / `run` |
| tag `we-sk-t1` at a `[skip ci]` commit | no run | `match` / `run` (`--tag we-sk-t1`) |
| `[SKIP CI]`, `[Skip Actions]` (case), `[skip  ci]`, `[skip-ci]`, `skip ci`, `(skip ci)` | ran | (match) |
| head plain, older commit `[skip ci]`; merge head plain whose side commit has `[skip ci]` | ran | (match) |
| `skip-checks: true` after one blank line, `skip-checks:true`, `skip-checks: false`, `Skip-Checks: True`, as the title, not the last line, after `Signed-off-by:`, inline (`note skip-checks: true`) | ran | (match) |

  GitHub's rule from these runs: the 5 lower-case bracket markers anywhere in the head commit message (exact case and spacing; not in other
  commits of the push); `skip-checks: true` only after two blank lines (not after one; not with other trailers). Note that `[skip ci]`
  also stopped the run for a new branch and for a tag push.
  Runs and SHAs: `findings/we_skip.json`. Examples: `[skip ci] title` = `3c1bdc1007c76a5287a12dec4694467db28b77b2` (no run), its control
  `e2a5861bba` = https://github.com/sankalphs/lci-difftest/actions/runs/47978105718; `skip-checks` two blank lines = `6547d2db58` (no run),
  one blank line = `f7a42532b0` = https://github.com/sankalphs/lci-difftest/actions/runs/47987643091 (ran).
- Actual (lci 5b2d0a9, Windows and WSL): `lci plan --json` gives `filter: match`, `status: run` for `.github/workflows/we-sk.yml` in every
  case above. `lci run` and `lci push` would run all jobs.
- Minimal workflow (`fx/we-sk`, `.github/workflows/we-sk.yml`):

```yaml
name: we-sk
on:
  push:
    branches: ['fx/we-sk*']
    tags: ['we-sk-*']
jobs:
  ran:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran=yes"
```

- Repro: `git commit --allow-empty -m "[skip ci] title"` on a branch with this workflow, then `lci plan --json`. GitHub starts no run for
  the same push. Or: `sh findings/we_plan.sh <dir>` (clones `fx/we-sk` and plans the cases).
- Likely cause: lci has no skip-marker code. `git grep -i "skip ci\|skip-checks" origin/main` finds nothing. The filter is decided in
  `internal/workflow` (`filter`/`filter_notes`); the head message is already read in `internal/runner/event.go` `headCommit`. main: still present.
- Design note: the result could be `no-match` with a note (`skip:commit-message`). Then `lci push` with a skip marker would run nothing and hit
  `guard.no_jobs`. That needs a decision. Also note: a pull_request uses the PR head commit (not tested here).
- Duplicates: none. Searched `skip ci`, `ci skip`, `skip-checks`, `commit message skip` on sankalphs/lci and Sathvikar01/lci.

## 2. Push payload `commits` lists every new commit (up to 2048); GitHub Actions lists only the last 20

- OS: both. Severity: medium. A workflow that reads `github.event.commits` gets other data. Examples: a WIP or commit-message check, a
  changelog, `commits.*.message` in `if:`. A bad commit message in the oldest commits of a push of more than 20 commits fails on lci but
  passes on GitHub (false red). GitHub's 20 commits are a subset of lci's list. Values that depend on the count or the first entry also differ:
  `commits[0]` is `c1` on lci and `c6` on GitHub, and `length`/`join` checks differ (false red or false green).
- Fixture `we-many25`: `fx/we-many25` at `A` (`da4ab0feb9`), then one fast-forward push of 25 commits `c1`..`c25` (`62d5596fb5`).
  Minimal: `we-min-c21` (only `ctl.yml`, 21 commits, `5863dffa13`): GitHub `commits_n=20`, `c2|...|c21`
  (https://github.com/sankalphs/lci-difftest/actions/runs/47989249957); lci 21, `c1|...|c21`, on both OSes. So the cap is exactly 20.
- Repro: `python findings/we_gen.py`, then for `m` in `publish gh win linux`: `python harness/zl_pub.py $m we-min-c21`, then
  `python harness/zl_pub.py compare we-min-c21`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47987898554): `commits_n=20`, messages `c6|c7|...|c25` (the
  **last** 20, oldest first). `compare=compare/da4ab0feb9b2...62d5596fb522` is still the full range.
- Actual (lci, both OSes): `commits_n=25`, `c1|...|c25`. `compare`, `before`, `after`, `forced` match.
- Minimal step (in `pay.py`, read from `$GITHUB_EVENT_PATH`): `print("DIFF::commits_n=%d" % len(e["commits"]))`.
- Likely cause: `internal/git/git.go` `maxPushCommits = 2048` (`PushRange`, `git log --reverse -n 2048 before..HEAD`). GitHub's Actions push
  payload keeps 20. (The webhook documentation says 2048; the Actions event does not.) Also, `git log --reverse -n N` keeps the newest N.
  That is the right end, but N should be 20. ADR 0104 documents "at most 2048"; the runs show 20. main: still 2048 (`git.go:508`).
- Duplicates: none. Searched `2048 commits`, `20 commits payload`. Related: #119 (closed by PR #426: which commits are listed for a new
  branch, `distinct`, forced) and Sathvikar01/lci#704 (the fix that added the list). After #426 a new branch lists all new commits, so the
  cap also matters there.

## 3. New branch whose new commit is a root commit (no parent): lci runs every path-filtered workflow as `unknown`; GitHub counts every file of the root commit as added

- OS: both. Severity: low. lci runs more, so the risk is a false red. A `paths` workflow that GitHub skips can fail locally.
- Fixture `we-rootnew`: a new branch `fx/we-rootnew` whose only commit `R` (`708cf8ebaa`) is a root commit. It has the workflows, `pay.py`,
  `README.md`, `nonce.txt` and `a/f.txt`. Workflows: `p_a` (`paths: ['a/**']`), `p_b` (`paths: ['b/**']`), `p_ign` (`paths-ignore: ['a/**']`).
- Expected (GitHub): `p_a` (https://github.com/sankalphs/lci-difftest/actions/runs/47978360523) and `p_ign`
  (https://github.com/sankalphs/lci-difftest/actions/runs/47978360479) ran. `p_b` did **not** run (`actions/runs?head_sha=708cf8eb...`
  lists ctl, p_a, p_ign only).
  Minimal `we-min-root` (only `ctl.yml` + `p_b.yml`, root commit `0f21226de9` with `a/f.txt`): GitHub ran only ctl
  (https://github.com/sankalphs/lci-difftest/actions/runs/47988864997); lci ran `p_b` on both OSes.
- Repro: `python findings/we_gen.py`, then for `m` in `publish gh win linux`: `python harness/zl_pub.py $m we-min-root`, then
  `python harness/zl_pub.py compare we-min-root`. By hand: `git checkout --orphan fx/x && git commit -m root` with a `paths: ['b/**']`
  workflow and no `b/` file, then `lci plan --json` (filter `unknown`, runs).
- Actual (lci, both OSes): `p_b` also runs (`only in lci`). The plan says `filter: unknown`, `paths: the changed files are unknown (no upstream or base)`.
- Design: ADR 0077 says "When that gives nothing (no branch, or a new commit is a root commit), the changed files stay unknown, as in
  ADR 0023". So this is documented. The runs show that GitHub knows the files here. Keep it low, as #170 and #259.
- Likely cause: `internal/git/git.go` `PushBase` returns `""` when the oldest new commit is a root commit (comment `// a root commit`, issue
  Sathvikar01/lci#10). GitHub diffs against the empty tree. `git diff --name-only 4b825dc642cb6eb9a060e54bf8d69288fbee4904 HEAD` (or
  `git ls-tree -r --name-only HEAD`) gives the same file set. main: still present (`git.go:487`).
- Duplicates: #169 (a root file named `HEAD`, other cause), #170 (new branch at a known commit, closed), Sathvikar01/lci#10 (closed; it made root commits `unknown`).

## 4. Force push to unrelated history (no merge base): GitHub runs no path-filtered workflow (also not `paths-ignore`); lci runs them

- OS: both. Severity: low. lci runs more, so the risk is a false red.
- Fixture `we-orphan`: `fx/we-orphan` at `X` (`28d1c34d14`, `A` + `b/f.txt`). Force push to `R` (`6a46bec15c`), a root commit with another
  tree (`a/f.txt` + the workflows). Old tip kept on `fx/we-orphan-old`.
- Expected (GitHub): only the unfiltered `ctl` ran (https://github.com/sankalphs/lci-difftest/actions/runs/47978351676). `p_a`, `p_b` and
  `p_ign` (`paths-ignore: ['a/**']`) did not run, although many files differ. The payload has `forced: true`, `compare/28d1c34d147f...6a46bec15ccf`
  and `commits` = `[R]`. lci gives the same payload.
- Actual (lci 5b2d0a9, both OSes): `p_a`, `p_b`, `p_ign` run (`paths: a/f.txt matches`, `paths: b/f.txt matches`, `paths-ignore: b/f.txt is not
  ignored`). This is the two-dot diff `X..R`.
- Minimal `we-min-orphan` (only `ctl.yml` + `p_ign.yml`, `X` = `A` + `b/f.txt`, forced to unrelated root `73174a9c08`): GitHub ran only ctl
  (https://github.com/sankalphs/lci-difftest/actions/runs/47989067966); lci ran `p_ign` on both OSes.
- Repro: `python findings/we_gen.py`, then for `m` in `publish gh win linux`: `python harness/zl_pub.py $m we-min-orphan`, then
  `python harness/zl_pub.py compare we-min-orphan` (the old tip stays on `fx/we-min-orphan-old`).
- main: `ChangedFilesTo` now runs `git diff X...R`. In the work tree, `git diff --name-only 28d1c34d14...HEAD` fails with
  `fatal: ...: no merge base` (exit 128). So `ok` is false, `ChangedKnown` is false, and `internal/workflow/filter.go` gives `unknown`
  ("the changed files are unknown"). All path workflows still run. GitHub's result is that of an empty diff, which main gives `no-match`
  (`filter.go:206`), for `paths` **and** `paths-ignore`.
- Likely cause: `internal/git/git.go` `ChangedFilesTo` (no special case when the old and new tip have no merge base).
- Note: the BRIEF says that GitHub started no run after an orphan force-push re-publish. That case was not checked here; it can be a different cause.
- Duplicates: none. Searched `unrelated history`, `no merge base`, `orphan`, `unrelated` on both repos. #168 (closed by PR #426) is the
  forced-push merge base; it does not cover the no-merge-base case.

## Fixtures

| fixture / branch | windows | linux | notes |
|---|---|---|---|
| fx/we-sk (`we_skip.py`, 35 cases + controls, 2 new branches, 2 tags) | plan: all `run` | plan: all `run` | F1 (GitHub skips 16) |
| we-rewind | 2 diffs (p_b, p_ign only in lci) | same | #168 scope, expected fixed on main |
| we-amend | 1 diff (p_a only on GitHub, false green) | same | #168 scope, expected fixed on main (comment) |
| we-orphan | 3 diffs (p_a, p_b, p_ign only in lci) | same | F4 |
| we-rootnew | 1 diff (p_b only in lci) | same | F3 |
| we-merge | MATCH | MATCH | payload + paths |
| we-many25 | 4 marker diffs (commits list) | same | F2 |
| we-min-c21 | 4 marker diffs (20 vs 21) | same | F2 minimal |
| we-min-root | 1 diff (p_b only in lci) | same | F3 minimal |
| we-min-orphan | 1 diff (p_ign only in lci) | same | F4 minimal |

## Comment candidates

- **#168** (closed by PR #426): two more force-push shapes for the regression test, both measured on 5b2d0a9. (1) Amend the message only
  (same tree, same parent; `we-amend`, before `8cf6d1de8e`, after `32bec79b1e`): GitHub ran `p_a` (`paths: a/**`, the file the amended commit
  changed; https://github.com/sankalphs/lci-difftest/actions/runs/47978286656). lci 5b2d0a9 skipped all path workflows (`paths: no changed
  files versus the base`). That is a **false green**. In the work tree, the three-dot diff of main gives `a/f.txt`, so main is expected to
  match. (2) Rewind to an ancestor (`we-rewind`, `7512c5ef94` -> `23c8f5a69a`): GitHub ran no path workflow (ctl only,
  https://github.com/sankalphs/lci-difftest/actions/runs/47978261033); lci 5b2d0a9 ran `p_b` and `p_ign` (files of the dropped commit).
  The three-dot diff is empty, and main's `filter.go:206` gives `no-match`, so main is expected to match. Not run with a main build.
  Payload for both matched (`forced: true`, `commits` `[]` / `[Y]`).

## Notes

- GitHub's Actions push payload has no `added` / `removed` / `modified` keys in `head_commit` or `commits[]`. Keys are
  `author, committer, distinct, id, message, timestamp, tree_id, url`. Top-level keys (without sender/pusher/repository) are
  `after, base_ref, before, commits, compare, created, deleted, forced, head_commit, ref`. lci gives the same keys. This matches `findings/u.md`.
- Host memory was very low during this work (commit free 100-500 MB, WinError 1455 once). Two background publish runs hung on `git push`
  and were restarted. `we_skip.py` resumes from the commits that are already on `fx/we-sk`.
- The old tips of the forced shapes are kept on `fx/we-rewind-old`, `fx/we-amend-old`, `fx/we-orphan-old`. Without them a clone cannot set
  `origin/fx/<b>` to `before` (`u_local.py` update-ref fails). `we_gen.py` now pushes `{b}-old` in `pre`, so a re-publish keeps it.
- GitHub "no run" results were queried twice, minutes apart, for every case (skip cases, we-rootnew, we-orphan, we-min-root, we-min-orphan). Same result.
- Left behind on sankalphs/lci-difftest (for repro): branches `fx/we-sk`, `fx/we-sk-new1`, `fx/we-sk-new2`, `fx/we-rewind(-old)`,
  `fx/we-amend(-old)`, `fx/we-orphan(-old)`, `fx/we-rootnew`, `fx/we-merge`, `fx/we-many25`, `fx/we-min-c21`, `fx/we-min-root`,
  `fx/we-min-orphan(-old)`. Tags `we-sk-t1` and `we-sk-t2` are deleted; their runs stay queryable by SHA (`findings/we_skip.json`).
  Local temp clones, `lci-difftest-work/fx_we-*` (Windows and WSL) and the helper build dirs are deleted. No `--isolate` run, so no lci-slots entries.
  No secrets, variables or environments were created. `git fetch origin main` ran once in `D:\Coding\lci` (remote ref only, no branch change).

## Checked and matching

- `we-merge` (fast-forward push whose head merges an unpushed side branch): commits `main one|side one|Merge side` (same order), `distinct`,
  `compare`, `head_commit`; paths `p_a`, `p_b`, `p_ign` all ran on both sides.
- Payload of rewind (`commits: []`, `forced: true`), amend, orphan (`commits: [R]`), root new branch (`created: true`, `before` zeros,
  `compare=commit/<sha12>`), merge: all DIFF markers match.
- Skip markers that GitHub does **not** honor (upper case, other spacing, no brackets, marker in a non-head commit, one blank line before
  `skip-checks`): lci runs, GitHub runs. Same result.

Already measured by other children (not rerun here):
- Rename (old and new path), delete-only, chmod-only, gitlink pointer, symlink, binary, case-only rename, merged side branch files,
  net-zero push, empty commit, new-branch diff base, the diff file limit (3000 files, `zl-n301`/`zl-n3000`/`zl-n3001`): `findings/zl.md`.
- Glob syntax (`*`, `**`, `?`, `+`, `!` order, `./`, leading `/`, trailing `/`, case, unicode, spaces, NFC/NFD),
  `paths` + `paths-ignore`, `branches` + `branches-ignore`, `tags` + `tags-ignore` (refused by both), `tags` + `paths`: `findings/zl.md`, `findings/xm.md`.
- Payload `commits` list, `distinct`, `forced`, `compare` (new branch, ff, forced): #119; `timestamp`: #118; `HEAD` root file: #169;
  forced-push paths base: #168; new branch at a known commit: #170; >1000 commits: #259. Messages (multi-line, CRLF, unicode): `findings/u.md`.

## Ruled out

- `pusher` / `sender` values: not compared (real account; ADR 0085, `findings/u.md`).
- `head_commit.added/removed/modified`: GitHub does not send them, so no gap.
- Not tested: pull_request head-commit skip markers, `skip-checks` for check suites outside Actions, the order of the 20 commits when a merge is in a long push.
