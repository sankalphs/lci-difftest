# yp: leg cache invalidation (stale cached passes)

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (same commit 5b2d0a9).

Method: each case is a fresh scratch repo outside any git work tree (Windows: the session scratchpad; WSL:
`~/yp-scratch/yp`, ext4). Runs: `r1` (must pass and store), `ctl` (no change, must be `success:cached`),
change one input, `r2` (cache on), `r3` (`--no-cache`, the real result). A stale pass = `r2` cached while
`r3` fails. All runs use `--parallel 2`. Remote actions use a fake server (`LCI_ACTIONS_URL` = local bare
repos, owner `ypfake`) and a scratch `LCI_ACTIONS_DIR`, so the shared action cache was not touched.

- Driver: `findings/yp_cases.sh <scratch-dir> <case>...` (+ `yp_sum.py`; WSL: `yp_wsl.sh <case>...`).
- Logs: Windows `out_yp_win_a,b,c,e,f,g.log` (`out_yp_win_d.log` had fork/out-of-memory failures; `_e` replaces it),
  WSL `out_yp_wsl_a,b,c.log` (`_c` replaces the `tracked` part of `_b`, which was `dirty-tree` from `mode_x` on),
  finding 1 `out_yp_1_win.log`, `out_yp_1_linux.log`, GitHub `out_yp_gh.log`.
- Fixture (GitHub side only): `fixtures/yp-min-ignored` (branch `fx/yp-min-ignored`, published and `gh` only).

## 1. Workflow files that git ignores are planned and run from disk: `lci push` (isolated) gets a green guard for a commit whose caller fails on GitHub, and edits to ignored workflows, callees and local actions reuse the cached pass

- OS: both (Windows and WSL, same results). Severity: medium (false green status; false green cache hits).
- `workflow.Load` lists `.github/workflows` with `os.ReadDir` and does not check git. So a workflow file or a called
  workflow (`uses: ./.github/workflows/x.yml`) that git ignores is planned and run (tested with `.git/info/exclude`;
  a `.gitignore` entry gives the same git state, not run). Git status stays clean (ignored files do not count), so
  the cache is on and the guard passes.
- The leg cache key holds the tree and the commit, but no workflow content. ADR 0037 says
  "HEAD's tree SHA names the whole input, including the workflow files and `.lci.yml`". That is not true for an
  ignored workflow file. (lci already keys the ignored `.lci.yml` env/vars/bash for this reason: #299, #441.)
- `--isolate` (the `lci push` default, ADR 0109) does not help for workflow files: the plan still comes from the
  main work tree. It does help for a local action, because the slot has only the commit (`act` fails, as on GitHub).

Minimal repo (script `findings/yp_1_ignored.sh`; WSL wrapper `findings/yp_wsl1.sh`):

```yaml
# .github/workflows/call.yml (tracked)
on: push
jobs:
  call:
    uses: ./.github/workflows/callee.yml
# .github/workflows/callee.yml (ignored: listed in .git/info/exclude)
on: workflow_call
jobs:
  c:
    runs-on: ubuntu-latest   # windows-latest on the Windows host
    steps:
      - run: exit 0
        shell: bash
```

Also ignored: `.github/workflows/extra.yml` (a push workflow, `exit 0`) and `.github/actions/a/action.yml` (a
composite, `exit 0`) used by the tracked `act.yml`.

Steps:

```sh
bash findings/yp_1_ignored.sh <scratch-dir>      # Windows Git Bash
wsl -d Ubuntu-26.04 -- bash /mnt/d/Coding/lci-difftest/findings/yp_wsl1.sh   # WSL
# inside: git status is empty; lci run --json [--isolate]; edit exit 0 -> exit 7 in the 3 ignored files;
# lci run --json [--isolate]; lci run --json [--isolate] --no-cache; then only call.yml tracked:
# lci run --json --isolate; lci status --json
```

Actual (lci, identical on Windows and Linux; `out_yp_1_win.log`, `out_yp_1_linux.log`):

```
status: []
== shared: run 1        ok=True  | act.yml/act=success call.yml/call/c=success call.yml/call=success extra.yml/extra=success
== isolate: run 1       ok=False | act.yml/act=failure call.yml/call/c=success call.yml/call=success extra.yml/extra=success
== edit the ignored files: exit 0 -> exit 7     status: []
== shared: run 2        ok=True  cache.off='' legs_cached=4 | act=success/cached call/c=success/cached call=success/cached extra=success/cached
== shared: run 3 (--no-cache)  ok=False | act=failure call/c=failure call=skipped extra=failure
== isolate: run 2       ok=False legs_cached=3 | act=failure call/c=success/cached call=success/cached extra=success/cached
== isolate: run 3 (--no-cache) ok=False | act=failure call/c=failure call=skipped extra=failure
== only call.yml tracked, isolated run:  ok=True | call.yml/call/c=success call.yml/call=success extra.yml/extra=success
   lci status --json: guard=null clean=True local={"ok": true, "full": true,
   "description": "passed locally on windows (isolated): 3 jobs"}     (linux: "passed locally on linux (isolated): 3 jobs")
   result.warnings [], result.gaps [], parity complete
```

Raw JSON (Windows; `yp1.isolate.2.json` = isolated run 2 after the edit, `yp1.status2.json`):

```json
{"ok": false, "cache": {"off": "", "stored": 0}, "summary.legs_cached": 3, "workspace": "isolated"}
{"key": "call.yml/call/c", "legs": [{"cached": true, "reason": "success:cached", "status": "success"}]}
{"guard": null, "clean": true, "local.description": "passed locally on windows (isolated): 3 jobs", "local.full_ok": true}
```

(`ok` is false there only because the tracked `act.yml` fails in the slot; `call.yml/call/c` is a cached pass of the
edited, failing callee.)

Expected (GitHub, commit of `fixtures/yp-min-ignored`, the same tracked files, ignored files absent):
- `call.yml`: https://github.com/sankalphs/lci-difftest/actions/runs/47844456369 : failure, 0 jobs,
  "This run likely failed because of a workflow file issue" (the callee is not in the commit).
- `act.yml`: https://github.com/sankalphs/lci-difftest/actions/runs/47844457232 : `act (ubuntu-latest)` fails,
  `##[error]Can't find 'action.yml', 'action.yaml' or 'Dockerfile' under '.../.github/actions/a'`.
- An ignored `extra.yml` never runs on GitHub, so its result (and its count in the status text) is lci only.

Why it is a false green: the guard is `null` after the isolated run. Inferred from that (`lci push` was not run, by
the brief's rules): `lci push` would post "passed locally ... (isolated): 3 jobs" for a commit whose `call.yml`
cannot start on GitHub. No ADR makes this a design choice (grep of `docs/decisions` for ignored/untracked workflow
files and for where an isolated run reads its workflows: no match). With the cache on, a later edit that breaks
an ignored callee, workflow or (shared mode) local action still gives `success:cached` on the same commit.

Likely cause: `internal/workflow/load.go:63` (`os.ReadDir` of `.github/workflows`, no git check);
`internal/workflow/call.go:256-262` (`calledWorkflow` takes the callee from the loaded files, `e.byPath`).
Key: `internal/cli/cache.go:74` `cacheInputs` and `internal/runner/cache.go:242-255` (no workflow content).
Possible fixes: plan only workflow files that are in HEAD's tree (and fail a local call to a file that is not, as
GitHub does), or count an ignored/untracked file under `.github/workflows` (and a used local action dir) as a
dirty tree; at least hash the workflow bytes into the leg key.

Duplicate check (`gh issue list --state all --search`, sankalphs/lci and Sathvikar01/lci): "ignored workflow",
"untracked workflow", "ignored local action", "ignored action", "gitignored", "ignored callee", "info/exclude",
"not tracked", "untracked action", "action.yml ignored", "workflow file ignored", "uncommitted": no match.
Related, not the same: #289 (`.github/Workflows/` case dir runs in lci), #223 (accept_skips from an ignored
`.lci.yml`), #441 / Sathvikar01#441 (ignored `.lci.yml` shells.bash not keyed), Sathvikar01#427 (ignored dirs).

## Comment candidates

- **#210** (exec bit, `core.filemode=false`): the same false green also happens on a native ext4 clone when
  `core.fileMode=false` is set by hand (no /mnt): a 100644 `run.sh` made `chmod +x` on disk, `git status` empty,
  `./run.sh` passes and the pass is stored and reused (`success:cached`). `case_filemode`, `out_yp_wsl_a.log`.
  (#210 already suggests checking `core.filemode=false`; low value.)
- **#188**: re-confirmed on 5b2d0a9, both OSes: a job that reads `$GITHUB_RUN_NUMBER` in a script file
  (`bash ./check.sh`) or `github.run_number` in a local composite reuses its pass on run 2 (`success:cached`);
  `--no-cache` fails; the inline read misses correctly. #188 and ADR 0108 already name the script and composite
  cases, so no new comment is needed.

## Checked and matching (cache invalidated correctly)

All on Windows and WSL unless noted. "miss" = run 2 ran the leg (and failed where the change breaks it).

| Input changed (tree, commit and branch unchanged unless noted) | Result |
|---|---|
| secret value (`--secret-file` S1=good -> bad) | miss, fails (HMAC #88) |
| event name (push -> `--event workflow_dispatch`) | miss |
| `.lci.yml` (ignored) `vars` value | miss, fails |
| remote action lightweight tag `@v1` moved; annotated tag `@v2` re-pointed | miss, fails (both) |
| untracked file present at start | `cache.off: dirty-tree`; `lci status` guard `guard.dirty_tree` |
| untracked file made by a step | `stored: 0`, warning "the run changed the working tree; no leg was cached: made_by_step.txt" |
| symlink to a tracked file, target change committed (WSL ext4, mode 120000) | miss, fails |
| case-only rename on Windows, on disk only (`core.ignorecase=true`, status empty) | cached; `--no-cache` also passes (Windows FS is case-insensitive, as windows-latest) |
| case-only rename on Windows, committed | miss, passes |
| `--job b` / `--workflow ci.yml` after a full run | both legs cached (same key; no matrix filter flag exists) |
| `--inputs` (workflow_dispatch x=good -> bad) | miss, fails |
| branch name (new branch `bad` at the same commit) | miss, fails |
| `origin` URL (github.repository -> ypbad/repo) | miss, fails |
| `--event-file` payload (pull_request title good -> bad) | miss, fails (control run cached) |
| `--os-policy all` | miss |
| `.lci.yml` (ignored) `env` value | miss, fails |
| `.lci.yml` (ignored) `remote_actions: false -> true` (failing remote action) | miss, fails |
| `.lci.yml` (ignored) `skip_jobs: [dep]` | dep `skip:config`, the needing job `skip:needs-skipped` (no stale pass) |
| remote action `@main` moved (fake server) | miss, fails |
| local composite that uses a remote `@main` | leg never stored (ADR 0093), fails after the move |
| remote composite pinned by SHA whose inner `uses:` is `@main` | leg never stored, fails after the move |
| remote reusable workflow `@main` moved | miss, fails |
| ignored file read by a job that another job needs | miss (file stamps, ADR 0037 #69) |
| actions/cache leg (`--actions-cache persist`) | never stored (#362) |
| assume-unchanged and skip-worktree edits (status empty) | `cache.off: dirty-tree` |
| submodule moved, pointer not committed | `dirty-tree`; committed pointer: miss |
| `github.actor` / pusher after `git config user.name` change | no change: actor is "" without `--hosted`, pusher/head_commit come from the commit author |
| committed changes: source file, hashFiles target, `.gitattributes`, local action.yml, callee, `+x` mode, empty commit, amended message (same tree), rename, submodule added | miss every time, both OSes (`out_yp_win_e.log`, `out_yp_wsl_c.log`) |
| lci binary | from code only (not run): release = version+commit, dev/dirty build = sha256 of the exe (`internal/cli/cache.go:216`) |

Low notes (not findings): a leg that is not stored because of a remote action inside a composite (ADR 0093) has no
per-leg reason in the JSON (`result.cache.off` is `""`, `stored` is just smaller). Side observation, not investigated:
when a called job fails, the caller job leg shows `skipped (skip:if-false)` in `result.jobs` (GitHub shows the call
job failed).

## Documented limits (stale pass by design; GitHub does not see the change)

- Host env var read by a step (`YP_FOO=good -> bad`): `success:cached`, `--no-cache` fails. ADR 0032 passes host env;
  ADR 0037 "Consequences" does not name host env vars (it names secrets, tool versions, network, ignored files,
  time). Doc note: that list is also stale: a changed secret value now misses (#88 HMAC) and a job that reads the run
  number/attempt is keyed (ADR 0108). ADR 0103 lists env vars for the task cache only.
- Tool on PATH replaced (v1 exit 0 -> v2 exit 3): `success:cached`; ADR 0037 "tool versions on the host".
- Time: a job output with `date +%s%N` is frozen in run 2 (`success:cached` for the producer and the consumer);
  ADR 0037 "the time".
- Ignored file read by a leaf job (no job needs it): `success:cached`, `--no-cache` fails; ADR 0037 "ignored files".
  Same for a tracked symlink to an ignored file whose content changes (WSL).
- Run number/id read in a script file or a local composite: ADR 0108 Consequences, #188.
- Remote ref when the server cannot be reached: the saved commit is used, `offline: true` (ADR 0093). Not run.
- `core.fileMode=false` exec bit on disk: #210.
- Known, not re-reported: #187 (push range), #188 (run_attempt), #193 (line endings), #191 (task cache commit reads),
  #220/#221 (clean-tree edge cases).

## Fixtures and scratch

| fixture | windows | linux | GitHub |
|---|---|---|---|
| yp-min-ignored (publish + gh only; the lci side is the scratch repro) | n/a | n/a | call.yml failure (workflow file issue), act.yml act failure |

Scratch left: Windows `C:\Users\sanka\AppData\Local\Temp\claude\ce282ed2767886a2\1b4d5dd0-ba8e-40a8-8337-93efb776cc8d\scratchpad\yp`
(repos, fake server, `_actions_cache`); WSL `~/yp-scratch/yp`. Both are safe to delete. Remote branch
`fx/yp-min-ignored` on sankalphs/lci-difftest (harness publish). No tags, environments or statuses were made.
