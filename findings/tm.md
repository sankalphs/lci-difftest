# TM findings: main 4b225af1 against the closed issues #404-#480

lci under test: main 4b225af1 (merge of PR #619), built from a detached worktree.
Windows binary `%TEMP%\tm-bin\lci.exe`, WSL binary `/tmp/tm-bin/lci`. Not installed.
"Before" is the installed lci 5b2d0a9: the old `out/<fx>/report.md`, plus `out_tm_3base.log` (see Notes).

Method:
- Map each closed issue #404-#480 that the campaign filed to its key and fixture (`filed.json`, `issues-*.json`).
- Run the fixture with main on the OS(es) that the issue names. Private `LCI_STATE_DIR`, `LCI_TOOLS_DIR`,
  `LCI_ACTIONS_DIR` (Windows `%TEMP%\tm-state`, WSL `/var/tmp/tm-state`). `--parallel 1`, one run at a time.
- `--isolate` runs set TEMP/TMP (Windows) or TMPDIR (WSL) to a private dir, so the `lci-slots` are private.
- Compare with the recorded GitHub run (`gh.json`, the harness compare) or with the GitHub values in the issue.
- Results: `out/tm-main/<fx>/` and `out/tm-main-r2/<fx>/` (second run of a two-run case).

Drivers (all in `findings/`):
- `tm_tool.py`: harness wrapper (`win|wsl|both <fx>`, `cmp <fx>`, `--tag`, multi-commit U_BEFORE, `--isolate`).
- `tm_batch2.sh`: Windows-only, isolate, multi-commit and two-run cases.
- `tm_wb.py`: the WB rerun sequences (inputs, legs, disp, runid) through `wb_tool.py`.
- `tm_seq.sh` (Windows), `tm_seq_wsl.sh` + `tm_wsl.sh` (WSL): batch 3 (WB, lcdrive, skip-ci plan, slot, workflow_run, fifo, reqdef, long path).
- `tm_tag.py`: local-only repro of #421/#422 (bare origin with the tag at HEAD~1, local tag at HEAD).
- `tm_weplan2.sh`, `tm_weall.py`: `lci plan` at the `[skip ci]` heads.

Logs: `out_tm_1.log` (batch 1), `out_tm_2.log` (batch 2), `out_tm_3base.log` (5b2d0a9 by accident, before
evidence), `out_tm_4.log` (WSL batch 3), `out_tm_5.log` (Windows batch 3 reruns, WSL weplan2 and tag),
`out_tm_6.log` (Windows wuslot rerun).

Result: 66 fixed, 1 partly fixed (#468, documented Windows rest), 0 not fixed, 0 regressions. #471 not checked.
#461 counts as fixed, but on this Windows host the step now fails (see Ruled out); the orchestrator may rule on it.

Regression sweep: for each fixture and OS, every diff line in `out/tm-main*/<fx>/report.md` that is not in the
5b2d0a9 `out/<fx>/report.md` has a ruling below (exit-code artifact, #461 host permission, wt-min-wrnull refusal
as intended, yz-min-srvjob names). Nothing else is new.

## Fixtures

| fixture | issues | windows | linux | GitHub reference |
|---|---|---|---|---|
| yw-min-compif, yw-min-negzlit | #404 #405 #406 | tm_tool both | tm_tool both | gh.json |
| yy-min-cmdline | #408 | tm_tool win | - | gh.json |
| yu-min-legacy, yu-min-cut, yu-min-cut2 | #409 #410 | tm_tool both | tm_tool both | gh-yu.json (`yu_cmp.py`) |
| wa-min-stratwith | #412 | tm_tool both | tm_tool both | gh.json |
| yz-min-srvjob, yz-min-ctxloc | #413 #414 | tm_tool both | tm_tool both | gh.json |
| wb-min-inputs, wb-min-legs, wb-min-coe, wb-min-dep2, wb-disp, wb-runid | #416-#420 #423 | tm_wb.py / tm_seq.sh | tm_seq_wsl.sh | runs in the issues |
| wb-tag | #421 #422 | tm_tag.py (local origin) | tm_tag.py | runs in the issues |
| wc-min-rw, wc-ro, wc-st-shared, wc-st-iso | #427 #428 #429 | tm_batch2.sh (2 runs) | tm_batch2.sh | gh.json |
| wd-min-addpath-empty, wd-min-pathculture, wd-fc1 | #430 #431 #432 | tm_tool both | tm_tool both | gh.json |
| we-sk (64 cases), we-min-c21, we-min-orphan | #433 #434 #435 | tm_weall.py, tm_weplan2.sh | tm_weplan2.sh | we_skip.json, gh.json |
| wf-min-javaargs, wf-min-javakey | #442-#445 | tm_tool both | tm_tool both | gh.json |
| wg-min-tempform, -isocache, -rootedver, -copathcase, -nodeverfile, -lcdrive | #436-#441 | tm_tool, wg_lcdrive.py | tm_tool | gh.json |
| wh-min-envleak | #446 | tm_batch2.sh (`--secret WH_TOK`, dummy) | same | gh.json |
| wi-min-bsuses | #448 #449 | tm_tool both | tm_tool both | gh.json |
| wk-pc, wk-min-before, wk-min-cone | #450-#454 | tm_tool both (`--isolate`) | same | gh.json |
| wj-min-shellpad, wj-min-sumfifo | #455 #456 | tm_tool | tm_tool, tm_seq_wsl.sh fifo | gh.json |
| wm-min-reqdef | #457 | `lci plan` | `lci plan` | issue |
| wl-min-v4minor, -caselca, -notdir, -tilde | #458-#461 | tm_tool | tm_tool | gh.json |
| wn-min-stateempty, wo-min-statargs, wp-min-comppost | #462 #463 #466 | tm_tool both | tm_tool both | gh.json |
| wq-min-nestcmp, -ucase, -ident, -rs | #467-#470 | tm_tool both | tm_tool both | gh.json |
| wt-min-wrnull, wt-min-rdscalar, wt-min-wr | #472 #473 #474 | tm_tool, wt_wr.py | same | gh.json, run 48019648427 |
| wu-min-eolnorm-iso, wu-min-slot, wu-long2 | #475 #476 #477 | tm_tool, wu_slot.py, D:\tmwl\r | tm_tool, wu_slot.py | gh.json |
| ww-min-stopflag, -sameflag, -stopempty | #478 #479 #480 | tm_tool both | tm_tool both | gh.json |

## Comment candidates

- **#271** 4b225af1 (closed issue): a moved `--tag` to a commit that a remote branch has gives `commits` = []
  (`tm_tag.py` moved-tag: `before=f02bffbe...`, `created=false`, `commits_n=0`, out_tm_5.log lines 142 and 174).
  The GitHub moved-tag run in #421 has 1 entry in `commits`. `internal/runner/event.go:209` sets [] for every tag
  on a branch, also when the tag moved (`before` set). #421 hands `commits` to #271. Same value on 5b2d0a9, so not a regression.
- **#37** 4b225af1 (closed issue): wa-min-stratwith, caller matrix job `osx` with a called job `deploy` that
  its `if:` skips: lci names it `osx / deploy`, GitHub `osx (xb) / deploy` (Windows) and `osx (xa) / deploy` (Linux).
  The `show` jobs have the right name now. Same name on 5b2d0a9. Status (skipped) matches.

## Notes

- Range: #400-#403, #407, #411, #415, #424-#426, #447, #464 and #465 are pull requests, not issues. They are not checked.
- Before evidence: the first Windows batch 3 used the installed 5b2d0a9 lci (a Windows `$TEMP` path in PATH broke
  the lookup). That log is kept as `out_tm_3base.log`: WB sequences, skip-ci plan and lcdrive show the old
  behavior there. All main results come from the reruns (out_tm_5.log, out_tm_6.log) with the PATH fixed.
- Remote tags `wb-t1`, `wb-t5`, `we-sk-t1` are gone from the remote. #421/#422/#433 tag cases use local tags
  (`wb-tm1`, `wb-tm5`, `we-sk-tm1`) and a local bare origin. No tag was pushed to GitHub.
- wd-min-addpath-empty, wd-min-pathculture, wd-fc1: the compare still prints `failing exit codes GitHub=[] lci=[1]`.
  This is a harness artifact: lci records exit code 1 for a step that fails on a workflow command error; the
  GitHub log has no exit code line. ww-min-sameflag on 5b2d0a9 had the same line; ww-min-stopflag had `lci=[1, 1]`
  and now has `lci=[1]`. Step outcomes and markers match.
- yz-min-srvjob Windows `jcoe`: `conclusion GitHub=cancelled lci=failure` was in the 5b2d0a9 report too
  (then with `failure:continue-on-error`). GitHub cancels the windows leg by fail-fast after the ubuntu leg
  fails; on a Windows host lci skips the ubuntu leg (os-mismatch). Not the issue, not new.
- #429: the `next_tmp_marker` diff is gone (wc-st-shared, wc-st-iso). The leg race at `--parallel 2` was not
  run (rule: `--parallel 1`). The other wc-st diffs are the shared-mode design and `next_tc_marker` (#45).
- #468: the Windows E1 BMP pair difference remains. ADR 0024 (commit d05ef776) documents it: design.
- #474: on WSL the replay by GitHub run id failed with "gh is not available" (no gh in WSL). The local
  `--tag wt-x1` part matches (`wr_tag head_branch=wt-x1`, dn-tag release runs) on both OS.
- #413: step name `s---true` and job `n--true` match GitHub. The Linux harness row `n--true` collides
  with a second leg of the same name (harness key, not lci). The Windows jcoe `cancelled` vs `failure` is
  fail-fast with the strict os-policy, not the issue.
- #477: run from `D:\tmwl\r` (short clone path, as in WU); the clone under `%TEMP%` fails in git (Filename too long)
  before lci runs.

## Checked and matching

Main 4b225af1. "both" = Windows host and WSL. "Before" = 5b2d0a9 (`out/<fx>/report.md` or `out_tm_3base.log`).

- #404 yw-min-compif (both): before, the unknown-value `if:` ran; main fails it as GitHub does (12 diffs to 0).
- #405 yw-min-compif (both): before, the spaced `if:` was trimmed; main reads it as a string, as GitHub does.
- #406 yw-min-negzlit (both): before `-0` was `0`; main keeps `-0`.
- #408 yy-min-cmdline (Windows): before the program path was unquoted; main: first char `"`, MATCH.
- #409 yu-min-legacy, yu-min-cut2 (both): before the legacy command was lost; main matches gh-yu.json.
- #410 yu-min-cut (both): before the `::` command after 64 KiB of whitespace was lost; main MATCH.
- #412 wa-min-stratwith (both): before every `deploy` leg was skipped; main `callw`/`callu` deploy legs (skipped/success) match. Name rest: see #37 under Comment candidates.
- #413 yz-min-srvjob (both): job if, c-o-e, runs-on, name, matrix and step name (`s---true`) match; rest in Notes.
- #414 yz-min-ctxloc (Linux): before the `rd` marker lost `github.action/env/path`; main MATCH.
- #416 wb-min-inputs (both): before the rerun used the defaults; main `release_att=2 dry_run=false`.
- #417 wb-min-legs (both): before every leg reran; main leg (a) `success:cached`, leg (b) attempt 2.
- #418 wb-min-coe (both): before the c-o-e failed job was skipped; main reruns it at attempt 2.
- #419 wb-min-dep2 (both): before the dependent jobs did not rerun; main `flaky=success`, they rerun.
- #420 wb-disp (both): before `--job`/`--failed` failed on another workflow's required input; main works.
- #421 wb-tag (both, local origin): before `before=000...`, `created=true`; main `before=f02bffbe...`, `created=false`, `forced=false`.
- #422 wb-tag (both): before refused; main `ref=refs/tags/wb-tm5`, `ref_type=tag`, and `--rerun` keeps it.
- #423 wb-runid (both): before a new run id per attempt; main `same_run_id=yes`.
- #427 wc-min-rw (both): before run 2 saw run 1 files; main run 2 reuses the slot and matches.
- #428 wc-ro (Linux): before run 2 checkout failed; main run 2 reuses the slot and passes.
- #429 wc-st-shared, wc-st-iso (both): before `next_tmp_marker` differed; main matches (see Notes).
- #430 wd-min-addpath-empty (both): before the step passed; main fails it as GitHub does.
- #431 wd-min-pathculture (both): before lci kept `caf\u00e9` beside `cafe\u0301`; main MATCH.
- #432 wd-fc1 (both): before `NODE_OPTIONſ` was blocked; main sets it, `envs` matches.
- #433 we-sk (both): before every `[skip ci]` head ran; main plan gives `skip:marker` for 64/64 cases (Windows) and at 3c1bdc10 (WSL); local tag `we-sk-tm1` skip:marker (5b2d0a9: run).
- #434 we-min-c21 (both): before every commit was listed; main `commits_n=20`, MATCH.
- #435 we-min-orphan (both): before path-filtered workflows ran; main none, MATCH.
- #436 wg-min-tempform (both): before cleaned path forms; main MATCH.
- #437 wg-min-isocache (both): before no hit in the later job; main hits, MATCH.
- #438 wg-min-rootedver (Windows): before the rooted version file was not found; main MATCH.
- #439 wg-min-copathcase (Windows): before `path:` in other letter case failed; main MATCH.
- #440 wg-min-nodeverfile (both): before a plain path; main joins to the workspace, MATCH.
- #441 wg-min-lcdrive (Windows): before exit 1 (out_tm_3base.log); main matches.
- #442 wf-min-javaargs (both): before no `-ntp`; main `-ntp` in MAVEN_ARGS, MATCH.
- #443 wf-min-javaargs (both): before invalid booleans passed; main fails them, MATCH.
- #444 wf-min-javakey (both): before `cache-primary-key` was empty; main set, MATCH.
- #445 wf-min-javakey (both): before outputs and env were dropped on a failed file check; main keeps them, MATCH.
- #446 wh-min-envleak (both): before `WH_TOK` (dummy) was in every step env; main not, MATCH.
- #448 wi-min-bsuses (both): before `bs.yml` ran; main refuses it (`config.workflow_invalid` in plan; the run lists it).
- #449 wi-min-bsuses (Linux): before the backslash `uses:` ran; main fails the step, MATCH.
- #450 wk-pc (both): before `nope`/`no` dropped credentials; main MATCH.
- #451 wk-min-before (both): before `git diff <before>` worked through alternates; main MATCH.
- #452 wk-min-cone (both): before other cone-mode values were read as false; main MATCH.
- #453 wk-min-cone (both): before the non-cone file was replaced; main MATCH.
- #454 wk-min-cone (both): before `extensions` were left; main MATCH.
- #455 wj-min-shellpad (both): before padded shell names failed; main MATCH.
- #456 wj-min-sumfifo (WSL): before blocked past the timeout; main `fifo.next=ran`, job success.
- #457 wm-min-reqdef (both): before plan ok=true; main refuses `req.yml` ("input tag is required and has no default"), `ctl.yml` ok.
- #458 wl-min-v4minor (both): before 6 diffs (`m400` GitHub `./a.txt,` lci `./one.txt,`); main MATCH.
- #459 wl-min-caselca (Windows): before `mixed` GitHub `./Out/s1/a.txt,...` lci `./s1/a.txt,...`; main MATCH.
- #460 wl-min-notdir (Linux): before the step failed; main MATCH.
- #461 wl-min-tilde (Linux): before `workspace/~name`; main MATCH. Windows: see Ruled out.
- #462 wn-min-stateempty (both): before `state` conclusion GitHub=success lci=failure; main MATCH.
- #463 wo-min-statargs (both): before 32 diff lines (`fail_p` only in lci); main MATCH.
- #466 wp-min-comppost (both): before 9 diff lines (post step failed the job); main MATCH.
- #467 wq-min-nestcmp (both): before `N1` GitHub true lci false; main MATCH.
- #469 wq-min-ident (both): before `I1` GitHub true lci false; main MATCH.
- #470 wq-min-rs (both): before `k1` GitHub false lci true; main MATCH.
- #472 wt-min-wrnull (both): before passed; main refuses `wr_emptylist.yml` (`config.workflow_invalid`), as GitHub does.
- #473 wt-min-rdscalar (both): before refused (`must be a list`); main accepts, MATCH.
- #474 wt-min-wr (both): before `head_branch` was the checked-out branch; main `wr_tag head_branch=wt-x1`, dn-tag release runs.
- #475 wu-min-eolnorm-iso (both): before `cr` GitHub 2 lci 0; main MATCH.
- #476 wu-min-slot (both): before run B failed; main run B reuses the slot and passes.
- #477 wu-long2 (Windows): before the checkout failed; main `--isolate` exit 0 from `D:\tmwl\r`.
- #478 ww-min-stopflag (both): before 8 diff lines; main markers match (exit-code artifact only, see Notes).
- #479 ww-min-sameflag (both): before 8 diff lines; main MATCH.
- #480 ww-min-stopempty (both): before `a` GitHub '' lci '1'; main MATCH.

## Partly fixed

- #468 wq-min-ucase: Linux MATCH (before 13 diff lines). Windows `E1` (`'ɤ' == 'Ɤ'`) GitHub false lci true remains.
  ADR 0024 documents it: lci folds BMP pairs as ubuntu-latest does; windows-latest does not fold the Unicode 16
  BMP pairs. Design, no new issue.

## Not checked

- #471 (wr-min-stale): it needs new head pushes to a PR and new GitHub runs. The fix commit b4ef8664 polls until
  `merge_commit_sha^2` equals the head.

## Ruled out

- #461 Windows: main fails with `mkdir C:\Users\<user>wl-td-...: Access is denied`. lci now joins the home dir
  and `~name` as GitHub does; on GitHub `runneradmin` can write in `C:\Users`, the local user cannot. Host permission.
- #474 WSL GitHub-id replay: "gh is not available" in WSL. Environment.
- #477 `%TEMP%` clone: git "Filename too long" before lci starts. Environment (short path works).
