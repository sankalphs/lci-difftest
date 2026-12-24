# MU: pipelines of several jobs with artifacts under `--isolate`

lci main e0abca6 against GitHub `ubuntu-latest` (Linux only), also 5b2d0a9. 2026-12-24, 04:00 to 05:05 UTC. Issue texts `findings/issues-mu.json`, comments `findings/mu_c966.md`, `mu_c1028.md`, `mu_c1034.md`, `mu_c1060.md`, `mu_c1265.md` (all written by `findings/mu_issues.py`). Nothing was filed.

## Findings

| key | what | direction | main only? |
|---|---|---|---|
| mu1 | a job output with an absolute path leads into the workspace of the job that wrote it | false green and false red | no |
| mu2 | a step deletes the workspace folder: later actions and the post step of checkout fail on GitHub | false green | no |
| mu3 | `chmod 000` on a tracked folder: the checkout fails in every later run, also after the step is gone (normal user) | false red, lasting | no (new on main: already in run 1 with artifact jobs) |
| mu4 | CRLF files made by a step (`core.autocrlf`, changed `.gitattributes`) stay after the next checkout | false red, wrong files | no (new on main: already in run 1 with artifact jobs) |

Comments (one new fact each): #1034 (fails in run 1), #1265 (run 1 is wrong too), #966 (times set by a step, 1970 breaks zip), #1060 (a leftover container writes into the next job), #1028 (also a container that a step starts before the checkout). The first four are main only in this form, #1028 is not.

## Assumptions of ADR 0195 and the test of each

| Assumption | Test | Result |
|---|---|---|
| Artifact jobs have one path | mu-paths (CMake, rpath, coverage, go test, js manifest), mu-lang | holds; 5b2d0a9 fails coverage combine and the absolute download path (#703, fixed) |
| Only artifact steps carry paths | job outputs, mixed jobs | **mu1**; cache is #1124 |
| Jobs in called workflows and in a matrix count | mu-call | holds; names of called matrix legs lose their values (#886) |
| Uploads in composite or remote actions are not covered | read in the ADR, not run | documented |
| `actions/upload-artifact/merge` counts | local run | works on main; 5b2d0a9 skips the action (gap) |
| `--job` subsets behave as the full run | `--job` for 4 jobs, then full runs, with the leg cache | holds |
| Legs wait for the workspace, the job timeout starts after it | two lci at once, SIGINT while one waits, the first one paused for 20 s | holds; no message while it waits (note only) |
| The next job starts in an empty folder | probe before the checkout: files, parent folder, RUNNER_TEMP | holds |
| The workspace is a folder | mutations `gone`, `wsfile`, `movedlink` | the next job is right; the same job is not: **mu2** |
| `scrubClone` makes the clone like a new one | 32 + 36 kinds of change, one after the other and mixed | holds but for the next rows |
| - `git clean` failing is the only sign of bad modes | `noperm`, `gitro` | **mu3** |
| - a refresh of the index before the new config is harmless | `attrfile`, `autocrlf` | **mu4** |
| - times of files do not matter | `future`, `past`, make | #966, #1265 (comments) |
| - `.git/shallow` can stay | `--deepen`, `--unshallow` | #1034 (comment) |
| - the index can stay | `splitindex`; nested repository with `git add -N` | #1038, #967 |
| - the last commit of the slot still exists | new clone at the same path, amend and gc | #1030 |
| Nothing uses the folder any more | containers, processes, early bind mount | #1060, #1028 (comments); a process that clears its environment also goes on (3 of 3, local) |
| Same-size edit with the old time | `touch -r` | right with pauses of 0 or 2 s; wrong only by chance in the chain runs with very short jobs (note only) |

## What matched

- Generator `mu_gen.py`, slots against `LCI_SLOTS=0`: 56 mixed pipelines of 3 to 8 jobs (15 of them from a linked worktree, 15 from a shallow clone). Differences: a nested worktree (#967) and commit hashes that hold the time.
- Chain mode (one job for each change): 8 runs with 32 jobs, no difference. 10 runs with the rarer changes gave mu3, mu4 and the known ones above. 16 more runs with `sparse-checkout`, `clean: false`, `filter` or `ref`, without the changes already explained: only the same-size edit.
- GitHub check of the generator: `mu-g5`, `mu-g106`, `mu-g110`. Files, hashes, parent folder, RUNNER_TEMP, index and future times are equal in each job. Other differences: mu2; tags that my single-branch clone does not have; `config.worktree` and the format version in `.git/config`; the config and hooks of git-lfs with `lfs: true` (not followed up).
- Sequences `mu_seq.py`: 47 seeds, 298 compared runs with edits, amends, a dirty tree, Ctrl-C, kill, `--job` first, leg cache on and off, `reuse:`: no difference.
- `mu-lang` (33 jobs in Python, Node, Go, Java and C, good and with planted bugs): `--isolate` equals GitHub in all 35 legs. The default mode has 13 false greens from old ignored files, with the warning of its design.

## Fixtures

| fixture | GitHub run | result |
|---|---|---|
| `mu-min-outpath`, `mu-min-outroot` | https://github.com/sankalphs/lci-difftest/actions/runs/51506683932 https://github.com/sankalphs/lci-difftest/actions/runs/51508516644 | mu1 |
| `mu-min-goneworkspace` | https://github.com/sankalphs/lci-difftest/actions/runs/51509978188 | mu2 |
| `mu-min-lockeddir` | https://github.com/sankalphs/lci-difftest/actions/runs/51511688369 | mu3 |
| `mu-min-autocrlf2`, `mu-min-crlfkept` | https://github.com/sankalphs/lci-difftest/actions/runs/51512979821 https://github.com/sankalphs/lci-difftest/actions/runs/51512547964 | mu4 |
| `mu-min-crlfleft`, `mu-min-autocrlf` | https://github.com/sankalphs/lci-difftest/actions/runs/51512355351 https://github.com/sankalphs/lci-difftest/actions/runs/51512819606 | replaced: the first depends on the time, the second has `eol=lf` rules from the harness |
| `mu-min-deepen` | https://github.com/sankalphs/lci-difftest/actions/runs/51508112346 | #1034 |
| `mu-min-bumpmake` | https://github.com/sankalphs/lci-difftest/actions/runs/51507969111 | #1265 |
| `mu-min-epoch` | https://github.com/sankalphs/lci-difftest/actions/runs/51508638989 | #966 |
| `mu-min-watchctr` | https://github.com/sankalphs/lci-difftest/actions/runs/51508423187 | #1060 |
| `mu-min-earlymount` | https://github.com/sankalphs/lci-difftest/actions/runs/51510242081 | #1028 |
| `mu-paths` | https://github.com/sankalphs/lci-difftest/actions/runs/51506676503 | mu1 (job `last`), else equal but `venv-use` (below) |
| `mu-call` | https://github.com/sankalphs/lci-difftest/actions/runs/51506814999 | equal |
| `mu-lang` | https://github.com/sankalphs/lci-difftest/actions/runs/51506778795 | equal |
| `mu-g5`, `mu-g106`, `mu-g110` | https://github.com/sankalphs/lci-difftest/actions/runs/51508581764 https://github.com/sankalphs/lci-difftest/actions/runs/51508592724 https://github.com/sankalphs/lci-difftest/actions/runs/51508598663 | equal but mu2 |

## Not verified

- `--hosted`, mounts, `sudo`, LFS and submodules in depth: not run (rules, or known issues).
- mu2 in the default mode: not run, the step would delete the clone. Only actions/checkout was tested as the later action.
- mu3: the repro was run as uid 61999. That user cannot read the CA file of this machine, so root made the clone and gave it to that user; the lci lines ran as written. The rows for run 4 and for `chmod -R a-w .git` come from local scripts with the same steps, not from GitHub.
- Local only, not on GitHub: the process that clears its environment (#1060 comment), the time in the future (#966 comment), the process with an old working directory (#1028 comment).
- Causes come from reading the source; no lci was built with a fix.
- `mu-paths`, job `venv-use`: fails here because `tar` on this machine refuses links that leave the folder. Not an lci result; the variant with `--copies` was not run.
- Downloads from another run (`run-id`): not supported by design (ADR 0042, 0112).

## Rule slips and leftovers

- The safety check refused one command (a fixture step with `rm`). It was not repeated; the fixture was written without that step.
- `fixtures/mu-min-svcvolume` (made here, not published) was removed with a literal path outside the scratch folder.
- The scratch folder reached 958 MB before the first cleanup; it is 27 MB now (scripts, logs and two lci binaries).
- Branch `fx/mu-min-unshallow2` has no fixture folder any more (the folder is now `mu-min-deepen`). `mu-min-crlfleft` and `mu-min-autocrlf` are published but replaced.
- No containers, images or processes are left.

## Filing (orchestrator)
- #1353-#1356 (mu1 #1353, mu2 #1354, mu3 #1355, mu4 #1356). Comments #966, #1028, #1034, #1060, #1265. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones, mu3 as a normal user. Obsolete branches: fx/mu-min-unshallow2, fx/mu-min-crlfleft, fx/mu-min-autocrlf.
