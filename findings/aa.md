# AA: what batch 14 changed (0816af9d)

lci main 0816af9d (merge of batch 14) next to 8d724e65 (batch 13), e0abca6 and 5b2d0a9, one Linux host (Ubuntu 24.04, user root), 2026-12-24.
Issues: `issues-aa.json` (aa1, aa2, aa3). What is left of closed issues: `aa_c867.md`, `aa_c873.md` (also for #874), `aa_c920.md`, `aa_c921.md`, `aa_c950.md`, `aa_c951.md`, `aa_c976.md`.

Short answer: the fix of #873 brings two new faults. aa3: a local action that is made in the job (or comes with checkout `path:`) and has no `shell:`, `main:` or `image:` failed in every older build and is now skipped, job green. aa1: a repository action whose step `if:` reads `vars` or `needs`, which lci refuses by mistake, was a gap and now fails the job. For the other 17 fixes no right result was found that is now wrong, but for the `--single-branch` effect of #976 that ADR 0217 names. 10 fixes are complete, 8 are done in part. The rest that can hide a red job in normal use is #867.

## The 18 fixes

| issue | verdict | attacked with; what is left |
|---|---|---|
| #866 | complete | `aa-bgenv` (https://github.com/sankalphs/lci-difftest/actions/runs/51611617560): env, path and outputs of background composite, node and docker steps, nested, with errors: equal |
| #867 | **in part** | `aa-bgfail` (https://github.com/sankalphs/lci-difftest/actions/runs/51611625502, 17 jobs) and `aa-bgwith` (https://github.com/sankalphs/lci-difftest/actions/runs/51619022386: bad `with:` of composite, node, cache, checkout, upload and docker steps, with and without `continue-on-error`): equal. Left: a composite action with an early error and a later `if: always()` step (`aa_c867.md`, false green). Job `with` of `pb-min-experr` is no evidence in the default mode: `path:` of checkout is a gap there. With `--isolate` it is equal |
| #868 | complete | `aa-bgcancel` (https://github.com/sankalphs/lci-difftest/actions/runs/51611631784): time limit with mixed, nested and queued steps, `pb-min-always`, `pq-cancel` with `--parallel 8`. No timing case was run 3 times except the cache one. Step lists differ only by the known extra line "Wait for all background steps" (#872) and steps that never ran |
| #873 | **in part, with two new faults**: aa1, aa3 | 137 forms of an action.yml (https://github.com/sankalphs/lci-difftest/actions/runs/51610939473); `aa-setup` (https://github.com/sankalphs/lci-difftest/actions/runs/51611085613: job `continue-on-error`, matrix fail-fast, needs outputs, called workflow); skipped jobs, no network, leg cache, `--failed`, `--hosted`. Left: `uses:` without a ref under `if: false` (`aa_c873.md`). Files that GitHub loads and lci refuses now fail the job: aa1, whole `with:` expression (open #1046) |
| #874 | **in part** | as #873, one and two levels, local and remote. Known and open: a plain value with `:` in `{ }` (#884) |
| #875 | complete | `pc-min-coesetup`, `aa-setup` job `coe`, needs result and outputs |
| #917 | complete | `aa-order` (https://github.com/sankalphs/lci-difftest/actions/runs/51611093991): 36 expressions and matrix forms in the default mode, `--isolate`, `--hosted`, `--parallel 8`: equal. The comment case `na-min-keyorder` differs only by negative zero (#1313) |
| #918 | complete | `aa-srv` (https://github.com/sankalphs/lci-difftest/actions/runs/51612128917): 26 properties of `github`, call `with:`, secrets, outputs, environment, container. Left out by design: `actor_id`, `triggering_actor`, `repository_owner_id` are empty without the API. The `concurrency:` group of the issue needs two jobs at the same time: right with `--isolate` and with `--parallel 3` in the default mode, gap `concurrency-parallel-1` with one job at a time |
| #919 | complete | `aa-runname`, 38 files, each alone: equal but for `vars` and event data (ADR 0216: not decided in the plan) and a block comment in JSON (open, `issues-pg.json` pg2). A bad `run-name:` stops the whole run with exit 2 when other files are good. That is not a design of ADR 0216 and it goes against ADR 0135, but it is the open #1044, which has `run-name:` in its table; the fix only makes more values reach it. `--workflow ctrl.yml` runs the good file |
| #920 | **in part (low)** | `aa-len`, 18 files on both sides of the limit, text of two bytes a character. Left: a value that is one string literal (`aa_c920.md`) |
| #921 | **in part (low)** | `comp.yml` of `aa-len` (https://github.com/sankalphs/lci-difftest/actions/runs/51612163136). Left: one part or an `if:` over the limit, which ADR 0219 lists as not measured (`aa_c921.md`) |
| #930 | complete | `aa-ann` (https://github.com/sankalphs/lci-difftest/actions/runs/51612289993, 19 jobs: other repository, clone outside, links, nested clones, changed origin) and 12 kinds of origin (SSH, token, local path, none, worktree, subfolder) in two modes. The container job differs because its image has no git (#998) |
| #949 | complete | `mx-min-cachesave` with `--parallel 2`, 3 times in each of two modes (8d724e65: red in both modes); path over 4096 bytes; a save stopped by a file size limit: warning, no half entry, next run right; key errors stay as on GitHub. A file without read permission was not tested: the user is root |
| #950 | **in part (low)** | `aa-raw`, `aa-raw2` (https://github.com/sankalphs/lci-difftest/actions/runs/51613423564): patterns, merge, ids, names. Left: a zip with text before it, a `.zip` that is no zip, empty folders (`aa_c950.md`) |
| #951 | **in part (low)** | v4, v7, v8, merge v6; the raw mark stays with the leg cache and `run --failed`. Left: files of 1 to 3 bytes (`aa_c951.md`) |
| #952 | complete | `aa-rawow` (https://github.com/sankalphs/lci-difftest/actions/runs/51613429732): 4 jobs, `.txt` and `.zip`: equal. In `aa-raw` one overwrite of a new `.zip` got a 409 on GitHub, in the 4 jobs none did: looks like a delay of the service |
| #967 | complete | 42 left-overs x 4 changes of the commit, slot next to `LCI_SLOTS=0`: 168 pairs, 4 differ, all from a named pipe (open #1032). 108 pairs with a submodule: equal in status, files and submodule state. Both forms of the comment are right |
| #976 | **in part** (tags by design) | 12 kinds of clone. Branches are right when the clone has `origin/*`. Tags give a warning only (ADR 0217), so the three cases of the repro suite keep their old result: 976 has no `origin/*` ref in its clone, 976-c1 and 976-c2 are tags. `aa_c976.md` |

Newly right without being named: #870 and #959 by the change of #867 (`startBackground` returns only when the step has started, ended or waits for a slot, so the order is fixed); #1038 by #967 (`trackedPlaces` refuses a slot with a split index). Read from the code, not bisected.

## Sweep

`findings/aa_sweep.py`, stored results of 8d724e65 from child LP, stored GitHub results of `out/`.

| mode | fixtures done | with a raw difference | after removing slot names and run numbers | worse than 8d724e65 |
|---|---|---|---|---|
| `--isolate` | 1701 of 1703 (2 left out: too many jobs) | 114 | 36 | 1 (`mp-min-genbad` = aa3) |
| default | 90 of 1703 (time limit) | 0 | 0 | 0 |

The `--isolate` sweep ran in two parts: its own disk guard stopped it after 1211 fixtures (tool cache of 1.3 GB), and the rest ran with an empty tool cache. A raw difference counts when two runs of the new build have it and a new run of the old build has not. 16 more fixtures differed in one run only. 8 fixtures had a changed job or exit code in one run only; `f-min-py-pipcache-post` (red here, green on GitHub) was run 3 times on both builds and is red on both. The other 7 were not run again beyond the sweep: 5 have a concurrency, fail-fast, race or interrupted result, 1 is an error text with a random name, 1 (`nd-min-cachehome`) is in the list of differences.

The other 35 fixtures with a difference: jobs, names, orders, limits and artifacts that are now as on GitHub, the new `Failed to load` annotations, or texts and races that differ from run to run (`mk-min-samename`, `ma-min-socklen`, `zh-cache`, `nh-min-cachepath`). The sweep looks at stored fixtures only: it found aa3 because one stored job has that form. The default mode sample is small and says little.

## New warnings and texts

- Tag warning: not there when the tags are equal, for an annotated and a light tag with the same commit, for the tag of the event, without a remote, or with no answer. One network call per run, also when all legs come from the cache (ADR 0217 says so). A remote that hangs costs 5 s, also for a cached run of 0.1 s; no git process was left a few seconds later.
- A clone made with `--single-branch` has not all tags, so `fetch-depth: 0` gives the warning in each run until `git fetch origin --tags`. It is true, but it can be long-lived noise.
- `Failed to save`: did not appear in any stored fixture where 8d724e65 saved.

## Not verified

- A cached file without read permission (user is root), a full disk (only a file size limit).
- `ls-min-wipleak` with the real gitleaks; the branch `wip` was looked at with `git for-each-ref`.
- Windows and macOS parts of the fixes, the explicit lock release of the tool cache under load.
- The GitHub side of jobs `pat`, `onev4`, `merge` of `aa-raw` (time limit); `aa-raw2` has them in smaller jobs, 4 of them also ended at the limit.

## Filing (orchestrator)
- #1494-#1496 (aa1 #1494, aa2 #1495, aa3 #1496). Comments #867, #873, #920, #921, #950, #951, #976. All blocks repeated on 0816af9d, 8d724e65, e0abca6 and 5b2d0a9.
