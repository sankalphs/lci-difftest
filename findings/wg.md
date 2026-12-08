# WG: path forms (windows-latest focus, Linux control)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL). Status: done. 9 fixtures, 6 findings. Helper: `findings/wg_lcdrive.py` (lower-case drive cwd runs).

## 1. actions/cache: a path line inside runner.temp is cleaned before it becomes the cache version (`./`, `//`, `x/../x`, `\` on Windows): lci restores where GitHub misses (false green)

- OS: both (backslash form: windows). Shared mode.
- lci: 5b2d0a9.
- Fixture: `fixtures/wg-shim` jobs `restore` (t2-t5) and `planted-cache`; minimal `fixtures/wg-min-tempform`.
- Minimal workflow (wg-min-tempform):

```yaml
  save:
    steps:
      - shell: bash
        run: mkdir -p "$RUNNER_TEMP/wgc" && echo t > "$RUNNER_TEMP/wgc/f.txt"
      - uses: actions/cache/save@v4
        with: {key: k-${{ github.run_id }}, path: '${{ runner.temp }}/wgc'}
  restore:
    needs: save
    steps:
      - uses: actions/cache/restore@v4
        with: {key: k-${{ github.run_id }}, path: '${{ runner.temp }}/./wgc', fail-on-cache-miss: true}
```

- Steps: `python harness/difftest.py all wg-min-tempform` (or clone fx/wg-min-tempform and `lci run --json --parallel 1`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47989617532): the version of an entry is the
  path text as written, so `${{ runner.temp }}/./wgc`, `${{ runner.temp }}//wgc`, `${{ runner.temp }}/wgc/../wgc` and
  (Windows) `${{ runner.temp }}\wgc` all MISS an entry saved as `${{ runner.temp }}/wgc` (`cache-hit` '', no file).
  With `fail-on-cache-miss: true` the step fails: `##[error]Failed to restore cache entry. Exiting as fail-on-cache-miss
  is set. Input key: wg-tp-ubuntu-latest-47989617532-1` (both OSes).
- Actual (lci, both hosts): all four forms hit (`cache-hit` true, file restored); the planted job passes (ok: true).
- Control: the same text (`${{ runner.temp }}/wgc`, and `${{ runner.temp }}/wgc/*.txt`) hits on both sides. Workspace
  lines (`wgw` vs `./wgw`, `wgw` vs `${{ github.workspace }}/wgw`, Windows `wgw/f.txt` vs `wgw\f.txt`) miss on both:
  lci keeps workspace lines as written, only temp lines are rewritten.
- Likely cause: `scopedVersion` (internal/shims/cache.go:385-405) rewrites a line inside the leg's temp dir to
  `$RUNNER_TEMP/` + `filepath.ToSlash(rel)`, where `rel` comes from `filepath.Rel` (`underTemp`, cache.go:369), which
  cleans `.`/`..`/`//` and converts `\`. ADR 0085 wants legs to share the entry (Sathvikar01/lci#265), but the token
  should keep the rest of the line as written (only replace the temp-dir prefix text).
- Duplicate check: "cache RUNNER_TEMP version", "cache path form", "cache version path", "cache ./ path": no match.
  Sathvikar01/lci#265 (closed) introduced the token. #155 (@actions/glob refuses `.`/`..` segments at SAVE; lci
  accepts them) is the save-side walk. Here only the RESTORE path differs, which @actions/glob never walks, and `//`
  and `\` are not `.`/`..` cases: a fix of #155 alone does not fix this. #266 (trailing `/`, `[`, Linux `\`) is pattern
  handling, not the version.
- Confirmed on the minimal fixture: wg-min-tempform, GitHub https://github.com/sankalphs/lci-difftest/actions/runs/47990034168
  (`dot`='' both OSes, `bs`='' Windows, planted restore fails); lci `true` and the job passes (Windows and WSL).
- Same root cause (not run): a temp path in other letter case on Windows (`filepath.Rel` folds case).
- Severity: low (false green: a cache that misses on GitHub, e.g. a restore path built with another separator, hits locally).

## 2. --isolate: actions/cache with a `${{ github.workspace }}/...` path never hits in a later job (each job's slot is another workspace path)

- OS: both. Only `--isolate` (shared mode hits: wg-shim `w4_abs_same` = true on both hosts).
- lci: 5b2d0a9.
- Fixture: `fixtures/wg-co` jobs `csave`/`crestore`; minimal `fixtures/wg-min-isocache` (difftest.json `--isolate`).
- Minimal workflow:

```yaml
  save:
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: mkdir -p wgw && echo w > wgw/f.txt
      - uses: actions/cache/save@v4
        with: {key: k-${{ github.run_id }}, path: '${{ github.workspace }}/wgw'}
  restore:
    needs: save
    steps:
      - uses: actions/checkout@v4
      - uses: actions/cache/restore@v4
        with: {key: k-${{ github.run_id }}, path: '${{ github.workspace }}/wgw', fail-on-cache-miss: true}
```

- Steps: `python harness/difftest.py all wg-min-isocache` (or `lci run --json --isolate --parallel 1` in a clone).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47989624048): hit (`abs_ws_cache=true-y`):
  every job has the same workspace path, so the version text is the same.
- Actual (lci `--isolate`, both hosts): miss (`abs_ws_cache=-n`); with `fail-on-cache-miss` the job fails (false red).
  The relative form `wgw` hits.
- Likely cause: `scopedVersion` (internal/shims/cache.go:385-405) keeps a workspace line "as written", i.e. with the
  expanded workspace path. ADR 0122 gives each job leg its own slot (`lci-slots/<hash of repo, job, leg, OS>/w/<repo>`),
  so the text differs between jobs (and from a shared-mode run). The temp dir already gets a `$RUNNER_TEMP/` token;
  the workspace prefix needs the same.
- Duplicate check: "isolate cache workspace", "cache github.workspace", "cache absolute path isolate": no match.
  Sathvikar01/lci#736 (closed, `_up_` names for paths outside the workspace) is near but not this.
- Confirmed on the minimal fixture: wg-min-isocache, GitHub https://github.com/sankalphs/lci-difftest/actions/runs/47990039981
  (restore job success, `abs=true-w`); lci `--isolate` (Windows and WSL): `rel` hits, the `abs` restore fails
  (fail-on-cache-miss), job failure (false red).
- Severity: medium (`path: ${{ github.workspace }}/node_modules` / `.cache` is common; `lci push` isolates each leg by default, ADR 0109, so the push gate gets the false red).
- ADR check: ADR 0122 (slots), 0095 and 0085 (cache entries) state no per-slot cache limit; 0085 tokenizes only the temp dir.

## 3. Windows: a version file given as a rooted path without a drive (`/sub/go.mod`, `\sub\go.mod`, `/sub/.python-version`) is read from the workspace; GitHub reads the drive root and fails the step

- OS: windows (on Linux `/sub/...` is absolute and fails on both).
- lci: 5b2d0a9.
- Fixture: `fixtures/wg-shim` job `setup` (g5, g6, p2); minimal `fixtures/wg-min-rootedver`.
- Minimal workflow:

```yaml
  planted:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
        with: {go-version-file: \sub\go.mod, cache: false}   # sub/go.mod exists in the repo
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47989617532): the step fails:
  `##[error]The specified go version file at: /sub/go.mod does not exist` (also `\sub\go.mod`), and setup-python:
  `##[error]The specified python version file at: /sub/.python-version doesn't exist.` (Node resolves `D:\sub\go.mod`.)
- Actual (lci Windows): the steps pass with go 1.23.4 / python 3.12 from `<workspace>\sub\...` (false green).
- Likely cause: internal/shims/setup.go:400-403 `if !filepath.IsAbs(p) { p = filepath.Join(workspace, ...) }`:
  on Windows `/sub/go.mod` is not IsAbs (no drive), so it is joined to the workspace. A rooted path should take the
  workspace's volume (as `checkoutDir` does, internal/shims/fresh.go:517-520, Sathvikar01/lci#251). setup-node joins the input to
  GITHUB_WORKSPACE itself, so it must keep the workspace join (checked in wg-min-rootedver).
- Duplicate check: "version file rooted", "go-version-file absolute", "version file drive": no match. Same class as
  #90 (rooted working-directory) and Sathvikar01/lci#798 (rooted cache path, closed), not the same input.
- Confirmed on the minimal fixture: wg-min-rootedver, GitHub https://github.com/sankalphs/lci-difftest/actions/runs/47990045423
  (Windows `go`/`py` failure, job `planted` failure); lci Windows: success, `planted` green. Linux matches for go/python.
- Probably also java-version-file (setup-java reads the raw path) and setup-dotnet global-json-file
  (`path.resolve(process.cwd(), ...)`); not run (JVM/SDK limits on this host).
- Severity: low.

## 4. (low) Windows --isolate: actions/checkout `path:` with the workspace in other letter case (`d:\...`, upper case) passes; GitHub fails ("Repository path ... is not under ...")

- OS: windows. `--isolate` (shared mode: `checkout path:` is a gap, ADR 0040).
- lci: 5b2d0a9.
- Fixture: `fixtures/wg-co` steps c9, c10; minimal `fixtures/wg-min-copathcase`.
- Minimal workflow:

```yaml
      - shell: pwsh
        run: |
          $ws = $env:GITHUB_WORKSPACE
          "WSLD=$($ws.Substring(0,1).ToLower() + $ws.Substring(1))" >> $env:GITHUB_ENV
      - uses: actions/checkout@v4
        with: {path: '${{ env.WSLD }}\lib'}
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47989624048): the step fails:
  `##[error]Repository path 'd:\a\lci-difftest\lci-difftest\co9' is not under 'D:\a\lci-difftest\lci-difftest'`
  (and for the upper-case form `'D:\A\LCI-DIFFTEST\LCI-DIFFTEST\co10'`). actions/checkout compares
  `(repositoryPath + sep).startsWith(workspace + sep)` with case.
- Actual (lci Windows --isolate): both pass and check out into `co9` / `co10`.
- Likely cause: `checkoutDir` (internal/shims/fresh.go:509-529) uses `filepath.Rel`, which ignores case on Windows.
- Duplicate check: "checkout path case", "repository path not under": no match (Sathvikar01/lci#547 is other keys).
- Confirmed on the minimal fixture: wg-min-copathcase, GitHub https://github.com/sankalphs/lci-difftest/actions/runs/47990050265
  (`low=failure-n`); lci Windows `--isolate`: `low=success-y`.
- Severity: low (a path that GitHub refuses runs green).

## 5. setup-node `node-version-file` is read as a plain path; setup-node always joins it to GITHUB_WORKSPACE (absolute path fails on GitHub, `/x` on Linux is `<workspace>/x`)

- OS: both (the rooted `/sub/.nvmrc` difference: linux; on Windows both sides read the workspace file).
- lci: 5b2d0a9.
- Fixture: `fixtures/wg-min-nodeverfile`.
- Minimal workflow:

```yaml
  planted:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: {node-version-file: '${{ github.workspace }}/sub/.nvmrc'}   # sub/.nvmrc = 20.18.0
      - run: node --version
```

- Steps: `python harness/difftest.py all wg-min-nodeverfile`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47990295370):
  - `${{ github.workspace }}/sub/.nvmrc` fails on both OSes:
    `##[error]The specified node version file at: /home/runner/work/lci-difftest/lci-difftest/home/runner/work/lci-difftest/lci-difftest/sub/.nvmrc does not exist`
    (Windows: `D:\a\lci-difftest\lci-difftest\D:\a\lci-difftest\lci-difftest\sub\.nvmrc does not exist`).
  - Linux `node-version-file: /sub/.nvmrc` passes (`Resolved /sub/.nvmrc as 20.18.0`): it reads `<workspace>/sub/.nvmrc`.
- Actual (lci): the absolute form passes on both hosts (node 20.18.0; job `planted` green = false green); Linux `/sub/.nvmrc`
  fails (it reads `/sub/.nvmrc` of the host; false red). `sub/.nvmrc` and `./sub/.nvmrc` match.
- Cause: setup-node v4 `resolveVersionInput` (src/main.ts) does `path.join(process.env.GITHUB_WORKSPACE, versionFileInput)`
  with no absolute check. lci's shared version-file reader (internal/shims/setup.go:400-403) keeps an absolute path and
  joins only relative ones, for every setup-* tool. setup-go/setup-python/setup-java read the raw path (cwd = workspace),
  setup-dotnet `path.resolve(cwd, file)`, so only the node entry needs the always-join rule.
- Duplicate check: "node-version-file absolute", "node-version-file workspace", "setup-node version file path": no match
  (#368 is file content; Sathvikar01/lci#259 is cache-dependency-path).
- Severity: low (false green for an absolute path; false red for a Linux rooted path).

## 6. (low) Windows: lci run from a cwd with a lower-case drive letter (`c:\...`, e.g. after `cd /d c:\...` in cmd) gives `GITHUB_WORKSPACE`, `github.workspace` and `RUNNER_WORKSPACE` a lower-case drive; GitHub's are always upper case, and pwsh's `$PWD` shows `C:`

- OS: windows. Shared mode (not tried with --isolate: the slot path has its own drive text).
- lci: 5b2d0a9.
- Fixture: `fixtures/wg-min-lcdrive` (and wg-bash, 13 form markers change from `W.bs` to `w.bs`).
- Minimal workflow (planted step):

```yaml
      - shell: pwsh
        run: |
          New-Item -ItemType Directory -Force out | Out-Null
          Set-Location out
          $rel = $PWD.Path.Replace("$env:GITHUB_WORKSPACE\", '')
          if ($rel -ne 'out') { exit 4 }
```

- Steps (cmd): `git clone -b fx/wg-min-lcdrive https://github.com/sankalphs/lci-difftest %TEMP%\wg-lc\m`, then
  `cd /d c:\Users\<you>\AppData\Local\Temp\wg-lc\m` (lower-case `c:`; cmd keeps it) and
  `lci run --json --no-cache --parallel 1`: ok false, failure `d.yml/win` step 4, tail
  `DIFF::rel=C:\Users\...\wg-lc\wg-min-lcdrive\out` (checked from a real cmd prompt).
  Marker runs: `python findings/wg_lcdrive.py wg-min-lcdrive lowdrive <out.json> --parallel 1` (findings/out_wg_5.log;
  wg-bash: findings/out_wg_6.log). The plain harness run from `C:\...` MATCHes.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47990493929): upper-case drive in all three,
  `$PWD.Path -ceq $env:GITHUB_WORKSPACE` True, `pathlib.Path(ws).resolve() == ws` True, planted step passes (`rel=out`).
- Actual (lci Windows from `c:\...`): `ws_drive_upper`, `ctx_drive_upper`, `rws_drive_upper`, `pwd_startswith_ws`,
  `pwd_ceq_ws`, `py_resolve_eq` all False; `rel=C:\Users\sanka\AppData\Local\Temp\wg-lc\wg-min-lcdrive\out`; the
  planted step fails (exit 4). RUNNER_TEMP keeps `C:` (it comes from TEMP). From `C:\...` everything matches.
- Likely cause: the root comes from the cwd text (`config.FindRoot`, internal/config/config.go:684, `filepath.Clean` only).
  Upper-casing the drive letter of the root (Windows) would give the form the runner always has.
- Duplicate check: "drive letter", "lower-case drive", "GITHUB_WORKSPACE case": no match. YQ checked a mixed-case
  folder name (kept, no marker diff); this is the drive letter, which pwsh and Python `resolve()` normalize.
- Severity: low (scripts that cut the workspace prefix with case; needs a cwd typed with a lower-case drive).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| wg-shim | 14 diffs: finding 1 (t2-t5, planted-cache), finding 3 (g5, g6, p2); GOROOT (design); python patch version (env); w1 shared workspace | 9 diffs: finding 1; GOROOT (design); w1 shared workspace | https://github.com/sankalphs/lci-difftest/actions/runs/47989617532 |
| wg-co (`--isolate`) | 3 diffs: finding 4 (c9, c10), finding 2 | 1 diff: finding 2 | https://github.com/sankalphs/lci-difftest/actions/runs/47989624048 |
| wg-bash | 7 diffs: `$0` form (#91), host TEMP/HOME (env), fail-fast cancel | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47989629654 |
| wg-min-tempform | 4 diffs (finding 1) | 3 diffs (finding 1) | https://github.com/sankalphs/lci-difftest/actions/runs/47990034168 |
| wg-min-isocache (`--isolate`) | 3 diffs (finding 2) | 3 diffs (finding 2) | https://github.com/sankalphs/lci-difftest/actions/runs/47990039981 |
| wg-min-rootedver | 4 diffs (finding 3) | 1 diff (finding 5, node `/sub/.nvmrc`) | https://github.com/sankalphs/lci-difftest/actions/runs/47990045423 |
| wg-min-copathcase (`--isolate`) | 1 diff (finding 4) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47990050265 |
| wg-min-nodeverfile | 1 diff (finding 5) | 4 diffs (finding 5) | https://github.com/sankalphs/lci-difftest/actions/runs/47990295370 |
| wg-min-lcdrive | MATCH (harness, `C:` cwd); finding 6 from a `c:` cwd (wg_lcdrive.py) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47990493929 |

## Comment candidates

None.

## Notes

- Not a finding: setup-go exports `GOROOT` in lci (ADR 0073); GitHub's setup-go@v5 leaves it unset (`form_goroot`
  empty, `goroot_eq` n). Documented design.
- Tool cache: the wg-shim Linux leg added go 1.23.4 to the WSL lci tool cache (`~/.cache/lci/toolcache/go/1.23.4`).
- Cleanup done: Windows and WSL harness clones `fx_wg-*`, the 6 Windows `lci-slots` dirs of the `--isolate` fixtures
  (no WSL slots were left), `%TEMP%\wg-lc`, and all 33 GitHub Actions caches with `wg-` keys. Kept: branches
  `fx/wg-shim`, `fx/wg-co`, `fx/wg-bash`, `fx/wg-min-{tempform,isocache,rootedver,copathcase,nodeverfile,lcdrive}`
  (repro), helper `findings/wg_lcdrive.py`, logs `findings/out_wg_1..6.log`.

## Checked and matching

wg-shim / wg-bash / wg-co, both OSes unless noted:
- Forms (separator, drive case, no trailing separator, no 8.3 name) of `GITHUB_WORKSPACE`, `RUNNER_TEMP`,
  `RUNNER_TOOL_CACHE`, `RUNNER_WORKSPACE`, `GITHUB_OUTPUT/ENV/PATH/STATE/STEP_SUMMARY/EVENT_PATH`, `USERPROFILE`, and the
  contexts `github.workspace`, `runner.temp`, `runner.tool_cache`, `github.event_path`, `github.env`, `github.path`, as
  seen by bash, pwsh (`$env:`, `$PWD`, `[Environment]::CurrentDirectory`, `$PSScriptRoot`), cmd (`%CD%`, `%~f0`) and
  python (`os.getcwd()`, `__file__`).
- Git Bash: `$PWD`/`$HOME` msys form, `pwd -W`, `cygpath -w/-u`, msys argv conversion to a native exe (`/tmp/x`,
  `/c/Windows`, `/usr/bin`, `//server/share`, `--x=/c/y`), env conversion for HOME/TMP/TEMP seen by python.
- `working-directory: sub/` (python, cmd, bash) and `${{ github.workspace }}/sub` (pwsh): no trailing separator in the cwd.
- cmd joins: `if exist ${{ github.workspace }}/sub/a.txt` true; `type <ws>/sub/a.txt` fails with or without quotes,
  `type <ws>\sub\a.txt` works (cmd behavior, same on both).
- GITHUB_PATH entries in three forms (native `D:\...`, msys `$PWD/...`, `pwd -W` `D:/...`): bash finds all three; pwsh
  finds native and `D:/` forms; cmd finds only the native form (`cmd finds` step fails on both); bash sees all as msys.
- upload-artifact/download-artifact: `${{ runner.temp }}/wga` dir, Windows `${{ runner.temp }}\wga\**\*.txt`, two files in
  temp (common root), `${{ github.workspace }}/out/*.txt`: same artifact layout.
- setup-go `go-version-file`: `sub/go.mod`, `${{ github.workspace }}/sub/go.mod`, `./sub/go.mod`, Windows `sub\go.mod`.
  setup-python `python-path` output: `W.bs`, exists, leaf `python.exe`, runs; split on `\` gives `python.exe`.
- `--isolate` checkout `path:` forms: `co1`, `./co2/`, `${{ github.workspace }}/co3`, Windows `co4\deep`, `a b`,
  `~/wg-co7` (no tilde expansion: `./~/wg-co7`), `co8/../co8b`, `../wg-co-out` (fails on both, same text),
  Windows `${{ github.workspace }}\` (workspace itself; the clean leaves no dirs on both).

Not tested here: hashFiles forms (covered by XS); `github.action_path` forms (#63); `~` in upload/cache/download (home
rule; #327); an 8.3 short-name `RUNNER_TEMP`/workspace (YQ checked a short-name cwd); the Windows python lookup of
GITHUB_PATH entries (step skipped after the cmd step failed, on both sides); finding 6 with `--isolate`; setup-java
`java-version-file` and setup-dotnet `global-json-file` rooted forms (see finding 3).

## Ruled out

- wg-shim `w1_dot` (lci restores a file although `cache-hit` is ''): shared workspace (ADR 0040): job `save` made `wgw` in
  the same tree. `cache-hit` matches.
- wg-shim `p1_rel` 3.12.10 vs 3.12.11: preinstalled/cached patch version (environment).
- wg-bash `bform_script` (GitHub `$0` = `D:\a\_temp\<id>.sh`, lci `C:/.../<id>.sh`): already in #91 (comment "$0
  slashes"); no new comment. Run https://github.com/sankalphs/lci-difftest/actions/runs/47989629654.
- wg-bash `form_nTMP/nTEMP/a_tmp` `.tilde`: GitHub's TEMP is `C:\Users\RUNNER~1\...` (8.3 name of the runner account);
  host TEMP. `form_cHOME/pHOME`: GitHub sets no HOME on Windows; lci passes the host HOME (ADR 0032/0087).
- `planted-cache (windows)` / `planted-split (windows)` cancelled on GitHub: fail-fast after the Linux leg failed.
