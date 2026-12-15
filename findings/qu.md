# QU: letter case (Windows case-insensitive vs Linux case-sensitive) in parts lci handles itself

lci under test: Windows `lci` and WSL `~/.local/bin/lci`, main 138b83f2. Source checked: main e363bbc7 (no change in
the code paths below since 138b83f2). Both findings have the same code on 5b2d0a9 (`shims.Lookup` and
`globFolded` are unchanged there), so neither is "(main only)".

## 1. (Linux) A shimmed action whose sub-path is in another letter case (`actions/cache/Restore@v4`, `actions/cache/SAVE@v4`, `actions/upload-artifact/Merge@v4`) runs the shim; GitHub fails "Can't find 'action.yml'" (false green)

- OS: linux (on Windows GitHub and lci both run the action: match). lci 0.0.0-dev+138b83f2.
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49455753116 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/49455300834 (qu-case1 `shim.yml`: jobs `sh_restore`,
  `sh_save`, `sh_merge`, `sh_comp`).
- Minimal fixture: `qu-min-shimcase`

```yaml
jobs:
  restore_case:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - id: r
        continue-on-error: true
        uses: actions/cache/Restore@v4      # the directory in actions/cache is restore/
        with: { path: qux, key: 'qu-min-none-${{ github.run_id }}-${{ runner.os }}' }
      - if: always()
        shell: bash
        run: echo "DIFF::restore_case=${{ steps.r.outcome }}"
  control:                                  # owner/repo case: runs on both sides
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - id: r
        uses: Actions/Cache/restore@v4
        with: { path: qux, key: 'qu-min-none-${{ github.run_id }}-${{ runner.os }}' }
      - shell: bash
        run: echo "DIFF::control=${{ steps.r.outcome }}"
```

- Repro: `lci run --json --parallel 1` in WSL (native file system). No `.lci.yml` is needed.
- Expected (GitHub, ubuntu-latest): "Set up job" downloads `actions/cache@v4`, then fails:
  `##[error]Can't find 'action.yml', 'action.yaml' or 'Dockerfile' for action 'actions/cache/Restore@v4'.` No step
  runs, the job fails (`continue-on-error` does not help). The same for `actions/cache/SAVE@v4` and
  `actions/upload-artifact/Merge@v4`. Inside a local composite action (`sh_comp`) the composite step fails with the
  same error when it starts, and its later inner step does not run. On windows-latest all of them run (the action
  tarball is extracted on NTFS). The owner/repo part in any case (`Actions/Cache/restore`,
  `Actions/Checkout@v4`, `ACTIONS/UPLOAD-ARTIFACT@v4`) runs on both OSes.
- Actual (lci, Linux): the shim runs: `restore_case=success`, the job is green (false green). Also green:
  `actions/cache/SAVE@v4` (saves), `actions/upload-artifact/Merge@v4` (merges), and the composite (`comp_case=success`,
  the inner step after it runs). No gap is listed.
- Likely cause: `internal/shims/shims.go:213-218` `Lookup` lower-cases the whole `owner/repo/path` before the registry
  lookup. GitHub resolves owner and repository without case, but the path inside the repository is a directory of the
  downloaded action, which is case-sensitive on Linux. Only the `owner/repo` part should be folded; the sub-path
  (`restore`, `save`, `merge`) should be compared exactly on a Linux leg. (For a non-shim remote action lci already
  gives a gap for a sub-path in another case on Linux, see YR.)
- Severity: low (false green on Linux for a typo in letter case; Windows matches).
- Duplicates: none. #681 (open) is a local composite with an inner remote action that GitHub cannot resolve (lci: gap);
  here the action is a shim and lci runs it with no gap, also as a job step. #491 (closed) is the numbering of
  case-variant action names.

## 2. (Windows) actions/cache restores names in the case they have on disk at save time; GitHub restores the case written in `path:` (`path: QPC` for dir `qpc` gives `QPC/x.txt` on GitHub, `qpc/x.txt` in lci)

- OS: windows (Linux: a `path:` in another case matches nothing on both sides). lci 0.0.0-dev+138b83f2.
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49455761035 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/49455300715 (qu-case1 `files.yml` job `fl_cache`, markers
  `c1`, `c3`).
- Minimal fixture: `qu-min-cachecase` (committed file `qpc/x.txt`)

```yaml
jobs:
  cachecase:
    runs-on: windows-latest
    defaults: { run: { shell: bash } }
    steps:
      - uses: actions/checkout@v4
      - uses: actions/cache/save@v4
        with: { path: QPC, key: 'qu-mc1-${{ github.run_id }}' }
      - uses: actions/cache/save@v4
        with: { path: QPC/X.TXT, key: 'qu-mc2-${{ github.run_id }}' }
      - run: rm -rf qpc
      - uses: actions/cache/restore@v4
        with: { path: QPC, key: 'qu-mc1-${{ github.run_id }}' }
      - run: |
          echo "DIFF::dir=$(find . -maxdepth 2 -ipath './qpc*' | LC_ALL=C sort | tr '\n' ',')"
          rm -rf qpc
      - uses: actions/cache/restore@v4
        with: { path: QPC/X.TXT, key: 'qu-mc2-${{ github.run_id }}' }
      - run: echo "DIFF::file=$(find . -maxdepth 2 -ipath './qpc*' | LC_ALL=C sort | tr '\n' ',')"
```

- Repro: `lci run --json --parallel 1` on Windows.
- Expected (GitHub): `dir=./QPC,./QPC/x.txt,` and `file=./QPC,./QPC/X.TXT,`. @actions/glob stats a literal search path
  and returns it as written; tar stores that name and the names on disk of the files below it.
- Actual (lci): `dir=./qpc,./qpc/x.txt,` and `file=./QPC,./QPC/x.txt,`: the last literal segment of a `path:` line
  gets the case on disk, earlier segments keep the written case. upload-artifact keeps the written case in lci, as on
  GitHub (`path: ART/A.TXT` for `art/a.txt` downloads `A.TXT` on both; qu-case1 `dl_f1`), so only the cache shim differs.
- Likely cause: `internal/shims/cache.go:346-385` `globFolded`: a literal path is matched in its directory by a
  case-folded walk "so the result has the case on disk" (line 348). The case-insensitive match is right, but the found
  name should be the name as written for a literal segment, as @actions/glob gives.
- Severity: low (only the letter case of restored names; visible to tools that compare names, such as a later git
  `status` on a case-sensitive checkout or a Linux job that reads a cross-OS cache).
- Duplicates: none. #86 (closed) is key case; #459 (closed) is the upload-artifact root case; qp checked
  `QPC/x.txt` lookups (cache version), not restored names.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| qu-case1 (shim.yml, files.yml, envtemp.yml) | diffs: cache restore name case (finding 2) | diffs: shim sub-path case (finding 1) | 49455300834, 49455300715, 49455300873 |
| qu-case2 (excl.yml, act.yml) | diff: `toJSON(steps.x.outputs)` key order (#65, ruled out) | same | 49455744933, 49455744858 |
| qu-case3 (keys.yml) | MATCH | MATCH | 49477076068 |
| qu-min-shimcase | MATCH | finding 1 | 49455753116 |
| qu-min-cachecase | finding 2 | (no Linux job) | 49455761035 |

## Comment candidates

- none

## Notes

- Cross-OS case collisions (Linux upload/save of `F.txt` + `f.txt`, Windows download/restore) are not testable with
  the harness: one lci host runs one OS, and `--os-policy` is not allowed in `lci_args`.
- Finding 1: `@V4` (ref in another case) of a shim was not tested: without `remote_actions` the shim ref is not
  checked (ADR 0116 design).

## Checked and matching

Covered by earlier waves (not rerun): env names that differ in case at workflow/job/step/GITHUB_ENV level (UC, XH,
D `d-envcase`), `Path`/`PATH` and GITHUB_PATH with step `env: Path` (XH), `runner_temp`/`github_sha` lower-case job
env (UC), runs-on label case (YO), `uses: ./ACT` (UK), `working-directory: WD/Sub` (RF), `needs:`/`needs.<id>` and
`steps.<id>` lookup case (W, QF), input name case (UC `uc-inputcase`, #248), cache key case (#86), artifact name case
(#267, XO), shell name case (#88), expression compares, duplicate mapping keys and step ids (lci folds both, as GitHub).

qu-case1 (match):
- Shim owner/repo case: `Actions/Checkout@v4`, `ACTIONS/UPLOAD-ARTIFACT@v4`, `Actions/Cache/restore@v4` run on both OSes.
- Per-leg TEMP/TMP (main) overridden with another key case on Windows: step `env: temp:`, step `env: Tmp:`,
  GITHUB_ENV `Temp=`, job `env: tmp:`: pwsh, node `os.tmpdir()`, python `gettempdir()`, cmd `%TEMP%`,
  `GetTempPath()`, `${{ env.TEMP }}`/`${{ env.Temp }}` all see the new dir; Git bash sees `TEMP`, no `Temp` name.
- Windows step `env: path:` (lower case) / `PATH:` and GITHUB_ENV `path=` with a GITHUB_PATH entry: entry position
  and count, `cmd /c qupx` finds the entry's program.
- A node action inside a local composite with a case-variant step `env:` (job `QUN`, caller `qun`, inner `Qun`):
  Windows `QUN:inner`, Linux three names; the composite's run step the same (UC "not tested" item).
- `runs-on: ${{ matrix.os }}` with `Windows-Latest` / `UBUNTU-LATEST`, `runner.os == 'windows'`,
  `contains(runner.os, 'WIN')`.
- upload-artifact `path:` in another case than on disk (Windows): `ART/A.TXT`, `ART/*.TXT`, `ART`, `ART/SUB/B.TXT`,
  `ART/**/*.TXT`; download listings match (written case kept for literal segments, disk case below). download-artifact
  over an existing `A.TXT` with entry `a.txt`: name `A.TXT`, new content, on both.
- actions/cache restore over an existing `qpe/X.TXT` with entry `qpe/x.txt`: Windows `x.txt` replaces it on both.
qu-case2 (match):
- hashFiles on Windows/Linux: `!ART/SUB/**`, `!ART/SUB/B.TXT` (relative exclusion in other case), `ART/**`, two
  case-variant literal patterns of one file.
- upload-artifact `art/**` + `!ART/SUB/**`; actions/cache `art` + `!ART/SUB`.
- download-artifact `pattern: qu-pc-*` for artifact `qu-Pc-*` (nothing, success), `name:` in other case (fails),
  `merge-multiple` of `a.txt` and `A.TXT` (Windows one file, Linux two).
- Windows local actions `uses: ./.GitHub/Actions/NodeAct2` (`main: Index.js` for `index.js`) and
  `./.GitHub/Actions/Comp2`: `__dirname`, `github.action_path`, `GITHUB_ACTION_PATH` keep the written case on both.
- GITHUB_STATE `qs`/`QS` and GITHUB_OUTPUT `qo`/`QO`, `ro`/`RO` (node action and run step, both OSes): first spelling,
  last value; post sees `STATE_qs=2`.
- `shell: PWSH` (Windows: no fix-ups, `Write-Error` does not stop) and `shell: Bash` (Linux: fails) match (#88 fixed).
qu-case3 (match):
- Shim `with:` keys in other case: actions/cache save/restore `PATH:`/`Key:`/`Path:`/`KEY:`, upload-artifact
  `NAME:`/`Path:`, download-artifact `Name:`/`PATH:` (both OSes).
- Windows cache restore into an existing directory in other case (`path: QPC`, dir `qpc` kept): `qpc/x.txt` on both.

## Ruled out

- qu-case2 `st_outs`, `ro_outs`: `toJSON(steps.x.outputs)` key order (GitHub set order, lci sorted): #65 / ADR 0117,
  known. The case folding itself matches.
