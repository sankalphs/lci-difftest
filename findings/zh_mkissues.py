"""Build issues-zh.json from the child ZH findings (findings/zh.md)."""
import json

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'

merge_body = f"""## Problem

`actions/upload-artifact/merge@v4` has no shim. lci skips it (`skip:unknown-action`, listed in `gaps`), so a later download of the merged name fails.

```yaml
jobs:
  up:
    strategy: {{ fail-fast: false, matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    defaults: {{ run: {{ shell: bash }} }}
    steps:
      - run: mkdir p q; echo 1 > p/1.txt; echo 2 > q/2.txt
      - uses: actions/upload-artifact@v4
        with: {{ name: "zh-p-${{{{ runner.os }}}}", path: p/ }}
      - uses: actions/upload-artifact@v4
        with: {{ name: "zh-q-${{{{ runner.os }}}}", path: q/ }}
  merge:
    needs: up
    strategy: {{ fail-fast: false, matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - id: m
        uses: actions/upload-artifact/merge@v4
        with: {{ name: "zh-all-${{{{ runner.os }}}}", pattern: "zh-[pq]-${{{{ runner.os }}}}" }}
  down:
    needs: merge
    strategy: {{ fail-fast: false, matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    defaults: {{ run: {{ shell: bash }} }}
    steps:
      - uses: actions/download-artifact@v4
        with: {{ name: "zh-all-${{{{ runner.os }}}}", path: got }}
      - run: echo "DIFF::got=$(cd got && find . -type f | sort | tr '\\n' ,)"
```

- Expected (GitHub, {R}47710241624): merge passes, `artifact-id` set, `got=./1.txt,./2.txt,`, all jobs green.
- Actual (lci, Windows and WSL): the merge step is skipped, and the `down` job fails at the download.

GitHub behavior of the inputs, as a spec for a shim (fixture `zh-art-merge`, {R}47709438481):
- default `separate-directories: false`: the files of all matched artifacts are flat in one root (a name in two artifacts: one wins; order not proven);
- `separate-directories: true`: one subdirectory per source artifact name;
- `delete-merged: true`: the source artifacts are gone;
- a pattern that matches nothing: the step fails, no `artifact-id`.

Likely cause: `internal/shims/shims.go:140-154` `registry` has `actions/upload-artifact` and `actions/download-artifact` but not the `merge` sub-action; `Lookup` matches the full `owner/repo/path`."""

input_body = f"""## Problem 1: an invalid input fails the step, but GitHub still uploads

```yaml
jobs:
  up:
    strategy: {{ fail-fast: false, matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    defaults: {{ run: {{ shell: bash }} }}
    steps:
      - run: echo a > a.txt
      - id: u
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with: {{ name: "zh-bad-${{{{ runner.os }}}}", path: a.txt, compression-level: abc }}
      - run: echo "DIFF::u=${{{{ steps.u.outcome }}}}/${{{{ steps.u.outputs.artifact-id != '' }}}}"
  down:
    needs: up
    strategy: {{ fail-fast: false, matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    defaults: {{ run: {{ shell: bash }} }}
    steps:
      - id: d
        continue-on-error: true
        uses: actions/download-artifact@v4
        with: {{ name: "zh-bad-${{{{ runner.os }}}}", path: got }}
      - run: echo "DIFF::d=${{{{ steps.d.outcome }}}}"; echo "DIFF::got=$(cat got/a.txt)"
```

- Expected (GitHub, {R}47710237186): `u=failure/true`, `d=success`, `got=a`. The log has `##[error]Invalid compression-level`, then `Artifact zh-bad-Linux has been successfully uploaded!` (`src/upload/input-helper.ts`: `core.setFailed` without `return`). Same `failure/true` for `retention-days: abc`, `compression-level: -1` (the zip uses -1, the zlib default) and `if-no-files-found: bogus` with files present ({R}47709432170). Only `compression-level` outside -1..9 (10, `0x10`) stops the upload (RangeError); lci matches that.
- Actual (lci, both OSes): `u=failure/false`, no artifact, `d=failure`.
- Likely cause: `internal/shims/artifact_shims.go:72-79`, `:81-92` return the error before `collect`.

## Problem 2: a negative `retention-days` is accepted

```yaml
      - id: neg
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with: {{ name: "zh-neg-${{{{ runner.os }}}}", path: a.txt, retention-days: -1 }}
```

- Expected (GitHub, {R}47709788208): `failure`, no artifact: `Failed to CreateArtifact: ... (400) Bad Request: artifact expiration artifact expiration must be between 0 and 90 days`. (0 and 90 pass; 91 passes with a warning and uses 90.)
- Actual (lci, both OSes): `success`, artifact stored, `##[notice]retention-days is not applied`.
- Likely cause: `internal/shims/artifact_shims.go:87-92` checks only that the value parses.

Related: Sathvikar01/lci#260, #120 (closed; added the early errors)."""

dot_body = f"""## Problem

@actions/glob (used by upload-artifact and actions/cache) refuses a path with a `..` segment, or a `.` segment that is not the first: `Relative pathing '.' and '..' is not allowed`. lci cleans the path and uploads / saves.

```yaml
  up:
    env: {{ K: "zh-dd-${{{{ github.run_id }}}}-${{{{ github.run_attempt }}}}-${{{{ matrix.os }}}}" }}
    steps:
      - run: mkdir -p data; echo a > data/a.txt
        shell: bash
      - id: mid
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with: {{ name: "zh-dd-mid-${{{{ runner.os }}}}", path: data/../data/a.txt }}
      - id: dot
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with: {{ name: "zh-dd-dot-${{{{ runner.os }}}}", path: data/./a.txt }}
      - id: lead   # a leading ./ is allowed on both
        uses: actions/upload-artifact@v4
        with: {{ name: "zh-dd-lead-${{{{ runner.os }}}}", path: ./data/a.txt }}
      - uses: actions/cache/save@v4
        with: {{ key: "${{{{ env.K }}}}", path: data/../data/a.txt }}
  later:   # needs: up; actions/cache/restore@v4 with the same key and lookup-only: true
```

- Expected (GitHub, {R}47709792792): `mid` and `dot` fail with no artifact: `##[error]Invalid pattern 'data/../data/a.txt'. Relative pathing '.' and '..' is not allowed.`; `lead` passes. The cache save step passes but saves nothing (`[warning]Invalid pattern ...`, `##[warning]Cache save failed.`), so the later lookup misses.
- Actual (lci, Windows and WSL): both uploads pass (`stored 1 files as artifact ...`), the cache is saved (`cache: saved 1 file(s)`), the later job gets `cache-hit=true`. Also `data/sub/../a.txt` + `data/sub/b.txt`: GitHub fails, lci uploads `./a.txt,./sub/b.txt`.
- Likely cause: @actions/glob `Pattern.fixupPattern` refuses these segments; lci's `internal/shims/artifact_shims.go:403` `pathLine` / `:516` `collect` and `internal/shims/cache.go:219` `resolveCachePaths` clean the path instead."""

pk_body = f"""## Problem

```yaml
    env: {{ K: "zh-pk-${{{{ github.run_id }}}}-${{{{ github.run_attempt }}}}-${{{{ matrix.os }}}}" }}
    steps:
      - id: r
        continue-on-error: true
        uses: actions/cache/restore@v4
        with: {{ key: "${{{{ env.K }}}}", path: nothing, fail-on-cache-miss: true }}
      - id: c
        continue-on-error: true
        uses: actions/cache/restore@v4
        with: {{ key: "${{{{ env.K }}}}", restore-keys: "a,b", path: nothing }}
      - run: |
          echo "DIFF::r=${{{{ steps.r.outcome }}}}/${{{{ steps.r.outputs.cache-primary-key == env.K }}}}"
          echo "DIFF::c=${{{{ steps.c.outcome }}}}/${{{{ steps.c.outputs.cache-primary-key == env.K }}}}"
```

- Expected (GitHub, {R}47709802207): `r=failure/true`, `c=failure/true`. restoreImpl sets the `CachePrimaryKey` state before `restoreCache`; the restore-only state provider writes it as the `cache-primary-key` output, so it stays set when the step fails.
- Actual (lci, both OSes): `r=failure/false`, `c=failure/false`. On success and on a plain miss the outputs match.
- Likely cause: `internal/shims/cache.go:630-645` (key validation) and `:709-711` (fail-on-cache-miss) return before the outputs are set at `:718-721`. Low impact."""

issues = [
    {'key': 'zh1-artifact-merge-shim', 'fx': 'zh-min-art-merge', 'label': 'enhancement',
     'title': 'actions/upload-artifact/merge@v4 has no shim: skipped (unknown action), a later download of the merged artifact fails',
     'body': merge_body},
    {'key': 'zh23-artifact-input-validation', 'fx': 'zh-min-art-badinput',
     'title': 'upload-artifact inputs: invalid retention-days/compression-level/if-no-files-found uploads nothing (GitHub fails but uploads); negative retention-days accepted',
     'body': input_body},
    {'key': 'zh4-dot-segments', 'fx': 'zh-min-art-dotdot',
     'title': 'upload-artifact and actions/cache accept . and .. path segments; GitHub refuses them (Relative pathing not allowed)',
     'body': dot_body},
    {'key': 'zh5-cache-primary-key-failed', 'fx': 'zh-min-cache-primary',
     'title': 'actions/cache/restore: cache-primary-key empty when the step fails (fail-on-cache-miss, comma in restore-keys); GitHub sets it (low)',
     'body': pk_body},
]
json.dump(issues, open('issues-zh.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues))
