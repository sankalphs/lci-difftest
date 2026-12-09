# TQ findings: fixes on main 4b225af1 for the closed issues #166-#232

lci: main `lci 0.0.0-20261209074303-4b225af1925b (4b225af1...)`, built from a detached worktree under `%TEMP%`
(Windows `lci.exe`, WSL `lci-linux`). Before = installed `lci 5b2d0a9` (Windows and WSL) and the old reports
`out/<fx>/report.md`.

Method:
- Scope: the issues #166-#232 of sankalphs/lci that this campaign filed. 64 are closed as completed; #204, #209 and
  #215 are open and not checked.
- Driver `findings/tq_tool.py` (a copy of `tn_tool.py`; multi-commit fixtures set `origin/<branch>` to the before
  commit with `harness/u_local.py`). Each run has private `LCI_STATE_DIR`, `LCI_TOOL_CACHE` and `LCI_ACTIONS_DIR`
  (`%TEMP%\tq-state`, `/var/tmp/tq-state`) and uses `--parallel 1` unless stated. Results: `out/tq-main[-tag]/<fx>/`
  (tags `p2`, `p3` = `--parallel 2`/`3`, `r2` = second run on the same state). GitHub = the recorded runs
  (`out/<fx>/gh.json`, `xi-gh.json`, `out/zt-events/`); no GitHub run was made again.
- Special drivers (one lci run at a time, except the two processes of #211): `tq_gate.sh` (#219-#225, local repos,
  only `lci run` and `lci status --json --local`), `tq_zo.sh` (#177), `tq_zt.py` (#185, #186), `tq_xi.py`
  (#226-#229), `tq_zu_cache.py` / `tq_zw_cache.py` (#187, #191, #193), `tq_xe.sh` (#210, WSL), `tq_xl.sh` +
  `tq_xl_wsl.sh` (#211).
- Logs: `findings/out_tq_b1.log` .. `out_tq_b4.log`, `out_tq_gate.log`, `out_tq_gate223.log`, `out_tq_zo_*.log`,
  `out_tq_zt*.log`/`.json`, `out_tq_xi_*.log`, `out_tq_zu.log` (main), `out_tq_zu_base.log` (5b2d0a9),
  `out_tq_zw.log`, `out_tq_zu_wsl.log`, `out_tq_zw_wsl.log`, `out_tq_xe_{main,base}.log`, `out_tq_xl_{main,base}.log`.
- Result: 64 closed issues in scope. 60 match GitHub, 1 partly fixed (#196, comment candidate), 0 not fixed,
  0 regressions, 3 not checked by rule (#188 needs `toJSON(github)`; #218 and #222 need `lci push`). #191 and #220
  count as fixed on their checked parts only. The gate probes (#219-#225) ran on the Windows host only; #177, #185
  and #186 ran on the Windows host with both legs (`--os-policy all`).

No regression of main was found, so this file has no numbered findings.

## Fixtures

- `fixtures/tq-task`: `fixtures/zw-task` without its `lint` job (that job reads `toJSON(github)`); `.lci.yml` has
  `task_cache` entries for `task.yml/sha` and `task.yml/plain`. Local only (no GitHub run), for the checkout part of
  #191 with `tq_zw_cache.py tqtask`.
- No new branches or tags on GitHub. Drivers (all in `findings/`): `tq_tool.py` (env `TQ_SUFFIX`, `TQ_FORCE`,
  `TQ_PARALLEL`, `TQ_SEED_WIN`, `TQ_SEED_WSL`), `tq_show.py`, `tq_oneplan.sh` (per-file `lci plan`, #167),
  `tq_gate.sh`, `tq_zo.sh`, `tq_zt.py`, `tq_xi.py`, `tq_zu_cache.py`, `tq_zw_cache.py` (new scenario `tqtask`),
  `tq_xe.sh`, `tq_xl.sh`, `tq_xl_wsl.sh` (WSL binary from env `TQ_WSL_LCI`), `tq_wslcache.sh` (a cache driver in WSL).

## Comment candidates

- **#196** (checked on main 4b225af1): partly fixed. Fixture `fx/zv-min-calledwf` (`r.yml` calls `called.yml` twice as `k1` and `k2`; `called.yml` has workflow-level `concurrency: {group: zv-mcw-${{ github.ref }}, cancel-in-progress: true}`). With `--parallel 3`, `k2 / inner` is `cancelled:concurrency` on both hosts, as GitHub. With `--parallel 1`, `k1` runs, then `k2` runs to the end: `k2 / inner` success, `inner=done`, exit 0, and `result.gaps` has no `concurrency` entry (only `runs-on:* skip:os-mismatch`). GitHub cancels `k2`. The #197 fix adds the `unsupported:concurrency-parallel-1` gap for job-level groups only; a workflow-level group of a called workflow used twice gets no gap. ADR 0113 says that with `--parallel 1` "workflow groups still do" wait and cancel, and its listed limits for calls are only a call with a matrix, nested calls and other lci processes; a call enters its group only when its first job is ready, so at `--parallel 1` the second call never meets the first. AGENTS.md suggests `--parallel 1` on small machines, so this is a silent green there.

## Notes

- Not checked (rule): #188 (its fixture reads `toJSON(github)`), the `toJSON(github)` part of #191, #218 and #222
  (they need `lci push`), and the `lci push` part of #220 (the run part is checked). No fake remote was used.
- #181: `uv.yml/v6-control` still has conclusion GitHub=failure, lci=success (also on 5b2d0a9, so not from the fix and
  not part of #181). Cause, from the GitHub log of job 146311443433: the step `Post Run astral-sh/setup-uv@v6` fails
  with `##[error]Cache path /home/runner/work/_temp/setup-uv-cache does not exist on disk` (v6 `enable-cache: auto` is
  on for a GitHub-hosted runner, and the job used no uv cache). lci has no post step for the setup-uv shim, so the job
  passes. Same class as the closed #57 (setup-python); #41 covers only `cache-hit`/`UV_CACHE_DIR`. No issue was
  found for it: a possible new issue (pre-existing, not a regression).
- #181 also: with the fix, `setup-uv@v5` makes `.venv` in the work tree, and the next job of the run sees it:
  `v6-control` gives `venv_dir=yes` (GitHub `no`, a fresh runner). This is the shared work tree of ADR 0040
  (`--isolate` avoids it); uv writes `.venv/.gitignore`, so `git status` stays clean and the guard is not affected.
- #216: with `--parallel 1` and `--parallel 2` the fail-fast leg `ff* (slow)` never starts (the slots go to `jt` and
  `ff* (fail)`, and `fail` fails at 20 s), so it is `cancelled:fail-fast` with no steps and `ff_cl` is missing. With
  `--parallel 3` all legs start and every marker matches. GitHub starts all legs at once. No gap is added for this
  slot effect (the #197 gap covers concurrency groups only). Unlike #196, the result is not a false green: the run
  still fails and the leg is cancelled on both sides; only its `always()` steps are missing below 3 slots.
- #223: the guard refuses, but the run result still says `parity.status: accepted` (`unaccepted: 0`) from the
  uncommitted `.lci.yml`. Only `lci status`/`post`/`push` give `guard.incomplete`. The fix commit 857f0e4c names
  only the guard, so this is as designed; a reader of `lci run --json` alone sees "accepted".
- #223 probe: the first form of the case (default `--os-policy`) substitutes the failing ubuntu job on Windows, so the
  run fails and the guard says `guard.run_failed`; the case was rerun with `--os-policy strict` (`out_tq_gate223.log`).
- #196 at `--parallel 3`: the cancelled call `k2` also cancels its other-OS leg (`k2 / inner (ubuntu-latest)` on
  Windows) as `cancelled:concurrency`, so that leg has no `skip:os-mismatch` gap. Harmless (the call is cancelled on
  GitHub too).
- #186: the `create` payload of run 47723426963 (branch `zt-prr`) gives `sha=35fa7f0` (the checked-out commit);
  GitHub `e5d6a434`, the commit of the new branch. The replay ran at `main` and `zt-prr` does not exist locally.
  ADR 0133 uses the work tree for `create`; `--tag` checks that a tag names the checked-out commit, but a branch
  `create` payload has no such check and no warning. Low; not filed (a harness limit of this probe).
- #185: the review payloads are now replayed as `pull_request_review` (ADR 0133); away from the merge commit lci
  refuses with `usage.flag_value` "the work tree is at 35fa7f0, not at its merge commit 250fe87".
- #210: on main the WSL leg on /mnt/c runs isolated (35ba22bc); no warning line was printed in this probe.
- The first `tq_zu_cache.py` run took `lci` from PATH and got the installed 5b2d0a9 (a Windows-form `%TEMP%` entry in
  the Git Bash PATH is not used). That log is kept as the before evidence (`out_tq_zu_base.log`); the main run is
  `out_tq_zu.log`.
- The first `tq_xl.sh` run made its WSL clone under `C:\tmp\tq-xl` (Git Bash maps `%TEMP%` to `/tmp`); it was deleted
  and the script fixed (`cygpath -m`).

## Checked and matching

- #166 (zk-min-svcimage): `services: {s: redis:7}` loads; the services job is unsupported with a gap (ADR 0002); other jobs match.
- #167 (zk-bad, per-file `lci plan`): s13/s12/s38 now line 7 with GitHub's column; s17 line 7; s01 line 8 col 9 (5b2d0a9: next line / steps key).
- #168 (zl-force2, Windows + Linux, before-commit set as in the push; `zl-ff2` is the fast-forward control that already matched): `f2_old.yml/j` no longer runs; jobs and conclusions match (5b2d0a9 ran `f2_old.yml/j`).
- #169 (zl-min-headfile, Windows + Linux): `h_none.yml/j` no longer runs; `hc_author`, `hc_msg`, `hc_tree` match (5b2d0a9: empty).
- #170 (zl-newsame, Windows + Linux): `ns_b.yml`, `ns_base.yml`, `ns_none.yml` no longer run; jobs match.
- #171 part 1 (zl-min-cls, Windows + Linux): the invalid `paths` patterns give 2 invalid workflow files, no jobs; `m_unicls.yml/j` no longer runs.
- #171 part 2 (zl-min-esc, Windows + Linux): `m_esc`, `m_escb` no longer run; only `m_plain` runs, as GitHub.
- #171 part 3 (zl-pat2, Windows + Linux): the 6 invalid patterns (`p_ascii_cls`, `p_clsesc`, `p_emptycls`, `p_qq`, `p_revrange`, `p_trailbs`) are invalid workflow files, no jobs, as GitHub.
- #172 (zl-newml2, Windows + Linux): `ml_r1.yml/j` now runs, as GitHub (5b2d0a9: missing).
- #173 (zp-min-call-secret-map): `token_len=19` as GitHub (5b2d0a9 0); only the harness `call` row remains.
- #174 (zp-min-mask-trim): `addmask_bare`, `secret_line_bare`, `out` match.
- #175 (zp-min-call-secret-mask): `printed=[***]`, `out` match.
- #176 (zp-min-unref-secret): `out_len=19` as GitHub (5b2d0a9 0). Log masking of the unread secret stays (ADR 0033/0034, issue design note).
- #177 (Windows host, both legs; zo-min-payload payloads, `--event-file`, bare repo with `refs/pull/21/head` and `/merge`, both legs): `synchronize` gives `sha=111e65a` (new merge), `pr_merge_sha=ac32478` (payload, old merge); `opened` gives `sha=ac32478`, `pr_merge_sha` empty; `ref=refs/pull/21/merge`, `ref_name=21/merge`, `head_ref`/`base_ref` as GitHub.
- #178 (zr-min-needsgap): gap `job:w.yml/test` `skip:needs-unsupported` (5b2d0a9: no gap).
- #179 (zr-min-ctrwin + guard probe): the Windows docker step gap is `step:w.yml/step/1`; with `accept_skips: [action:docker://alpine:3.20, runs-on:ubuntu-latest]` parity is `incomplete` and `lci status --local` gives `guard.incomplete` (5b2d0a9: accepted, guard null).
- #180 (zr-min-ctrmatrix): container/services per leg unsupported (leg names `a (alpine:3.20)`), gaps.
- #181 (zn-min-uv-v5-venv, Windows + Linux): `setup-uv@v5` with `python-version` makes and activates `.venv`: `venv_set=yes`, `venv_dir=yes`, `venv_name=.venv`, `o=pip:success imp:success` (5b2d0a9: no venv, failures). See Notes for `v6-control`.
- #182 (zq-min-call-with-twice): `s="x-"` as GitHub.
- #183 (zq-min-call-typed-runtime): `num` and `bool` call jobs fail, called jobs skipped (GitHub: both fail before any called job).
- #184 (zq-min-call-typed-runtime): `str` marker `"7"` as GitHub.
- #185 (Windows host, both legs; real `pull_request_review` payloads of runs 47723778066 and 47724237271, `--event-file`, work tree detached at the merge commits 250fe87 and b635609): only `zt-events.yml/dump` runs, `zt-pr.yml` does not; `event_name=pull_request_review`, `action` `submitted`/`edited`, `ref=refs/pull/24/merge`, `sha` = merge commit, empty `head_ref`/`base_ref`, as GitHub. At another commit lci refuses with `usage.flag_value` (not at the merge commit).
- #186 (Windows host, both legs; 25 real payloads in out/zt-events: create, delete, release, issues, issue_comment, label, milestone, pull_request_review; `--event-file`): all run `zt-events.yml/dump`; 24 of 25 match every marker. The other row is a harness limit (see Notes). `lci plan --json --event X` plans `zt-events.yml` for release (with `--tag`), create, delete, issues, issue_comment, label, milestone, pull_request_review; `watch` is `skip:event` (no such trigger); `--event release` without a tag is `usage.flag_value` asking for `--tag` (5b2d0a9: exit 2 for every one of these values).
- #187 (tq_zu_cache `pushrange`, Windows and WSL): after `origin/<branch>` is deleted (a new-branch push), run3 misses the leg cache and fails with `before_zero=true`, as `--no-cache` (5b2d0a9, same driver: run3 `success:cached`, a false pass). The tag part (tq_zw_cache `tagref`, Windows and WSL): B1 fails with `tags=broken`, as `--no-cache`.
- #189 (zs-min-strict-nogap): gaps `runs-on:macos-latest` / other OS `skip:os-mismatch` (5b2d0a9: none).
- #190 (zs-min-group): `runs-on: {group: nosuchgroup}` is skipped with gap `runs-on:group:nosuchgroup` (5b2d0a9: ran as a full match).
- #191 checkout part (Windows and WSL; fixture tq-task = zw-task without its toJSON(github) job, `task_cache` on): warning "task.yml/sha: off: step 1 checks out with an id"; on a second commit (README only, WIP message) `sha`, `usesha`, `plain` run again with `co_commit_set=true`, `needs_sha_is_head=true`. The toJSON(github) part is not checked (rule).
- #192 (zw-astate, Windows + Linux, two runs in a row on one state dir): `state_first=0`, `state_second=0`, `second` success in both runs (5b2d0a9: `state_second=1`, failure).
- #193 (tq_zw_cache `crlf` and `crlfattr`, Windows and WSL): after the CRLF change, B1 misses the cache and fails with `crlf=yes`, as `--no-cache` (5b2d0a9: `success:cached`).
- #194 (zv-min-runid): `e1.yml/j` no longer cancelled; markers match.
- #195 (zv-min-deadlock): `w.yml/x` and the `rj.yml` called job fail as on GitHub (5b2d0a9: success).
- #197 (zv-min-par1): gap `concurrency:p.yml/mx` `unsupported:concurrency-parallel-1` at `--parallel 1` (5b2d0a9: no gap).
- #198 (zy-min-pre-skip): pre/post order markers match (`pre:F,pre:G,pre:D,...`).
- #199 (zy-min-post-order): `A_post`, `B_post` match.
- #200 (zy-min-comp-post): one `Post Run ./.github/actions/comp` step, as GitHub.
- #201 (zz-min-artifact2): `b.yml/down` markers and conclusion match.
- #202 (xa-min-stepname-fail): step name `Run echo "check windows-latest"; exit 3` (evaluated), as GitHub.
- #203 (xa-min-annot, Windows `result.json`): job `a` keeps 50 annotations (`s3-e6..10`, `s3-w6..10` dropped), job `m` warning cut to 4096 chars.
- #205 (xb-min-perm): `config.workflow_invalid` "the nested job 'wu' is requesting 'contents: write', but is only allowed 'contents: read'" (GitHub startup_failure; 5b2d0a9 green).
- #206 (xb-min-refheads): `config.workflow_invalid` for `@refs/heads/xb-same` (GitHub fails the run before any job; 5b2d0a9 ran `plain`).
- #207 (xb-min-tojson-missing): `gh_nosuch`, `gh_jwsha`, `job_nosuch` = `null`.
- #208 (zx-min-devtty, Linux): `devtty_open=no`, `read_rc=1`, `read_outcome=success`.
- #210 (WSL, clone of fx/xe-min-noexec on /mnt/c, `core.filemode=false`, `build.sh` mode 100644): main runs the leg isolated and `./build.sh` fails with 126, as GitHub (5b2d0a9, same clone: shared work tree, `build.sh` success).
- #211 (one clone of fx/xe-min-crosslock on C:, Windows lci `--job win` and WSL lci `--job lin` on its /mnt/c path at once, default state dir `.git/lci`): main gives `win` 1796831994-004, then `lin` 1796832004-014 (one at a time, as GitHub run 47736288533). Control with 5b2d0a9 on both sides, same probe: both 1796832082-092 (at once).
- #212 (xd-min-cmpchain): `lt`, `gt`, `eq`, `ne`, `mix` and the `if: 3 > 2 > 1` step match.
- #213 (xd-min-hfoperand): `underscore`, `text`, `paren`, `half`, `big=1E+21`, `arr`, `arr_outcome` match; job success.
- #214 part 1 (xd-min-parenfilter, Windows + Linux): the parenthesized filter markers match.
- #214 part 2 (xd-min-rtparse, Windows + Linux): `hexbig.yml` and `trailcomma.yml` load; jobs `good`/`bad`/`skipped` match GitHub (5b2d0a9: `config.workflow_invalid` on `0x100000000`).
- #216 (xf-min-always-running, Windows + Linux, `--parallel 3`): `jt_cl=success/success`, `jt_cl_file=end` after the timeout; the fail-fast `slow` leg `ff_cl=success/success`, `ff_cl_file=end` (5b2d0a9: `cancelled/cancelled`, empty). See Notes for `--parallel 1` and 2.
- #217 (xf-min-comp-jobstatus, Windows + Linux): `inner_job_status=cancelled`, `outer_job_status=cancelled` after the timeout (5b2d0a9: inner `success`).
- #219 (Windows host only; gate probe, local repo from fixtures/xg-gate, `skip_jobs` in `.lci.yml`): gap `job:ci.yml/check` `skip:config`, parity `incomplete`, `lci status --local` gives `guard.incomplete` (5b2d0a9: no gap, complete). Same with a committed `.lci.yml` and `--strict`.
- #220 run part (Windows host only; gate probe, `--isolate`, a writer changes the tracked `state.txt` at 5 s and restores it at 19 s): the isolated leg reads the committed `state=bad` and `check` fails, as GitHub. The `lci push` part is not checked (rule: no `lci push`).
- #221 (Windows host only; gate probe, deleted tracked file with skip-worktree, no sparse checkout): `lci status --local` gives `guard.dirty_tree` (5b2d0a9: guard null).
- #223 (Windows host only; gate probe, `.lci.yml` with `accept_skips` ignored by `.git/info/exclude`, `--os-policy strict`): `guard.incomplete` ".lci.yml is not committed, so its accept_skips does not count". See Notes for `result.parity`.
- #224 (Windows host only; gate probe, `--event workflow_dispatch`): description `passed locally on windows (event workflow_dispatch): 1 job`; the guard accepts the event (ADR 0134, design).
- #225 (Windows host only; gate probe, shallow `file://` clone, `--isolate`): the isolated legs pass checkout; exit 0 (5b2d0a9: every isolated leg failed at checkout).
- #226 (xi-min-mx-partial, Windows + Linux, xi_tool cmp, one workflow file at a time): every leg and marker match.
- #227 (xi-min-mx-splice, Windows + Linux): every leg and marker match.
- #228 (xi-min-mx-keyword, Windows + Linux): every leg and marker match.
- #229 (xi-min-mx-dupkey and xi-min-mx-emptyfilter, Windows + Linux): dupkey legs match; `exc_json`, `exc_yaml` fail with "Matrix exclude filter must not be empty" and `inc_json` with "Matrix include mapping does not contain any values", as GitHub; `expr_dupkey` `j={"a":2}`, `c=l=blue`.
- #230 (xh-min-envexpr, Windows + Linux): `job_a`, `step_a`, `ctx_job_a`, `ctx_step_a` match; the `matrixenv (<os>, fast, 2)` leg name matches.
- #231 (xh-min-pathext, Windows): `py_step`, `py_after_github_env` = `ran`, `outcomes=success-success-success-success` (5b2d0a9: `failure-success-success-failure`).
- #232 (xh-min-dfltenv, Windows + Linux): `s2_dir_after_github_env`, `s3_dir_step_env` = `workspace`; `s4_outcome=failure` with exit 2, as GitHub (5b2d0a9: `sub`, `success`, shell python).

## Ruled out

- #176: the log mask of a secret that no step reads stays (ADR 0033/0034); the issue notes it as design. The value
  part matches.
- #179: docker/container steps on a Windows or macOS leg stay unsupported (ADR 0002); the fix adds the gap and the
  guard, which match.
- #167: s17 now has the right line (7), but the message is Go's "cannot unmarshal !!str `5` into float64", not
  GitHub's text. The issue is about the line and column; not a new finding.
- #204, #209, #215: open, out of scope.
