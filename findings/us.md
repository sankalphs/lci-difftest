# US: workflow-file YAML details, round 2 (lci 5b2d0a9, Windows host + WSL Ubuntu-26.04)

Generator: `findings/us_gen.py <fixture> [case ids]` (one case per workflow file, runs-on: ubuntu-latest;
`us-fuzz1` = `cases()`, `us-fuzz2` = `cases2()`), `python findings/us_gen.py min` writes the minimal fixtures (matrix
ubuntu-latest + windows-latest, run with `python harness/difftest.py all <fx>`).
Driver for the fuzz fixtures: `findings/us_tool.py` (= `xk_tool.py` with one lci run at a time, `--parallel 1`, and a
read-only-safe rmtree): `python harness/difftest.py publish <fx>`, then `python findings/us_tool.py local <fx> windows
all`, `... wsl <fx> all`, `... gh <fx>`, `... cmp <fx>` (report `out/<fx>/xk-report.md`). GitHub error texts:
`xr_cmp.errs('<fx>')` (writes `out/<fx>/xr-errs.json`). Windows legs of ubuntu-latest fuzz cases ran with
`--os-policy all`. lci `0.0.0-dev+5b2d0a9` on both hosts. WSL started for every run.

## Findings

## 1. UTF-16 workflow file (BOM, LE or BE): typed scalars keep source text (`0x10`, `True`, `1.50`) and a lone `if: ${{ 'false' }}` step or job runs

- OS: both. lci 5b2d0a9. Main (4e2d132b) has the same code path by source (`internal/workflow/encoding.go`
  `workflowText` keeps a BOM'd UTF-16 file as raw bytes, "yaml.v3 reads UTF-16"); not run on main.
- Severity: medium. A step or job that GitHub skips runs in lci (`if: ${{ 'false' }}`), and env/with values differ.
- Minimal fixture `us-min-utf16b`: `utf16.yml` is UTF-16 LE with BOM (`.gitattributes` `*.yml -text`, blob bytes
  checked: `ff fe 6e 00 ...`); `utf8.yml` is the same text in UTF-8 (control).

```yaml
name: utf16
on: push
jobs:
  t:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    env:
      X_A: 0x10
      X_B: True
      X_C: 1.50
    steps:
      - if: ${{ 'false' }}
        run: echo 'DIFF::utf16.iflit=ran'
      - shell: bash
        run: echo "DIFF::utf16.env=$X_A,$X_B,$X_C"
```

- Steps: `python findings/us_gen.py min`, `python harness/difftest.py all us-min-utf16b`.
- Expected (GitHub, both OS, utf16.yml run 48244376664): the `if:` step is skipped; `utf16.env=16,true,1.5` (same as
  the UTF-8 control, run 48244376570).
- Actual (lci, Windows and WSL): the `if:` step runs (`utf16.iflit=ran`); `utf16.env=0x10,True,1.50`. The UTF-8
  control matches GitHub.
- More evidence (fuzz, both hosts): UTF-16 LE `us-fuzz1` u01 (48242108710), UTF-16 BE u02 (48242108829), UTF-16 BE +
  CRLF u06 (48242108921): also an anchored `&a 1e3` and its alias `*a` stay `1e3` (GitHub `1000`). A job-level
  `if: ${{ 'false' }}` in UTF-16 LE (`us-fuzz2` u09, 48243658123): GitHub skips job `t`, lci runs it. The same content
  in UTF-8 + CRLF (u04) and UTF-8 BOM with a one-line flow workflow (u05, `us-fuzz2` u07) matches.
- Likely cause: `internal/workflow/load.go:85` reads the bytes and `Parse` (`:127`) gives them to yaml.v3, which
  decodes UTF-16 itself. `canonScalars` (`internal/workflow/scalar.go:263`, the `bytes.HasPrefix(raw[from:],
  []byte(n.Value))` check at ~`:307`) and `unwrapIfs` (`load.go:~1786`, `scalarEnd`) map yaml.v3 line/column to
  UTF-8 bytes with `lineStarts`/`offset` (`load.go:849`, `:938`); in UTF-16 bytes the text never matches, so no edit
  is made and the old (source-text / string-literal) reading stays. The other raw passes (`inlineStrippedAnchors`,
  `serviceOverrides`, `environmentDeployments`) have the same limit by source (not tested). A fix: decode a UTF-16 (and UTF-32) file to UTF-8
  before `Parse`.
- Duplicate check: "UTF-16", "encoding workflow file", "byte order mark workflow" on both repos: none. Same mechanism,
  other triggers: #516 (CR-only line ends, closed), #548 (LS/PS/NEL), #547 (anchor + comment). #285 (cp1252) is the
  non-UTF-8 reader. XR checked UTF-16 only with plain strings (`xr-fuzz2` f01/f02: match).

## 2. `timeout-minutes: 1_0` / `1_0.5`, `cancel-timeout-minutes: 1_0`, `max-parallel: 1_0` run green in lci; GitHub refuses the file ("Unexpected value '1_0'")

- OS: both. lci 5b2d0a9. Main has the same `strconv.ParseFloat` paths (`internal/runner/control.go:158`,
  `internal/planner/plan.go:1364`); not run on main.
- Severity: medium-low (false green: GitHub never starts the workflow).
- Minimal fixture `us-min-underscore` (`tmo.yml`; `ok.yml` is the control with `10` / `16`):

```yaml
name: tmo
on: push
jobs:
  t:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    timeout-minutes: 1_0
    runs-on: ${{ matrix.os }}
    steps:
      - timeout-minutes: 0x_10
        run: echo 'DIFF::tmo.ran=yes'
```

- Steps: `python findings/us_gen.py min`, `python harness/difftest.py all us-min-underscore`.
- Expected (GitHub): workflow file issue, no jobs: `Invalid workflow file: .github/workflows/tmo.yml#L1 (Line: 8,
  Col: 22): Unexpected value '1_0', (Line: 11, Col: 26): Unexpected value '0x_10'` (run 48243964285). Control
  `ok.yml` runs (48243966051).
- Actual (lci, Windows and WSL): exit 0, both legs of `tmo.yml` pass.
- Fuzz (both hosts, one case per file, GitHub texts from the run pages):
  - lci green, GitHub refuses: job `timeout-minutes: 1_0` (t01 48242097827, `Unexpected value '1_0'`), step
    `timeout-minutes: 1_0` (t02 48242099636), `cancel-timeout-minutes: 1_0` (t13 48242104069), job
    `timeout-minutes: 1_0.5` (t28 48243650100), `strategy.max-parallel: 1_0` (t32 48243652764, `(Line: 7, Col: 21):
    Unexpected value '1_0'`; lci runs with `strategy.max-parallel` = `10`). An earlier `max-parallel: 1_0` file (t03)
    got no GitHub run at all.
  - lci fails the job at run time, GitHub refuses the file: job `timeout-minutes: 0x_10` (t26 48243648444,
    `Unexpected value '0x_10'`) and `0b1_0` (t29 48243655935). A step `timeout-minutes: 0x_10` is a reported error and
    the step runs without a timeout (`internal/runner/step.go:113`, ADR 0086), so the leg passes.
  - Match (both run): `+5`, `0o10`, `1e1`, `10.`, `010`, step `0x10`; max-parallel `0x2`, `+2`, `2.0`, `0o2`, `1e0`, `2`;
    `fail-fast: TRUE`/`False`. Both refuse: `max-parallel: 0x_2`, `fail-fast: 1`, job `continue-on-error: 0`.
- Likely cause, two stages: (1) at load, `canonScalar`/`plainLiteral` (`internal/workflow/scalar.go:79`) leave `1_0`
  as a string (right for string fields: GitHub keeps `1_0` in env), and the typed decode of the number fields is
  yaml.v3's, which resolves `1_0`, `0x_10`, `0b1_0` as YAML 1.1 integers, so the file loads (a form yaml.v3 cannot
  resolve, `0x1p4`, fails there: `cannot unmarshal !!str ... into float64`, finding 3). Nothing checks for a YAML 1.2
  core number as GitHub's reader does. (2) at run time, `minutesNumber` (`internal/runner/control.go:112`) and
  `intValue` (`internal/planner/plan.go:1096`) read the source text with `strconv.ParseFloat`, which takes Go literal
  syntax: `1_0` = 10, `1_0.5` = 10.5 (green); `0x_10`, `0b1_0` are errors (job fails at run time).
- Duplicate check: "underscore", "1_0" on both repos: none for number fields. Related: #284 (signed/upper-case hex,
  refused class), #83 (fractional timeout), #104 (`.inf`/`~`), #70 (call input `1_0`, noted by R as a variant),
  #260 (dispatch defaults YAML 1.1, other reader).

## 3. (low) Plain hex floats `0x1p4`, `0x10p0`, `0x1.8p1` are numbers on GitHub (16, 16, 3); lci keeps the text in env and refuses `timeout-minutes: 0x1p4`

- OS: both. lci 5b2d0a9; main has the same `hexRE` (`^0x[0-9a-fA-F]+$`, `internal/workflow/scalar.go:27`).
- Minimal fixtures: `us-min-hexfloat2` (env only) and `us-min-hexfloat` (job `timeout-minutes: 0x1p4` + env).

```yaml
    env:
      X_A: 0x1p4
      X_B: 0x10p0
      X_C: 0x1.8p1
    steps:
      - shell: bash
        run: echo "DIFF::hexf2.env=$X_A,$X_B,$X_C"
```

- Expected (GitHub): `hexf2.env=16,16,3` on both OS (run 48244425439). `timeout-minutes: 0x1p4` runs, job passes,
  env `16,16` (run 48243971255; fuzz t24 48243658083).
- Actual (lci, both hosts): `hexf2.env=0x1p4,0x10p0,0x1.8p1`; the timeout file is refused: exit 2
  `config.workflow_invalid` `hexf.yml:8: cannot unmarshal !!str `0x1p4` into float64` (with #49 the whole run stops).
- Likely cause: `matchInteger`/`matchFloat` (`internal/workflow/scalar.go:99`, `:118`) know no hex float form, and
  yaml.v3 cannot decode `0x1p4` into the float field. GitHub's reader evidently takes the .NET/Go-style hex float.
- Duplicate check: "hex float", "0x1p", "hexadecimal" on both repos: none. Related: #284, #82.

## 4. (low) A UTF-32 workflow file (BOM, LE or BE) is refused by lci ("control characters are not allowed"); GitHub reads it and runs

- OS: both. lci 5b2d0a9; main `workflowText` keeps a file that starts with `FF FE` raw (UTF-32 LE starts with it),
  so yaml.v3 still gets UTF-32 bytes.
- Minimal fixture `us-min-utf32b`: the `us-min-utf16b` text encoded as UTF-32 LE with BOM `ff fe 00 00`.
- Expected (GitHub, run 48244433128): both legs pass, `utf32.env=16,true,1.5`, the `if: ${{ 'false' }}` step skipped.
- Actual (lci, both hosts): exit 2, `config.workflow_invalid`: `.github/workflows/utf32.yml:0: control characters are
  not allowed`; with #49 no other workflow runs.
- Fuzz: UTF-32 LE u03 (48242109080), UTF-32 BE u08 (`00 00 fe ff`, 48243658064): GitHub runs, lci refuses.
- Likely cause: yaml.v3 reads only UTF-8 and UTF-16; lci passes the raw bytes (`internal/workflow/load.go:85`,
  `Parse` `:135`). Same fix as finding 1 (decode by BOM before `Parse`).
- Duplicate check: "UTF-32" on both repos: only #309 (step stdout BOM) and Sathvikar01/lci#908 (file commands). None.

## Fixtures

| fixture | files | windows | linux | GitHub |
|---|---|---|---|---|
| `us-fuzz1` | 70 | 26 diff files: u01 u02 u06 (F1), u03 (F4), t01 t02 t03 t13 (F2), i01-i05 i07-i09 i13 (ADR 0088 gap), i11 i12 (#106/#293), b04 k07 t11 t12 t21 t22 t23 (both refuse; lci exit 2 vs GitHub failure, text only) | same 26 | 69 runs (t03: none), e.g. 48242108710 |
| `us-fuzz2` | 15 | t28 t32 (F2), t26 t29 (F2, lci run-time failure), t24 (F3), u08 (F4), u09 (F1), c01 (#129), c04 t27 (both refuse), t25 t30 (no GitHub run) | same | 13 runs, e.g. 48243652764 |
| `us-min-utf16b` | 2 | F1 (iflit + env markers) | F1 | 48244376664 (utf16), 48244376570 (utf8 control) |
| `us-min-underscore` | 2 | F2 (`tmo.yml` legs pass in lci) | F2 | 48243964285 (refused), 48243966051 (control) |
| `us-min-hexfloat2` | 1 | F3 (env marker) | F3 | 48244425439 |
| `us-min-hexfloat` | 1 | F3 (lci exit 2) | F3 | 48243971255 |
| `us-min-utf32b` | 1 | F4 (lci exit 2) | F4 | 48244433128 |
| `us-min-utf16`, `us-min-utf32` | - | invalid (generator bug: `if: ${ 'false' }`); replaced by `-b` | - | 48243959361, 48243960742, 48243977055 |

## Comment candidates

- **#167** (wrong-typed key errors, closed): a number in a step `continue-on-error` (`1`, `0x1`, `1.0`; t11, t22, t23):
  GitHub `(Line: 7, Col: 28): Unexpected value '1'` (48242101100, 48242094569), lci 5b2d0a9 `Unknown Property run
  (column 9)` at the next line. Job `continue-on-error: 0` / `fail-fast: 1`: lci `cannot unmarshal !!int `0` into
  bool`, GitHub `Unexpected value '0'` (48242102625, 48242105712). Both refuse; text only, low.
- **#293**: step `continue-on-error: ${{ 'true' }}` (one-line, i11 48242088311): GitHub refuses the file `(Line: 7,
  Col: 28): Unexpected value 'true'`; lci 5b2d0a9 runs, the step fails at run time ("gives string 'true', not a
  boolean"), job red. The same as a `>-` block scalar (i12 48242089847): main folds only one-line literals (ADR 0088
  line 19), so the block form likely still runs on main.
- **#106**: the string literal `'true'` (not only `'yes'`) in `continue-on-error` is refused by GitHub (i11, i12).

## Notes

- `if:` with a lone string literal in a block, multi-line plain or multi-line quoted scalar (`if: >-` / `|-` / `|`
  + `${{ 'false' }}`, `if: ${{` + newline + `'false' }}`, `if: "${{` + newline + `'false' }}"`, job-level `>-`;
  i01-i05, i08, i09: GitHub skips, lci runs; i07 `>-` `${{ 'x' }}`: GitHub refuses "Unrecognized named-value: 'x'",
  lci runs; i13 `>-` `${{ '' }}`: GitHub runs, lci skips) is the documented limit of ADR 0088 ("Only one-line plain
  `if:` scalars are rewritten; a quoted or block `if:` with a lone literal keeps the old reading", also on main). Not
  reported as a finding. `if: |` + `${{ 'false' }}` + final newline is skipped on GitHub too (i08, 48242108806).
- GitHub created no run for 3 of 85 fuzz files (t03 `max-parallel: 1_0`, t25 step `timeout-minutes: 0x_10`, t30
  `timeout-minutes: 0X10`); the same `max-parallel: 1_0` in t32 got a normal "Invalid workflow file" run. Push-time
  flake on GitHub's side, not an lci matter.
- Not retested (covered by earlier children, see `findings/r.md`, `xr.md`, `vy.md`): anchors/aliases/merge keys,
  duplicate keys, double-quoted escapes (`\x41`, `\u`, `\U`, `\N`, `\_`, `\L`, `\P`, `\e`), document markers,
  YAML tags, null/empty scalars, non-ASCII job ids and step names, BOM-less UTF-16.
- m09 (expression with a newline inside a string literal, piped to `od`) printed no marker on any side: no evidence.
- Evidence logs: `findings/out_us_1.log` (`us-fuzz1` compare), `out_us_2.log` (`us-fuzz2` compare), `out_us_3.log`
  (minimal fixture reports), `out_us_4.log` (GitHub "Invalid workflow file" texts from the run pages).
- On Windows, `xk_tool.run_file` left `%TEMP%\xk-*` dirs with read-only `.git\objects` (`shutil.rmtree(...,
  ignore_errors=True)`); `us_tool.py` now clears the read-only bit. The leftovers from the `us-fuzz1` Windows run were
  removed (see the final report).

## Checked and matching

- Block scalars in `run:` (script file bytes as hex, both OS): `|+` with trailing blank lines (b01), `>` with
  more-indented lines (b02), `|2` with a leading blank line and a more-indented first line (b03).
- Block scalars in `env:` (hex): `|-2` with leading blank line, `|2+` (b06), `>` with a tab-led line and a trailing tab
  (b07), `>` with leading blank lines, `>-` with trailing spaces (b08).
- `with:` into a local composite action (hex of `inputs.*`): double-quoted `\t`, `é`, `\` line continuation,
  single-quoted folding with a blank line, multi-line plain with blank lines, `0x10` (b09); `|+`/`>` holding
  `${{ }}`, a plain `${{ format(` split over two lines, `True` (b10). Values seen (GitHub = both hosts): b09
  `x\tyéz`, `p\nq`, `r s\nt`, `16`; b10 `e\n\n`, `f g\n`, `h`, `true`. A tab as the first content character of a block
  scalar (b04): both refuse ("found a tab character"; GitHub "error in your yaml syntax on line 19").
- Expressions over two lines: in a `run: |` (m01), env `>-` (m02), a string literal holding a newline (m03),
  `if: |` multi-line expressions true/false (m04, m05), multi-line plain (m07), `|+`/`>` with `${{ }}` (m08).
- Keys/structure: quoted keys (`"on"`, `"runs-on"`, `'steps'`, `"if"`, `"env"`, k01), flow-sequence `steps` with
  a quoted `if:` literal (k02), comments in odd places (k03), explicit `? if` key with `${{ 'false' }}` (k04), a 100 KB
  run line (k05), plain `a#b`, `a :b`, `http://a:b`, `-a`, `?a`, `:a`, `a ,b]`, `a<TAB>#b` (k06), `---` + `...`
  (k08), explicit keys incl. a block-scalar key (k09), flow env over three lines with typed values (k10). Key
  `"runs-on "` (trailing blank): both refuse (k07).
- Encodings: UTF-8 + CRLF with typed values, anchor/alias and an `if:` literal (u04), UTF-8 BOM + flow mapping on
  line 1 (u05), UTF-8 BOM + whole workflow as one flow mapping with an `if:` literal (u07).
- Typed fields: see finding 2 "Match"; `concurrency.cancel-in-progress: TRUE` (c03); `continue-on-error: TRUE` (t17).

## Ruled out

- ADR 0088 gap: `if:` lone literal in non-one-line styles (Notes).
- Known: `cancel-in-progress: yes` runs in lci, GitHub refuses (c01, 48243644105) = #129. `continue-on-error:
  ${{ 'true' }}` = #106/#293 (comment candidate). `0X10` (t30) = #284 class (no GitHub run here).
- Both refuse (text differs only): b04, k07, t11, t12, t21, t22, t23, c04, t27.
