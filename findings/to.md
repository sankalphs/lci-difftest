# TO: fix verification of closed issues #561-#576, #300-#393 and #147 on lci main 4b225af1

Build: `lci 0.0.0-dev+4b225af1` = sankalphs/lci main 4b225af1925b2e2ea42fb2277248144bf2d30da9, built from a detached
worktree (`go build -trimpath` with the `internal/version/stamp` ldflags) into `%TEMP%\to-bin\lci.exe` and a
`CGO_ENABLED=0 GOOS=linux` binary (`/tmp/to-bin/lci` in WSL). Every leg writes `<side>.version` (all 4b225af1).
Private `LCI_STATE_DIR`, `LCI_TOOL_CACHE`, `LCI_ACTIONS_DIR`: `D:\to-scratch\to-state` (C: had about 5 GB free) and
`/var/tmp/to-state` (WSL). All runs `--parallel 1`, one lci run at a time. "Before" = 5b2d0a9 (the old
`out/<fixture>/report.md`, or the installed `lci` where named). No new GitHub runs.

Range: 106 issues (#300-#399 without the pull requests #333, #355, #383, #384 and #394-#399; #561-#576) and #147.

| result | count | issues |
|---|---|---|
| fixed | 97 | all others (9 of them with a parity gap, see Checked and matching) |
| partly fixed | 5 | #320, #329, #341, #343, #358 |
| not fixed | 1 | #147 |
| regression | 4 | #317, #318 (finding 1), #385, #386 (finding 2); the case of each issue is fixed |

## 1. (main only) A call refused at plan time (missing required input with a default, malformed local `uses:`) stops the whole run: no other workflow runs (5b2d0a9 ran them)

- OS: both. lci main 4b225af1 (5b2d0a9 ran the other workflows).
- Since c81b6b3e (#317) and 07150eb1 (#318), lci refuses a reusable call that omits a `required: true` input that has a
  `default:`, and a malformed local `uses:` (`./x.yml@ref`, no `./`, `//`, `.YML`, outside `.github/workflows`), as
  GitHub does. But the refusal is not per file: `lci run` stops with `config.workflow_invalid` (exit 2, no jobs), so
  every other workflow of the push is not run. GitHub refuses only that file (`startup_failure` / failure with 0 jobs)
  and runs the others. A load error (unknown key) is per file on main (#49: "1 invalid workflow file(s)", the other
  workflows run); this path is not.
- Evidence (fixture `yb-min-reqdef`, GitHub runs https://github.com/sankalphs/lci-difftest/actions/runs/47800112817
  `main.yml` startup_failure and https://github.com/sankalphs/lci-difftest/actions/runs/47800112886 `ctl.yml` success,
  `ctl.r=given`):
  - main 4b225af1 (both hosts): exit 2, `config.workflow_invalid` `.github/workflows/main.yml:3: job call: input r is
    required, but not provided while calling`, `jobs: []`: `ctl.yml/call / show` is not run.
  - 5b2d0a9 (old report): `ctl.yml/call / show` success (as GitHub), `main.yml/call / show` success (the #317 bug).
- Evidence (fixture `yb-min-baduses`, GitHub: atref/nodot/dslash/upper/outside fail with 0 jobs, `ctl.yml`
  https://github.com/sankalphs/lci-difftest/actions/runs/47800131012 and `space.yml`
  https://github.com/sankalphs/lci-difftest/actions/runs/47800131111 success): main stops at the first refused file
  (`atref.yml:3: ... cannot specify version when calling local workflows`), so `ctl.yml/call / j`, `ctl.yml/after` and
  `space.yml/after` are not run. With each refused file alone, `lci plan` refuses each of the 5 cases and plans
  `space.yml` (so the per-case fix is right).
- Same pattern for #374: an ignored called workflow now gives `config.workflow_invalid` "error parsing called workflow
  ... workflow was not found" (right for that file), and the tracked `act.yml` of the same push is not run
  (`findings/to_yp1.sh`, out_to_yp_win.log, out_to_yp_wsl.log).
- Minimal repro (`findings/to_inv.sh <lci> callin <dir>`, scratch repo, `--os-policy host`):

  ```yaml
  # .github/workflows/good.yml
  on: push
  jobs:
    ok:
      runs-on: ubuntu-latest
      steps:
        - run: echo DIFF::good=ran
  # .github/workflows/callee.yml
  on:
    workflow_call:
      inputs:
        r: {type: string, required: true, default: rd}
  jobs:
    show:
      runs-on: ubuntu-latest
      steps:
        - run: echo r=${{ inputs.r }}
  # .github/workflows/main.yml
  on: push
  jobs:
    call:
      uses: ./.github/workflows/callee.yml
  ```

  | lci | result |
  |---|---|
  | main 4b225af1, `callin` | exit 2, ok false, `config.workflow_invalid` "main.yml:3: job call: input r is required, but not provided while calling", jobs `[]` |
  | main 4b225af1, `schema` (bad.yml with an unknown step key instead) | exit 1, `run.job_failed` "1 invalid workflow file(s); 0 of 1 jobs failed", job `ok` success |
  | 5b2d0a9, `callin` | exit 0, `ok`, `call / show`, `call` success |

- Expected (GitHub): `main.yml` startup_failure; `good.yml` runs and passes. lci should list the refused file as an
  invalid workflow (as for #49) and run the rest.
- Actual: the whole run is refused; a push with one bad caller gets no test of any other workflow.
- Likely cause: `internal/workflow/call.go:63-69` `ExpandCallsWith` returns the first `expandJobs` error for the whole
  set (`return nil, err`) instead of marking that workflow invalid; `checkCall` (`call.go:190-226`) and
  `callRefError` (`call.go:308`) now give errors on this path.
- Severity: medium (a refusal that GitHub also gives, so the push is red either way; but every other workflow's
  result is lost, and the run reports exit 2 "fix the file" with no jobs).
- Duplicate check: #49 (closed: one invalid workflow file stops the run; fixed for load errors). Not a duplicate:
  this path is the call expansion after the load.

## 2. (main only) Post of a node action with pre: in a remote composite 2+ levels deep gets with: from the outermost composite (5b2d0a9 and GitHub: from its own composite)

- OS: both. lci main 4b225af1. 5b2d0a9 matched GitHub on this fixture (Windows: base rerun in this check; Linux:
  the old report out/ys-rem1, same command).
- Fixture `ys-rem1` (branch `fx/ys-rem1`), GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47857794598
  (job `nest`, both OSes). Command (main and base): `lci run --json --os-policy strict --no-cache --parallel 1`.
- Shape (all remote actions `sankalphs/lci-difftest/.github/actions/<x>@fx/ys-rem1`; `pn` is a node24 action with
  `pre:`, `main:` and `post:`, and each script prints `DIFF::<phase>_<tag>`):

  ```yaml
  # job step
  - uses: .../rc@fx/ys-rem1
    with: {tag: A}
  # rc (composite)
  - uses: .../pn@fx/ys-rem1
    with: {tag: '${{ inputs.tag }}-1'}           # A-1: right on main
  - uses: .../rc2@fx/ys-rem1
    with: {tag: '${{ inputs.tag }}-n'}
  # rc2 (composite)
  - uses: .../pn@fx/ys-rem1
    with: {tag: '${{ inputs.tag }}-x'}           # pre/main A-n-x; post: GitHub A-n-x, main A-x
  - uses: .../rc3@fx/ys-rem1
    with: {tag: '${{ inputs.tag }}-y'}
  # rc3 (composite)
  - uses: .../pn@fx/ys-rem1
    with: {tag: '${{ inputs.tag }}-z'}           # pre/main A-n-y-z; post: GitHub A-n-y-z, main A-z
  ```

- Evidence (post markers of job `nest`, same on Windows and Linux):

  | side | posts at depth 2 and 3 |
  |---|---|
  | GitHub | `post_A-n-x`, `post_A-n-y-z`, `post_B-n-x`, `post_B-n-y-z` |
  | 5b2d0a9 (rerun with private state, out/to-base/ys-rem1; old report out/ys-rem1) | same as GitHub |
  | main 4b225af1 (out/to-main/ys-rem1) | `post_A-x`, `post_A-z`, `post_B-x`, `post_B-z` |

  The `_state` markers are right on main (`post_A-x_state='main-A-n-x|1|unset|unset'`): the post reads the state
  that its own main step saved, but its `INPUT_TAG` comes from the outermost composite (`inputs.tag` = `A`). The pre
  and main markers and the depth-1 posts (`A-1`, `A-if`, `A-2`, `D`) match. The `preinp` job matches. Main has 18
  diffs per host, 5b2d0a9 had 4 (`rc_*_repo`, fixed by #388).
- Expected (GitHub): the post of a pre-registered action gets the inputs of its own step, in the scope of the
  composite that holds that step.
- Actual: the post re-evaluates the step's `with:` in the scope of the outermost composite, so `${{ inputs.tag }}`
  is the outer action's input.
- Likely cause (not proven; ys-min-deeppost uses local actions with no pre, ys-rem1 remote actions with pre, so
  the two fixtures differ in two ways): d5354d52 (#386) sets `step: s, act: a` on posts registered by a pre hook
  (`internal/runner/action.go:569-573`), with `scope: lr.compositeScope()`. `compositeScope`
  (`action.go:843-852`) is the outermost frame (da60278c, #385). At post time `action.go:989-1002` and
  `action.go:1061-1068` (`withInputs` / `actionInputs` with that context) evaluate `with:` again. Before d5354d52 a
  pre-registered post had no `step` and kept the inputs of its pre. #385 (ys-min-deeppost: actions with no pre, posts
  registered at main) still matches, so the outer scope is right for that path only.
- Repro: `python findings/to_tool.py both ys-rem1` then `python findings/to_tool.py cmp ys-rem1`; base:
  `python findings/to_tool.py --base win ys-rem1` (private state through `LCI_STATE_DIR`, see to_chunk5.sh).
- Severity: low (a post with pre in a remote composite nested 2+ levels gets wrong inputs; e.g. it can save or clean
  up the wrong path or key).
- Duplicate check: #385 and #386 (closed; their cases pass). Not a duplicate: a new difference of their fixes.

## Fixtures

| fixture / probe | issues | windows | linux | GitHub reference |
|---|---|---|---|---|
| xw-min-comperr, xy-min-*, xz-min-*, ya-min-wfname | 300, 308-316 | yes | yes | runs in each out/<fx>/gh.json |
| to_xx*.sh probes (scratch repos) | 301-307 | out_to_xx_*.log, out_to_306_win.log | out_to_306_wsl.log | docs/agents.md contract |
| yb-min-reqdef, yb-min-baduses, to_inv.sh | 317, 318 | yes | yes | 47800112817, 47800112886, 47800131012, 47800131111 |
| yd-min-oidc | 319 | yes | yes | out/yd-min-oidc/gh.json |
| yc-cache-oldref, yc-min-* | 320-328 | yes | yes | 47800840507, 47801798764 |
| yf-min-* | 329-332 | yes | yes | 47815974647 |
| yg-min-*, ye-min-canceltm | 334-336 | yes | yes | out/<fx>/gh.json |
| yh-min-ref, yh-min-ref-iso, yh-min-depth, yh-git-iso | 337-341 | yes | yes | 47822586409, 47824204771 |
| yi fixtures, to_yi.sh (`--pr`, `--event-file`) | 342-344 | yes (`--pr` needs gh) | yes (342, 343) | 47826519013, 47826565542 |
| yj-min-qerr, yj-min-cp437 | 345, 346 | yes | yes (345) | out/<fx>/gh.json |
| yk-min-*, yl-min-bun-* | 347-354 | yes | yes | out/<fx>/gh.json |
| ym-min-* (annmask, annpath, badmatcher, compcap, unseccase) | 356-360 | yes | yes | 47837139185 (annmask) |
| yn-min-* | 361-371 | yes | yes | out/<fx>/gh.json |
| yo-min-vars, yo-min-labels-win, yo-min-labels-lin | 372, 373 | yes | yes | labels-lin: no GitHub record (jobs queue) |
| to_yp1.sh, to_yp2.sh | 374 | out_to_yp_win.log, out_to_yp2b_win.log | out_to_yp_wsl.log, out_to_yp2b_wsl.log | issue text |
| yr-min-* (dotgit, pkgat, pkgat2, export, lfs, spaces) | 375-378 | yes | yes (not lfs) | out/<fx>/gh.json |
| to_delrepo.sh (file:// server) | 379 | yes | - | issue text |
| to_yq (symlink/junction, quote path, dubious ownership) | 380-382 | yes | yes | out_yq_4.log |
| ys-min-deeppost, ys-min-prepost, ys-min-nestpost, ys-rem1 | 385-388 | yes | yes | 47857794598 (ys-rem1) |
| yv-min-* (`--yv`), yx-min-* | 389-393 | yes | yes | out/<fx>/gh.json |
| vz-keys2 + to_reuse.sh | 561 | - | out_to_reuse_wsl.log | issue text |
| ua-min-dup-pip, dup-pip2, tc-cd, tc-env, venv (to_ua.py) | 562-566 | yes | tc-cd, venv | 48208052892, 48208059415 |
| uc-*, ue-*, ub-min-stderrmask, to_ud.py | 567-576 | yes | yes | out/<fx>/gh.json |
| tl-sparse | 147 | `--isolate` | `--isolate` | 48282176998 |

Drivers: `findings/to_tool.py` (fixture legs into out/to-main/<fx>, base legs into out/to-base/<fx>, `cmp` against
GitHub and the old report), `findings/to_ua.py` (ua fixtures, one persistent clone per host, no `--no-cache`, into
out/to-ua), `findings/to_chunk2.sh` .. `to_chunk5.sh` (logs out_to_0.log .. out_to_5.log). Result log per issue:
`findings/to_notes.txt`.

## Comment candidates

- **#317** main 4b225af1: the case now gives `config.workflow_invalid`, as GitHub refuses the file. But the
  refusal stops the whole run, and the other workflows of the push do not run (finding 1).
- **#318** main 4b225af1: each malformed `uses:` now gives `config.workflow_invalid`. But the first refused file
  stops the whole run, and the other workflows of the push do not run (finding 1).
- **#385** main 4b225af1: ys-min-deeppost matches. With the #386 fix, the post of a node action with `pre:` in a
  remote composite 2+ levels deep now gets `with:` from the outermost composite (ys-rem1, finding 2).
- **#386** main 4b225af1: ys-min-prepost matches. The pre-registered post now evaluates `with:` again in the
  outermost composite scope of #385, so ys-rem1 posts get the outer input (finding 2; 5b2d0a9 matched).
- **#320** main 4b225af1: deprecated refs (cache@v1/@v2/@v3.3.2/@v4.0.0, upload-artifact@v3) are now skipped
  `unsupported:invalid-step` with a gap. An unresolvable ref is still green with no gap: `actions/cache@yc-no-such-ref`
  (`badref=success`) and `actions/setup-node@yc-no-such-ref` (GitHub: "Unable to resolve action", job fails).
  ba0293e2 checks an unknown ref only with `remote_actions` (ADR 0116).
- **#329** main 4b225af1: `lnk_up`, `lnk_up_deep` and the outcomes match. The issue's "Secondary" part stays:
  `lnk_logical` GitHub `deep physical=deep`, lci `lnk physical=deep` (bash `$PWD` is the logical link path;
  `internal/runner/local.go:847-850` `withPWD`). Linux only.
- **#343** main 4b225af1: `--pr 30` fetches the merge commit by SHA (e47e3bd, = run 47826565542). With
  `--event-file closed.event.json` in a fresh clone, lci still gives `usage.no_merge_commit` with the hint "git fetch
  origin refs/pull/30/merge refs/pull/30/head, or set merge_commit_sha in the event file to the tested merge commit
  (github.sha of the run)". The hint names the deleted ref, and `merge_commit_sha` in the file already is e47e3bd.
  48615f6d says the hint names the SHAs, also for `--event-file`.
- **#358** main 4b225af1: mk1 and mk5 match. mk2: annotation file GitHub `secretdir/a.c`, lci `***/a.c`
  (ym-min-annmask). `internal/runner/annotation.go:187` masks `Title` and `File` again at flush
  (`parseAnnotation`, line 115, keeps them raw), so a masked value in `title=` is still masked too.
- **#341** main 4b225af1: hex, 0b10 and Infinity match. One marker of the `inf` case differs: after the failed
  checkout `git rev-parse --is-shallow-repository` gives GitHub `false` (the runner inited the repository before the
  fetch), main `''`. 5b2d0a9 gave `false` only because it ignored Infinity and cloned the full history (strict
  reading of "5b2d0a9 got it right": a regression of one marker). Cause not checked.
- **#147** main 4b225af1: not fixed. tl-sparse `badfilt` (`actions/checkout@v4`, `filter: nope:1`,
  `continue-on-error`, `--isolate`): GitHub `failure` ("fatal: invalid filter-spec"), main `success`.
  `internal/shims/fresh.go:339-349` writes only `remote.origin.promisor` / `partialclonefilter`; the local fetch takes
  all objects, so git never parses the filter. `filt.pcf` and `neg.lines` now match.
- **#121** main 4b225af1 (outside the range): yh-min-depth `twotags` (v4, `fetch-depth: 2`, `fetch-tags: true`,
  `--isolate`): tags GitHub `T-ahead T-head T-light`, main none (5b2d0a9 had all 4, also wrong). Log and shallow now
  match.
- **#50** main 4b225af1 (outside the range): the case of the #50 comment (setup-go@v5 with `.tool-versions`
  `go 1.22.12`) still passes on Windows with no gap.

## Notes

- #374 part 2: an ignored local action fails in shared and isolated runs when its file time is older than the leg
  start (out_to_yp2b_*.log). A file made less than 2 s before the run passes in the shared run (out_to_yp2_*.log):
  the window that f8c92be3 states (coarse file times). The ignored `extra.yml` is not planned.
- #564: tc-env runs `b` (`UA_B=badx`) and `c` (`UA_C`) now fail, the same as their `--no-cache` controls (`bn`,
  `cn`). The report rows against GitHub for these runs are expected: a host env var has no GitHub side.
- #562, #564, #566 are Windows-only by fixture design; #561 and #381 ran on Linux only; #344 and #379 ran on
  Windows only (`--pr` needs gh; file:// server).
- #373: yo-min-labels-lin has no GitHub record (the jobs queue forever); judged against the issue text.
- Shared legs keep workspace files of earlier legs (by design); `yn-min-black` `outfile=yes` comes from this.

## Checked and matching

- #300 xw-min-comperr: i3_always/i4_failure not run, as GitHub (old: ran).
- #301 status/status --local/init in a bare repo: exit 4 `guard.no_result` "is a bare git repository"; init writes nothing.
- #302 `failures[0].code` `env.bash_override_missing` and a fix line naming `LCI_BASH` and `lci doctor --json`.
- #303 `help --json` exit codes per command; `gh.no_repo` hint names no `--remote`.
- #304 a 40-leg failed run prints 5 failures and "35 omitted" within the budget (documented exception, docs/agents.md, d619518b).
- #305 bad flag values give the JSON envelope on stdout, exit 2, empty stderr.
- #306 `run --require-parity` `guard.incomplete` `details.gaps` is a list of ids, as from post/push.
- #307 hints for `--secret-file`, `--rerun`, `--tag` are runnable.
- #308 xy-min-sharedpipe MATCH (3 of 3 runs per host).
- #309 xy-min-streambom MATCH.
- #310 xy-min-badutf8-cmd MATCH.
- #311 xz-min-ctxfilter MATCH.
- #312 xz-min-jsondepth MATCH.
- #313 xz-min-dupkeys MATCH.
- #314 xz-min-bigint MATCH.
- #315 xz-min-servertojson MATCH.
- #316 ya-min-wfname MATCH.
- #319 run --json `result.warnings` names the missing OIDC token (warning by design of 4d44b8cf).
- #321 yc-min-post-coe MATCH.
- #322 yc-min-post-path MATCH.
- #323 yc-min-save-empty MATCH.
- #324 yc-min-pathlines MATCH.
- #325 yc-min-dirmode2 (Linux) MATCH.
- #326 yc-min-keybytes MATCH.
- #327 yc-min-home MATCH.
- #328 yc-min-filedir MATCH.
- #330 yf-min-relpath MATCH.
- #331 yf-min-relshell MATCH.
- #332 yf-min-wdspace MATCH.
- #334 yg-min-maindir MATCH.
- #335 yg-min-inputcoll MATCH.
- #336 ye-min-canceltm: cancelled at 121 s (GitHub 2:00; old 212 s); only step-row representation differs.
- #337 yh-min-ref-iso (`--isolate`) outcomes failure as GitHub; shared legs: skipped `unsupported:checkout-ref` with a gap (FIXED with gap).
- #338 same as #337 for the upper-case branch (FIXED with gap in shared legs).
- #339 yh-min-ref empty token: failure as GitHub.
- #340 yh-min-ref other server: skipped `unsupported:checkout-other-repo` with a gap (FIXED with gap).
- #342 `--isolate --event-file` closed/merged: ref and branch of the base branch.
- #344 `run --pr 29` replays the closed merged event (action closed, merged true, base ref, sha e1fdb5b).
- #345 secret-derived values in step errors are `***`; no run file holds the value.
- #346 yj-min-cp437 (Windows) MATCH.
- #347 yk-min-steps: `config.workflow_invalid` "Unable to create a unique name", as GitHub.
- #348 yk-min-nodes MATCH.
- #349 yk-min-cdepth MATCH.
- #350 yk-min-timeout: markers and job match; only the step-row representation differs.
- #351 yl-min-bun-vfile MATCH.
- #352 yl-min-bun-spec MATCH.
- #353 yl-min-bun-spec MATCH.
- #354 yl-min-bun-out `download_url` matches; no bunfig.toml with a notice (design of 98006236).
- #356 ym-min-badmatcher outcomes and annotations match (host path and parser text differ).
- #357 ym-min-annpath: only absolute host paths outside the workspace differ.
- #359 ym-min-compcap: 10 notices match (GitHub's Node 20 warning is #62).
- #360 ym-min-unseccase (Windows) MATCH.
- #361 yn-min-emptybool MATCH.
- #362 yn-min-emptybool MATCH.
- #363 yn-min-arch MATCH.
- #364 yn-min-bom: BOM kept; Windows node uses the local node with a `version:` gap (FIXED with gap).
- #365 yn-min-py-tv MATCH.
- #366 yn-min-py-tilde MATCH.
- #367 yn-min-go-vfile: version text as GitHub; Windows uses the local go with a gap (FIXED with gap).
- #368 yn-min-node-vfile: request text as GitHub; Windows uses the local node with a gap (FIXED with gap).
- #369 yn-min-black default/output_file pass on Windows.
- #370 yn-min-black `src_empty` fails as GitHub.
- #371 yn-min-black `output_file` writes the file.
- #372 yo-min-vars: gaps `vars:YO_FLAG` `unsupported:var-not-set` (FIXED with gap).
- #373 yo-min-labels-*: odd labels are `skip:os-mismatch` with `runs-on:` gaps (FIXED with gap).
- #374 ignored callee refused, ignored local action fails, ignored workflow not planned (see finding 1 and Notes).
- #375 yr-min-dotgit MATCH.
- #376 yr-min-pkgat refused at load as GitHub; yr-min-pkgat2 MATCH.
- #377 yr-min-export MATCH; yr-min-lfs (Windows) MATCH.
- #378 yr-min-spaces MATCH.
- #379 deleted action repository: "repository not found" fails the step (Windows, file:// server).
- #380 symlink/junction cwd: hashFiles values as the plain path.
- #381 (Linux) clone path with a double quote: node action runs.
- #382 dubious ownership: `env.git_refused` with the safe.directory hint (plan, run, isolate, status).
- #387 ys-min-nestpost post order MATCH.
- #388 ys-rem1 `rc_*_repo` `|||` as GitHub.
- #389 yv-min-subbump MATCH.
- #390 yv-min-attr MATCH.
- #391 yx-min-coenull: run failure, release skipped as GitHub.
- #392 yx-min-iferrrt MATCH.
- #393 yx-min-notsuccess MATCH.
- #561 `npm ci` with `shell: python` is not reused and fails; the bash step is reused.
- #562 ua-min-dup-pip, dup-pip2 MATCH in both leg orders (each leg runs; no run shows the duplicate layer fire,
  as the fix makes these legs not duplicates).
- #563 ua-min-tc-cd commit 2 fails as GitHub (old: `success:cached`).
- #564 ua-min-tc-env `%NAME:~0,3%` and `env:` drive reads miss the cache and fail as `--no-cache`.
- #565 ua-min-venv `distutils_from`, `distutils_werror` MATCH.
- #566 ua-min-venv `syssite_requests`, `syssite_six` MATCH (Windows).
- #567 uc-min-compcase, compcase2 MATCH.
- #568 uc-min-pathquote MATCH (Windows).
- #569 uc-ckey case-variant keys refused as "already defined".
- #570 ub-min-stderrmask: every marker masked, 3 of 3 runs per host.
- #571 remote action unavailable: skipped `skip:remote-action-unavailable` with a gap (FIXED with gap).
- #572 remote action cache layer fires (B cached), no mutation leaks.
- #573 ue-dwholestrat (Linux) MATCH.
- #574 ue-min-stratleg one failed job row, no legs.
- #575 ue-min-callmat inner legs as GitHub.
- #576 ue-min-emptykeys refused at load; ue-min-emptykey ek/ekinc fail as GitHub.

## Ruled out

- #341 `twotags` tags: 5b2d0a9 also differed (all 4 tags), so not a regression (comment candidate on #121).
- ua-min-venv `local_pip`, `setuptools_after`, `pip_after`: ADR 0080 fast venv (pip template is not uninstallable,
  `pip list --local` hides pip); same on 5b2d0a9 (ua.md Ruled out).
- ua-min-tc-env runs `a` (`printenv`) and `d` (`[Environment]::GetEnvironmentVariable`) stay cached: ADR 0103
  contract (env vars that a program reads by itself).
- yn-min-black `use_pyproject` case: ADR 0082 design.
- WSL steps that need node or go on PATH: host difference (WSL has neither on PATH).
- Step-row order and name rows in #336, #350, #386 (`Post Pre Run ...`, Pre rows listed last): report representation.
- #357 absolute host paths, #359 Node 20 warning (#62), #354 bunfig.toml notice (98006236): design or host.
- The ys-rem1 base rerun used `--no-cache` and a private state dir, so no cache entry of 5b2d0a9 took part.
