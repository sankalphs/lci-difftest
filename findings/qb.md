# QB: which workflows a real `git push` starts vs `lci plan` (lci main 138b83f2)

lci builds: Windows `lci` and WSL `~/.local/bin/lci` = main 138b83f2. Method: real pushes from scratch clones to
`fx/qb-*` branches and `fxtag-qb-*` tags of sankalphs/lci-difftest; `lci plan --json` in the pushing clone right before
each `git push` (the same refs as the push); GitHub runs listed with
`gh api "repos/sankalphs/lci-difftest/actions/runs?head_sha=<sha>"` (and `head_branch` for tags). Base branch
`fx/qb-base` (fixture `qb-base`: `ctl` with no filter and 10 filtered workflows, one ubuntu job each; `ctl` prints
`before`, `created`, `forced`, `commits.*.id`, `commits.*.distinct`, `base_ref`). WSL plans: the same pre-push states
rebuilt with `git update-ref` in fresh WSL clones (driver `findings/qb_wsl.sh`; all plans and GitHub run lists in
`findings/out_qb_1.log`; helper `findings/qb_tool.py`).
lci has no flag for the push range (`lci help --json`: no `--base`/`--since`; `--event-file` refuses a push payload);
the range comes from the local remote-tracking refs (ADR 0023, 0077; `internal/git/git.go` `Refs`, `PushBase`,
`PushRange`).

Workflows of `qb-base` (all `on: push`, job `runs-on: ubuntu-latest`, one `echo` step):

| file | filter |
|---|---|
| ctl | none |
| p_a / p_b / p_src | `paths: ['a/**']` / `['b/**']` / `['src/**']` |
| p_neg | `paths: ['src/**', '!src/docs/**']` |
| pi_a | `paths-ignore: ['a/**']` |
| pb_rel | `branches: ['fx/qb-rel/**']` + `paths: ['src/**']` |
| t_any / t_ign | `tags: ['fxtag-qb-*']` / `tags-ignore: ['fxtag-qb-x*']` |
| tp | `tags: ['fxtag-qb-*']` + `paths: ['nothere/**']` |
| bt | `branches: ['fx/qb-**']` + `tags: ['fxtag-qb-*']` |

The minimal workflows of the findings below (the other files of `qb-base` do not change the result):

```yaml
# .github/workflows/ctl.yml
name: ctl
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        run: |
          echo "DIFF::wf=ctl ref=${{ github.ref }}"
          echo "DIFF::before=${{ github.event.before }}"
          echo "DIFF::created=${{ github.event.created }} forced=${{ github.event.forced }}"
          echo "DIFF::commits=${{ join(github.event.commits.*.id, ',') }}"
---
# .github/workflows/p_a.yml (p_b.yml: b/**; p_zz.yml: zz/**)
name: p_a
on:
  push:
    paths: ['a/**']
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        run: echo "DIFF::wf=p_a ref=${{ github.ref }}"
```

## 1. New branch built on commits that only a second git remote has: lci counts them as pushed and skips their path workflows; GitHub runs them (false green)

- OS: both (Windows plan before the push; WSL plan of the same state). Not a regression: 5b2d0a9 plans the same
  (`diff_base` `59058fc~1`).
- Minimal fixture: `qb-base` (workflows `ctl.yml`, `p_a.yml`, `p_b.yml` above; branch `fx/qb-base`, commit `8e28ddc`).
- GitHub runs: new branch `fx/qb-fork1`, head `59058fc19122754da43e099679223f95e28caa51`. Commits `99fecf9` (adds
  `a/x1.txt`) and `8d497fa` (adds `b/y1.txt`) are on a second remote `alice` (a local bare repository, branch `feat`),
  not on GitHub; `59058fc` changes only `README.md`. GitHub ran `ctl`
  https://github.com/sankalphs/lci-difftest/actions/runs/49325710709, `p_a`
  https://github.com/sankalphs/lci-difftest/actions/runs/49325710766, `p_b`
  https://github.com/sankalphs/lci-difftest/actions/runs/49325710719, `pi_a` and `bt`. `ctl` printed
  `commits=99fecf9...,8d497fa...,59058fc...`, `distinct=true,true,true`.

Reproduce:
```sh
git clone -b fx/qb-base https://github.com/sankalphs/lci-difftest && cd lci-difftest
git init --bare ../alice.git && git remote add alice ../alice.git
git checkout -b feat
mkdir a b && echo x1 > a/x1.txt && git add -A && git commit -m "add a/x1.txt"
echo y1 > b/y1.txt && git add -A && git commit -m "add b/y1.txt"
git push alice feat                       # the two commits are now on alice/feat, not on GitHub
git checkout -b fx/qb-fork2 && echo x >> README.md && git commit -am "readme only"
lci plan --json                           # p_a, p_b: skip:filter; diff_base = the b/y1.txt commit
git push -u origin fx/qb-fork2            # GitHub: ctl, bt, pi_a, p_a, p_b
```

- Expected (GitHub): for a new branch GitHub counts every commit that its own branches do not have as new and diffs
  from the commit they build on (`8e28ddc`): `p_a` and `p_b` run; the payload `commits` lists the three new commits.
- Actual (lci): `lci plan --json`: `diff_base` `8d497fa`, `changed_files` 1 (`README.md`); `p_a` and `p_b` are
  `skip:filter` (`paths: no changed file matches [a/**]`). `lci run --json --no-cache --parallel 1 --workflow ctl.yml`
  prints `commits=59058fc...` (one commit). Same plan on WSL.
- Likely cause: `internal/git/git.go:546` (`PushBase`: `git rev-list --boundary --parents HEAD --not --remotes`) and
  `internal/git/git.go:622` (`PushRange`: `git log HEAD --not --remotes`) read the remote-tracking refs of every
  remote as "the commits GitHub has". Only the push remote's refs (`--remotes=<remote>/*`, the remote of ADR 0077's
  `origin/<branch>`) say what GitHub has. ADR 0077 says "the remote commits that the new commits build on" and does
  not name other remotes.
- Severity: medium. Building on a colleague's fork branch (`git remote add <them> ...`) and pushing the result to
  the own repository is common; lci skips path-filtered workflows that GitHub runs, so `lci push` can post green for a
  commit whose GitHub workflows fail.
- Duplicate check: none on sankalphs/lci or Sathvikar01/lci (searched `remote`, `upstream`, `fork`, `new branch`,
  `diff base`). Related closed issues: #170 (new branch at a commit that another remote branch has; its fix added this
  rule), #172 (two lines of new commits), #544 (upstream of another name).

## 2. (low) New branch built on a branch that was deleted on GitHub: the stale local `origin/<old>` ref makes lci skip the old commits' path workflows; GitHub runs them

- OS: both. Not a regression: 5b2d0a9 plans the same (`diff_base` `23919e1~1`).
- Minimal fixture: `qb-base` (workflows `ctl.yml`, `p_b.yml` above).
- GitHub runs: `fx/qb-del1` pushed at `edcf3ea57773283964216281669d6695455544ac` (adds `b/del1.txt`; runs `ctl`,
  `bt`, `p_b`, `pi_a`), then deleted on GitHub only (`gh api -X DELETE
  repos/sankalphs/lci-difftest/git/refs/heads/fx/qb-del1`, as the "Delete branch" button after a squash merge); the
  clone keeps `origin/fx/qb-del1` (`git fetch` without `--prune`). New branch `fx/qb-del2` = `edcf3ea` +
  `23919e12b1cbba5e4b97d372bdece5566b0acc32` (README only). GitHub ran `ctl`
  https://github.com/sankalphs/lci-difftest/actions/runs/49326108412, `p_b`
  https://github.com/sankalphs/lci-difftest/actions/runs/49326108331, `pi_a`, `bt`; `ctl` printed
  `commits=edcf3ea...,23919e1...`, `created=true`.

Reproduce:
```sh
git clone -b fx/qb-base https://github.com/sankalphs/lci-difftest && cd lci-difftest
git checkout -b fx/qb-del3 && mkdir b && echo 1 > b/d.txt && git add -A && git commit -m "add b/d.txt"
git push -u origin fx/qb-del3
gh api -X DELETE repos/sankalphs/lci-difftest/git/refs/heads/fx/qb-del3   # origin/fx/qb-del3 stays in the clone
git checkout -b fx/qb-del4 && echo x >> README.md && git commit -am "readme only"
lci plan --json                           # p_b: skip:filter; diff_base = the b/d.txt commit
git push -u origin fx/qb-del4             # GitHub: ctl, bt, pi_a, p_b
```

- Expected (GitHub): the commit of the deleted branch is new for `fx/qb-del2` (no GitHub branch has it): `p_b` runs.
- Actual (lci): `diff_base` `edcf3ea`, `changed_files` 1; `p_b` is `skip:filter`; `ctl` locally prints
  `commits=23919e1...` (one commit). Same on WSL. After `git fetch --prune` lci matches GitHub (`diff_base` `8e28ddc`,
  `p_b` runs).
- Likely cause: the same `--not --remotes` reads (`internal/git/git.go:546`, `:622`) trust a remote-tracking ref that
  the server no longer has. lci reads the server's refs only for `--tag` (`git ls-remote`, ADR 0110). A fix could
  read `git ls-remote --heads <remote>` for a new branch, or warn when the base comes from a ref that the server does
  not list.
- Severity: low (needs a stale ref; `git fetch --prune` or `fetch.prune=true` avoids it). It is a best-effort case
  of ADR 0023 ("all reads best effort"), but the result is a `no-match`, not an `unknown`, so lci skips the workflow
  with no note.
- Duplicate check: none (searched `stale`, `prune`, `deleted branch`, `remote-tracking`). Related: #170 (closed),
  #187 (closed; leg cache key after `origin/<branch>` moves or is deleted).

## 3. Clone with `--single-branch` or `--depth`: `git push -u` makes no remote-tracking ref, so each later push is planned as a new branch (extra path workflows, `created: true`)

- OS: both. Not a regression: 5b2d0a9 plans the same (`diff_base` `76df4c6~1`).
- Minimal fixture: `qb-base` (workflows `ctl.yml`, `p_a.yml` above).
- GitHub runs: branch `fx/qb-sb2`, pushed from a clone made with
  `git clone --single-branch -b fx/qb-base https://github.com/sankalphs/lci-difftest`.
  Push 1 (`git push -u origin fx/qb-sb2`, new branch, head `76df4c602cbb6e7b0558e1f7e5f8826fac663200`, adds
  `a/sb2.txt`): GitHub ran `ctl`, `bt`, `p_a` (https://github.com/sankalphs/lci-difftest/actions/runs/49325838318);
  lci planned the same. Push 2 (`git push origin fx/qb-sb2`, head `0db53d8c04d9a6d2afa5f0e967c33b4f38dc4adc`, changes
  only `README.md`): GitHub ran `ctl` https://github.com/sankalphs/lci-difftest/actions/runs/49325880585, `bt`, `pi_a`;
  no `p_a` (queried twice). `ctl` printed `before=76df4c6...`, `created=false forced=false`, `commits=0db53d8...`.

Reproduce:
```sh
git clone --single-branch -b fx/qb-base https://github.com/sankalphs/lci-difftest && cd lci-difftest
git checkout -b fx/qb-sb3 && mkdir -p a && echo 1 > a/n.txt && git add -A && git commit -m "add a/n.txt"
git push -u origin fx/qb-sb3              # git sets branch.fx/qb-sb3.merge, but writes no refs/remotes/origin/fx/qb-sb3
git rev-parse @{u}                        # fatal: upstream branch 'refs/heads/fx/qb-sb3' not stored as a remote-tracking branch
echo x >> README.md && git commit -am "readme only"
lci plan --json                           # upstream "", diff_base = the fx/qb-base commit, p_a: run
git push                                  # GitHub: ctl, bt, pi_a; no p_a
```

- Expected (GitHub): push 2 diffs from the old tip `76df4c6` (`README.md` only): `p_a` does not run; payload
  `before` = old tip, `created: false`, `commits` = the one new commit.
- Actual (lci): `lci plan --json` before push 2: `upstream` "", `diff_base` `8e28ddc` (the fork point),
  `changed_files` 2; `p_a` runs (`paths: a/sb2.txt matches`). `lci run --json --no-cache --parallel 1 --workflow
  ctl.yml`: `before=0000000000000000000000000000000000000000`, `created=true forced=false`,
  `commits=76df4c6...,0db53d8...`. The files of all earlier pushes of the branch count again on every later push from
  that clone. Same plan on WSL, and in a `git clone --depth 1 -b fx/qb-base` clone (Windows; `--depth` implies
  `--single-branch`) with the same branch state.
- Likely cause: a single-branch clone's fetch refspec maps only the cloned branch, so `git push -u` writes no
  `refs/remotes/origin/<branch>`. `internal/git/git.go:242` reads `@{upstream}` (fails), so `Refs` gives no base;
  `PushBase` (`git.go:536`) finds no `refs/remotes/origin/<branch>` and takes the new-branch rule; `PushRange`
  (`git.go:589`) sets `before` "" (created). The branch config (`branch.<b>.remote`/`.merge`) says that the branch is
  on the remote; `git ls-remote <remote> refs/heads/<b>` (as for `--tag`, ADR 0110) would give its tip.
- Severity: medium-low (extra local runs and possible false reds on every push after the first from such a clone;
  wrong `before`/`created`/`commits` in the payload). ADR 0023/0077 do not cover an upstream without a tracking ref.
- Duplicate check: none (searched `single-branch`, `upstream`, `remote-tracking`, `depth`). Related: #187 (closed;
  leg cache key and push range), #225 (closed; shallow clone, isolated checkout).

## 4. (low) A renamed file counts as two files toward the 3000-file path-filter limit; GitHub counts it as one, so after 1500 renames lci skips workflows GitHub runs

- OS: both (Windows plan before the push; WSL plan of the same state). Not a regression: 5b2d0a9 plans the same.
- Minimal fixture: `qb-base` plus `.github/workflows/p_zz.yml` (`paths: ['zz/**']`, a copy of `p_a.yml` above).
- GitHub runs: branch `fx/qb-ren`. Push 1 `91d0d9d09b733ae171c0a7136fa0a5e4c468469c` adds `p_zz.yml` and 1600 files
  `r/o0000.txt`..`r/o1599.txt` (distinct content). Push 2 `1ec553fb272a4fd945e8d2cea272e27e164f26dc`:
  `git mv r s` (1600 exact renames, content unchanged) and a new `zz/t.txt`. GitHub ran `p_zz`
  https://github.com/sankalphs/lci-difftest/actions/runs/49326745545 (and `ctl`
  https://github.com/sankalphs/lci-difftest/actions/runs/49326745254, `bt`, `pi_a`). Control push 3
  `4b80da31b7c5d4cc306645f3e22748acd1de658e`: delete `s/` (1600 files), add 1600 unrelated files under `q/` and
  `zz/u.txt` (3201 entries, no renames): GitHub did not run `p_zz` (only `ctl`
  https://github.com/sankalphs/lci-difftest/actions/runs/49327242345, `bt`, `pi_a`; queried twice), as the 3000-file
  limit says.

Reproduce:
```sh
git clone -b fx/qb-base https://github.com/sankalphs/lci-difftest && cd lci-difftest
git checkout -b fx/qb-ren2
sed -e 's/p_a/p_zz/g' -e 's#a/\*\*#zz/**#' .github/workflows/p_a.yml > .github/workflows/p_zz.yml
mkdir r && for i in $(seq 1000 2599); do echo "file $i" > r/o$i.txt; done
git add -A && git commit -m "add 1600 files" && git push -u origin fx/qb-ren2
git mv r s && mkdir zz && echo t > zz/t.txt && git add -A && git commit -m "rename r/ to s/, add zz/t.txt"
lci plan --json                           # changed_files 3000, p_zz: skip:filter
git push                                  # GitHub: p_zz runs
```

- Expected (GitHub): an exact rename is one entry of the push diff (a filter matches its old or its new path):
  1600 renames + 1 file = 1601 entries, below 3000, so `p_zz` runs. With 3201 entries and no renames GitHub cuts at
  3000 (control push 3).
- Actual (lci): `git diff --name-only --no-renames` lists each rename as a deletion and an addition: 3201 lines, cut at
  3000; `zz/t.txt` is line 3201, `changed_files` 3000, `p_zz` is `skip:filter` (`paths: no changed file matches
  [zz/**]`). Same on WSL.
- Likely cause: `internal/git/git.go:336-348` (`ChangedFilesTo`): `DiffFileLimit` (3000) counts the lines of a
  `--no-renames` diff. Counting with rename detection (`--name-status -M -z`: one entry per rename, both names
  matched) would match. The same function serves `--pr` path filters (ADR 0111; not measured for pull requests here).
  Only exact renames were measured; renames with changed content were not.
- Severity: low (a push that renames 1500 or more files, such as moving a large directory, with a filtered file
  sorted after them).
- Duplicate check: none (searched `3000`, `rename`, `file limit`). Related: #259 (closed; 1000-commit rule).

## Fixtures

| scenario | branch / SHA | GitHub | lci plan (Windows) | WSL plan |
|---|---|---|---|---|
| base (root commit) | fx/qb-base 8e28ddc | (control) | unknown (ADR 0077) | - |
| fork1: new branch on 2 commits that only a second remote has | fx/qb-fork1 59058fc | bt, ctl, p_a, p_b, pi_a | bt, ctl, pi_a: second-remote commits not counted | same as Windows |
| sb2 push 1 (single-branch clone, new branch) | fx/qb-sb2 76df4c6 | bt, ctl, p_a | MATCH | - |
| sb2 push 2 (same clone, README only) | fx/qb-sb2 0db53d8 | bt, ctl, pi_a | bt, ctl, p_a, pi_a: diff from the fork point | same as Windows |
| del1 (adds b/, then deleted on GitHub) | fx/qb-del1 edcf3ea | bt, ctl, p_b, pi_a | not planned | - |
| del2: new branch on del1, stale origin/fx/qb-del1 | fx/qb-del2 23919e1 | bt, ctl, p_b, pi_a | bt, ctl, pi_a: stale ref as base | same; after `fetch --prune` MATCH |
| rel1: new branch `fx/qb-rel/x`, 3 commits, middle adds `src/docs/n2.txt` | c01a0e5 | bt, ctl, p_src, pb_rel, pi_a | MATCH | - |
| rel2: ff, 3 commits, middle renames `src/s0.txt` -> `lib/` | b2df443 | bt, ctl, p_neg, p_src, pb_rel, pi_a | MATCH | - |
| rel3: delete `src/docs/d0.txt` | 456592d | bt, ctl, p_src, pb_rel, pi_a | MATCH | - |
| rw1 / rw2 amend (force, message only) | fx/qb-rw ccf4bb0 / 18d0b7b | rw2: bt, ctl, p_b, pi_a | MATCH | - |
| rw3 rewind to the parent (force) | fx/qb-rw 016c8f5 | bt, ctl | MATCH | - |
| tg1: branch + tags l1 (light), a1 (annotated), n1 (tag of a1) in one push | fx/qb-tg1 d4d4293 | branch: bt, ctl, pi_a; each tag: bt, ctl, p_a, p_b, p_neg, p_src, pi_a, t_any, t_ign, tp | default plan and `--tag` per tag: MATCH | - |
| tg2: 4 tags m1-m4 in one push | d146f35 | no tag run (branch push of the same SHA ran) | `--tag fxtag-qb-m1` plans 10 (see Notes) | - |
| ren2: 1600 exact renames + zz/t.txt | fx/qb-ren 1ec553f | bt, ctl, p_zz, pi_a | bt, ctl, pi_a: renames count twice | same as Windows |
| ren3: control, 3201 entries without renames | fx/qb-ren 4b80da3 | bt, ctl, pi_a | MATCH | - |
| mgm: new branch = merge of two pushed branches | fx/qb-mgm 2c8333a | bt, ctl, p_a, p_b, pi_a | MATCH | - |
| unicode branch `fx/qb-é+1` | c2c4900 | bt, ctl, p_neg, p_src, pi_a | MATCH | - |

## Comment candidates

None.

## Notes

- Four tags in one `git push` (`fxtag-qb-m1`..`m4` at `d146f35`): GitHub started no run for any of them (queried twice,
  `actions/runs?branch=fxtag-qb-m1` and `m2` total 0); the branch push of the same commit ran, and three tags in one
  push (tg1) ran. This is GitHub's documented limit ("Events will not be created for tags when more than three tags
  are pushed at once"). `lci plan --tag fxtag-qb-m1` selects 10 workflows. lci cannot see how many tags a later
  `git push` sends and `lci push` refuses tag refspecs, so this is not filed; ADR 0110 could mention it.
- `--event-file` with a push payload (`{"ref", "before", "after", ...}`), with or without `--event push`, is
  `usage.flag_value` ("wants a webhook payload of an event that lci replays"); the hint suggests `--event <name>`,
  which is refused for push too. So lci cannot take the real push range. Not filed (design; hint area of #744).
- Findings 1 and 2 have one root (`--not --remotes`) but different fixes; the orchestrator may merge them.
- My first single-branch clone (`fx/qb-sb1`) checked out files with CRLF (host `core.autocrlf`), so its commit
  changed every file; that branch is not evidence. `fx/qb-sb2` came from a clone with `-c core.autocrlf=false`.
- GitHub "no run" results (tg2 tags, ren3 `p_zz`, sb2 push 2 `p_a`, rw3, del2 before its late runs) were queried twice,
  minutes apart.
- Shapes of earlier rounds re-run on main 138b83f2 (expected fixed there, not measured on main before): amend force
  push (#168), rewind force push, merge-only new branch (#172): all match.
- Free commit memory was 19.3 GB at the start; I did not check it again before each of the three small local
  `lci run --workflow ctl.yml` calls (one ubuntu `echo` job each, `--parallel 1`).

## Checked and matching

On Windows (plan) against GitHub, main 138b83f2: new branch with 3 commits (diff from the commit it builds on; middle
commit counts), fast-forward of 3 commits with a rename out of `src/` (old path counts, `!src/docs/**` order), delete
in a filtered path, amend force push, rewind force push, merge-only new branch, `branches: ['fx/qb-rel/**']` + `paths`
(both must match), `fx/qb-**` with `/` in the name, branch + lightweight + annotated + nested annotated tag in one push
(`--tag` per tag; tag pushes ignore `paths`; `tags-ignore` only runs for tags; branch filters skip tags), unicode and
`+` in a branch name, 3201 non-rename changes (3000-file cut), `ctl` payload of a new branch (`before` zeros,
`created: true`, `base_ref` empty) when no other remote is involved. A plan made after the push (`origin/<branch>` =
HEAD) gives `no-match` for path workflows ("no changed files versus the base"), as GitHub for an unchanged ref.

## Ruled out

- Branch filters for `git push origin HEAD:<other>`: #218 (closed). Net-zero push, root commits, >1000 commits, 3000
  files without renames, glob syntax, `branches-ignore` patterns, a rename into a filtered path, tag `base_ref`:
  earlier rounds (zl, xm, we, vx, rm; #259, #271), not rerun here.
- A branch deletion push: not tested (GitHub starts no push run for a deletion; lci cannot plan one).

## Left behind

- Branches on sankalphs/lci-difftest (evidence of the findings): `fx/qb-base` (1 commit, 15 files), `fx/qb-fork1`
  (findings: second remote; 4 commits), `fx/qb-del2` (stale ref; 3 commits), `fx/qb-sb2` (single-branch clone; 3
  commits), `fx/qb-ren` (renames; about 3200 tiny files, under 1 MB). Each is a few KB except `fx/qb-ren`.
- Deleted from GitHub (runs stay queryable by SHA): tags `fxtag-qb-l1`, `-a1`, `-n1`, `-m1`..`-m4`
  (`git ls-remote --tags origin | grep -ci qb` = 0); branches `fx/qb-sb1` (CRLF-polluted, not evidence),
  `fx/qb-rel/x`, `fx/qb-rw`, `fx/qb-tg1`, `fx/qb-tg2`, `fx/qb-mgl`, `fx/qb-mgr`, `fx/qb-mgm`, `fx/qb-é+1`;
  `fx/qb-del1` was deleted during the test (finding 2).
- Files in the repo: `fixtures/qb-base` (workflows + 4 small files), `findings/qb.md`, `findings/out_qb_1.log`,
  `findings/qb_tool.py`, `findings/qb_wsl.sh`.
- Deleted locally: `%TEMP%\qb-scratch` (23 MB: clones, the bare `alice.git`, a blobless lci clone and the 5b2d0a9
  build), WSL `~/qb-work` (9 MB). No `--isolate` run (no lci-slots entries); no `xk-*` dirs. The 5b2d0a9 build left its
  objects in the shared Go build cache. No secrets, variables or environments were created.
