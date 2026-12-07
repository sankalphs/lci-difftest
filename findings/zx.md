# ZX: popular marketplace actions without a token (remote_actions: true)

lci build: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (both 5b2d0a9).
The topic overrides the brief's "no marketplace actions" rule. Every third-party action is pinned by full SHA.
`tj-actions/changed-files` is v47.0.6 (`9426d40962ed5378910ee2e21d5f8c6fcbf2dd96`). CVE-2025-30066 affects <= 45.0.7 and was patched in 46.0.1.

## Finding 1: Linux: a step that reads /dev/tty (sudo password prompt) stops with SIGTTIN; the run hangs until the step/job timeout

- OS: linux (Windows matches).
- Minimal workflow (`fixtures/zx-min-devtty`):

```yaml
on: push
jobs:
  tty:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - run: if (exec 3</dev/tty) 2>/dev/null; then echo "DIFF::devtty_open=yes"; else echo "DIFF::devtty_open=no"; fi
      - id: rd
        continue-on-error: true
        timeout-minutes: 1
        run: |
          rc=0
          read -r x < /dev/tty || rc=$?
          echo "DIFF::read_rc=$rc"
      - env: {O: "${{ steps.rd.outcome }}"}
        run: echo "DIFF::read_outcome=$O"
```

- Reproduce: in a Linux terminal (the harness WSL leg has one, pts/0), run `lci run --json` in a repository with this workflow. Run `python harness/difftest.py all zx-min-devtty`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47734582499):
  - Steps have no controlling terminal, so `devtty_open=no`.
  - `read` fails at once with `/dev/tty: No such device or address`, `read_rc=1`, `read_outcome=success`.
- Actual (lci, WSL):
  - `devtty_open=yes`.
  - The `read` step stops with state `T` (SIGTTIN) and prints nothing, until `##[error]the step timed out after 1 minutes (timeout-minutes)`.
  - `read_outcome=failure`.
  - Without `timeout-minutes` (the `zx-tools` case), it waited more than 50 min with no output, until the harness background limit stopped the wave. The 360-min job timeout was not tested.
- Real case: `taiki-e/install-action@v2` (`zx-tools`, run https://github.com/sankalphs/lci-difftest/actions/runs/47727616706).
  - WSL has no `jq`, so `main.sh` runs `sudo apt-get -o Acquire::Retries=10 -qq update`.
  - sudo, `main.sh` and the step's `/bin/sh` were all in state `T` on `pts/0`. lci waited more than 50 min with no output.
  - The harness background limit killed the wave. I killed the processes by hand in the rerun.
  - On a developer machine, a `sudo apt-get install ...` step can behave like this when sudo asks for a password. Other prompts on `/dev/tty` (ssh, gpg) are not tested.
- Likely cause: `internal/proctree/proctree_unix.go:18` sets `Setpgid = true` for steps (`internal/executor/proc_unix.go:17`, started in `internal/executor/local.go:214`).
  - The step is in a background process group of lci's session, which keeps lci's controlling terminal.
  - A read from the terminal sends SIGTTIN, and the group stops for ever.
  - `Setsid` (new session, no controlling tty, pgid = pid, so `Kill(-pgid)` still works) would match GitHub: open fails with ENXIO.
  - ADR 0115 "Consequences" accepts this stop only for tool commands ("lci runs tools without prompts"). It does not cover workflow steps, which can prompt.
  - With no terminal (for example a piped agent shell), the hang does not happen.
- Duplicate check: searched "tty", "SIGTTIN", "sudo", "controlling terminal", "hangs" on sankalphs/lci and Sathvikar01/lci. No match.
  - Related, not the same: #61 (stdin is NUL, isatty on Windows), #73 (setsid orphan outlives run), #115 (SIGPIPE), S#498 (cancel race).

## Finding 2 (known gap, ADR 0087): steps write the host's global git config; later jobs and runs see it. tj-actions/changed-files leaves `diff.relative=true` in ~/.gitconfig

- OS: both.
- Minimal workflow (`fixtures/zx-min-gitglobal`; the read job removes the key again):

```yaml
on: push
jobs:
  write:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - run: git config --global zxdifftest.marker written-by-job-write
  read:
    needs: write
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - run: |
          echo "DIFF::other_job_sees=[$(git config --global --get zxdifftest.marker)]"
          git config --global --unset zxdifftest.marker || true
```

- Reproduce: `python harness/difftest.py all zx-min-gitglobal`, or run `lci run --json` on any workflow that uses `tj-actions/changed-files`, then run `git config --global --list`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47734587063): `other_job_sees=[]`. Each job is a fresh VM.
- Actual (lci, Windows and WSL): `other_job_sees=[written-by-job-write]`. The value is in the user's real `~/.gitconfig` and stays after the run.
- Real case: `tj-actions/changed-files@v47.0.6` runs `git config --global core.quotepath on` and `git config --global diff.relative true` (`dist/index.js:2388` `updateGitGlobalConfig`).
  - After one `zx-chg-*` wave, both keys were in the Windows user's global config.
  - On WSL, a new `~/.gitconfig` held both keys. No such file was there before the wave.
  - `diff.relative=true` changes the paths that `git diff` prints in a subdirectory, for the user and for every later lci run on that host.
  - I removed the keys on both hosts.
- Cause: steps run as host processes with the host `HOME`/`USERPROFILE` (ADR 0002). lci sets no per-run `GIT_CONFIG_GLOBAL` or home. The only HOME change is the Git bash default in `internal/executor/gitbash_windows.go:55`.
  - ADR 0087:26 lists "a fresh VM per job, so a file in `$HOME` stays for the next job (zb021-zb023)" as a known gap, not fixed. The job-to-job part is therefore known design.
  - New part: a popular action changes the user's own `~/.gitconfig` for good, and nothing tells the user. ADR 0103 names `~/.gitconfig` only as host state that a task-cache key does not cover.
  - Verdict: design question or enhancement, low/medium. Possible fix: a per-run `GIT_CONFIG_GLOBAL` copy of the user's file, or a warning when a step writes it.
- Duplicate check: "global git config", "gitconfig", "git config --global", "HOME isolation" on sankalphs/lci and Sathvikar01/lci: no match.
  - Related class: #45 (corepack/npm -g leak into the tool cache), S#23 (host git identity hides a missing user.name; host config read, not written).

## Ruled out / known

- `actions/github-script@v7` (`zx-script`, run https://github.com/sankalphs/lci-difftest/actions/runs/47727609409):
  - These match: all `context.*` fields except actor, `context.payload` push fields, `core.setOutput` (string, object, multi-line), `exportVariable` (multi-line, object), `addPath` (first in PATH), `result-encoding` json/string/undefined/null, `require('./scripts/helper.js')`, `glob`, `io.which`, `exec.getExecOutput`, and the annotations of `notice`/`warning`/`error`.
  - Planted thrown error, `setFailed` (later code still runs, output kept) and syntax error: outcomes, outputs and annotations match.
  - The API call with a dummy token gives 401 on both.
  - Diffs are known:
    - `actor_set`, `p_sender_type`, `p_repo_private` empty: ADR 0085, no `--hosted` token.
    - `node_major` 20 vs 24 and the missing "Node.js 20 is deprecated" warning: #62.
    - The default `github-token` is empty ("Input required and not supplied"): zd.md token gap.
    - Exit-code lists for failed node actions: harness noise (i.md).
- `jaxxstorm/action-install-gh-release@v2.1.0`: the default `token: ${{ github.token }}` is empty locally.
  - The release lookup works unauthenticated, but the asset download sends an empty auth header and fails with `Unexpected HTTP response: 401` (Windows log, `::debug::set auth`).
  - This is the same empty-token gap as above; the action does not degrade without a token. Not an lci bug.
- `taiki-e/install-action` on WSL: `jq` is missing on WSL (environment), so it tries `sudo apt-get` (see Finding 1). On Windows it matches (typos 1.52.2, planted typo red on both).
- `upload-pages-artifact@v3` then `download-artifact`: the tar member list and modes match on both hosts (`run.sh` 755, others 644, `.hidden`/`.nojekyll` kept).
  - The Windows `link.txt` symlink is a text file in the local clone (`core.symlinks=false`, known environment, l.md).
- Change detection (`zx-chg-new`/`-ff`/`-force`, fetch-depth 1 and 0, ubuntu and windows) matches fully on both hosts:
  - `dorny/paths-filter@v3` with the default base (unrelated `main`), `base: <branch>` (the `before` path, new/ff/force) and `base: <branch>-base` (merge base);
  - `tj-actions/changed-files` (files filter, json, deleted/modified/added lists);
  - payload `before`/`created`/`forced`/`default_branch`;
  - planted red gate on a deletion.
- Low, not checked further: on Linux, the lci log of the failed `install-action` composite shows `##[group]Run Set-StrictMode ...` (the header of the Windows-only inner step, `if: runner.os == 'Windows'`) after the failed step. It is probably only a header of a skipped step.

## Not covered

- Job summaries: the harness does not compare `GITHUB_STEP_SUMMARY`. `core.summary.write()` passed on both sides, but its content was not compared.
- The 360-min default job timeout with a stopped step (F1).

## Side effects (host)

- Global git config: `core.quotepath=on`, `diff.relative=true` (tj-actions), on Windows and a new WSL `~/.gitconfig`. Removed by me.
  - Contamination window: about 2026-12-07 01:13 to 02:15 UTC (06:43 to 07:45 IST), on both hosts. Other children's fixtures that ran `git diff` (or depend on `core.quotepath`) in a subdirectory in that window may need a recheck.
- Full diff of the baseline (global git config, `~/.cargo/bin`, lci toolcache, WSL `~/.local/bin`) after wave 2: only `just` and `task` in the toolcache are new on both hosts. The `zxdifftest.marker` key was removed by the fixture. I deleted the empty WSL `~/.gitconfig` because there was none before.
- `taiki-e/install-action`: `typos.exe` in Windows `~/.cargo/bin` (cargo is on PATH, so it installs next to cargo), `~/.install-action/jq` (Windows), `~/.install-action/tmp.*` (WSL). Removed by me.
- lci tool cache: `just/1.58.0` (setup-just) and `task/3.54.0` (setup-task) on both hosts (`%LOCALAPPDATA%\lci\toolcache`, `~/.cache/lci/toolcache`). Left in place.
- lci actions cache: tj-actions/changed-files, dorny/paths-filter, actions/github-script, taiki-e/install-action, extractions/setup-just (+ setup-crate), arduino/setup-task, jaxxstorm/action-install-gh-release, actions/upload-pages-artifact (all at the SHAs above).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| zx-chg-new (u plan new; `zx-chg-src` is only the source directory of the 3 zx-chg fixtures) | MATCH | MATCH | 47727536946 |
| zx-chg-ff (u plan ff) | MATCH | MATCH | 47727569266 |
| zx-chg-force (u plan force) | MATCH | MATCH | 47727604318 |
| zx-script | known only (#62, ADR 0085, token gap, exit-code noise) | same | 47727609409 |
| zx-tools | jaxxstorm 401 (token gap) stops the job; symlink env | hang (F1), killed by hand | 47727616706 |
| zx-tools2 | MATCH apart from exit-code noise (jaxxstorm ignored) | install-action timeout (F1 + no jq); just/task/pages match | 47734593123 |
| zx-min-devtty | MATCH | F1 | 47734582499 |
| zx-min-gitglobal | F2 | F2 | 47734587063 |
