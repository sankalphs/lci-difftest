# TL: actions/checkout@v4/@v5 inputs not covered before (lci 5b2d0a9)

Build: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL). Driver: `python findings/tl_tool.py all <fixture>` (one lci run at a
time, private `LCI_STATE_DIR`/`LCI_ACTIONS_DIR` under `%TEMP%\tl-*` and `/tmp/tl-*`, memory check). Fixtures run
with `--isolate --parallel 1` in `lci_args`: the shared workspace runs no git in the checkout shim (ADR 0040), so
these inputs act only in an isolated leg (`--isolate`, `--hosted`, and `lci push` by default, ADR 0109).

## 1. --isolate: checkout `sparse-checkout` lines starting with `-` go after `--`; actions/checkout passes them as git options (`--no-cone` = non-cone, `-dir` fails) (false green)

- OS: both (Windows host and WSL Linux), `--isolate`. lci `0.0.0-dev+5b2d0a9`.
- GitHub runs: tl-sparse https://github.com/sankalphs/lci-difftest/actions/runs/48282176998 (jobs `dashopt`, `dashdir`);
  minimal tl-min-sparsedash https://github.com/sankalphs/lci-difftest/actions/runs/48282628976
  (`dashdir` fails at checkout, `noconeline` fails at `test -f README.txt`; lci passes both on Windows and WSL; `ok` matches).
- actions/checkout (v4 and v5, `src/git-command-manager.ts` `sparseCheckout`) runs
  `git sparse-checkout set <patterns...>` with no `--`. A pattern line that starts with `-` is a git option:
  - `sparse-checkout: "--no-cone\nsrc"`: GitHub runs `git sparse-checkout set --no-cone src`. The checkout is
    non-cone with the one pattern `src`: files `src/a.txt,src/lib/b.txt,x/src/n.txt` (no root files),
    `core.sparseCheckoutCone=false`, `git sparse-checkout list` = `src`.
  - `sparse-checkout: "src\n-dash"`: GitHub runs `git sparse-checkout set src -dash`:
    `error: unknown switch 'd'`, exit 129, the checkout step fails (job fails).
- Actual (lci): `internal/shims/fresh.go:487` (5b2d0a9; main `fresh.go:963`) `sparseCheckout` runs `git sparse-checkout set -- <patterns>`. Each line is a
  directory: `--no-cone` gives a cone checkout with dirs `--no-cone` and `src` (root files `README.txt` etc. present,
  `x/src/n.txt` absent, `core.sparseCheckoutCone=true`, list `--no-cone,src`). `-dash` checks out the directory `-dash`;
  the step passes (false green).
- Minimal fixture: `fixtures/tl-min-sparsedash` (`.github/workflows/m.yml`):

```yaml
jobs:
  dashdir:
    runs-on: ${{ matrix.os }}
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    steps:
      - uses: actions/checkout@v4
        with:
          sparse-checkout: |
            src
            -dash
  noconeline:
    runs-on: ${{ matrix.os }}
    strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
    steps:
      - uses: actions/checkout@v5
        with:
          sparse-checkout: |
            --no-cone
            src
      - run: test -f README.txt   # GitHub: absent (non-cone `src`), lci: present
```

- Repro: `lci run --json --isolate` in a clone of branch `fx/tl-min-sparsedash`. Expected: `dashdir` and `noconeline`
  fail (as on GitHub). Actual: both pass.
- Main 4e2d132b: still has it (`git show 4e2d132b:internal/shims/fresh.go`, `sparseCheckout`:
  `run(append([]string{"sparse-checkout", "set", "--"}, patterns...)...)`).
- Severity: low. A real directory name that starts with `-` is rare; a `--no-cone` line is a known way to get
  non-cone patterns with cone-mode input. Fix: drop the `--` (pass the lines as actions/checkout does).
- Duplicates: none (`sparse` on sankalphs/lci: #452, #453, #454, #596, #147, #221; Sathvikar01/lci#914, Sathvikar01/lci#877).
  #452 is the cone-mode input value, not the pattern lines.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| tl-sparse (`--isolate`) | 9 marker diffs: finding 1 (5), #147 (2), #453 (1), cosmetic (1) | same 9 |
| tl-min-sparsedash (`--isolate`) | 2 job diffs: finding 1 | same 2 |

## Comment candidates

(none: see Notes for the #147 residual)

## Notes

- git-lfs: the Windows host has git-lfs 3.7.1; WSL has no git-lfs (host environment). LFS was not run again
  (XU, YV, #287; `lfs: true` in an isolated leg is the documented note of ADR 0082).
- `filter: nope:1` (tl-sparse `badfilt`): GitHub fails the fetch (`fatal: invalid filter-spec 'nope:1'`, 3 tries); lci
  passes on both OSes. On 5b2d0a9 this is #147 (filter ignored). #147 closed 2026-12-08 (after the build), so it is
  not proposed as a comment. By code reading, main 4e2d132b still passes: `fresh.go` only writes
  `remote.origin.partialclonefilter=<filter>` with `git config` (any text) and fetches without `--filter`.
  The orchestrator may want this on #147.
- Memory was 2375 MB and 3408 MB free before the two runs (no waits). WSL ran for both fixtures.
- Left behind: branches fx/tl-sparse, fx/tl-min-sparsedash (finding 1 repro); fixture folders `fixtures/tl-*`,
  `out/tl-*` (git-ignored, ~1.1 MB), `findings/out_tl_{1,2}.log`, `findings/tl_tool.py`. No `fxtag-tl-*` tag was made.
  Deleted: `%TEMP%\tl-work` (18 MB, clones), `%TEMP%\tl-state`, `%TEMP%\tl-src` (actions/checkout sources), the 12
  `%TEMP%\lci-slots` entries of these runs (HEAD c4207332 / 647e7a73). WSL had no `/tmp/tl-*` or TL slots left.
- `filter: tree:0` with `sparse-checkout`: GitHub `partialclonefilter=tree:0`, lci `blob:none` (#147; main uses the
  `filter:` value).

## Checked and matching

- tl-sparse (`--isolate`, both OSes), same as GitHub:
  - a whitespace-only line inside `sparse-checkout` (`"src\n   \ndocs"`): GitHub passes `''` to
    `git sparse-checkout set` (getMultilineInput filters empty lines before the trim), lci drops it; git ignores the empty
    pattern, so files and `sparse-checkout list` match.
  - non-cone with negative patterns (`/*`, `!/docs/`, `!/app/drop.txt`): files, list, skip-worktree count, config names.
  - `sparse-checkout: src` with `fetch-depth: 0`: files, not shallow, branch, `git cat-file -p HEAD:<file outside cone>`,
    `ls-files` count, skip-worktree count, status, upstream, config names.
  - two checkouts into `path: a` and `path: b` (b sparse) and no root checkout: the root is no git work tree, root
    entries `a,b`, branch of a, files of b, config names of a and b; a root checkout after them removes `a`, `b` and
    a junk file, status clean.
  - `fetch-depth: 0`, `show-progress: false`, `set-safe-directory: false` on v5: config names (the `cfg` filter drops gc.auto, http.*extraheader,
    core.symlinks, core.ignorecase, core.autocrlf, core.eol, core.longpaths, core.fscache), branch, `core.sparseCheckout` unset.

## Ruled out

- `neg.lines` 4 vs 3: actions/checkout appends `"\n" + patterns + "\n"` to `.git/info/sparse-checkout` (leading empty
  line); lci 5b2d0a9 writes the patterns only. No effect on matching. Root #453 (append); main appends `"\n..."`.
- `plain.cfgworktree`: GitHub has `.git/config.worktree` after a non-sparse checkout (`git sparse-checkout disable`
  writes it, then actions/checkout unsets `extensions.worktreeConfig`); lci makes no such file. Not read by git while
  the extension is off; same root as #454. Not reported.
- Not repeated (covered by VV, WK, YH, YV, XU, UQ and filed issues): `fetch-tags` with `fetch-depth: 1` (#121),
  `path:` with `..` / absolute (YH), other `repository:` (gap, ADR 0040), `ref: refs/pull/N/merge` (ADR 0086),
  `clean: false` (YH line 203, XU line 32, YV line 172, VV, #541), `set-safe-directory` (YH line 206), `persist-credentials` (#450), `show-progress` (log only),
  `github-server-url` (#340), outputs `ref`/`commit` (#67, #596), submodules with relative URLs (VV; gc.auto in
  submodules is a #69 comment), config names (#69, #454), LFS (XU lines 42 and 99, YV line 160, #287; not run here).
