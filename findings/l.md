# Findings: prefix l (checkout content, artifacts, actions/cache)

lci versions: Windows `lci 0.0.0-dev+1bd0c06` (1bd0c06512a0), WSL bfbcbe4 (same tree).
Harness: `python harness/difftest.py all <fixture>` from `D:\Coding\lci-difftest` (`lci run --json --os-policy strict --no-cache`).

## 1. upload-artifact@v4 fails when an earlier job of the run uploaded the same name; GitHub accepts it

- OS: both
- Fixture: `l-min-art-samename` (also seen in `l-art-download`: `reup`, `dupe` legs).

Minimal workflow:

```yaml
name: samename
on: push
defaults:
  run:
    shell: bash
jobs:
  first:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: mkdir -p f && echo first > f/v.txt
      - uses: actions/upload-artifact@v4
        with: { name: 'sn-${{ runner.os }}', path: f }
  second:
    needs: first
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: mkdir -p s && echo second > s/v.txt
      - name: upload the same name from another job, no overwrite
        uses: actions/upload-artifact@v4
        with: { name: 'sn-${{ runner.os }}', path: s }
  report:
    needs: second
    if: always()
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::second_result=${{ needs.second.result }}"
```

Steps: commit the workflow, run `lci run --json`.

Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47650673697): job `second` passes on both OSes; `second_result=success`.
Both uploads log `Artifact sn-Linux has been successfully uploaded!` (IDs 15988480808 and 15988715121). `gh api repos/sankalphs/lci-difftest/actions/runs/47650673697/artifacts` lists 4 artifacts: `sn-Linux` twice, `sn-Windows` twice.
A duplicate name in the SAME job still fails on GitHub: `d-artifacts` step `dup` logs `Failed to CreateArtifact: ... (409) Conflict: an artifact with this name already exists on the workflow run`; lci matches that case.
Also seen: two matrix legs of one job that upload one name (`l-art-download` `dupe`, `max-parallel: 1`): both legs pass on GitHub.
With two artifacts of one name, download by name and download-all give one of them (GitHub picked the older on one OS and the newer on the other; artifact IDs are not in time order). Download-all makes one directory for the name.
Run with the `dupe`/`reup` evidence: https://github.com/sankalphs/lci-difftest/actions/runs/47650404002 (job `reup (ubuntu-latest)`: "upload ... overwrite: false" succeeds, `DIFF::reup=success,success`).

Actual (lci, Windows and WSL): the upload step fails with `##[error]an artifact named "sn-Windows" already exists in this run; set overwrite: true to replace it` (Windows step log; Linux the same with `sn-Linux`); job `second` = failure, `second_result=failure`, lci exit 1.

Likely cause: `internal/shims/artifacts.go:120` `free()` (called from `put()` at lines 69 and 99) rejects any existing name in the run store. Observed on GitHub: the same job is rejected, another job (or another matrix leg) is accepted. That suggests the conflict check is per job.
A fix needs the job of each stored artifact (and a rule for which one a later download gets; GitHub's choice is not stable, so the newest is a fair choice).

Duplicate check: `gh issue list --search "artifact already exists"` / `"artifact same name"` on sankalphs/lci: none. Sathvikar01/lci: #897 (NUL name falsely exists, other cause), #475 (trailing dot). No match.

## 2. actions/cache matches keys and restore-key prefixes without case; GitHub's cache service matches with case

- OS: both
- Fixtures: `l-min-cache-keycase`, `l-min-cache-keycase-save`, `l-cache-edge` and `l-cache-edge-iso` (`r13`; same with `--isolate`).

Minimal workflow:

```yaml
name: keycase
on: push
defaults:
  run:
    shell: bash
env:
  K: kc-${{ github.sha }}
jobs:
  save:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: mkdir -p c && echo v > c/v.txt
      - uses: actions/cache/save@v4
        with: { path: c, key: '${{ env.K }}-${{ runner.os }}-Mixed' }
  restore:
    needs: save
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - id: same
        uses: actions/cache/restore@v4
        with: { path: c, key: '${{ env.K }}-${{ runner.os }}-Mixed', lookup-only: true }
      - id: lower
        name: key in another case
        uses: actions/cache/restore@v4
        with: { path: c, key: '${{ env.K }}-${{ runner.os }}-mixed', lookup-only: true }
      - id: prefix
        name: restore-key prefix in another case
        uses: actions/cache/restore@v4
        with:
          path: c
          key: '${{ env.K }}-${{ runner.os }}-none'
          restore-keys: '${{ env.K }}-${{ runner.os }}-MIX'
          lookup-only: true
      - run: |
          echo "DIFF::same=[${{ steps.same.outputs.cache-hit }}]"
          echo "DIFF::lower=[${{ steps.lower.outputs.cache-hit }}]"
          echo "DIFF::prefix=[${{ steps.prefix.outputs.cache-hit }}]"
```

Steps: commit, `lci run --json`, read the `DIFF::` lines of `restore`.

Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47650678500, both OSes): `same=[true]`, `lower=[]`, `prefix=[]`. The log says `Cache not found for input keys: kc-<sha>-Linux-mixed` and the same for the `-MIX` prefix.
`l-cache-edge` run https://github.com/sankalphs/lci-difftest/actions/runs/47650409187: `-EXACT` against a saved `-exact`: `Cache not found`.

Actual (lci, Windows and WSL): `same=[true]`, `lower=[true]`, `prefix=[false]` (a restore from the `-Mixed` entry).
Save side (`l-min-cache-keycase-save`, run https://github.com/sankalphs/lci-difftest/actions/runs/47657048767, both OSes): save `-key` with `v.txt=one`, then save `-KEY` with `v.txt=two`; a later job restores `-KEY`. GitHub: `upper=[true] two` (two entries). lci: `upper=[true] one` (the second save is skipped as "key exists", the lookup returns `-key`).

Effect: a job that passes in lci can miss its cache on GitHub (a `fail-on-cache-miss: true` step fails on GitHub only), and a key typo in case hides in lci.

Likely cause: `internal/shims/cache.go:87` `findIn` uses `strings.EqualFold` for the exact key and `hasPrefixFold` (line 79) for prefixes; the save duplicate check is also without case. ADR 0117 ("Cache key case (#631)") chose this from the client's `isExactKeyMatch`, and says "The service itself is not public: this follows the client". These GitHub runs show that the service lookup is case-sensitive for the key and for restore-key prefixes. `isExactKeyMatch` without case can still apply to the `cache-hit` output when the service returns a key (keep #226).

Duplicate check: Sathvikar01/lci #631 (closed) asked for this case-insensitive lookup, with no GitHub evidence; #226 (closed) is the cache-hit output. This finding reverses #631 with GitHub evidence. Nothing open on sankalphs/lci.

## 3. enableCrossOsArchive is ignored: a Windows restore hits an entry that GitHub keeps apart

- OS: windows (Linux matches: the flag does not change the version on Linux)
- Fixtures: `l-min-cache-crossos`, `l-cache-edge` and `l-cache-edge-iso` (`r8`, `r8b`; same with `--isolate`).

Minimal workflow:

```yaml
name: crossos
on: push
defaults:
  run:
    shell: bash
env:
  K: xo-${{ github.sha }}
jobs:
  save:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: mkdir -p c && echo v > c/v.txt
      - uses: actions/cache/save@v4
        with: { path: c, key: '${{ env.K }}-${{ runner.os }}-plain' }
      - uses: actions/cache/save@v4
        with: { path: c, key: '${{ env.K }}-${{ runner.os }}-cross', enableCrossOsArchive: true }
  restore:
    needs: save
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - id: pp
        uses: actions/cache/restore@v4
        with: { path: c, key: '${{ env.K }}-${{ runner.os }}-plain', lookup-only: true }
      - id: pc
        name: plain save, restore with enableCrossOsArchive
        uses: actions/cache/restore@v4
        with: { path: c, key: '${{ env.K }}-${{ runner.os }}-plain', lookup-only: true, enableCrossOsArchive: true }
      - id: cp
        name: cross save, restore without enableCrossOsArchive
        uses: actions/cache/restore@v4
        with: { path: c, key: '${{ env.K }}-${{ runner.os }}-cross', lookup-only: true }
      - id: cc
        uses: actions/cache/restore@v4
        with: { path: c, key: '${{ env.K }}-${{ runner.os }}-cross', lookup-only: true, enableCrossOsArchive: true }
      - run: |
          echo "DIFF::plain_plain=[${{ steps.pp.outputs.cache-hit }}]"
          echo "DIFF::plain_cross=[${{ steps.pc.outputs.cache-hit }}]"
          echo "DIFF::cross_plain=[${{ steps.cp.outputs.cache-hit }}]"
          echo "DIFF::cross_cross=[${{ steps.cc.outputs.cache-hit }}]"
```

Steps: commit, `lci run --json` on Windows.

Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47650684397, `restore (windows-latest)`): `plain_plain=[true]`, `plain_cross=[]`, `cross_plain=[]`, `cross_cross=[true]`. On Windows, an entry saved with one value of the flag is not found with the other value. Linux: all four `[true]`.
In `l-cache-edge` (run 47650409187) a restore of `-xos` with the flag even fell through to the prefix entry `-xos2` (`Cache hit for restore-key: ...-xos2`, `cache-hit=false`), because the exact entry had the other version.

Actual (lci, Windows): all four `[true]`.
Effect is small inside one run on one OS (lci runs one OS per side), but a workflow that saves on Windows without the flag and restores with it (or the reverse) passes in lci and misses on GitHub.

Likely cause: `internal/shims/cache.go:352` `cacheVersion` / `:375` `scopedVersion` build the version from the path lines only; the shim never reads `enableCrossOsArchive` (no match for it in `internal/`). Probably (from the actions/cache toolkit source, not checked in this work): `getCacheVersion` adds a `windows-only` part on Windows when `enableCrossOsArchive` is false, beside the compression method. That fits the observed result. The lci version probably needs the same Windows-only part.

Duplicate check: `enableCrossOsArchive` on sankalphs/lci: none. Sathvikar01/lci #516 (closed) item 4 names "missing OS/arch isolation ... enableCrossOsArchive" for entries shared between hosts; this finding is the per-OS version on one Windows host. Close match, other case.

## Ruled out (not reported)

- Windows symlinks (`l-co-content`, `-iso`, run 47650136184 / 47650142158): GitHub Windows has `core.symlinks=true` and real links; the local Windows clone writes text files (`core.symlinks=false`). The host user has no symlink rights (environment; also in g.md). Linux: links to files and directories match in both modes.
- `artifact-digest` (`l-art-layout` `u7_digest`): GitHub hashes the zip it uploads (differs between OSes for one 0-byte file); lci hashes a manifest of the stored files (documented in `artifacts.go:60`, #44).
- `l-art-download` `tree_d5` (download-all lists `dupe-<OS>` on GitHub only): the `dupe` job has no `needs` link to `down`; timing.
- `l-art-download` `path_d7`: basename of the workspace (harness clone directory name).
- `l-art-download` `tree_d1`, `tree_d2`, `tree_d6`, `tree_d11`, `y_content`, `dupe_n`, `dupe_result`, `reup`: all from finding 1.
- `l-co-sparse` (shared mode): sparse-checkout not applied; lci prints `##[notice]sparse-checkout is not applied; the whole tree is there` (declared gap, `internal/shims/checkout.go:87`). `clean: true/false` after an earlier job wrote files: the shared tree keeps them (ADR 0079 design; `--isolate` matches). `l-co-sparse-iso` matches fully (cone `src/deep`, non-cone `/src/deep/` + `*.md`, clean true/false after a dirty job).
- `persist-credentials` default: lci has no token (ADR 0082), so only `persist-credentials: false` is compared (0 extraheader lines on both).
- `lfs:` with a real `filter=lfs` attribute is not tested: the host git has LFS and the harness clone would try to fetch the object. A pointer-like file without the filter matches.

## Matched (no diff)

- Not rerun here: `if-no-files-found: error|ignore` and same-job `overwrite` (covered by `d-artifacts`, which matched).

- Checkout content, both modes, both OSes: exec bit (`./run.sh`, index mode 100755, perms 755/644 on Linux), a 644 script fails with 126 on Linux, `.gitattributes` `eol=crlf`/`eol=lf`/`text=auto`/`binary`/`-text` byte counts and CR counts, `git ls-files --eol`, `export-ignore` file present, names with spaces and unicode, LFS-pointer-like file, `git status` clean, `ls-tree` hash.
- Artifacts: several paths with `!` exclusion, LCA root, `include-hidden-files`, explicit file under a hidden directory (uploaded on both), hidden directory and glob under it (no files: warn, no artifact, download fails), 0-byte file, empty directory (no artifact), an empty subdirectory (not in the artifact), `runner.temp` and `~` paths, outputs `artifact-id`/`artifact-url` set and digest length, exec bit after download (644), symlink after download (content, not a link), `overwrite: true` from a later job, download by pattern with and without `merge-multiple`, one match with v4 (nested) and v5 (flat), download all, no `path` (workspace), `~` path, pattern without match, `[xy]` class, missing name fails.
- Cache: exact hit and content over an existing file (an extra local file stays), mode 755 and symlink after restore, restore-keys order and newest-prefix (`cache-hit=false`, matched `-pre-2`), `lookup-only`, `fail-on-cache-miss`, `hashFiles` key, save of an existing key (success), save of a missing path (success, no entry), `~` path, post save of `actions/cache` (also after a prefix hit, new key restorable in a later job), no post save when the job fails, primary key as prefix.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| l-co-content | 6 diffs (symlinks, environment) | MATCH | 47650136184 |
| l-co-content-iso | 6 diffs (symlinks, environment) | MATCH | 47650142158 |
| l-art-layout | 1 diff (digest, ruled out) | 1 diff (same) | 47650396694 |
| l-art-download | 7 diffs (finding 1 + noise) | 11 diffs (finding 1 + noise) | 47650404002 |
| l-cache-edge | 3 diffs (findings 2, 3) | 1 diff (finding 2) | 47650409187 |
| l-co-sparse | 14 diffs (declared gap / shared-tree design) | 14 diffs (same) | 47650689744 |
| l-co-sparse-iso | MATCH | MATCH | 47650694596 |
| l-min-art-samename | 3 diffs (finding 1) | 3 diffs (finding 1) | 47650673697 |
| l-min-cache-keycase | 2 diffs (finding 2) | 2 diffs (finding 2) | 47650678500 |
| l-min-cache-crossos | 2 diffs (finding 3) | MATCH | 47650684397 |
| l-art-layout-iso | 1 diff (digest, ruled out) | 1 diff (same) | 47657039012 |
| l-cache-edge-iso | 3 diffs (findings 2, 3) | 1 diff (finding 2) | 47657043907 |
| l-min-cache-keycase-save | 1 diff (finding 2, save side) | 1 diff (same) | 47657048767 |

Total: 13 fixtures. Full MATCH on both OSes: 1 (l-co-sparse-iso); Linux MATCH also for l-co-content, l-co-content-iso, l-min-cache-crossos.
