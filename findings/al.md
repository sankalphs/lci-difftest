# AL: regressions of main 0816af9d that only show in special situations

New build: main 0816af9d (batches 13 and 14). Older build: e0abca6 (main before them). For a cause also 8d724e65 (batch 13) and 5b2d0a9
(baseline of "(main only)"). One Linux host (Ubuntu 24.04), 2026-12-24, 19:20 to @END@ UTC. @SHORT@

## 1. Drivers of earlier rounds, the same seeds on both builds

"Differences" are differences between the builds. Fresh folders for each build, one lci at a time per driver.

| driver (what it does) | seeds | steps / runs per build | differences |
|---|---|---|---|
| `lm_walk.py walk` (random walk over commits, cache on, against a clean oracle) | 7001 to 7003 (c, node, py), 8001 to 8004 (mini, git, git, sh); 7004, 7005 only new, 8005 only old | 12 to 14 steps, 349 lci runs (new, common seeds) | none; the counts of compared legs and cached legs are equal too. Seed 8004 has three `status-ready` lines on both builds: git shows a file with changed line-end rules as modified only in a new clone (git, not lci) |
| `al_mv.py` (copy of `mv_gen.py`; the operation that starts two lci at once is replaced) | 3001 to 3028 | 528 / 526 lci runs | none; seed 3021 has the same "hint does not lead" on both |
| `mq_tool.py shared` and `cache` (partial runs, `--job`, `--failed`, `--workflow`) | mq-g01, 05, 09, 13, 17, 21, 25, 29, 33, 37 and 02, 06, 10, 14, 18, 22 | 699 runs, 1561 compared jobs, 3488 compared plans | none; the two logs are equal |
| `mu_seq.py` (artifact pipelines in reused slots, kills, edits; normal user) | 5001 to 5014 | @MU@ | @MUD@ |
| `pv_seq.py` (what stays in a slot over a sequence of commits) | all sequences | 253 lines of output | none (only the text of the fetch command) |
| `pv_tool.py` (54 kinds of dirt left in a slot) | all probes | 3 runs and a control for each | @PV@ |
| `nv_fuzz.py` (random developer sessions) | 4001 ... | @NV@ | @NVD@ |
| `mx_run.py` (parallel 1 against 3, default and `--isolate`; without setup steps) | 511 to 516 | 26 views | none; only the order of cache saves of parallel jobs, on both |
| `lb_crash.py` (INT, TERM, KILL, HUP at a random moment, then the next run) | 9001 to 9014 | 14 sessions with 2 to 4 kills | 0816af9d: no fault. e0abca6: seed 9008 lost the user's `~/.gitconfig` (#1076, fixed). Topic `tsk` stops at once on both (the `.lci.yml` of the driver is refused): tests nothing |
| `lb_damage.py` (one state file empty, zeros, half, garbage) | default; art, snap, cache; 8 files each | 94 / 68 damages (time limit), 68 common | none |
| `lq_drv.py` (the user commits, amends, switches, stashes, removes while lci runs) | `-m shared -g build,test`: 66 cases | 66 | only the new warnings "the git repository changed during the run" |
| `mb_modes.py` (timelines with cancel, fail-fast, concurrency; parallel 40, 3, 2; `--isolate`; cached) | fixtures `mb-g1`, `mb-t1` | 8 runs each | @MB@ |

Not run: `le_run.py`, `le_badnet.py` (between the builds lci got only one new use of the network, the tag check of ADR 0217; case `silent_net`
below covers it), `lx_sweep.py` (a normal user was tested with 21 of the cases below and with `mu_seq.py`), `mv_gen.py` with its operation `two`.

## 2. Guesses from the diff e0abca6..0816af9d

`al_guess.py run <case>` (cases in `al_cases.py`; the doc string of each case is the guess). Each case runs lci 2 to 90 times on each build and
compares exit code, jobs, legs, steps, `DIFF::` lines, warnings, annotations and files. `u`: also run as a normal user (uid 61999, own mount namespace).

### Worse on 0816af9d

| case | guess (new code) | result |
|---|---|---|
| `old_git` | `git fetch --stdin`, `for-each-ref` and other options with git 2.25.1 (Ubuntu 20.04) | **al1**: every checkout with `fetch-depth: 0` fails with `--isolate` and `--hosted`. git 2.34.1 and 2.48.1: no difference |
| `git_dir_user`, `dotfiles_repo` | `git.WithoutCallerEnv` (#1071, #1072) when the user themselves set `GIT_DIR` | **al3**: checkout fails in the default mode |
| `git_env` | output of git parsed with stderr in it (`branchSpecs`, #976), 18 `GIT_*` variables | **comment #1201**: with `GIT_TRACE=1` each checkout with `fetch-depth: 0` fails |

### Other result, better or by design

| case | guess | result |
|---|---|---|
| `hook_runs` u | lci in `pre-commit`, `commit -a`, `commit <path>`, `--amend` (#1071) | fixed: the commit has the right files, e0abca6 failed |
| `home_link` u, `home_term`, `home_readonly`, `killed_other_commands` u, `user_edits_home`, `kill_beside`, `home_nested`, `concurrent_home`, `ctrl_z`, `journal_modes` u, `home_kinds` | the journal of home files (#1076): links, a read-only folder, SIGTERM, a killed run and then `status`, `plan`, `logs`; edits of the user; three runs at once; a nested run; Ctrl-Z; modes of the copies (0600 stays 0600); named pipes, folders, broken links, 3 MB | after a kill 0816af9d puts the files back, e0abca6 does not; edits of the user stay; nothing worse |
| `old_times` u | new file times of a slot (#966) for `make`, `find -newer`, links, submodules, 3000 files | fixed for every kind |
| `slot_leftovers` u | read-only folders, `.git/*.lock`, a nested repository, an invalid HEAD reflog in the slot | 0816af9d passes, e0abca6 failed |
| `sha256_slot` | SHA-256 repository and `renewTimes` | `--isolate` fails on both (GitHub has no such repositories) |
| `index_v4` u | index version 4 and split index with `renewTimes` | the slot is not reused, new text of the note |
| `tmp_mode` u | private temp folder: `TMPDIR` 0700, 1777, a link, missing | other error text only |
| `tags_in_steps`, `repo_state` u, `config_token` | warnings about tags and about a changed repository; tokens in `.git/config` | new warnings; tokens are not shown |
| `called_names`, `upgrade_names`, `same_names`, `ctx_events` | new names of called matrix legs (#886), `github.job` (#918): `--failed`, `--rerun`, `--job`, `logs`, the cache, a run record of the other build | better: e0abca6 reports a failed called leg as `success:cached` after `--failed` (#908), 0816af9d runs it |
| `cache_paths` u | broken links and link cycles (#947) in cache paths | left out as documented |
| `art_edges`, `special_upload` u | raw artifacts (#951), pipes and sockets in an upload | better: e0abca6 hung on a named pipe |
| `results_curl` | the artifact service for `curl` in a run step | works, was 401 |
| `matcher_mix` | broken, huge and foreign matcher files (#927, #928, #704) | 0816af9d reads them, e0abca6 crashed |
| `bg_runs` u | background steps with failures, `wait`, cancel, skipped steps | the `Wait` step and skipped steps are listed |
| `load_errors` | actions that do not load, also as background steps and in `if: false` | the job fails with the reason |
| `huge_line`, `output_fuzz` | lines over 64 KiB, secrets across a cut, commands with escapes, two streams | the count of cut lines; 0816af9d masks a little more text after a secret (a built-in pattern after `***`), never less |
| `small_limits` | full or read-only temp, cache, home and repository; 64 open files | same results; the journal shows in the counts |
| `prepush_again` | `git push` in a step, whose hook starts lci | the nested run is left out |
| `checkout_states` | `origin/*` from the remote branches (#976): 14 refs, detached HEAD, tags, unpushed branches, first and second run | the refs of GitHub; no new failure |
| `submod_token` u | submodules get the token of the checkout (#893), two checkouts, a reused slot | 8 credential lines during the job (was 5), none after it on both |

### The same on both builds

| case | guess |
|---|---|
| `sparse_slot` u, `dirty_make` u, `slot_upgrade` u, `readonly_repo` u, `umask_modes` u, `user_umask` u | slot reuse: sparse to full, uncommitted edits next to generated files, a slot of the other build, a read-only repository, umask 077, 027, 002 |
| `many_files`, `many_refs`, `branch_names`, `no_commit_or_detached`, `alternates_partial` u | 20000 files, 3000 refs, odd names, no commit, partial clones and alternates |
| `gone_remote`, `odd_origin`, `silent_net` | the tag check: remote is gone, not called origin, asks a question, never answers (5 s more on both), refuses |
| `git_configs` | 46 settings in `~/.gitconfig` |
| `two_isolated`, `two_versions`, `nested_same_repo` | two lci in one repository, also of two builds; lci inside a step |
| `cancel_reruns`, `bg_signal`, `kill_left` | Ctrl-C at five moments, then `--failed` and a plain run; which processes live on after KILL, TERM, HUP |
| `deep_expr`, `big_matrix`, `empty_values`, `call_secrets` | long and nested expressions, 120 to 250 legs, empty inputs, outputs that hold a secret in called jobs |
| `shim_timeout`, `sockets_paths`, `raw_then_zip`, `upgrade_artifacts`, `uploads_500`, `two_streams_end` | artifact and output code with timeouts, long paths, old state, 520 uploads |
| `cfg_modes` u, `cache_upgrade`, `workflow_edit_cache`, `second_checkout_mix`, `docker_legs` | `reuse:`, `actions_cache: persist` (also written by the other build), edits of a workflow, two checkouts, container legs |

In the harness an exit with a usage or configuration error on both builds now shows as "a test of nothing?". That check found four cases that
had passed for this reason (`output_fuzz`, `submod_token`, `cfg_modes`, `called_names`); they were repaired and run again.
@REST@
