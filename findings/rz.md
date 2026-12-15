# RZ: git used by the user's own steps after checkout

Area: `git config --global/--local` in steps and what later steps and jobs see (per-leg global git config of
ADR 0139), identity, hooks, tags, bare-repo push, worktrees, stash, `git clean` (only with `--isolate`),
`GIT_DIR`/`GIT_WORK_TREE`, HOME changes, `safe.directory`, line endings of a checkout after a global setting.
lci builds: Windows and WSL `~/.local/bin/lci` = main 138b83f2. A/B: 5b2d0a9 built from source in `%TEMP%`
(only on the read-only fixture `rz-min-homeexport`).

## 1. (main only) A step script that sets its own HOME (export HOME, a subprocess env) keeps lci's GIT_CONFIG_GLOBAL: git ignores $HOME/.gitconfig and writes the leg's global config

OS: both (Windows and WSL Linux). lci main 138b83f2.

GitHub runs:
- `rz-min-homeexport` (read side): run 49325878684, jobs 151781421890 (ubuntu), 151781422684 (windows).
- `rz-min-homewrite2` (write side): run 49327543050, jobs 151787409193 (ubuntu), 151787409754 (windows). An
  earlier copy `rz-min-homewrite` (run 49327244625) shows the same on Linux; its Windows lci leg stopped on the host
  `python3` Store stub (environment).
- Larger fixture `rz-git1`: run 49325851911, jobs 151781328349 (cfg ubuntu), 151781327581 (cfg windows).

Expected (GitHub, both OSes): when a script runs `export HOME="$RUNNER_TEMP/h"`, git reads and writes
`$HOME/.gitconfig` of that new HOME:
- `git config --get rz.x` and `git config --global --get rz.x` read the value that the script wrote to
  `$HOME/.gitconfig` (`v`).
- `git config --get user.name` is unset (the new HOME has no identity).
- `git config --global rz.sh v` creates `$HOME/.gitconfig` (`sh_file=yes`). The same for a Python
  `subprocess.run(["git","config","--global",...], env=dict(os.environ, HOME=d))` (`py_file=yes`).
- A later step of the job does not see those values (`later_sh=unset`, `later_py=unset`), so the planted step
  `test "$(git config --get rz.sh)" = v` fails.

Actual (lci main 138b83f2, both OSes): every step process has `GIT_CONFIG_GLOBAL=<RUNNER_TEMP>/_github_home/.gitconfig`,
and git takes `GIT_CONFIG_GLOBAL` over HOME:
- `read_all=unset`, `read_global=unset`: the new `$HOME/.gitconfig` is not read.
- Windows: `user_name_set=yes`: the leg file includes the user's real `~/.gitconfig`, so the user's identity (and any
  other global key, such as `commit.gpgsign`, `init.defaultBranch`, `core.autocrlf`) still applies in a HOME that the
  test made empty. (WSL: `no`, because the WSL host has no global identity.)
- `sh_file=no`, `py_file=no`: the writes go into the leg file, and the later step sees them (`later_sh=v`,
  `later_py=v`). The planted step passes: false green on both OSes (`rz-min-homewrite2`: GitHub job failure, lci
  job success, lci exit 0).

5b2d0a9 (A/B on `rz-min-homeexport`, same clone method, Windows and WSL): `read_all=v`, `read_global=v`,
`user_name_set=no`, as GitHub. 5b2d0a9 has no per-leg git config (d25a68fb, the #209 fix, is after it). The
5b2d0a9 build was not run on the write fixtures (they run `git config --global`).

Effect: test suites that isolate git by pointing HOME at a temporary directory (pytest
`monkeypatch.setenv("HOME", tmp_path)`, Go tests with `t.Setenv("HOME", ...)`, shell tests with `export HOME`) see
the user's global git config and leave their test values in the leg's global config for the later steps. A test
that expects "Author identity unknown" or a clean global config fails only in lci; a test that relies on a value
that an earlier test wrote passes only in lci.

Cause: `internal/runner/gitconfig.go:85` (`setGitConfig`) sets `GIT_CONFIG_GLOBAL` in the step env; git gives
`GIT_CONFIG_GLOBAL` precedence over HOME and XDG_CONFIG_HOME. ADR 0139 keeps the user's files only for a step
whose `env:` names another HOME; a HOME that the script (or a child process env) sets after the step starts cannot
be seen by lci.

Repro:

```
git clone -b fx/rz-min-homeexport https://github.com/sankalphs/lci-difftest && cd lci-difftest
lci run --json --parallel 1
```

Markers `read_all=unset`, `read_global=unset` (GitHub `v`, `v`). Write side: the same with
`fx/rz-min-homewrite2`: markers `sh_file=no`, `later_sh=v` (GitHub `yes`, `unset`).

Minimal workflow (`rz-min-homeexport`):

```yaml
on: push
jobs:
  home:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        run: |
          export HOME="$RUNNER_TEMP/h"; mkdir -p "$HOME"
          printf '[rz]\n\tx = v\n' > "$HOME/.gitconfig"
          echo "DIFF::read_all=$(git config --get rz.x || echo unset)"        # GitHub v, lci unset
          echo "DIFF::user_name_set=$(git config --get user.name >/dev/null && echo yes || echo no)"  # GitHub no
```

Minimal fixture: `rz-min-homeexport`

Severity: medium. Common in test suites of git tools; false red or false green, both OSes.

Duplicates: open #762 has the same cause (`GIT_CONFIG_GLOBAL` in every step env) and another symptom (simple-git
refuses the variable). Open #676 is another symptom of the per-leg file (a step that empties RUNNER_TEMP). Closed
#209 is the bug that the per-leg file fixed.

## 2. --isolate: actions/checkout ignores global git config written by an earlier step (`git config --global core.autocrlf false` on Windows: GitHub LF files, lci CRLF; hooksPath)

OS: both (Windows and WSL Linux). lci main 138b83f2, `--isolate` (also `lci push`, which isolates by default).

GitHub run: 49328684838 (`rz-min-cocrlf2`), jobs 151791517927 (`eol`, windows-latest), 151791517737 (`eol`,
ubuntu-latest), 151791517830 (`hook`, windows-latest), 151791517241 (`hook`, ubuntu-latest); control jobs
151791517835 (windows), 151791517672 (ubuntu).

Expected (GitHub): actions/checkout copies the job's global git config into its temporary HOME ("Temporarily
overriding HOME ... before making global git config changes"), so a global key that an earlier step set applies to
the clone:
- windows-latest, `git config --global core.autocrlf false` (the usual first step of Windows jobs that need LF
  files), then checkout: `git ls-files --eol README.md` gives `w/lf` (control job without the step: `w/crlf`).
- ubuntu-latest, `git config --global core.autocrlf true`, then checkout: `w/crlf` (control: `w/lf`).
- Both OSes, `git config --global core.hooksPath <runner.temp dir>` with a `post-checkout` hook: the checkout runs
  the hook (`hook_ran=yes`); the planted step `test ! -f "$RUNNER_TEMP/rzhook-ran"` fails.

Actual (lci main 138b83f2, `--isolate`, both OSes): the later step sees the value (`eol_scope=global:false` /
`global:true`, `hook_scope=global`), but the checkout did not use it:
- windows: `eol_wt=w/crlf` (as without the step), so a golden-file or `git diff --exit-code` check that needs LF
  files fails only in lci (false red), and a check that needs CRLF passes only in lci.
- linux: `eol_wt=w/lf`.
- both: `hook_ran=no`; the planted step passes (false green, lci exit 0).

Any global key that a step sets for the checkout is lost the same way (`url.<base>.insteadOf`, `http.*` proxy or
`sslCAInfo`, `core.longpaths` on Windows, `protocol.version`, `core.sshCommand`); not each one was tested.

Cause: the step wrote the leg's global config (`GIT_CONFIG_GLOBAL`, `internal/runner/gitconfig.go:85`, ADR 0139),
but the checkout shim runs git with lci's own process env: `internal/shims/overlay.go:372` (`gitEnvIn`, used by
`gitEnv`/`gitOut` of the fresh checkout, `internal/shims/fresh.go:122`) builds the env from `os.Environ()` plus
`shimGitEnv`. So its git reads the user's global config and not the leg file. ADR 0139 says "Every step process
(also the shims) gets `GIT_CONFIG_GLOBAL`".

Repro:

```
git clone -b fx/rz-min-cocrlf2 https://github.com/sankalphs/lci-difftest && cd lci-difftest
lci run --json --isolate --parallel 1
```

Windows host: job `eol` marker `eol_wt=w/crlf` (GitHub `w/lf`); job `hook` marker `hook_ran=no` (GitHub `yes`).
Linux host: `eol_wt=w/lf` (GitHub `w/crlf`), `hook_ran=no`.

Minimal workflow (`.gitattributes` without an eol rule):

```yaml
on: push
jobs:
  eol:
    runs-on: windows-latest
    steps:
      - run: git config --global core.autocrlf false
      - uses: actions/checkout@v4
      - shell: bash
        run: echo "DIFF::eol_wt=$(git ls-files --eol README.md | awk '{print $2}')"   # GitHub w/lf, lci w/crlf
```

Minimal fixture: `rz-min-cocrlf2`

Severity: medium. `git config --global core.autocrlf false` before checkout is a common Windows pattern; with
`--isolate` and `lci push` the Windows leg gets CRLF files where GitHub has LF.

Duplicates: none for the shim env. Related: closed #69 (fresh checkout git config; a comment there covers the
user's own global `core.autocrlf` on Windows isolated legs, a different input), open #762 and #676 (other symptoms
of the per-leg file).

## Fixtures

| fixture | GitHub run | windows | linux |
|---|---|---|---|
| rz-git1 (first publish) | 49325406344 | broken attempt: fail-fast cancelled the Windows legs; `bash -e` stopped the script | same |
| rz-git1 | 49325851911 | DIFF: export HOME (GIT_CONFIG_GLOBAL over a script HOME), `git_env` (#762), `global_list_rc`, `gr_home_file`, `safe_dirs`, identity, `init_branch`, `bare_refs` (see Ruled out) | DIFF: export HOME (GIT_CONFIG_GLOBAL over a script HOME), `git_env`, `global_list_rc`, `gr_home_file`, `safe_dirs` |
| rz-iso1 (`--isolate`) | 49325868286 | DIFF: `core.symlinks` in local config only (#69 comment) | MATCH |
| rz-min-homeexport | 49325878684 | DIFF: script HOME not used | DIFF: script HOME not used |
| rz-min-xdgwrite (fake HOME runs only) | 49325839558 | DIFF: `job_after=leak` (comment candidate #209) | same |
| rz-min-homewrite | 49327244625 | lci leg red on the host `python3` Store stub (environment) | DIFF: script HOME not used, false green |
| rz-min-safedir | 49327257446 | DIFF: system `safe.directory=*` on the image (Ruled out) | same |
| rz-min-homewrite2 | 49327543050 | DIFF: script HOME not used, false green | same |
| rz-min-cocrlf (`--isolate`) | 49327555201 | MATCH by its `grep -c $'\r'` marker, which is wrong on windows-latest (4 for an LF file, see Notes) | DIFF: `lin_cr_lines` (checkout ignores the leg's global config) |
| rz-min-cocrlf2 (`--isolate`) | 49328684838 | DIFF: `eol_wt`, `hook_ran` (checkout ignores the leg's global config), false green | same |

## Comment candidates

- **#209** (checked on main 138b83f2): a step whose `env:` sets only `XDG_CONFIG_HOME` still writes the user's
  real `~/.gitconfig`. ADR 0139 skips `GIT_CONFIG_GLOBAL` for a step whose env names another global file ("so git
  writes there, as on GitHub"), but git writes `--global` to `$HOME/.gitconfig` whenever that file exists, or when
  the XDG file does not exist; it writes the XDG file only when `~/.gitconfig` is missing and the XDG file exists. So
  with `env: XDG_CONFIG_HOME: ${{ runner.temp }}/xdg` the step has no `GIT_CONFIG_GLOBAL` (`gcg_set=no`), and
  `git config --global rz.x leak` goes to the user's home. A later job of the run (and later runs, and the user's own
  git) then sees it: `job_after=leak` and the planted step `test "$(git config --get rz.x)" = leak` passes (false
  green). GitHub (run 49325839558, jobs 151781389306 ubuntu, 151781389397 windows): `job_after=unset`, the later
  job fails. Fixture `rz-min-xdgwrite` (branch `fx/rz-min-xdgwrite`):
  ```yaml
  jobs:
    write:
      runs-on: ubuntu-latest
      steps:
        - env: {XDG_CONFIG_HOME: '${{ runner.temp }}/xdg'}
          run: git config --global rz.x leak
    later:
      needs: write
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::job_after=$(git config --get rz.x || echo unset)"   # GitHub unset, lci leak
  ```
  Checked on Windows and WSL with lci run in a clone with `HOME` set to a scratch directory (`env HOME=<scratch>
  lci run --json --os-policy strict --no-cache --parallel 1`), so that the write could not reach the real home: after
  the run the scratch `.gitconfig` held `[rz] x = leak` on both OSes. A plain `lci run --json` writes the user's real
  `~/.gitconfig`. Cause: `internal/runner/gitconfig.go:66` returns without `GIT_CONFIG_GLOBAL` when the step's global
  file list differs from the host's; it would need to keep `GIT_CONFIG_GLOBAL` unless the step's own write target
  (`$HOME/.gitconfig` of the step, or its `GIT_CONFIG_GLOBAL`) differs from the host's.

## Notes

- The script-HOME finding could also go as a comment on open #762 (same cause, `GIT_CONFIG_GLOBAL` in every step env). It is
  written as its own finding: the symptom is different (no third-party action, a plain `export HOME`), and a fix of
  #762 that only renames the variable would not fix it.
- The checkout-ignores-global-config finding is likely a main-only change too: on 5b2d0a9 the step wrote the user's real `~/.gitconfig` (#209) and
  the shim's git read it. It was not A/B tested: the rules forbid a 5b2d0a9 build on a fixture that runs
  `git config --global`. So it has no "(main only)" in the title.
- The XDG case (comment candidate #209) was never run through the harness `win`/`linux` legs (they use the real
  home); only `publish` + `gh`, then the two scratch-HOME runs.
- Harness runs: `GIT_EDITOR` unset; Windows legs had `GIT_CONFIG_COUNT=1`/`http.postBuffer` in the lci env (difftest
  rule), so it reached the steps. The markers leave out `http.*` keys and the `GIT_CONFIG_COUNT/KEY_0/VALUE_0` names, so
  this does not change the results. WSL legs had no `GIT_CONFIG_*`.
- Host global git config: key names (Windows) and `~/.gitconfig` md5 the same before and after every run; WSL still
  has no `~/.gitconfig` and no `~/.config/git`.
- `--isolate` (`rz-iso1`): after the run the user clone has no `fxtag-rz-*` tag, no `rz.l`/`core.hooksPath` local
  key, one worktree, no stash and no `rzside` branch: the slot does not leak into the user's repository. The later job
  (same slot, `--parallel 1`) sees a clean clone, as on GitHub.
- Shared mode: a step's `git config --local` (for example `git config user.name "github-actions[bot]"` without
  `--global`, common in auto-commit workflows) writes the user's own `.git/config` and stays after the run. This is
  the shared work tree of ADR 0040/0079 (steps work in the user's clone); not tested on purpose and not reported.
- `rz-min-cocrlf` measured line ends with `grep -c $'\r' README.md`: on windows-latest it gave 4 after global
  `core.autocrlf false`, where the same setup in `rz-min-cocrlf2` gives `w/lf` by `git ls-files --eol`, so its
  Windows MATCH is not evidence. `rz-min-cocrlf2`
  uses `git ls-files --eol`.
- Not tested on purpose: `git config --system` writes (they target `%ProgramFiles%\Git\etc\gitconfig` on the
  Windows host, or need sudo on WSL, #208); raw `git config --show-origin` (the lci origin path holds the user name;
  scopes were printed instead); git-lfs (WSL has none, the GitHub images and the Windows host have it: environment).

## Checked and matching

- Identity: `GIT_AUTHOR_*`/`GIT_COMMITTER_*` env and `git -c user.name=... -c user.email=...` commits
  (`%an/%ae/%cn/%ce`); bare `git commit` on Linux (`bare_commit_rc`, "Author identity unknown"), both OSes.
- `git log -1 --format=%an/%ae/%cn/%ce` of the checkout commit; `git rev-parse --abbrev-ref HEAD` (on the branch);
  `git status --porcelain` empty after checkout; `core.autocrlf` scope (`system:true` on Windows, unset on Linux),
  `core.eol` unset; `core.hooksPath` unset.
- Global write then read in the next step (`--global --get`, plain `--get`, `--show-scope` = `global`); a later job
  sees none of the leg's values (`later_*=unset`); step `env: HOME:` keeps git on that HOME (`sh_file=yes`, value
  not seen later); `env -i ... HOME=d git config --global` writes `d/.gitconfig`.
- Hooks with `core.hooksPath .githooks` in a temp repo (hook runs, failing hook blocks the commit, `--no-verify`),
  lightweight and annotated tags, `git describe --tags`, push to a bare repo under `runner.temp` (rc and refs on
  Linux), `git worktree add` (count, branch), `git stash -u` / `pop`.
- `GIT_DIR` + `GIT_WORK_TREE` in a step env, used from `runner.temp` (HEAD = `github.sha`, file count, status).
- `--isolate` (`rz-iso1`): branch, log count, shallow, tags, `git describe`, `git branch -a`, `git remote -v`,
  upstream, local config names (except `core.symlinks`, below), workspace commit, tag, bare push, worktree, stash,
  local config, `git clean -fdx` (ignored and untracked files), `git reset --hard HEAD~1`; the later job: fresh clone
  (no tag, worktree, stash, local key, hooksPath, branch; clean status); planted tag check red on both.

## Ruled out

- `git_env=GIT_CONFIG_GLOBAL` in every step: open #762.
- `git config --global --list` exit 128 on GitHub (no global file) and 0 in lci; `--global --list` shows only the
  leg's keys and `include.path`: ADR 0139 Consequences.
- `gr_home_file`: a tool that reads `~/.gitconfig` directly does not see a value that `git config --global` wrote
  (the file is `RUNNER_TEMP/_github_home/.gitconfig`): ADR 0139.
- `safe.directory`: GitHub images (ubuntu and windows) have `safe.directory=*` in the system config, before and after
  checkout (`rz-min-safedir`, run 49327257446); the hosts have none. Host system config (environment), like the image
  tool versions.
- Windows: `user_name_set=yes`, bare `git commit` passes (`bare_commit_rc=0`), `git init` branch `main` (GitHub
  `master`), and one more ref (`HEAD`) in the bare repo of `git ls-remote`: host git config (identity in the user's
  global config, `init.defaultbranch` in the host system config); environment (ADR 0032).
- Windows `--isolate`: `core.symlinks` in the local config of the clone: comment already on #69.
- `rz-git1` first publish (run 49325406344): fixture errors (no `fail-fast: false`, `bash -e`); rerun as the second
  publish of the same branch (run 49325851911, which started normally).
