# VF: file fidelity through the cache, artifact and checkout shims

lci 0.0.0-dev+5b2d0a9 (Windows host and WSL Ubuntu-26.04). Source lines below are from lci main 42337d37 (all six
findings still hold there by code reading; main has #325/#328 fixes, which do not cover these cases).

Repro for every finding: `git clone -b fx/<fixture> https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache --parallel 1`, or `python harness/difftest.py all <fixture>` in lci-difftest.

Fixtures share three helpers: `mk.py` (tree with fixed bytes, modes, mtimes `1600000000.123456789`),
`man.py` (one `DIFF::m.<label>.<id>=<path>|<type size sha256 mode nlink mtime_ns>` line per path; `many/` is one
digest line), `fsops.py` (remove with `\\?\` paths, links and junctions not followed).

## 1. actions/cache restore fails when an empty directory is where the entry has a file; GitHub (tar) replaces the directory with the file

- OS: both. Severity: medium (false red: a stale empty directory, for example from an earlier job in the shared workspace).
- GitHub: run https://github.com/sankalphs/lci-difftest/actions/runs/48081446111 (jobs 147530384939 ubuntu,
  147530385083 windows): `restore=success|true`, `t=file:new`. Also vf-cache `over_o2` (run 48080282661).
- lci: restore step fails, `restore=failure|`, `t=dir`.
  WSL/Windows: `##[error]restore cache vf-o2-...: open <workspace>/o2/t: is a directory`.
- Minimal fixture `fixtures/vf-min-cache-emptydir`:
  ```yaml
  on: push
  jobs:
    save:
      runs-on: ubuntu-latest
      steps:
        - run: mkdir -p out && echo new > out/t
        - uses: actions/cache/save@v4
          with: {path: out, key: 'k-${{ github.sha }}'}
    check:
      needs: save
      runs-on: ubuntu-latest
      steps:
        - run: rm -rf out && mkdir -p out/t          # empty dir where the entry has a file
        - uses: actions/cache/restore@v4               # GitHub: success, cache-hit true, out/t is the file
          with: {path: out, key: 'k-${{ github.sha }}'}  # lci: step fails "open .../out/t: is a directory"
  ```
- Repro: `git clone -b fx/vf-min-cache-emptydir https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache --parallel 1`.
- Likely cause: `internal/shims/cache_archive.go:518-549` `writeRestored`: an existing directory at `dst` is not
  removed; `os.OpenFile` fails. GNU tar removes an empty directory (rmdir) before it extracts a file. A non-empty
  directory makes tar fail too (finding 2).
- Duplicates: #328 (closed) is the reverse type change (a file where the entry has a directory, fixed by 20f58331);
  this case is not covered by that fix. Could be a comment on #328. Searches "is a directory", "empty directory cache": none.

## 2. (documented, ADR 0102) actions/cache restore errors fail the step; GitHub warns "Failed to restore", treats it as a miss and goes on

- OS: both. Severity: medium (false red; the GitHub job passes and rebuilds).
- GitHub: run https://github.com/sankalphs/lci-difftest/actions/runs/48081453206 (jobs 147530406586 ubuntu,
  147530406511 windows): restore step success with
  `##[warning]Failed to restore: "/usr/bin/tar" failed with error: The process '/usr/bin/tar' failed with exit code 2`
  (`/usr/bin/tar: out/t: Cannot open: File exists`; Windows: `C:\Program Files\Git\usr\bin\tar.exe ... exit code 2`),
  `cache-hit` empty, the next step `build on a miss` runs, job success.
- lci: the restore step fails (`open .../out/t: is a directory`), the next step is `skip:previous-failure`, job failure.
  Same in vf-cache `over_o1` (file over a non-empty dir) and `over_o4` (Linux: link over a non-empty dir; GitHub
  `Cannot create symlink to 'tt': File exists`, warning, miss, and the other members are already extracted).
- Minimal fixture `fixtures/vf-min-cache-restorefail`: as finding 1, but `mkdir -p out/t && echo keep > out/t/keep`
  and no `continue-on-error`; a later step prints `DIFF::after=ran` on GitHub only.
- Likely cause: `internal/shims/cache.go:854-856`: an error of `c.Caches.restore` returns as a step error. The
  toolkit `restoreCache` catches every non-validation error and warns (`Failed to restore: ...`). ADR 0102 names the
  difference ("A failed restore still fails the step. actions/cache logs a warning and continues as a miss; that
  difference is older than this ADR"), but no issue tracks it and no ADR decides it.
- Duplicates: searched "Failed to restore", "restore warning miss", "cache restore fails step" on both repos: none
  (Sathvikar01/lci#693 is the save side, fixed).

## 3. (low, Linux) actions/cache restore ignores the umask: group/other write bits come back; GitHub's tar (non-root) applies umask 022

- GitHub: run https://github.com/sankalphs/lci-difftest/actions/runs/48081465806 (job 147530444106):
  `restored=m600=600 m644=644 m664=644 m666=644 m775=755 m777=755`.
- lci WSL: `restored=m600=600 m644=644 m664=664 m666=666 m775=775 m777=777` (umask is `0022` on both sides).
- Minimal fixture `fixtures/vf-min-cache-modes`: save files with `chmod 664/666/775/777`, restore in the next job,
  `stat -c '%n=%a'`.
- Likely cause: `internal/shims/cache_archive.go:552-567` `fillRestored` does `out.Chmod(mode)` with the saved mode;
  GNU tar as non-root extracts with `--no-same-permissions` (mode & ~umask). ADR 0094 says members keep "the mode
  ... as tar does"; tar as non-root does not keep the group/other write bits. On main, ac43a287 (#325) also sets
  directory members to the saved mode with `os.Chmod`, so a `775` directory comes back `775` (GitHub `755`); not run.
- Duplicates: #325 (directory modes lost, the opposite direction). Search "umask": none.

## 4. (low) actions/cache rounds mtimes to the nearest second; GitHub keeps sub-second mtimes, so `make` may skip a rebuild

- OS: both. GitHub: run https://github.com/sankalphs/lci-difftest/actions/runs/48081473505 (jobs 147530480484
  ubuntu, 147530480382 windows): `restored=1600000000.600000000`, `make=rebuild`.
- lci: `restored=1600000001.000000000` (rounded up), `make=up-to-date`: a source changed at `.9` looks older than the
  restored output saved at `.6`. In vf-cache every file is `...000000000` and every directory `.5` becomes `+1 s`.
- Minimal fixture `fixtures/vf-min-cache-mtime`: `touch -d '... 40.6'` out/gen.txt, save; next job: src.txt at `40.9`,
  restore, `[ src.txt -nt out/gen.txt ]`.
- Also (Linux): restored symlinks get the restore time, not the saved one: vf-cache `x/ln_dir`, `x/ln_up`, ... GitHub
  `t=1600000200250000000`, lci `t=now` (19 link lines). GNU tar sets link times with `lutimes`; lci sets no time on
  links (`makeLink`).
- Likely cause: `internal/shims/cache_archive.go:174` `archiveHeader` builds a `tar.Header` with no `Format`; Go's
  `tar.Writer` then rounds `ModTime` to the nearest second (USTAR). actions/cache runs tar with `--posix` (PAX), which
  keeps sub-second times. Fix idea: `Format: tar.FormatPAX` (or keep nanoseconds in PAXRecords).
- ADR 0094 says members keep "the modification time (in seconds), as tar does"; tar `--posix` keeps sub-second
  times, so the ADR's premise does not hold. Duplicates: "mtime", "sub-second", "nanosecond": none.

## 5. (low, Windows) actions/cache save leaves out a directory junction; GitHub's tar stores it as a link and restores it

- GitHub: run https://github.com/sankalphs/lci-difftest/actions/runs/48081483033 (job 147530612960):
  `jo=jn:symlink:True sub:dir:True` (the restored `jn` is a symlink to `\\?\D:\a\...\jo\sub`).
  vf-cache: `x/jn_dir`, `x/jn_out`, `x/jn_broken`, `xc/jn_loop`, `xc/sub/jn_parent` all restored as links.
- lci: `jo=sub:dir:True` (no `jn`), no warning.
- Minimal fixture `fixtures/vf-min-win-names` (job `check`, marker `jo`): `_winapi.CreateJunction(jo/sub, jo/jn)`,
  save `jo`, restore in the next job.
- Likely cause: `internal/shims/cache_archive.go:169-189` `archiveHeader`: Go reports a junction as
  `fs.ModeIrregular`; the `default` case returns nil, so the member is dropped at save time. (A link member could not
  be restored on this host anyway: no symlink right, `makeLink` leaves it out; that part is environment.)
- Duplicates: Sathvikar01/lci#303 (closed; artifact upload failed on a junction), #274/#275/#380 (hashFiles): none for cache.

## 6. (low, Windows) Names that end in a dot or a space: actions/cache save and upload-artifact fail; GitHub saves, uploads and restores them

- GitHub: run https://github.com/sankalphs/lci-difftest/actions/runs/48081483033 (jobs 147530422230,
  147530612960): `save=success|success`, `restore=success|true|success`, `tr` and `dl` =
  `'dir.' 'dir./in.txt' 'dot.' 'plain.txt' 'sp '`.
- lci: `save=failure|failure`; cache save `open ...\tr\dir.: The system cannot find the file specified.`, upload
  `GetFileAttributesEx ...\at\dir.: The system cannot find the file specified.`; nothing to restore or download.
- Minimal fixture `fixtures/vf-min-win-names` (files made with `\\?\` paths: `tr/dot.`, `tr/sp `, `tr/dir./in.txt`).
- Likely cause: Win32 path normalization strips a trailing dot/space unless the path has the `\\?\` prefix; Go only
  adds it for long paths. GitHub's tar (MSYS) and Node (libuv) keep the names. Rare in practice (such names come from
  Linux-made archives or tools that use `\\?\`).
- Duplicates: "trailing dot": none (#267 is about artifact names, not file names).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| vf-cache (cache: 5 roots same/next job, 8 restore-over cases) | findings 2, 4, 5, 6 (+1 via o2) | findings 1, 2, 3, 4 | 48080282661 |
| vf-art (upload/download v4: hidden, globs, `!`, links, cycles, long path, trailing names, merge-multiple, pattern, over existing) | finding 6 only | MATCH (except `ln_abs` -> `/etc/hostname`, host content) | 48080322852 |
| vf-min-cache-emptydir | finding 1 | finding 1 | 48081446111 |
| vf-min-cache-restorefail | finding 2 | finding 2 | 48081453206 |
| vf-min-cache-modes | (no Windows job) | finding 3 | 48081465806 |
| vf-min-cache-mtime | finding 4 | finding 4 | 48081473505 |
| vf-min-win-names | findings 5, 6 | (no Linux job) | 48081483033 |

Total: 7 fixtures. Full MATCH: vf-art on Linux.

## Comment candidates

- **#328** (closed): finding 1 is the reverse type change (an empty directory where the entry has a file). Can be a
  comment instead of a new issue if the orchestrator prefers.
- **#325** (closed): finding 3 on main: ac43a287 sets directory members to the saved mode without the umask
  (`775` stays `775`; GitHub tar gives `755`).

## Notes

- GitHub windows-latest actions/cache uses `C:\Program Files\Git\usr\bin\tar.exe` (GNU tar, MSYS), which keeps
  100 ns mtimes and stores junctions as symlinks.
- Restore-over cases that match (vf-cache `over`): read-only file replaced (o6), link to an outside file replaced,
  victim untouched (o3), link to an outside dir replaced by a dir, victim untouched (o5), file replaced by a link (o9),
  Windows junction to an outside dir replaced by a dir, victim untouched (o11).
- `many/` digests differ in vf-cache only by the mtimes (finding 4): the same tree with every mtime set to
  `1600000000 s` gives lci's digests (`09ef6ef6c7da` Windows, `a8e34496480a` WSL), so count, names, sizes, hashes and
  modes match.

## Checked and matching

- Cache (both OSes, same job and next job), apart from findings 3-6: bytes and sizes of empty, CRLF/lone CR, binary,
  50 MiB random file, 2000 small files; empty dirs and nested empty dirs; hidden files and dirs; a `.git` dir, a
  `.gitignore` and a `.git` file inside the path (all kept, not ignored); names with space, `#`, `%41`, `[a]`, `'`,
  `+&`, `;=`, `~`, ` -`, `{}`, `!`, NFC and NFD `café` side by side, `dir é/`, CJK dir + emoji file; modes 600/640/644/
  700/755 and 444 (Windows read-only attribute); Linux links: to file, to dir, to `../` file and dir outside the path,
  absolute, broken, `.` loop, self loop, `..` from a subdir (all kept as links with their targets); a 290-char
  relative path (Windows and Linux).
- Artifacts v4 (both OSes): `include-hidden-files` true/false (hidden files, `.hdir`, `.git` dir dropped/kept),
  `.git` dir upload with hidden on, glob + `!` excludes + re-include (`a/names/*#*`, `br?a?c.txt`), 2000 files,
  unicode NFC/NFD names, Linux links followed (file, dir, outside dir), broken link and link cycles left out, Windows
  junctions followed (dir, outside dir) and junction cycles/broken junction left out, 290-char path (Windows),
  same-job download, next-job download, `pattern` + `merge-multiple` true/false, download over an existing dir where
  the artifact has a file (fails on both), download into a dir through a Linux link / Windows junction (writes into
  the target on both).
- Checkout: not rerun. Covered earlier: exec bit, symlinks, eol/text/binary, `export-ignore`, NFC/NFD (L, WU, XU, YV);
  `submodules: true`/`recursive` with a nested submodule (U `u-sub-iso`, MATCH); shared-mode submodules are the
  ADR 0040 gap. LFS not run (XU #287, no WSL git-lfs).

## Ruled out

- `ln_abs` (link to `/etc/hostname`) in artifacts: followed on both; content is the host name (environment).
- Windows junctions not restored as links in lci: the host has no symlink right (environment). Only the save-side drop
  is reported (finding 5).
- FIFOs/devices in a cache path: left out by design (ADR 0094); not run.
- Hard links: #492/#493.

## Host side effects and cleanup

- GitHub caches: 30 made (two `vf-c-*` entries of about 52 MB, the rest under 1 KB); all deleted, 0 left.
- GitHub artifacts: 20 made (runs 48080322852, 48081483033; small, no 50 MB file); all deleted, 0 left.
- Pushed branches (kept, with their runs): `fx/vf-cache`, `fx/vf-art`, `fx/vf-min-cache-emptydir`,
  `fx/vf-min-cache-restorefail`, `fx/vf-min-cache-modes`, `fx/vf-min-cache-mtime`, `fx/vf-min-win-names`.
- lci cache/artifact stores: only the per-run stores in each clone's `.git/lci` (default `--actions-cache run`);
  removed with the clones (`%TEMP%/lci-difftest-work/fx_vf-*` 7, WSL `~/difftest-work/fx_vf-*` 7). No long-path or
  trailing-dot files were left (checked with extended-length paths). No `--isolate` runs, so no lci-slots entries.
- Scratch dirs removed. Nothing written under `~`; no host config changed.
- Not committed: `fixtures/vf-*`, `findings/vf.md`, `findings/out_vf_1.log`, `findings/out_vf_2.log`.
