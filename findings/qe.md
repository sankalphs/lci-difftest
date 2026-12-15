# QE: actions/cache, cache/restore, cache/save semantics (main 138b83f2)

lci: Windows `lci` and WSL `~/.local/bin/lci` = main 138b83f2. Harness `lci_args`: `--parallel 1`.
Regression check: a 5b2d0a9 build (Windows, own `LCI_STATE_DIR`) gives the same values as main for the lookup
order and the `cache-hit` compare below; neither is a regression.

## 1. actions/cache lookup order: GitHub tries an exact match of every key before any prefix match; lci lets a prefix of `key` or of an earlier restore key win

- OS: both. lci main 138b83f2 (and 5b2d0a9).
- Entries are saved in the order shown (one job, `actions/cache/save@v4`, `path: c`). A later job restores with
  `actions/cache/restore@v4`, `path: c`, `lookup-only: true`. K is the per-leg key prefix
  (`qe-<os>-<run_id>-<attempt>`). `cache-hit` is `false` in every case on both sides.

  | case | entries (old to new) | `key` | `restore-keys` | GitHub matched | lci matched |
  |---|---|---|---|---|---|
  | t1 | `K-t1-a-1`, `K-t1-b-1`, `K-t1-c` | `K-t1-a` | `K-t1-b`, `K-t1-c` | `K-t1-c` | `K-t1-a-1` |
  | t3 | `K-t3-g`, `K-t3-f-1` | `K-t3-f` | `K-t3-g` | `K-t3-g` | `K-t3-f-1` |
  | t4 | `K-t4-j-1`, `K-t4-k` | `K-t4-x` | `K-t4-j`, `K-t4-k` | `K-t4-k` | `K-t4-j-1` |
  | c1 | `K-c1-b`, `K-c1-a-1` | `K-c1-none` | `K-c1-a`, `K-c1-b` | `K-c1-b` | `K-c1-a-1` |
  | t2 | `K-t2-d-1`, `K-t2-e-1` | `K-t2-d` | `K-t2-e` | `K-t2-d-1` | `K-t2-d-1` |
  | c2 | `K-c2-a-1`, `K-c2-b-1` | `K-c2-none` | `K-c2-a`, `K-c2-b` | `K-c2-a-1` | `K-c2-a-1` |
  | t5 | `K-t5-m-2`, `K-t5-m-1` | `K-t5-none` | `K-t5-m-` | `K-t5-m-1` | `K-t5-m-1` |
  | t6 | `K-t6-p-ab`, `K-t6-p-abc` | `K-t6-p-ab-x` | `K-t6-p-ab` | `K-t6-p-ab` | `K-t6-p-ab` |

- Expected (GitHub, both OSes): first an exact match of `key`, then an exact match of each restore key in order;
  only then a prefix match of `key`, then of each restore key in order, the newest entry within one prefix.
  t3 and c1 show that an older exact entry wins over a newer prefix entry; t2 and c2 show that the prefix phase
  goes in key order, not newest first across keys. Runs:
  https://github.com/sankalphs/lci-difftest/actions/runs/49438901675 (t1-t6; restore jobs 152183142548 ubuntu,
  152183142517 windows), https://github.com/sankalphs/lci-difftest/actions/runs/49439903686 (c1, c2; restore jobs
  152186438153 ubuntu, 152186438079 windows), and the probe run
  https://github.com/sankalphs/lci-difftest/actions/runs/49438551487 (marker `r_pq`: `key: K-pq`,
  `restore-keys: K-alt`, entries `K-pq-1` and `K-alt`; GitHub `K-alt`, lci `K-pq-1`).
- Actual (lci, both OSes): exact `key`; then for each of `key` and the restore keys in order: the exact entry of
  that restore key, then its newest prefix entry. A prefix of `key` (t1, t3) or of an earlier restore key (t4,
  c1) wins over an exact match of a later key.
- Note: the GitHub docs ("Cache key matching") give lci's order (exact `key`, prefix of `key`, then restore keys),
  but the cache service behaves as above on both runner OSes. ADR 0082/0095 describe lci's order as GitHub's
  ("as GitHub does"), so this is not a documented gap.
- Effect: lci restores another entry than GitHub (other files, other `cache-matched-key`), with no warning. A
  workflow that lists a broad prefix first and an exact fallback key later gets the broad prefix match in lci.
- Minimal fixture: `qe-min-order2` (c1, c2); `qe-min-order` has t1-t6.
- Repro: `python harness/difftest.py all qe-min-order2` (no extra lci flags; one run).
- Minimal workflow (two jobs, matrix ubuntu-latest/windows-latest):

```yaml
  save:
    steps:
      - run: mkdir -p c && echo a > c/a.txt
      - {uses: actions/cache/save@v4, with: {key: "${{ env.K }}-c1-b", path: c}}
      - {uses: actions/cache/save@v4, with: {key: "${{ env.K }}-c1-a-1", path: c}}
  restore:
    needs: save
    steps:
      - id: c1
        uses: actions/cache/restore@v4
        with:
          key: ${{ env.K }}-c1-none
          restore-keys: |
            ${{ env.K }}-c1-a
            ${{ env.K }}-c1-b
          path: c
          lookup-only: true
      - run: echo "${{ steps.c1.outputs.cache-matched-key }}"   # GitHub ...-c1-b, lci ...-c1-a-1
```

- Likely cause: `findIn`, internal/shims/cache.go:85-111 (one loop over `[key] + restore` that does exact and
  prefix per key). Fix: a first loop for exact matches of all keys, a second loop for prefixes of all keys.
- Duplicates: none open. Related closed Sathvikar01/lci#139 (exact restore key over a newer prefix of the same
  restore key; t6 matches) and Sathvikar01/lci#89 (added the prefix match of `key`).
- Severity: medium (wrong cache content restored, silent).

## 2. actions/cache `cache-hit` compares keys with Go `EqualFold`, not `localeCompare` at accent strength: Unicode width, NFD and ignorable differences hit on GitHub

- OS: both. lci main 138b83f2 (and 5b2d0a9).
- actions/cache `isExactKeyMatch` is `cacheKey.localeCompare(key, undefined, {sensitivity: "accent"}) === 0`. It
  sets `cache-hit` and decides whether the post step of actions/cache saves. lci uses
  `exact || strings.EqualFold(e.key, key)` (internal/shims/cache.go:920).
- Case: an entry is saved, then a restore with a restore-key prefix finds it; the stored key differs from `key`
  only as shown (escapes as in a YAML double-quoted string):

  | stored key / `key` | GitHub `cache-hit` | lci `cache-hit` |
  |---|---|---|
  | `K-fw-a` / `K-fw-ａ` (full-width a) | `true` | `false` |
  | `K-nfd-é` / `K-nfd-é` (NFC vs NFD) | `true` | `false` |
  | `K-zw-x​` / `K-zw-x` (zero-width space) | `true` | `false` |
  | `K-lig-fi` / `K-lig-ﬁ` (ligature) | `true` | `false` |
  | `K-ls-s` / `K-ls-ſ` (long s) | `false` | `true` |

- Expected (GitHub): the actions/cache post step logs `Cache hit occurred on the primary key K-fw-ａ, not saving
  cache.`; a later job misses `K-fw-ａ` (`fw_post_saved=false`). For long s, `cache-hit` is `false` and the
  post step saves `K-ls-ſ` (`ls_post_saved=true`). Runs:
  https://github.com/sankalphs/lci-difftest/actions/runs/49439477558 (minimal, both directions),
  https://github.com/sankalphs/lci-difftest/actions/runs/49438890034 (full-width only),
  https://github.com/sankalphs/lci-difftest/actions/runs/49438551487 (probe: `r_fw`, `r_nfd`, `r_zw`, `r_lig`,
  `c_lp`, `a_lp`).
- Actual (lci, both OSes): `fw_hit=false`, the post step saves `K-fw-ａ` (`fw_post_saved=true`);
  `ls_hit=true`, no save (`ls_post_saved=false`). Steps gated on `cache-hit != 'true'` run on one side only.
- Minimal fixture: `qe-min-lockey2`.
- Repro: `python harness/difftest.py all qe-min-lockey2` (no extra lci flags).
- Minimal workflow (three jobs, matrix ubuntu-latest/windows-latest):

```yaml
  save:
    steps:
      - run: mkdir -p c && echo a > c/a.txt
      - {uses: actions/cache/save@v4, with: {key: "${{ env.K }}-fw-a", path: c}}
  use:
    needs: save
    steps:
      - id: fw
        uses: actions/cache@v4
        with: {key: "${{ env.K }}-fw-ａ", restore-keys: "${{ env.K }}-fw-", path: c}
      - run: echo "${{ steps.fw.outputs.cache-hit }}"   # GitHub true, lci false (lci post saves)
```

- Likely cause: internal/shims/cache.go:920. Fix idea: Unicode collation at secondary strength
  (`golang.org/x/text/collate` with `collate.IgnoreCase` and `collate.IgnoreWidth`), or NFC/NFKC-normalize, drop
  default-ignorable code points and compare with case folding; long s must stay different from s.
- Duplicates: none on sankalphs/lci. Related closed Sathvikar01/lci#226 (case-only difference; fixed with EqualFold).
- Severity: low (keys that differ only in width, normalization or ignorable characters).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| qe-cache1 (probe, run 49438551487) | 9 diffs: lookup order, `cache-hit` compare, #322 comment | 7 diffs: lookup order, `cache-hit` compare |
| qe-min-lockey (run 49438890034) | 2 diffs (`cache-hit` compare) | 2 diffs (`cache-hit` compare) |
| qe-min-lockey2 (run 49439477558) | 4 diffs (`cache-hit` compare) | 4 diffs (`cache-hit` compare) |
| qe-min-order (run 49438901675) | 3 diffs (lookup order) | 3 diffs (lookup order) |
| qe-min-order2 (run 49439903686) | 1 diff, c1 (lookup order) | 1 diff, c1 (lookup order) |
| qe-min-xopost (run 49438912149) | 2 diffs (#322 comment) | MATCH |

## Comment candidates

- **#322** (checked on main 138b83f2): the post step of actions/cache reads `path:` again (fixed), but it still
  takes `enableCrossOsArchive` from the main step. GitHub's save step reads the input at post time
  (`getInputAsBool` in saveImpl). Fixture `qe-min-xopost`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49438912149: `actions/cache@v4` with
  `enableCrossOsArchive: ${{ env.QE_X }}` misses (QE_X unset); a later step writes `QE_X=true` to `GITHUB_ENV`; a
  later job on windows-latest restores the key with `lookup-only: true`. GitHub: without the flag `cache-hit` is
  `''`, with `enableCrossOsArchive: true` it is `true` (the post step saved a cross-OS entry). lci on Windows:
  `true` and `''` (saved with the windows-only version of main-step time). Linux matches (the flag changes nothing
  there). Cause: internal/shims/cache.go:832 computes `windowsOnly` once; the post closure (cache.go:884-896)
  reads only `in["path"]` again. (5b2d0a9 gave `true`/`true`, as #87 was not fixed then.)

## Notes

- Free commit memory before runs: 19.8, 19.2, 18.0 (5b2d0a9 run), 18.3, 17.0 GB. No waits.
- The 5b2d0a9 check ran only on Windows (`findIn` and the `cache-hit` compare are OS-neutral code).
- Node (ICU) `localeCompare` at accent strength also treats as equal: superscript `x²`/`x2`, soft hyphen,
  Kelvin sign/`k` (Go EqualFold also equal); `ß`/`ss` and `İ`/`i` are different in both. Only the five table
  cases ran on GitHub.
- The first harness fetch got an empty GitHub log for the Windows restore job of qe-min-order2 (job 152186438079);
  `difftest.py gh` + `compare` again gave c1/c2 as on Linux (the report is current).
- 5b2d0a9 source has the same `exact || strings.EqualFold(e.key, key)` (cache.go:697), so the long-s case is not a
  regression either.

## Checked and matching

(qe-cache1 run 49438551487, both OSes unless noted)
- `key` prefix match with no restore keys: `key: K-pk-x` restores `K-pk-x-1`, `cache-hit=false`.
- Exact restore key over a newer prefix of the same restore key (`K-ex-ab` over `K-ex-abc`).
- Prefix phase in key order (c2, t2) and newest within one prefix (t5).
- `lookup-only: true` with a restore-key prefix hit: `false`, matched key set, no files.
- `fail-on-cache-miss: true` with a restore-key prefix hit: step passes, `false`.
- A restore key of 260 x `é` (at most 512 UTF-16 units, over 512 UTF-8 bytes) beside an existing exact `key`:
  exact hit on both (GitHub's service does not refuse the long restore key).
- A key with an inner newline (YAML `"...-nl\nx"`): save and exact restore pass on both.
- `path: $QE/f.txt` with env `QE=sub`: `$QE` is literal on both (the `$QE` dir is saved and restored, `sub/f.txt` not).
- 12 `actions/cache/save` steps with Unicode, zero-width and newline keys: all `success`.
- actions/cache with `enableCrossOsArchive: ${{ env.QE_X }}` (unset): miss, `cache-hit` `''`.

## Ruled out

- Cache scope across branches with `--actions-cache persist`: covered before (sr round; ADR 0095 rule matches GitHub).
- `save-always`, `lookup-only`/`fail-on-cache-miss` values, comma and over-512 keys, save of an existing key,
  save in a failed job, two legs saving one key, restore in the same job after save, path text and order in the
  version: covered by earlier rounds and not repeated.
- Unverified (not run): actions/cache `getInputAsArray` turns a restore-key line `! x` into `!x` (same root as
  #685); such keys would not start with `qe-`.
