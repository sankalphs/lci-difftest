# QM: upload-artifact / download-artifact path and root rules (one run)

lci build: Windows `lci` and WSL `~/.local/bin/lci` = main 138b83f2 (`lci 0.0.0-dev+138b83f2`). Source checked on
main e363bbc7: no commit in 138b83f2..e363bbc7 changes the artifact shims (only setup-java in `internal/shims`).
Harness: `python harness/difftest.py all <fixture>` with `difftest.json` `{"lci_args": ["--parallel", "1"]}`.

## 1. upload-artifact: lci counts the 256-character name limit in code points; GitHub counts UTF-8 bytes, so a non-ASCII name of 257-1024 bytes uploads in lci (false green)

- OS: both. lci 138b83f2 (main e363bbc7 has the same code).
- GitHub runs: 49448019292 (minimal), 49447663871 (first find, `qm-names`).
- Expected (GitHub): the artifact service refuses every name longer than 256 UTF-8 bytes. The step fails with
  `Failed to CreateArtifact: Received non-retryable error: Failed request: (400) Bad Request: name invalid length for
  artifact name: must be between 1 and 256 characters`. Results on GitHub (both OSes):

  | name | code points | UTF-8 bytes | GitHub | lci |
  |---|---|---|---|---|
  | `L` + 255 × `a` | 256 | 256 | success | success |
  | `L` + 127 × `é` + `a` | 129 | 256 | success | success |
  | `L` + 128 × `é` | 129 | 257 | failure | success |
  | `L` + 63 × U+1F600 + `abc` | 67 | 256 | success | success |
  | `L` + 64 × U+1F600 | 65 | 257 | failure | success |
  | `L` + 255 × `é` | 256 | 511 | failure | success |
  | `L` + 127 × U+1F600 + `b` | 129 | 510 | failure | success |
  | `L` + 255 × U+1F600 | 256 | 1021 | failure | success |

- Actual (lci): every name of 256 code points or fewer uploads. The step passes, `artifact-id` is set, and a later
  `download-artifact` with that `name:` gets the files. On GitHub the download fails (`Artifact not found for name`).
- Repro: `lci run --json --parallel 1` on the fixture. No other flag.
- Minimal fixture: `qm-min-namelen` (`names.py` writes the names to `GITHUB_OUTPUT`; one upload step per name with
  `continue-on-error: true`; markers `a`..`e` are the step outcomes).

  ```yaml
  - id: n
    run: python names.py   # c = ('L' if Linux else 'W') + 'é' * 128  -> 129 code points, 257 bytes
  - id: c
    continue-on-error: true
    uses: actions/upload-artifact@v4
    with:
      name: ${{ steps.n.outputs.c }}
      path: names.py
  - run: echo "DIFF::c=${{ steps.c.outcome }}"   # GitHub failure, lci success
  ```

- Likely cause: `internal/shims/artifact_shims.go:196` `storeArtifact` checks
  `utf8.RuneCountInString(name) > maxArtifactName`. The service counts bytes (`len(name)`).
- Regression check: 5b2d0a9 on Windows also passes the 257-byte names (same difference). 5b2d0a9 on Linux fails all
  five names of `qm-min-namelen`, also the 256-byte ones, because the store directory name is longer than 255 bytes
  (#138). So the difference is not new on main.
- Duplicates: none open. #138 (closed) is the opposite direction (a 256-character ASCII name failed in lci). Its fix
  added the code-point count.
- Severity: low (non-ASCII names over 256 bytes are rare), but it is a false green: the run passes in lci and fails
  on GitHub.

## 2. upload-artifact: a file whose name is not valid Unicode (Linux: not UTF-8; Windows: a lone surrogate) is uploaded by lci; GitHub leaves it out with no message

- OS: both. lci 138b83f2.
- GitHub runs: 49448026590 (minimal), 49447655997 (first find, `qm-art1`, Linux only).
- Expected (GitHub): `path: u/` with `u/ok.txt` and `u/b<0xFF>d.txt` (Linux) or `u/b<U+DC80>d.txt` (Windows) logs
  `With the provided path, there will be 1 file uploaded`, with no warning. The downloaded artifact has `ok.txt`
  only.
- Actual (lci): the artifact has both files. A later job's download gets `ok.txt` and the file with the raw name
  (`b\xffd.txt` on Linux, WTF-8 `b\xed\xb2\x80d.txt` on Windows).
- Repro: `lci run --json --parallel 1`.
- Minimal fixture: `qm-min-badname`.

  ```yaml
  up:
    steps:
      - uses: actions/checkout@v4
      - run: |
          mkdir -p u
          echo ok > u/ok.txt
          python -c "
          import sys
          n = b'u/b\xffd.txt' if sys.platform != 'win32' else 'u/b\udc80d.txt'
          open(n, 'wb').write(b'bad')
          "
      - uses: actions/upload-artifact@v4
        with:
          name: qm-bad-${{ runner.os }}
          path: u/
  dl:
    needs: up
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: qm-bad-${{ runner.os }}
          path: got
      - run: test "$(ls got | wc -l)" -eq 2   # GitHub: fails (1 file); lci: passes (2 files)
  ```

- Likely cause: `internal/shims/artifact_shims.go` `collect` / `walkFollow` add every entry that Go reads. Go keeps the
  raw bytes (Linux) or WTF-8 (Windows). On GitHub (likely, not observed directly): Node reads the name as
  `b\uFFFDd.txt`, the stat of that path fails with ENOENT, and upload-artifact's glob option
  `omitBrokenSymbolicLinks: true` drops it silently as a broken link.
- Regression check: 5b2d0a9 gives the same result on both OSes (not new on main).
- Duplicates: none (searched "UTF-8 file name", "non-UTF-8", "invalid UTF-8 upload", "surrogate", "U+FFFD", "broken symbolic" on sankalphs/lci and
  Sathvikar01/lci). Sathvikar01/lci#256 (closed) is about the characters `" : < > | * ?` in names, not about encoding.
- Severity: low.

## 3. (low, Windows) upload-artifact / download-artifact: a drive-relative `path:` (`D:q/*.txt`, `D:got`) is joined below the workspace and fails; GitHub uses the drive's cwd

- OS: windows. lci 138b83f2.
- GitHub runs: 49448035347 (minimal), 49447655997 (first find, `qm-art1`, steps `w1` and `w5`).
- Expected (GitHub): the fixture takes the workspace drive (`${GITHUB_WORKSPACE:0:2}`, `D:` on GitHub, `C:` in lci)
  and gives it with no separator after the colon. upload-artifact with `path: D:q/*.txt` and
  `if-no-files-found: error` uploads `x.txt` (success, `artifact-id` set). download-artifact with `path: D:got`
  writes `got/x.txt` in the workspace. `download-path` is `<workspace>\got` (Node `path.resolve` and `@actions/glob`
  resolve a drive-relative path against the current directory of that drive, which is the workspace).
- Actual (lci): the upload fails with `##[error]no files were found with the provided path: C:q/*.txt; no artifact is
  stored`. The download fails with `##[error]mkdir %TEMP%\lci-difftest-work\<clone>\C:got: The directory name is
  invalid.`, and `download-path` is empty.
- Repro: `lci run --json --parallel 1` on Windows.
- Minimal fixture: `qm-min-drvrel`.

  ```yaml
  - id: drv
    run: |
      mkdir -p q && echo x > q/x.txt
      echo "d=${GITHUB_WORKSPACE:0:2}" >> "$GITHUB_OUTPUT"
  - uses: actions/upload-artifact@v4
    with:
      name: qm-drv-up
      if-no-files-found: error
      path: ${{ steps.drv.outputs.d }}q/*.txt      # GitHub uploads x.txt; lci fails
  # later job:
  - uses: actions/download-artifact@v4
    with:
      name: qm-drv-ctl
      path: ${{ steps.drv.outputs.d }}got          # GitHub writes got/x.txt; lci fails (mkdir ...\C:got)
  ```

- Likely cause: `internal/shims/artifact_shims.go:624` `pathLine`: `filepath.IsAbs("C:q")` is false, so the line is
  joined to the workspace (`<ws>\C:q`). `absPath` (download `path:`, line 327) does the same.
- Regression check: 5b2d0a9 gives the same result (not new on main).
- Duplicates: #729 (open) is the same drive-relative form for `hashFiles`; #631 (closed) is the same form for
  `working-directory`. Sathvikar01/lci#694 (closed) fixed drive-root paths (`\dir`) for download-artifact, not
  drive-relative ones. actions/cache paths probably have the same gap (same `pathLine`; not tested here).
- Severity: low.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| qm-art1 | 6 diffs: `w1` drive-relative upload, `w5` drive-relative download (both "Artifact paths: a drive-relative path" above); all else MATCH | 1 diff: `x14` non-UTF-8 file name uploaded ("file whose name is not valid Unicode" above); all else MATCH | 49447655997 |
| qm-names | 4 upload + 5 download diffs: names over 256 bytes ("256-character name limit" above) | same | 49447663871 |
| qm-min-namelen | 2 diffs (`c`, `e`: 257 bytes) | 2 diffs (`c`, `e`) | 49448019292 |
| qm-min-badname | 1 diff (`got`, lone surrogate kept) | 1 diff (`got`, 0xFF name kept) | 49448026590 |
| qm-min-drvrel | 4 diffs (`up`, `dl`, `got`, `out`) | MATCH (Windows-only jobs) | 49448035347 |

## Comment candidates

(none)

## Notes

- The name-length finding is in the area of #138 (closed), but in the other direction (lci accepts names that GitHub
  refuses). It is written as a new finding; a comment on #138 is the other choice.
- 5b2d0a9 builds (Windows exe and Linux binary) were made from a `git clone --shared` of D:\Coding\lci in my scratch
  dir and run through `harness/local.py` with `LCI=<build>`; results above. All deleted at the end.
- Artifacts are compared by the downloaded file list (relative path, size, first 8 hex of SHA-256), from `list.py`
  in each fixture.

## Checked and matching

All in `qm-art1` (both OSes unless stated), upload-artifact@v4 unless stated:

- Root (least common ancestor): `q/bar/x.txt` + `q/barbaz/y.txt` (sibling names with a shared prefix: root `q`,
  `bar/x.txt`, `barbaz/y.txt`); a directory `q/d1` + a file `q/d2/f.txt` in a sibling dir (root `q`); a file line
  `q/d1/sub/b.txt` + its parent `q/d1` (one search path, root `q/d1`).
- Excludes: `q/d1/**` + `!q/d1/**` with `if-no-files-found: error` (failure, no id) and with the default warn
  (success, no id); `q/**` + `!q/d1` (a directory exclude without `**` drops its files); `q/` + `!**/*.log`; `q/` with
  three excludes that leave only `q/deep/s/z.txt` (root stays `q`: `deep/s/z.txt`).
- Hidden: `h/` with `h/.a/.b/f.txt`, `h/.a/g.txt`, `h/w/.x`, `h/v.txt`: default gives `v.txt` only;
  `include-hidden-files: true` gives all four. Same default with `upload-artifact@v6`.
- `.git`: `path: '*/HEAD'` finds nothing by default (warning, success); with `include-hidden-files: true` the
  artifact is `.git/HEAD` only (same 27 bytes and hash).
- `path:` with CRLF line ends (`fromJSON('"q/bar/x.txt\r\nq/d2/f.txt\r\n"')`): two files, root `q`.
- (Linux) a matched file with mode 000: the upload step fails on both (GitHub `EACCES ... open`), and a later
  download by that name fails on both.
- (Windows) `path: qw.` for a directory `qw`: no files on both (success, warning).
- download-artifact: pattern `qm-*-<OS>` into `qmall/<name>/` (11 artifacts, same trees); `@v6` and `@v7` with one
  pattern match are flat in `path`; `@v8` by `name:`; `path: 'qm dl/ü x/'` (blanks, non-ASCII, trailing `/`):
  same files, `download-path` = `<ws>/qm dl/ü x`; (Linux) `path:` that is a symlink to a directory (files go into
  the target, the link stays); (Windows) `path: qmw4.` (same directory name and `download-path` on both).
- Artifact names (`qm-names`): `>` refused on both (`Contains the following character: Greater than >`); LF and CR
  inside a name refused on both; a trailing blank + tab is trimmed (download by the trimmed name works on both);
  256 ASCII characters upload on both; 257 ASCII characters and 257 × `é` fail on both.

## Ruled out

- `qm-names` `dall` (pattern download of all long names into `dall/<name>/`): fails on both (GitHub `ENAMETOOLONG`
  on Linux, `ENOENT` on Windows; a 256-character directory name is too long for the file system).
- Not tested again (covered by XO, WL, UM, RW, ZH, SR, ZZ): `merge-multiple` clash winner (GitHub order not stable),
  `artifact-ids`, `~` paths (#461), names with `/ \ : " < | * ?`, control characters and trailing dot/space (#267,
  #505), two uploads of one name in one job with and without `overwrite`, missing names, exec bit after download,
  empty dirs, symlinks in uploads, `..`/`.` segments (#155), trailing `/` (#263).
