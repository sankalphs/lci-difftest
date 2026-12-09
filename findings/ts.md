# TS findings: fixes on main be10d2c9 for the closed issues #578-#618

lci: main `lci 0.0.0-20261209115929-be10d2c99cca (be10d2c9...)`, built from a detached worktree under `%TEMP%`
(Windows `lci.exe`, WSL `lci-linux`). Before = installed `lci 5b2d0a9` (Windows and WSL), as in the old reports
`out/<fx>/report.md`; for #592, #593, #595 and #615 the before is main 4e2d132b, as in the issues.

Method:
- Scope: the issues #578-#618 of sankalphs/lci that this campaign filed and that were closed as completed (41 issues).
- Driver `findings/ts_tool.py` (a copy of `tn_tool.py`): it runs each fixture with the main build on Windows and in
  WSL (Ubuntu-26.04), with `--parallel 1` and private `LCI_STATE_DIR` and `LCI_ACTIONS_DIR` (`%TEMP%\ts-state`,
  `/var/tmp/ts-state`). The tool cache is the shared one (no `TS_PRIVTOOLS`). Results: `out/ts-main/<fx>/`.
  GitHub = the recorded runs (`out/<fx>/gh.json`). `ts_tool.py cmp <fx>` prints gone / new / still diff rows
  against the old report.
- Multi-file fuzz fixtures: `findings/ts_up.py` (xk_tool per-file runs, Windows) -> `out/ts-main/<fx>/xk-tsmain.json`,
  compared with `xk-gh.json`. A row "RUN GitHub=failure lci=error:2:config.workflow_invalid" where GitHub has no
  legs is a load refusal on both sides; I count it as a match.
- Special checks: `ts_sum.py` (job summaries, #579), `ts_annot.py` (annotations), `ts_twice_fresh.sh` (two runs
  with a fresh state dir, for reuse, #595), `ts_vardup.sh` (#611 duplicates), `ts_rev.sh` (#612 without the
  refused `revwf.yml`).
- Logs: `findings/out_ts_b1.log` .. `out_ts_b6.log`.
- Scope check: all 41 issues are by the campaign account and closed as completed (`gh issue view`, each number).
- Result: 39 of 41 issues match GitHub. #612 is partly fixed: the action revision refs match, but the
  published fixture now stops at load (a regression from d987baa6 that the open #639 tracks; no new finding).
  #614 is not verifiable by a run (its fixture branches had names with NTFS-refused characters and are deleted;
  I may not create them again); the source and a unit test show the fix. Not verifiable in WSL (no go / node):
  the Linux legs of #598 and #610; their Windows legs match.

No new regressions. The #612 effect is covered by the open #639 (comment candidate).

## Fixtures

No new fixtures. All runs use the existing `fx/<fx>` branches. `ts_rev.sh` deletes `revwf.yml` in a local scratch
clone of `fx/ta-min-rev` (local commit, not pushed).

## Comment candidates

- **#639** (checked on main be10d2c9): the #612 fixture `fx/ta-min-rev` shows the same stop for a remote reusable
  workflow. On 5b2d0a9 the run went on: `revwf.yml/revwf` was a gap (`unsupported:remote-workflow-unavailable`)
  and the other jobs ran. `revwf.yml` calls `sankalphs/lci-difftest/.github/workflows/ta-called.yml@fx/ta-wf~0`. Main refuses it at
  load ("reference to workflow should be either a valid branch, tag, or commit: sankalphs/lci-difftest@fx/ta-wf~0:
  no tag or branch of that name", `internal/cli/remote.go:116`, from d987baa6). GitHub also refuses that one file,
  but it runs `rev.yml`, `revcommit.yml` and `revshim.yml` (all success). On main, `lci run` exits 2
  `config.workflow_invalid` and no job runs. `lci run --workflow rev,revcommit,revshim` (which does not select
  `revwf.yml`) also exits 2 with the same message. With `revwf.yml` deleted in a scratch clone, the other three
  workflows pass on Windows and Linux, and all markers match GitHub (`rev.ver=a`, `rev.aref=fx/ta-lib2~1`,
  `revcommit.ver=b`, `revcommit.aref=fx/ta-lib2^{commit}`, `revshim.outcome=success`). Repro: clone `fx/ta-min-rev`
  of sankalphs/lci-difftest, run `lci run --json --os-policy strict --parallel 1 --workflow rev,revcommit,revshim`.

## Notes

- **Unfiled difference, out of range** (`up-load1/x029.yml`, Windows, unchanged since 4e2d132b): `${{ -Infinity }}`
  and `${{ toJSON(-Infinity) }}`. GitHub runs the job (markers `-Infinity`). lci refuses the file:
  "Failed to parse: got unexpected character 'I' while lexing integer part of number" (false red, low). #592 does
  not list this form; #82 and #517 are about other forms. Candidate for a new issue.
- #595: `vz-hk` and `fx/vz-sane` can no longer show reuse. Both list `vz-hook`, which has an install script, and
  main refuses the reuse by design (#555): "npm ci is not reused: ... has an install script". The Windows
  "cannot find the version of npm" notice is gone in both. The check uses `fx/ut-npm` (setup-node 22, `npm ci`,
  no install scripts): run 2 reuses `npm ci` on Linux (`npm.yml/npm`) and on Windows (`npm.yml/npm` and
  `npm.yml/npmhost`), with "lci: npm ci did not run; node_modules in . is the result of an npm ci with the same
  inputs (reuse: npm-ci, ADR 0071)".
- #614: `ntfsRefStep` (`internal/runner/action.go`) fails the Windows setup step for such a ref; it runs when
  `unresolvedStep` returns nil (`internal/runner/leg.go:210-215`). Unit test `TestNTFSRefFailsWindowsSetup` in
  `internal/runner/ntfsref_test.go`. Not run (the brief forbids `go test` on the lci repo).
- #615: `outputsSize` (`internal/runner/leg.go:529`) counts 2 x (len(name) + len(value) + fixed) in UTF-8 bytes.
  `uy-jobout`, `uy-jobout2`: 0 diffs (12 and 8 before). `uy-jobout3`: the producer jobs match (`ea263000` now fails
  as on GitHub); the 9 rows left are all in job `c`, which GitHub cancels, so its markers are not comparable.
- #611: effect 1 (case) matches (`uz-min-varcase`, `uz-vars`; GitHub has more `UZ_` keys from other repo
  variables). Effect 2 (case duplicates): `.lci.yml` `vars: {UZ_D: one, uz_d: two}` gives exit 2 `config.invalid`
  ".lci.yml:3: vars "uz_d" and "UZ_D" differ only in case; GitHub variable names are unique without case", 3 of 3
  runs, Windows and Linux (`upperVars`, `internal/config/config.go:479`, 575949c2).
- **Unfiled difference, out of range** (`up-val2/prop.yml`, marker `P081j`, unchanged on 4e2d132b, 5b2d0a9 and
  main): `toJSON(github.event.head_commit.author.*)`. GitHub `["difftest@example.invalid","difftest"]` (no
  `username` key for an author without a GitHub account); lci `["x@x","x",""]`. The values are the local identity
  (environment); the extra empty `username` is a small lci difference. Low. The other `up-val2` rows (59 on
  5b2d0a9) all match now.
- #592 (before = `xk-winmain.json`, main 4e2d132b): `up-min-lit` m1 (`[Infinity]`), m2 (`[-1]`), m3
  (`[-2147483648]`) ran on 4e2d132b; on main m1-m4 are refused at load as on GitHub, and m5 (`0o17777777777`) runs
  as on GitHub. `up-load1`: X040, X046, X049, X050 ran on 4e2d132b and are refused now, as on GitHub; x029 is the
  note above (also on 4e2d132b).
- #593 (before = 4e2d132b): `up-min-ghidx` had 8 diffs (g1-g8: `[]` / `false` for `github['Event_Name']` forms);
  main: MATCH.
- #605: `us-min-underscore` matches. `us-fuzz2`: c01, c04, t26-t29, t32 are refused at load as on GitHub; t25 and t30
  have no GitHub run record (not comparable). `us-fuzz1`: t01, t02, t13, u01-u03, u06, i11 fixed; i01-i05, i07-i09,
  i13 are the ADR 0088 gap and i12 is #106/#293, as in `findings/us.md`; all unchanged.
- WSL has no `go` and no `node` on PATH. So the Linux legs of #598 (`vf v3.0.0`, `vf300`: "go is not installed or
  not on PATH") and #610 ("node is not installed or not on PATH; node actions run with the local node") fail for
  the environment. The Windows legs match.
- The WSL VM restarted twice (idle). `/tmp/ts-bin` was cleared; `ts_wsl.sh` copies the binary again. Batch 3 was
  cut by a restart; I ran its missing legs again in `out_ts_b4.log`.
- Not run (time): `ux-names`, `ta-refs` (as a full run), `uu-launch`, `uq-black` on Windows (clone failure in batch 3).
  The minimal fixtures of their issues are checked (`uq-black` = #602: `uq-min-black` on both OS).

## Checked and matching

- #578: `ug-min-gopathbin`, `ug-goenv` match (`gp_hello` is a host PATH difference, as in the UG notes).
- #579: `ui-min-maskml`; `ui-sum1`/`ui-sum2` job summaries: all `mask*` cases match on Windows and Linux.
- #580: `uf-min-emptyvf` matches.
- #581: `uf-min-pkgfields` matches.
- #582: `uf-min-devengines`: `version_number` matches; `runtime_null` gives a warning and the gap (Ruled out).
- #583: `uf-min-cachefail` matches (Windows python 3.10.18 vs 3.10.11 is the host tool version).
- #584: `uk-gl-none`, `-nomap`, `-bad`, `-bad2`, `-case`, `-nourl`: 0 diffs on Windows and Linux (6 each before);
  `uk-gl-empty` 0 before and after.
- #585, #586: `ul-min-empty`, `ul-empty` match.
- #587: `ul-min-trail`, `ul-in`, `ul-entry2` match.
- #588: `um-min-dlv4` matches. #589: `um-min-upout`, `um-ver` match.
- #590: `un-min-compshell`, `un-comp1` match.
- #591: `un-defs4`, `un-defs1` match (j9 is the #162 class).
- #592: `up-min-lit`, `up-load1` match (Windows, per file; see Notes).
- #593: `up-min-ghidx` per file: MATCH (8 diffs on 4e2d132b).
- #594: `up-min-srvnum`, `up-min-srvnum2` (per file: 17 diffs before, MATCH now).
- #595: `fx/ut-npm` twice on Windows and Linux: run 2 reuses `npm ci` (see Notes).
- #596: `uq-min-co`, `uq-co`, `uq-coiso` match.
- #597: `uq-min-py`, `uq-py` match.
- #598: `uq-min-go`, `uq-go`: Windows matches; Linux is the WSL environment (no go).
- #599: `uq-min-java`, `uq-java`, `uq-java2` match (`sd550_home_is_path` on Windows is the host JAVA_HOME).
- #600: `uq-min-uv`, `uq-uv` match. #601: `uq-min-bun`, `uq-bun` match.
- #602: `uq-min-black` (Windows, Linux) and `uq-black` (Linux) match (the "failing exit codes" rows of shim failures are an old harness artefact).
- #603: `uq-min-node`, `uq-node`, `uq-node7b` match.
- #604: `us-min-utf16b` matches.
- #605: `us-min-underscore`, `us-fuzz1`, `us-fuzz2` match (see Notes).
- #606: `us-min-hexfloat`, `us-min-hexfloat2` match. #607: `us-min-utf32b` matches.
- #608: `uu-min-longhome2` (Windows) matches.
- #609: `uu-min-homepath` 0 diffs (2 before); `uu-homepath`: `hd_only`, `hp_empty` match; `up_empty` differs only by
  the workspace path and the drive letter (GitHub `<workspace>/=|/d/bin`, lci `<workspace>/=|/c/bin`).
- #610: `ux-min-nodepath`, `ux-nodepath` Windows match (except `*_pwd`, which the control job shows too, #500).
- #611: `uz-min-varcase`, `uz-vars`, `ts_vardup.sh` (see Notes).
- #612 (partly): `ta-min-rev` without `revwf.yml`: all markers match on Windows and Linux. The published fixture
  exits 2 at load with no job (GitHub runs 3 workflows green); see the #639 comment.
- #613: `ta-min-dir` matches.
- #614: not verifiable by a run (see Notes).
- #615: `uy-jobout`, `uy-jobout2`, `uy-jobout3` (Linux; see Notes).
- #616: `uv-min-bunmulti` matches (the `uv-bun` leftovers are ADR 0069, #352, #354).
- #617: `uv-min-blackcmd`: `maskprobe=***` and a `uvblack` warning annotation on Windows and Linux.
- #618: Windows output has "would reformat enc\café.py" and "Oh no! 💥 💔 💥" as on GitHub.

## Ruled out

- #582 `runtime_null`: GitHub fails, lci passes with a warning and the gap `failure:version-mismatch`. This is
  ADR 0041 (an unreadable version request passes with the host tool), not a fix gap.
- `cif` / `z_cif` (`ul-*`): composite `if: ~` is the #104 class, out of range.
- `a.pre`, `b.pre`, `ns.pre` (`un-*`): UN finding 1, ADR 0043, not filed.
- `gp_hello` (#578), `sd550_home_is_path` (#599), Windows python 3.10.18 (#583): host environment.
- Linux legs of #598 and #610: no go / node in WSL.
- "failing exit codes GitHub=[1] lci=[]" rows: old harness artefact. Linux exit 127 vs 7 (#603): in the old report too.
- `uf-nodefile` c1 (#55) and t2 (#368): other closed issues.
- `uv-bun` leftovers: ADR 0069, #352, #354. `uv-black` leftovers: ADR 0082.
- `*_pwd` rows: #500.
- `t_dot` (`index.js/.`) Windows exit-code row (#587 fixture): unchanged since 5b2d0a9, not one of the forms in #587.
