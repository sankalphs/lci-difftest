# Findings, prefix yc (dependency cache: actions/cache v4, cache/restore, cache/save, setup-* cache inputs; job summaries)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL).

Covered earlier (not tested again, see l.md, zh.md, xo.md, o.md): restore-keys order and newest prefix, lookup-only, fail-on-cache-miss,
comma keys, save of an existing key or a missing path, `~`, `!` exclusions, save-always, post save after a prefix hit, no post save
when the job fails, `.`/`..` segments, trailing `/`, `[`, Linux backslash, key case (#86), enableCrossOsArchive (#87), summary 1 MiB limit.

## 1. (contract gap, ADR 0010) Shimmed actions ignore the ref: deprecated `actions/cache@v1/@v2/@v3.3.2/@v4.0.0`, `actions/upload-artifact@v3` and an unresolvable ref (`actions/cache@yc-no-such-ref`) run green; GitHub fails the job in "Set up job"

- OS: both. Severity: high (false green, `lci push` posts green for a job that always fails on GitHub).
- Fixture: `yc-cache-oldref` (minimal: `yc-min-oldref`, run https://github.com/sankalphs/lci-difftest/actions/runs/47801798764: `actions/cache@v2`, `actions/upload-artifact@v3`, `actions/setup-node@yc-no-such-ref` all fail on GitHub, all green in lci on Windows and WSL).
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/47800840507), every job fails before its first step:
  - `v1`/`v2`/`v332`/`v400`: `##[error]This request has been automatically failed because it uses a deprecated version of `actions/cache: v2`` (also `v1`, `v3.3.2`, `v4.0.0`). Job: https://github.com/sankalphs/lci-difftest/actions/runs/47800840507/job/146566206630
  - `artv3`: `##[error]This request has been automatically failed because it uses a deprecated version of `actions/upload-artifact: v3`` (job 146566206765).
  - `badref`: `##[error]Unable to resolve action `actions/cache@yc-no-such-ref`, unable to find version `yc-no-such-ref`` (job 146566206200).
  - Control: `@v4`, `@v5`, `@v6` pass.
- lci (Windows and WSL): all jobs `success`, exit 0; the shim runs (`v332` and `v400` save and restore, `cache-hit=true`); `gaps: []` and `skipped_actions: []` in the results of `yc-cache-oldref` and `yc-min-oldref`, no warning. So `lci push` is not blocked.
- Minimal workflow:
  ```yaml
  on: push
  jobs:
    v2:
      runs-on: ubuntu-latest
      steps:
        - run: mkdir -p o && echo o > o/f.txt
        - uses: actions/cache@v2
          with: {key: k-${{ github.run_id }}, path: o}
  ```
- Reproduce: `git clone -b fx/yc-cache-oldref https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Expected: the job fails (deprecated ref or unknown ref), or at least lci reports a gap. Actual: green.
- Design: ADR 0010 says built-in shims are "matched by `owner/repo` with any ref". GitHub now refuses some refs before the job starts, so the rule gives false greens. Suggestion: fail (or make a gap) for refs that GitHub blocks (`actions/cache` v1, v2, < v3.4, v4.0-v4.1; artifact actions v1-v3) and for a ref that does not exist.
- Likely cause: `internal/shims/shims.go:158` `Lookup` cuts the ref off and matches only `owner/repo[/path]`; no ref check before the shim runs. GitHub blocks `actions/cache` < v3.4 / v4.0.x-4.1.x (cache service v1 shutdown, changelog 2024-12-05) and artifact actions v1-v3 (changelog 2024-04-16).
- Duplicates: #150 is the same "Set up job" failure for remote actions under `if: false` (remote path, `internal/planner/steps.go`); shims are not covered there. Searches "deprecated version", "upload-artifact@v3", "shim ref" on sankalphs/lci and Sathvikar01/lci: no match. #99 covers only missing deprecation annotations.

## 2. actions/cache: a main step that fails (`fail-on-cache-miss`) under `continue-on-error` registers no post step; GitHub's post step still saves the cache

- OS: both. Severity: medium (a later job or run misses a cache that GitHub has; `fail-on-cache-miss` there turns red in lci only).
- Fixture: `yc-cache-post` case `c1` (minimal: `yc-min-post-coe`, run https://github.com/sankalphs/lci-difftest/actions/runs/47801806269: GitHub `hit=true|one`, lci `|none` on Windows and WSL).
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/47800822067, job https://github.com/sankalphs/lci-difftest/actions/runs/47800822067/job/146566145342): main step `##[error]Failed to restore cache entry. Exiting as fail-on-cache-miss is set.`; the job passes; the post step logs `Cache saved with key: yc-…-c1`. `gh cache list --ref refs/heads/fx/yc-cache-post` lists `…-c1`. The `check` job restores it: `DIFF::r1=true|one`.
- lci: `DIFF::r1=|none` (no entry) on Windows and WSL.
- Minimal workflow:
  ```yaml
  on: push
  jobs:
    save:
      runs-on: ubuntu-latest
      steps:
        - run: mkdir -p p1 && echo one > p1/f.txt
        - uses: actions/cache@v4
          continue-on-error: true
          with: {key: 'k-${{ github.run_id }}', path: p1, fail-on-cache-miss: true}
    check:
      needs: save
      runs-on: ubuntu-latest
      steps:
        - id: r
          uses: actions/cache/restore@v4
          with: {key: 'k-${{ github.run_id }}', path: p1}
        - run: echo "hit=${{ steps.r.outputs.cache-hit }}"   # GitHub: true; lci: empty
  ```
- Reproduce: `git clone -b fx/yc-min-post-coe https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`; compare the `DIFF::` lines with the GitHub run. Or `python harness/difftest.py all yc-min-post-coe` in lci-difftest.
- Likely cause: `internal/shims/cache.go:709-711` returns the error before `res.Post` is set at `cache.go:722-726`. In actions/cache, `restoreImpl` saves the `CACHE_KEY` state before the lookup, so the post step (post-if `success()`, the job passed) saves.
- Duplicates: none found ("post step save", "fail-on-cache-miss" on both repos). Related only: #156 (cache-primary-key empty on failure).

## 3. actions/cache post step saves the `path:` of the main step; GitHub evaluates `with:` again for the post step

- OS: both. Severity: low-medium.
- Fixture: `yc-cache-post` case `c2` (minimal: `yc-min-post-path`, run https://github.com/sankalphs/lci-difftest/actions/runs/47801815066: GitHub `a=|none`, `b=true|B`; lci `a=true|A`, `b=|none`, both OSes): `path: ${{ env.P2 }}` with job env `P2: p2a`; a later step writes `P2=p2b` to `GITHUB_ENV`.
- GitHub (run 47800822067): the post step saves the `p2b` path list; `check` restores key `-c2` with `path: p2b` (`DIFF::r2b=true|b`), and misses with `path: p2a` (`DIFF::r2a=|none`).
- lci: saves `p2a`: `r2a=true|a`, `r2b=|none` (Windows and WSL).
- Minimal workflow:
  ```yaml
  on: push
  jobs:
    save:
      runs-on: ubuntu-latest
      env: {P: a}
      steps:
        - run: mkdir -p a b && echo A > a/f.txt && echo B > b/f.txt
        - uses: actions/cache@v4
          with: {key: 'k-${{ github.run_id }}', path: '${{ env.P }}'}
        - run: echo "P=b" >> "$GITHUB_ENV"
    check:
      needs: save
      runs-on: ubuntu-latest
      steps:
        - id: rb
          uses: actions/cache/restore@v4
          with: {key: 'k-${{ github.run_id }}', path: b}
        - run: echo "b=${{ steps.rb.outputs.cache-hit }}"   # GitHub: true; lci: empty
  ```
- Reproduce: `git clone -b fx/yc-min-post-path https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`; compare the `DIFF::` lines with the GitHub run. Or `python harness/difftest.py all yc-min-post-path` in lci-difftest.
- Likely cause: `internal/shims/cache.go:725` the post closure captures `paths` (and `key`) of the main step. GitHub's runner evaluates the inputs again for the post step (key comes from saved state, path from `getInput` at post time).
- Duplicates: #299 (node action posts: with:/env: stale) and Sathvikar01/lci#827 (closed, node post inputs) are the same rule for node actions; the cache shim post is not covered. File as a new issue (shim post, other code), related to #299.

## 4. actions/cache/save with an empty `key` or `path` fails the step; GitHub only warns and passes

- OS: both. Severity: medium (false red).
- Fixture: `yc-cache-post` cases `e1`, `e2` (minimal: `yc-min-save-empty`, run https://github.com/sankalphs/lci-difftest/actions/runs/47801823036: GitHub job success, lci job failure on both OSes).
- GitHub (run 47800822067): `e1` (`key: ${{ env.EMPTY }}`): `[warning]Key is not specified.`, step success. `e2` (`path: ${{ env.EMPTY }}`): `[warning]Input required and not supplied: path`, `##[warning]Cache save failed.`, step success. (restore/cache with empty key or path fail on both: `e3`-`e5` match.)
- lci: `e1`, `e2` = failure (`input key is required`, `input path is required`).
- Minimal workflow:
  ```yaml
  on: push
  jobs:
    save:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/cache/save@v4
          with: {key: '', path: README.md}
        - uses: actions/cache/save@v4
          with: {key: 'k-${{ github.run_id }}', path: ''}
        - run: echo after   # GitHub: runs, job success; lci: job fails at step 1
  ```
- Reproduce: `git clone -b fx/yc-min-save-empty https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`; compare the `DIFF::` lines with the GitHub run. Or `python harness/difftest.py all yc-min-save-empty` in lci-difftest.
- Likely cause: `internal/shims/cache.go:617-619` and `:647-650` apply to `kind == "save"` too; `saveImpl` catches every error and only warns (the shim already does so for key validation at `:639`).
- Duplicates: #262/#247/#162 are the other direction (empty values pass). No match.

## 5. actions/cache path lines: `#` lines are comments and `!!` is a double negation in @actions/glob; lci saves `#name` and treats `!!x` as an exclusion

- OS: both. Severity: low.
- Fixture: `yc-cache-paths` cases `q2`, `q7` (minimal: `yc-min-pathlines`).
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/47800833499):
  - `path: "#q2\nq2"` with directories `#q2` and `q2`: only `q2` is saved (`DIFF::r2=success|true|hash:none|plain:plain`).
  - `path: '!!q7'`: `q7` is saved and restored (`DIFF::r7=success|true|bang`, `Cache hit for: …-q7`).
- lci: `r2=…|hash:hash|…` (`#q2` saved); `r7=success||none` (nothing saved, a miss).
- Minimal workflow:
  ```yaml
  on: push
  jobs:
    save:
      runs-on: ubuntu-latest
      steps:
        - run: mkdir '#h' n x && echo hash > '#h/a.txt' && echo plain > n/b.txt && echo bang > x/c.txt
        - uses: actions/cache/save@v4
          with:
            key: k-hash-${{ github.run_id }}
            path: |
              #h
              n
        - uses: actions/cache/save@v4
          with: {key: 'k-bang-${{ github.run_id }}', path: '!!x'}
    check:
      needs: save
      runs-on: ubuntu-latest
      steps:
        - uses: actions/cache/restore@v4
          with:
            key: k-hash-${{ github.run_id }}
            path: |
              #h
              n
        - id: rb
          uses: actions/cache/restore@v4
          with: {key: 'k-bang-${{ github.run_id }}', path: '!!x'}
        - run: ls '#h' x   # GitHub: no '#h', x/c.txt; lci: '#h/a.txt', no x
  ```
- Reproduce: `git clone -b fx/yc-min-pathlines https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`; compare the `DIFF::` lines with the GitHub run. Or `python harness/difftest.py all yc-min-pathlines` in lci-difftest.
- Likely cause: `internal/shims/cache.go:236-247` (`resolveCachePaths`) has no comment skip and cuts one `!` only. @actions/glob `DefaultGlobber.create` skips empty lines and lines that start with `#`, and `Pattern` toggles negation for each leading `!`.
- Minimal: `yc-min-pathlines` (run https://github.com/sankalphs/lci-difftest/actions/runs/47801831188), Windows and WSL: `cache_hash` lci `hash:hash`, `cache_bang` lci `|none`.
- upload-artifact@v4 (same fixture): `#h` is skipped on both (lci's artifact shim reads `#` comments), but `path: '!!x'` uploads `x/c.txt` on GitHub and nothing in lci (`art_bang`: GitHub `success|./c.txt`, lci download `failure`). So `!!` is wrong in both shims; `#` only in the cache shim.
- Duplicates: none ("comment", "double negation").

## 6. (low) actions/cache restore on Linux does not keep directory modes: a `700` directory comes back `755`

- OS: linux. Fixture: `yc-cache-paths` case `q5` (minimal: `yc-min-dirmode2`, run https://github.com/sankalphs/lci-difftest/actions/runs/47802376651: GitHub `d:750 d/priv:700 d/ro:555 d/open:755` (tar applies the umask), lci WSL `d:755 d/priv:755 d/ro:755 d/open:755`; Windows matches). `yc-min-dirmode` (run 47801840067) failed on GitHub by a fixture bug in its cleanup step; ignore it.
- GitHub (run 47800833499): `DIFF::r5_mode=640 700` (file `640`, directory `q5/sub` `700`). lci WSL: `640 755`. File modes and file/dir mtimes match (`r5_mtime`).
- Contract: ADR 0094 says "members keep mode, link target and mtime"; directory members lose their mode.
- Minimal workflow: save `d` after `chmod 700 d/priv; chmod 555 d/ro; chmod 750 d`; in a later job `rm -rf d`, restore `d`, `stat -c '%n:%a' d d/priv d/ro`.
- Reproduce: `git clone -b fx/yc-min-dirmode2 https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`; compare the `DIFF::` lines with the GitHub run. Or `python harness/difftest.py all yc-min-dirmode2` in lci-difftest.
- Likely cause: `internal/shims/cache_archive.go:304-312` makes directories with `MkdirAll(…, 0o755)` (`makeDir`, `:424-450`) and never applies `h.Mode` to a `TypeDir` member; the save writes the mode (`:174`). GNU tar restores it.
- Duplicates: Sathvikar01/lci#653 (closed: directory timestamps, fixed), #707 (closed: npm snapshot read-only dirs). No open match.

## 7. (low) actions/cache: a key of at most 512 UTF-16 units but more than 512 UTF-8 bytes saves and restores in lci; GitHub's cache service refuses it

- OS: both. Fixture: `yc-cache-paths` case `q9` (minimal: `yc-min-keybytes`, run https://github.com/sankalphs/lci-difftest/actions/runs/47801848295: a 500-character key of `é` (about 990 bytes) misses on GitHub, hits in lci on both OSes): key = 510 ASCII characters + `😀` (512 UTF-16 units, 511 code points, 514 bytes).
- GitHub (run 47800833499, job https://github.com/sankalphs/lci-difftest/actions/runs/47800833499/job/146566392571): the action's check passes, the service refuses: save `Failed to save: Unable to reserve cache …` (warning, step passes); restore `##[warning]Failed to restore: … (400) Bad Request: key invalid length for cache entry key: must be between 1 and 512 cha…` and a miss (`DIFF::r9ok=success||none`). The 513-unit key fails restore with `Key Validation Error` on both (matches).
- lci: saved, `r9ok=success|true|len`.
- Minimal workflow: a `python` step writes a key of `yc-mk-<run_id>-<os>-` + `é` up to 500 characters to `GITHUB_OUTPUT`; `actions/cache/save` with that key in one job, `actions/cache/restore` in a later job (`yc-min-keybytes`).
- Reproduce: `git clone -b fx/yc-min-keybytes https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`; compare the `DIFF::` lines with the GitHub run. Or `python harness/difftest.py all yc-min-keybytes` in lci-difftest.
- Likely cause: `internal/shims/cache.go:633` checks only the action's UTF-16 length. Inference from two keys (512 UTF-16 units / 514 bytes, and 500 units / about 990 bytes, both refused): the service limit is in UTF-8 bytes (or it counts some other unit); not checked further.
- Duplicates: none.

## 8. actions/cache `~` with a job-level `HOME`: (a) Windows reads `HOME` (GitHub: `USERPROFILE`); (b) an entry saved with `~` inside the workspace fails to restore in a job whose `~` is elsewhere

- OS: (a) Windows; (b) both. Severity: low (needs a `HOME` change between jobs). (a) is a plain difference from GitHub. (b) is a hole in the ADR 0102 root check ("a member outside every root fails the restore"): the ADR assumes the roots are the same at save and restore; GitHub's tar has no such check. Two issues may fit better than one.
- Fixture: `yc-cache-more` case `m1` (run https://github.com/sankalphs/lci-difftest/actions/runs/47801854436); minimal `yc-min-home` (run https://github.com/sankalphs/lci-difftest/actions/runs/47802359657).
- Minimal workflow:
  ```yaml
  on: push
  jobs:
    save:
      runs-on: ubuntu-latest   # also windows-latest
      env: {HOME: '${{ github.workspace }}/fakehome'}
      defaults: {run: {shell: bash}}
      steps:
        - run: mkdir -p fakehome/yc-h && echo fake > fakehome/yc-h/f.txt
        - uses: actions/cache/save@v4
          with: {key: 'k-${{ github.run_id }}', path: ~/yc-h}
    check:
      needs: save
      runs-on: ubuntu-latest
      defaults: {run: {shell: bash}}
      steps:
        - run: rm -rf fakehome
        - id: r
          uses: actions/cache/restore@v4
          with: {key: 'k-${{ github.run_id }}', path: ~/yc-h}
  ```
- GitHub:
  - Linux: save uses `HOME` (`fakehome`); tar stores the path relative to the workspace, so the restore puts it back in `fakehome/yc-h` (`restore=success|true`, `files=home:none|ws:fake`).
  - Windows: `os.homedir()` is `USERPROFILE`, so the save takes `%USERPROFILE%\yc-h` (content `real`) and the restore puts it there (`files=home:real|ws:none`).
- lci (both OSes): the save takes `fakehome/yc-h` (Windows too: `cache: saved 1 file(s)` from HOME); the restore step fails: `##[error]restore cache …: cache archive: member "fakehome/yc-m1/" is outside the paths of the entry` (quoted from `yc-cache-more`; `yc-min-home` gives the same with `yc-h`) (`restore=failure|`).
- Reproduce: `git clone -b fx/yc-min-home https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`; compare the `DIFF::` lines with the GitHub run. Or `python harness/difftest.py all yc-min-home` in lci-difftest.
- Likely cause: `internal/shims/cache.go:651-657` reads `HOME` first and `USERPROFILE` only when `HOME` is empty (Windows: Node `os.homedir()` reads `USERPROFILE`); the root check of ADR 0102 (`cacheRoots`, `cache.go:419`, used by `extractArchive`) refuses a member that the save stored under the workspace when the restoring job's `~` is outside it. GitHub's tar has no such check.
- Duplicates: Sathvikar01/lci#517 (closed) chose "HOME, then USERPROFILE" for `~`; this shows that order differs from GitHub when both are set. #736 (closed, `_up_` paths when the workspace depth changes) is a related root/name issue. No open match.

## 9. actions/cache restore fails when a regular file is where the entry has a directory; GitHub (tar) replaces the file

- OS: both. Severity: low-medium (false red on a dirty tree; lci shares the workspace between jobs, so stale files are more likely than on GitHub).
- Fixture: `yc-cache-more` case `m5`; minimal `yc-min-filedir` (run https://github.com/sankalphs/lci-difftest/actions/runs/47802367852).
- Minimal: save `out` with `out/sub/f.txt`; in a later job `mkdir out && echo stale > out/sub`, then restore `out`.
- GitHub: `restore=success|true|sub:dir|five`.
- lci: `restore=failure||sub:file|none`; WSL `mkdir …/m5/sub: not a directory`, Windows `mkdir …\m5\sub: The system cannot find the path specified.`
- Minimal workflow:
  ```yaml
  on: push
  jobs:
    save:
      runs-on: ubuntu-latest
      steps:
        - run: mkdir -p out/sub && echo five > out/sub/f.txt
        - uses: actions/cache/save@v4
          with: {key: 'k-${{ github.run_id }}', path: out}
    check:
      needs: save
      runs-on: ubuntu-latest
      steps:
        - run: mkdir out && echo stale > out/sub
        - uses: actions/cache/restore@v4
          with: {key: 'k-${{ github.run_id }}', path: out}   # GitHub: success, out/sub/f.txt; lci: step fails
  ```
- Reproduce: `git clone -b fx/yc-min-filedir https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`; compare the `DIFF::` lines with the GitHub run. Or `python harness/difftest.py all yc-min-filedir` in lci-difftest.
- Likely cause: `internal/shims/cache_archive.go:424-450` `makeDir` uses `MkdirAll`, which fails on a non-directory; ADR 0102 replaces links and read-only files, not a regular file at a directory member.
- Duplicates: none ("not a directory", "file replaced by directory").

## Checked, matches GitHub (both OSes unless noted)

- Matrix legs (`yc-xrun` job `legs`): two legs per OS save their own keys; a later job restores both (`leg1`, `leg2` match).
- Post save: a later step that fails with `continue-on-error` (job passes): saved. Job-level `continue-on-error` with a failed step: not saved. actions/cache inside a local composite action: post saves. `lookup-only` miss: post saves. Two actions/cache steps with one key and two path lists: two versions, both restore.
- `actions/cache/save` with `if: always()` in a failed job: saved. Empty key or path in `actions/cache` and `cache/restore`: step fails on both.
- Keys: leading/trailing spaces and a block-scalar key (newline) are trimmed; odd characters `a/b:c*d?e"f'g%h\i é漢🙂` save, hit exactly and by prefix; 513 UTF-16 units fail restore (Key Validation Error); 11 keys fail restore.
- Paths: literal `$HOME/x` (no env expansion), empty directories, hidden files and directories under `q6/*`, file modes, file and directory mtimes, `runner.temp` with `\` on Windows, Linux links (link to dir in a glob, broken link, link to outside the workspace).
- setup-node/python/go `cache-dependency-path` missing or partly missing: same step outcome on both (setup-node/python fail, setup-go warns). `cache-hit` is `true` on GitHub for later legs and runs, `false` in lci: documented (ADR 0041/0086), not reported.
- GITHUB_STEP_SUMMARY: exists and empty at step start, new path per step (same directory), deleted file does not fail the step, composite inner steps get their own file, `${{ env.GITHUB_STEP_SUMMARY }}` is empty, job/step `env:` override is ignored, pwsh view. lci keeps ANSI escapes and UTF-8 (`é 漢 🙂`) byte for byte in the stored summary (Windows run checked with `od -c`). lci stores failed-step and composite-inner summaries in the run dir (`<n>-summary.md`, `<n>-summary-<n>_<k>.md`) and in `result.json` `summary`.

## Ruled out / notes

- `yc-setupcache` Linux `n1`, `n4`, `p1`: the "make cache dir" step fails in lci only because setup-node/python failed in WSL (no host node/pip there; environment). The setup step outcome matches.
- Several harness legs failed with `git clone` "Out of memory" and `WinError 1455` (host commit memory full, other children); I reran them. One Windows lci run of `yc-min-pathlines` died with a Go runtime crash during the same memory pressure; the rerun passed. Not reported.
- Cross-run (`yc-xrun`, DEPENDS ON RUN ORDER, constant key `yc-xrun-const-<os>`): GitHub attempt 1 misses and the post step saves; attempt 2 (`gh run rerun`) logs `XRUN::attempt=2 hit=true content=attempt-1` (run 47803393504, jobs 146575674852, 146575675302). lci on Windows in one scratch clone with `--actions-cache persist`: run 1 misses and saves, run 2 `hit=true content=attempt-1`. Match. Default `--actions-cache run` misses in run 2 by design (ADR 0082/0095). WSL persist and branch scopes were not run (host memory pressure).
- Local folders `yc-cache-paths`, `yc-cache-oldref`, `yc-setupcache`, `yc-summary` got a README.md after publish (no workflow change).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| yc-cache-post | 5 diffs (findings 2, 3, 4) | 5 diffs (same) | 47800822067 |
| yc-cache-paths | 3 diffs (findings 5, 7) | 4 diffs (findings 5, 6, 7) | 47800833499 |
| yc-cache-oldref | 18 diffs (finding 1) | 18 diffs (finding 1) | 47800840507 |
| yc-setupcache | 3 diffs (cache-hit, design) | 12 diffs (cache-hit design, WSL env) | 47800849500 |
| yc-summary | MATCH | MATCH | 47800856076 |
| yc-min-oldref | 9 diffs (finding 1) | 9 diffs (finding 1) | 47801798764 |
| yc-min-post-coe | 1 diff (finding 2) | 1 diff (finding 2) | 47801806269 |
| yc-min-post-path | 2 diffs (finding 3) | 2 diffs (finding 3) | 47801815066 |
| yc-min-save-empty | 2 diffs (finding 4) | 2 diffs (finding 4) | 47801823036 |
| yc-min-pathlines | 3 diffs (finding 5) | 3 diffs (finding 5) | 47801831188 |
| yc-min-dirmode | fixture bug (GitHub cleanup step failed) | same | 47801840067 |
| yc-min-keybytes | 1 diff (finding 7) | 1 diff (finding 7) | 47801848295 |
| yc-cache-more | 2 diffs (findings 8, 9) | 2 diffs (findings 8, 9) | 47801854436 |
| yc-min-home | 2 diffs (finding 8) | 2 diffs (finding 8) | 47802359657 |
| yc-min-filedir | 1 diff (finding 9) | 1 diff (finding 9) | 47802367852 |
| yc-min-dirmode2 | MATCH | 1 diff (finding 6) | 47802376651 |
| yc-xrun | MATCH (+ persist run 2 hit, by hand) | MATCH | 47803393504 (attempts 1 and 2) |

Total: 17 fixtures. Full MATCH on both OSes: 2 (yc-summary, yc-xrun); Windows MATCH also for yc-min-dirmode2.
