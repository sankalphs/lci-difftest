# QQ findings: push event payload of different push shapes (lci vs GitHub Actions)

lci: Windows and WSL `lci 0.0.0-dev+138b83f2` (main 138b83f2). The payload code (`internal/runner/event.go`,
`internal/git/git.go`, `internal/cli/replay.go`, `internal/planner/replay.go`) has no change from 138b83f2 to
main e363bbc7, so every finding below is also on e363bbc7 (source read). Regression checks used a 5b2d0a9 build
(Windows, scratch, deleted after).

Method:
- Driver: `python findings/qq_tool.py run|gh|cmp <shape>...` (WSL part: `findings/qq_wsl.py`; workflow:
  `fixtures/qq-payload/.github/workflows/qq-payload.yml`). It builds one scratch repo (origin =
  sankalphs/lci-difftest), makes the git state of each shape, runs `lci run --json --parallel 1 --no-cache
  [--tag <t>]` on Windows and in WSL BEFORE the push, then pushes (`fx/qq-*` branches, `qq-*` tags) and reads the
  `DIFF::` markers of the GitHub run. Each shape's docstring in `qq_tool.py` gives its git steps. Compare output
  of all shapes: `findings/out_qq_1.log`.
- What lci needs for `before`: only `refs/remotes/origin/<branch>` (no upstream config, no reflog). A tag run
  (`--tag`) reads the remote tag with `git ls-remote`. The lci runs had no upstream config; the WSL repo is a copy
  with the same local branches, `refs/remotes/origin/*` and tags.
- The workflow (matrix ubuntu-latest + windows-latest, `on: push: branches: ['fx/qq-**'], tags: ['qq-*']`) prints
  the expression values (`github.event.before/after/created/deleted/forced/ref/base_ref`, `head_commit.*`,
  `join(commits.*.id)`, `toJSON(commits.*.message/added/removed/modified)`, `github.sha/ref/ref_name/ref_type`)
  and, from `GITHUB_EVENT_PATH`, the keys and values of `head_commit` and of each `commits[i]` (`compare`/`url`
  without `https://github.com/sankalphs/lci-difftest/`). Only dummy identities (`*@example.invalid`).
- Windows and WSL lci gave the same values in every shape; GitHub's ubuntu and windows legs too.

## 1. (main only) Push whose payload has no commits (new branch at a known commit, force push back to an ancestor): `head_commit.distinct` is false; GitHub gives true

- OS: both. lci 138b83f2 (main e363bbc7 has the same code). 5b2d0a9 gives `true` (matches GitHub; checked on
  Windows in the `fx/qq-one`-at-`fx/qq-base` state).
- GitHub runs (`commits` `[]`, `head_commit.distinct: true`):
  - new branch `fx/qq-one` at the head of `fx/qq-base` (no new commit): https://github.com/sankalphs/lci-difftest/actions/runs/49451284037
  - new branch `fx/qq-kmid` at a commit inside `fx/qq-three`: https://github.com/sankalphs/lci-difftest/actions/runs/49451708183
  - new branch `fx/qq-k2` at the head of `fx/qq-alias` and `fx/qq-base`: https://github.com/sankalphs/lci-difftest/actions/runs/49451964998
  - force push of `fx/qq-rewind` from R2 back to its parent R1: https://github.com/sankalphs/lci-difftest/actions/runs/49451608254
- Actual (lci, Windows and WSL, all four): `github.event.head_commit.distinct` = `false`; `commits` `[]`,
  `before`, `created`, `forced` match.
- When `commits` lists the head, GitHub's `head_commit.distinct` equals that entry, as lci gives: fast-forward of
  `fx/qq-ff` from its root to the head of `fx/qq-one` (a commit the remote has) gives `false` on both
  (https://github.com/sankalphs/lci-difftest/actions/runs/49452913179).
- Minimal workflow:
  ```yaml
  on:
    push:
      branches: ['fx/qq-**']
  jobs:
    show:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::head_distinct=${{ github.event.head_commit.distinct }}"
  ```
- Repro (plain git, origin = the GitHub repo, no upstream config):
  ```sh
  git checkout --no-track -b fx/qq-rewind origin/fx/qq-base
  echo r1 > r1.txt && git add -A && git commit -m R1
  echo r2 > r2.txt && git add -A && git commit -m R2
  git push origin fx/qq-rewind          # refs/remotes/origin/fx/qq-rewind = R2
  git reset --hard HEAD~1               # back to R1
  lci run --json --parallel 1 --no-cache   # head_distinct=false
  git push --force origin fx/qq-rewind     # GitHub: head_distinct=true
  ```
  New-branch form: `git checkout --no-track -b fx/qq-one origin/fx/qq-base` (no new commit), `lci run --json
  --parallel 1 --no-cache`, then `git push origin fx/qq-one`.
- Minimal fixture: `qq-payload` (branches `fx/qq-rewind`, `fx/qq-one`).
- Likely cause: `internal/git/git.go:633` sets `HeadDistinct: len(news) > 0` (`git log HEAD --not --remotes`
  is empty when the head is on a remote branch), and `internal/runner/event.go:207-209` copies it into
  `head_commit.distinct`. Added by b966131e (#119 fix). ADR 0104 (line 24) says "A new branch with no new commit
  has no commits, and `head_commit.distinct` is false", but none of the runs it cites has that shape. A fix that
  keeps HeadDistinct for a push with commits and gives true when `commits` is empty matches every shape here.
- Severity: low (a step gated on `head_commit.distinct` is skipped locally and runs on GitHub).
- Duplicates: none (`distinct` in sankalphs/lci and Sathvikar01/lci). #119 (closed) is about `commits[].distinct`,
  which matches.

## 2. Branch push whose new head is another remote branch's head: `base_ref` is null (GitHub `refs/heads/<that branch>`); a new branch with no new commit: `compare` is the commit URL

- OS: both. lci 138b83f2; 5b2d0a9 gives the same values (not a regression).
- GitHub (`base_ref` = the branch whose head is the pushed SHA, the first by name when several; `compare` of a new
  branch with no new commit = `compare/<branch name>`):
  - new branch `fx/qq-one` at the head of `fx/qq-base`: `base_ref` = `refs/heads/fx/qq-base`, `compare` =
    `.../compare/fx/qq-one`: https://github.com/sankalphs/lci-difftest/actions/runs/49451284037
  - new branch `fx/qq-k2` at the head of `fx/qq-alias` and `fx/qq-base`: `base_ref` = `refs/heads/fx/qq-alias`,
    `compare` = `.../compare/fx/qq-k2`: https://github.com/sankalphs/lci-difftest/actions/runs/49451964998
  - new branch `fx/qq-kmid` at a commit inside `fx/qq-three` (no branch has it as head): `base_ref` null,
    `compare` = `.../compare/fx/qq-kmid`: https://github.com/sankalphs/lci-difftest/actions/runs/49451708183
  - fast-forward of existing `fx/qq-ff` to the head of `fx/qq-one`: `base_ref` = `refs/heads/fx/qq-one`
    (`compare` = `.../compare/<before12>...<after12>`, as lci): https://github.com/sankalphs/lci-difftest/actions/runs/49452913179
- Actual (lci, all four): `base_ref` null; `compare` of the three new branches = `.../commit/<sha12>`.
- A new branch with new commits matches (`base_ref` null, `compare/<first12>^...<head12>`:
  https://github.com/sankalphs/lci-difftest/actions/runs/49451630801).
- Minimal workflow:
  ```yaml
  on:
    push:
      branches: ['fx/qq-**']
  jobs:
    show:
      runs-on: ubuntu-latest
      steps:
        - run: |
            echo "DIFF::base_ref=${{ github.event.base_ref }}"
            echo "DIFF::compare=${{ github.event.compare }}"
  ```
- Repro (plain git, no upstream config):
  ```sh
  git fetch origin
  git checkout --no-track -b fx/qq-one origin/fx/qq-base   # no refs/remotes/origin/fx/qq-one
  lci run --json --parallel 1 --no-cache   # base_ref empty, compare .../commit/<sha12>
  git push origin fx/qq-one                # GitHub: refs/heads/fx/qq-base, .../compare/fx/qq-one
  ```
  Fast-forward form: push `fx/qq-ff` at an older commit, `git reset --hard origin/fx/qq-one`, run lci, then
  `git push origin fx/qq-ff`.
- Minimal fixture: `qq-payload` (branches `fx/qq-one`, `fx/qq-k2`, `fx/qq-kmid`, `fx/qq-ff`).
- Likely cause: `internal/runner/event.go:211-222`: `base_ref` is set only for a tag push, and a created branch
  always gets the commit URL (or `<first>^...<head>`). The tag path already has GitHub's rule (#271,
  `internal/cli/replay.go:327` `remoteBranchOf`: head of a branch gives `base_ref`; on a branch gives
  `compare/<name>`); GitHub applies it to a branch push too (`base_ref` for any branch push, `compare/<name>`
  for a created branch with no new commit).
- Severity: low (`base_ref` on a branch push: "branch created from main" or "promote main to release" checks;
  `compare` links).
- Duplicates: none open. #271 (closed) fixed the rule for tag pushes only; #170 (closed) is the path-filter side of
  a new branch at a known commit.

## 3. (main only) Annotated tag at the head of a branch: `base_ref` is `refs/heads/<branch>`; GitHub gives null (GitHub sets it only for a lightweight tag)

- OS: both. lci 138b83f2. 5b2d0a9 gives null (matches GitHub; checked on Windows).
- GitHub runs, same commit (head of `fx/qq-one`):
  - annotated `qq-ann`: `base_ref` null, `compare` = `.../compare/qq-ann`, `commits` `[]`:
    https://github.com/sankalphs/lci-difftest/actions/runs/49451889798
  - lightweight `qq-light` (control): `base_ref` = `refs/heads/fx/qq-one`:
    https://github.com/sankalphs/lci-difftest/actions/runs/49452256018
- Actual (lci, `--tag qq-ann`): `base_ref` = `refs/heads/fx/qq-one`. The other fields match (`after` = tag object,
  `github.sha` = commit, `compare/qq-ann`, `commits` `[]`, `created: true`, `head_commit`).
- Minimal workflow:
  ```yaml
  on:
    push:
      tags: ['qq-*']
  jobs:
    show:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::base_ref=${{ github.event.base_ref }}"
  ```
- Repro (plain git):
  ```sh
  git fetch origin
  git checkout --detach origin/fx/qq-one
  git -c user.name='QQ Pusher' -c user.email=qq@example.invalid tag -a qq-ann -m 'qq annotated qq-ann'
  lci run --json --parallel 1 --no-cache --tag qq-ann   # base_ref=refs/heads/fx/qq-one
  git push origin refs/tags/qq-ann                      # GitHub: base_ref empty (null)
  ```
- Minimal fixture: `qq-payload` (tags `qq-ann`, `qq-light`).
- Effect: the release gate `if: startsWith(github.event.base_ref, 'refs/heads/')` (or `== 'refs/heads/main'`)
  runs locally for an annotated release tag and is skipped on GitHub: lci tests and passes a job that GitHub
  never runs, and a job with the opposite gate is skipped locally.
- Likely cause: `internal/cli/replay.go:284` calls `remoteBranchOf(..., commit)` with the peeled commit; GitHub
  compares the pushed ref value (`after`, the tag object of an annotated tag) with the branch heads, so only a
  lightweight tag can equal a head. Added by the #271 fix (ADR 0110 line 16: "the head of branch `<b>` gives
  `base_ref`"; #271 measured lightweight tags only).
- Severity: medium (a common release gate differs).
- Duplicates: none. Area of #271 (closed); this is a regression from its fix.

## Fixtures

All shapes use `fixtures/qq-payload` (workflow only; published by `findings/qq_tool.py`, not by `difftest.py`).
Windows and WSL gave the same markers in every shape.

| shape | git state at the lci run | GitHub run | windows | linux |
|---|---|---|---|---|
| root | new branch `fx/qq-base`, one root commit | 49451267812 | MATCH | MATCH |
| known | new branch `fx/qq-one` at head of `fx/qq-base` | 49451284037 | base_ref, compare, head distinct | same |
| one | 1 commit on `fx/qq-one`: add/remove/modify/rename, author != committer, author date 1999 -11:00, committer date 2040 +05:45, multi-line message | 49451302119 | MATCH | MATCH |
| three | 3 commits at once: non-ASCII + emoji message (+14:00), empty message (-12:00, middle commit), trailing blanks (-0000) | 49451550987 | MATCH | MATCH |
| force | force push of 2 new commits over an unrelated old tip (a file removed) | 49451581499 | MATCH | MATCH |
| rewind | force push back to the parent of the remote tip | 49451608254 | head distinct | same |
| new | new branch, 2 new commits, author date 2099, committer date 1985 | 49451630801 | MATCH | MATCH |
| merge | fast-forward: M1 (2020) + `merge --no-ff` of pushed side branch S1 (2030) | 49451659611 | MATCH | MATCH |
| msg | verbatim message (leading blank lines, CRLF, `#` line), latin-1 message with `encoding ISO-8859-1` | 49451689128 | MATCH | MATCH |
| kmid | new branch at a commit inside `fx/qq-three` | 49451708183 | compare, head distinct | same |
| tagnew | lightweight `qq-only` on 1 commit no branch has | 49451862123 | MATCH | MATCH |
| tagann | annotated `qq-ann` at head of `fx/qq-one` | 49451889798 | base_ref | same |
| tagmid | lightweight `qq-mid` inside `fx/qq-three`, at the head of `fx/qq-kmid` | 49451913814 | MATCH | MATCH |
| tagtwo | lightweight `qq-two` at head of `fx/qq-alias` and `fx/qq-base` | 49451946540 | MATCH | MATCH |
| ktwo | new branch at head of `fx/qq-alias` and `fx/qq-base` | 49451964998 | base_ref, compare, head distinct | same |
| tagchain | annotated `qq-chain` on 3 commits no branch has | 49451992807 | commits, compare (#271 comment) | same |
| ontag | new branch = commit only the remote tag `qq-only` has + 1 commit | 49452012146 | MATCH | MATCH |
| taglight | lightweight `qq-light` at head of `fx/qq-one` | 49452256018 | MATCH | MATCH |
| chainl | lightweight `qq-chl` on 2 commits no branch has | 49452282379 | commits, compare (#271 comment) | same |
| ff | fast-forward of `fx/qq-ff` to the head of `fx/qq-one` | 49452913179 | base_ref | same |
| tagb0 | lightweight `qq-b0` at head of `fx/qq-alias`, `fx/qq-base`, `fx/qq-k2` (k2 newest) | 49452934683 | MATCH | MATCH |
| emptyhead | 1 commit with an empty message (`head_commit.message` "") on `fx/qq-msg` | 49452954624 | MATCH | MATCH |

## Comment candidates

- **#271** (checked on main 138b83f2): a tag on SEVERAL commits that no branch has still differs. GitHub lists every
  such commit (oldest first) in `github.event.commits` and gives `compare` = `<server>/<repo>/compare/<first12>^...<head12>`;
  lci (`lci run --json --parallel 1 --no-cache --tag <t>`, Windows and Linux) lists only the tagged commit and gives
  `.../commit/<head12>`. Lightweight `qq-chl` on 2 new commits (`git checkout --detach origin/fx/qq-base`, 2
  commits, `git tag qq-chl`, run lci, `git push origin refs/tags/qq-chl`):
  https://github.com/sankalphs/lci-difftest/actions/runs/49452282379 (GitHub `commits` = W1, W2); annotated
  `qq-chain` on 3 new commits: https://github.com/sankalphs/lci-difftest/actions/runs/49451992807 (GitHub 3
  commits). A tag on one new commit matches (https://github.com/sankalphs/lci-difftest/actions/runs/49451862123).
  `head_commit`, `base_ref` (null), `before`, `created` match. Cause: `internal/runner/event.go:235`
  (`_, commits, _ = headCommit(g)`) and `:244` (commit URL) in the tag path; the branch path already lists
  `git log HEAD --not --remotes` and uses `<first>^...<head>` (#119, `event.go:217-218`). 5b2d0a9 gives the
  same (not a regression). Effect: a tag-triggered changelog or "refuse WIP commits" check over
  `github.event.commits` sees only the last commit locally.

## Notes

- The #271 comment candidate (tag on several new commits) could also be a new issue: #271 measured only a tag on
  one new commit ("GitHub: [head]"). The annotated-tag `base_ref` finding is in #271's area too, but it is a
  regression from the #271 fix, so it is a finding.
- GitHub Actions' push payload has no `added`/`removed`/`modified` in `head_commit` or `commits[]` (keys are
  `author, committer, distinct, id, message, timestamp, tree_id, url`); lci has the same keys (plus the known
  `username: ""` of #698, which this round did not print).
- A commit with the `encoding ISO-8859-1` header: GitHub re-encodes the message to UTF-8 (`café naïve`), as lci
  does (git log re-encodes it).
- Every timestamp kept the committer offset, also +14:00, -12:00, +05:45; `-0000` gives `Z` on both sides.
- `before` for a branch update comes only from `refs/remotes/origin/<branch>` (see Method). A clone where that ref
  is missing (`--single-branch`, `--depth`) is #785 (open), not retested.
- Not run: a tag inside a branch where no branch has the commit as head (in this round `qq-mid` was at the head
  of `fx/qq-kmid`); #271 measured that case.

## Checked and matching

- Branch update with one commit: `before`, `after`, `created`/`deleted`/`forced` false,
  `compare/<before12>...<after12>`, `head_commit` (id, tree_id, message, timestamp, author/committer name and
  email, url), `commits`.
- Author != committer, author date in the past (1999) or future (2099), committer date after 2038, odd offsets.
- 3 commits at once (order, messages: multi-line, non-ASCII/emoji, empty as a middle commit, trailing blanks
  trimmed); an empty message as `head_commit.message` ("").
- Force push over an unrelated tip (`forced: true`, commits = the new ones only); rewind force push (`commits`
  `[]`, `forced: true`).
- New branch with 2 new commits (`compare/<first12>^...<head12>`); root commit new branch (commit URL).
- Fast-forward to a commit the remote has: `commits` = that commit with `distinct: false`, `head_commit.distinct`
  false.
- Merge commit with skewed committer dates (side 2030, M1 2020): same `commits` order and `distinct` (side false).
- Verbatim messages: leading blank lines and CRLF kept, `#` line kept, trailing blanks trimmed.
- Tags: lightweight on one new commit (`commits` = `[head]`, commit URL); lightweight at a branch head
  (`base_ref`, `compare/<tag>`, `commits` `[]`); at the head of two or three branches (`base_ref` = first by
  name, also when another branch is newer, as lci); annotated `after` = tag object, `github.sha` = commit,
  `ref_type` tag, `ref_name`.
- New branch built on a commit that only a remote tag has: GitHub lists that commit too (as lci).
- `github.sha`, `github.ref`, `github.ref_name`, `github.ref_type` in every shape.

## Ruled out

- `commits[*].added/removed/modified`: GitHub Actions' payload has none of them (not an lci gap).
- Known and not retested: #118, #119, #434, #470, #625, #627, #697, #698, #421, #169, #785, #544.
