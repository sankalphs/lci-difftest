# VK: workflow and action.yml YAML parsing (lci 5b2d0a9, Windows host + WSL Ubuntu-26.04)

Generator: `findings/vk_gen.py <fixture>` (one case per workflow file, runs-on: ubuntu-latest, local composite
actions in `.github/actions/<case>/`). Local runs: `findings/vk_tool.py local <fx> windows all` and
`findings/vk_tool.py wsl <fx>` (copy of `xk_tool.py` with one worker and `--parallel 1`); GitHub: `vk_tool.py gh <fx>`;
compare: `vk_tool.py cmp <fx>` (writes `out/<fx>/vk-report.md`). Markers come from a python step that prints every
`VK*` process variable (no `toJSON(env)`).

Areas: action.yml (typed and block defaults, required forms, outputs, step env, anchors/aliases/merge keys, key case,
CRLF/CR/BOM/no final newline/two documents/tabs), key case in workflows, CR-only and mixed line ends, expressions
split across lines in block scalars, typed `if:` literals, matrix numbers in expressions, flow/JSON workflows,
comments, job/step ids, odd env names.

## Findings

## 1. A workflow or action.yml with CR-only (or mixed CR/LF) line ends keeps the source text of typed scalars: `0x10`, `True`, `1.50` (GitHub `16`, `true`, `1.5`)

- OS: both. lci 5b2d0a9 (Windows and WSL). Still present on main (a9c78a00, built in the scratchpad: same markers).
- Fixtures: `vk-fuzz1` files `r01-cr-typed`, `r02-mixed-typed`, `r04-bom-cr-typed`, `r05-cr-with-typed`, `a06-act-cr`,
  `a09-act-mixed-eol`; minimal `vk-min-creol` (CR-only workflow + CR-only local action; `lf.yml` + `lf` action are the
  same bytes with LF, as a control).
```yaml
# .github/workflows/creol.yml, every line ends with a lone CR (\r), no \n
on: push
jobs:
  t:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    env:
      VK_HEX: 0x10
      VK_BOO: True
      VK_FLT: 1.50
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/cr     # action.yml also CR-only: inputs x default 0x10, y default True, step env VK_E: 1e3
      - run: echo "DIFF::wfenv=$VK_HEX,$VK_BOO,$VK_FLT"
# .github/actions/cr/action.yml step: run: echo "DIFF::act=${{ inputs.x }},${{ inputs.y }},$VK_E"
```
- Steps: `python findings/vk_min.py`, then `python harness/difftest.py all vk-min-creol` (the fixture has
  `.gitattributes` `* -text`, so the CR bytes reach GitHub unchanged).
- Expected (GitHub, both OSes): `wfenv=16,true,1.5`, `act=16,true,1000`, the same as the LF control.
  https://github.com/sankalphs/lci-difftest/actions/runs/48091352526 (creol), https://github.com/sankalphs/lci-difftest/actions/runs/48091352755 (lf control).
  Fuzz: r01 https://github.com/sankalphs/lci-difftest/actions/runs/48086987133, r02 (mixed CRLF/CR/LF)
  https://github.com/sankalphs/lci-difftest/actions/runs/48086987186, r04 (BOM + CR) 48086987452, r05 (`with:` values)
  48086987773, a06 (action.yml CR) 48086991867, a09 (action.yml mixed) 48086987641.
- Actual (lci, Windows and WSL): `wfenv=0x10,True,1.50`, `act=0x10,True,1e3`; the LF control matches GitHub. In the fuzz
  files every typed value on a line after the first lone CR keeps its text: `0o17` (GitHub `15`), `1e3` (`1000`), an
  anchored `&an 0x11` and its alias (`17`), `with: {x: 0x10, y: True}` -> inputs `0x10`/`True`. CRLF files match
  (r03, a05, a07). Run passes on both sides, so a step that compares or computes with the value gets another result.
- Impact: low-medium. CR-only files are rare (old Mac editors, some generators), but the error is silent.
- Likely cause: `internal/workflow/load.go:849` `lineStarts` splits only at `\n`, and `offset` (`:938`) stops at `\n`.
  yaml.v3 also counts a lone CR as a line break, so for every scalar after the first lone CR, the line number of the
  node does not map to the right byte offset. `canonScalars` (`internal/workflow/scalar.go:263`) then finds no match
  (`bytes.HasPrefix` check) and leaves the text. The same `lineStarts`/`offset` pair is used by the other raw-text
  rewrites of `Parse` (`unwrapIfLiterals`, service `command`/`entrypoint`, `environment.deployment`), so they may miss
  CR-only files too (not tested).
- Duplicate check: "carriage return", "CR line", "line endings", "CR-only" on both repos: #236 (lone CR in step
  output, other area), #252 (CRLF in run scripts, closed). No match. XR's f03/f30 used CR-only files with block scalars
  only (no typed values), so they matched.

## 2. `if: -.inf` (a YAML float, not an expression) makes lci refuse the workflow; GitHub reads the number -Infinity (truthy) and runs the step (low; borderline, see ADR 0024)

- OS: both. lci 5b2d0a9; still refused on main (a9c78a00). `if: .inf`, `if: .nan` and `if: +.inf` (also refused by
  5b2d0a9) run on main, so only the negative form is left.
- Fixtures: `vk-fuzz1` `y03-step-if--dotinf`; `vk-fuzz2` `y30` (`-.inf`), `y31` (`-.Inf`); minimal `vk-min-neginf`.
```yaml
    steps:
      - if: -.inf
        run: echo "DIFF::neginf=ran"
      - run: echo "DIFF::after=ran"
```
- Steps: `python findings/vk_min.py`, then `python harness/difftest.py all vk-min-neginf`.
- Expected (GitHub, both OSes): both steps run, `neginf=ran`, `after=ran`.
  https://github.com/sankalphs/lci-difftest/actions/runs/48091385272; fuzz y03 https://github.com/sankalphs/lci-difftest/actions/runs/48086991543,
  y30 48091340794, y31 48091340317.
- Actual (lci, Windows and WSL): exit 2 `config.workflow_invalid`: `neginf.yml:13: Failed to parse: got unexpected
  character 'I' while lexing integer part of number, expecting '0'..'9' (column 13)`. No job runs (false red).
- Likely cause: `canonScalars` rewrites the plain scalar `-.inf` to the text `-Infinity`
  (`internal/workflow/scalar.go:50` `literalText`), and the `if:` text is then parsed as an expression; the act lexer
  reads `-` as the start of a number and then fails on `I`.
- Documented gap: ADR 0024 says "`-Infinity` has no act form and is still refused" (expression number literals). So
  the expression form `${{ -Infinity }}` is ruled out (see `## Ruled out`). This finding is the YAML form only: the
  user writes a YAML float, not an expression, and lci's own rewrite makes the refused text. It could be fixed apart
  from the lexer (for example rewrite `if: -.inf` to a truthy form such as `true`, since GitHub treats it as truthy).
  The orchestrator can decide if this is a new issue or a comment on the ADR gap.
- Duplicate check: #104 (closed: `if: ~`/`''`, `timeout-minutes: .inf`), #82 (closed: number literals in
  expressions), #81 (fromJSON Infinity). None has `if: -.inf`.

## 3. A YAML anchor anywhere in a local action.yml runs in lci; GitHub cannot load the action ("Anchors are not currently supported") (false green)

- OS: both. lci 5b2d0a9 (Windows and WSL); same on main (a9c78a00: b01, b03-b05 pass).
- Fixtures: `vk-fuzz2` `b01-act-anchor-only` (`default: &d dx`), `b03-act-anchor-steps-seq` (`steps: &s`),
  `b04-act-anchor-runs` (`runs: &r`), `b05-act-anchor-description` (`description: &dd d`); `vk-fuzz1` a14, a15, a16,
  a27 and `vk-fuzz2` b02 (anchor + alias) fail on both sides; minimal `vk-min-actanchor`.
```yaml
# .github/actions/anch/action.yml   (no alias anywhere; the anchor alone is enough)
name: a
description: d
inputs:
  x:
    default: &d dx
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::anch=${{ inputs.x }}"
# workflow: checkout, uses: ./.github/actions/plain (same file without &d), uses: ./.github/actions/anch, run: echo "DIFF::after=ran"
```
- Expected (GitHub, both OSes): the action step fails at load: `Failed to load .../action.yml`, `Anchors are not
  currently supported. Remove the anchor 'd'`; the job fails. The same for an anchor on `runs:`, on the `steps:`
  sequence, on `description:`, on an input default, in `x-defs:` (a27), with or without an alias. Workflow files accept
  anchors; the runner's action.yml reader does not.
  b01 https://github.com/sankalphs/lci-difftest/actions/runs/48091340399, b03 48091341037, b04 48091340494,
  b05 48091341000; a14 https://github.com/sankalphs/lci-difftest/actions/runs/48086987718 (anchor + alias, both fail).
  Minimal `vk-min-actanchor`: https://github.com/sankalphs/lci-difftest/actions/runs/48092153033 — ubuntu leg: `plain`
  success, `anch` failure (anchor message), `after` skipped, job failure; the windows leg was cancelled by fail-fast.
- Actual (lci, Windows and WSL): b01, b03, b04, b05 run the action, `VKI_X=dx`, job success. Minimal: exit 0,
  `plain=dx`, `anch=dx`, `after=ran` on both hosts. With an alias lci fails
  too, but with act's schema text (`Expected a scalar got alias`, `Unknown Property steps`), not GitHub's message.
- Impact: medium for action authors: anchors are a common way to share `env:`/`with:` blocks, and lci says the
  action works while GitHub fails every job that uses it. Remote actions are read by the same function (inference).
- Likely cause: `internal/workflow/action.go:125` `parseAction` (read via `ReadLocalAction`) checks one document,
  repeated keys and `<<`, but never looks for `yaml.Node.Anchor`; act's decoder accepts anchors (and fails on some
  aliases only by chance of its schema).
- Duplicate check: "anchor", "Anchors are not currently supported", "action.yml anchor" on both repos: only workflow
  anchor issues (#283, Sathvikar01/lci#479, Sathvikar01/lci#552, Sathvikar01/lci#551, all about workflow files). No match.

## 4. A matrix number keeps its full double value in step expressions; on GitHub a step sees the number rounded to 15 significant digits (`G15`), so `==` gives another result (low)

- OS: both. lci 5b2d0a9 and main (a9c78a00), Windows and WSL: same markers.
- Fixtures: `vk-fuzz2` `y40-matrix-numbers-expr`; minimal `vk-min-bignum2` (runs on 5b2d0a9). `vk-min-bignum` is the
  first version: 5b2d0a9 refuses it at load because of the literal `1.23456789012346E+19` (fixed on main, see Ruled out).
```yaml
jobs:
  s:
    name: s ${{ matrix.x }}
    strategy:
      matrix:
        x: [123456789.1234567, 123456789.1234568, 12345678901234567890]
    runs-on: ubuntu-latest
    steps:
      - env:
          A: ${{ matrix.x == 123456789.1234567 }}
          B: ${{ matrix.x == 123456789.1234568 }}
          G: ${{ matrix.x == 123456789.123457 }}
          D: ${{ matrix.x == 12345678901234567890 }}
          E: ${{ matrix.x == 12345678901234600000 }}
          X: ${{ matrix.x }}
        run: echo "DIFF::s${{ strategy.job-index }}=$X,$A,$B,$G,$D,$E"
# job t (same file): matrix os x v: [[12345678901234567890, 123456789.12345678, 0.1, 9007199254740993, 1e300]]
#   C1 v[0] == 12345678901234567890, C2 v[0] == 12345678901234600000, C3 v[1] == 123456789.12345678,
#   C4 v[1] == 123456789.123457, C6 v[3] == 9007199254740992, C7 v[3] == 9007199254740993,
#   C9 fromJSON('[123456789.12345678]')[0] == 123456789.12345678, J toJSON(matrix.v)
```
- Steps: `python harness/difftest.py all vk-min-bignum2`.
- Expected (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/48094064995
  - job s: three legs (the first two are two legs, as in Sathvikar01/lci#581), but each step sees the rounded value:
    `s0=123456789.123457,false,false,true,false,false`, `s1=123456789.123457,false,false,true,false,false`,
    `s2=1.23456789012346E+19,false,false,false,false,true`.
  - job t (both OSes): `C1=false C2=true C3=false C4=true C6=false C7=false C9=true`,
    `J=[ 1.23456789012346E+19, 123456789.123457, 0.1, 9.00719925474099E+15, 1E+300 ]`.
  - So the leg keeps its own identity, but the matrix value given to the steps is the `G15` number: it equals the
    rounded literal (G, E, C2, C4) and not the source literal (A, B, D, C1, C3, C6, C7). `fromJSON` keeps the full
    value (C9 true), so the rounding is in the matrix context only.
  - Also vk-min-bignum https://github.com/sankalphs/lci-difftest/actions/runs/48092436065 and fuzz2 y40
    https://github.com/sankalphs/lci-difftest/actions/runs/48091340457 (`VK_C7` false).
- Actual (lci, both hosts): `s1=123456789.123457,false,true,false,false,false`,
  `s2=1.23456789012346E+19,false,false,false,true,false`; job t `C1=true C2=false C3=true C4=false C6=true C7=true
  C9=true`, and `J` is the same `G15` text as GitHub. lci prints the rounded value but compares the full value.
  (The harness keys legs by name, and s0 and s1 have the same name, so the lci s0 marker is not in the report.)
- Impact: low. A matrix number with more than 15 significant digits (long numeric ids, big version numbers) compares
  differently in `if:` and other step expressions, so a step can run in lci and be skipped on GitHub.
- Relation: ADR 0087 and Sathvikar01/lci#581 (closed, from source reading) say a matrix number keeps its full double
  value, with `123456789.1234567` and `123456789.1234568` as two legs. The two legs are confirmed here; the value that
  the steps see is not. The fix must keep full values for leg expansion and give `G15` values to the step context.
  A job-level `if:` or job `name:` (evaluated on the server, #315) was not tested.
- Duplicate check: "matrix precision", "significant digits", "float precision", "matrix number",
  "1.23456789012346E+19", "large integer": #314 (closed, fromJSON big integers), #406 (`-0`), #315 (server rules),
  Sathvikar01/lci#581, Sathvikar01/lci#582, Sathvikar01/lci#590 (closed, leg expansion and key types). No match.

## Fixtures

| fixture | files | windows | linux | GitHub |
|---|---|---|---|---|
| `vk-fuzz1` | 110 | diffs: r01 r02 r04 r05 a06 a09 (F1), y01-y03 (F2; y01/y02 fixed on main), a03b a03c (#507), a20 (#508), y21 (#204), k15-k20 (error text, fixed on main), w10 r06 (Windows artifacts) | same, without w10 r06 | runs 48086871162-48086991867 (y20 cancelled: 48086987526) |
| `vk-fuzz2` | 29 | diffs: b01 b03 b04 b05 (F3), c01-c03 (#508), c04-c08 (#507), y30 y31 (F2), y32 y33 (ADR 0024 gap), y34 (fixed on main), y40 (F4) | same | runs 48091340240-48091341152 |
| `vk-min-creol` | 2 | F1 | F1 | 48091352526, 48091352755 |
| `vk-min-required` | 1 | #507 | #507 | 48091364639 |
| `vk-min-defaultcase` | 1 | #508 | #508 | 48091373756 |
| `vk-min-neginf` | 1 | F2 | F2 | 48091385272 |
| `vk-min-actanchor` | 1 | F3 | F3 | 48092153033 |
| `vk-min-neginfexpr` | 1 | ADR 0024 gap | ADR 0024 gap | 48092161738 |
| `vk-min-bignum` | 1 | refused on 5b2d0a9 (`E+` literal, fixed on main); F4 on main | same | 48092436065 |
| `vk-min-bignum2` | 1 | F4 | F4 | 48094064995 |


## Comment candidates

- **#507** (`required:` values): more forms that fail the step in lci and run on GitHub, all in a local composite
  action: `required: 1` (fuzz1 a03b, https://github.com/sankalphs/lci-difftest/actions/runs/48086987467), `'true'`
  (a03c, 48086987096), `maybe` (c04, 48091340867), `[a]` (c05, 48091340240), `{a: b}` (c06, 48091340732), `''` (c07,
  48091340730), `2` (c08, 48091340647); minimal `vk-min-required` (`1`, `'true'`, `maybe`,
  https://github.com/sankalphs/lci-difftest/actions/runs/48091364639). GitHub does not validate `required:`. Matching:
  `yes`, `TRUE`, `~`, `on` (a03a/d/e/f) and `required: ${{ }}` (c09, fails on both).
- **#508** (key case of `default:`): also for a composite action and for `dEfAuLt:` (c01 `Default` 48091340440, c02
  `DEFAULT` 48091340492, c03 `dEfAuLt` 48091340423, fuzz1 a20 48086987798; minimal `vk-min-defaultcase`
  https://github.com/sankalphs/lci-difftest/actions/runs/48091373756). GitHub gives `dx`, lci `''`.
- **#204** (name edge cases): a step `name: ~` is shown as `run` on GitHub and as `Run echo e` in lci (fuzz1 y21,
  https://github.com/sankalphs/lci-difftest/actions/runs/48086987752). Display only.

## Notes

- GitHub run y20 (fuzz1: matrix with `.inf`, `-.inf`, `.nan` and big numbers) stayed queued with no steps for more
  than 15 minutes; I cancelled it (48086987526) and checked the numbers again without `.inf` (fuzz2 y40).
- GitHub's action.yml reader ignores key case for input properties: `Required:` (c12) and `deprecationMessage` in
  another case (c17) are accepted on both sides. Output `value:` in another case: `VALUE:` (c13) fails on both sides.
- Top-level `Inputs:` and `NAME:` in action.yml are ignored on both sides (the input default is not used).
- The `vk-min-actanchor` Windows GitHub leg was cancelled by fail-fast after the ubuntu leg failed; the fuzz2 b01-b05
  runs are ubuntu only, so the Windows GitHub result is inference (the runner reader is the same code).
- CR-only fixtures need their own `.gitattributes` (`* -text`); the repository root has `* text=auto eol=lf`.
- WSL started for every run; no Windows-only results.
- `%TEMP%` holds about 1300 `fx-*` dirs that contain only a partial `.git`: `harness/difftest.py` `publish` calls
  `shutil.rmtree(tmp, ignore_errors=True)`, which cannot remove read-only git objects on Windows. They come from all
  children and older runs, so I did not delete them. My own `vk-*` leftovers (157, from `vk_one.py`, same cause) are
  deleted.

## Checked and matching

- Key case in workflows: `Env:`, `RUNS-ON:`, `If:`, `ID:`, `With:`, `Uses:`, `Needs:`, `Strategy:`, `Matrix:`,
  `Defaults:`, `ON:` (k13-k29): refused on both sides. `on: yes` (k10) fails on both; `true:` key / quoted `'on'` /
  complex key (k11, k12) match.
- Refused on both sides (the cmp report lists them only because GitHub shows `failure` and lci exits 2): k01-k10,
  k21-k29, k31 (env keys that differ only in case), w05-w09 and w13 (bad job/step ids, also emoji), w11 (tab indent),
  x04 (`#` inside a plain expression), x08, y07-y09 (`if: yes`/`on`/`Off`: GitHub refuses the named-value too), y12
  (`if: 1_0`).
- Expressions split across lines in block scalars (`|`, `>`, `|-`, `>+`, indented, inside a function call: x01-x09).
- Flow-style and JSON workflows, comments in odd places (after `|`, between keys, inside flow), unicode and odd job and
  step ids, tabs in block scalars (and a tab-indented line refused on both), duplicate keys (refused on both).
- action.yml: typed defaults (a01), block-scalar defaults (a02), CRLF (a05), BOM (a07), no final newline, `---`/`...`
  markers (a11), two documents (a10, fails on both), anchor + alias (a14-a16, a27, b02, fail on both with other
  text), nested typed `with:` values to a local action (d01), outputs, step `env:` with typed values, null/scalar input
  definitions (c14-c16 fail on both), c10, c11.
- CRLF workflows with typed values (r03).

## Ruled out

- `if: .inf`, `if: .nan`, `if: +.inf`, `Infinity` expressions (fuzz1 y01/y02, fuzz2 y34): refused by 5b2d0a9, run on
  main.
- Number literal with a signed exponent (`1E+3`, `1.23456789012346E+19`): refused by 5b2d0a9, fixed on main (ADR 0024).
- The expression `-Infinity` (`${{ -Infinity }}`, `if: -Infinity`, `-Infinity < 0`): GitHub runs it
  (`val=-Infinity,true,-Infinity`, minimal `vk-min-neginfexpr` https://github.com/sankalphs/lci-difftest/actions/runs/48092161738;
  fuzz2 y32 48091340424, y33 48091340756); lci refuses it at load, also on main. Documented gap in ADR 0024.
- k15-k20 (a wrong-case step key): 5b2d0a9 names the wrong key ("Unknown Property run"); fixed on main (#167).
- fuzz1 w10 (odd env names) on Windows: Windows Python upper-cases `os.environ` keys; test artifact.
- fuzz1 r06 on Windows: `python3` is the Microsoft Store stub on the host; test artifact.
- `required:` forms and `Default:` key case: duplicates of #507 and #508 (see Comment candidates).
