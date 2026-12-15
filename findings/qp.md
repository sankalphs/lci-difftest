# QP: Windows path forms that lci resolves itself (differential test)

lci under test: Windows `lci` and WSL `~/.local/bin/lci`, main 138b83f2. Source checked: main e363bbc7 (no change in
the code paths below since 138b83f2). Every finding also occurs on 5b2d0a9 (Windows build; the Linux finding with a
Linux build), so none is "(main only)".

## 1. (Windows) working-directory with a `\\?\` prefix and a path that is not in canonical form (`/` separators, `.` or `..` segment, `\\`, trailing dot) fails "does not exist"; GitHub runs the step there

- OS: windows. lci 0.0.0-dev+138b83f2 (same on 5b2d0a9).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49451555713 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/49451050508 (qp-wdu, also inside a composite action).
- Minimal fixture: `qp-min-wdext`

```yaml
jobs:
  wdext:
    runs-on: windows-latest
    defaults: { run: { shell: pwsh } }
    steps:
      - uses: actions/checkout@v4
      - id: f
        run: |
          $ws = $env:GITHUB_WORKSPACE
          "ext=\\?\$ws" >> $env:GITHUB_OUTPUT
          "extfs=\\?\$($ws.Replace('\', '/'))" >> $env:GITHUB_OUTPUT
      - id: plain    # control: same on both
        continue-on-error: true
        working-directory: ${{ steps.f.outputs.ext }}\t
        run: Write-Output "DIFF::plain=$((Get-ChildItem -Name) -join ',')"
      - id: slash
        continue-on-error: true
        working-directory: ${{ steps.f.outputs.extfs }}/t
        run: Write-Output "DIFF::slash=$((Get-ChildItem -Name) -join ',')"
      - id: dotdot
        continue-on-error: true
        working-directory: ${{ steps.f.outputs.ext }}\t\deep\..
        run: Write-Output "DIFF::dotdot=$((Get-ChildItem -Name) -join ',')"
      # also: ${{ steps.f.outputs.ext }}\.\t, ${{ steps.f.outputs.ext }}\\t, ${{ steps.f.outputs.ext }}\t.
```

- Repro: `lci run --json --parallel 1` on Windows in a clone of the fixture (files `t/a.txt`, `t/deep/b.txt`).
- Expected (GitHub): all six steps succeed and list `deep,a.txt` (the runner normalizes the extended-length path:
  `/` to `\`, `.`/`..` and doubled separators, the trailing dot of `t.`).
- Actual (lci): `plain` passes; `slash`, `dotdot`, `dot`, `double`, `trail` fail:
  `##[error]working-directory \\?\C:/Users/<user>/AppData/Local/Temp/.../t does not exist or is not a directory`.
  With `continue-on-error` the job stays green, without it the job fails (false red). The same happens for a
  `working-directory:` of a step inside a composite action (`cw_extdd` in qp-wdu).
- Likely cause: `internal/runner/step.go:1208` `joinWorkDir` returns an absolute value as written; Win32 does not
  normalize a `\\?\` path, so `os.Stat` (`step.go:445`) fails. The runner's .NET path handling normalizes it.
- Severity: low (rare spelling; false red).
- Duplicates: none. #631 (drive-relative) and #90 (rooted without drive) are other forms; YF checked a plain `\\?\`
  prefix only (matches).

## 2. hashFiles with a `\\?\` extended-length pattern (`\\?\<workspace>\t\a.txt`, also with `**`) is `''` in lci; GitHub fails the expression ("Fail to hash files under directory")

- OS: windows. lci 0.0.0-dev+138b83f2 (same on 5b2d0a9).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49451574688 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/49451057294 and
  https://github.com/sankalphs/lci-difftest/actions/runs/49451547321 (qp-hash, qp-hash2: `hext`, `hextglob`).
- Minimal fixture: `qp-min-hashext`

```yaml
jobs:
  hashext:
    runs-on: windows-latest
    defaults: { run: { shell: pwsh } }
    steps:
      - uses: actions/checkout@v4
      - id: f
        run: |
          "ext=\\?\$env:GITHUB_WORKSPACE" >> $env:GITHUB_OUTPUT
      - id: h
        continue-on-error: true
        env:
          H: ${{ hashFiles(format('{0}\t\a.txt', steps.f.outputs.ext)) }}
        run: Write-Output "DIFF::h=[$env:H]"
      - name: after
        run: Write-Output "DIFF::after=ran"
      - if: always()
        run: Write-Output "DIFF::o_h=${{ steps.h.outcome }}"
```

- Repro: `lci run --json --parallel 1` on Windows.
- Expected (GitHub): `##[error]The template is not valid. ... hashFiles('\\?\D:\a\lci-difftest\lci-difftest\t\a.txt')
  failed. Fail to hash files under directory 'D:\a\lci-difftest\lci-difftest'`. The step fails, `continue-on-error`
  does not apply to a step env error, the job fails and `after` is skipped (`o_h=failure`).
- Actual (lci): `h=[]`, the step and `after` pass, the job is green (false green). A cache key with this hash is
  the same for any content.
- Likely cause: `internal/expr/hashfiles.go:101-139` reads `\\?\...` as a UNC path (`//?/D:/...`), finds it outside
  the workspace and skips it. @actions/glob reads the root segment `\\?\D:\` as a glob (`?`) and fails; for
  upload-artifact the same path gives `Invalid pattern '\\?\D:\...'. Root segment must not contain globs.` (lci
  matches that one).
- Severity: low.
- Duplicates: none. #280 (closed) covers disguised `.`/`..` segments only; #729 drive-relative.

## 3. hashFiles: an exclusion `!<workspace>\...` with the workspace in another letter case (upper case, lower-case drive) is ignored in lci; GitHub applies it

- OS: windows. lci 0.0.0-dev+138b83f2 (same on 5b2d0a9).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49452504536 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/49451547321 (qp-hash2 `hupexcl`).
- Minimal fixture: `qp-min-hashexcl`

```yaml
jobs:
  hashexcl:
    runs-on: windows-latest
    defaults: { run: { shell: pwsh } }
    steps:
      - uses: actions/checkout@v4
      - id: f
        run: |
          $ws = $env:GITHUB_WORKSPACE
          "up=$($ws.ToUpper())" >> $env:GITHUB_OUTPUT
          "lc=$($ws.Substring(0,1).ToLower() + $ws.Substring(1))" >> $env:GITHUB_OUTPUT
      - env:
          ONLY_A: ${{ hashFiles('t/a.txt') }}
          ALL: ${{ hashFiles('t/**/*.txt') }}
          EXCL_SAME: ${{ hashFiles('t/**/*.txt', format('!{0}\t\deep\**', github.workspace)) }}
          EXCL_UPPER: ${{ hashFiles('t/**/*.txt', format('!{0}\t\deep\**', steps.f.outputs.up)) }}
          EXCL_LOWDRIVE: ${{ hashFiles('t/**/*.txt', format('!{0}\t\deep\**', steps.f.outputs.lc)) }}
        run: |
          function K($v) { if ($v -eq $env:ONLY_A) { 'only_a' } elseif ($v -eq $env:ALL) { 'all' } elseif ($v -eq '') { 'empty' } else { 'other' } }
          Write-Output "DIFF::excl_same=$(K $env:EXCL_SAME)"
          Write-Output "DIFF::excl_upper=$(K $env:EXCL_UPPER)"
          Write-Output "DIFF::excl_lowdrive=$(K $env:EXCL_LOWDRIVE)"
```

- Files: `t/a.txt`, `t/deep/b.txt`. Repro: `lci run --json --parallel 1` on Windows.
- Expected (GitHub): `excl_same=only_a`, `excl_upper=only_a`, `excl_lowdrive=only_a` (the exclusion matches without
  case on Windows, so `t/deep/b.txt` is left out).
- Actual (lci): `excl_same=only_a`, `excl_upper=all`, `excl_lowdrive=all`: the exclusion is dropped and the hash
  includes `t/deep/b.txt` (another cache key than on GitHub).
- Likely cause: `internal/expr/hashfiles.go:128-139`: the case-sensitive workspace prefix check (Sathvikar01/lci#809,
  right for include patterns: GitHub's runner drops found files whose path does not start with GITHUB_WORKSPACE) is
  also applied to `!` patterns, which `continue` out. On GitHub an exclusion is a minimatch pattern (nocase on
  Windows) and the prefix check runs only on the found files.
- Severity: low (needs a hand-written absolute exclusion in another case).
- Duplicates: none. Sathvikar01/lci#809 (closed) is the include side; this is its exclusion side, also on 5b2d0a9.

## 4. (low, Windows) upload-artifact: `path:` lines whose common ancestor is only the drive (`t/a.txt` + `<WORKSPACE IN UPPER CASE>\t\deep\b.txt`) upload from the drive root in lci; GitHub resolves `D:` to the current directory and fails

- OS: windows. lci 0.0.0-dev+138b83f2 (same on 5b2d0a9).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49452513042 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/49451536016 (qp-ca `art.yml`, `u_upmix`).
- Minimal fixture: `qp-min-artdrive`

```yaml
jobs:
  up:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - id: f
        shell: pwsh
        run: |
          "up=$($env:GITHUB_WORKSPACE.ToUpper())" >> $env:GITHUB_OUTPUT
      - id: mixed
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with:
          name: qp-artdrive
          path: |
            t/a.txt
            ${{ steps.f.outputs.up }}\t\deep\b.txt
      - if: always()
        shell: pwsh
        run: Write-Output "DIFF::o_mixed=${{ steps.mixed.outcome }} id_set=$('${{ steps.mixed.outputs.artifact-id }}' -ne '')"
```

- Repro: `lci run --json --parallel 1` on Windows.
- Expected (GitHub): `The least common ancestor is D:. This will be the root directory of the artifact`, then
  `##[error]The rootDirectory: D:\a\lci-difftest\lci-difftest is not a parent directory of the file:
  D:\A\LCI-DIFFTEST\LCI-DIFFTEST\t\deep\b.txt`; no artifact (`o_mixed=failure id_set=False`). Node resolves the
  bare drive `D:` to the drive's current directory, the workspace.
- Actual (lci): `o_mixed=success id_set=True`; the artifact root is `C:\` and the entries are the full paths
  (`USERS/<user>/APPDATA/LOCAL/TEMP/.../t/deep/b.txt` and `Users/<user>/.../t/a.txt`), false green. The same holds
  for any two lines on one drive that share no directory (for example two top-level directories).
- Likely cause: `internal/shims/artifact_shims.go:1082-1083` `commonDir` turns a bare drive into its root (`C:` +
  `/`); upload-artifact's `getMultiPathLCA` returns `D:` and `path.resolve('D:')` is the current directory.
- Severity: low.
- Duplicates: #808 (open) is the same Node drive-relative rule for a `path:` line written as `D:q/*.txt`; #459
  (closed) made the LCA case-sensitive, which leads to this root. Not described there.

## 5. (low, Linux) Shell lookup: a GITHUB_PATH entry with `..` after a missing directory (`$GITHUB_WORKSPACE/nope/../gph`) is cleaned as text and finds the custom shell; GitHub does not find it

- OS: linux. lci 0.0.0-dev+138b83f2 (same on 5b2d0a9 Linux build).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49451566737 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/49451050508 (qp-wdu `gpH`).
- Minimal fixture: `qp-min-gpblank` (job `linux`)

```yaml
jobs:
  linux:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: |
          mkdir -p gph
          printf '#!/bin/sh\necho DIFF::dotdot=ran\n' > gph/qpshh
          chmod +x gph/qpshh
          echo "$GITHUB_WORKSPACE/nope/../gph" >> "$GITHUB_PATH"
      - id: h
        continue-on-error: true
        shell: qpshh {0}
        run: echo
      - if: always()
        run: |
          echo "DIFF::o_h=${{ steps.h.outcome }}"
          echo "DIFF::lookup=$(command -v qpshh >/dev/null && echo found || echo none)"
```

- Repro: `lci run --json --parallel 1` in WSL (native file system).
- Expected (GitHub): step `h` fails (the runner's WhichUtil does not find `qpshh`: the kernel cannot walk the missing
  `nope`), `o_h=failure`; bash's own lookup also gives `lookup=none`.
- Actual (lci): `DIFF::dotdot=ran`, `o_h=success` (false green); `lookup=none` (the step's bash agrees with GitHub).
- Likely cause: `internal/executor/local.go:795` `findInPath` joins with `filepath.Join(dir, name)`, which cleans
  `nope/..` as text. The working-directory fix for #329 keeps the value uncleaned on Unix; the PATH lookup does not.
- Severity: low. On Windows Win32 cleans `..` as text, so both sides find it there (matches).
- Duplicates: none. #329 (closed) is working-directory; #330 relative entries.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| qp-wdu | diffs: `\\?\` working-directory (finding 1), 8.3 (environment), trailing-blank GITHUB_PATH (comment #568) | diff: GITHUB_PATH `..` (finding 5) | 49451050508 |
| qp-hash | diffs: `\\?\` (finding 2); later cases skipped on GitHub (job failed) | MATCH | 49451057294 |
| qp-hash2 | diffs: `\\?\` (finding 2), upper-case exclusion (finding 3), 8.3 (environment) | MATCH | 49451547321 |
| qp-ca (cache.yml, art.yml, planted.yml) | diffs: bare-drive artifact root (finding 4), 8.3 (environment) | MATCH | 49451536016, 49451536061, 49451536005 |
| qp-min-wdext | finding 1 | (no Linux job) | 49451555713 |
| qp-min-hashext | finding 2 | (no Linux job) | 49451574688 |
| qp-min-hashexcl | finding 3 | (no Linux job) | 49452504536 |
| qp-min-artdrive | finding 4 | (no Linux job) | 49452513042 |
| qp-min-gpblank | comment #568 | finding 5 | 49451566737 |
| qp-setup | MATCH | MATCH | 49453165482 |

The first qp-ca publish (runs 49451068165, 49451066471, 49451064913) had `runner.os` in `env:` at workflow and job level:
GitHub and lci both refuse such files (match).

## Comment candidates

- **#568** (checked on main 138b83f2): a GITHUB_PATH entry with a trailing blank (`D:\...\gpj ` written to
  `GITHUB_PATH`, the directory `gpj` holds `qpshj.cmd`) is used by lci's shell lookup on Windows: `shell: qpshj {0}`
  runs. GitHub does not find it and fails the step (`o_j=failure`), run
  https://github.com/sankalphs/lci-difftest/actions/runs/49451566737 (fixture `qp-min-gpblank`, job `win`; also
  qp-wdu `gpJ`, run 49451050508). Cause: `internal/executor/local.go:789-791` `findInPath` trims trailing spaces on
  Windows ("Win32 drops the trailing spaces of a name"), but the runner's WhichUtil does not find the program. On
  Linux lci matches (a trailing blank entry finds nothing on both). Same on 5b2d0a9.

## Notes

- 8.3 short names: GitHub's `D:` has no 8.3 names (`for %I in (longdirectoryname1) do @echo %~snxI` gives the long
  name), the host's `%TEMP%` has them. So `working-directory: LONGDI~1`, `uses: ./LONGDI~1/act`, a 8.3 GITHUB_PATH
  entry, 8.3 cache/upload paths cannot be compared (they fail or are skipped on GitHub, pass in lci). Environment.
  lci data only: `hashFiles('LONGDI~1/c.txt')` is `''` in lci (it walks real names); not verifiable on GitHub.
- `\\localhost\<drive>$\...` UNC: works on both hosts (`uncok=True`). working-directory, hashFiles (`''` on both,
  outside the workspace prefix), upload-artifact and setup-node with the UNC form match.
- Finding 4 could be filed as a comment on #808 (same Node rule: a bare/relative drive is its current directory) if a
  new issue seems too small.
- GitHub evaluates a step's `env:` also when its `if:` skips it, and a failed `env:` expression fails the job even
  with `continue-on-error: true`: lci matches both (qp-hash).
- The user name in the qp-ca `dl_u_upmix` marker (lci side, out files) and in the `out_qp_*.log` files is
  redacted to `<user>`. The harness `work` field in each `out/qp-*/*.json` still holds the clone path, as for all
  other children.
- Old builds: Windows 5b2d0a9 run with the harness `win` command (out_qp_4.log); Linux 5b2d0a9 run by hand in WSL.
- Cleanup: deleted 6 GitHub caches (qp-* keys and setup-node caches on fx/qp-setup) and 9 artifacts of the qp runs,
  the Windows and WSL harness clones `fx_qp-*`, `%TEMP%\qp-scratch` (5b2d0a9 builds) and `~/qp-scratch` in WSL.
  No `--isolate` runs (no lci-slots). Kept: 10 branches `fx/qp-*` (repro), fixtures `fixtures/qp-*`, logs
  `out_qp_1..5.log`, harness output `out/qp-*`. lci's local actions/cache store keeps the small qp-ca entries (no
  bare `lci cache clean` was run).

## Checked and matching

qp-wdu (both OSes unless noted):
- working-directory: UNC `\\localhost\D$\...\t` (pwsh), `t\\deep`, `\\?\` + lower-case drive (`\\?\d:\...\t`);
  Linux `<ws>//t/./deep//`, `./t/nope/../deep` (fails on both).
- `uses:` local action forms (Windows): `./longdirectoryname1\act`, `./longdirectoryname1/act\` (action path leaf
  `''` on both: GITHUB_ACTION_PATH keeps the trailing `\`), `./longdirectoryname1/act.` (leaf `act.` on both),
  `./longdirectoryname1\.\act`, `./longdirectoryname1\\act`, `./longdirectoryname1/nope/../act` (both OSes).
- Composite inner `working-directory` from an input: `t`, `t\\deep` / `t//deep`, `t/nope/../deep`; a composite
  inner `working-directory: inner` is the workspace (fails on both), `${{ github.action_path }}/inner` works on both.
- `shell:` as a full path (Windows): `C:/PROGRA~1/Git/bin/bash.exe ... {0}` and `c:\PROGRA~1\Git\bin\bash.exe {0}`
  (run, script without `.sh` on both), `C:/Program Files/Git/bin/bash.exe {0}` (fails on both),
  `"C:/Program Files/Git/bin/bash.exe" {0}`, `C:\PROGRA~1\Git\nope\..\bin\bash.exe {0}`,
  `C:\\PROGRA~1\\Git\\bin\\bash.exe {0}`; Linux `/usr/nope/../bin/bash {0}` (fails on both), `//usr//bin/./bash {0}`.
- GITHUB_PATH forms in the custom-shell lookup (Windows): `D:/.../gpa` (forward slashes), `...\gpb\`, `...\gp;c`
  (split: not found on both), `\\?\...\gpd`, `...\\gpf`, `...\gpg\.`, `...\nope\..\gph`, lower-case drive,
  `.../gpk/`; Linux `<ws>//gpa`, `<ws>/gpb/`, `<ws>/gp:c` (split), `<ws>/./gpf`, `<ws>/gpg/.`, `<ws>/gpk//`,
  trailing blank. The PATH text of these entries (`gp_path`) is the same as written on both.
qp-hash / qp-hash2 (Windows unless noted):
- hashFiles absolute forms: `<ws>\t\a.txt`, `D:/a/.../t/a.txt`, `<ws>\\t\\a.txt`, `t\\a.txt`, `D:/.../t/**/*.txt`
  (same as relative); lower-case drive and upper-case workspace (`''` on both: runner prefix check); UNC
  `\\localhost\D$\...` (`''` on both); a lower-case/upper-case pattern beside a relative one (only the relative file);
  `<ws>\.\t\a.txt`, `<ws>\t\deep\..\a.txt`, `..\<leaf>\t\a.txt` (fail on both). Linux: `t//a.txt`, `<ws>//t/a.txt`,
  `//<ws>/t/a.txt` (same), `./t/./a.txt`, `t/deep/../a.txt`, `../<leaf>/t/a.txt`, `t/nope/../a.txt` (fail on both).
qp-ca:
- actions/cache save + `lookup-only` restore in a later job with other spellings of the saved `qpc/x.txt`:
  `qpc\x.txt`, `./qpc/x.txt`, `QPC/x.txt`, `qpc//x.txt`, `${{ github.workspace }}/qpc/x.txt`, lower-case drive
  absolute (all miss on both; the control hits); saves with `\\?\<ws>\qpc\x.txt` (nothing saved on both) and a
  lower-case drive (hit with the same spelling, miss with `${{ github.workspace }}\...`); Linux `qpc//x.txt` and
  `<ws>//qpc/./x.txt` saves (hit only with the same spelling on both).
- upload-artifact forms: `\\?\<ws>\art\a.txt` and `\\?\<ws>\art` (fail on both: "Root segment must not contain
  globs"), lower-case drive + relative line (fails on both), `D:/.../art/a.txt` + `art\sub\b.txt`, lower-case drive
  directory, `art\\a.txt` + `art\\sub\\b.txt`, `~/qp-nonexistent-xyz/*.txt` (warning, no artifact), UNC line;
  Linux `art//a.txt` + `art/sub//b.txt`, `<ws>//art/a.txt` + relative, `/<ws>/art`. Downloaded file lists match.
qp-setup (setup-node@v4 `node-version: 20.20.2`, `cache: npm`, `cache-dependency-path:` forms; step outcomes):
- pass on both: `sub/package-lock.json`, `sub\package-lock.json`, `${{ github.workspace }}/sub/package-lock.json`,
  `sub//package-lock.json`. Fail on both: lower-case drive and upper-case workspace (absolute file and `*` glob:
  "Some specified paths were not resolved"), `\\?\<ws>\sub\...` ("Root segment must not contain globs"), UNC
  `\\localhost\D$\...`, `./sub/./package-lock.json` and `sub/x/../package-lock.json` ("Relative pathing"),
  `~/qp-nonexistent-xyz/package-lock.json`.
- download-artifact `path:` forms: lower-case drive, `\\?\<runner.temp>\dlx\ext`, forward slashes,
  `<runner.temp>\\dlx\\dbl`; Linux `<temp>//dlx//ldbl`, `<temp>/./dlx/ldot`.

## Ruled out

- 8.3 short-name diffs (`wd83`, `cw83`, `gp_E`, `u83`, `u_83`, `s_83`/`r_83_*`, `h83`, `h83abs`): environment, see Notes.
- qp-hash `hdbl`, `hdblrel`, `hunc` (lci only): GitHub skipped them after the `hext` env error failed the job;
  rerun in qp-hash2 (match).
