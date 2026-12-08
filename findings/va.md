# VA: job summaries and problem matchers

lci 0.0.0-dev+5b2d0a9 (Windows and WSL). Area: `GITHUB_STEP_SUMMARY` lifecycle and read errors, problem matcher
commands, annotation counts. 5 fixtures. No new issue: every difference has the root of an open issue
(#243, #356, #99). lci has no matcher engine at 5b2d0a9 (#96), so all matcher annotation cases are #96.

No numbered findings.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| va-sum-life | 1 diff (`s3.files_in_dir`, ruled out) | 1 diff (same) | https://github.com/sankalphs/lci-difftest/actions/runs/48028035525 |
| va-sum-fs | MATCH (Windows ACL case broken by MSYS path conversion of `/deny`; redone in va-min-sumread) | 3 diffs (#243 comment) | https://github.com/sankalphs/lci-difftest/actions/runs/48028043243 |
| va-match | 17 diffs (#356 comment; `ok.json`/`patsev.json` had a broken escape, so `a_abs`/`a_bs`/`a_dotdot`/`r_okfile`/`a_patsev`/`lines` are #356 bad-JSON cases) | 17 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/48028050685 |
| va-match2 | MATCH | 1 diff (`a_bs`, #356 comment) | https://github.com/sankalphs/lci-difftest/actions/runs/48028450943 |
| va-min-sumread | 1 diff (`acl`, #243 comment) | 2 diffs (`chmod`, `loop`, #243 comment) | https://github.com/sankalphs/lci-difftest/actions/runs/48028459217 |

## Comment candidates

- **#243** (summary replaced by a directory fails the step): the same `read` closure
  (`internal/runner/step.go:513-523` at 5b2d0a9, any non-ENOENT error goes to `errList`) also fails the step when the
  summary file cannot be read. GitHub's `CreateStepSummaryCommand` catches the error, adds an error annotation and the
  step passes. Minimal fixture `fixtures/va-min-sumread` (branch `fx/va-min-sumread`), run
  https://github.com/sankalphs/lci-difftest/actions/runs/48028459217:
  - Linux `chmod 000 "$GITHUB_STEP_SUMMARY"`: GitHub `success` +
    `##[error]Failed to create step summary using 'GITHUB_STEP_SUMMARY': Access to the path '.../step_summary_<guid>' is denied.`;
    lci `failure`: `##[error]read GITHUB_STEP_SUMMARY: open /tmp/lci-.../_runner_file_commands/step_summary_1: permission denied`.
  - Windows `icacls $env:GITHUB_STEP_SUMMARY /deny "${env:USERNAME}:(R)"` (pwsh): GitHub `success` + the same error
    annotation (`D:\a\_temp\...`); lci `failure`: `read GITHUB_STEP_SUMMARY: open C:\...\step_summary_2: Access is denied.`
  - Linux symlink loop (`ln -s "$GITHUB_STEP_SUMMARY" "$GITHUB_STEP_SUMMARY"`): GitHub `success` +
    `Failed to create step summary ...: Too many levels of symbolic links`; lci `failure`
    (`too many levels of symbolic links`).
  - Linux symlink to a directory: GitHub `success`, no annotation (skips like a directory); lci `failure` (the #243 case).
  - A dangling symlink passes on both (GitHub adds `Failed to create step summary ...: Could not find file`; lci
    reads ENOENT and skips silently, see #99 below).
  Fix as proposed in #243/#456: keep a summary read error out of `errList`; print it as an `##[error]` line only.
- **#356** (bad `::add-matcher::` file passes): more GitHub failure cases, all `success` in lci on both hosts
  (`fixtures/va-match`, run https://github.com/sankalphs/lci-difftest/actions/runs/48028050685; `fixtures/va-match2`,
  run https://github.com/sankalphs/lci-difftest/actions/runs/48028450943). GitHub texts after
  `Unable to process command '...' successfully.`:
  - `"severity":"fatal"` at matcher level: `Matcher 'vasev' contains unexpected default severity 'fatal'`;
  - two patterns set `file`: `The property 'file' is set twice`;
  - last pattern `loop: true` without `message`: `The loop pattern must set 'message'`;
  - `"regexp":""`, no `regexp`, or `message: 7` with one group: `The property 'message' is set to N which is out of range`
    (GitHub checks group numbers against the regex group count);
  - `"problemMatcher": {...}` (object, not array): `Cannot deserialize the current JSON object ...`;
  - the path is a directory (`::add-matcher::.github/m`): `Access to the path '.../.github/m' is denied.` (both OSes);
  - Linux only: `::add-matcher::.github\m\ok.json` (backslashes): `Could not find file '.../.github\m\ok.json'`
    (Windows passes on both);
  - `::remove-matcher::<file>` (by file, not owner) loads the file too: a missing file
    (`Could not find file ...`), bad JSON, or a directory fails the step on GitHub; lci passes.
    Boundary: `::remove-matcher::.github/m/badsev.json` (valid JSON that `add-matcher` refuses for its default
    severity) passes on GitHub, so remove only parses the file and does not validate it. A fix must not validate on
    remove. Note: `remove-matcher` by file is another command than the #356 title (`add-matcher`); the orchestrator
    may file it as a comment on #356 or as a new low issue.
  Accepted on GitHub (match): matcher `message: "1"` as a string, unknown keys, `fromPath` group, `{}`,
  `{"problemMatcher":[]}`.
- **#99** (runner-made annotations): `Failed to create step summary using 'GITHUB_STEP_SUMMARY': ...` (error
  annotation, step passes) for an unreadable, looping or dangling summary symlink; and the warning
  `Either specify an owner name or a file path in ##[remove-matcher] command. Both values cannot be set.`
  (`::remove-matcher owner=vaok::.github/m/ok.json`, step passes on both). lci makes none. Minor.

## Notes

- GitHub job summary text cannot be read without a login: the anonymous run page
  (`/actions/runs/<id>`, `summary_partial`, `job_groups_batch`) does not hold the summary, and
  `/actions/runs/<id>/jobs/<job>/summary_raw` is 404. A unique token written to the summary of
  va-sum-life (run 48028035525) is not in the page HTML. So summary content, BOM, CRLF and masking were compared only by
  what later steps read (byte dumps), not by the rendered summary.
- Not retested on purpose: a step summary of 1 MiB or more (hangs the GitHub job, yk.md; the limit message is #99;
  o-summary run 47663725670 shows `got 1100k` and `got 1024k` aborts).
- Matcher cases not run because they hit #96 only: matcher annotations for ANSI-coloured lines, masked values,
  owner override, persistence across steps and composites, setup-node/python/go matchers (o-match covered these on
  GitHub; lci makes 0 matcher annotations).
- Not run: annotation caps and annotation file paths (covered by #203, #359, #357 and the ym.md path table);
  "many steps" with summaries (nothing a step can see); a composite action's relative `::add-matcher::` path
  (resolved against the workspace like `a_wd`; a missing file is #356).
- Cleanup: Windows work dirs and temp files are deleted. WSL did not start at the end ("Catastrophic failure",
  CreateVm/ConfigureNetworking), so `~/difftest-work/fx_va-*` (5 dirs) stay in WSL. Remove them later with
  `rm -rf /home/sankalp/difftest-work/fx_va-*`. Tool cache: no VA fixture uses setup-* actions or pip; a
  modification-time check found no new entries from VA (WSL `_lci/pip` changed at 09:10 UTC; cause not checked).
- lci logs of failed steps: `lci logs <wf>/<job> --leg N --step N --tail N` in the kept work dir.

## Checked and matching

- `GITHUB_STEP_SUMMARY` lifecycle (va-sum-life, both OSes): each step starts with an empty file (size 0) and a new
  path in the same directory; earlier files keep their content in later steps; a local node action main and post each
  get their own file (post path differs from main, post file empty at start, post reads the main and an earlier step's
  file); composite inner steps and a nested composite step each get their own empty file, distinct from the main's;
  a failed `continue-on-error` step keeps its written file; a whitespace-only summary passes.
- Encoding seen by a later step (byte dumps): pwsh `Out-File -Append` (UTF-8 no BOM, `\n` on Linux, `\r\n` on
  Windows), `-Encoding utf8BOM -Append` to a non-empty file (no BOM written), Windows PowerShell 5 `Out-File`
  (UTF-16LE with BOM `ff fe`), cmd `echo x>> file` (`\r\n`): all bytes equal.
- File command directory deleted (`rm -rf $(dirname $GITHUB_STEP_SUMMARY)`), RUNNER_TEMP emptied, RUNNER_TEMP
  removed (markers `rmdir.gone=yes`, `rmtemp.left=0`, `rmtempall.gone=yes` on GitHub and lci, both OSes): the next
  steps (bash and pwsh) get fresh files; GITHUB_ENV and GITHUB_OUTPUT writes work.
- `r_badsevfile`, `r_both`, `r_ownerblank`, `a_strnum`, `a_frompath`, `a_unknownkeys`, `a_emptylist`, `a_emptyobj`:
  `success` on both.
- `::add-matcher::` with a valid file: workspace-relative, absolute, `..` segments, from a step with
  `working-directory: sub` (resolved against the workspace), `::remove-matcher::<valid file>`,
  `::remove-matcher owner=x::`, `::remove-matcher owner= ::` (GitHub warns, passes): step `success` on both.
- Symlink to a regular file as the summary, a deleted summary: `success` on both.

## Ruled out

- `s3.files_in_dir` (count of `step_summary_*` files in `_runner_file_commands` after 9 steps): GitHub 14, lci 6.
  GitHub makes files for its own setup/composite wrapper steps; the names (GUID vs step number) are internal. No step
  sees a difference in its own file.
- `va-sum-fs` Windows `unread` case: `icacls ... /deny` in Git bash failed with exit 87 on both sides (MSYS turned
  `/deny` into a path); a fixture bug, redone in pwsh in va-min-sumread.
- `va-match` valid-file cases failed on GitHub because the files had `\d`/`\w` (a write escape bug of mine); redone
  in va-match2 (match except Linux `\` path).
