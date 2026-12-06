# Findings: prefix `u` (push payload with several commits, git state in jobs, submodules)

lci: Windows `0.0.0-dev+1bd0c06`, WSL `bfbcbe4` (same tree).
Helper: `harness/u_pub.py` (publishes several commits, tags or submodules; `u.json` in the fixture names the plan)
and `harness/u_local.py` (local.py; with `U_BEFORE=<sha>` it keeps `origin/<branch>` at an older commit, so lci sees a
branch update as in #704). Run: `python harness/u_pub.py all <fixture>...` from `D:\Coding\lci-difftest`.

Commit plan of the payload fixtures (`plan_payload`): `c0` on `fx/<name>-base` (on the remote), `side` = `c0` + 1 commit
on `fx/<name>-side` (on the remote), then on `fx/<name>`: `c1` (author `+05:30` date, committer `-08:00` date, unicode
message), `c2` (WIP message, author date `+00:00`, committer `-08:00`), `c3` = merge of `side`.

---

## 1. Push payload `timestamp` is the author date; GitHub gives the committer date

- OS: both. Default mode.
- Minimal fixture: `u-min-ts` (one commit, author date `2026-01-02T03:04:05+05:30`, committer date `2026-02-03T04:05:06+00:00`).
- Workflow (`fixtures/u-min-push/.github/workflows/minpush.yml`, job `show`):
  ```yaml
  on:
    push:
      branches: ['fx/**']
  jobs:
    show:
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          env:
            TS: ${{ join(github.event.commits.*.timestamp, ',') }}
            HEAD_TS: ${{ github.event.head_commit.timestamp }}
          run: |
            echo "DIFF::ts=$TS"
            echo "DIFF::head_ts=$HEAD_TS"
  ```
- Steps: commit with `GIT_AUTHOR_DATE=2026-01-02T03:04:05+05:30 GIT_COMMITTER_DATE=2026-02-03T04:05:06+00:00`, then `lci run --json`
  (`python harness/u_pub.py all u-min-ts`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47671748342): `head_ts=2026-02-03T04:05:06Z`,
  `ts=2026-02-03T04:05:06Z` (committer date; UTC as `Z`).
- Actual (lci): `head_ts=2026-01-02T03:04:05+05:30`, `ts=2026-01-02T03:04:05+05:30` (author date).
- Also in `u-min-ff`, `u-min-force`, `u-pl-*`: every `commits[i].timestamp` where the two dates differ (rebased,
  cherry-picked, amended commits).
- Likely cause: `internal/git/git.go:185` and `internal/git/git.go:523` use `%aI`; GitHub uses the committer date (`%cI`).
  The `Commit.Timestamp` comment (git.go:149) says "author date".
- Duplicates: none (`timestamp committer` on both repos). #20 (Sathvikar01) added the field; it did not compare the dates.

## 2. Push of a new branch with several new commits: `commits` has only HEAD, `compare` is the commit URL

- OS: both. Default mode.
- Minimal fixture: `u-min-new` (branch `fx/u-min-new` is new; its base `c0` and the merged `side` commit are on other
  remote branches; 3 new commits `c1`, `c2`, merge `c3`).
- Workflow: `minpush.yml` (above), with these steps:
  ```yaml
        - shell: bash
          env:
            IDS: ${{ join(github.event.commits.*.id, ',') }}
            COMPARE: ${{ github.event.compare }}
          run: |
            echo "DIFF::ids=$IDS"
            echo "DIFF::compare=$COMPARE"
        - name: refuse WIP commits
          if: contains(join(github.event.commits.*.message, ' '), 'WIP')
          shell: bash
          run: exit 1
  ```
- Steps (plain git; `python harness/u_pub.py all u-min-new` does the same):
  ```sh
  git checkout -b base && echo a > a.txt && git add -A && git commit -m base && git push origin base
  git checkout -b feature
  echo b > b.txt && git add -A && git commit -m "feat: one"
  echo c > c.txt && git add -A && git commit -m "WIP: two"
  echo d > d.txt && git add -A && git commit -m "fix: three"
  lci run --json        # feature is not pushed yet: no origin/feature
  git push origin feature   # GitHub: 3 commits, compare/<one12>^...<three12>
  ```
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47671682848): `commits` = the 3 commits that no
  remote branch had (`c1,c2,c3`, oldest first; the `side` commit is not listed), all `distinct: true`;
  `compare=https://github.com/sankalphs/lci-difftest/compare/b40796a4e7bc^...a2220f1702f0` (`<first new 12>^...<head 12>`).
  The WIP step runs and fails the job (exit 1).
- Actual (lci): `commits` = `[HEAD]` only; `compare=https://github.com/sankalphs/lci-difftest/commit/a2220f1702f0`.
  The WIP commit `c2` is not in the payload, so the job passes: a red GitHub leg is green locally.
- Same in `u-pl-new` (python changelog 3 vs 1 lines; node `wip-guard` red on GitHub, green in lci).
- Likely cause: `internal/runner/event.go:75-90`: with no `origin/<branch>` (`g.Push == nil`), `headCommit` gives
  `commits = [head]` and `compare` the commit URL (ADR 0104's rule, measured on a one-commit root push). ADR 0077 already
  finds the oldest commit that no remote has (`git rev-list HEAD --not --remotes`); the payload could list those commits
  and use `compare/<oldest12>^...<head12>`. A root commit keeps `commit/<sha12>` (ADR 0104, e.md).
- Duplicates: none. #704 (Sathvikar01, closed) fixed only the case with `origin/<branch>`.

## 3. Branch update: commits that a remote branch already has are `distinct: true`; GitHub gives `false`

- OS: both. Default mode.
- Minimal fixture: `u-min-ff`: `fx/u-min-ff` is pushed at `c1`, then fast-forwarded to `c3` (merge of `side`, which is
  on `fx/u-min-ff-side`). lci runs with `origin/fx/u-min-ff` = `c1` (`U_BEFORE`, the #704 path).
- Workflow (`minpush.yml`, job `show`):
  ```yaml
  on:
    push:
      branches: ['fx/**']
  jobs:
    show:
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          env:
            IDS: ${{ join(github.event.commits.*.id, ',') }}
            DISTINCT: ${{ join(github.event.commits.*.distinct, ',') }}
          run: |
            echo "DIFF::ids=$IDS"
            echo "DIFF::distinct=$DISTINCT"
  ```
- Steps (plain git):
  ```sh
  git checkout -b side main && echo s > s.txt && git add -A && git commit -m side && git push origin side
  git checkout -b feature main && echo 1 > 1.txt && git add -A && git commit -m c1 && git push -u origin feature
  echo 2 > 2.txt && git add -A && git commit -m c2
  git merge --no-ff -m "merge side" side
  lci run --json            # origin/feature = c1 (#704 path)
  git push origin feature   # GitHub: c2, side (distinct false), merge
  ```
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47671710951): `ids` = `c2,side,c3`,
  `distinct=true,false,true`.
- Actual (lci): same ids and order, `distinct=true,true,true`.
- Likely cause: `internal/runner/event.go:173` sets `"distinct": true` for every commit. GitHub sets `false` for a
  commit that the repository already had on another ref before the push (`git rev-list ... --remotes` check per commit).
- Duplicates: none (`distinct` on both repos).

## 4. Forced update: `commits` lists commits that another remote branch already has

- OS: both. Default mode.
- Minimal fixture: `u-min-force`: `fx/u-min-force` is pushed at `X` (child of `c0`, also kept on `fx/u-min-force-old`),
  then force-pushed to `c3`. lci runs with `origin/fx/u-min-force` = `X`.
- Workflow: the same `show` job as finding 3 (`IDS`, `DISTINCT`).
- Steps (plain git):
  ```sh
  git checkout -b side main && echo s > s.txt && git add -A && git commit -m side && git push origin side
  git checkout -b feature main && echo x > x.txt && git add -A && git commit -m X && git push -u origin feature
  git reset -q --hard main
  echo 1 > 1.txt && git add -A && git commit -m c1
  echo 2 > 2.txt && git add -A && git commit -m c2
  git merge --no-ff -m "merge side" side
  lci run --json                    # origin/feature = X, not an ancestor: forced
  git push --force origin feature   # GitHub: c1, c2, merge (side left out)
  ```
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47671738638): `forced` true, 3 commits
  `c1,c2,c3`; the `side` commit (already on `fx/u-min-force-side`) is not listed.
- Actual (lci): 4 commits `c1,c2,side,c3`, all `distinct: true` (`forced`, `before`, `compare` match).
  Same in `u-pl-force` (python changelog 3 vs 4, node `node_commits` 3 vs 4).
- Likely cause: `internal/git/git.go:521-523`: `git log before..HEAD` without excluding the other remote refs. On GitHub a
  forced push leaves out commits that are already in the repository (a fast-forward keeps them with `distinct: false`,
  finding 3). `--not --remotes` (minus `origin/<branch>`) for a forced push would match the observed list.
- Duplicates: none (`forced push commits`). Related: #704 (Sathvikar01).

## 5. `--isolate`: `fetch-depth: 0` has no `origin/main` when the clone has no local `main` (only local branches are fetched)

- OS: both. `--isolate` (and so `lci push`, ADR 0109).
- Minimal fixture: `u-min-iso-d0` (`difftest.json`: `"lci_args": ["--isolate"]`).
- Workflow:
  ```yaml
  on:
    push:
      branches: ['fx/**']
  jobs:
    full:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/checkout@v4
          with:
            fetch-depth: 0
        - shell: bash
          run: echo "DIFF::origin_main=$(git rev-parse -q --verify refs/remotes/origin/main >/dev/null && echo yes || echo no)"
        - name: compare with the default branch
          shell: bash
          run: git log --oneline -1 "origin/${{ github.event.repository.default_branch }}"
  ```
- Steps: a clone of the repository on branch `fx/u-min-iso-d0` (it has `origin/main`, but no local `main`);
  `lci run --json --isolate`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47671752731): `origin_main=yes`; the compare step
  passes. `fetch-depth: 0` fetches `+refs/heads/*:refs/remotes/origin/*` from GitHub, so every remote branch is there.
- Actual (lci): `origin_main=no`; the compare step fails with exit 128, step log (`lci logs d0.yml/full --leg 1`):
  `fatal: ambiguous argument 'origin/main': unknown revision or path not in the working tree.` Also in `u-git-iso`
  (`d0.origin_main`). The shared mode has `origin/main` (the clone's own refs).
- Condition: the local clone has no local branch `main` (a clone made with `--branch`, or a developer who deleted
  `main` and works on feature branches). From `fresh.go:182`, a clone with a local `main` gets `origin/main` = the local
  tip, which can differ from the remote tip. Other remote branches (`origin/release/*`, ...) are missing in every case.
- Impact: `git diff origin/main...HEAD`, `nx affected --base=origin/main`, changed-file and changelog tools fail in
  isolated legs (the default of `lci push`, ADR 0109) in that state.
- Design check: ADR 0082 says "`0` fetches all branches and tags ... as actions/checkout does". The result is not all
  branches of the remote, so this is a gap against the stated decision, not a design choice.
- Likely cause: `internal/shims/fresh.go:182`: the depth-0 fetch reads `+refs/heads/*:refs/remotes/origin/*` from the local
  source repository, whose remote branches are under `refs/remotes/origin/*`, not `refs/heads/*`. Fetching the source's
  `refs/remotes/origin/*` too (local branches win) would give the GitHub set.
- Duplicates: none (`isolate fetch-depth origin/main`, `isolate remote branches`).

## 6. `--isolate`: `fetch-tags: true` with a shallow fetch gets every tag for actions/checkout@v4/v5 (v6 rule applied to older majors)

- OS: both. `--isolate`.
- Minimal fixtures: `u-min-iso-ftags` (`@v4`) and `u-min-iso-ftags5` (`@v5` and `@v6` jobs). Plan `git`: annotated tag
  `<name>-v1.2.0` on the root, lightweight `<name>-light` on `HEAD~1`; `"lci_args": ["--isolate"]`.
- Workflow:
  ```yaml
  jobs:
    tags:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/checkout@v4   # same result with @v5
          with:
            fetch-tags: true
        - shell: bash
          run: echo "DIFF::own_tags=$(git tag -l "${GITHUB_REF_NAME#fx/}-*" | sort | tr '
' ',')"
        - name: no release tag may exist before HEAD is tagged
          shell: bash
          run: test -z "$(git tag -l "${GITHUB_REF_NAME#fx/}-v*")"
  ```
- Steps: a repository with tags on older commits; `lci run --json --isolate`.
- Expected (GitHub): `@v4` (https://github.com/sankalphs/lci-difftest/actions/runs/47671771913) and `@v5`
  (https://github.com/sankalphs/lci-difftest/actions/runs/47672571159, job `tags-v5`): `own_tags=` (empty), the test step
  passes. These majors only leave out `--no-tags` for `fetch-tags: true` (git auto-follows tags on the fetched commit).
  `@v6` (same run, job `tags-v6`): both tags, the test step fails. lci matches GitHub for `@v6`.
- Actual (lci), `@v4` and `@v5`: `own_tags=<name>-light,<name>-v1.2.0,`; the test step fails (exit 1). From the source
  (refspec `+refs/tags/*:refs/tags/*`), all other tags of the local clone come too; only the fixture's own tags were
  measured. In `u-git-iso` job `fetchtags` (`@v4`), `git describe` says "No tags can describe ..." where GitHub says
  "No names found".
- Design check: ADR 0082 says "`fetch-tags: true` adds the tags ... as actions/checkout does". That is the `@v6` rule;
  the shim applies it to every major. Same class as #50 (newer-major rules on older majors).
- Likely cause: `internal/shims/fresh.go:192-194` appends `+refs/tags/*:refs/tags/*` when `fetch-tags` is true for any
  major; for `@v4`/`@v5` it should only drop `--no-tags` (keep the depth).
- Duplicates: none (`fetch-tags`). Related: #50 (version rules). Different: Sathvikar01#193 (shallow checkout by tag),
  #735 (tag/branch name collision).

---

## Ruled out (not reported)

- Shared mode (`u-git`): `fetch-depth` 1/2 counts, `is-shallow-repository`, tags present with depth 1, `git describe`
  results, `fetch-tags` no-op, `origin/main` present with depth 1: ADR 0040 ("checkout fetches nothing"; notes for
  fetch-depth/fetch-tags). setuptools-scm version and Go `-ldflags "-X main.version=$(git describe)"` match with
  `fetch-depth: 0`; with depth 1 the Go release test fails on both sides (GitHub bare SHA, lci `-light-1-g...`).
- Shared mode: no `origin/fx/<branch>` and no upstream: the harness runs the branch unpushed (BRIEF, ADR 0077).
- Shared mode submodules (`u-sub`): `unsupported:checkout-submodules` gap, empty `vendor/lib`: ADR 0040.
  `--isolate` (`u-sub-iso`, `submodules: true` and `recursive`, relative URL `../lci-difftest.git`, nested submodule,
  `fetch-depth: 0`): MATCH on both OSes (status, URL, shallow, detached HEAD, files, tests).
- `git config user.name/email` set on the Windows host (host global config; WSL unset as on GitHub): environment.
- `repository.html_url`, `url`, `clone_url`, `master_branch` missing without `--hosted` (synthetic payload, ADR 0032/0085;
  `sender`, `private`, `fork`, `username` ruled out in e.md).
- `pusher`: the keys (`email`, `name`) match. The values were not compared (not printed): lci uses the HEAD committer
  name and email (`internal/runner/event.go:180`), GitHub the pushing account. Ruled out under ADR 0085: the account is known only with
  `--hosted` and a GITHUB_TOKEN.
- `--isolate` twin `u-git-iso`: setuptools-scm version (`fetch-depth: 0`, `1.2.1.dev2+g...`, clean tree), the Go
  `-ldflags "-X main.version=$(git describe ...)"` build and test, `fetch-depth` 1/2 counts, shallow flags, `git describe`
  and `git status` all match GitHub on both OSes. Only findings 5 and 6 and the host git config differ.
- Overlap with other children: no finding in `findings/[a-t].md` mentions `fetch-tags`, `origin/main`, `distinct` or the
  committer date.
- `head_commit`/`commits[].message`: multi-line, unicode, leading blank line, trailing spaces, CRLF inside, trailing
  newlines trimmed: matches (both keep inner `\r\n`, both trim the end). No `added`/`removed`/`modified` keys on GitHub
  either (Actions payload omits them), so lci matches.
- `u-pl-new` windows `wip-guard` exit code GitHub 1 (pwsh) for `process.exit(3)`: lci leg passed (finding 2), no compare.

## Fixtures run

| fixture | mode | windows | linux | notes |
|---|---|---|---|---|
| u-pl-new | default | 50 diffs | 50 diffs | findings 1, 2 (run 47671111048) |
| u-pl-ff | default | 8 diffs | 8 diffs | findings 1, 3; repo.* design (run 47671137568) |
| u-pl-force | default | 34 diffs | 34 diffs | findings 1, 4 (run 47671168629) |
| u-git | default | 45 diffs | 38 diffs | ADR 0040 + harness (unpushed) + host git config |
| u-git-iso | --isolate | 11 diffs | 3 diffs | findings 5, 6; host git config |
| u-sub | default | 18 diffs | 18 diffs | ADR 0040 (`unsupported:checkout-submodules`) |
| u-sub-iso | --isolate | MATCH | MATCH | |
| u-min-new | default | 7 diffs | 7 diffs | finding 2 |
| u-min-ff | default | 2 diffs | 2 diffs | findings 1, 3 |
| u-min-force | default | 3 diffs | 3 diffs | findings 1, 4 |
| u-min-ts | default | 2 diffs | 2 diffs | finding 1 |
| u-min-iso-d0 | --isolate | 4 diffs | 4 diffs | finding 5 |
| u-min-iso-ftags | --isolate | 4 diffs | 4 diffs | finding 6 (@v4) |
| u-min-iso-ftags5 | --isolate | 4 diffs | 4 diffs | finding 6 (@v5 differs, @v6 MATCH) |

Wave 1 (`out/u-wave1-mixed/`) and the first `u-sub` runs (`out/u-wave2-badsub/`) are void: the fixtures shared commit
SHAs (GitHub runs mixed), and `git add -A` dropped the gitlinks. The helper now writes a per-fixture file and adds the
gitlinks after `add -A`.
