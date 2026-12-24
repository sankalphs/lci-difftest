# LN: mutation testing of workflows (Linux)

lci main e0abca6 and 5b2d0a9. Twelve green base repositories (`findings/ln_bases`), one small edit each, GitHub against lci. Generator and compare: `findings/ln_mut.py`; index of the mutants: `findings/ln_mutants.json`; fixtures `ln-base`, `ln-b01` to `ln-b12`, `ln-more`, `ln-load`.

## Result

- **No new parity bug class.** 660 mutants on GitHub: 605 of 660 are identical in the default mode and 619 with `--isolate` (jobs, steps, printed values). Every one of the other mutants is a known issue, a documented design or a gap that lci reports.
- **Silent false greens** (GitHub refuses or fails, lci is green with no gap): 20 of 342 in the default mode, 10 of 342 with `--isolate`. All of them are also in 5b2d0a9 (its action.yml check is stricter for #1047).
- **One false red** (#1156), no crash, no hang.
- **Loader: no difference** on 8,186 first-order mutants, after one mutant of each kind of disagreement with GitHub's published parser (287 mutants) was run on GitHub, apart from the open issues #1043, #1047 and #1048. In the other kinds the published parser is wrong and lci is right. Where lci and the parser agree, only the sample was checked; there #1156 is the one case in which GitHub accepts what both refuse.
- **Edits that nobody reports:** 149 of 660 change what the run does and stay green on both sides. In 37 of them the file has a name that nothing defines. This is the one new item (`ln1`, an enhancement).

| Bases | Content |
|---|---|
| b01 | node matrix with include and exclude, job outputs, gate job |
| b02 | python, env on three levels, problem matcher, defaults |
| b03 | artifacts between jobs, pattern and merge |
| b04 | cache, cache/restore, cache/save |
| b05 | reusable workflow, two calls, secrets |
| b06 | composite action and JavaScript action with a post step |
| b07 | redis service |
| b08 | conditions, continue-on-error, `always()`, dispatch inputs |
| b09 | go and a Makefile |
| b10 | java and github-script (`remote_actions: true`) |
| b11 | matrix from a job output |
| b12 | shell release, GITHUB_ENV, step outputs |

## Detection table

`ln-more` and `ln-load` were chosen by one-off scripts, not by `gen` (which writes a new index without them).

Mutants: 516 first-order (seeded sample over operator x base, equal ones dropped), 96 second-order, 29 more edits of `call.yml` and `action.yml` (`ln-more`) and 19 that settle the parser disagreements (`ln-load`). "Fails on GitHub" = file refused + a job fails. "Changed" = still green, but a job, a step or a printed value differs from the base. Pairs are default mode / `--isolate`. Seven mutants start no run on either side (trigger or path filter); they count as same.

| Operator | Who makes it | Mutants | Fails on GitHub | Changed | Same in lci | Silent false green | False green, gap reported | False red | Other detail |
|---|---|---|---|---|---|---|---|---|---|
| uses-ver | version of an action changed | 8 | 5 (1+4) | | 4 / 4 | 4 / 4 | | | |
| uses-form | form of uses changed (no ./, no owner, .yml lost) | 11 | 11 (6+5) | | 7 / 7 | | 4 / 2 | | 0 / 2 |
| with-del | one input removed | 9 | 6 (1+5) | 2 | 7 / 7 | 2 / 2 | | | |
| body-del | run or uses line removed, block of with or env removed | 12 | 11 (3+8) | 1 | 8 / 8 | | 3 / 3 | | 1 / 1 |
| step-del | person removes a step that looks unused | 8 | 3 (0+3) | 5 | 5 / 8 | 3 / 0 | | | |
| step-move | step moved to the end or the start of the job | 8 | 5 (0+5) | 1 | 5 / 8 | 3 / 0 | | | |
| step-swap | steps reordered in a clean-up | 8 | 4 (0+4) | 2 | 5 / 8 | 3 / 0 | | | |
| needs-drop | one item of a needs list removed | 8 | 3 (0+3) | 3 | 6 / 6 | 1 / 1 | | | 1 / 1 |
| quote-flip | quotes added to or removed from a value | 10 | 4 (4+0) | | 9 / 9 | 1 / 1 | | | |
| sep-swap | hyphen for underscore or the other way (one place) | 8 | 6 (0+6) | 1 | 7 / 7 | 1 / 1 | | | |
| conc-edit | concurrency group or cancel-in-progress edited | 7 | 2 (0+2) | | 6 / 6 | | 1 / 1 | | |
| expr-wrap | ${{ }} removed or added around a value | 9 | 4 (1+3) | 4 | 8 / 9 | 1 / 0 | | | |
| indent | a line or block indented by 2 more or less | 14 | 11 (8+3) | | 12 / 12 | | 1 / 1 | | 1 / 1 |
| bool-flip | true for false | 8 | 0 (0+0) | 2 | 8 / 8 | | | | |
| bool-word | yes, on, True for true | 12 | 8 (7+1) | 1 | 12 / 12 | | | | |
| brace-del | one brace of }} lost | 7 | 5 (1+4) | | 7 / 7 | | | | |
| cachekey-edit | cache key or restore key changed | 6 | 2 (0+2) | 1 | 5 / 6 | | | | 1 / 0 |
| case-name | wrong letter case of a name (one place) | 10 | 0 (0+0) | 2 | 10 / 10 | | | | |
| case-value | wrong letter case of a value | 10 | 5 (3+2) | | 10 / 10 | | | | |
| coe-edit | continue-on-error, timeout or fail-fast changed | 7 | 2 (2+0) | | 7 / 7 | | | | |
| ctx-swap | outcome for conclusion, result for outcome | 7 | 5 (1+4) | 2 | 7 / 7 | | | | |
| ctx-typo | context or property misspelled (output for outputs) | 7 | 4 (3+1) | 2 | 7 / 7 | | | | |
| dash-del | dash of a list item lost | 7 | 6 (5+1) | | 7 / 7 | | | | |
| decl-del | required, type or default of an input removed | 7 | 0 (0+0) | | 7 / 7 | | | | |
| decl-edit | type, default or required flag changed | 17 | 9 (8+1) | 3 | 16 / 16 | | | 1 | |
| dir-shell-del | defaults, working-directory or shell removed | 12 | 9 (0+9) | | 11 / 11 | | | | 1 / 1 |
| dollar-del | $ before {{ forgotten | 8 | 4 (1+3) | 4 | 8 / 8 | | | | |
| dquote | double quotes in an expression | 7 | 7 (6+1) | | 7 / 7 | | | | |
| dup-key | line duplicated in a mapping | 8 | 8 (8+0) | | 8 / 8 | | | | |
| env-del | one env line removed | 7 | 3 (0+3) | 2 | 7 / 7 | | | | |
| env-move | env moved to another level | 8 | 3 (0+3) | 4 | 8 / 8 | | | | |
| expr-part | ${{ }} around a part of a condition | 8 | 0 (0+0) | 1 | 8 / 8 | | | | |
| fmt-key | key misspelled (need, step, run_on) | 9 | 8 (8+0) | | 9 / 9 | | | | |
| fn-status | always(), failure(), success(), cancelled() exchanged | 7 | 3 (3+0) | 3 | 7 / 7 | | | | |
| fn-typo | function name misspelled | 8 | 7 (7+0) | | 8 / 8 | | | | |
| glob-edit | glob made narrower or wider | 7 | 1 (0+1) | | 7 / 7 | | | | |
| id-del | id removed as noise | 7 | 3 (0+3) | 4 | 6 / 6 | | | | 1 / 1 |
| if-del | condition removed to test something | 8 | 0 (0+0) | 1 | 8 / 8 | | | | |
| job-del | job removed, the other jobs still name it | 8 | 5 (5+0) | 3 | 8 / 8 | | | | |
| job-dup | job copied under a new name | 8 | 0 (0+0) | 8 | 8 / 8 | | | | |
| list-scalar | list written as text | 8 | 1 (1+0) | | 8 / 8 | | | | |
| lit-quote | 'true' for true in an expression, or the other way | 8 | 6 (5+1) | 1 | 8 / 8 | | | | |
| matrix-val | matrix list value added or removed | 8 | 5 (3+2) | 2 | 8 / 8 | | | | |
| needs-del | agent removes needs to run jobs in parallel | 8 | 0 (0+0) | 6 | 8 / 8 | | | | |
| num-edit | number changed | 8 | 2 (0+2) | 2 | 8 / 8 | | | | |
| on-edit | trigger or branch filter edited | 11 | 3 (3+0) | | 11 / 11 | | | | |
| op-andor | && for || or the other way | 8 | 2 (2+0) | 2 | 8 / 8 | | | | |
| op-eq | == for != or the other way | 8 | 3 (3+0) | 4 | 7 / 7 | | | | 1 / 1 |
| op-not | ! lost | 3 | 0 (0+0) | 3 | 3 / 3 | | | | |
| output-del | one outputs line removed | 8 | 4 (0+4) | 4 | 6 / 6 | | | | 2 / 2 |
| path-edit | path with or without ./, trailing slash, absolute | 8 | 5 (0+5) | 3 | 6 / 8 | | | | 2 / 0 |
| perm-edit | permission dropped, misspelled or lowered | 7 | 3 (3+0) | | 7 / 7 | | | | |
| scalar-style | | for > or no block sign | 8 | 2 (0+2) | 3 | 6 / 7 | | | | 2 / 1 |
| script-del | line of a script removed | 7 | 5 (0+5) | 1 | 6 / 6 | | | | 1 / 1 |
| script-file | GITHUB_ENV for GITHUB_OUTPUT, or misspelled | 8 | 7 (0+7) | 1 | 6 / 6 | | | | 2 / 2 |
| script-quote | single for double quotes in a script, or quotes lost | 8 | 1 (0+1) | 1 | 8 / 8 | | | | |
| script-redirect | >> for > on a command file | 8 | 2 (0+2) | 3 | 8 / 8 | | | | |
| secrets-del | secrets line of a call removed | 4 | 3 (2+1) | | 4 / 4 | | | | |
| step-dup | copy and paste of a step, not adapted | 9 | 3 (2+1) | 6 | 9 / 9 | | | | |
| strategy-del | matrix key, include, exclude or fail-fast removed | 8 | 2 (1+1) | 4 | 8 / 8 | | | | |
| typo-artifact | letter lost in an artifact name or cache prefix (one place) | 8 | 7 (0+7) | | 8 / 8 | | | | |
| typo-env | letter lost in a variable name (one place) | 8 | 2 (0+2) | 5 | 8 / 8 | | | | |
| typo-id | letter lost in a step id (one place) | 8 | 2 (0+2) | 6 | 7 / 7 | | | | 1 / 1 |
| typo-input | letter lost in an input name (one place) | 9 | 2 (1+1) | 3 | 8 / 8 | | | | 1 / 1 |
| typo-job | letter lost in a job name (one place) | 7 | 6 (5+1) | 1 | 7 / 7 | | | | |
| typo-matrix | letter lost in a matrix key (one place) | 8 | 4 (0+4) | 4 | 6 / 6 | | | | 2 / 2 |
| typo-output | letter lost in an output name (one place) | 8 | 2 (0+2) | 5 | 6 / 6 | | | | 2 / 2 |
| typo-secret | letter lost in a secret name (one place) | 3 | 3 (2+1) | | 3 / 3 | | | | |
| var-expr | $VAR for ${{ env.VAR }} or the other way | 7 | 2 (0+2) | 3 | 7 / 7 | | | | |
| 2nd order | two edits in places close to each other | 96 | 71 (56+15) | 14 | 92 / 92 | 1 / 1 | 2 / 1 | | 1 / 2 |
| all |  | 660 | 342 (181+161) | 149 | 605 / 619 | 20 / 10 | 11 / 8 | 1 | 23 / 22 |

Load difference: 0 in all modes other than the rows counted as false green or false red. `--hosted` on b03, b05, b08 and b12 (204 mutants): 201 the same; the other three (m007, m033, m042 of b08) are the ones of the other modes.

## Which known issue is hit in daily edits

Count over the 612 sampled mutants, any mode.

| Rank | Issue | Hits | What happens |
|---|---|---|---|
| 1 | #1340 checkout missing, late, or after the first use | 9 | 9 silent false greens, default mode only: nearly half of all of that mode |
| 2 | #1314 misspelled input of a shimmed action | 9 | the warning is missing in 9; 1 is a silent false green, 1 tests another Python version |
| 3 | #962 name of a skipped matrix job | 9 | name only, all in b11 |
| 4 | #1042 shim warnings are no annotations | 8 | detail |
| 5 | reported gap (`action/checkout`, `actions/checkout @v5`, version not found, concurrency) | 7 | green but parity incomplete, so the guard refuses |
| 6 | ref of a shimmed action that does not exist (`@v99`, `@5`), ADR 0116 | 5 | silent false green in every mode; design |
| 7 | shared work tree of the default mode, README | 5 | 1 false green, 4 value differences; right with `--isolate` |
| 8 | failed row for a job that GitHub does not create (empty matrix or `runs-on`) | 5 | red on both sides |
| 9 | version input of setup-go removed, the Go of the machine is newer than that of the image (README, near #1359) | 2 | silent false green |
| 10 | #957, #1156, #1291, #1009 | 1 each | #957: silent false green; #1156: false red; the others detail |

In the 29 aimed edits: #1048 5 (4 green with a gap), #1043 1 silent false green, #1047 1.

The case #957 here is an edit that looks harmless: `needs: [detect, service]` -> `[service]` with `if: always() && needs.detect.result == 'success'`. GitHub still runs the job and it fails in a step ([run](https://github.com/sankalphs/lci-difftest/actions/runs/51559510852)); lci skips it and is green.

## Answers

For the 255 single edits that fail or are refused on both sides (`--isolate`): the edited line is named in 77, a line at most 2 away in 38, a word of the edit in 57, nothing of it in 83. 131 of them are failed jobs; 16 of those have no text at all. The 10 least helpful are in `ln_c1252.md`. 21 of the 124 refused files point more than 2 lines away (YAML structure, #1250, or the second one of two equal ids).

## Edit after a cached pass

`findings/ln_cache.py`: the base runs until it is green and stored, then each mutant replaces the file (commit, run with the leg cache), then the base again. The result is the one of `--no-cache` in all mutants of b01, b03 to b06 and b08 to b12 in the default mode, and of the same without b10 with `--isolate`. No edited run took a cached leg: the key holds the commit (ADR 0037).

## New

- `ln1` (`issues-ln.json`, fixture `ln-min-undefref`): enhancement, a warning for names that nothing in the file defines. Test script: `findings/ln_refs.py`.
- `ln_c1047.md` (fixture `ln-min-outindent`): `outputs:` indented too far in an action.yml becomes an input; lci runs the action, GitHub cannot load it (main only).
- `ln_c1252.md`: numbers and the 10 least helpful answers.

## What matched

All mutants of 42 of the 69 operators in both modes, among them: misspelled job, secret, artifact, variable and step names, letter case of names, lost `$`, brace, quote or dash, duplicate keys, wrong functions and contexts, `continue-on-error` and fail-fast edits, permissions, env moved between levels, trigger filters.

## Not verified

- Windows and macOS. Events other than `push`. Private or real marketplace actions.
- Workflow warnings of GitHub's file page (not in the API), so no line comparison for refused files.
- `--hosted` on the bases with setup actions (b01, b02, b06, b07, b09 to b11) and on b04. The cache order on b02 and b07.
- Which leg of a fail-fast matrix fails first is chance; such legs are compared by their first failed step only.
- 5b2d0a9 ran only on the 55 mutants that differ on main, not on the 605 others.

## Filing (orchestrator)
- #1453-#1453 (ln1 #1453). Comments #1047, #1252. Repro blocks repeated on e0abca6 and 5b2d0a9.
