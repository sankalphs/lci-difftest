# Findings xs (hashFiles differential fuzz)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL Ubuntu-26.04).
Tools: `findings/xs_gen.py` writes all xs fixtures except `xs-min-coeexpr` (hand-written). In each fixture, `mk.py` makes the file tree at run time;
each file holds its own path plus a newline, so a hash can be decoded. `pr.py` prints `DIFF::<case>=<value>` for
each `XS_*` env. `findings/xs_cmp.py <fixture>` groups the report diffs by case. `findings/xs_dec.py <hash>
<files>` finds the file list and order that give a hash.
Reproduce any min fixture: `python harness/difftest.py all xs-min-<topic>` from `D:\Coding\lci-difftest`.
GitHub runner: hashFiles runs `@actions/glob` under node (actions/runner `src/Misc/expressionFunc/hashFiles`;
its package.json on `main` asks for ^0.7.0 / minimatch ^10; the deployed bundle version is not checked). The source is `internal/expr/hashfiles.go` in lci.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| xs-fuzz1 (first publish; the folder on disk was regenerated after it and no longer equals branch fx/xs-fuzz1) | GitHub leg failed at `home` step (fixture bug); lci stopped at an expression error | lci stopped at an expression error | 47756226533 |
| xs-fuzz2 (272 cases) | 55 case-marker diffs + 6 outcome diffs (all in findings 1-10; Linux o04 not compared) | 41 case-marker diffs + 14 outcome diffs + `ls.o` (env) | 47756672654 |
| xs-big (100 MiB file, 5000 files) | MATCH | MATCH | 47756679963 |
| xs-ctx (if/env/with/composite/working-directory/changed file/cache keys and outputs) | MATCH | MATCH | 47756687302 |
| xs-min-coeexpr | MATCH | MATCH | 47756695852 |
| xs-min-astral | 5 diffs | 5 diffs | 47757343725 |
| xs-min-tilde | 2 diffs | 2 diffs | 47757351334 |
| xs-min-linkpfx | 5 diffs | 3 diffs | 47757357630 |
| xs-min-perm | n/a (Linux only) | 3 diffs | 47757365468 |
| xs-min-badclass | 5 diffs | 5 diffs | 47757373394 |
| xs-min-rootdir | 3 diffs | 3 diffs | 47757380691 |
| xs-min-trim | 5 diffs | 4 diffs | 47757390914 |
| xs-min-dots | 2 diffs | 3 diffs | 47757402980 |
| xs-min-winfold | 6 diffs | MATCH | 47757411710 |

Run URLs: `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`.

## Findings

### 1. hashFiles: a link (symlink or junction) in the literal path of a pattern is not followed: `hashFiles('l/ld/c.txt')` is '' in lci; GitHub hashes the file

- OS: both. Fixture `xs-min-linkpfx`, run https://github.com/sankalphs/lci-difftest/actions/runs/47757357630
- Tree: `real/c.txt`, `real/sub/d.txt`, and `l/ld` -> `real` (Linux `os.symlink`; Windows a junction,
  `_winapi.CreateJunction`). No `--follow-symbolic-links`.
```yaml
      - run: python mk.py
      - env:
          L01: ${{ hashFiles('l/ld/c.txt') }}
          L02: ${{ hashFiles('l/ld/sub/d.txt') }}
          L03: ${{ hashFiles('l/ld/sub') }}
        run: echo "DIFF::l01=$L01 l02=$L02 l03=$L03"
```
- Expected (GitHub, ubuntu and windows): `l01` = hash of `real/c.txt` (fa799687...), `l02` and `l03` = hash of
  `real/sub/d.txt` (8c0b7e7b...). The search path `l/ld/c.txt` is a literal path; @actions/glob lstats it, and
  the OS resolves the link in the middle of the path.
- Actual (lci, both hosts): all three are `''`. `l/ld/*.txt` (link as the last literal segment) is `''` on both
  sides (match). xs-fuzz2 also: `l13` `l/l[d]/c.txt`, `l16` `('l/ld/c.txt', 'l/plain.txt')` (lci hashes only plain.txt).
- Likely cause: `internal/expr/hashfiles.go:535-542` `resolvePrefix` returns ok=false for a link before the last
  segment, so `walkStarts` falls back to the full walk (`:204`), and `filepath.WalkDir` never enters a link.
  The full walk is the "reference", so it has the same gap. Real case: a vendored or monorepo directory that is a
  symlink (`hashFiles('vendor/go.sum')`, `node_modules/<pkg>/package.json` with pnpm links).
- Duplicates: none. Related, CLOSED: Sathvikar01#45 (prefix walk), #240 (junction with the follow option).

### 2. Windows: hashFiles('--follow-symbolic-links', ...) fails with "The system cannot find the path specified" when the tree has a junction

- OS: windows. Fixture `xs-min-linkpfx` (cases l05, l06), run https://github.com/sankalphs/lci-difftest/actions/runs/47757357630
```yaml
      - run: python mk.py   # l/ld is a junction to real/
      - env:
          L05: ${{ hashFiles('--follow-symbolic-links', 'l/**') }}
          L06: ${{ hashFiles('--follow-symbolic-links', 'l/ld/c.txt') }}
        run: echo "DIFF::l05=$L05 l06=$L06"
```
- Expected (GitHub windows-latest): `l05=e3ed1241...`, `l06=fa799687...` (the files under the junction).
- Actual (lci Windows): the step fails: `step env XS_L06: expression "hashFiles('--follow-symbolic-links',
  'l/ld/c.txt')": hashFiles: The system cannot find the path specified.` Same with junctions made by
  `mklink /J` and `New-Item -ItemType Junction` (checked locally; their targets read as `\\?\C:\...`).
- Likely cause (not verified): `internal/expr/hashfiles.go:331-352` `walkFollow`, probably the
  `filepath.EvalSymlinks` call at `:342` on the junction (go1.27 on Windows). Sathvikar01#240 (CLOSED) had the same
  case (follow + junction) with another error text ("Incorrect function"); it fails again at 5b2d0a9, so this looks
  like a regression or an incomplete fix.
- Duplicates: Sathvikar01#240 (CLOSED). Nothing on sankalphs/lci.

### 3. Linux: hashFiles over an unreadable directory passes in lci (the directory is skipped); GitHub fails the expression (EACCES)

- OS: linux. Fixture `xs-min-perm`, run https://github.com/sankalphs/lci-difftest/actions/runs/47757365468
```yaml
      - run: mkdir -p p/perm && echo ok > p/ok.txt && echo x > p/perm/x.txt && chmod 000 p/perm
      - id: q2
        continue-on-error: true
        env:
          Q02: ${{ hashFiles('p/**') }}
        run: echo "DIFF::q02=$Q02"
      - if: always()
        run: chmod -R 755 p
```
- Expected (GitHub ubuntu-latest): the steps for `p/**`, `p/perm/x.txt` and `**/ok.txt` fail: `hashFiles('p/**')
  failed. Fail to hash files under directory '/home/runner/work/...'` (outcome failure).
- Actual (lci WSL): the steps pass. `p/**` and `**/ok.txt` give the hash of `p/ok.txt` only; `p/perm/x.txt` gives `''`.
- Likely cause: `internal/expr/hashfiles.go:183-185` (and `:353-355` for follow) return nil for
  `fs.ErrPermission` (since the first hashFiles commit 3bb5816; no issue named). A step that GitHub fails passes locally (a false green), for example a workspace with a
  root-owned 0700 directory from a container (database data dir) and `hashFiles('**/package-lock.json')`.
- Duplicates: none.

### 4. hashFiles fails with "bad pattern" for patterns GitHub accepts: `[!]`, `[^]`, `[!]]x`, and on Linux a trailing backslash

- OS: both (backslash: linux). Fixture `xs-min-badclass`, run https://github.com/sankalphs/lci-difftest/actions/runs/47757373394
```yaml
      - run: python mk.py   # r/!.txt r/^.txt r/a.txt r/]x.txt r/q.txt r/_.txt r/-.txt; Linux: w/tr\  (a name that ends in \)
      - env:
          R01: ${{ hashFiles('r/[!].txt') }}
        run: echo "DIFF::r01=$R01"
      - env:
          R02: ${{ hashFiles('r/[^].txt') }}
        run: echo "DIFF::r02=$R02"
      - env:
          R03: ${{ hashFiles('r/[!]]x.txt') }}
        run: echo "DIFF::r03=$R03"
      - env:
          E02: ${{ hashFiles('w/tr\') }}
        run: echo "DIFF::e02=$E02"
      - env:
          E03: ${{ hashFiles('r/a.txt\') }}
        run: echo "DIFF::e03=$E03"
```
- Expected (GitHub, both OSes): all steps pass. `r01=9a140375...` (= `r/!.txt`), `r02=7619ef2a...` (= `r/^.txt`),
  `r03=''`. Linux: `e02=9a924982...` (the file `w/tr\`), `e03=''`.
- Actual (lci, both hosts): each step fails: `hashFiles: bad pattern "r/[!].txt"` (same for `[^]`, `[!]]x.txt`,
  `w/tr\`, `r/a.txt\`).
- Likely cause: `internal/expr/hashfiles.go:120-121` `doublestar.ValidatePattern` refuses what minimatch reads as
  literal text; `literalBrackets` (`:246`) handles only an unclosed `[` and a leading `]`, and passes a trailing `\`
  through (`:250`).
- Duplicates: none for hashFiles. Neighbours: #171 (paths filters), #264/#266 (artifact/cache unmatched `[`),
  Sathvikar01#349/#450/#808 (CLOSED, other bracket forms).

### 5. hashFiles does not expand a leading `~`: `hashFiles('~/a.txt')` hashes the workspace directory `~`; GitHub reads the home directory

- OS: both. Fixture `xs-min-tilde`, run https://github.com/sankalphs/lci-difftest/actions/runs/47757351334
```yaml
      - run: python mk.py   # ~/a.txt and t/a.txt in the workspace (a directory named "~")
      - env:
          H01: ${{ hashFiles('~/a.txt') }}
          H02: ${{ hashFiles('~/a.txt', 't/a.txt') }}
        run: echo "DIFF::h01=$H01 h02=$H02"
```
- Expected (GitHub, both OSes): `h01=''` (the path is `$HOME/a.txt`, outside the workspace), `h02` = hash of
  `t/a.txt` only.
- Actual (lci): `h01` = hash of the workspace file `~/a.txt`; `h02` hashes both files.
- Also (xs-fuzz2 h03/h06, Linux): `format('~/{0}/t/a.txt', <workspace path relative to $HOME>)` gives the hash on
  GitHub (the workspace is under /home/runner); lci gives `''`.
- Likely cause: `internal/expr/hashfiles.go:66-100` has no `~` / `~/` step (@actions/glob `Pattern.fixupPattern`
  replaces a leading `~` segment with `os.homedir()`). Low.
- Duplicates: none for hashFiles. Neighbours, CLOSED: Sathvikar01#404/#892 (tilde in cache/artifact paths).

### 6. hashFiles `**/` (and `!**/`) at the workspace root leaves out root-level files; GitHub includes them

- OS: both. Fixture `xs-min-rootdir`, run https://github.com/sankalphs/lci-difftest/actions/runs/47757380691
```yaml
      - run: python mk.py   # top.txt and d/f.txt
      - env:
          G04: ${{ hashFiles('top.txt', '!**/') }}
        run: echo "DIFF::g04=$G04"
```
- Expected (GitHub, both OSes): `g04=''`. `**/` gets the implicit `**/**`, which matches `top.txt` too, so the
  exclude removes it. `hashFiles('**/', '!.git', '!.github')` (g01, g02) also hashes the root files.
- Actual (lci): `g04` = hash of `top.txt` (14ddf84d...). g01 = only the files in subdirectories (decoded: the
  committed `__pycache__/mk.cpython-311.pyc` and `d/f.txt`; Linux byte order, Windows NTFS order). `d/**/` matches (g03).
- Likely cause: `internal/expr/hashfiles.go:591-601` `matchFileOrParent` with dirOnly starts at the parent and stops at
  `""`, so the root directory never matches a dir-only pattern. Low.
- Duplicates: none. Related CLOSED: Sathvikar01#167 (trailing slash).

### 7. hashFiles `?` and `[...]` match one UTF-16 unit on GitHub; lci matches one code point (names with emoji / non-BMP characters)

- OS: both. Fixture `xs-min-astral`, run https://github.com/sankalphs/lci-difftest/actions/runs/47757343725
```yaml
      - run: python mk.py   # u/😀.txt u/a.txt u/ab.txt u/😀😀.txt
      - env:
          A01: ${{ hashFiles('u/?.txt') }}
          A02: ${{ hashFiles('u/??.txt') }}
          A03: ${{ hashFiles('u/[😀].txt') }}
          A05: ${{ hashFiles('u/????.txt') }}
        run: echo "DIFF::a01=$A01 a02=$A02 a03=$A03 a05=$A05"
```
- Expected (GitHub, both OSes; decoded with xs_dec.py): `u/?.txt` = [a.txt]; `u/??.txt` = [ab.txt, 😀.txt];
  `u/[😀].txt` = ''; `u/[!a].txt` = ''; `u/????.txt` = [😀😀.txt].
- Actual (lci): `u/?.txt` = [a.txt, 😀.txt]; `u/??.txt` = [ab.txt, 😀😀.txt]; `u/[😀].txt` = [😀.txt];
  `u/[!a].txt` = [😀.txt]; `u/????.txt` = ''.
- Likely cause: doublestar matches runes (`internal/expr/hashfiles.go:597`); minimatch builds a JS RegExp without
  the `u` flag. `literalSegment` (`:416`) counts runes where getLiteral counts UTF-16 units. Low.
- Duplicates: none. Related CLOSED: Sathvikar01#920 (expression ordering for supplementary characters).

### 8. (low) Windows: case folding and file order differ for non-ASCII names; `[A-z]` lower-cased; `::$DATA` paths

- OS: windows. Fixture `xs-min-winfold` (run https://github.com/sankalphs/lci-difftest/actions/runs/47757411710),
  `xs-min-badclass` r04/r05.
- Files are made without their ASCII twins (no NTFS clash): `f/K.txt` with U+212A KELVIN SIGN, `f/İ.txt`, `f/ẞ.txt`,
  `g/ß.txt` + `g/ss.txt`, `o/z.txt` `o/ı.txt` `o/😀.txt` `o/U+E000.txt`.
```yaml
      - run: python mk.py   # f/<U+212A>.txt f/İ.txt f/ẞ.txt g/ß.txt g/ss.txt o/z.txt o/ı.txt o/😀.txt o/<U+E000>.txt t/a.txt
      - env:
          F01: ${{ hashFiles('f/k.txt') }}
          F04: ${{ hashFiles('g/ß.txt', 'g/ss.txt') }}
          O01: ${{ hashFiles('o/*') }}
          W01: ${{ hashFiles('t/a.txt::$DATA') }}
        run: echo "DIFF::f01=$F01 f04=$F04 o01=$O01 w01=$W01"
```
- GitHub vs lci (lists decoded with xs_dec.py):
  - `f/k.txt`, `f/i.txt`, `f/ß.txt`: GitHub `''`; lci hashes the Kelvin / İ / ẞ file (Go `strings.ToLower`
    folds them; minimatch nocase and NTFS do not). Same class as #239.
  - `('g/ß.txt', 'g/ss.txt')`: GitHub hashes only `ß.txt` (b7977876); `('g/SS.txt', 'g/ß.txt')` gives only
    `ss.txt` (a3dbbcdf). Likely: getSearchPaths keys use JS `toUpperCase`, which makes both `SS`, so the second
    search path is dropped. lci hashes both.
  - `o/*`: GitHub = `[z, ı, 😀, U+E000]` (b7bd1a01), NTFS order (upcase table, UTF-16 units). lci =
    `[ı, z, U+E000, 😀]` (fa703f20): `ntfsLess` uses Go `ToUpper` + UTF-8 order, so `ı` sorts as `I` and `😀`
    sorts after U+E000. xs-fuzz2 o04 `o/[!a-zA-Z]*` (Windows, value read from a local lci run) differs the same way. xs-fuzz2 o01-o04 and
    the root-wide g21-g25 differ for the same reason (ſ, µ, ı, astral).
  - `r/[A-z].txt`: GitHub `[a, q, ^, _]`, lci `[a, q]`. `r/[Z-a].txt`: GitHub `[a, ^, _]`, lci `''`. lci
    lower-cases the pattern to `[a-z]` / `[z-a]`, and the range loses `_ ^ [ ] \``. GitHub keeps the range
    and folds case.
  - `t/a.txt::$DATA`: GitHub hashes `t/a.txt` (lstat opens the default stream); lci `''`.
- Likely cause: `internal/expr/hashfiles.go:111-113` (`strings.ToLower` on the whole pattern), `:371-382`
  `ntfsLess`, `:434` `searchPaths` dedupe, `:549-587` `lookupEntry` (exact name match).
- Duplicates: #239 (OPEN, Unicode case folding in other areas); Sathvikar01#807 (CLOSED, mixed-case order).
  Suggest a comment on #239, not a new issue.

### 9. (low) Pattern text edge cases: trim set, lone CR on Windows, NUL

- OS: both (lone CR: windows). Fixture `xs-min-trim`, run https://github.com/sankalphs/lci-difftest/actions/runs/47757390914
```yaml
      - env:
          U01: ${{ hashFiles(fromJSON('"\ufefft/a.txt"')) }}
          U02: ${{ hashFiles(fromJSON('"t/a.txt\u0085"')) }}
          M01: ${{ hashFiles(fromJSON('"t/a.txt\rt/b.txt"')) }}
          P02: ${{ hashFiles(fromJSON('"t/a.txt\u0000t/b.txt"')) }}
        run: echo "DIFF::u01=$U01 u02=$U02 m01=$M01 p02=$P02"
```
- Expected (GitHub): `u01` = hash of t/a.txt (JS `trim()` drops U+FEFF); `u02=''` (JS keeps U+0085);
  `m01` = hash of [t/a.txt, t/b.txt] on Windows (observed value; the reason a lone CR splits there is not
  checked), `''` on Linux; `p01`/`p02` = hash of t/a.txt (the value is cut at the NUL).
- Actual (lci): `u01=''`, `u02` = hash of t/a.txt, `m01=''` on Windows, `p01`/`p02=''`.
- Likely cause: `internal/expr/hashfiles.go:50-60` (`strings.Split(arg, "\n")` + `strings.TrimSpace`). Very low.
- Duplicates: none. NUL neighbour: #123.

### 10. (low) Disguised `.`/`..` segments: GitHub fails `t/[.][.]/a.txt`, `t/[.]/a.txt`, Linux `t/\.\./a.txt`; lci returns ''

- OS: both. Fixture `xs-min-dots`, run https://github.com/sankalphs/lci-difftest/actions/runs/47757402980
```yaml
      - run: python mk.py   # t/a.txt
      - id: d1
        continue-on-error: true
        env:
          D01: ${{ hashFiles('t/[.][.]/a.txt') }}
        run: echo "DIFF::d01=$D01"
      - if: always()
        run: echo "DIFF::o=${{ steps.d1.outcome }}"
```
- Expected (GitHub): the step fails: `hashFiles('t/[.][.]/a.txt') failed. Fail to hash files under directory ...`.
- Actual (lci): the step passes with `''`. `t/sub/../a.txt` fails on both sides (match).
- Likely cause: `internal/expr/hashfiles.go:78-81` checks the raw segment; @actions/glob checks the literal form
  (getLiteral) of each segment. Very low (lci is more lenient; the result is '' on both).
- Duplicates: #155 (artifact/cache `.`/`..`, OPEN) is a neighbour.

## Ruled out / notes

- xs-min-coeexpr: an expression error in a `continue-on-error: true` step's `env:` or `with:`. GitHub also gives
  outcome and conclusion `failure`, fails the job, and skips the next steps. lci matches; not a bug. (In xs-fuzz1 this
  looked like an lci bug only because one lci-only "bad pattern" error stopped the lci leg.)
- Matched on both OSes (xs-fuzz2, about 230 of 272 cases): `*`, `**`, `**/*.txt`, `?`, `[ab]`, `[!a]`, `[^a]`,
  unmatched `[`, `{a,b}` literal, `@(x)`/`+(x)`/`!(b)` literal, `#` names, `,`, spaces, unicode, `!`-names,
  trailing `/` (`t/sub/`, `t/*/`, `t/**/`, `t/sub/d/e.txt/`), `./`, `//`, `t/a.txt/**`, `**.txt`, `a**`, hidden
  files and dirs, a nested `.git`, empty files and dirs, `!` order across arguments, `!!`, `! x`, dir-only excludes,
  re-includes, newline / CRLF / comment lines in one argument, `env.PATS` block, empty and blank arguments, 12 and
  20 arguments, search-path order and dedupe, Linux escapes (`\[x\]`, `\a`, `\*`, `\\`), Windows `\` separators,
  absolute workspace paths (`/` and `\`, `//`, `!abs`), `/t/a.txt`, `runner.temp` (outside: ''), `--follow-symbolic-links`
  forms (alone, second, upper case, ` --x` with space, twice), `null`/number args, `T/A.TXT`/`*.TXT` case on each OS,
  Linux case-only twins `c/x.txt` `c/X.txt`, Linux file link `l/lf`, links as last segment.
- xs-big: a 100 MiB file and 5000 files (mixed `f`/`F`/`_`/`-` names, `.TXT`) in 10 patterns: MATCH on both OSes
  (lci Windows 77 s for the whole leg).
- xs-ctx: hashFiles in step `if:` before and after the file exists, truthy string `if:`, `!`-only `if:`, a file
  changed between two calls, `working-directory`, `with:` into a local composite and hashFiles inside it,
  actions/cache key and `cache-hit`, cache/restore `lookup-only` `cache-primary-key`/`cache-matched-key`,
  cache/save, restore in a later job (exact and prefix): MATCH.
- Not repeated (earlier children): hashFiles in job-level fields, `name:`, `timeout-minutes` (m-avail, m-hash);
  ignored files and the leg cache (zw); `checkout path:` (design).
- Not compared: xs-fuzz2 `o04` on Linux (the lci chunk failed on another case). Windows `l09`-`l11` (file link
  absent on Windows, junction as last segment) were checked in a local lci run: `''`, the same as GitHub.
- A pattern that is only `!`: not in the fuzz. ADR 0032 / Sathvikar01#345 say lci fails it, as @actions/glob does.
- The min fixtures hold a committed `__pycache__/mk.cpython-311.pyc` (from a local py_compile before publish).
  It is the same on all sides; only the root-wide g01/g02 cases read it.
- WSL `os.listdir` order differs from GitHub ext4 order (environment); hashFiles sorts, so no effect.
