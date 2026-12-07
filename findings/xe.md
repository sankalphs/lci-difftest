# XE: lci in WSL with the repository on a Windows drive (/mnt/<d>, drvfs over 9p)

lci version: Windows and WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (5b2d0a9).
WSL: Ubuntu-26.04, git 2.53.0, drvfs mounted `9p (aname=drvfs, ... no metadata option)` (default WSL).

Helpers (new, XE only):
- `harness/xe_mnt.py`: `all` = publish (+ `xe_files` index-only names, `xe_no_win`), win, linux (ext4,
  as difftest), **mnt** (same `local.py`, `DIFFTEST_WORK` on `/mnt/c/...`), gh, compare.
  `mnt-args <label> <lci args> -- <fixture>` adds a labelled /mnt leg. Reports `out/<name>/<label>/report.md`.
- `harness/xe_guard.py <fixture>`: 3 clones (ext4 by WSL git, /mnt by WSL git, /mnt by Git for Windows with
  system `core.autocrlf=true`), `lci run --json` twice (cache), `lci status --json --local`, then a
  Windows-side `git status` and WSL `lci status` again. Never push/post. Writes `out/<name>/xe-guard.json`.

Wall times (notes only): xe-fs ext4 0.4 s, /mnt 3.5 s; xe-names ext4 0.2 s, /mnt 3.9 s; xe-crlf 0.1 s vs 1.5 s.

## Fixtures

| fixture | windows | linux (ext4, harness) | linux /mnt shared | linux /mnt `--isolate` |
|---|---|---|---|---|
| xe-fs | 6 diffs (host `core.symlinks=false`: links are text files; not triaged, off topic) | MATCH | 13 diffs (modes 777, chmod no-op, `noexec` green) | MATCH |
| xe-crlf | MATCH | MATCH | MATCH | - |
| xe-names (ubuntu only, index-only names) | - (Windows cannot check out) | MATCH | 5 diffs (case collision) | MATCH |
| xe-min-noexec | MATCH | MATCH | 4 diffs (false green) | - |
| xe-min-crosslock | MATCH | MATCH | MATCH (legs run apart) | - |

GitHub runs: xe-fs https://github.com/sankalphs/lci-difftest/actions/runs/47735172911 ,
xe-crlf https://github.com/sankalphs/lci-difftest/actions/runs/47735176984 ,
xe-names https://github.com/sankalphs/lci-difftest/actions/runs/47735185089 ,
xe-min-noexec https://github.com/sankalphs/lci-difftest/actions/runs/47736283527 ,
xe-min-crosslock https://github.com/sankalphs/lci-difftest/actions/runs/47736288533 .

Extra scenarios (`harness/xe_guard.py`, out/xe-crlf/xe-guard.json, out/xe-fs/xe-guard.json, and manual runs):
3 clones per fixture (ext4 by WSL git, /mnt by WSL git, /mnt by Git for Windows), shared and `--isolate`.

## Finding XE-1: WSL with the repository on /mnt (drvfs): a 100644 script run as ./x.sh passes with no warning; GitHub fails with 126

- OS: linux (WSL2, repository on a Windows drive). lci 5b2d0a9 (`lci 0.0.0-20261206211229-5b2d0a9df5d2`).
- Worth an issue: yes, as an enhancement. The 777 modes are an Environment limit of drvfs; the lci part is the
  missing warning (false green of `lci run`), which lci already gives for the same mistake on a Windows host.

Minimal workflow (`fixtures/xe-min-noexec`, `build.sh` committed as 100644):

```yaml
name: XE min noexec
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: ./build.sh
  ok:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ok=1"
```

Steps (WSL):

```sh
git clone --branch fx/xe-min-noexec https://github.com/sankalphs/lci-difftest.git /mnt/c/tmp/noexec   # any /mnt/<d> path
cd /mnt/c/tmp/noexec && git config core.filemode   # false: git found no mode support on drvfs
lci run --json --os-policy strict                  # ok: true, result.warnings: []
# same clone under ~ (ext4): build fails, exit 126 (as GitHub)
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47736283527): `build` fails,
  `./build.sh: Permission denied`, exit 126. lci on an ext4 clone: same.
- Actual (lci in WSL, /mnt clone by WSL git): `build` success, `DIFF::script=ran`, `ok: true`, `warnings: []`.
- Same cause, more diffs (xe-fs on /mnt): every file is mode 777 (`test -x data.txt` = y), `chmod -x` in a step
  does nothing, `git status` after `chmod` shows 0 changes (GitHub 2), files restored from actions/cache and
  download-artifact are 777 (GitHub 755/644). A clone by Git for Windows used from WSL also has
  `core.symlinks=false`: committed symlinks are text files holding the target (`cat link.txt` = `target.txt`,
  `hashFiles` differs), the tree is clean, no warning (gn-fs scenario). `core.ignorecase=true` on drvfs: of
  `Case.txt` and `case.txt` only one file exists (xe-names; the tree is dirty, so the guard refuses).
- Contrast: Windows lci on the same commit (ubuntu-latest substituted) warns:
  `fs.yml/noexec runs ./noexec.sh, but git stores noexec.sh without the exec bit (mode 100644); a Linux runner fails with Permission denied. Fix: git update-index --chmod=+x noexec.sh`.
- Not affected: `--isolate` legs (slots in `/tmp`, ext4) match GitHub for xe-fs and xe-names on /mnt, and also
  fix the symlinks of the Git for Windows clone. Without `--no-cache` too: on the /mnt clone of xe-min-noexec,
  2 shared runs (`build` success, then `success:cached`) and then 2 `--isolate` runs: `build` fails both times (the
  isolated run does not take the shared cached leg). `lci push` isolates by default (ADR 0109), so its status should
  be right; `push` itself was not run (evidence: `run --isolate`). With `isolate: false` in `.lci.yml` or
  `push --isolate=false` the posted green would be false.
- Likely cause: `internal/cli/parity.go:30` (`parityWarnings` returns nil unless `hostOS == "windows"`, and only
  for substituted legs). lci already detects 9p: `internal/fswatch/backend_linux.go:23` (statfs magic 0x01021997).
  Suggested: on Linux, when the work tree is on 9p/drvfs (or the repo has `core.filemode=false` /
  `core.symlinks=false` / `core.ignorecase=true`), run the exec-bit and case checks for Linux legs and warn once
  ("the work tree is on a Windows drive: exec bits, symlinks and file-name case are not tested; use --isolate or
  clone into the Linux file system"), counted by `--strict`.
- Duplicates: none on sankalphs/lci (searched WSL, drvfs, /mnt, exec bit, core.filemode, symlink, Permission
  denied). Close: Sathvikar01/lci#4 (closed; the same warnings for a Windows host only, now `parity.go`).

## Finding XE-2: Windows lci and WSL lci on one repository (/mnt) do not share concurrency groups; both legs run at once

- OS: both (Windows host + WSL2 on the same work tree on a Windows drive). lci 5b2d0a9.
- Worth an issue: yes, low (a natural split: Windows legs on the host, Linux legs in WSL, one checkout).

Minimal workflow (`fixtures/xe-min-crosslock`):

```yaml
name: XE min crosslock
on: push
jobs:
  lin:
    runs-on: ubuntu-latest
    concurrency:
      group: xe-shared
    steps:
      - run: |
          echo "T::lin_start=$(date +%s)"
          sleep 10
          echo "T::lin_end=$(date +%s)"
  win:
    runs-on: windows-latest
    concurrency:
      group: xe-shared
    defaults:
      run:
        shell: bash
    steps:
      - run: |
          echo "T::win_start=$(date +%s)"
          sleep 10
          echo "T::win_end=$(date +%s)"
  ok:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ok=1"
```

Steps (one clone on C:, used from both sides at the same time):

```sh
# Windows (Git Bash), in C:\tmp\cl (a clone of fx/xe-min-crosslock):
lci run --json --os-policy strict --no-cache --job win &
# at once, WSL, same directory:
wsl -e bash -c 'cd /mnt/c/tmp/cl && lci run --json --os-policy strict --no-cache --job lin'
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47736288533): one group runs one job:
  `lin` 02:32:25-02:32:38, `win` 02:32:39-02:32:51. ADR 0113: "Groups are shared by the lci processes of the
  repository through lock files in the state directory."
- Actual (tested in a WSL-git clone on C: of fx/xe-fs with the same `lin`/`win` jobs committed locally):
  Windows lci `win_start=1796610678 win_end=1796610688`, WSL lci `lin_start=1796610678 lin_end=1796610688`:
  both at once. Two WSL lci processes on the same /mnt repo do wait (1796610690-700, then 700-710), so `flock`
  works on drvfs inside WSL. Control: two Windows lci processes in the same clone also wait (1796611039-049, then
  049-059). Both hosts use the same group directory (`.git/lci/concurrency/` holds 2 dirs: `xe-fs-ubuntu-latest`
  and `xe-shared`; the key is the group, not the path). Lock probe: PowerShell `FileStream.Lock(0,1)` (LockFileEx)
  on a file on C:, then WSL `flock(LOCK_EX|LOCK_NB)` on the same file via /mnt/c: the WSL lock succeeds.
- Likely cause: `internal/runner/xgroup.go` uses `toolcache.TryLock`/`Lock` = `internal/toolcache/flock_unix.go`
  (flock) vs `flock_windows.go` (LockFileEx); the 9p server of WSL does not map one to the other. The same holds
  for `internal/state/state.go:161` (run-number counter) and `:454` (`last.lock`); a run-number clash was not
  tested. Fix idea: an O_EXCL lock file with owner/pid and stale detection on top of the OS lock, or warn when a
  run on 9p uses a concurrency group.
- Duplicates: none on sankalphs/lci ("concurrency lock", "concurrency group process"); Sathvikar01/lci#59 is the
  original concurrency feature.

## Environment (not lci bugs)

- E1 Git for Windows checkout used from WSL lci (system `core.autocrlf=true`): CRLF files; WSL git (no autocrlf)
  sees 5 changed files; shared and `--isolate` runs fail (`./plain.sh: /bin/bash^M: bad interpreter`), the guard
  refuses (`guard.dirty_tree`): no false green. The isolate overlay (ADR 0121) copies the CRLF "changes" as git in
  WSL sees them; the ADR's "CRLF of core.autocrlf=true is LF in the tree" holds only when the WSL repo has
  autocrlf. lci could add a hint when the changes are only line endings (`git diff --ignore-cr-at-eol` empty).
  Detect and warn: optional.
- E2 drvfs: all modes 777, `chmod` no-op, `core.filemode=false`, `core.ignorecase=true` (case twins: one file;
  a step that writes `twin.out` and `TWIN.out` reads `two`, GitHub `one`). Covered by XE-1's warning suggestion.
- E3 NTFS-invalid names (`co:lon.txt`, `q?.txt`, `st*r.txt`, `dot.`, `trail .txt `) and a 277-char path (about
  400 chars on disk): WSL git checks them out on drvfs, contents and hashFiles match. No diff.
- E4 State dir on /mnt (`.git/lci`), cache store and leg cache: work; a second `lci run` takes passed legs from
  the cache on /mnt as on ext4. `--isolate` slots are in `/tmp` (ext4), so isolated legs are correct.
- E5 A Windows-side `git status` on a /mnt clone made by WSL git (it lists the 2 symlinks as modified on the
  Windows side) does not make WSL `git status` or `lci status --json --local` dirty: no false guard refusal.
- E6 A Windows process that holds a work tree file with FileShare.None: the step's `hashFiles('**/*.txt')` fails
  with `hashFiles: open .../data.txt: permission denied` (clear error).
- E7 Wall times (notes): xe-fs 0.4 s ext4 vs 3.5 s /mnt, xe-names 0.2 vs 3.9 s, xe-crlf 0.1 vs 1.5 s; git clone of
  the difftest repo onto /mnt takes about 1 min.
