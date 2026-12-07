# XR: YAML syntax fuzz (lci 5b2d0a9, Windows host + WSL Ubuntu-26.04)

Generator: `findings/xr_gen.py` (one case per workflow file, runs-on: ubuntu-latest; local runs with
`findings/xk_tool.py local|wsl <fx> all`, GitHub with `xk_tool.py gh`, compare with `findings/xr_cmp.py`).

## Findings

## 1. An alias of a matrix scalar or of a mapping key keeps its source text in env: `X: *n` with `&n 0x10` in the matrix is `0x10` in lci, `16` on GitHub

- OS: both. lci 5b2d0a9 (Windows and WSL).
- Fixtures: `xr-fuzz1` files `a14-alias-matrix-to-env.yml`, `a19-anchor-on-key-numeric.yml`; minimal `xr-min-aliascanon`.
```yaml
jobs:
  t:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        v: [[&n 0x10, &f 1.50, &t True, &z ~, &e 1e3]]   # anchors inside the matrix
        &k 0x11: [a]                                      # anchor on a mapping key
    env:
      X_N: *n      # GitHub "16"   lci "0x10"
      X_F: *f      # GitHub "1.5"  lci "1.50"
      X_T: *t      # GitHub "true" lci "True"
      X_E: *e      # GitHub "1000" lci "1e3"
      X_K: *k      # GitHub "17"   lci "0x11"
    steps:
      - run: echo "$X_N $X_F $X_T $X_E $X_K"
```
- Steps: `python harness/difftest.py all xr-min-aliascanon` (or `python findings/xk_tool.py local xr-fuzz1 windows all "a1[49]*"`).
- Expected (GitHub): the alias is the anchored node, so it gets the same typed-literal text as any plain scalar in a
  string field: `16`, `1.5`, `true`, `1000`. The matrix itself is `{"v":[16,1.5,true,null,1000]}` on both sides.
  https://github.com/sankalphs/lci-difftest/actions/runs/47754735376 (a14),
  https://github.com/sankalphs/lci-difftest/actions/runs/47754735503 (a19)
  Minimal fixture: `DIFF::aliascanon=16,1.5,true,1000,17`,
  https://github.com/sankalphs/lci-difftest/actions/runs/47759986760
- Actual (lci, both hosts): the source text. Minimal fixture (WSL, and Windows with `--os-policy all`):
  `aliascanon=0x10,1.50,True,1e3,0x11`; fuzz
  (Windows + WSL, `--os-policy all`): `0x10`, `1.50`, `True`, `1e3`, and `0x10` for the key. `X_Z: *z` (`~`) is
  `""` on both. The harness report shows no marker diff only because the leg names differ (#38: lci
  `t ([16,1.5,true,1000], a)`, GitHub `t (16, 1.5, true, 1000, a)`); the markers are in `out/xr-min-aliascanon`.
- Likely cause: `internal/workflow/scalar.go:263-321` `canonScalars` rewrites the raw text of plain value scalars,
  but it skips `jobs.<id>.strategy.matrix` (`:280`) and all mapping keys (`:278`, only `n.Content[i]` values). An
  alias node is not rewritten (`yaml.AliasNode` falls through the switch); act then reads the anchor's node, whose
  text was never changed. The anchors in env/with/run values are fine (S#479 fixed those).
- Duplicate check: "merge key", "anchor", "alias matrix", "canonical alias" on both repos. Related, CLOSED:
  Sathvikar01#479 (plain number with an anchor not converted), Sathvikar01#552 (canonScalars skips multi-line
  anchors). Neither covers an anchor in the matrix or on a key. Same output class as #60/#107 (canonical text), other cause.

## 2. lci refuses every `<<` key; GitHub reads `<<` as a plain key and runs env/matrix files that use it (low)

- OS: both. lci 5b2d0a9.
- Fixtures: `xr-fuzz1` files `a01-merge-env-scalar.yml`, `a03-merge-list-matrix.yml`; minimal `xr-min-mergekey`.
```yaml
    strategy:
      matrix:
        v: [1]
        <<: [&x {k: a}]        # GitHub: a matrix dimension named "<<"
    env:
      X_A: &s hello
      <<: *s                   # GitHub: an env variable named "<<" = hello
```
- Expected (GitHub): the run passes. `toJSON(env)` = `{"<<":"hello","X_A":"hello"}`, matrix
  `{"<<":{"k":"a"},"v":1}`, leg name `t (1, a)`. There is no merge: `<<: {X_B: two}` in env fails with
  `A mapping was not expected` (a02, both refuse).
  https://github.com/sankalphs/lci-difftest/actions/runs/47754735473 (env),
  https://github.com/sankalphs/lci-difftest/actions/runs/47754735446 (matrix),
  https://github.com/sankalphs/lci-difftest/actions/runs/47759991786 (minimal `xr-min-mergekey`, job `t (1, a)` passes)
- Actual (lci): exit 2, `config.workflow_invalid`: `Unexpected value '<<': GitHub does not support YAML merge keys;
  write the keys out or use an alias for the whole value`. A quoted `"<<"` key or `!!str <<` runs on both (match).
- Impact: low. The message is right for jobs/steps/on:, but in env and matrix GitHub accepts the file.
- Likely cause: `internal/workflow/load.go:298-317` `mergeKey` (refuses `<<` tagged `!!merge` in every mapping; the
  comment says GitHub's schema rejects it in matrix too, which this run disproves).
- Duplicate check: "merge key", "<<" on both repos. Related CLOSED: Sathvikar01#548 (merge keys broke AST inspection;
  its fix added this refusal). No open match.

## 3. Plain mapping keys are not read as typed literals: env/with/outputs key `0x1F` stays `0x1F` (GitHub `31`), and a null key (`~`, `null`, `NULL`) is dropped (GitHub refuses the file)

- OS: both. lci 5b2d0a9.
- Fixtures: `xr-fuzz2` e11, e13, e14, e16, e17, e19; `xr-fuzz4` k10-k18, k20, k21; minimal `xr-min-typedkeys2` (env/outputs/with keys),
  `xr-min-typedkeys` (action input keys collide after typing), `xr-min-nullkey`.
```yaml
jobs:
  s:
    runs-on: ubuntu-latest
    outputs:
      0x10: hexkey             # GitHub key "16"
    steps: [{run: echo s}]
  t:
    needs: s
    runs-on: ubuntu-latest
    env:
      0x1F: hex                # GitHub env name "31"
      1.50: float              # "1.5"
      TRUE: bool               # "true"
      0o10: octal              # "8"
    steps:
      - run: echo '${{ toJSON(env) }} ${{ toJSON(needs.s.outputs) }}'
# null keys: env: {X_A: a, NULL: v}   (also ~, null, Null, and a matrix key ~)
```
- Expected (GitHub): a plain key is a typed literal, and the key is its text, as for values: `0x1F`->`31`,
  `1.50`->`1.5`, `1e3`->`1000`, `TRUE`/`True`/`False`->`true`/`false`, `0o10`->`8`, `.inf`->`Infinity`,
  `-0`->`0`, `1.0`->`1`. Same for `with:` keys (`0x1F` -> input `31`) and job `outputs:` keys. A null key
  (`~`, `null`, `Null`, `NULL`, also a matrix key `~`) fails the file: `(Line: 29, Col: 7): Unexpected value ''`.
  Runs: env 47754747249 (hex), 47754747211 (float, 1e3), 47754746860 (False), 47759737927 (TRUE),
  47759737883 (0o10), 47759738105 (.inf), 47759737581 (-0), 47759737716 (1.0); with: 47759738015;
  outputs: 47759737575; null keys: 47754745176 (`~`), 47754707409 (`null`), 47759725467 (`Null`),
  47759723961 (`NULL`), 47754729262 (matrix `~`). All `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`.
  Minimal `xr-min-typedkeys2` (the yaml above, plus a local action `decl` that declares input `0x1F` and gets
  `with: {"31": quoted31}`): https://github.com/sankalphs/lci-difftest/actions/runs/47769166583, all markers:

  | marker | GitHub | lci (Windows and WSL) |
  |---|---|---|
  | envkeys | `{"31":"hex","1.5":"float","true":"bool","8":"octal"}` | `{"0o10":"octal","0x1F":"hex","1.50":"float","TRUE":"bool"}` |
  | outkeys | `{"16":"hexkey"}` | `{"0x10":"hexkey"}` |
  | inputs (`with: {0x1F: withhex}`, declared `"31"`) | `{"31":"withhex"}` | `{"0x1f":"withhex","31":"unset"}` |
  | declinputs (declared `0x1F`, `with: {"31": quoted31}`) | `{"31":"quoted31"}` | `{"0x1f":"unset","31":"quoted31"}` |

  Minimal `xr-min-nullkey` (`env: {X_A: a, NULL: dropped}`): GitHub run conclusion failure, no job (file refused),
  https://github.com/sankalphs/lci-difftest/actions/runs/47760164100; lci runs job `t`, success, `{"X_A":"a"}`
  (Windows `--os-policy all` and WSL).
  Action metadata keys are typed too, so two keys can collide: an `action.yml` with inputs `"31"` and `0x1f` fails on
  GitHub at the step: `action.yml (Line: 4, Col: 3): '31' is already defined` (`xr-min-typedkeys` job `t`,
  https://github.com/sankalphs/lci-difftest/actions/runs/47760159129). lci (Windows and WSL) runs the action, job
  success, `toJSON(inputs)` = `{"0x1f":"withhex","31":"unset"}` (false green).
- Actual (lci): the keys keep the source text (`0x1F`, `1.50`, `1e3`, `TRUE`, `0o10`, `.inf`, `-0`, `1.0`;
  `with:` `0x1f` lower-cased, #248); a null env key is silently dropped (`toJSON(env)` has only `X_A`) and a matrix
  key `~` becomes `""`; the run passes. `123: v` and matrix keys `0x1F`/`1.50`/`true`/`007` match (S#590 fixed
  matrix keys).
- Impact: low (a typed env name is rare; `NULL:`/`TRUE:` as env names are plausible). The null-key case is a false
  green: GitHub refuses the file.
- Likely cause: `internal/workflow/scalar.go:263-283` `canonScalars` walks only values (`n.Content[i]`, odd
  indexes, `:278`); mapping keys are never rewritten and never checked for null or for a collision after typing.
  `templateKey` (`:191`) does this for the matrix only. `action.yml` goes through the same function
  (`internal/workflow/action.go:149`), so action input keys have the same gap.
- Duplicate check: "null key", "mapping key", "typed key", "env key", "already defined", "duplicate input",
  "action.yml inputs key" on both repos. Related CLOSED: Sathvikar01#590 (typed matrix keys, fixed), Sathvikar01#477
  (duplicate-key message), Sathvikar01#485 (duplicate keys under `on:` and matrix). Related OPEN: #248 (input keys lower-cased; the `0x1f` text here), #247 (empty input key),
  #105 (expression keys). No match for typed or null keys.

## 4. Plain scalars `-0x10`, `+0x10`, `0X10`, `0O17`, `-0o17`, `+0o17` are strings in lci; GitHub refuses the file (invalid int) (low)

- OS: both. lci 5b2d0a9.
- Fixtures: `xr-fuzz3` n03; `xr-fuzz4` n11, n12, n13, n14, n19, n20; minimal `xr-min-signedhex`.
```yaml
    env:
      X_A: -0x10          # also +0x10, 0X10, 0O17, -0o17, +0o17
```
- Expected (GitHub): no jobs, `The value '-0x10' on line 28 and column 12 is invalid for the type
  'tag:yaml.org,2002:int'` (same text for each form). GitHub's integer pattern takes a sign and either letter case,
  then the parse fails. Runs 47759726846 (`-0x10`), 47759731203 (`+0x10`), 47759735489 (`0X10`), 47759728286 (`0O17`),
  47759729740 (`-0o17`), 47759732381 (`+0o17`). Minimal `xr-min-signedhex`: GitHub creates no job,
  https://github.com/sankalphs/lci-difftest/actions/runs/47760168971 (conclusion failure); lci runs job `t`, success,
  `signedhex=-0x10` (WSL, and Windows with `--os-policy all`).
- Actual (lci): the run passes, `X_A=-0x10` (the text). lci already refuses `0b11` and `0x100000000` with GitHub's
  message (match). The other 30 number forms in `xr-fuzz4` (big, tiny, `1e400`, `0xFFFFFFFF`, `1E-7`, `00.5`, `.5e1`,
  `1_0`, `0x_1`, ...) match.
- Likely cause: `internal/workflow/scalar.go:27-29` `hexRE`/`octRE` (`^0x...`/`^0o...`: no sign, lower case only),
  so `matchInteger` (`:99`) does not see these forms and they stay strings.
- Duplicate check: #82 (number literals in expressions, `-0x10` there is an expression), #258 (filter patterns). No
  match for YAML scalars.

## 5. A workflow file that is not valid UTF-8 is refused by lci; GitHub reads it as Windows-1252 and runs it (low)

- OS: both. lci 5b2d0a9.
- Fixtures: `xr-fuzz2` f24; `xr-fuzz4` u01, u02; minimal `xr-min-cp1252` (bytes `caf\xe9 \x80`).
- Expected (GitHub): the run passes. When any byte sequence is not UTF-8, the whole file is decoded as Windows-1252:
  `\xe9` -> `é`, `\x80` -> `€`, `\xff\xfe` -> `ÿþ`, and a valid UTF-8 `é` in the same file becomes `Ã©`.
  https://github.com/sankalphs/lci-difftest/actions/runs/47759737975 (u01),
  https://github.com/sankalphs/lci-difftest/actions/runs/47759737978 (u02),
  https://github.com/sankalphs/lci-difftest/actions/runs/47754747289 (f24)
  Minimal `xr-min-cp1252`: job `t` passes on GitHub,
  https://github.com/sankalphs/lci-difftest/actions/runs/47760173616; lci exit 2 on Windows and WSL.
- Actual (lci): exit 2, `config.workflow_invalid`: `invalid trailing UTF-8 octet` / `invalid leading UTF-8 octet`
  (yaml.v3). A file saved in a legacy Windows code page runs on GitHub and is refused by lci (false red, no false green).
- Likely cause: `internal/workflow/load.go:85` reads the bytes and `Parse` (`:135`) gives them to yaml.v3, which needs
  UTF-8/UTF-16. UTF-16 with a BOM matches (both decode it).
- Duplicate check: "invalid UTF-8", "Latin-1", "encoding" on both repos: only #122 (file-command decoding). No match.

## Comment items (known classes, new cases)

- **#107 (YAML tags)**, both hosts, all GitHub runs in `xr-fuzz1`/`xr-fuzz3`:
  - GitHub refuses, lci runs: `!!binary SGVsbG8=` (`Unexpected tag 'tag:yaml.org,2002:binary'`, run 47754730475),
    `!!timestamp 2001-12-14` (workflow file issue, 47754731798), `%TAG !e! tag:example.com,2000:` + `!e!foo bar`
    (47754705883), a value `X: !a` (`Unexpected tag '!a'`, 47758985613).
  - Typed text ignored by lci (tagged scalars keep source text): verbatim `!<tag:yaml.org,2002:int> 0x10` GitHub `16`
    lci `0x10` (47754735410); non-specific `! 0x10` GitHub `16` (GitHub reads `!` as no tag) lci `0x10`, `! true`
    `true` on both (47754735404); `!!float .5` GitHub `0.5` lci `.5`, `!!float 1` `1` on both (47754735220).
  - Match: `!<tag:yaml.org,2002:str> 0x10` = `0x10`; `%TAG !! tag:yaml.org,2002:` + `!!str 0x10`; `!!set`, `!!omap`,
    `!!seq`/`!!map` on collections and `!!str [a]` in a matrix (GitHub runs, same values); `!!null`, `!!str` keys.
- **#123 (NUL)**: a workflow env value `"a\0b"` (YAML escape). GitHub runs the step; `toJSON(env)` has `"a\u0000b"`
  (47754735184). lci: the printer step fails to start, no error text, job failed (both hosts). Same symptom as #123
  (NUL from a file command), other source. The process env on GitHub is cut at the NUL: `os.environ['X_A']` = `a`
  (u03, 47759738031).
- **#60 (negative zero)**: env `X: -0.0` GitHub `0`, lci `-0` (d23, 47754735481).
- **#134 (GitHub size limits)**: YAML nesting depth. GitHub refuses `Maximum object depth exceeded` for a matrix value
  of 80 or 300 nested flow sequences and for 70 nested block sequences (47754739252, 47754735171, 47754725837); lci
  runs them. With 40 nested flow sequences GitHub started job `t (x)` and it hung with no steps for 37 minutes until
  cancelled (47754746969; a GitHub-side problem, lci passes).
- **#204 (name edge cases)**: job `name: |` (literal, clip) is `multi\nline` on GitHub (final newline trimmed);
  lci keeps `multi\nline\n` (g01, 47754747169). GitHub trims a job name: `|+` `keep\n\n\n` -> `keep` (g10,
  47759737976), `>` `fold\n` -> `fold` (g12, 47759737641), `"  lead and trail  "` -> `lead and trail` (g13,
  47759738020). lci keeps the whitespace in the leg name.
- **#60**: also env `X: -0` GitHub `0`, lci `-0` (n33, 47759737886).
- **#248 (with: keys lower-cased)**: `with: {0x1F: two}` reaches the action as `0x1f` in lci (finding 3 has the
  typed-key part).

## Observations (not lci bugs)

- GitHub creates NO run for two files that lci refuses: a duplicate key in a flow mapping (`v: [{a: 1, a: 2}]`, e36)
  and a raw DEL (0x7F) in a double-quoted value (f19). The push shows nothing for them on GitHub.
- GitHub's YAML reader is as strict as yaml.v3 in all these: `%YAML 1.2`/`1.3`/`2.0`, unknown `%FOO` directive,
  anchor names with `.`, `/`, `:` or non-ASCII, `\/` and `😀` escapes, `@`/`` ` ``/`%`/`,`/`]` starting a
  plain scalar, `|x`, tabs in a block scalar line, raw NEL/LS/PS/C0/C1/U+FFFE, BOM-less UTF-16, two BOMs. Both refuse.
- YAML 1.1 vs 1.2 (#258, #260): no new case in workflow values. Same markers on GitHub, Windows and WSL (all pass):
  b10 `%YAML 1.1` + `yes`/`017`/`1_000`/`0x10`/`0o17` -> `yes`/`17`/`1_000`/`16`/`15` (run 47754735463); n04
  `1:30`/`1_000`/`y`/`No`/dates/timestamps stay text (47758992788); d24 `.NaN`/`-.Inf`/`.inF`/`nULL`/`tRUE`/`=`/`<<`
  -> `NaN`/`-Infinity`/`.inF`/`nULL`/`tRUE`/`=`/`<<` (47754735517). b19 `!!bool yes` is refused by both. No comment
  items for #258/#260.
- `--os-policy all` side effects (design): ubuntu legs on the Windows host write `shell: python` scripts with CRLF
  (h01-h08, f12); windows-latest legs in WSL write LF (w01, w02). The Windows host matches GitHub's CRLF for
  windows-latest; WSL matches GitHub's LF for ubuntu-latest.

## Fixtures run

Per-file compare (`out/<fx>/xr-report.md`). "Name-only" = leg names differ only by #38 (matrix suffix) or #204
(trimmed job name). All other files match (same values, same pass/fail, or both refuse).

| fixture | files | windows | linux | GitHub |
|---|---|---|---|---|
| xr-fuzz1 (anchors, tags, block/plain/quoted scalars) | 89 | 12 diff: a01 a03 (F2), a14 a19 (F1), b01 b04 b06 b07 b08 b20 (#107), d12 (#123), d23 (#60); 4 name-only; 32 both refuse | same 12 | 89 runs, e.g. 47754735376 |
| xr-fuzz2 (collections, keys, encodings, names, run scripts, with:) | 83 | 21 diff: e11 e13 e14 e16 e17 e19 (F3), f24 (F5), f14-f17 (#134), e36 f19 (no GitHub run), f09 (2 legs, marker merge only), f12 h01-h08 (CRLF scripts of ubuntu legs on the Windows host, os-policy design); 9 name-only; 25 both refuse | 14 diff (same without f12/h*) | 81 runs (e36, f19: none), e.g. 47754747249 |
| xr-fuzz3 (indicator starts, dup keys, number forms, windows-latest) | 30 | 2 diff: j01 (#107), n03 (F4); 14 both refuse | 4 diff: + w01 w02 (windows legs in WSL, os-policy design) | 30 runs, e.g. 47758981478 |
| xr-fuzz4 (split cases: numbers, typed keys, UTF-8, NUL, names) | 60 | 20 diff: k10-k18 k20 k21 (F3), n11-n14 n19 n20 (F4), n33 (#60), u01 u02 (F5), u03 (#123); 3 name-only (#204) | same 20 | 60 runs, e.g. 47759737975 |
| xr-min-aliascanon | 1 | F1 (`--os-policy all`: `0x10,1.50,True,1e3,0x11`) | F1 markers (harness keys by leg name, #38) | 47759986760 |
| xr-min-mergekey | 1 | F2 (lci refuses) | F2 | 47759991786 |
| xr-min-cp1252 | 1 | F5 (lci refuses) | F5 (lci refuses, GitHub job passes) | 47760173616 |
| xr-min-nullkey | 1 | F3 (`--os-policy all`: job success, `{"X_A":"a"}`) | F3: job only in lci (GitHub refuses the file) | 47760164100 |
| xr-min-signedhex | 1 | F4 (`--os-policy all`: job success, `-0x10`) | F4: job only in lci (GitHub refuses the file) | 47760168971 |
| xr-min-typedkeys | 1 | F3 (`--os-policy all`: job success) | F3: GitHub fails at the action (`'31' is already defined`), lci passes | 47760159129 |
| xr-min-typedkeys2 | 1 | F3 (`--os-policy all`: 4 markers as WSL) | F3: 4 marker diffs | 47769166583 |
