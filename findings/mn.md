# MN: metamorphic tests, lci main e0abca6

Linux only (Ubuntu 24.04 host). A workflow is changed in a way that must not change what GitHub does. lci runs both forms and the results are compared:
job and leg names, conclusions, skip reasons, step rows with outcome and conclusion, `DIFF::` markers, annotations, job outputs, gaps, missing secrets.
Names that a transformation adds start with `zq` and are taken out before the comparison. GitHub decided each difference that was not explained by my own change.

Tools: `findings/mn_meta.py <fixture> -t <names|all>` (transformations, run modes, comparison), `findings/mn_rel.py` (base and variants side by side for one GitHub push),
`findings/mn_expr.py` + `mn_exshow.py` (random expressions, each in ten places), `findings/mn_srv.py` + `mn_srvshow.py` (random expressions in job `name:`, `if:`, `continue-on-error:`),
`findings/mn_stat.py` (random conditions with status functions), `findings/mn_try.py` (one run by hand). They need `MNS=<work folder>`.

## Findings

1. **mn1** (low): A status function inside an index (`fromJSON(...)[failure()] == 'on'`) does not count as one for GitHub, so the step or job is skipped after a failure; lci runs it. Fixture `mn-min-statusindex`. Not main only.
2. **mn2** (low): Negative zero, rest of #406 and #60: `-0 && x` and `x || -0` give `0` in lci and `-0` on GitHub; a matrix value `-0.0` from `fromJSON` names the leg `(-0)`, GitHub `(0)`. Fixture `mn-min-negzero`. Not main only.

Bodies: `findings/issues-mn.json`. No comment candidates.

## Transformations

99 transformations and run modes, 11051 cases (one workflow file with one transformation). 1719 raw differences (rows, not files); after triage only mn1 and mn2 are left as bugs.
"race" = two jobs or legs write the same file in the shared workspace, or an output of the matrix leg that ends last; the documented shared mode allows it.
"GitHub" = the `mn-rel*` fixtures that checked the relation there; `-` = a run mode of lci, nothing to check.

| name | change | GitHub | bases | cases | differences | reason |
|---|---|---|---|---|---|---|
| anchor | anchors and aliases | rel1 | 10 | 212 | 0 |  |
| bg | background step and `wait:` right after it | rel2 | 3 | 50 | 0 |  |
| blank | folder with blanks, quotes, `$`, umlaut | - | 3 | 51 | 2 | folder name in a marker |
| bracket | `a.b` to `a['b']` | rel1 | 10 | 212 | 0 |  |
| cache | second run from the leg cache | - | 4 | 52 | 356 | cached legs have no steps to compare; conclusions and outputs agree |
| call | workflow to called workflow | rel1, rel3 | 7 | 201 | 40 | leg names of called matrix jobs (#886); rows of skipped legs; race |
| case | names in upper case | rel1 | 4 | 52 | 0 |  |
| chain | chain of about 10 | rel1, rel3, rel6 | 10 | 212 | 26 | as its parts |
| chain2 | chain with matrix and call | rel1 | 4 | 52 | 87 | as `mx1` |
| chain3 | chain with calls and comments | rel1 | 10 | 212 | 139 | as `call`; 44: my emitter put a comment into a block scalar |
| chain4 | chain of the literal moves | rel2, rel3 | 4 | 52 | 51 | as `steplit` |
| comment | comments at every place | rel9 | 4 | 52 | 0 |  |
| comp | run step to composite action | rel1, rel6, rel7 | 10 | 212 | 17 | `continue-on-error` that reads `steps.*` (#297), `github.action`: same on GitHub |
| comp3 | the same, nested three deep | rel1 | 10 | 212 | 18 | as `comp`; 1: race |
| conc | unique `concurrency:` groups | rel9 | 6 | 152 | 0 |  |
| defaults | default values written out | rel2, rel3 | 3 | 50 | 0 |  |
| defdown | workflow defaults to jobs and steps | rel1 | 4 | 52 | 0 |  |
| defup | step shell to job defaults | rel1 | 4 | 52 | 0 |  |
| dq | all scalars in double quotes | rel9 | 4 | 52 | 0 |  |
| dupjob | every job twice | rel1 | 7 | 201 | 16 | job id in a marker; one fixed port on one host |
| empty | empty `env:`/`with:`, unused ids | rel1 | 4 | 52 | 0 |  |
| env | about 45 host environments (HOME, TMPDIR, umask, locale, TZ, stdin) and 85 git settings | - | 2 | 553 | 88 | 60: a relative TMPDIR; 28: race |
| envdown | workflow env to every job | rel1 | 10 | 212 | 1 | race |
| envfile | job env through `GITHUB_ENV` | rel8 | 8 | 161 | 25 | as `shellx`; `github.action` |
| envlit | literals from env | rel2, rel7 | 9 | 210 | 6 | names of `cancel:` steps, see "Notes"; 1: race |
| envup | step env to the job | rel1 | 10 | 212 | 0 |  |
| exenv | literal operands to env | rel2, rel7 | 9 | 210 | 1 | race |
| exlit | literal operands to `fromJSON`/`format` | rel2 | 9 | 210 | 0 |  |
| file | script to a file | rel1 | 4 | 52 | 0 |  |
| flow | flow style | rel1, rel7 | 10 | 212 | 3 | 2: my emitter quotes an empty `push:`; 1: race |
| fold | `run:` folded (`>`) | rel1 | 4 | 52 | 0 |  |
| gt | `>-`/`\|+` forms | rel1 | 10 | 212 | 0 |  |
| ienv | the same with `--isolate` | - | 1 | 264 | 108 | 60: a relative TMPDIR; 48: absolute `GIT_DIR`, known #1072 |
| ifand | `x && true` | rel9 | 10 | 212 | 0 |  |
| ifbare | `${{ x }}` to `x` | rel9 | 4 | 52 | 0 |  |
| ifcaps | status functions in other letter case | rel1 | 4 | 52 | 0 |  |
| ifcase | `case(!!(x), true, false)` | rel2 | 10 | 212 | 1 | race |
| iffj | `fromJSON(format('[{0}]', x))[0]` | rel1 | 4 | 52 | 0 | none in lci, but GitHub differs: **mn1** |
| iffmt | `format('{0}', x) == 'true'` | rel2 | 4 | 52 | 0 |  |
| ifnn | `!!(x)` | rel9 | 7 | 201 | 1 | race |
| ifor | `x \|\| false` | rel9 | 4 | 52 | 0 |  |
| ifrt | `fromJSON(toJSON(x))` around the parts | rel1 | 4 | 52 | 10 | text of the skip reason |
| ifsuccess | `success()` written out | rel9 | 4 | 52 | 1 | text of the skip reason |
| iftrue | `if: true` added | rel9 | 4 | 52 | 0 |  |
| ifwrap | `if: x` to `if: ${{ x }}` | rel3 | 10 | 212 | 3 | 2: `${{ 'false' }}` is text, same on GitHub; 1: race |
| inlit | literals of a called workflow from an input | rel2 | 8 | 201 | 0 |  |
| irepo | the same with `--isolate` | - | 1 | 28 | 8 | folder name in a marker |
| iso | `--isolate` | - | 10 | 212 | 357 | `checkout` with `path:` works only there (documented gap); 349: container job in a used slot (#1028) |
| joborder | order of the jobs | rel9 | 4 | 52 | 0 |  |
| jobs | one lci call for each job (`--job`) | - | 2 | 9 | 13 | only the run totals; same rows |
| js | run step to JavaScript action | rel1, rel3, rel7 | 4 | 52 | 13 | annotation "Process completed with exit code", same on GitHub |
| json | JSON | rel1 | 10 | 212 | 4 | 2: my emitter quotes an empty `push:`; 2: race |
| keyorder | key order in jobs and steps | rel9 | 4 | 52 | 0 |  |
| leaf | flow style for the innermost maps | rel9 | 4 | 52 | 0 |  |
| link | folder behind a symbolic link | - | 6 | 200 | 2 | folder name in a marker |
| lit | literal to `${{ 'literal' }}` | rel9 | 10 | 212 | 1 | race |
| litcase | literal to `case()` | rel9 | 4 | 52 | 3 | name of a skipped job (#962) |
| litfmt | literal to `format()` | rel9 | 4 | 52 | 3 | name of a skipped job (#962) |
| litjoin | literal to `join()` | rel1 | 4 | 52 | 3 | name of a skipped job (#962) |
| litjson | literal to `fromJSON()` | rel3 | 4 | 52 | 3 | name of a skipped job (#962) |
| litrun | literal in a script to an expression | rel1 | 4 | 52 | 0 |  |
| mx1 | job to matrix of one leg | rel1 | 4 | 52 | 86 | documented gap: called workflow in a matrix with needs; leg names |
| mxall | whole matrix from `fromJSON` | rel2, rel3 | 9 | 210 | 1 | `num (-0)`: **mn2** |
| mxexc | one more value, excluded again | rel8 | 2 | 9 | 1 | race in one marker |
| mxinc | vectors to an include list | rel8 | 2 | 9 | 1 | race in one marker |
| mxval | one value from an expression | rel2 | 3 | 50 | 1 | `num (-0)`: **mn2** |
| mxvec | one vector from `fromJSON` | rel2 | 3 | 50 | 1 | `num (-0)`: **mn2** |
| needs | string or list; reversed list | rel2 | 6 | 59 | 4 | order of `needs.*` follows the list, same on GitHub |
| needslit | literals from an output of a new first job | rel2, rel7 | 3 | 50 | 10 | caller `name:` with `needs` (#1130), names of skipped jobs, `-0` |
| noopjob | jobs that do nothing | rel9 | 4 | 52 | 0 |  |
| noopstep | a step that does nothing between all steps | rel1, rel2, rel9 | 10 | 212 | 8 | `github.action` counts steps; 1: race |
| one | one lci call for each file | - | 2 | 9 | 13 | only the run totals; same rows |
| onpush | forms of `on: push` | rel2 | 3 | 50 | 0 |  |
| outcrlf | outputs with CRLF | rel8 | 3 | 10 | 18 | the CR stays in the value, same on GitHub |
| outexpr | job outputs through more expressions | rel1 | 10 | 212 | 20 | my transformation forgot parentheses in `case()`; race |
| outhd | outputs in heredoc form | rel8 | 8 | 161 | 24 | 18: as `shellx`; step names show the script |
| outpf | outputs with `printf` | rel8 | 3 | 10 | 0 |  |
| par | step alone in a `parallel:` group | rel2 | 3 | 50 | 0 |  |
| par1 | `--parallel 1` | - | 3 | 51 | 0 |  |
| par8 | `--parallel 8` | - | 9 | 203 | 1 | race |
| paren | redundant parentheses | rel1 | 10 | 212 | 0 |  |
| plan | `lci plan` against the run | - | 5 | 18 | 0 | 0 wrong names or decisions; the plan shows jobs that the run could only skip later |
| repo | 15 forms of the repository (worktree, shallow, submodule, packed ...) | - | 2 | 126 | 18 | folder name in a marker; ignored file; race |
| rjob | job ids renamed | rel1 | 10 | 212 | 1 | race |
| rmatrix | matrix keys renamed | rel9 | 4 | 52 | 0 |  |
| rstep | step ids renamed | rel1 | 10 | 212 | 0 |  |
| runson | string, list, mapping, expression | rel1 | 10 | 212 | 1 | race |
| same | file written again by my emitter | rel9 | 4 | 52 | 0 |  |
| setout | `::set-output` | rel8 | 3 | 10 | 4 | deprecation annotation, same on GitHub |
| shellx | builtin shells as custom commands | rel8 | 8 | 161 | 19 | 18: base changed during the run, 0 when repeated; race |
| slash | `./x` to `./x/` | rel1 | 4 | 52 | 5 | the text of the warning holds the path |
| space | blanks and newlines between tokens | rel9 | 4 | 52 | 12 | two matrix legs copy into one shared workspace (race) |
| sq | all scalars in single quotes | rel9 | 4 | 52 | 0 |  |
| steplit | literals from an output of a new first step | rel2 | 3 | 50 | 22 | the new step in `toJSON(steps)` |
| strat | whole `strategy:` from `fromJSON` | rel2 | 3 | 50 | 1 | `num (-0)`: **mn2** |
| twice | second run in the same clone | - | 2 | 7 | 3 | a script that counts files in the shared workspace |
| ucomp | setup, cache, artifact step to composite action | rel6 | 3 | 11 | 1 | race |
| unusedin | unused inputs and outputs | rel1 | 4 | 52 | 33 | `toJSON(inputs)` shows them |
| views | `--events` and envelope against `result.json` | - | 3 | 149 | 0 |  |

`ctrform` and `ctrenv` (forms of `container:` and `services:`; env of the job to `container.env`) ran on `mn-b3` only: `ctrenv` 0 differences; `ctrform` fails for a service given as `fromJSON(...)`, which is the known #993 (GitHub runs it: `mn-rel7`).

## Bases

| fixture | files | legs | markers |
|---|---|---|---|
| pn-f5 | 42 | 291 | 1618 |
| mh-b6 | 9 | 37 | 500 |
| xm-fuzz | 142 | 58 | 58 |
| mn-b2 | 7 | 44 | 60 |
| pn-real1 | 4 | 28 | 54 |
| pn-real2 | 3 | 22 | 41 |
| mn-base | 2 | 18 | 50 |
| ni-fuzz5 | 1 | 7 | 28 |
| mn-b3 (containers, services, docker actions) | 1 | 7 | 20 |
| mn-b4 (setup-node, setup-python, setup-go) | 1 | 4 | 16 |

Not every base ran with every transformation; the column "bases" gives the number. Fewer base files than the 40 to 80 fixtures of the plan: 10 fixtures with 212 files.
Tried and left out: `nx-gen1`, `nx-gen2` (over 100 s for one variant), `qf-fuzz2` (files at the size limit, my form is larger), `vh-fuzz1`, `vy-fuzz1` (GitHub refuses files of them, so the whole run is refused), `us-fuzz1` (not UTF-8), `nu-f*` (they write to /tmp).

## Checked against GitHub

| fixture | what | GitHub jobs | result |
|---|---|---|---|
| mn-rel1, mn-rel2, mn-rel3 | 36, 20 and 9 variants of mn-base and mn-b2 | 577, 324, 336 | relations hold; lci agrees apart from mn1, mn2 and the leg names of #886 |
| mn-rel6 | mn-b4, 4 variants | 16 | agrees apart from documented setup gaps; a local action after a checkout with `path:` is no valid variant |
| mn-rel7 | mn-b3, 9 variants | 64 | agrees apart from #993 and the row "Pull alpine:3.20" |
| mn-rel8 | mn-base, output and env forms, include/exclude | 144 | agrees apart from #886 |
| mn-rel9 | mn-base, the 21 remaining transformations | 361 | relations hold; agrees apart from #886 |
| mn-exg40 to mn-exg43 | 4 x 200 random expressions, each in env, `with:`, script, `if:`, job env, job output and inside 7 other expressions | 44 | agrees apart from mn2 and the key order of `toJSON` of a context (documented, ADR 0117) |
| mn-srv2, mn-srv4, mn-srv10 | 3 x 80 random job names, `if:` and `continue-on-error:` | 249 | agrees; the shown name of a skipped job is #962 |
| mn-status | 27 conditions with status functions, step and job | 29 (2 runs) | mn1 |
| mn-stat1, mn-stat2 | 2 x 40 random conditions with status functions, step, composite step and job | 132 | agrees apart from mn1 |

lci against itself only: 31 more seeds of `mn_expr.py` and 15 of `mn_srv.py` (about 12,000 values and 1,200 jobs). Only the forms of `-0` differed between places.

## What the plan says

`lci plan` against `lci run` on 5 bases: no job that the plan skips and the run executes. The plan differs only where the answer comes from outputs of other jobs: a matrix from `needs` is one row without values, and jobs whose `if:` or caller is decided at run time are shown as `run`.

## Traps, true on GitHub too

- `${{ 'false' }}` as a whole `if:` is the text `false`.
- `continue-on-error: ${{ steps.x... }}` on a composite step reads the steps of the action (#297).
- `needs.*` lists in the order of `needs:`; `github.action` counts steps; a job output of a matrix comes from the leg that ends last.
- A CR at the end of an output line stays in the value.
- A step before the checkout fails when `defaults.run.working-directory` names a folder of the repository.

## Notes, no issue

- Name of a `wait:`, `cancel:` or `wait-all:` step with an expression (`mn-ctlnames`, https://github.com/sankalphs/lci-difftest/actions/runs/51501057435): GitHub shows `format('stop {0}', env.X)`, lci shows `stop ${{ env.X }}`. Neither evaluates it. The same kind of difference as #962.
- `services:` entries from `fromJSON` fail with "invalid reference format": known, #993.
- A relative `TMPDIR` (`../tmprel`) makes the checkout fail in lci. No GitHub counterpart; not examined.

## Not verified

- `git refs migrate` (reftable) is not in the git of the host.
- `conc` and the run modes have no GitHub check of their own reason codes.
- A move of the branch name (branch renamed) and `--job` with `--isolate` were not tested.
- The cause given for each finding is from reading the code.
- 5b2d0a9 ran only the two minimal cases.

## Filing (orchestrator)
- #1312-#1313 (mn1 #1312, mn2 #1313). Both fixtures repeated on e0abca6 and 5b2d0a9 (mn-min-negzero there without the case() line).
