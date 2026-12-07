# xg: the push gate end to end

lci 5b2d0a9 (`lci 0.0.0-dev+5b2d0a9` on Windows, `lci 0.0.0-20261206211229-5b2d0a9df5d2` in WSL Ubuntu-26.04).
Promise under test (AGENTS.md, docs/agents.md "What green means"): "A green lci commit status means that the
workflows passed on the pusher's machine, at that commit, on a clean tree."

Fixture: `fixtures/xg-gate` (not a harness fixture: pushed by hand from scratch clones to `fx/xg-*` branches,
so `lci push`/`post` posted real `lci` statuses). Workflows: `ci.yml` (`wait` job, then `check` job: checkout +
`bash check.sh`, passes only when `state.txt` is `ok` and `blocker.txt` is absent; on `fx/xg-slow*` branches it
sleeps 12 s before and 10 s after the read), `prod.yml` (push, `branches: ['fx/xg-prod*']`, fails),
`manual.yml` (workflow_dispatch only, passes), `extra.yml` (push, passes). All matrices are
`[ubuntu-latest, windows-latest]`, so the other-OS leg is `skip:os-covered` (#189) and no gap appears.

Linux reproduction of cases A-G: `findings/xg_wsl_cases.sh <scratch-dir>`; extra checks: `findings/xg_checks2.sh`, `findings/xg_checks3.sh` (run inside a clone; `PY=python` on Windows) (needs `gh` on PATH; a wrapper
`exec "/mnt/c/Program Files/GitHub CLI/gh.exe" "$@"` works). Helpers: `findings/xg_writer.sh`,
`findings/xg_moveref.sh`, `findings/xg_states.sh`. The Windows runs used the same steps by hand.

## Case table

| Case | Verdict (both hosts) | SHA with green `lci` (win / linux) | GitHub on that SHA | Promise |
|---|---|---|---|---|
| baseline `lci push` | posted | 926e919 / d9d449b | ci success | holds |
| A `push --event workflow_dispatch` | posted | 154c890 / 858a637 | ci **failure** | by design (ADR 0063), but the description hides the event (finding 1) |
| A' `lci run --event workflow_dispatch`, then `lci status --json --local` | guard none (post would go) | (win, not posted) | - | same as A |
| B `push -- origin HEAD:refs/heads/fx/xg-prod1` from `fx/xg-dev1` | posted | 245a89c / e198885 | prod **failure** | **broken** (finding 2) |
| B' two destinations `HEAD:refs/heads/fx/xg-dev5 HEAD:refs/heads/fx/xg-prod5` | posted | 559976c (win) | prod **failure** on fx/xg-prod5 | **broken** (finding 2) |
| C `skip_jobs: [ci.yml/check]` (git-excluded `.lci.yml`) | posted | 8937486 / a011ca2 | ci **failure** | **broken** (finding 3) |
| C' `skip_jobs` in a committed `.lci.yml`, `lci push --strict` | posted | f1bfe31 (win) | ci **failure** | **broken** (finding 3) |
| D skip-worktree + deleted tracked file, `run` + `post` | posted | 5c63bff / ced468c | ci **failure** | **broken** (finding 4) |
| D' same state, `lci run --isolate --no-cache` | `run.job_failed` (isolated checkout has the file) | - | - | push not affected |
| E tracked file edited, then restored, during `lci push` | posted; later cache hits | 43deb9d / fa3fd5c | ci **failure** | **broken** (finding 5) |
| F refspec source branch moves during the run | posted on S; T pushed | S 159490f / 9d443e5; T eb2935b / 8ac4470 | ci **failure** on T | status holds; push of untested T (finding 6) |
| G `accept_skips` in a git-excluded `.lci.yml` | posted | 373e8da / 54eb3b3 | linux / windows **failure** | ADR 0090 broken (finding 7) |
| untracked file (not ignored) | `guard.dirty_tree` | - | - | holds |
| untracked file ignored by `.git/info/exclude` | clean (no refusal) | - | - | documented (shared workspace sees ignored files; push isolates) |
| staged new file | `guard.dirty_tree` | - | - | holds |
| `git stash` entry, tree clean | clean | - | - | holds (stash is not the tree) |
| assume-unchanged file edited | `guard.dirty_tree` | - | - | holds |
| skip-worktree file edited | `guard.dirty_tree` | - | - | holds |
| skip-worktree file deleted (no sparse checkout) | **clean** | - | - | see finding 4 |
| file mode change (core.filemode true) | `guard.dirty_tree` | - | - | holds |
| `git commit --amend` (same tree, new SHA) | `guard.sha_mismatch` | - | - | holds (no reuse) |
| commit with the same tree, other parent (rebase-like) | `guard.sha_mismatch` | - | - | holds |
| non-fast-forward push | `remote.push_failed` exit 5, no post; no status on the SHA | - | - | holds |
| `-- --force origin HEAD:refs/heads/<b>` | posted on HEAD | bf590d7 (win) | ci success | holds |
| `lci run --job check` (new commit), then status | `guard.partial_run` | - | - | holds |
| full run fails, fix committed, `lci run --failed` | `full: false`, `guard.partial_run` on the new commit | - | - | holds |
| `lci post` with no run of HEAD | `guard.sha_mismatch` (names the newest run's SHA) | - | - | holds |
| commit with new content made during the run, left in place | `guard.sha_mismatch`; after `git reset --hard` back: `guard.sha_mismatch` "HEAD moved ... during run" | - | - | holds |
| branch switch during the run (same SHA) | guard none | - | - | holds (same commit) |
| branch switch to another commit and back during the run | guard none (not detected) | - | - | same class as finding 5 |
| submodule: edited file / untracked file / at another commit | `guard.dirty_tree` (all three) | - | - | holds |
| tag push | not run (permission covers `fx/xg-*` branches only); finding 2 is inferred to apply to `HEAD:refs/tags/<t>` too (`--tag` replay exists, ADR 0110) | - | - | - |
| other worktree with a dirty tree | not run: the record store is shared (common dir), but post checks the tree of the worktree it runs in | - | - | - |

Status description content (asked by the task): the `lci` description names the host OS, `(isolated)`, the
job count and the gap counts (`1 leg substituted`). It does not name the event (finding 1), the branch or ref
that was planned (finding 2), the jobs skipped by `skip_jobs` (finding 3), or the legs skipped as
`skip:os-covered` (design question in #189). No `target_url` is set.

---

## 1. (design question) The `lci` status of a run with `--event workflow_dispatch` looks like a push run: green for a commit whose push workflows fail, and the description does not name the event

Framing: `--event` for the gate is by design. ADR 0063: "A repository whose workflows do not trigger on the
local event must pass `--event`"; docs: "every job selected for the event passed". The gap is that the
status hides which event was tested, and any event (not only `pull_request`) is accepted. The orchestrator
decides whether this is an issue.

- OS: both. lci 5b2d0a9.
- Minimal workflows: `ci.yml` (`on: push`, a job that fails), `manual.yml`:
  ```yaml
  name: manual
  on: workflow_dispatch
  jobs:
    trivial:
      runs-on: ${{ matrix.os }}
      strategy: { matrix: { os: [ubuntu-latest, windows-latest] } }
      steps:
        - run: echo "dispatch only, passes"
  ```
- Steps: commit (ci fails at this commit), `lci push --json --event workflow_dispatch`.
- Expected: the `lci` context is the gate for a push (ADR 0006/0049); a push of this commit runs `ci.yml`,
  which fails: https://github.com/sankalphs/lci-difftest/actions/runs/47737940285 (win case, 154c890),
  https://github.com/sankalphs/lci-difftest/actions/runs/47738776333 (linux case, 858a637). At least the
  status should say which event it tested, or `push` should refuse an event that is not `push`/`pull_request`.
- Actual: exit 0, `git push` done, `lci` = success, `passed locally on windows (isolated): 1 job`
  (linux: `passed locally on linux (isolated): 1 job`). Same text as a push-event run. Also
  `lci run --json --event workflow_dispatch` then `lci status --json --local`: `guard` is null, so a plain
  `lci post` would post success (Windows, not posted).
- Likely cause: `guard.Local` (internal/guard/guard.go) has no rule on the event of the record;
  `describe`/`replayNote` (internal/cli/github.go:177, :205) name only tag, PR and workflow_run replays.
  ADR 0049 runs "every workflow for `--event`"; docs say "every job selected for the event passed".
- Duplicates: none (`gh issue list -R sankalphs/lci` "event workflow_dispatch green status", "guard";
  Sathvikar01/lci "workflow_dispatch post", "event green status"; #429 there is about `init --triggers`).

## 2. `lci push -- origin HEAD:refs/heads/<other>` plans for the current branch, not the pushed ref: branch-filtered workflows of the destination never run, status green

- OS: both.
- Minimal workflow `prod.yml`:
  ```yaml
  name: prod
  on:
    push:
      branches: ['fx/xg-prod*']
  jobs:
    prodcheck:
      runs-on: ubuntu-latest
      steps:
        - run: echo "prod gate fails on purpose"; exit 1
  ```
- Steps: on branch `fx/xg-dev1`, `lci push --json -- origin HEAD:refs/heads/fx/xg-prod1`.
- Expected: GitHub runs `prod` for the push to `fx/xg-prod1` and fails:
  https://github.com/sankalphs/lci-difftest/actions/runs/47737967864 (245a89c),
  https://github.com/sankalphs/lci-difftest/actions/runs/47738786128 (e198885). lci should plan with
  `github.ref` = the destination ref (as `--tag` does for tags, ADR 0110), or refuse a destination that is
  not the current branch.
- Actual: the plan uses `refs/heads/fx/xg-dev1`; `prod.yml` is `skip:filter`; push + `lci` success
  (`passed locally on windows (isolated): 1 job`). Plan note: `prod.yml: branches: fx/xg-dev5 does not match
  [fx/xg-prod*]`. Two destinations (`-- origin HEAD:refs/heads/fx/xg-dev5 HEAD:refs/heads/fx/xg-prod5`,
  Windows): same, green on 559976c; GitHub `prod` on fx/xg-prod5 fails:
  https://github.com/sankalphs/lci-difftest/actions/runs/47739381224. Inferred, not run: `HEAD:refs/tags/<t>`
  (tag workflows) acts the same.
- Likely cause: internal/cli/cmd_push.go `push`: `checkPushRefs` (:355) checks only that each refspec
  source is HEAD (#57); `runFromInv` (:157) plans with the checked-out branch; the destination is not
  passed to the planner.
- Duplicates: none (sankalphs/lci "refspec", "push refspec plan branch"; Sathvikar01/lci #57 validates
  the pushed SHA, not the ref; #535 is about the remote).

## 3. `skip_jobs` (skip:config) is not a gap: a failing job listed in `.lci.yml` gives a green `lci` status, parity `complete`, also with `--strict`

- OS: both.
- Steps: a commit where `ci.yml/check` fails and `extra.yml/ok` passes; `.lci.yml` = `skip_jobs: [ci.yml/check]`
  (here even uncommitted: listed in `.git/info/exclude`, `git status` is empty); `lci push --json`.
- Expected: ADR 0090 "a green lci status needs full coverage or a committed accept_skips". GitHub runs
  the job and fails: https://github.com/sankalphs/lci-difftest/actions/runs/47738012095 (8937486),
  https://github.com/sankalphs/lci-difftest/actions/runs/47738795554 (a011ca2). A `skip:config` job should be
  a `job:<key>` gap (refused as `guard.incomplete` until `accept_skips` lists it) and should count for `--strict`.
- Actual: job `skip:config`, `gaps: []`, `parity.status: complete`; push + `lci` success
  `passed locally on windows (isolated): 1 job`. With only the failing job, `guard.no_jobs` refuses
  (so the hole needs one other passing job). Committed `.lci.yml` + `lci push --json --strict` (Windows,
  fx/xg-cfg3): same, green on f1bfe31; GitHub ci fails:
  https://github.com/sankalphs/lci-difftest/actions/runs/47739361978. So this is separate from finding 7.
- Likely cause: internal/runner/gaps.go:22-25 adds a job gap only for `StatusUnsupported`;
  `strictItems` (internal/guard/guard.go) has no count for config skips.
- Duplicates: none (sankalphs/lci "skip_jobs", "skip:config"; Sathvikar01/lci #234/#235/#698 are about
  skip_jobs matching). Close in spirit: #178 (skip:needs-unsupported no gap), #189 (skip:os-mismatch no gap).

## 4. A deleted tracked file with the skip-worktree flag (no sparse checkout) counts as a clean tree: `lci run` + `lci post` green for a commit whose CI fails

- OS: both.
- Steps:
  ```sh
  echo blocked > blocker.txt; git add blocker.txt; git commit -m "blocker"   # check.sh fails while it exists
  git update-index --skip-worktree blocker.txt; rm blocker.txt              # git status: empty
  lci run --json          # shared: passes
  git push -u origin HEAD; lci post --json
  ```
- Expected: the run did not test the commit (a tracked file was missing). GitHub fails:
  https://github.com/sankalphs/lci-difftest/actions/runs/47738263722 (5c63bff),
  https://github.com/sankalphs/lci-difftest/actions/runs/47738805557 (ced468c). The guard should treat a
  missing skip-worktree file as a change unless sparse checkout is on (`core.sparseCheckout`), or the
  path is outside the sparse patterns.
- Actual: `guard: None`, run `shared`, post `lci` success `passed locally on windows: 3 jobs`.
  `lci push` (isolated) is not affected: tested, `lci run --json --isolate --no-cache` in the same state
  fails (`run.job_failed`); the isolated checkout has the file.
- Likely cause: internal/git/git.go:635 `hiddenChanges`: `case errors.Is(err, fs.ErrNotExist) && skipWT[e.path]:`
  skips every missing skip-worktree file as "sparse checkout leaves it out on purpose" without checking
  that sparse checkout is on. The exemption was a deliberate part of the #453 fix (commit bae21da: "a
  missing skip-worktree file is not (sparse checkout)"); the gap is only that it does not check
  `core.sparseCheckout` / the sparse patterns.
- Duplicates: Sathvikar01/lci #453 (closed; edits of flagged files, this exemption came from its fix),
  #526 (closed; symlinks/submodules), #877 (isolated checkout drops skip-worktree edits), #914 (isolated
  checkout after a sparse run). None covers a missing skip-worktree file without sparse checkout.
  sankalphs/lci "skip-worktree": #145 only (isolate slot).

## 5. A tracked file changed and restored during the run is not detected: `lci push` (isolated) posts green for a commit that fails, and the leg cache keeps the false pass

- OS: both.
- Steps (`findings/xg_writer.sh`; the `ci.yml` of the fixture: `wait` sleeps 12 s, then `check` reads
  `state.txt` and sleeps 10 s):
  ```sh
  printf 'bad\n' > state.txt; git commit -am "state bad"      # CI fails at this commit
  ( sleep 5; printf 'ok\n' > state.txt; sleep 14; git checkout -- state.txt ) &
  lci push --json                                             # exit 0, lci success
  lci run --json --isolate                                    # legs_cached 3, ok true
  lci run --json --isolate --no-cache                         # run.job_failed: the real result
  ```
- Expected: GitHub fails: https://github.com/sankalphs/lci-difftest/actions/runs/47738342407 (43deb9d),
  https://github.com/sankalphs/lci-difftest/actions/runs/47738857907 (fa3fd5c). A run that started clean
  should test the commit: for `push` (which needs a clean tree), the isolated checkout should fetch the
  commit and not copy the work tree (ADR 0121 copies uncommitted changes "when the tested commit is HEAD");
  for a shared run the gap is wider (any edit in the window is read).
- Actual: `clean_start` and `clean_end` are both true, `lci` success `passed locally on windows (isolated): 3 jobs`;
  the passing legs go into the leg cache, so every later run/push of that commit hits the cache
  (`legs_cached: 3`) and is green again without running.
- Likely cause: the guard sees two snapshots only (internal/cli/record.go:179 `endGit`, guard.go
  `CleanStart`/`CleanEnd`); the isolated checkout shim (internal/shims/fresh.go, ADR 0121) copies the work
  tree at leg start, also under `lci push`; the leg cache (ADR 0037) writes entries on "clean at start and end".
  Realistic trigger: an agent that edits files while `lci push` runs in the background, then reverts.
- Related check: a branch switch to another commit and back during a run is not detected either (guard
  none); a commit left in place is refused (`guard.sha_mismatch`, also after `git reset --hard` back).
- Duplicates: none (sankalphs/lci "changed during run": no result; Sathvikar01/lci "during the run",
  "changed during run": no match). Different from #187/#191 (cache keys).

## 6. `lci push -- origin <branch>:<dst>` checks `<branch>` == HEAD before the run, but pushes the ref by name after it: a commit made on `<branch>` during the run is pushed untested

- OS: both. Status lands on the tested SHA (S), so the status promise holds; the push is the hole
  ("lci push tests HEAD only", #57).
- Steps (`findings/xg_moveref.sh fx/xg-slow2-tgt 6`): `git branch -f B HEAD`; start
  `lci push --json -- origin B:refs/heads/B`; 6 s later `git update-ref refs/heads/B <T>` (T = child of S
  with a failing change; HEAD and the work tree do not change).
- Expected: lci pushes the commit it tested (S) or refuses.
- Actual: `git push origin B:refs/heads/B` pushed T (`eb2935b` win / `8ac4470` linux) to the remote branch;
  `lci` success posted on S (`159490f` / `9d443e5`). GitHub fails on T:
  https://github.com/sankalphs/lci-difftest/actions/runs/47738508564 (win),
  https://github.com/sankalphs/lci-difftest/actions/runs/47739916823 (linux). (The first Linux try, S eb3296d /
  T a3e516a, built T with the same tree by a script error; the push of T and the post on S were the same.)
  The branch tip has no status, so a
  required-status rule would still block it; a reader of the push result sees "pushed" + "posted".
- Likely cause: internal/cli/cmd_push.go:441 resolves the source in `checkPushRefs` before the run;
  :180 `genv.push(ctx, l.root, args, ...)` passes the original refspecs. Fix: rewrite each source to the
  tested SHA (`<sha>:<dst>`) after the guard. The default form `refs/heads/<b>:refs/heads/<b>` has the same
  window, but only between the guard and `git push` (HEAD moves too, so a move during the run is refused).
- Duplicates: Sathvikar01/lci #57 (closed; the fix checks before the run, this is the window after it).

## 7. `accept_skips` (and other keys) are read from the work-tree `.lci.yml`, also when git ignores it: a gap is accepted with nothing committed

- OS: both. Lower severity (the user accepts gaps by choice), but ADR 0090 says: "The repository commits
  it, so a reviewer sees each accepted gap."
- Steps: `echo .lci.yml >> .git/info/exclude; echo 'accept_skips: ["runs-on:ubuntu-latest"]' > .lci.yml`
  (Linux host: `runs-on:windows-latest`); a job `runs-on: ubuntu-latest` that fails only on Linux;
  `lci push --json` on Windows.
- Expected: the acceptance should come from the committed `.lci.yml` (`git show HEAD:.lci.yml`), or
  `post`/`push` should refuse when `.lci.yml` is untracked/ignored. GitHub fails:
  https://github.com/sankalphs/lci-difftest/actions/runs/47738557033 (373e8da),
  https://github.com/sankalphs/lci-difftest/actions/runs/47738953878 (54eb3b3).
- Actual: `lci` success `passed locally on windows (isolated): 4 jobs, 1 leg substituted`; the tree is
  "clean"; nothing in the commit records the acceptance. Same path for `skip_jobs` (tested, finding 3 case C).
  Inferred, not tested: `os_policy`/`env`/`vars` from an ignored file act the same (ADR 0037 puts them in
  the leg cache key "because the file can be ignored by git").
- Likely cause: internal/cli/github.go:99 `config.Load(root)` reads the work-tree file in `readLocal`.
- Duplicates: none (sankalphs/lci "lci.yml uncommitted", "info/exclude"; Sathvikar01/lci #441 is the
  cache key of an ignored `.lci.yml`, not the guard).

## 8. (side) In a shallow clone, every isolated leg (so every `lci push`) fails at checkout

- OS: both (Windows and WSL, same error). Not a false green: it fails closed.
- Steps: `git clone --depth 1 <repo> x; cd x; git checkout -b t; <add a workflow with actions/checkout>; git commit;
  lci run --json --isolate` (or `lci push --json`).
- Actual: `Run actions/checkout@v4` fails: `git ... fetch --depth=1 <src> +<sha>:refs/remotes/origin/t:
  error: Could not read <parent of the shallow tip> ... fatal: Failed to traverse parents of commit <tip>
  ... remote did not send all necessary objects`. A full clone of the same repo works.
- Expected: GitHub has no such case; lci should fetch from a shallow source (the slot clone reads the source
  objects through alternates but not its `.git/shallow`), or copy the shallow list.
- Likely cause: internal/shims/fresh.go:378 `fastFetch` returns false for a shallow source, then the plain
  `git fetch --depth=1` (:205) runs in a clone whose alternates point at the shallow source objects.
- Duplicates: none (both repos: "shallow", "did not send all necessary objects").

## Ruled out / known
- `skip:os-covered` legs (the other-OS leg of a matrix) are not in the description: design question of #189.
- Ignored files seen by a shared run (`lci run` + `lci post`): documented (docs/agents.md, ADR 0121); `push` isolates.
- Amend / same-tree commits do not reuse a record (`guard.sha_mismatch`); non-fast-forward pushes post nothing.

## Cleanup
Every `fx/xg*` branch on sankalphs/lci-difftest (from `git ls-remote origin 'refs/heads/fx/xg*'`) was deleted
at the end; scratch clones removed (Windows scratchpad, WSL `~/xg-scratch`). No tags were pushed. Statuses stay on the commits (GitHub keeps them).
