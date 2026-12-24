# LQ: the user works while lci runs

lci main e0abca6 on one Linux host (Ubuntu 24.04), 2026-12-24; new forms also with 5b2d0a9 and the branch batch/13
(8d724e65). A driver (`lq_drv.py`) starts `lci run --json` on a commit X whose job `test` must fail (`app.txt` = bad; a
branch `other` has the good content), waits for a gate file of a step, does one user action, opens the gate, and compares
the values that the jobs printed, the exit code, the record, `lci status --local`, `git status`, `git fsck` and the next
run. The order of events is fixed by files, not by time. GitHub tests X, so each green record for X is false.

## Issues (`issues-lq.json`) and comment candidates

| key | short | fixture | GitHub |
|---|---|---|---|
| lq1 | default mode: away and back during a run, `status` ready and leg cache green for a broken commit | lq-min-awayback | runs/51569280215 (red) |
| lq2 | (design question) `persist` + key with the sha, saved by a dirty run | lq-min-persistsha | runs/51569272287 (red) |
| lq3 | (enhancement) `--isolate`: a save by the user throws the right result away, and the text blames the steps | lq-min-isoedit | runs/51569287902 (green) |
| lq4 | (low) renamed or deleted clone: a ghost folder comes back | lq-min-goneclone | runs/51569295646 (green) |
| lq5 | cache of the whole workspace restores an old `.git`: commits of the user are lost | lq-min-lostedit, lq-min-wscache | runs/51571133769, 51571848327 (green) |
| lq6 | download-artifact or cache restore over a file that the user saved: the edit is lost | lq-min-lostedit-art | runs/51570829068 (green) |
| lq7 | (low) `persist` + `path: ./*`: the entry empties itself, then `EOF` in each run | lq-min-wspersist | runs/51571139977 (green) |

Comments: `lq_c1083.md` (save while the pre-push hook runs), `lq_c1116.md` (a plain save between two jobs, fixture
lq-min-twojobs, runs/51572113063), `lq_c1174.md` (sparse checkout set during the run, lq-min-sparsemid,
runs/51571854972), `lq_c1439.md` (`.npmrc` with a token in the next commit, lq-min-npmrc, runs/51570836241).

None is "(main only)": 5b2d0a9 and batch/13 behave the same in each repro block.

## Table: action x moment x mode

Clean start. "refused" = `lci status` does not say ready for X, also after the user went back to X. "false" = exit 0 for X.

| action (in place until the end) | default: during job 1 | default: during job 2 | `--isolate` |
|---|---|---|---|
| save, save by rename, add, stash, symlink swap | false, refused | false, refused | tests X, refused (lq3) |
| commit, amend, switch, merge, cherry-pick, stopped rebase | red, clear message at the next checkout | false, refused | tests X, refused (lq3) |
| edit or delete the workflow, `.lci.yml`, the local action | red (no good content), refused | the same | tests X, refused |
| amend of the message, revert (same tree) | refused, 1 leg stored for the same tree | the same | tests X, refused |
| fetch, gc, worktree add, clean, switch -c, `index.lock` | no effect | no effect | no effect |
| amend + reflog expire + gc prune | as amend | as amend | false red: the commit is gone (rare) |

| action, taken back before the end of the run (default mode) | exit | `lci status` | next run |
|---|---|---|---|
| save, switch, commit on a new branch, stash, rebase and abort, symlink | 0 | **ready** | **cached, green** (lq1) |
| the same with `--no-cache` | 0 | **ready** | red |
| `git sparse-checkout set` (also when it stays) | 0 | **ready** | **cached, green** (comment #1174) |

The away-and-back rows need that no checkout step starts while HEAD is elsewhere; else the run is red with a clear message.

| other mode or moment | result |
|---|---|
| before the first step, in the post steps | as the table above |
| linked worktree | as the default mode |
| `--hosted`, `--parallel` (`--parallel` isolates) | as `--isolate` |
| dirty start with `--isolate`, save, stash or commit between two jobs | later jobs read another state; record refused (#1116 and comment) |
| the action at each single git call of lci (wrapper on PATH; save, commit, switch; default and `--isolate`; X good and X bad) | no wrong record or cache entry |
| submodule moved or deinit during a run | default: later jobs read it; refused, or gap `action:actions/checkout`; `--isolate`: tests X |
| worktree of the run removed | red; default "working-directory ... does not exist", `--isolate` a git fetch error |
| remote removed, branch renamed | no effect on the result |
| second terminal: status, logs, plan, doctor, `run --failed` | first run not disturbed; `status` does not mention the running run |
| dirty isolated run, then a clean one in the same slot (21 kinds of edits) | slot equal to a new clone each time |
| pre-push hook, default / `isolate: true` | save or switch during the hook: broken commit is pushed (comment #1083) / push stopped |

## Matched or documented, not reported

- After `git fetch` moved `origin/main` the cached pass of a `git diff origin/main...HEAD` job stays: ADR 0037.
- Changes of the user to `~/.gitconfig` during a run are undone at its end: ADR 0144, 0175.
- An isolated dirty run writes loose objects into the repository of the user: ADR 0121.
- batch/13 prints `undo:` commands also for changes that the user made; its first line says that lci cannot tell.

## Not verified

- `lci push` and `lci post` (by rule, only read), `lci watch` next to a run, SIGSTOP/SIGCONT, `git pull` (only fetch and
  merge), `stash pop` with a conflict, a dev server or `npm install` in another terminal (known classes #1097, #1230),
  a real editor or formatter, reflog and stash list for each row of the table (only in the lost-work tests).
- The table was measured with e0abca6; 5b2d0a9 and batch/13 ran the repro blocks and the rows save, switch, commit on a
  new branch and stash.
- `lci cache clean --actions` as a way out of lq7 is from the docs, not run.

## Rule slips

- One test script ran a second time without its gate variable, and its step made an empty file `/in` in the root folder of
  the machine. The process was stopped by its task id. The removal of `/in` was refused by the safety check, so the file
  is still there.

## Orchestrator

- All repro blocks repeated on e0abca6, 5b2d0a9 and batch/13. lq1 has the mechanism of the closed #220 (which also names a branch switch), so it is a comment there and no issue.
- One of 13 runs of the #1116 block gave 9 and 11 (the committed content) in place of 9 and 10. Cause: the copy of the index in `workingTree` loses the modification time that git needs for a file of the same second. With aligned seconds 9 of 9 (3 on each build). Added to the comment on #1116.

## Filing (orchestrator)
- #1454-#1459 (lq5 #1454, lq2 #1455, lq3 #1456, lq4 #1457, lq6 #1458, lq7 #1459). Comments #220, #1083, #1116, #1174, #1439. All blocks repeated on three builds.
