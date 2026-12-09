# VY: YAML parsing of workflow and action.yml files (lci 5b2d0a9, Windows host + WSL Ubuntu-26.04)

Generator: `findings/vy_gen.py <fixture> [groups|case ids]` (one case per workflow file, runs-on: ubuntu-latest, local
composite actions in `.github/actions/<case>/`, callees `_<case>.yml`). Local runs: `findings/vy_tool.py local <fx>
windows all` and `findings/vy_tool.py wsl <fx>` (copy of `vk_tool.py`; one worker, `--parallel 1`; a callee is kept
only when the case file names it; `VYT_LCI=<binary>` selects the lci binary, `VYT_TAG` the json suffix). GitHub:
`vy_tool.py gh <fx>`; compare: `vy_tool.py cmp <fx>` (writes `out/<fx>/vy-report.md`). One case with its step errors:
`findings/vy_one.py <fx> <case.yml> [binary]`. Minimal fixtures: `findings/vy_min.py` (matrix ubuntu + windows,
harness `all`).
"On main" = a local build of main 19bae3c2 (`go build` into the session scratch dir), Windows host only. Code
references are to main 19bae3c2.

Areas: structural aliases (steps/env/with/job/strategy/outputs, mappings anchored in a matrix), scalar styles in typed
fields, offset-based rewrites (anchor + comment, LS/NEL/PS, astral chars, explicit keys, tabs), `<<` keys outside
env/matrix, document edges, action.yml and called-workflow readers.

All run links are `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`.

## Findings

## 1. A mapping anchored in `strategy.matrix` and used by alias as `env:`/`with:`/`outputs:` keeps scalar source text: `0x10`, `1.50`, `True` (GitHub `16`, `1.5`, `true`)

- OS: both. lci 5b2d0a9 and main 19bae3c2.
- Minimal fixture `vy-min-matrixmap` (run 48206481311); fuzz `vy-fuzz1` s05, s07, s13, s14 and `vy-fuzz2` s06, s17.
```yaml
jobs:
  a:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
        cfg: [&m {VY_P: 0x10, VY_Q: 1.50, VY_R: True, VY_S: 1e3}]
        w: [&w {x: 0x11, y: TRUE}]
    env: *m          # GitHub VY_P=16 VY_Q=1.5 VY_R=true VY_S=1000; lci 0x10 1.50 True 1e3
    outputs: *m      # needs.a.outputs.VY_P: GitHub 16, lci 0x10
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/show
        with: *w     # inputs.x: GitHub 17, lci 0x11; inputs.y: GitHub true, lci TRUE
```
- Steps: `python harness/difftest.py all vy-min-matrixmap`.
- Expected (GitHub, both OS legs): `a.VY_P="16"`, `a.VY_Q="1.5"`, `a.VY_R="true"`, `a.VY_S="1000"`, `a.VY_IX="17"`,
  `a.VY_IY="true"`, `b.VY_OUT_P="16"`, `b.VY_OUT_Q="1.5"`. Fuzz: s05 48203762104 (env), s06 48205567763 (with:), s07
  48203762252 (anchored `include` item as env: `0o17` -> `15`), s13 48203762912 (anchor nested in a matrix value as
  step env:, `-0.0` -> `0`), s14 48203762725 (outputs:), s17 48205567707 (anchor on a nested `env:` mapping of a
  matrix entry).
- Actual (lci, Windows and WSL, 5b2d0a9 and main): the source text: `0x10`, `1.50`, `True`, `1e3`, `0x11`, `TRUE`,
  `0o17`, `-0.0`. The harness pairs job `a` by name only through #38, so its markers are compared by hand from
  `out/vy-min-matrixmap/{windows,linux}.json` and the GitHub logs; job `b` shows the diff in the report.
- Matching: the same aliases with the anchor outside the matrix (s02 env, s03 with:, s11 outputs, s08 workflow env as
  step env), and a matrix-anchored mapping as a reusable call `with:` (s16: GitHub and lci `16`, `1.5`).
- Likely cause: `internal/workflow/scalar.go:373` `canonScalars` skips the whole `jobs.<id>.strategy.matrix` subtree
  (the matrix keeps typed values), and the `yaml.AliasNode` branch (`:415-438`, the #283 fix) rewrites only an alias
  of a scalar (`a.Kind != yaml.ScalarNode` returns). An alias of a mapping or sequence anchored in the matrix reaches act
  with the untyped text.
- Duplicate check: "matrix anchor mapping", "alias matrix", "anchor" on both repos. Related CLOSED: #283 (alias of a
  matrix scalar; its fix covers scalars only), Sathvikar01/lci#549. No match for a mapping alias.
- Severity: medium (wrong values reach steps; a step that compares `env.X == '16'` takes the other branch).

## 2. An anchor followed by a comment, with the value on the next line (`X: &a # c` + `0x10`), keeps the source text of the anchored scalar (GitHub `16`)

- OS: both. lci 5b2d0a9 and main 19bae3c2.
- Minimal fixture `vy-min-anchorcomment` (run 48206488294); fuzz `vy-fuzz1` u01, u02, u03, u15; `vy-fuzz2` u03, u22.
```yaml
    env:
      VY_A: &a # the value is on the next line
        0x10          # GitHub 16, lci 0x10
      VY_B: *a        # GitHub 16, lci 0x10 (main: 16)
      VY_C: &c   # comment
        1.50          # GitHub 1.5, lci 1.50
    steps:
      - uses: ./.github/actions/show
        with:
          x: &x # comment
            0x11      # GitHub 17, lci 0x11
          y: *x       # GitHub 17, lci 0x11 (main: 17)
```
- Expected (GitHub, both OS legs): `VY_A="16"`, `VY_B="16"`, `VY_C="1.5"`, `VY_IX="17"`, `VY_IY="17"`. Fuzz u22
  (48205567704): `&a # c` + `TRUE` -> `true`, `&c # c` + `-.inf` -> `-Infinity`; u15 (48203762399): `&a !!int # c` +
  `0x10` -> `16`.
- Actual (lci 5b2d0a9, Windows and WSL): `VY_A="0x10"`, `VY_B="0x10"`, `VY_C="1.50"`, `VY_IX="0x11"`, `VY_IY="0x11"`;
  u22 `TRUE`, `TRUE`, `-.inf`. On main the anchored value keeps the text and only the alias is typed
  (`VY_A="0x10"`, `VY_B="16"`; u22 `TRUE`/`true`/`-.inf`), so the two disagree.
- Matching: the same without the comment (`VY_A: &a` + `0x10` on the next line, u12: `16` on both), and a comment
  without an anchor in action.yml (f22).
- Likely cause: `internal/workflow/scalar.go:327` `skipProps` skips the anchor and tag and the blanks after them, but
  stops at `#`; `canonScalars` (`:406-414`) then does not find `n.Value` at that offset and leaves the text. The alias
  branch (`:415`) uses the alias's own place, so on main it is rewritten.
- Duplicate check: "anchor comment", "anchor" on both repos. Related CLOSED: Sathvikar01/lci#552 (anchor on the line
  before the value; this is the same with a comment between), Sathvikar01/lci#479. No open match.
- Severity: low-medium (wrong values; formatters put comments after anchors).

## 3. A raw LS, PS or NEL (U+2028, U+2029, U+0085) inside a quoted scalar shifts lci's line count: typed plain scalars after it keep their source text (`0x10`, `1.50`, `TRUE`)

- OS: both. lci 5b2d0a9 and main 19bae3c2.
- Minimal fixture `vy-min-unibreak` (run 48206496624); fuzz `vy-fuzz1` u13; `vy-fuzz2` u16, u17, u20, f21.
```yaml
    env:
      VY_X: 'a<U+2028>b'       # raw LS inside a single-quoted scalar
      VY_A: 0x10               # GitHub 16, lci 0x10
    steps:
      - env:
          VY_Y: "c<U+2029>d"   # raw PS inside a double-quoted scalar
          VY_B: 1.50           # GitHub 1.5, lci 1.50
  b:
    env: {VY_Z: 'e<U+0085>f', VY_C: TRUE}   # same line, flow mapping: GitHub true, lci TRUE
```
- Expected (GitHub, both OS legs): `VY_A="16"`, `VY_B="1.5"`, `VY_C="true"`; the quoted values match on both sides
  (`a b`, `c d`; NEL folds to a space). Fuzz: u13 48203763292, u16 48205567619 (NEL), u17 48205567467 (PS),
  u20 48205568696 (LS earlier on the same line), f21 48205567811 (action.yml: `description: 'a<LS>b'`, then
  `default: 0x10` and step env `0x11`: GitHub `16,17`, lci `0x10,0x11`).
- Actual (lci, Windows and WSL, 5b2d0a9 and main): `0x10`, `1.50`, `TRUE`; in f21 `0x10,0x11`.
- Both refuse a raw LS/NEL/PS in a comment, a plain scalar, a block scalar or a `run:` line (u04-u06, u18, u19, u21:
  GitHub "You have an error in your yaml syntax", lci "could not find expected ':'").
- Likely cause: yaml.v3 counts LS, PS and NEL as line breaks inside quoted scalars, so the following nodes get a larger
  `Line` (and a reset `Column` on the same line); `internal/workflow/load.go:1234` `lineStarts` splits on `\n` only,
  so `offset` (`:1332`) points into the wrong text and `canonScalars` (`scalar.go:406-414`) skips the edit.
- Duplicate check: "U+2028", "line separator", "NEL", "CR-only" on both repos. Same root (yaml.v3 line count vs
  `lineStarts`) as OPEN #516 (CR-only and mixed CR/LF line ends); this trigger (Unicode line breaks inside quoted
  scalars, in a file with LF line ends) is not in #516. Could be filed as a comment on #516.
- Severity: low (rare in real files).

## 4. Blanks around a step `id:` or a scalar `needs:` make lci refuse the file; GitHub trims them and runs (`id: " sid "`, `id: |` (`sid\n`), `needs: "a "`, `needs: "\ta"`)

- OS: both. lci 5b2d0a9 and main 19bae3c2.
- Minimal fixture `vy-min-trim` (run 48206503797, all 4 jobs pass on GitHub); fuzz `vy-fuzz1` t12, t13; `vy-fuzz2`
  t24, t25, t26, t29.
```yaml
  b:
    needs: "a "                 # GitHub: job b needs a
    steps:
      - id: " sid "             # GitHub: id sid, ${{ steps.sid.outputs.o }} = v
        run: echo "o=v" >> "$GITHUB_OUTPUT"
      - id: |                   # GitHub: id lit
          lit
        run: echo "o=w" >> "$GITHUB_OUTPUT"
```
- Expected (GitHub): the run passes. `steps.sid.outputs.o` = `v` (t26, 48205568089), `steps.sid.outputs.o` and
  `.conclusion` work for `id: |` (t25, 48205568661: `v`, `success`), `needs: "a "` (t24, 48205568074) and `needs:
  "\ta"` (t29, 48205567895) give `needs.a.result` = `success`; `needs: |` (t13, 48203763512) and `id: |` (t12,
  48203762249) pass.
- Actual (lci, both hosts, also main): exit 2, `config.workflow_invalid`: `The identifier ' sid ' is invalid. IDs may
  only contain alphanumeric characters, '_', and '-'...` / `job b needs "a ", which is not a job of this workflow`.
- Not trimmed on GitHub: a `needs:` sequence item (`needs: [ "a\n" ]` written as a block scalar item, t27 48205558465):
  GitHub refuses `Job 'b' depends on unknown job 'a '.`, lci refuses too (match). `shell: " bash "` runs on both (t30).
- Likely cause: step ids are checked as written in `internal/workflow/load.go:1731` `stepIDError` (and stored
  untrimmed); a scalar `needs:` is compared as written in `internal/planner/dag.go:31`.
- Duplicate check: "trim", "whitespace", "needs space", "step id whitespace" on both repos. Related CLOSED: #332
  (working-directory blanks, fixed on main), #378 (uses: blanks become gaps), #455 (matrix shell blanks). No match
  for `id:` or `needs:`.
- Severity: low (false red: lci refuses a file GitHub runs).

## 5. A later YAML document with a syntax error or an unknown alias makes lci refuse the workflow; GitHub reads only the first document and runs (also for a called workflow)

- OS: both. lci 5b2d0a9 and main 19bae3c2 (main runs a valid later document; 5b2d0a9 refuses every later
  document, #103).
- Minimal fixture `vy-min-laterdoc` (run 48206510655: job `a` passes on both OS legs); fuzz `vy-fuzz1` d02, d07, f17.
```yaml
name: laterdoc
on: push
jobs:
  a:
    ...
---
foo: [unclosed
```
- Expected (GitHub): the run passes. d02 (syntax error, 48203763246), d07 (`a: *nope`, 48203763286), f17 (called
  workflow `_f17.yml` with a broken later document, 48203762707: job `a / c` passes).
- Actual (lci, both hosts, also main): exit 2, `config.workflow_invalid`: `did not find expected ',' or ']'` /
  `unknown anchor 'nope' referenced`; for f17 the error names `_f17.yml`.
- Matching on main (not on 5b2d0a9, #103): a valid later document (d04 `--- hello`, d06 duplicate keys, d08 alias to
  an anchor of the first document) runs on GitHub and on main. An empty or comment-only first document is refused by
  both (d01, d05: GitHub `(Line: 2, Col: 1): Unexpected value ''`, main `a workflow must be a YAML mapping with on: and
  jobs:`).
- Likely cause: `internal/workflow/load.go:523` `laterDocuments`, called from `Parse` (`:198`), parses every later
  document and returns its error (added in 50afed68, "run the first YAML document and ignore a valid later one").
  Related CLOSED Sathvikar01/lci#279 ("Workflow loading accepts a malformed second YAML document") asked for this
  refusal, which is the opposite of GitHub's behavior.
- Duplicate check: "second document", "later document" on both repos. Related CLOSED: #103 (valid later document,
  fixed on main), Sathvikar01/lci#279 (made this refusal), Sathvikar01/lci#203 (config parser). Could be a comment on
  #103.
- Severity: low.

## 6. `<<` keys outside `env:`/matrix are refused (step `with:`, job `outputs:`, call `with:`, `workflow_call.outputs`, action.yml); GitHub reads `<<` as a plain key

- OS: both. lci 5b2d0a9 and main 19bae3c2 (main accepts `<<` in workflow, job and step `env:` and in the matrix only).
- Minimal fixtures `vy-min-ltwf` (run 48206517539: jobs `a` and `b / c` pass, `inputs['<<']` = `lt-out`) and
  `vy-min-ltaction` (run 48206525372: marker `lt=one,d`); fuzz `vy-fuzz1` m02, m03; `vy-fuzz2` m01, m05, f11, f20.
```yaml
  a:
    outputs:
      <<: lt-out               # needs.a.outputs['<<'] = lt-out
    steps:
      - uses: ./.github/actions/show
        with: {x: one, <<: two}
  b:
    needs: a
    uses: ./.github/workflows/_called.yml
    with:
      <<: ${{ needs.a.outputs['<<'] }}
# action.yml
inputs:
  <<: {description: lt, default: d}       # inputs['<<'] = d
runs:
  using: composite
  steps:
    - shell: bash
      env: {VY_X: '${{ inputs.x }}', <<: e}
```
- Expected (GitHub): every run passes. m01 48205567497 (step `with:`; the action sees no input `<<`, x = `one`), m02
  48203763276 (`needs.a.outputs['<<']` = `lt`), m03 48203763098 (`inputs['<<']` = `two`), f20 48205568664
  (`workflow_call.outputs.<<` -> `needs.a.outputs['<<']` = `lt`), m05 48205568125 (action.yml step env), f11
  48205568594 (action.yml input key).
- Actual (lci, both hosts, also main): workflow cases exit 2 `Unexpected value '<<': GitHub does not support YAML merge
  keys; write the keys out or use an alias for the whole value`; action.yml cases fail the step with the same text
  (`.github/actions/lt/action.yml:4`).
- Matching: `defaults.run` with `<<` (m07) and `env: {<<: {...}}` / `<<: *m` with a mapping (s15) are refused by both.
- Likely cause: `internal/workflow/load.go:454` `plainMergeKeys` turns `<<` into a plain key only in `env` mappings and
  `strategy.matrix`; `mergeKey` (`:434`) refuses every other `<<`. action.yml goes through the same check.
- Duplicate check: "merge key", "<<" on both repos. CLOSED #286 (env and matrix; fixed on main), Sathvikar01/lci#548.
  New places only; could be a comment on #286.
- Severity: low (false red).

## 7. A local action.yml that is not valid UTF-8 fails the step in lci; GitHub's action reader replaces the bad byte with U+FFFD and runs the action

- OS: both. lci 5b2d0a9 and main 19bae3c2.
- Minimal fixture `vy-min-actcp1252` (run 48206531443); fuzz `vy-fuzz1`/`vy-fuzz2` f03 (48205568627).
```yaml
# .github/actions/cp/action.yml, saved with byte 0xE9 (cp1252 é)
name: cp
description: caf<0xE9> au lait
runs:
  using: composite
  steps:
    - shell: bash
      env: {VY_A: "caf<0xE9>"}
      run: echo "DIFF::cp=$VY_A"
```
- Expected (GitHub, both OS legs): the step passes; the log has `VY_A: caf\xef\xbf\xbd` and `DIFF::cp=caf<U+FFFD>`
  (UTF-8 with replacement, not Windows-1252).
- Actual (lci, both hosts, also main): the step fails: `config.workflow_invalid: .github/actions/cp/action.yml:1:
  invalid trailing UTF-8 octet`; the next step is skipped and the job fails.
- Related: a workflow file in cp1252 runs on GitHub as Windows-1252 (#285, fixed on main for workflow files: c01
  48205568703 `café` on GitHub and main). A called workflow with a cp1252 byte is refused by GitHub (finding 8).
  So the three readers differ: workflow = Windows-1252, called workflow = refused, action.yml = U+FFFD.
- Likely cause: `internal/workflow/action.go:154` `parseAction` gives the raw bytes to yaml.v3 (no decode step like
  `workflowText`, `internal/workflow/encoding.go:19`).
- Duplicate check: "cp1252", "Windows-1252", "UTF-8", "action.yml encoding" on both repos: CLOSED #285 (workflow files
  only), #122 (file commands). No match.
- Severity: low (false red).

## 8. (main only) A called workflow with a non-UTF-8 byte runs on main (Windows-1252); GitHub refuses the caller: "error parsing called workflow ... error in your yaml syntax"

- OS: Windows host, main 19bae3c2 build. 5b2d0a9 refuses the file (matches GitHub), so the harness cannot show it.
- Minimal fixture `vy-min-calleecp1252` (byte 0xE9 only in a comment of `_called.yml`): GitHub run 48207610635,
  conclusion failure, no jobs; 5b2d0a9 exit 2 (`_called.yml:0: invalid trailing UTF-8 octet`, match); main exit 0
  (`python findings/vy_one.py vy-min-calleecp1252 ci.yml <main lci.exe>`).
- Fuzz `vy-fuzz1` f15 (env `VY_A: caf<0xE9>`, run 48203761407) and `vy-fuzz2` f19 (the byte only in a comment,
  run 48205567411): GitHub `Invalid workflow file: .github/workflows/f19-callee-cp1252-ascii-only.yml#L5 error parsing
  called workflow ".github/workflows/f19-callee-cp1252-ascii-only.yml" -> "./.github/workflows/_f19.yml" (source branch
  with sha:20b82dcc68aae817ea16daf784fc6106ee8ade26) : You have an error in your yaml syntax` (f15: the same text), no
  jobs.
- Actual (main): exit 0, jobs `a` and `a/c` pass, `VY_A="café"` (f15) and `"a"` (f19). Repro:
  `python findings/vy_one.py vy-fuzz2 f19-callee-cp1252-ascii-only.yml <main lci.exe>`.
- Likely cause: `Parse` (`internal/workflow/load.go:208`) applies `workflowText` (Windows-1252 fallback, the #285 fix)
  to every workflow file, also when it is loaded as a called workflow. GitHub's server-side reader for called
  workflows is strict UTF-8.
- Severity: low (false green, a regression of the #285 fix).

## 9. (main only) action.yml typed with workflow rules: composite env `-0x10` fails the step and `default: -0.0` gives `0`; GitHub's action reader runs `-0x10`, keeps `-0`

- OS: Windows host, main 19bae3c2 build. 5b2d0a9 matches GitHub on both.
- Minimal fixture `vy-min-actsigned` (composite step env `VY_A: -0x10`, input `default: -0.0`): GitHub run
  48207616901, both OS legs `DIFF::sg=-0x10,-0`, job passes; 5b2d0a9 MATCH on both hosts; main fails the step
  (`.github/actions/sg/action.yml:9: The value '-0x10' on line 9 and column 15 is invalid for the type
  'tag:yaml.org,2002:int'`; repro `python findings/vy_one.py vy-min-actsigned ci.yml <main lci.exe>`).
- Fuzz `vy-fuzz2` f01 (run 48205567566: step env `VY_A: -0x10`, GitHub `DIFF::f01=-0x10`, job passes) and f10 (run
  48205567685: `default: -0.0`, GitHub `inputs.e` = `-0`; the other defaults `0x10`, `1.50`, `TRUE`, `~`, `.inf` give
  `16`, `1.5`, `true`, `''`, `Infinity` on all sides).
- Actual (main): f01 the action step fails: `config.workflow_invalid: .github/actions/f01/action.yml:9: The value
  '-0x10' on line 9 and column 15 is invalid for the type 'tag:yaml.org,2002:int'`; f10 `inputs.e` = `0`.
- Likely cause: `internal/workflow/action.go:181` runs `canonScalars` on action.yml with the workflow rules of #284
  (signed hex refused) and #60 (YAML `-0.0` -> `0`). GitHub's action reader (runner side) types plain scalars too
  (`0x10` -> `16`, f08 `run: 0x10` -> `16`), but does not refuse `-0x10` and keeps negative zero.
- Severity: low (false red for f01; a wrong value for f10). Regression of the #284 and #60 fixes in action.yml.

## Fixtures

| fixture | files | windows | linux | GitHub |
|---|---|---|---|---|
| `vy-fuzz1` | 84 | diffs: s05 s07 s13 s14 (F1), u01 u02 u15 (F2), u13 (F3), t12 t13 (F4), d02 d07 f17 (F5), m02 m03 (F6), d04 d06 d08 m04 f12 f13 f14 t15d (fixed on main); local-action cases (s03 s06 u03 u14 m01 m05 f01-f11 t14) invalid on GitHub (no checkout), rerun in `vy-fuzz2` | same | runs 48203723065-48203763657 |
| `vy-fuzz2` | 40 | diffs: s06 s17 (F1), u03 u22 (F2), u16 u17 u20 f21 (F3), t24-t26 t29 (F4), m01 m05 f11 f20 (F6), f03 (F7), t14 t28 (#378 comment), f01 f02 c01 (fixed on main / main-only, see F9) | same | runs 48205558465-48205568735 |
| `vy-min-matrixmap` | 1 | F1 (job `b` markers; job `a` by hand, #38 names) | F1 | 48206481311 |
| `vy-min-anchorcomment` | 1 | F2 (5 markers) | F2 | 48206488294 |
| `vy-min-unibreak` | 1 | F3 (3 markers) | F3 | 48206496624 |
| `vy-min-trim` | 1 | F4 (lci exit 2) | F4 | 48206503797 |
| `vy-min-laterdoc` | 1 | F5 (lci exit 2) | F5 | 48206510655 |
| `vy-min-ltwf` | 1 | F6 (lci exit 2) | F6 | 48206517539 |
| `vy-min-ltaction` | 1 | F6 (step fails) | F6 | 48206525372 |
| `vy-min-actcp1252` | 1 | F7 (step fails) | F7 | 48206531443 |
| `vy-min-calleecp1252` | 1 | MATCH on 5b2d0a9 (both refuse); main runs (F8) | MATCH | 48207610635 |
| `vy-min-actsigned` | 1 | MATCH on 5b2d0a9; main fails the step (F9) | MATCH | 48207616901 |

## Comment candidates

- **#167** (wrong-typed key errors, closed): the text still differs for a quoted or block-scalar number in job
  `timeout-minutes`/`max-parallel` (t01-t04, t09): GitHub `(Line: 6, Col: 22): Unexpected value '5'`, lci 5b2d0a9 and
  main `cannot unmarshal !!str `5` into float64`. Both refuse; low.

- **#378** (uses: blanks): for a local action, `uses: "./.github/actions/show "` (trailing blank, `vy-fuzz2` t28,
  48205567771) and `uses: |` (`./.github/actions/show\n`, t14 48205567764) run the action on GitHub; in lci the step
  fails (Windows: `open ...\.github\actions\show\n\action.yml: The filename, directory name, or volume label syntax is
  incorrect.`), not a gap. Same on main.
- **#516** (CR-only line ends): finding 3 has the same root (yaml.v3 line count vs `lineStarts`) with Unicode line
  breaks inside quoted scalars, if it is not filed on its own.
- **#103** (second YAML document): finding 5 (invalid later document) if it is not filed on its own.
- **#286** (`<<` keys): finding 6 (more places) if it is not filed on its own.

## Notes

- Do not regenerate `vy-fuzz1` with `vy_gen.py`: the published branch was made before the checkout insertion and the
  batch-2 cases. `vy-fuzz2` = `python findings/vy_gen.py vy-fuzz2 s03 s06 u03 u14 m01 m05 f01 f02 f03 f04 f05 f06 f07
  f08 f09 f10 f11 t14 u16 u17 u20 u21 u22 t24 t25 t26 t27 t28 t29 t30 c01 f19 f20 f21 f22 s15 s16 s17 u18 u19`.
- `vy-min-trim` also holds `uses: "./.github/actions/show "` (the #378 comment). lci stops at the `id` error, so on the
  lci side the fixture shows only the `id` refusal; the `needs:` and `uses:` parts come from `vy-fuzz2` t24, t29, t28.
- lci keeps its run state in `<repo>/.git/lci`; the per-file runs used temp repos that are deleted, so no run logs stay.

- `vy-fuzz1` local-action cases had no `actions/checkout` step, so they fail on GitHub ("Can't find 'action.yml'"); lci
  runs local actions without a checkout (ADR 0040). They were rerun with a checkout in `vy-fuzz2`.
- The `_*.yml` callee files that GitHub refuses show as failed runs of their own on the push (`_f13`, `_f14`, `_f18`).
- Error text only (both refuse): a quoted or block-scalar number/boolean in `timeout-minutes`, `continue-on-error`,
  `fail-fast`, `max-parallel` (t01-t09, t17): GitHub `Unexpected value '5'`; 5b2d0a9 `cannot unmarshal !!str `5` into
  float64`, main the same for numbers and `Unexpected value 'true'` for booleans. t10 (flow mapping with `${{` in a
  plain scalar): both "yaml syntax" errors.
- WSL started for every run. Windows legs of ubuntu-latest cases ran with `--os-policy all` (fuzz only); the minimal
  fixtures use a matrix of both OS.

## Checked and matching

- Structural aliases: `steps: *s` (s01), `env: *e` mapping (s02), `with: *w` (s03), a whole job `b: *a` (s04), workflow
  env mapping as step env (s08), one step mapping twice (s09: `__run`, `__run_2`), twice with an `id` (s10: both refuse,
  "may not be used more than once"), `outputs: *o` (s11), `strategy: *st` (s12), matrix mapping as call `with:` (s16).
- Scalars in action.yml: typed defaults `0x10`/`1.50`/`TRUE`/`~`/`.inf` (f10), `run: 0x10`/`1.50` typed to `16`/`1.5`
  (f08), flow-style action.yml (f07), UTF-16 LE BOM (f05), `%YAML 1.2` directive and a later document (f06, f09: both
  fail), duplicate input (f04: both fail), null input key (f02: GitHub fails; 5b2d0a9 runs, main fails = fixed).
- Called workflows: typed `with:`, input default and output value (f16: `16`, `17`, `18`), duplicate env key (f18:
  both refuse).
- `run: 0x10`/`1e3`/`True` with a custom shell (t15: `16`, `1000`, `true`); hex/exp plain `timeout-minutes` (t16);
  `shell: |` (t11) and `shell: " bash "` (t30); step `name: 0x10` (t22); `if: |`/`>+` with `${{ false }}` + newline
  (t19-t21: skipped on both); `continue-on-error: "${{ true }}"` (t23).
- Offsets: LS escape ` ` in a double-quoted scalar (u07), astral characters before a typed value in a flow line
  (u08, u14), explicit keys `? VY_A` (u09), tab separators (u10), several typed values on one flow line (u11), anchor
  with the value on the next line and no comment (u12).
- Raw LS/NEL/PS in a comment, plain scalar, block scalar or `run:` line (u04-u06, u18, u19, u21): refused by both.
- Document edges: `...` then a comment (d03), empty or comment-only first document (d01, d05: both refuse).

## Ruled out

- Fixed on main (5b2d0a9 differs, main matches GitHub): every valid later document (d04, d06, d08; #103), `<<` in step
  and callee `env:` (m04, f12; #286), callee null key / signed hex (f13, f14; #281, #284), workflow file in cp1252
  (c01; #285), `run: -0.0` (t15d; #60), `working-directory: |` (`sub\n`, t18; #332), null input key in action.yml
  (f02), wrong-key step errors (t05, t07; #167).
- Signed hex in a called workflow (f14): GitHub refuses `The value '-0x10' ... is invalid`; 5b2d0a9 runs it, main
  refuses (fixed by #284).
