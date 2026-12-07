# Findings, prefix xo (artifact fuzz: upload-artifact@v4 / download-artifact@v4)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL). Generator: `findings/xo_gen.py` (fixtures `xo-*`),
diff grouper: `python findings/xo_cmp.py <fixture> [case-regex]`.
Each fixture: `mk.py` makes the test tree (`t/`, `t2/`, Linux-only `tw/` odd names and `tl/` symlinks) with exact
bytes in a step (nothing committed but the scripts); job `up` (matrix ubuntu/windows) uploads with
`continue-on-error: true`, `retention-days: 1`; job `down` (`needs: up`) downloads into `dl/<case>`;
`man.py` prints `DIFF::m.<case>.<escaped path>=F:<size>:<sha256/10>:<mode Linux>:<mtime old/new>` (or `D` / `L`),
`outs.py` prints `DIFF::s.<step id>=<outcome>|artifact-id=digits|artifact-url=gh|artifact-digest=hex64|download-path=WS/...`
from `toJSON(steps)`.

Reproduce any finding: `cd D:\Coding\lci-difftest && python findings/xo_gen.py min && python harness/difftest.py all <fixture>`
(`xo_gen.py` sub-commands: `up names dl min min8 raw cache posix2`).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| xo-up (68 upload cases) | 66 diffs: F1 (p10 p11 p17 p18 p53 p54 p58), F2 (p12), F7 (p20) | 77 diffs: F1, F2, F3 (p28 p29), F8 (p71) | https://github.com/sankalphs/lci-difftest/actions/runs/47748675827 |
| xo-names (22 name/input cases) | 98 diffs: F4 (n01 n03 n04 n05 dmm), F5 (n08 n09 n21), F6 (n12b), F9 (n10), n17 (notes), dpat (cause F5) | 72 diffs: F4, F9, n17 | https://github.com/sankalphs/lci-difftest/actions/runs/47748683024 |
| xo-dl (58 download patterns + 12 shapes) | 42 diffs: F10 (q06 q07 q51), F12 (q12) | 42 diffs: same | https://github.com/sankalphs/lci-difftest/actions/runs/47748689404 |
| xo-min-trailsep | 36 diffs (F1) | 36 diffs (F1) | https://github.com/sankalphs/lci-difftest/actions/runs/47749443618 |
| xo-min-bracket | 8 diffs (F2, F7) | 6 diffs (F2) | https://github.com/sankalphs/lci-difftest/actions/runs/47749451416 |
| xo-min-bsesc | MATCH | 10 diffs (F3) | https://github.com/sankalphs/lci-difftest/actions/runs/47749458235 |
| xo-min-emptyin | 17 diffs (F4) | 17 diffs (F4) | https://github.com/sankalphs/lci-difftest/actions/runs/47749464434 |
| xo-min-namewin | 13 diffs (F5, F6, F9) | 5 diffs (F9) | https://github.com/sankalphs/lci-difftest/actions/runs/47749470385 |
| xo-min-dlposix (v4) | 9 diffs (F10 p1, F12 p2) | 9 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47749477108 |
| xo-min-dlposix8 (download-artifact@v8) | 13 diffs (F10, F12) | 13 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47749693757 |
| xo-min-dlposix2 (v4; class without `-`; refused name characters) | 5 diffs (F10 p3 only) | 5 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47750603038 |
| xo-min-dlposix28 (v8, same patterns) | 16 diffs: F10 p3 + fixture artifact (notes) | 16 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47750610205 |
| xo-min-zipname | MATCH | 8 diffs (F8) | https://github.com/sankalphs/lci-difftest/actions/runs/47749483962 |
| xo-raw (upload-artifact@v7 `archive: false` + download-artifact@v8, 11 cases) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47750019783 |
| xo-cachepath (actions/cache save/restore, 5 path cases) | 26 diffs (F11) | 29 diffs (F11) | https://github.com/sankalphs/lci-difftest/actions/runs/47750026055 |

Total: 15 fixtures, 15 harness runs. Full MATCH on both hosts: 1 (xo-raw).

## F1. upload-artifact: a trailing `/` in a `path:` line is dropped, so `dir/*/` also uploads the files of `dir`, and `file.txt/` uploads the file; GitHub matches only directories

- OS: both. Fixture `xo-min-trailsep` (fuzz: `xo-up` p10 p11 p17 p18 p53 p54 p58).
- Minimal workflow (job `up`; files `t/a.txt`, `t/k.txt`, ... and directories `t/sub/`, `t/dir.txt/` exist):

```yaml
      - id: s1
        uses: actions/upload-artifact@v4
        with: { name: xo-s1-${{ runner.os }}, path: t/*/ }
      - id: s2
        uses: actions/upload-artifact@v4
        with: { name: xo-s2-${{ runner.os }}, path: t/a.txt/ }
      - id: s3
        uses: actions/upload-artifact@v4
        with:
          name: xo-s3-${{ runner.os }}
          path: |
            t/**
            !t/*/
```
  Job `down` (needs: up) downloads each name into `dl/<id>` and lists the tree.
- Steps: `python harness/difftest.py all xo-min-trailsep`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47749443618, both OS):
  - s1 `t/*/`: only files below sub-directories: `dir.txt/inner.txt`, `sub/c.log`, `sub/c.txt`, `sub/deep/d.txt`.
  - s2 `t/a.txt/`: `##[warning]No files were found with the provided path: t/a.txt/. No artifacts will be uploaded.`
  - s3 `t/**` + `!t/*/`: the 14 top-level files of `t` (the `!` line excludes only the sub-directories).
- Actual (lci, Windows and WSL): s1 uploads all 18 files (also the top-level files of `t`); s2 uploads `a.txt`
  (artifact-id set); s3 uploads nothing (`no files were found ...`), so its download fails.
  Fuzz, same cause: `t/*.txt/` (GitHub: `dir.txt/inner.txt` only), `t/sub/*/`, `t/sub/**/*/`, `t/*.txt` + `!t/*.txt/`.
- Likely cause: `internal/shims/artifact_shims.go:436-450` `splitPattern`: `path.Clean` (line 446) and
  `filepath.Clean` (line 449) drop the trailing separator. In @actions/glob a pattern with a trailing separator
  (`Pattern.trailingSeparator`) returns `MatchKind.Directory`: it selects directories (and, by implicit
  descendants, the files below them), never a file; a `!` line with it excludes only directories.
- Duplicate check: "artifact trailing slash", "upload-artifact pattern directory", "cache trailing slash" in
  sankalphs/lci and Sathvikar01/lci: no match. Related, CLOSED: Sathvikar01#167 (hashFiles trailing slash).

## F2. upload-artifact: a path with an unmatched `[` (`t/a[b.txt`) finds no files; GitHub uploads the file

- OS: both. Fixture `xo-min-bracket` step b1 (fuzz: `xo-up` p12).
- Minimal workflow (the file `t/a[b.txt` exists):

```yaml
      - id: b1
        uses: actions/upload-artifact@v4
        with: { name: xo-b1-${{ runner.os }}, path: 't/a[b.txt' }
      # job down (needs: up):
      - uses: actions/download-artifact@v4
        with: { name: xo-b1-${{ runner.os }}, path: dl/b1 }
```
- Steps: `python harness/difftest.py all xo-min-bracket`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47749451416, both OS): upload
  succeeds (artifact-id set); the download gives `a[b.txt` (51 bytes).
- Actual (lci, both hosts): `##[warning]no files were found with the provided path: t/a[b.txt; no artifact is stored`;
  the download fails.
- Likely cause: `internal/shims/artifact_shims.go:439` reads every segment with `[` as a glob, and
  `glob.matches` (line 468) ignores the `ErrBadPattern` of `doublestar.Match` for an unclosed `[`, so nothing
  matches. @actions/glob (`Pattern.getLiteral`) and Minimatch read an unclosed `[` as a literal character.
- Duplicate check: "artifact bracket", "cache bracket": no match for upload/cache paths. Same class, other code,
  CLOSED: Sathvikar01#302 (download pattern), #349 (hashFiles).

## F3. upload-artifact on Linux: a backslash in `path:` is literal; GitHub reads it as an escape (`t/sp\ ace.txt`, `t/\a.txt`)

- OS: linux (on Windows `\` is a separator and lci matches GitHub). Fixture `xo-min-bsesc` (fuzz: `xo-up` p28 p29).
- Minimal workflow (files `t/sp ace.txt` and `t/a.txt` exist; no file name has a backslash):

```yaml
      - id: e1
        uses: actions/upload-artifact@v4
        with: { name: xo-e1-${{ runner.os }}, path: 't/sp\ ace.txt' }
      - id: e2
        uses: actions/upload-artifact@v4
        with: { name: xo-e2-${{ runner.os }}, path: 't/\a.txt' }
```
  Job `down` downloads both by name.
- Steps: `python harness/difftest.py all xo-min-bsesc`.
- Expected (GitHub ubuntu, https://github.com/sankalphs/lci-difftest/actions/runs/47749458235): both uploads
  succeed; the artifacts hold `sp ace.txt` and `a.txt`.
- Actual (lci WSL): `no files were found with the provided path: t/sp\ ace.txt` (and `t/\a.txt`); both
  downloads fail.
- Likely cause: `internal/shims/artifact_shims.go:403-450` (`pathLine`, `splitPattern`) has no escape handling.
  @actions/glob on Linux/macOS reads `\x` as `x`, in literal segments (`Pattern.getLiteral`) and in globs
  (Minimatch). Also in actions/cache paths (F11 c2).
- Duplicate check: "artifact backslash escape", "artifact escape", "cache backslash": no match.

## F4. Artifact shims treat an explicit empty input as absent: `name: ''`, `include-hidden-files: ''`, `overwrite: ''`, `if-no-files-found: ''`, `merge-multiple: ''` pass with the default; GitHub fails the step (false green)

- OS: both. Fixture `xo-min-emptyin` (fuzz: `xo-names` n01 n03 n04 n05 dmm).
- Minimal workflow (each step alone shows it):

```yaml
      - id: m1
        uses: actions/upload-artifact@v4
        with: { name: '', path: t/a.txt }
      - id: m2
        uses: actions/upload-artifact@v4
        with: { name: xo-m2-${{ runner.os }}, if-no-files-found: '', path: t/a.txt }
      - id: m3
        uses: actions/upload-artifact@v4
        with: { name: xo-m3-${{ runner.os }}, include-hidden-files: '', path: t/a.txt }
      - id: m4
        uses: actions/upload-artifact@v4
        with: { name: xo-m4-${{ runner.os }}, overwrite: '', path: t/a.txt }
      # job down (needs: up):
      - id: dmm
        uses: actions/download-artifact@v4
        with: { name: xo-m2-${{ runner.os }}, merge-multiple: '', path: dl/mm }
```
  The real-world shape is an expression that is empty: `name: ${{ matrix.artifact }}` for a leg without that
  key, or `overwrite: ${{ inputs.overwrite }}` in a reusable workflow called without it.
- Steps: `python harness/difftest.py all xo-min-emptyin`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47749464434, both OS; the runner
  gives the action `''` for a key written as empty and applies the action.yml default only to a missing key):
  - m1: `##[error]Provided artifact name input during validation is empty`; no artifact.
  - m2: `##[error]Unrecognized if-no-files-found input. Provided: . Available options: warn,error,ignore`; the step
    fails, but the artifact is uploaded (artifact-id set).
  - m3, m4: `##[error]Input does not meet YAML 1.2 "Core Schema" specification: include-hidden-files` (`overwrite`); no artifact.
  - dmm: `##[error]Unable to download artifact(s): Input does not meet YAML 1.2 "Core Schema" specification: merge-multiple`.
- Actual (lci, Windows and WSL): all five steps succeed. m1 stores an artifact named `artifact`; m3 and m4
  upload; dmm downloads. Without `continue-on-error` the job is green where GitHub is red.
- Not affected: `retention-days: ''` and `compression-level: ''` (the action skips an empty value; match).
- Likely cause: `internal/shims/shims.go:103` `Call.Input` returns `""` for a missing and for an empty key;
  `internal/shims/artifact_shims.go` then uses the default: name (lines 39-42), `if-no-files-found` (73-75),
  `boolInput` (357-361, `case "", ...: false`). The shim must tell `with: {x: ''}` from a missing `x`
  (`_, ok := c.Inputs[name]`). Other shims with `boolInput`/defaults may have the same gap (not tested).
- Duplicate check: "upload-artifact empty input", "getBooleanInput empty", "include-hidden-files empty": no match.
  #154 is different (invalid non-empty values), #247 is an empty key.

## F5. Windows: an artifact name with a control character (tab, U+0001, U+001F) fails the upload; GitHub accepts it

- OS: windows. Fixture `xo-min-namewin` step w1 (fuzz: `xo-names` n08 n09 n21; U+007F and U+2028 work on both).
- Minimal workflow:

```yaml
      - id: w1
        uses: actions/upload-artifact@v4
        with: { name: "xo-w1\tx-${{ runner.os }}", path: t/a.txt }
      # job down (needs: up):
      - uses: actions/download-artifact@v4
        with: { name: "xo-w1\tx-${{ runner.os }}", path: dl/w1 }
```
- Steps: `python harness/difftest.py all xo-min-namewin`.
- Expected (GitHub windows, https://github.com/sankalphs/lci-difftest/actions/runs/47749470385): upload
  succeeds (artifact-id set); the download gives `dl/w1/a.txt`.
- Actual (lci Windows; text from `xo-names` n08):
  `##[error]rename C:\...\.git\lci\runs\<run>\artifacts.upload-906447001 C:\...\artifacts\xo-n08<TAB>x-Windows: The filename, directory name, or volume label syntax is incorrect.`;
  the download fails. WSL matches GitHub.
- Likely cause: `internal/shims/artifacts.go:134-146` `storeName` escapes `%`, a trailing dot/space and device
  names, but not U+0001-U+001F, which NTFS refuses (the other NTFS-refused characters are refused names on
  GitHub too). Escaping bytes < 0x20 as `%XX` fixes it; `artifactName` already unescapes.
- Note: a pattern/all download of such an artifact fails on GitHub Windows too
  (`ENOENT: no such file or directory, mkdir '...\dn\pat\xo-n08<TAB>x-Windows'`), so only the upload and a
  download by name differ.
- Severity: low. Duplicate check: "artifact control character", "artifact name tab": no match (Sathvikar01#475
  and #897 fixed the trailing dot and device names in the same function).

## F6. Windows: two artifact names that differ only in case (`xo-Case-…`, `xo-case-…`) collide; GitHub keeps two artifacts

- OS: windows. Fixture `xo-min-namewin` steps w2/w3 (fuzz: `xo-names` n12a/n12b).
- Minimal workflow:

```yaml
      - id: w2
        uses: actions/upload-artifact@v4
        with: { name: xo-Case-${{ runner.os }}, path: t/a.txt }
      - id: w3
        uses: actions/upload-artifact@v4
        with: { name: xo-case-${{ runner.os }}, path: t/k.txt }
      # job down (needs: up): download each name into dl/w2 and dl/w3
```
- Steps: `python harness/difftest.py all xo-min-namewin`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47749470385, both OS): both
  uploads succeed in one job (no 409); `xo-case-…` downloads `k.txt` and `xo-Case-…` downloads `a.txt`. A
  download of `XO-CASE-…` fails (`Artifact not found`, xo-names dn12c), so names are case-sensitive.
- Actual (lci Windows): w3 fails:
  `##[error]an artifact named "xo-case-Windows" already exists in this run; set overwrite: true to replace it`;
  its download fails. WSL matches GitHub.
- Likely cause: `internal/shims/artifacts.go:121-126` `free()` and `put()` (`os.Stat` / `os.Rename` on
  `filepath.Join(dir, storeName(name))`): the store is on a case-insensitive file system and `storeName` keeps
  case. Encode upper-case letters or keep a name→directory index.
- Duplicate check: "artifact name case", "artifact name Windows case": no match (#85 is another collision).

## F7. upload-artifact on Windows: a literal path with a character NTFS refuses (`|`, `<`) fails the step; GitHub warns "No files were found"

- OS: windows. Fixture `xo-min-bracket` steps b2/b3 (fuzz: `xo-up` p20 `t/+(a|k).txt`).
- Minimal workflow:

```yaml
      - id: b2
        uses: actions/upload-artifact@v4
        with: { name: xo-b2-${{ runner.os }}, path: 't/a|b.txt' }
      - id: b3
        uses: actions/upload-artifact@v4
        with: { name: xo-b3-${{ runner.os }}, path: 't/a<b.txt' }
```
- Steps: `python harness/difftest.py all xo-min-bracket`.
- Expected (GitHub windows, https://github.com/sankalphs/lci-difftest/actions/runs/47749451416): both steps
  succeed with `##[warning]No files were found with the provided path: t/a|b.txt. No artifacts will be uploaded.`
- Actual (lci Windows): both steps fail:
  `##[error]CreateFile C:\...\t\a|b.txt: The filename, directory name, or volume label syntax is incorrect.`
  WSL matches GitHub.
- Likely cause: `internal/shims/artifact_shims.go:558-567` (`collect`) returns every `os.Stat` error except
  `fs.ErrNotExist`; ERROR_INVALID_NAME should count as "not found".
- Severity: low. Duplicate check: "artifact path invalid character Windows": no match.

## F9. upload-artifact refuses the artifact name `.`; GitHub accepts it (`..` is refused by both)

- OS: both. Fixture `xo-min-namewin` step w4 (fuzz: `xo-names` n10/n11).
- Minimal workflow:

```yaml
      - id: w4
        uses: actions/upload-artifact@v4
        with: { name: '.', path: t/a.txt }
      # job down (needs: up):
      - uses: actions/download-artifact@v4
        with: { name: '.', path: dl/w4 }
```
- Steps: `python harness/difftest.py all xo-min-namewin`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47749470385): upload succeeds
  (artifact-id set); the download gives `a.txt`. `name: ..` fails on GitHub with
  `Failed to CreateArtifact: ... (400) Bad Request: name invalid artifact name specified` (lci refuses it too: match).
- Actual (lci, both): `##[error]artifact name "." is not valid: it must not contain " : < > | * ? \ / or a line break`.
- Likely cause: `internal/shims/artifact_shims.go:159` (`name == "."`). `storeName(".")` is already `%2E`.
- Severity: low. Duplicate check: "artifact name dot": no match.

## F10. download-artifact `pattern:` with a POSIX class next to `-` (`xo-[[:digit:]]*`) fails on GitHub ("Invalid escape"); lci downloads

- OS: both. Fixtures `xo-min-dlposix2` (v4) and `xo-min-dlposix28` (v8); first seen in `xo-dl` q06 q07 q51,
  `xo-min-dlposix`, `xo-min-dlposix8`.
- Minimal workflow (artifacts `xoalpha-<OS>`, `xo1-<OS>`, `xo-1-<OS>` uploaded in job `up`):

```yaml
      - id: p2
        uses: actions/download-artifact@v4   # same with @v8
        with: { pattern: 'xo[[:digit:]]*', path: dl/p2 }
      - id: p3
        uses: actions/download-artifact@v4
        with: { pattern: 'xo-[[:digit:]]*', path: dl/p3 }
```
- Steps: `python harness/difftest.py all xo-min-dlposix2 xo-min-dlposix28`.
- Expected (GitHub, v4 https://github.com/sankalphs/lci-difftest/actions/runs/47750603038, v8
  https://github.com/sankalphs/lci-difftest/actions/runs/47750610205, both OS):
  - p2 (and `xo[[:alpha:]]*`, `xo[[:punct:]][[:digit:]]*`): match as in lci (so Sathvikar01#898 is right).
  - p3: `##[error]Unable to download artifact(s): Invalid regular expression: /^xo\-[\p{Nd}][^/]*?$/u: Invalid escape`; the step fails.
- Actual (lci, both hosts, v4 and v8): p3 succeeds and downloads `xo-1-<OS>`.
- Cause: Minimatch turns a POSIX class into `\p{..}`, which needs the regexp flag `u`; it escapes `-` (also
  `,`, `#`, white space) in the literal part as `\-`, and `\-` is an invalid escape under `u` (checked with node:
  `new RegExp(String.raw`^xo\-dl\-[a-z]$`, 'u')` throws, without `\-` it compiles). Most artifact names have
  `-`, so in practice a POSIX class in a pattern fails on GitHub. lci: `internal/shims/minimatch.go:358-418`
  (`posixClasses`, `parseClass`) has no such failure.
- Severity: low. Duplicate check: Sathvikar01#898 (CLOSED, asked for the classes; its examples have no `-`).

## F12. download-artifact `pattern: 'xo-dl-!(alpha)*'` downloads `xo-dl-alpha-…`; GitHub leaves it out

- OS: both. Fixtures `xo-min-dlposix` (v4), `xo-min-dlposix8` (v8); fuzz `xo-dl` q12.
- Minimal workflow (artifacts `xo-dl-alpha-<OS>` and `xo-dl-beta-<OS>`):

```yaml
      - id: p2
        uses: actions/download-artifact@v4   # same with @v8
        with: { pattern: 'xo-dl-!(alpha)*', path: dl/p2 }
```
- Steps: `python harness/difftest.py all xo-min-dlposix`.
- Expected (GitHub, v4 https://github.com/sankalphs/lci-difftest/actions/runs/47749477108, v8
  https://github.com/sankalphs/lci-difftest/actions/runs/47749693757, both OS): only `xo-dl-beta-<OS>`.
- Actual (lci, both hosts, v4 and v8): `xo-dl-alpha-<OS>` and `xo-dl-beta-<OS>`.
- Not affected: `!(xoalpha)*` with the extglob at the start: GitHub and lci both include `xoalpha-<OS>`
  (`xo-min-dlposix2` p7). The fuzz had 54 other matching patterns, including other extglobs.
- Likely cause: `internal/shims/minimatch.go:304-311` (`case '!'`) accepts when some prefix of the name is not an
  alternative and the rest matches (`k = 0`: empty prefix, then `*` takes `alpha-...`). Minimatch puts the rest
  of the pattern into the negative lookahead (`(?!(?:alpha)<rest>)`) when the extglob is not at the start.
- Severity: low. Duplicate check: Sathvikar01#511 (CLOSED; `!(...)` inverted), Sathvikar01#257 (CLOSED). No match
  for this case.

## F11. actions/cache paths have F1, F2 and F3 too: `t/*/` and `t/a.txt/` keep files, `t/a[b.txt` fails the save step, Linux `t/sp\ ace.txt` saves nothing

- OS: both (c2 Linux only). Fixture `xo-cachepath`.
- Minimal workflow (one save per case in job `up`; job `down` removes `t`, restores with the same key/path and lists `t`):

```yaml
      - id: c3
        uses: actions/cache/save@v4
        continue-on-error: true
        with:
          key: xo-c3-${{ runner.os }}-${{ github.sha }}
          path: |
            t/a[b.txt
      # c1: t/*/   c2: t/sp\ ace.txt   c4: t/a.txt/   c5: t/** + !t/*/
      # job down: actions/cache/restore@v4 with the same key and path
```
- Steps: `python findings/xo_gen.py cache && python harness/difftest.py all xo-cachepath`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47750026055):
  - c1 `t/*/`: restore gives 6 files, all below sub-directories (`dir.txt/inner.txt`, `sub/...`).
  - c2 (ubuntu) `t/sp\ ace.txt`: saved; restore gives `sp ace.txt`, `cache-hit=true`.
  - c3 `t/a[b.txt`: saved; restore gives `a[b.txt`, `cache-hit=true`.
  - c4 `t/a.txt/`: `##[warning]Cache save failed.` (no files); the restore misses.
  - c5 `t/**` + `!t/*/`: same as lci (match).
- Actual (lci, both hosts):
  - c1: restore gives 21 files (all top-level files of `t` too).
  - c2 (WSL): not saved; the restore misses (`cache-matched-key=`).
  - c3: the save step FAILS: `##[error]save cache xo-c3-Windows-...: path t/a[b.txt: syntax error in pattern`;
    the restore misses.
  - c4: saved; the restore hits and gives `a.txt`.
- Likely cause: `internal/shims/cache.go:219` `resolveCachePaths` and `cache.go:290-305` `globPaths` use the same
  `splitGlob`/`splitPattern` as F1-F3 (`artifact_shims.go:403-450`); for c3 `doublestar.Glob` returns
  `ErrBadPattern`, which the cache code returns as an error. c5 matches for the cache but not for artifacts,
  so the two code paths differ in the `!` handling; a fix needs tests on both.
- Duplicate check: "cache trailing slash", "cache bracket", "cache backslash", "cache glob pattern",
  "syntax error in pattern" in both repos: no match (Sathvikar01#471 is a glob character in the workspace path,
  #167 is hashFiles).

## F8. (low, GitHub quirk) Linux: file names with `\` or a tab change on GitHub's zip round trip; lci keeps them

- OS: linux. Fixture `xo-min-zipname` (also `xo-up` p71).
- Minimal workflow: upload the directory `tw/` (files `bs\name.txt`, `sp\ ace.txt`, `tab<TAB>name.txt`) with
  `actions/upload-artifact@v4`, download by name in a later job.
- Expected (GitHub ubuntu, https://github.com/sankalphs/lci-difftest/actions/runs/47749483962): `bs\name.txt`
  becomes `bs/name.txt` (a directory `bs`), `sp\ ace.txt` becomes `sp/ ace.txt`, the tab becomes U+25CB
  (`tab○name.txt`). Contents are the same.
- Actual (lci WSL): the names keep `\` and the tab.
- Cause: GitHub's zip entry names; lci copies files (`internal/shims/artifacts.go:67` `put`, `copyTree`).
  Probably not worth an issue.

## Matched (no diff; GitHub-side values read where stated)

- Upload paths (`xo-up`): single file, directory, multi-line, LCA of two directories, `**/*.txt`, `!` excludes in
  every order and re-include, `include-hidden-files` true/false (`t/*`, `t/**/.*`, `t/.hid`), `[ab]`, `[!a]`, `[^a]`,
  `[a-c]`, `x[1]` (a one-char set is literal; uploads `x1.txt`), `?`, `***`, `**.txt`, `**/**`, `t/**/`, `t/sub/`,
  braces literal, `#` comment and blank lines, duplicate lines, one file by two spellings, absolute
  `${{ github.workspace }}` path, Windows case-insensitive `t/A.TXT`/`*.TXT`, `nope/**` with error/ignore, empty
  directory, zero-byte file, 50 MiB file with `compression-level: 0` (GitHub 52428800 bytes, same hash),
  `compression-level: 9`, `retention-days: 91`, Linux symlinks `tl/lnk` + `tl/lnkdir` and `tl` (GitHub uploads;
  links followed, broken link left out), names with a leading space, trailing dot, unicode, space.
- Both sides make no artifact (success, warning): `t/[[:alpha:]].txt`, `t/[]].txt`, literal `t/+(a|k).txt` on Linux.
- Round trip: bytes (CRLF, lone CR, binary); exec bit lost (644 on both); mtime not kept (both "new"); empty
  sub-directories not kept.
- Names (`xo-names`, `xo-min-dlposix2`): `..` and the characters `/ \ : " < | * ?` are refused by both (GitHub
  `The artifact name is not valid: ... Contains the following character: ...`); U+007F, U+2028, U+00A0,
  ASCII punctuation `#&;=+'![]{}~$@,^()` and backtick upload on both; `retention-days: ''` and
  `compression-level: ''` upload on both; `overwrite: yes` fails on both; `include-hidden-files: True` works;
  a wrong-case name download fails on both.
- Download (`xo-dl`): 54 of 58 patterns (braces, `{a..c}`, extglobs `+()` `@()` `*()` `?()`, `!`/`!!` negation,
  escapes, `#` comment, dot names with `.*`/`*`/`[.]`, case, `**`, unicode); `path` that is an existing file
  (fails on both); download over an existing 755 file keeps 755 and keeps other files (GitHub `0o755`, `keep.txt`
  kept); a file where the artifact needs a directory (fails on both); missing name; `name` + `pattern` (name
  wins); `merge-multiple` with `name`; pattern with no match (success); `path` with `..` and `./`;
  `merge-multiple` `TRUE`/`False`; `yes` fails on both.
- `xo-raw`: upload-artifact@v7 `archive: false` (one file, several files fail, zero-byte, `archive: no` fails,
  a directory with one file, `name` ignored, hidden file) and download-artifact@v8 by file name and pattern.

## Ruled out / notes

- `n02` (`name: ' '`): failure on both sides by coincidence: GitHub refuses the empty name (F4); lci fails because
  n01 already stored `artifact`. Covered by F4.
- `n17`: a name ending in U+FEFF. GitHub's `getInput` trims it (JavaScript `trim()`); Go's `strings.TrimSpace`
  does not, so lci stores `xo-n17-…<BOM>`. Downloads by name work on both; only a pattern download gives another
  directory name. Too rare to report.
- `dpat` on Windows (GitHub fails, lci passes): consequence of F5 (GitHub cannot make a directory with a tab).
- `xo-min-dlposix28` p1/p2/p4/p6 (GitHub nests under `<name>/`, lci flat): fixture artifact. The patterns have no
  OS suffix, so on GitHub they match the artifacts of both matrix legs (2 matches: nested), while each lci host
  runs one leg (1 match: flat, v5+). Not a bug.
- `artifact-digest` in lci is a manifest hash (#44); only its shape is compared.

## Not run here (covered by earlier fixtures)

- Download in the same job as the upload: `zh-min-art-badinput` (GitHub listing lag; not comparable).
- `~` paths (upload and download): `l-art-layout`, `l-art-download`, `w-path` (skipped to keep HOME clean).
- `artifact-ids`: `zh-art-merge`, `zh-min-art-ids`.
- Cross-leg/cross-job same name, matrix legs: #85 (`l-min-art-samename`); duplicate name in one job with and
  without `overwrite`: `d-artifacts`, `zh-art-up`.
- `retention-days: 0`, `compression-level` 10/`0x10`/`5.5`/invalid: `zh-art-up`, `zh-min-art-badinput`;
  `compression-level` 1-8 not run.
- Paths outside the workspace (`runner.temp`, LCA across roots): `w-winenv2`, `l-art-layout`, `zh-art-up`.
