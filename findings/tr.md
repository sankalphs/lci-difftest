# TR findings: fixes on main 4b225af1 for the closed issues #233-#299

lci: main `lci 0.0.0-20261209074303-4b225af1925b (4b225af1...)`, built from a detached worktree under `%TEMP%`
(Windows `lci.exe`, WSL `lci-linux`). Before = installed `lci 5b2d0a9` (Windows and WSL).

Method:
- Scope: the issues #233-#299 of sankalphs/lci. All 67 were filed by this campaign and closed as completed.
- Driver `findings/tr_tool.py` (a copy of `tn_tool.py`): it runs each fixture with the main build on Windows and in
  WSL. Each run has private `LCI_STATE_DIR`, `LCI_TOOL_CACHE` and `LCI_ACTIONS_DIR` (`%TEMP%\tr-state`,
  `/var/tmp/tr-state`) and uses `--parallel 1`. Results: `out/tr-main/<fx>/`. GitHub = the recorded runs
  (`out/<fx>/gh.json`, `xk-gh.json`, `xl-gh.json`, `xm-gh.json`). Before = the old report `out/<fx>/report.md` (5b2d0a9).
- Other layouts: `tr_xk.py` (xk_tool / xl_tool: one lci run per workflow file), `tr_xm.py` (`lci plan` per ref,
  xm fixtures), dispatch pseudo cases `out/<fx>--<label>/` (`--event workflow_dispatch --inputs @file`).
- Deleted `fx/` branches: local repros `tr_tag.sh` (#271), `tr_local.sh` (#272), `tr_xu.sh` and `tr_dangle.sh`
  (#287-#289). Probes for more forms: `tr_probe.py` (#281, #282, #291).
- Logs: `findings/out_tr_b1.log` .. `out_tr_b3.log`, `out_tr_disp_*.log`, `out_tr_us293.log`, `out_tr_xu_*.log`,
  `out_tr_probe.log`, `out_tr_probe_conc.log`, `out_tr_late3_r2.log`, `out_tr_late3_r3.log`.
- Result: 67 issues in scope. 63 match GitHub. 4 are partly fixed (#237, #239, #243, #244): each one is a case
  from the issue or its comment that still differs as on 5b2d0a9. 0 not fixed. No issue regressed.
  One new regression of main is finding 1 (post order, from the #199 fix e4b2475f), seen in the #233 comment
  fixture ys-life2.

## 1. The post of ./.github/actions/ps (r4) inside the remote composite rout runs before the post of the later job step r5 (main 4b225af1; 5b2d0a9 matched GitHub)

- OS: Windows and Linux (the same order on both).
- lci: main 4b225af1. 5b2d0a9 gives the GitHub order (regression of main).
- Cause: e4b2475f `fix(runner): run posts in reverse registration order` (#199). Its parent f4bcfed7 gives the
  GitHub order. One of da60278c, ba218625, d5354d52 (likely ba218625 #387, from its message) later changes the
  order again, but r4 still runs first (only a1b89384 and d5354d52 were tested in that range). Bisect with
  `findings/tr_bisect.sh` (builds a commit in the tr-main worktree and runs `findings/tr_postord.sh`):
  - f4bcfed7: `post_r5_n=12 post_r4_n=13 post_r3_n=14 post_r2_n=15 post_r1_n=16 post_r0_n=17` (= GitHub)
  - e4b2475f: `post_r4_n=12 post_r3_n=13 post_r2_n=14 post_r1_n=15 post_r5_n=16 post_r0_n=17`
  - a1b89384 (before da60278c): as e4b2475f
  - d5354d52, 0f067f35, ef7c8313, 4b225af1: `post_r4_n=12 post_r5_n=13 post_r3_n=14 post_r2_n=15 post_r1_n=16 post_r0_n=17`
- Fixture: `fixtures/ys-life2`, job `rnest`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47875013817.

```yaml
# job rnest (both OS)
- uses: actions/checkout@v4
- uses: sankalphs/lci-difftest/.github/actions/full@fx/ys-life2   # node24, pre + main + post
  with: {tag: r0}
- uses: sankalphs/lci-difftest/.github/actions/rout@fx/ys-life2   # composite
- uses: sankalphs/lci-difftest/.github/actions/full@fx/ys-life2
  with: {tag: r5}
# rout: full (tag r1); rin (composite: full r2, full r3); ./.github/actions/ps (tag r4; node24, main + post,
#       post-if: success(), no pre)
```

Each phase bumps a counter file in `RUNNER_TEMP` and prints `DIFF::<phase>_<tag>_n=<n>`.

Actual:
- GitHub: `pre_r0..r3, r5` = 1-5, `main_r0..r5` = 6-11, then posts `r5=12, r4=13, r3=14, r2=15, r1=16, r0=17`.
  GitHub runs all pre hooks at job start (also the nested ones), and the posts in plain reverse main order.
- main 4b225af1: pre and main the same; posts `r4=12, r5=13, r3=14, r2=15, r1=16, r0=17`. The post of r4 leaves the
  post block of `rout` and runs first, before the post of the later job step r5.
- 5b2d0a9: the GitHub order. `findings/ys.md` also reports that `rnest` matched (pre and post order) before.
- Likely mechanism (not isolated): r4 is the only action in `rout` without a pre hook, so e4b2475f registers its
  post at main time, after the posts that the pre hooks registered at job start. r4 is also a local `./` action
  inside a remote composite and has `post-if: success()`; these were not varied.

Repro: `bash findings/tr_postord.sh "$TEMP/tr-po/x" <lci.exe>` (Git Bash; a scratch repo with only `rnest`,
`windows-latest`, `--os-policy host`, `.lci.yml` `remote_actions: true`). It prints the post markers in run order.
Also `python findings/tr_tool.py cmp ys-life2` (markers `post_r4_n`, `post_r5_n`, both OS).

Severity: low-medium. Post steps of actions run in the wrong order when a composite action mixes actions with and
without pre hooks. A post that depends on a later step's post (cleanup order, cache save after a tool post) can see
other state than on GitHub. The job result does not change in this fixture.

## Fixtures

No new fixtures and no new branches or tags on GitHub. Local scratch repros only:
- `findings/tr_postord.sh`: finding 1 (ys-life2 job `rnest` alone, remote actions at `fx/ys-life2`).
- `findings/tr_bisect.sh`: builds lci at the given commits in the tr-main worktree and runs `tr_postord.sh`.
- `findings/tr_tag.sh` (+ `tr_tag_wsl.sh`): #271, tags at the branch tip, in the middle and on a fresh commit.
- `findings/tr_xu.sh`: #287 (`lfs`, `--isolate`), #288 (`wflink`), #289 (`wfcase`; the `.github/Workflows/` path is
  written into the index by hand, because Windows has one directory for both cases). `findings/tr_dangle.sh`:
  #288 with a dangling link.
- `findings/tr_probe.py`: `nullkey` (#281), `typedkey` (#282), `conc` (#291).
- Drivers: `tr_tool.py`, `tr_xk.py` (env `TR_MOD`, `TR_PARALLEL`), `tr_xm.py`, `tr_annot.py`, `tr_local.sh`,
  `tr_seq.sh`, `tr_wgrep.sh`.

## Comment candidates

- **#237** (checked on main 4b225af1): fixed on Linux, and `xj-min-late` and `xj-min-late2` match on both OS. On
  Windows `xj-min-late3` still differs: the d5 child writes its output 5 s after the step process exits. GitHub
  keeps it (`D5={"late":"v"}`, `late5_child=printed`, run 47743468968); main drops it (`D5={}`, no `late5_child`).
  This is the same in 3 of 3 runs on main. The d4 child (4 s) now matches; 5b2d0a9 dropped D4 and D5. Main waits
  5 s (`waitDelay`, `internal/executor/local.go:29`), so a write at the limit is lost on Windows; GitHub reads a
  little longer.
- **#239** (checked on main 4b225af1): `xj-min-fold` matches. The Windows hashFiles case from the comment
  (`xs-min-winfold`, run 47757411710) still differs as on 5b2d0a9:
  - `f/k.txt` and the other Kelvin, İ and ẞ names (f01-f04): GitHub `''`, main hashes the folded file;
  - `('g/ß.txt', 'g/ss.txt')`: GitHub `b79778766f...`, main `13cfc36b...`;
  - `o/*` (o01): GitHub `b7bd1a01...`, main `fa703f20...` (main hashes in NTFS order);
  - `t/a.txt::$DATA` (w01): GitHub `ed895d67...`, main `''`.
  Also `xs-min-badclass` (run 47757373394) on Windows: `r/[A-z].txt` (r04) GitHub `42bd4329...`, main
  `d98a79f1...`; `r/[Z-a].txt` (r05) GitHub `ef4a2ea2...`, main `''`. Linux matches.
- **#243** (checked on main 4b225af1): the `GITHUB_STEP_SUMMARY` directory case and `va-min-sumread` match. The
  comment case `wd-min-pathdir` (`GITHUB_PATH` replaced by a directory, run 47987235539) still differs on both OS:
  the step outcome is `success` on GitHub and `failure` on main, as on 5b2d0a9.
- **#244** (checked on main 4b225af1): the int32 case matches (GitHub drops the line). The comment case in
  `ww-cmds2` job `ann` (run 48022884111) still differs on both OS, as on 5b2d0a9: `line= 3` with a leading NBSP
  (`ann-nbsp-line`) or an ideographic space (`ann-ideo-line`) gives GitHub start_line 0 (no line) and main line 3.

## Notes

- Key order (ADR 0117: `toJSON` of a context sorts its keys) is the only diff left in: the dispatch cases of #260
  (`06_all_inputs`, `07_all_event`) and #261 (`04_all_inputs`), `xp-min-callname` (`06_all_inputs`),
  `xr-min-typedkeys2` (`envkeys`, #282), `xr-min-mergekey` (`toJSON(matrix)`, #286) and the step objects of
  `xw-min-compcoe` (#297). The values match.
- #244: the only other annotation diff is the Node 20 deprecation warning of GitHub.
- #247: `xl-min-emptykey2` `cwith.yml`: the step outcomes match (`outcome=failure`, job success). GitHub writes 3
  errors (`... Unexpected value ''`, `GitHub.DistributedTask.ObjectTemplating.TemplateValidationException: The template
  is not valid. ...`, `Failed to load ...`); main writes the first and the last, not the `TemplateValidationException` line.
- #291: workflow-level forms fail the job with the GitHub text (`concurrency: the value is null; GitHub fails it:
  Unexpected value ''`, `... is an object ...`, `the group has 559 characters ... must be less than 400 characters`).
  Job-level forms fail the leg with the same text. No step runs. GitHub fails the run with no jobs; lci lists the
  job as failed (`only in lci` in the report). The 400-character control passes on both.
- #293: `xv-min-litexpr` (`timeout-minutes: ${{ '5' }}`) is refused, as on GitHub, but with the text
  `cannot unmarshal !!str `5` into float64`. ADR 0088 gives GitHub's `Unexpected value '5'`. Text only.
- #271: the job `show` fails on all three tags on both OS; the fixture plants `exit 6` there. The markers match
  GitHub (tip: `base_ref=refs/heads/fx/xq-min-tagtip`, `compare/xq-tip-1`, no commits, `release` runs; middle tag:
  no base_ref, `compare/xq-mid-1`; fresh commit: `commit/<sha12>`, one commit, `commit0_is_head=true`).
- #272: `result.missing_secrets` names `GITHUB_TOKEN` for `token.yml/token` on both OS.
- #287: 5b2d0a9 smudged the LFS file (`head=real_lfs_content_for_xu_`, job success); main keeps the pointer
  (`head=version_https___git_lfs_`), and the planted check fails, as on GitHub.
- #288: main lists `.github/workflows/link.yml` in `invalid_workflows` ("the workflow file is a symbolic link: GitHub
  does not follow it and fails the workflow with no jobs"), also for a dangling link. `ok.yml` runs.
- #289: 5b2d0a9 ran `.github/Workflows/wrongcase.yml`; main ignores it.
- #245, #246, #255-#259: the xk and xm compares give `MATCH` / `diffs 0` on both OS. #246 ran with `--parallel 2`.
- The exit code 1 that lci reports for a step that a workflow command failed (`xj-min-echo2`, `ww-cmds2` stoptok,
  ys-life2 `comp`) is the same on 5b2d0a9: no process exit code exists there on GitHub (harness artifact).
- `xo-cachepath`: main sets the output `cache-matched-key` to `''` on a miss; GitHub leaves it unset. The same on
  5b2d0a9, and not part of #266.
- `xo-min-dlposix28` p1/p2/p4/p6: on GitHub the pattern matches the artifacts of both OS legs; lci runs one leg, so
  it gets one match and no subdirectory (harness artifact).
- `ww-cmds2`: GitHub also writes `... (Line: 2, Col: 46, Idx: 58) - ...: Mapping values are not allowed in this
  context.` for the bad `wwcomp/action.yml`; lci does not. The same on 5b2d0a9; not part of an issue in this range.
- #237: `xj-min-late3` ran 3 times on Windows with main (`out/tr-main/`, `out/tr-main-r2/`, `out/tr-main-r3/`).

## Checked and matching

All on main 4b225af1, both OS unless the issue names one OS. The before build (5b2d0a9) differed in each.

- #233 (xh-min-compout, ys-life2 comp): (low) Composite outputs.*.value sees GITHUB_ENV writes made inside the composite; GitHub uses the env from when the composite started
- #234 (xj-min-stop-steps): ::stop-commands:: state carries into the next steps in lci; on GitHub every step starts with commands on
- #235 (xj-min-jobobj): A job output that evaluates to an object or array: GitHub fails the job, lci passes and gives the JSON text
- #236 (xj-min-cr): A lone carriage return ends a line on GitHub but not in lci: commands after a progress bar are lost, values keep \r, masks and annotations differ
- #238 (xj-min-propeq): (low) Command properties key==value: GitHub reads name==x as x, lci as =x
- #240 (xj-min-maskadj): (low) Adjacent mask matches: GitHub writes one ***, lci writes one *** per match
- #241 (xj-min-echo2): (low) ::echo:: with a value other than on/off fails the step on GitHub; lci ignores it
- #242 (xj-min-bigcmd): (low, design) ::set-output (or any held command) longer than 1 MiB is dropped in lci; GitHub sets it
- #245 (xk-min-callanc): Job status functions stop at a reusable-workflow call: a failed or skipped job above the call is not seen by failure() or the implicit success()
- #246 (xk-min-earlyskip, --parallel 2): With --parallel 2 or more, a job whose needs were all skipped at plan time starts before its other ancestors finish
- #247 (xl-min-emptykey, xl-min-emptykey2): An empty-string key in step with:, action.yml inputs: or a composite step with: passes in lci; GitHub refuses the file or fails the step (false green)
- #248 (xl-min-inputcase, yg-inputs2): (low) inputs context keys are lower-cased in toJSON(inputs); GitHub keeps the case of the with: key or the declared name
- #249 (xl-min-outnoval): (low) A composite output declared without value: is set to ""; GitHub leaves the key out
- #250 (xl-min-absmain): (low) An absolute runs.main is joined under the action directory and the step fails; GitHub runs the absolute path
- #251 (xl-min-usingcase): (low) runs.using is case-insensitive in lci; GitHub on Linux fails using: Node24 (node path built with the original case)
- #252 (xn-min-cr): Linux: lci removes the CR of every CRLF in a run script; GitHub keeps it, so bash/sh steps that fail on GitHub (set -u\r, cd .\r) pass in lci
- #253 (xn-min-shellpath, yy-min-pwshshim, vt-min-bashargv): Windows: shell: cmd always runs the host %ComSpec% and never looks up cmd on PATH (GITHUB_PATH); GitHub runs the first cmd on PATH
- #254 (xn-min-shellpath): (design question) Windows: shell: bash / sh always run Git for Windows bash/sh (ADR 0009); GitHub runs the first bash/sh on PATH (GITHUB_PATH)
- #255 (xm-min-ds): Filter patterns: **/ needs a / boundary in lci; on GitHub it does not (**/b1.txt matches r/xb1.txt, k/**/ matches k/a.txt)
- #256 (xm-min-null): A null filter value (branches: ~, paths: ~, tags: ~, ...) is refused by lci; GitHub reads it as no filter
- #257 (xm-min-pat): Filter patterns: \d, \D, \w, \x31 are regex escapes on GitHub; lci reads them as literal letters and skips workflows GitHub runs
- #258 (xm-min-pat): (low) A plain YAML number as a filter pattern (paths: [1.10], [0x10], [1e3], [010]) is changed to its number text; GitHub matches the source text
- #259 (xm-min-many): (low) A push of more than 1000 commits: lci runs every path-filtered workflow; GitHub still applies the path filters
- #260 (xp-min-dispdef, dispatch cases dd2-def and dd2-c-1p0): workflow_dispatch input defaults and choice options read with YAML 1.1 rules (only key order left, ADR 0117)
- #261 (xp-min-callin, dispatch cases ci-def and ci-given): (low) A called workflow under a dispatched caller: inputs also holds the caller dispatch inputs (only key order left, ADR 0117)
- #262 (xo-min-emptyin): Artifact shims treat an explicit empty input as absent
- #263 (xo-min-trailsep): upload-artifact: a trailing / in a path: line is dropped, so dir/*/ also uploads the files of dir, and file.txt/ uploads the file
- #264 (xo-min-bracket): upload-artifact: a path with an unmatched [ (t/a[b.txt) finds no files; GitHub uploads the file
- #265 (xo-min-bsesc): upload-artifact on Linux: a backslash in path: is literal; GitHub reads it as an escape (t/sp\ ace.txt, t/\a.txt)
- #266 (xo-cachepath): actions/cache paths: a trailing / is dropped (t/*/ keeps files), an unmatched [ fails the save step, and on Linux a backslash is literal
- #267 (xo-min-namewin): (low) Artifact names: Windows fails names with control characters and makes case-only different names collide; lci refuses the name "."
- #268 (xo-min-bracket): (low) upload-artifact on Windows: a literal path with a character NTFS refuses (|, <) fails the step; GitHub warns "No files were found"
- #269 (xo-min-dlposix): (low) download-artifact pattern: with a POSIX class next to - (xo-[[:digit:]]*) fails on GitHub ("Invalid escape"); lci downloads
- #270 (xo-min-dlposix, xo-min-dlposix2, xo-min-dlposix8): (low) download-artifact pattern: 'xo-dl-!(alpha)*' downloads xo-dl-alpha-…; GitHub leaves it out
- #271 (local repro findings/tr_tag.sh): --tag replay payload: base_ref, compare and commits as GitHub for a tag at the tip, in the middle and on a fresh commit
- #272 (local repro findings/tr_local.sh): (enhancement) github.token is empty and result.missing_secrets does not name it
- #273 (xs-min-perm): Linux: hashFiles over an unreadable directory passes in lci (the directory is skipped); GitHub fails the expression (EACCES)
- #274 (xs-min-linkpfx): hashFiles: a link (symlink or junction) in the literal path of a pattern is not followed
- #275 (xs-min-linkpfx): Windows: hashFiles('--follow-symbolic-links', ...) fails with "The system cannot find the path specified" when the tree has a junction
- #276 (xs-min-badclass): hashFiles fails with "bad pattern" for patterns GitHub accepts: [!], [^], [!]]x, and on Linux a trailing backslash (Windows r04/r05 belong to #239)
- #277 (xs-min-tilde): (low) hashFiles does not expand a leading ~
- #278 (xs-min-rootdir): (low) hashFiles **/ (and !**/) at the workspace root leaves out root-level files; GitHub includes them
- #279 (xs-min-astral): (low) hashFiles ? and [...] match one UTF-16 unit on GitHub; lci matches one code point
- #280 (xs-min-trim, xs-min-dots): (low) hashFiles pattern text edge cases: trim set, lone CR, NUL; disguised ./.. segments
- #281 (xr-min-nullkey, probe findings/tr_probe.py nullkey): A null mapping key (env: {NULL: v}, ~, null, Null; matrix key ~) is refused with `Unexpected value ''`, as on GitHub
- #282 (xr-min-typedkeys2, probe tr_probe.py typedkey): Plain mapping keys are typed (1e3 -> 1000, False -> false, .inf -> Infinity, -0 -> 0, 1.0 -> 1, 0x1F -> 31, 0o10 -> 8)
- #283 (xr-min-aliascanon): An alias of a matrix scalar or of a mapping key keeps its source text
- #284 (xr-min-signedhex): (low) Plain scalars -0x10, +0x10, 0X10, 0O17, -0o17, +0o17 are strings in lci; GitHub refuses the file (invalid int)
- #285 (xr-min-cp1252): (low) A workflow file that is not valid UTF-8 is refused by lci; GitHub reads it as Windows-1252 and runs it
- #286 (xr-min-mergekey): (low) lci refuses every << key; GitHub reads << as a plain key in env and matrix and runs the file (only key order left, ADR 0117)
- #287 (local repro findings/tr_xu.sh lfs): Windows: --isolate checkout with lfs: false smudges LFS pointer files when the host has git-lfs
- #288 (local repro tr_xu.sh wflink, tr_dangle.sh): Linux: a workflow file that is a symlink runs in lci, and a dangling one is dropped silently
- #289 (local repro tr_xu.sh wfcase): (low) Windows: workflows under .github/Workflows/ (other case) run in lci; GitHub ignores them
- #290 (xt-min-node-pm-subdir): setup-node cache: yarn/pnpm runs the package-manager probe in the workspace root, not in the cache-dependency-path directory
- #291 (xv-min-concgroup, probe tr_probe.py conc): A concurrency group that evaluates to null, an object, or 400+ characters fails, at workflow and job level
- #292 (xv-min-runname): lci never evaluates run-name: a run-name that fails to evaluate passes; GitHub refuses the run
- #293 (xv-min-litexpr, yw-coe2, us-fuzz1 i11): Literal expressions of the wrong value or type are refused at load (one-line form; see Notes and Ruled out)
- #294 (xv-min-permexpr): A literal expression as the level of a newer permission scope (drives: ${{ 'read' }}) makes lci refuse the file; GitHub accepts it
- #295 (xv-min-concqueue): concurrency.queue (max, single, any case, literal expression) makes lci refuse the file; GitHub accepts it
- #296 (xv-min-envlen): (low) An environment name over 255 characters: GitHub fails the job ("Unable to create environment"); lci runs it
- #297 (xw-min-compcoe): continue-on-error: ${{ steps.<id>... }} on a composite step reads the composite inner steps (only key order of step objects left, ADR 0117)
- #298 (xw-min-iferr, xw-min-iferrjob): A step or job if: that fails at plan time (fromJSON('x') == 1) no longer stops the whole run
- #299 (xw-min-comppost): Post steps of node actions: with:/env: see the job.status of post time; inside a composite they are evaluated again

## Ruled out

- #293 block-scalar form (`us-fuzz1` i12, run 48242089847): `continue-on-error: >-` with `${{ 'true' }}` on the
  next line. GitHub refuses the file (run fails, no jobs); main runs it, and the step fails at run time (job red,
  `i12.after` does not run). Main refuses the one-line form i11 (`.github/workflows/i11.yml:7: Unexpected value 'true'
  (column 28)`). ADR 0088 limits the fold to one-line plain scalars (line 19, and line 27 for `if:`), so this is
  documented scope. Not a false green: the job is red in both.
- Key order diffs: ADR 0117 (see Notes).
- `xo-cachepath` `cache-matched-key`, the exit code 1 of command-failed steps, `xo-min-dlposix28`
  subdirectories: the same on 5b2d0a9 or harness artifacts (see Notes).
- The first WSL legs of the 4 dispatch cases failed: Git Bash changed `@/mnt/d/...` into a Windows path. They ran
  again with `MSYS_NO_PATHCONV=1` (`out_tr_disp_*.log`); only those runs are used.
