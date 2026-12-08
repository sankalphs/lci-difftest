# WC: state carried over between steps, jobs, matrix legs and runs

lci `0.0.0-dev+5b2d0a9` (Windows 11 and WSL Ubuntu-26.04). 6 fixtures, 3 findings.

## 1. runner.workspace (RUNNER_WORKSPACE, `$GITHUB_WORKSPACE/..`) is never emptied: files written there stay for the next run (--isolate slot, --hosted) or land in the OS temp dir (fresh isolated leg)

- OS: both (--hosted: Linux only, by ADR 0083). Severity: medium (false red on the second run; stale build dirs give false greens).
- Minimal workflow (`fixtures/wc-min-rw`, `lci_args: --isolate --parallel 1`):

```yaml
on: push
jobs:
  build:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - run: |
          rw='${{ runner.workspace }}'
          if [ -e "$rw/wc-min-rw-build" ]; then echo "DIFF::build_dir_before=yes"; else echo "DIFF::build_dir_before=no"; fi
          echo "DIFF::rw_entries=$(ls -A "$rw" | wc -l | tr -d ' ')"
          mkdir "$rw/wc-min-rw-build"
          echo ok > "$rw/wc-min-rw-build/out.txt"
          git clone -q . ../wc-min-rw-sib
          echo "DIFF::done=yes"
```

- Real cases: the old GitHub CMake starter workflow (`cmake -E make_directory ${{ runner.workspace }}/build`, `working-directory: ${{ runner.workspace }}/build`); sibling clones (`git clone <dep> ../dep`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47977051439): `build_dir_before=no`, `rw_entries=1` (only the repository folder), `done=yes`, job success. Each job gets a fresh `/home/runner/work/<repo>` (`D:\a\<repo>`).
- Actual (lci):
  - `--isolate`, run 1: matches GitHub (both hosts).
  - `--isolate`, run 2 (same clone path, same job leg): `build_dir_before=yes`, `rw_entries=3`, `mkdir` fails, the job fails (false red). Windows and Linux. The parent of the slot workspace `<temp>/lci-slots/<key>/w/` keeps every file a step wrote there: `takeSlot()` and `slot.close()` only move `w/<name>` to `prev` and back (`internal/executor/slot.go:62-95`); the checkout scrub (`internal/shims/fresh.go` `scrubClone`) cleans only the workspace.
  - `--hosted` (WSL), run 2: the same failure (`build_dir_before=yes`, `rw_entries=3`). `hostedLayout.reset()`/`release()` (`internal/executor/hosted.go:117-134`) empty only `~/work/<repo>/<repo>` and `~/work/_temp`; `~/work/<repo>` (= runner.workspace) keeps `wc-min-rw-build` and `wc-min-rw-sib`. Every repository whose name is `<repo>` shares that folder.
  - Fresh isolated leg (the slot is held by another leg or lci process, or cannot be cleaned, see finding 2, or `LCI_SLOTS=0`): the workspace is `os.MkdirTemp(<temp>, "lci-ws-")` (`internal/executor/fresh.go:12`), so runner.workspace is the OS temp dir itself. Windows, one run with `LCI_SLOTS=0`: `rw_entries=4806`; the step wrote `%TEMP%\wc-min-rw-build` and `%TEMP%\wc-min-rw-sib` (shared by every repository and run). Not run twice and not run on WSL.
- Reproduce: `python harness/difftest.py all wc-min-rw`; then `python harness/difftest.py win wc-min-rw` (second Windows run, same clone path); Linux: `wsl -d Ubuntu-26.04 bash findings/wc_linux2.sh wc-min-rw --isolate --parallel 1` (two runs in one WSL session: WSL `/tmp` is a tmpfs and the VM restarts often, which wipes the slots); `--hosted`: the same with `--hosted --parallel 1`; then `python harness/difftest.py compare wc-min-rw`. Plain lci: `lci run --isolate --json` twice in a repository with the workflow above.
- Likely cause (line numbers at 5b2d0a9; main 9b9fc87a has no change to this logic): `internal/runner/env.go:258` and `internal/runner/leg.go:289` set RUNNER_WORKSPACE/runner.workspace to `filepath.Dir(workspace)`, and no layout gives that folder per leg and per run. Fix idea: isolated workspace at `<per-leg dir>/<name>/<name>`, parent emptied at leg start (slot and hosted); a fresh leg makes a temp parent first.
- ADRs: 0088 only sets the value; 0122 says the slot workspace starts empty, nothing about its parent; 0083 empties workspace and temp only. `findings/yq.md` ruled out the folder NAMES (`ws_parent_base`) as design (ADR 0030/0122), not the content. Shared mode (runner.workspace = the parent folder of the user's clone, `wc-st-shared` `next_rw_marker=yes`) is the ADR 0030 shared-tree design: not part of this finding.
- Duplicate check: `runner.workspace` (both repos), `RUNNER_WORKSPACE`, `lci-slots`, `hosted work`, `slot` (Sathvikar01/lci): no match. Related: #145 (slot keeps git state), #192 (action dir mutation persists), Sathvikar01/lci#914, Sathvikar01/lci#915, Sathvikar01/lci#916 (other leftovers inside an isolated slot workspace), Sathvikar01/lci#802 (concurrent `--hosted` runs share `_temp`).

## 2. Linux --isolate: a read-only directory left in the slot workspace makes the next run's checkout fail; the slot then stays broken and later runs fall back to a fresh workspace

- OS: Linux (Windows matches: Git for Windows `clean` removes read-only files). Severity: medium (false red once, then the slot is lost for good with no note).
- Workflow that ran (`fixtures/wc-ro/.github/workflows/ro.yml`, `.gitignore: build/`, `lci_args: --isolate --parallel 1`; the planted `fails` job is left out):

```yaml
name: ro
on: push
jobs:
  build:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - name: check leftovers of an earlier run
        run: |
          for p in build/rodir/f.txt build/rofile.txt build/plain.txt; do
            k=$(echo "$p" | tr '/.' '__')
            if [ -e "$p" ]; then echo "DIFF::before_$k=yes"; else echo "DIFF::before_$k=no"; fi
          done
          echo "DIFF::status=[$(git status --porcelain --ignored | tr '\n' ' ')]"
          echo "DIFF::head_ok=$(test "$(git rev-parse HEAD)" = "$GITHUB_SHA" && echo yes || echo no)"
      - name: leave read-only files (like a Go module cache in the workspace)
        run: |
          mkdir -p build/rodir
          echo x > build/rodir/f.txt
          echo x > build/rofile.txt
          echo x > build/plain.txt
          chmod 444 build/rodir/f.txt build/rofile.txt
          chmod 555 build/rodir
          echo "DIFF::wrote=yes"
```

- Windows: `chmod 555` does nothing to a Windows directory, and Git for Windows removes read-only files, so the Windows legs cannot show it.

- Real case: Go's module cache makes 0555 directories; a job with `GOMODCACHE`/`GOPATH` inside the workspace (to cache it with actions/cache) leaves them.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47977296458): every run passes; the checkout gives a fresh tree.
- Actual (lci, WSL, runs in one session):
  - Run 1: passes.
  - Run 2: `Run actions/checkout@v4` fails, the job fails (false red):
    `checkout: the workspace of the last run is not reused: checkout: git clean -ffdxq: exit status 1: warning: failed to remove build/rodir/f.txt: Permission denied`
    `##[error]checkout: clean the workspace: unlinkat /tmp/lci-slots/<key>/w/<name>/build/rodir/f.txt: permission denied`
  - Run 3: passes (new clone in the slot); the slot now holds `prev` (only `build/` with the read-only dir) and `w`.
  - Run 4: passes, but `takeSlot()` cannot empty `prev` (`os.RemoveAll` fails on the 0555 dir) and returns nil, so the leg silently gets a fresh `/tmp/lci-ws-2614174953` workspace (runner.workspace = /tmp, finding 1). That fresh workspace also stays after the run (its RemoveAll fails too). Runs 5 and later were not run; by the code (`takeSlot` gives up while `prev` cannot be removed), every later run of the leg does the same. Nothing removes the slot and no note says so.
  - Evidence: `findings/wc_ro4.sh` output (slot listing after each run, `out/wc-ro/linux.r{1..4}.json`).
- Reproduce: `python harness/difftest.py all wc-ro`, then `bash findings/wc_ro4.sh` in WSL (4 runs in one session), or `lci run --isolate --json` twice on Linux.
- Likely cause: `internal/shims/fresh.go` `scrubClone` (`git clean -ffdxq`) and the fallback `os.RemoveAll` in the default case (5b2d0a9 `fresh.go:141-150`; unchanged on main) do not make directories writable first; actions/checkout never meets this on a fresh VM. `internal/executor/slot.go:65-72` (`takeSlot`) and `close()` ignore the RemoveAll error. Fix idea: chmod u+w the tree before clean/RemoveAll (as `go clean -modcache` does), or drop the slot and use a new one when it cannot be emptied, with a note.
- Duplicate check: `slot`, `permission denied`, `read-only` on sankalphs/lci and Sathvikar01/lci: no match. Related: #145; Sathvikar01/lci#707 (npm snapshot restore changes read-only dir permissions), Sathvikar01/lci#914 to Sathvikar01/lci#916 (other slot leftovers).

## 3. (low, design question) The OS temp dir is shared by all jobs, parallel legs and runs: fixed temp paths collide between legs and stay for later jobs; lci sets no per-leg TMPDIR/TEMP/TMP

- OS: both. Severity: low (design question; ADR 0087 names only `$HOME` as the "fresh VM per job" gap, and ADR 0030 only makes RUNNER_TEMP per leg).
- Minimal workflow (`fixtures/wc-legs`, `lci_args: --parallel 2`):

```yaml
on: push
jobs:
  leg:
    strategy:
      fail-fast: false
      matrix: {os: [ubuntu-latest, windows-latest], n: [1, 2]}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - run: |
          T="${TEMP:-${TMPDIR:-/tmp}}"
          if mkdir "$T/wc-legs-lock" 2>/dev/null; then echo "DIFF::lock_ok=yes"; else echo "DIFF::lock_ok=no"; fi
          echo "leg ${{ matrix.n }}" > "$T/wc-legs-result.txt"
          sleep 8
          echo "DIFF::readback=[$(cat "$T/wc-legs-result.txt")]"
          rm -f "$T/wc-legs-result.txt"; rmdir "$T/wc-legs-lock" 2>/dev/null || true
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47978128742): each leg is its own VM: `lock_ok=yes`, `readback=[leg 1]` / `[leg 2]`.
- Actual (lci `--parallel 2`, Windows and Linux): leg 2 `lock_ok=no`; leg 1 `readback=[leg 2]`. The two legs share `/tmp` (WSL) and `%TEMP%` (Windows; Git bash `TEMP=/tmp`).
- Scope: the leg race was run in shared mode only, and it needs `--parallel` above 1 (the built-in default is 1; `.lci.yml` `parallel:` sets more, the lci repository uses 3). `--isolate` does not change the temp dir (`wc-st-iso` shows the job-to-job case).
- Also between jobs and runs (`wc-st-shared`/`wc-st-iso`, https://github.com/sankalphs/lci-difftest/actions/runs/47976637056, https://github.com/sankalphs/lci-difftest/actions/runs/47976642752): a file written to the temp dir by job `writer` is seen by job `reader` (`next_tmp_marker=yes`, GitHub `no`) in shared and isolated mode, and by the next run on Windows (`pre_tmp_marker=yes`). On WSL the run-2 check had no marker: a VM restart between the two harness calls wiped `/tmp` (a tmpfs); the cross-run case was not run in one WSL session.
- Real cases: test suites with fixed temp names (`/tmp/<app>.sock`, `/tmp/test.db`, lock files, `pytest --basetemp=/tmp/x`). On GitHub each leg has its own VM; in lci, parallel legs race and a later job/run sees stale files (false red or false green).
- Likely cause / fix idea: `internal/executor/local.go:89` (5b2d0a9) makes only RUNNER_TEMP per leg; the host TMPDIR/TEMP/TMP pass through (ADR 0032). Setting `TMPDIR` (Linux/macOS) and `TEMP`/`TMP` (Windows) to a per-leg folder under RUNNER_TEMP would isolate `mktemp`, Python `tempfile`, Go `os.TempDir()` and `%TEMP%` users. Literal `/tmp` paths stay shared on Linux (no fix without a mount namespace), so a note may be enough.
- Duplicate check: `TMPDIR`, `/tmp`, `temp dir` on sankalphs/lci and `TMPDIR`, `/tmp`, `TEMP` on Sathvikar01/lci: no match. Sathvikar01/lci#802 (concurrent `--hosted` runs delete `$HOME/work/_temp`, closed) is a different path. Related: #209 (HOME), ADR 0087 known gap.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| wc-st-shared (run 1) | diffs: next job sees rw, ../, tmp, tool cache, workspace untracked/ignored (shared design except rw/tmp/tc) | same |
| wc-st-iso (run 1) | diffs: next job sees tmp, tool cache | same |
| wc-min-rw (run 1) | MATCH | MATCH |
| wc-min-rw --isolate (run 2) | diff: false red (finding 1) | diff: false red (finding 1) |
| wc-min-rw --hosted (runs 1, 2) | - | run 1 MATCH, run 2 false red (finding 1) |
| wc-min-rw LCI_SLOTS=0 (run 1) | diff: rw_entries=4806 (finding 1) | - |
| wc-ro --isolate (runs 1-4) | MATCH (runs 1, 2) | run 2 false red, slot broken (finding 2) |
| wc-legs --parallel 2 | diffs: lock_ok, readback (finding 3) | diffs: lock_ok, readback (finding 3) |
| wc-legenv --parallel 2 | MATCH | MATCH |

## Comment candidates

- **#45** (steps write into the shared tool cache): not only corepack/npm -g. Any file a step writes under `RUNNER_TOOL_CACHE` stays for later jobs, runs and repositories (`wc-st-shared`/`wc-st-iso`: `next_tc_marker=yes` and run 2 `pre_tc_marker=yes`; GitHub `no`, https://github.com/sankalphs/lci-difftest/actions/runs/47976637056 and https://github.com/sankalphs/lci-difftest/actions/runs/47976642752; both hosts, shared and --isolate). Remote JS actions that use `@actions/tool-cache` `cacheDir` (with `remote_actions: true`) write there too, so a later job's `tc.find` hits a version GitHub would download. ADR 0030 says the tool cache "is kept"; the leak of step writes is the #45 problem.

## Notes

Host paths created (all with a unique `wc-` name; deleted at the end unless listed under "left behind"):
- Step paths (lci 5b2d0a9): Windows HOME=C:\Users\sanka (the real home), Git bash TEMP=/tmp (= %TEMP% C:\Users\sanka\AppData\Local\Temp), RUNNER_TEMP=%TEMP%\lci-<n>, RUNNER_TOOL_CACHE=%LOCALAPPDATA%\lci\toolcache, isolated RUNNER_WORKSPACE=%TEMP%\lci-slots\<key>\w, shared RUNNER_WORKSPACE = parent of the clone. WSL: HOME=/home/sankalp (real), TMPDIR unset (/tmp, a tmpfs), RUNNER_TEMP=/tmp/lci-<n>, RUNNER_TOOL_CACHE=~/.cache/lci/toolcache, isolated RUNNER_WORKSPACE=/tmp/lci-slots/<key>/w.
- Created by wc-st-shared / wc-st-iso (both hosts): `<TEMP>/wc-st-{shared,iso}-tmp`, `<toolcache>/wc-st-{shared,iso}-tc`, `<harness work dir>/wc-st-shared-{rw,up}` (Windows %TEMP%\lci-difftest-work, WSL ~/difftest-work), `<lci-slots>/<key>/w/wc-st-iso-{rw,up}`.
- Created by wc-ro: `<lci-slots>/<key>/{w,prev}/.../build/{rodir,rofile.txt,plain.txt}` (0555/0444; both hosts).
- Created by wc-min-rw --hosted (WSL): `~/work/lci-difftest/wc-min-rw-{build,sib}` (~/work existed with lci's `.lci-hosted` marker before).
- Created by wc-min-rw: `<lci-slots>/<key>/w/wc-min-rw-{build,sib}` (both hosts), `%TEMP%\wc-min-rw-{build,sib}` (Windows, LCI_SLOTS=0 run).
- Created by wc-legs: `<TEMP>/wc-legs-{lock,result.txt}` (the step removes them; none left).
- Not tested: `actions/cache` with a path outside the workspace restored over a leftover folder (it would only show the temp-dir/HOME carry-over of finding 3 and ADR 0087; GitHub's tar restore also keeps extra files).
- WSL /tmp is a tmpfs; the WSL VM restarted between harness calls (uptime 263 s), so WSL cross-run cases must run in one session (`findings/wc_linux2.sh`).
- Cleanup (2026-12-08), confirmed with `ls` after `rm`: Windows `%TEMP%\wc-*` (4), `%TEMP%\lci-difftest-work\wc-st-shared-{rw,up}` and `fx_wc-*` clones (5), `%TEMP%\lci-slots\{0795465ad2c7c73e,b4ef63fc44f457c8,c0e24f0fd554a9ba,ce89b00e23c71fed,ed12492507ddf36b}` (the wc slots), `%LOCALAPPDATA%\lci\toolcache\wc-st-*-tc`. WSL (`findings/wc_cleanup.sh`): `~/difftest-work/wc-st-shared-{rw,up}` and `fx_wc-*` clones, `~/work/lci-difftest/wc-min-rw-{build,sib}` (`~/work/lci-difftest` is empty again, as before), `~/.cache/lci/toolcache/wc-st-*-tc`; WSL `/tmp` (wc files, wc slots, `/tmp/lci-ws-2614174953`) was wiped by a VM restart. No secrets, variables or environments were made.
- Left behind on purpose: branches `fx/wc-st-shared`, `fx/wc-st-iso`, `fx/wc-min-rw`, `fx/wc-ro`, `fx/wc-legs`, `fx/wc-legenv` on sankalphs/lci-difftest; `out/wc-*` (with `*.run1.json`, `linux.r{1..4}.json`, `windows.fresh.json`); scripts `findings/wc_linux2.sh`, `wc_ro4.sh`, `wc_logs.sh`, `wc_info.sh`, `wc_cleanup.sh`; logs `findings/out_wc_{1..10}.log`.
- Note: `out/wc-min-rw/linux.json` and `linux.run1.json` now hold the `--hosted` runs; the `--isolate` Linux runs are `linux.iso-run1.json` and `linux.iso-run2.json`.

## Checked and matching

- GITHUB_ENV and GITHUB_PATH of job A are not seen by job B (shared and isolated, both hosts).
- GITHUB_ENV and GITHUB_PATH of one matrix leg are not seen by another leg running at the same time (`wc-legenv`, `--parallel 2`, https://github.com/sankalphs/lci-difftest/actions/runs/47987631528, both hosts).
- RUNNER_TEMP is a new directory per leg: a file there is not seen by the next job (both hosts, both modes).
- --isolate: untracked and ignored workspace files of job A are not seen by job B (different slots). In the same job leg, a second run's checkout cleans untracked/ignored files: `wc-ro` Windows run 2 (same slot as run 1, read-only files too) had `before_build_*=no`, `status=[]`. Linux has no clean reuse result: run 2 failed (finding 2), runs 3-4 did not reuse the slot.

## Ruled out

- Shared mode: workspace files (untracked, ignored) of job A are seen by job B: design (ADR 0079, isolate is opt-in).
- `pip install --user` after setup-python fails in lci (the venv refuses user installs): documented in ADR 0076 (`LCI_PYTHON_VENV=0`).
- `reuse: [npm-ci]` keeps `node_modules/.cache` and manual edits in node_modules between runs: documented loss of fidelity in ADR 0071 (opt-in).
- HOME is the real user home on both hosts (seen in lci steps: Windows `/c/Users/sanka`, WSL `/home/sankalp`). GOPATH and cargo paths in lci steps were not read (only GitHub's: `/home/runner/go`, `C:\Users\runneradmin\go`, `~/.cargo/bin`); they are inferred to be under the real home (go and cargo defaults, setup-go shim `goBinPath` uses the step's `go env GOPATH`). So `go install`, `cargo install`, `npm -g` without setup-node, `pip install --user` without setup-python, `~/.m2` (a Maven `install` of a SNAPSHOT seen by a later job) and `git config --global` (#209) carry over between jobs and runs. Known gap in ADR 0087 ("a fresh VM per job, so a file in `$HOME` stays for the next job", zb021-zb023). Not tested by writing (host safety).
- `--isolate`: a leg gets the user's uncommitted and untracked (not ignored) files: design (ADR 0121); `push` needs a clean tree.
- Shared mode cross-run workspace state (ignored build output, untracked files of run 1 seen by run 2): the workspace is the user's tree (ADR 0030); without --isolate the checkout does not clean it (ADR 0040, BRIEF). Not tested with the harness: `local.py` deletes and re-clones the work dir each time.
- WSL `/tmp` lost between harness calls: WSL `/tmp` is a tmpfs and the VM restarted between calls (environment). Linux cross-run cases ran in one WSL session.
