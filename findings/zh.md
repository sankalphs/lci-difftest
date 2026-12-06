# Findings, prefix zh (less common artifact and cache inputs, sub-actions)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL). Runs on 2026-12-06/07.
ADRs read: 0042 (cache and artifact shims), 0094, 0095, 0119. None names `upload-artifact/merge`, `..` path
segments, negative retention, or `cache-primary-key` on a failed restore. ADR 0042 says "`retention-days` is a note"
(not applied); finding 3 is about validation only.

## 1. (gap) actions/upload-artifact/merge@v4 has no shim: the step is skipped (skip:unknown-action); a later download of the merged name fails

- OS: both. lci declares it in `gaps` (`action:actions/upload-artifact/merge`, `skip:unknown-action`), so this is a gap or enhancement, like #113.
- Minimal workflow (`zh-min-art-merge`):

```yaml
jobs:
  up:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    defaults: { run: { shell: bash } }
    steps:
      - run: mkdir p q; echo 1 > p/1.txt; echo 2 > q/2.txt
      - uses: actions/upload-artifact@v4
        with: { name: "zh-p-${{ runner.os }}", path: p/ }
      - uses: actions/upload-artifact@v4
        with: { name: "zh-q-${{ runner.os }}", path: q/ }
  merge:
    needs: up
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - id: m
        uses: actions/upload-artifact/merge@v4
        with: { name: "zh-all-${{ runner.os }}", pattern: "zh-[pq]-${{ runner.os }}" }
      - run: echo "DIFF::id=${{ steps.m.outputs.artifact-id != '' }}"
  down:
    needs: merge
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    defaults: { run: { shell: bash } }
    steps:
      - uses: actions/download-artifact@v4
        with: { name: "zh-all-${{ runner.os }}", path: got }
      - run: echo "DIFF::got=$(cd got && find . -type f | sort | tr '\n' ,)"
```

- Steps: `python harness/difftest.py all zh-min-art-merge` (the input matrix is in `zh-art-merge`).
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47710241624): merge step success, `id=true`, `got=./1.txt,./2.txt,`, all jobs green.
  GitHub behavior of the inputs (`zh-art-merge`, run https://github.com/sankalphs/lci-difftest/actions/runs/47709438481):
  - Default (`separate-directories: false`): the files of all matched artifacts are flat in one root. A file name in two artifacts gave `same.txt` = `from-b` in this run (the order is not proven stable).
  - `separate-directories: true`: one subdirectory per source artifact name (`./zh-m-a-Linux/x/1.txt`, `./zh-m-b-Linux/2.txt`, ...).
  - `delete-merged: true`: the source artifacts are gone. A later `pattern: zh-m-*` download succeeds and gives no directories (`c3=success:`).
  - A pattern that matches nothing: the merge step fails, with no `artifact-id` (`m3=failure/false`).
- Actual (lci, Windows and WSL): `Run actions/upload-artifact/merge@v4` is `skipped` with `skip:unknown-action`, and `id=false`. The `down` job's download fails, so the job is red (GitHub green). In `zh-art-merge`, the sources stay after `delete-merged: true` (`c3=success:zh-m-a-Linux,zh-m-b-Linux,`).
- Likely cause: `internal/shims/shims.go:140-154`. `registry` has `actions/upload-artifact` and `actions/download-artifact`, but not `actions/upload-artifact/merge`. `Lookup` matches the full `owner/repo/path`, so lci treats the sub-action as an unknown remote action. With `remote_actions: true`, the node action needs the GitHub artifact service. A shim that copies the stored artifacts is necessary.
- Duplicate check: I searched "upload-artifact/merge" and "artifact merge" in sankalphs/lci and Sathvikar01/lci. No match. Sathvikar01 #255 and #393 are about other artifact inputs.

## 2. upload-artifact: an invalid `retention-days`, `compression-level` or `if-no-files-found` fails the step, but GitHub still uploads the artifact; lci uploads nothing

- OS: both.
- Minimal workflow (`zh-min-art-badinput`; the full case list is in `zh-art-up`):

```yaml
jobs:
  up:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    defaults: { run: { shell: bash } }
    steps:
      - run: echo a > a.txt
      - id: u
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with: { name: "zh-bad-${{ runner.os }}", path: a.txt, compression-level: abc }
      - run: echo "DIFF::u=${{ steps.u.outcome }}/${{ steps.u.outputs.artifact-id != '' }}"
  down:
    needs: up
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    defaults: { run: { shell: bash } }
    steps:
      - id: d
        continue-on-error: true
        uses: actions/download-artifact@v4
        with: { name: "zh-bad-${{ runner.os }}", path: got }
      - run: echo "DIFF::d=${{ steps.d.outcome }}"; echo "DIFF::got=$(cat got/a.txt)"
```

- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47710237186): `u=failure/true`, `d=success`, `got=a` on both OSes. The log has `##[error]Invalid compression-level`, then `Artifact zh-bad-Linux has been successfully uploaded!`. In `src/upload/input-helper.ts`, `core.setFailed(...)` has no `return` after it, so the upload goes on.
  - `zh-art-up` (run https://github.com/sankalphs/lci-difftest/actions/runs/47709432170) gives `failure/true` (outcome / id set) for 4 cases:
    - `retention-days: abc` (`##[error]Invalid retention-days`)
    - `compression-level: abc` (`##[error]Invalid compression-level`)
    - `compression-level: -1` (`##[error]Invalid compression-level. Valid values are 0-9`; the zip then uses level -1, the zlib default)
    - `if-no-files-found: bogus` with files present (`##[error]Unrecognized if-no-files-found input. Provided: bogus. Available options: warn,error,ignore`)
  - The later `check` job downloads all four artifacts.
  - `compression-level: 10` and `0x10` also fail on GitHub, without an artifact. The log echoes `compression-level: 16` for `0x10`, and the upload stops with `RangeError [ERR_OUT_OF_RANGE]: The value of "options.level" is out of range. It must be >= -1 and <= 9. Received 10` (or 16). These cases match lci.
- Actual (lci): the step fails with no artifact (`u=failure/false`), and the later download fails (`d=failure`, `got=`). The lci log lines are:
  - `##[error]compression-level "abc" is invalid; valid values are 0-9`
  - `##[error]retention-days "abc" is invalid: it must be a number`
  - `##[error]if-no-files-found "ERROR" is not warn, error or ignore` (the same form for `bogus`)
- Likely cause: in `internal/shims/artifact_shims.go`, lines `:72-79` and `:81-92` call `return nil, fmt.Errorf(...)` before `collect`. GitHub marks the step failed and still uploads. For compression, NaN and -1 give the zlib default; only values outside -1..9 stop the upload.
- Duplicate check: I searched "retention-days", "compression-level" and "if-no-files-found" in both repos. Related and CLOSED: Sathvikar01 #260 (invalid retention / missing-file policy accepted) and #120 (compression out of range accepted). Their fixes added the early error. The remaining difference is "failure, but with an upload". No open match.

## 3. upload-artifact: lci accepts a negative `retention-days`; GitHub fails the step (400, "must be between 0 and 90 days")

- OS: both.
- Minimal workflow (`zh-min-art-retneg`):

```yaml
      - run: echo a > a.txt
      - id: neg
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with: { name: "zh-neg-${{ runner.os }}", path: a.txt, retention-days: -1 }
      - run: echo "DIFF::neg=${{ steps.neg.outcome }}/${{ steps.neg.outputs.artifact-id != '' }}"
```

- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47709788208): `neg=failure/false`, with `##[error]Failed to CreateArtifact: Received non-retryable error: Failed request: (400) Bad Request: artifact expiration artifact expiration must be between 0 and 90 days`. `retention-days` 0 and 90 pass. 91 passes with `##[warning]Retention days cannot be greater than the maximum allowed retention set within the repository. Using 90 instead.` (`zh-art-up`).
- Actual (lci, Windows and WSL): `neg=success/true`. The log has `stored 1 files as artifact zh-neg-Windows in ...` and `##[notice]retention-days is not applied; the artifact stays with the run directory`.
- Likely cause: `internal/shims/artifact_shims.go:87-92` only checks that the value parses (`parseInt`). It does not refuse a value < 0. The toolkit sends an expiry date in the past, and the service refuses it. ADR 0042 makes retention a note; the validation is still missing.
- Duplicate check: the nearest match is Sathvikar01 #260 (CLOSED; a retention value that is not a number). No match for negative values.

## 4. `.` and `..` path segments: GitHub refuses them in upload-artifact and actions/cache paths ("Relative pathing '.' and '..' is not allowed"); lci uploads and saves

- OS: both.
- Minimal workflow (`zh-min-art-dotdot`):

```yaml
  up:
    env: { K: "zh-dd-${{ github.run_id }}-${{ github.run_attempt }}-${{ matrix.os }}" }
    steps:
      - run: mkdir -p data; echo a > data/a.txt
      - id: mid
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with: { name: "zh-dd-mid-${{ runner.os }}", path: data/../data/a.txt }
      - id: dot
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with: { name: "zh-dd-dot-${{ runner.os }}", path: data/./a.txt }
      - id: lead   # a leading ./ is allowed on both
        uses: actions/upload-artifact@v4
        with: { name: "zh-dd-lead-${{ runner.os }}", path: ./data/a.txt }
      - uses: actions/cache/save@v4
        with: { key: "${{ env.K }}", path: data/../data/a.txt }
  later:   # needs: up
    steps:
      - id: r
        uses: actions/cache/restore@v4
        with: { key: "${{ env.K }}", path: data/../data/a.txt, lookup-only: true }
      - run: echo "DIFF::cache_saved=${{ steps.r.outputs.cache-hit }}"
```

- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47709792792):
  - `mid=failure/false` with `##[error]Invalid pattern 'data/../data/a.txt'. Relative pathing '.' and '..' is not allowed.`
  - `dot=failure/false` with `##[error]Invalid pattern 'data/./a.txt'. ...`
  - `lead=success/true`.
  - The cache save step passes but saves nothing. Its log has `[warning]Invalid pattern 'data/../data/a.txt'. Relative pathing '.' and '..' is not allowed.` and `##[warning]Cache save failed.` The later job gets `cache_saved=''`.
- Actual (lci, Windows and WSL): `mid=success/true` and `dot=success/true` (`stored 1 files as artifact zh-dd-mid-Windows ...`). The cache step logs `cache: saved 1 file(s) with key zh-dd-...`, and the later job gets `cache_saved=true`. The same happens in `zh-art-up`: for `data/sub/../a.txt` + `data/sub/b.txt`, GitHub fails, and lci uploads `./a.txt,./sub/b.txt`.
- Likely cause: @actions/glob `Pattern.fixupPattern` refuses any `..` segment, and any `.` segment that is not the first. lci cleans the path line instead. Neither `internal/shims/artifact_shims.go:403` `pathLine` / `:516` `collect` nor `internal/shims/cache.go:219` `resolveCachePaths` checks the segments.
- Duplicate check: I searched "Relative pathing", "artifact path .." and "dot dot path" in both repos. No match.

## 5. actions/cache/restore: when the step fails, lci leaves `cache-primary-key` empty; GitHub sets it (fail-on-cache-miss, a comma in a restore key)

- OS: both. Low impact.
- Minimal workflow (`zh-min-cache-primary`):

```yaml
    env: { K: "zh-pk-${{ github.run_id }}-${{ github.run_attempt }}-${{ matrix.os }}" }
    steps:
      - id: r
        continue-on-error: true
        uses: actions/cache/restore@v4
        with: { key: "${{ env.K }}", path: nothing, fail-on-cache-miss: true }
      - id: c
        continue-on-error: true
        uses: actions/cache/restore@v4
        with: { key: "${{ env.K }}", restore-keys: "a,b", path: nothing }
      - run: |
          echo "DIFF::r=${{ steps.r.outcome }}/${{ steps.r.outputs.cache-primary-key == env.K }}"
          echo "DIFF::c=${{ steps.c.outcome }}/${{ steps.c.outputs.cache-primary-key == env.K }}"
```

- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47709802207): `r=failure/true` and `c=failure/true`. restoreImpl calls `stateProvider.setState(CachePrimaryKey, key)` before `restoreCache`. The restore-only `NullStateProvider` writes the state as the `cache-primary-key` output, so the output stays set when the step fails later.
- Actual (lci): `r=failure/false` and `c=failure/false`, so the output is empty. The log lines are `##[error]failed to restore cache entry: no cache for key zh-pk-...-windows-latest or the restore keys` and `##[error]key validation error: a,b cannot contain commas`. On success and on a plain miss, the outputs match.
- Likely cause: in `internal/shims/cache.go`, lines `:630-645` (key validation) and `:709-711` (fail-on-cache-miss) call `return nil, err`. lci sets the outputs only at `:718-721`.
- Duplicate check: I searched "cache-primary-key" in both repos. No match. Sathvikar01 #122 (CLOSED) is about the comma check itself.

## Ruled out / notes

- Annotations (`python findings/o_annot_cmp.py zh-art-up zh-cache`): lci makes no annotations for shim errors and warnings. Examples: `Invalid compression-level`, `Key Validation Error`, the warning for retention > 90, and the `save-always` deprecation message. #99 covers these (shim errors/warnings without annotations).
- GitHub's cache save warnings (`zh-cache` save job, run 47709443763), for reference. On GitHub and in lci, all these save steps pass:
  - Same key twice: `Failed to save: Unable to reserve cache with key zh-...-glob, another job may be creating this cache.`, then `##[warning]Cache save failed.`
  - Missing path: `[warning]Path Validation Error: Path(s) specified in the action for caching do(es) not exist, hence no cache is being saved.`, then `##[warning]Cache save failed.`
  - Comma key: `[warning]Key Validation Error: zh-...-com,ma cannot contain commas.`, then `##[warning]Cache save failed.`
  - lci logs only `cache: not saved: key ... exists, or no files match path` (no warning) for the first two. Text-only difference, covered by #99.
- `artifact-ids: '1'` in `zh-art-merge` downloads artifact 1 of the run in lci, because lci numbers artifacts from 1 per run (ADR 0042). GitHub ids are global. I reran with `999999999` (`zh-min-art-ids`, run 47710246966): an unknown id fails, and a good id plus an unknown id gives the good one. Both match.
- `merge-multiple: true` with one file name in two artifacts (`ids3`): on GitHub, ubuntu kept `from-a` and Windows kept `from-b`. lci kept `from-b` on both. The GitHub order is not stable (parallel downloads). Not reported.
- `zh-art-up` Windows `check` job: lci skips it (`skip:needs-skipped`). It needs the ubuntu-only `links` job, and the harness uses `--os-policy strict` (ADR 0008). Design.
- First `zh-min-art-badinput` (run 47709783380): the GitHub ubuntu download in the same job failed right after the upload (`Unable to download artifact(s): Artifact not found for name: zh-bad-Linux`), because of listing lag. I moved the download to a `needs:` job for the final run.

## Matched (no diff)

- upload-artifact:
  - `retention-days` 0, 91 (outcome) and `7days` (parseInt gives 7).
  - `compression-level` 10, `0x10` (16) and `5.5`.
  - `if-no-files-found: bogus` with no files, and `ERROR` (GitHub refuses the case).
  - `overwrite: true` in one job gives a new `artifact-id` and the new content.
  - Two absolute paths under `runner.temp` (LCA root).
  - Linux only: a broken symlink and a symlink loop are left out; a link to a directory outside the root is followed; file names with `:` and `?` fail.
- download-artifact:
  - `artifact-ids` with one id is nested by name, unlike a `name:` download.
  - Two ids with `, ` are nested by name; two ids with `merge-multiple` are flat.
  - An unknown id fails; a good id plus an unknown id succeeds with the good one only.
  - `name` + `artifact-ids` fails; `artifact-ids: abc` fails.
  - A missing name fails.
  - The `download-path` output is the workspace + separator + path on both OSes.
- cache:
  - Save/restore with `zc/**/*.txt`, `!zc/skip/**` and `~/zh-home` gives the same files back.
  - The same key saved twice: success.
  - A path that does not exist: success, no entry, and a later miss.
  - A comma key: save passes; restore and `actions/cache` fail.
  - The same key with two different path lists: two versions; each restores its own.
  - `./zc/a.txt` and `zc/a.txt` are different versions, so a miss.
  - `lookup-only: TRUE` gives a hit with no files; `yes` is false, so the files are restored.
  - `fail-on-cache-miss: TRUE` fails on a miss.
  - The restore-keys prefix gives the newest entry (`-pre-2`).
  - `cache-matched-key` and `cache-primary-key` match on a hit, a prefix hit and a miss.
  - `save-always: true` in a failing job does not save (GitHub `post-if: success()`; lci runs no post step on failure).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| zh-art-up | 6 marker diffs (findings 2, 3, 4) + `check` skipped (os-policy design) | 8 diffs (findings 2, 3, 4) | 47709432170 |
| zh-art-merge | 7 diffs (finding 1) + `ids_unknown` (ruled out) | 7 diffs (finding 1) + `ids3`, `ids_unknown` (ruled out) | 47709438481 |
| zh-cache | 2 diffs (finding 5) | 2 diffs (finding 5) | 47709443763 |
| zh-min-art-badinput (1st, same-job download) | 2 diffs (finding 2) | MATCH (GitHub listing lag) | 47709783380 |
| zh-min-art-badinput (final) | 3 diffs (finding 2) | 3 diffs (finding 2) | 47710237186 |
| zh-min-art-retneg | 1 diff (finding 3) | 1 diff (finding 3) | 47709788208 |
| zh-min-art-dotdot | 3 diffs (finding 4) | 3 diffs (finding 4) | 47709792792 |
| zh-min-art-merge (1st, one job) | 4 diffs (finding 1) | 4 diffs (finding 1) | 47709796877 |
| zh-min-art-merge (final) | 5 diffs (finding 1) | 5 diffs (finding 1) | 47710241624 |
| zh-min-cache-primary | 2 diffs (finding 5) | 2 diffs (finding 5) | 47709802207 |
| zh-min-art-ids | MATCH | MATCH | 47710246966 |

Total: 9 fixtures (11 harness runs). Full MATCH on both OSes: 1 (zh-min-art-ids).
