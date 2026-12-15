# QF: GitHub's workflow YAML reader vs lci (corners not covered before)

lci main 138b83f2 (Windows `lci`, WSL `~/.local/bin/lci`, both `lci 0.0.0-dev+138b83f2`). Tag-filter and alias cases
also on 5b2d0a9 (see each finding).

## 1. YAML aliases that expand a workflow over GitHub's 10 MB template memory: GitHub refuses the file ("Maximum object size exceeded"); lci runs it (false green)

- OS: both (load-time check, OS-independent).
- Minimal fixture: `qf-min-aliasmem`. A job with `if: false` holds `A0: &b <100,000 x>` and `A1: *b` ... `An: *b` in
  its `env:`; a second job `t` (matrix ubuntu-latest, windows-latest) prints `DIFF::memN=ran`.
- Expected (GitHub): `mem45.yml` (46 copies, about 9.2 MB as 26 + 2 x characters per string) runs, https://github.com/sankalphs/lci-difftest/actions/runs/49441476024;
  `mem55.yml` (56 copies, about 11.2 MB) is refused: "Invalid workflow file: .github/workflows/mem55.yml#L1 Maximum
  object size exceeded", https://github.com/sankalphs/lci-difftest/actions/runs/49441473260, no jobs.
  Fuzz evidence (`qf-fuzz2`): 21 copies run (y01, https://github.com/sankalphs/lci-difftest/actions/runs/49440731917);
  61 and 151 copies are refused with the same text (y02 49440726689, y03 49440728332); 401 copies are refused too
  (y04 49440729936, no jobs), but its run page gave no error text.
- Actual (lci, Windows and WSL): every file loads; job `t` passes and `big` is skipped by `if: false`; the run is
  green for mem55 and y02-y04 (`lci run --json --parallel 1`, exit 0).
- Repro: `lci run --json --parallel 1` in a clone of `fx/qf-min-aliasmem`.
- Likely cause: `internal/workflow/load.go:248` (138b83f2) bounds the alias expansion only by parse events
  (`yamlNodes`, `maxYAMLNodes` 50,000, #348); there is no bound on the bytes of the expanded document. GitHub's
  TemplateMemory (10 MB, a string counts 26 + 2 bytes per UTF-16 unit, ADR 0135 line 21) also applies while the file is
  read, so a few aliases of a long scalar pass the bound. ADR 0135 adds the 2,000,000-character limit only for evaluated
  values at run time.
- 5b2d0a9 also loads mem55 (`lci plan` ok): not a regression.
- Severity: low (needs long anchored scalars used many times); false green.
- Duplicates: none. Related closed issues: #134 (GitHub size limits: expression length/depth, 500 KB file, evaluated
  `run:` size) and #348 (YAML node limit, also with aliases); neither names a byte limit at load.

## 2. Key-path scalar rules skip YAML aliases: `timeout-minutes: *t` runs with `&t 1_0` (GitHub refuses), is refused with `&t .inf`; `tags: [*p]` filters on `15`

GitHub reads an alias as a replay of the anchored scalar at the alias's place, so the rules of that place apply to the
source text. lci types plain scalars by rewriting the file text, with rules chosen by the key path of each node
(`numberField`, `nonFiniteTimeout`, `keepsSourceText`); an anchor gets the rules of its own path and an alias gets the
anchor's rewritten text (or the typed text) without the rules of the alias's path.

- OS: both.
- Minimal fixture: `qf-min-aliaspath`.
- Tags case fixture: `qf-tagalias` (tag push only; not on a branch).
- `ap1.yml`: workflow `env: {E: &t 1_0}`, job `timeout-minutes: *t`; `ap2.yml`: the same with
  `&t .inf`. Job `t` (matrix ubuntu-latest, windows-latest) prints `DIFF::apN=ran $E`.
- Expected (GitHub):
  - ap1 (`1_0` through an alias into `timeout-minutes`): refused, "Invalid workflow file: .github/workflows/ap1.yml#L1
    (Line: 4, Col: 6): Unexpected value '1_0'", https://github.com/sankalphs/lci-difftest/actions/runs/49442096652. Fuzz (`qf-fuzz3`), same text for: `strategy.max-parallel:
    *t` (n02, https://github.com/sankalphs/lci-difftest/actions/runs/49441947021), step `timeout-minutes: *t` with
    `&t 0x_10` (n03, 49441948480) and `&t 1_0.5` (n09, 49441942614), job `timeout-minutes: *m` with `&m 1_0` anchored
    in `strategy.matrix` (n11, 49441945627: "(Line: 8, Col: 13): Unexpected value '1_0'"), job timeout (n01,
    49441955119).
  - ap2 (`.inf` through an alias into `timeout-minutes`): runs, `DIFF::ap2=ran Infinity`, https://github.com/sankalphs/lci-difftest/actions/runs/49442098493 (fuzz n04,
    49441958886).
  - Tags (`qf-tagalias`, push of tag `0o17` at 255f4a0541): `ta1.yml` (`env: {E: &p 0o17}` before
    `on: {push: {tags: [*p]}}`) runs and prints `15`, https://github.com/sankalphs/lci-difftest/actions/runs/49441212148;
    control `ta2.yml` (`tags: [&p 0o17]`, `env: {E: *p}`) runs, prints `15`, 49441212137.
- Actual (lci, Windows and WSL):
  - ap1 and n01, n02, n03, n09, n11: the file loads and the job passes (false green).
  - ap2 and n04: refused, `config.workflow_invalid` ".github/workflows/ap2.yml:4: cannot unmarshal !!str `Infinity`
    into float64" (false red; the other workflow files still run).
  - Tags (`lci run --json --no-cache --parallel 1 --tag 0o17`, tag checked out detached): only `ta2.yml` runs;
    `ta1.yml` is not run (`lci plan --json --tag 0o17`: `skip:filter`), so the run is green without ta1's jobs.
- Repro: `lci run --json --parallel 1` in a clone of `fx/qf-min-aliaspath`; for the tags case, a repo with
  `qf-tagalias`, `git tag 0o17`, `git checkout --detach 0o17`, `lci plan --json --tag 0o17`.
- Likely cause: `internal/workflow/scalar.go` (138b83f2) `canonScalarsWith`: the scalar branch applies `numberField`
  (line 456), `nonFiniteTimeout` (464) and `keepsSourceText` (472) by the anchor's path and rewrites the anchor text
  (`.inf` -> `Infinity` in `env:`, `0o17` -> `15`); the alias branch (488-522) checks only `nonFiniteTimeout`, never
  `numberField` or `keepsSourceText`. An alias of a scalar that was not rewritten (`1_0` is a string) then reaches act's model
  without the "Unexpected value" check.
- 5b2d0a9: loads ap1 (no check for `1_0`, #605) and refuses ap2 ("Failed to match job-factory"); the tags case
  skips ta1 and ta2 (#258): not a regression.
- Severity: medium for the number fields (false green for a file GitHub refuses), low for the others.
- Duplicates: none open. Same rules for scalars written in place: #605 (`1_0` in number fields), #104 (`.inf`
  timeout), #258 (filter source text), all closed and fixed for the non-alias form only.

## 3. An `if:` anchor holding `${{ '-Infinity' }}` gives its aliases the condition text `Infinity`: `env: {E: *c}` is `Infinity` in lci, `-Infinity` on GitHub

- OS: both.
- Minimal fixture: `qf-min-ifalias`. `ia1.yml`: step 1 `if: &c ${{ '-Infinity' }}`, step 2 `env: {E: *c}` prints
  `$E`. `ia2.yml`: workflow `env: {E: &c ${{ '-Infinity' }}}`, a step `if: *c` prints `$E`.
- Expected (GitHub): `E` is `-Infinity` in both files; the steps run (ia1
  https://github.com/sankalphs/lci-difftest/actions/runs/49441480526, ia2 https://github.com/sankalphs/lci-difftest/actions/runs/49441480470;
  fuzz `qf-fuzz2` l03 49440731805).
- Actual (lci, Windows and WSL, `lci run --json --parallel 1`): `E` is `Infinity` in both files; the steps run.
  5b2d0a9 refuses ia1 ("Failed to parse: got unexpected character 'I' while lexing integer part of number"), so it is
  not a regression.
- Repro: `lci run --json --parallel 1` in a clone of `fx/qf-min-ifalias`; read the `DIFF::` lines of each job.
- Likely cause: `internal/workflow/load.go:2760` (138b83f2): `unwrapLiterals` rewrites an `if:` lone literal
  `-Infinity` to `Infinity` (a condition rule) in the source bytes; for an anchored `if:` (line 2771) or an `if:`
  that is an alias, the rewrite changes the anchored scalar, so every other alias of it (and the anchor's own
  place in `env:`) gets the condition text. A non-condition use should keep `-Infinity`.
- Severity: low.
- Duplicates: none. Related: Sathvikar01/lci#550 (anchored `if:` literals, closed).

## Fixtures

| fixture | windows | linux | GitHub |
| --- | --- | --- | --- |
| qf-fuzz1 (51 files, one case each) | all 51 match (17 refused by both) | not run (parse is OS-independent) | 51 runs |
| qf-fuzz2 (11 files) | y02, y03, y04 run (alias memory), l03 `Infinity` (if-alias); p02 toJSON(needs) key order (ADR 0117) | not run | 11 runs |
| qf-tagalias (tag push) | ta1 not run (alias path) | ta1 not run (alias path) | 2 runs |
| qf-fuzz3 (12 files) | n01, n02, n03, n09, n11 run, n04 refused (alias path); 6 match | not run | 12 runs |
| qf-min-aliasmem | mem55 runs (alias memory), mem45 match | same | 49441476024, 49441473260 |
| qf-min-ifalias | ia1, ia2 `Infinity` (if-alias) | same | 49441480526, 49441480470 |
| qf-min-aliaspath | ap1 runs, ap2 refused (alias path) | same | 49442096652, 49442098493 |

## Comment candidates

None. The closed issues related to the three findings cover other limits or forms (see Notes).

## Notes

- Coverage taken as known (not retested): `r` (multi-document, `if: ~`, YAML 1.1 booleans, tags, block scalars,
  anchors/aliases for steps/env/jobs, `...`), `xr` (tags incl. verbatim/non-specific `! 0x10`, `%TAG`, number forms
  incl. `1e400`, null keys, `<<`, nesting depth, strict YAML lexing), `vy` (matrix anchors, anchor + comment, LS/PS/NEL,
  blanks in id/needs, later documents, `<<` outside env), `us` (UTF-16/32, `1_0` in number fields, hex floats, block
  scalars in run/env/with, quoted keys, explicit keys, flow env), `vk` (key case, complex keys k11/k12), `yk` (implicit
  key over 1024 ASCII chars: both refuse), #134 (500 KB file limit).
- Filing choice: the three findings are new issues, not comments. #348 bounds parse events and #134 the file size,
  not the bytes after alias expansion. #605, #104 and #258 fixed the scalar written in place; the alias form is a new
  path. Sathvikar01/lci#550 fixed anchored `if:` literals that did not load. If you prefer, the alias-path finding
  can be a comment on #605. ADR 0087 (anchors) and ADR 0088 (`if:` literals) do not document these gaps.
- Drivers: `findings/qf_gen.py` (writes qf-fuzz1; `python findings/qf_gen.py qf-fuzz2` and `qf-fuzz3` write those),
  `findings/qf_tool.py` (us_tool with a free-memory check, 1 MiB http.postBuffer, temp dirs in %TEMP%\qf-scratch).
  Per-file runs: `python findings/qf_tool.py local <fx> windows all`, then `gh`, then `cmp`.
- The tag `0o17` was pushed for the alias-path tags case and deleted after the runs. `qf-tagalias` is not on any
  `fx/qf-*` branch (its workflows have a tags-only trigger). To repeat it, push `fixtures/qf-tagalias` as tag `0o17` only (`findings/xq_tag.py` `publish_tag`), then delete the tag.
- Evidence logs: `out_qf_1.log` (per-file compare of qf-fuzz1/2/3 with all markers), `out_qf_2.log` (minimal fixture
  reports, GitHub load-error texts, tag-run summary).
- Free commit memory stayed at or over 1500 MB before every lci run; no run had to wait.
- 5b2d0a9 was built offline in the scratch dir to check regressions; none of the three findings is a regression.
- The fuzz files ran on Windows only (`--os-policy all`): the YAML reading is OS-independent; each finding was
  confirmed on both OS with its minimal fixture.

## Checked and matching

All on lci 138b83f2, Windows (per-file runs, `--os-policy all`), against GitHub runs of `fx/qf-fuzz1` (580246f47d),
`fx/qf-fuzz2` (db8f3917ca) and `fx/qf-fuzz3` (b78a789538). Same verdict and same printed values (hex where shown):

- Anchor defined twice (YAML 1.2: an alias takes the latest definition): env `A: &x one, B: *x, C: &x two, D: *x` ->
  `one|one|two|two` (a01); typed `0x10`/`1.50`/`TRUE` redefined -> `16|16|1.5|1.5|true|true` (a02); a steps list
  anchored twice in two jobs, a third job `steps: *s` gets the second (a03); matrix anchor `&m 0x1F` redefined in env
  as `&m 0o17` -> `31|15|15` (a04).
- Recursive aliases (`X: &r [*r]`, matrix `&r [1, *r]`, a step mapping with `with: *s` inside itself) and an alias
  before its anchor: both refuse (r01-r04). lci answers at once ("circular alias", "unknown anchor 'x' referenced",
  line 0); GitHub "Maximum object depth exceeded" / "You have an error in your yaml syntax". Text only.
- Non-specific tag `!`: `! 1_0`, `! 1_0.5`, `! 2001-12-14`, `! .5` -> `1_0|1_0.5|2001-12-14|0.5` (g01); `! "0x10"`,
  `! 'TRUE'` stay strings (g03); `! ~` -> empty (g04); `!!str` empty, `!!null` empty, `!!str ~` -> `||~` (g05);
  `! 0b11` refused by both (g02; GitHub gave no jobs, its run page gave no error text).
- Typed keys as ids: job `True:` -> `github.job` `true`, `needs: [true]`, `needs.true.result/outputs`; job `.inf:` ->
  `Infinity`; job `.NaN:` -> `NaN`; step `id: True` / `id: .inf` -> `steps.true`, `steps.Infinity` (i01-i03, p02).
- Flow forms: single-pair mappings in a flow sequence and JSON-like `"q":r` in a matrix ->
  `[{"k":"one"},"x:y",{"a":1},{"q":"r"}]` (p01); `steps: [run: ...]` (f02); `env: {"A":one, "B":"two", "C":0x10}` ->
  `one|two|16` (f03). `jobs: ~`, `jobs: []`, `run: [echo a]`, `run: {echo: a}`: both refuse (f04-f07; GitHub
  "Unexpected value ''", "A sequence was not expected", "A mapping was not expected").
- Double-quoted escapes: `\a\b\t\v\f\e` -> `0708090b0c1b`; `\x41\x7f\u00e9\U0001F600` -> `417fc3a9f09f9880`;
  `\N\_\L\P` -> `c285c2a0e280a8e280a9`; `"a\ b\"c\\d"` -> `61206222635c64`; `'it''s'` (e01).
- U+FEFF inside the file: in a comment (b01), in a double-quoted, plain and single-quoted value and in a `run: |`
  line (kept as `efbbbf`, b02-b04, b06); at column 0 before a top-level key: both refuse (b05; GitHub "Unexpected
  value '\ufeffenv'", lci "Unknown Property \ufeffenv").
- Implicit key length: env keys of 500 and 600 emoji (1000/1200 UTF-16 units), a quoted key of 600 emoji, 1000 `é`,
  and 1024 units: GitHub runs all, lci too (k01-k05). (yk: 2000 ASCII chars refused by both.)
- `if: *c` with `&c ${{ 'false' }}` anchored in env or on an earlier step `if:`: both skip, env shows `false` (l01,
  l02).
- End of file: `|+` with trailing blank lines at EOF -> `780a0a0a`; `|` with no final newline -> `78`; `|+` with
  whitespace-only lines -> `780a0a20200a`; `>+` -> `780a790a0a`; a file without a final newline (z01-z05).
- Empty files: blanks only, BOM only, `---` only, a comment only: both refuse (m01-m04; text differs: GitHub "No
  event triggers defined in `on`" (m01, m04) / "Unexpected value ''" (m03), m02 no jobs and no error text on its run
  page; lci "file is empty" / "a workflow must be a YAML mapping").
- File size: 500,001 and 512,000 bytes run, 512,001 bytes refused by both ("Workflow file exceeds the maximum allowed
  size of 500 KB."); a UTF-16 LE file with 300,000 characters (600,002 bytes) and a 600 KB file whose second document
  holds the bulk: both refuse (s01-s05). So GitHub's limit is 512,000 bytes of the file as stored, as in lci.
- Alias expansion by events near GitHub's 50,000 node bound: a skipped job with one `uses:` step of 100 or 120
  `with:` keys and 150-230 aliases of it (about 31,000-48,500 events): both run (x01-x03). 21 aliases of a 100,000-char
  scalar (about 4.2 MB): both run (y01).
- Expression keys: env `${{ format('K_{0}', 'X') }}` and `"${{ github.job }}_Y"` -> `{"K_X":"v1","t_Y":"v2"}` (p03).
- Through an alias into typed fields, refused by both: `continue-on-error: *c` with `yes`/`on`/`${{ 'true' }}`,
  `fail-fast: *c` with `on`, `cancel-in-progress: *c` with `off` (n05-n08, n10; text "Unexpected value 'yes'" on both).
  `concurrency.group: *t` with `&t 1_0`: both run (n12).

## Ruled out

- `qf-fuzz2` p02: `toJSON(needs)` key order (`result`/`outputs`) differs: ADR 0117 (`needs.*` in `needs:` order, #65), not a bug.
- `xk_tool` cuts a multi-line marker at the first line: `qf-fuzz1` f01/i01 compared only `[`/`{`; rerun as p01/p02
  with the JSON on one line (match apart from the key order above).
