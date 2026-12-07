# YQ findings: odd host paths and names

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (same commit 5b2d0a9).

Method:
- Fixture `fixtures/yq-paths` (branch fx/yq-paths): bash, pwsh, python, sh, cmd steps; `working-directory`
  (relative, expression, pwsh); local composite + node24 actions; `hashFiles` (5 forms); GITHUB_PATH/ENV
  (multiline)/OUTPUT writes; `${{ github.workspace }}` in env and in script text; actions/cache save/restore;
  upload/download-artifact (relative and absolute path); a local reusable workflow call; matrix; `checkout path:`;
  a planted failing job. `fixtures/yq-paths2` adds `ctx.yml` (repository, owner, ref, origin, workspace name).
- GitHub reference: yq-paths run https://github.com/sankalphs/lci-difftest/actions/runs/47847287747 (sha f38e528),
  yq-paths2 ctx run https://github.com/sankalphs/lci-difftest/actions/runs/47847894978 and main run
  https://github.com/sankalphs/lci-difftest/actions/runs/47847894986 (sha 54188ee). The harness report
  (out/yq-paths/report.md) shows lci on a plain path = GitHub, except the known `checkout path:` gap (ADR 0040,
  shared mode) and the `call` umbrella row.
- Driver `findings/yq_run.py`: clones a local copy of the fixture into an odd directory (`git clone --no-hardlinks`,
  origin reset to the GitHub URL, the branch unpushed as in the harness), runs
  `lci run --json --os-policy strict --no-cache --parallel 1 [--isolate]` there (or from another spelling of the
  path: junction, subst, UNC, short name, other case) and compares every job, step outcome, marker and gap with
  the plain-path lci run on the same host and mode. Logs: findings/out_yq_2.log (Windows batch), out_yq_3.log
  (yq-paths2 publish/gh), out_yq_4.log (minimal fixtures publish/gh), out_yq_5.log (WSL batch), later ones below.
- Host note: free commit memory was ~1.6 GB during the runs (other children). Some legs failed with
  0xC0000142 / "The paging file is too small" (pwsh, bash). Every case with a diff was run again; such diffs are
  not reported.

## 1. Run from a path through a symlink or junction: every hashFiles() is '' with no error, and (Windows) actions/cache saves nothing

- OS: both (Linux: a symlinked directory reached with `cd`; Windows: a junction or a directory symlink). Shared
  mode only; `--isolate` legs run in a slot and match.
- lci: 5b2d0a9 (Windows and WSL).
- Minimal fixture: `fixtures/yq-min-linkroot` (branch fx/yq-min-linkroot), GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/47849516455: `hashFiles('data/a.txt')` =
  `4bb706b9...c880` on both OSes; `actions/cache` save + `actions/cache/restore` in a later job: `hit=true`,
  file restored.

```yaml
- uses: actions/checkout@v4
- shell: bash
  run: |
    echo "DIFF::h_all=${{ hashFiles('**') }}"
    echo "DIFF::h_lit=${{ hashFiles('data/a.txt') }}"
    mkdir -p cachedir && echo "c-$RUNNER_OS" > cachedir/c.txt
- uses: actions/cache@v4
  with: {path: cachedir, key: "yqlr-${{ runner.os }}-${{ github.run_id }}-${{ github.run_attempt }}"}
# job restore (needs: save): actions/cache/restore@v4 with the same key, then print cache-hit and the file
```

- Steps: `findings/yq_1_linkroot.sh` (Linux: clone to `target`, `ln -s target link`, `cd link`, `lci run`) and
  `findings/yq_1_linkroot.ps1` (Windows: `mklink /J link target`).
- Actual, Linux (out_yq_8.log):
  - `cd target; lci run`: `h_lit=4bb706b9...c880`, `hit=true` (same as GitHub).
  - `cd link; lci run`: `h_lit=` (empty), `h_all=` (empty); cache `hit=true`. Run ok, no warning.
- Actual, Windows (yq-paths junction case, out_yq_2.log; cwd `...\yq\w\jlink` = junction to `jtarget`): all five
  hashFiles markers `''` (relative `**/*.txt`, `data/**`, `data/a.txt`, `./data/sub/*.txt`, absolute
  workspace path), `call_hash` in the called workflow `''`, and in the `after` job `cache-hit` `''` (restore
  missed; plain path: `true`). Directory symlink (`mklink /D`, case `wsymlink`, out_yq_10.log): the same 7
  markers `''`. `junction_iso` and `wsymlink_iso` match the plain run (the slot is a real directory).
- Actual, Windows repro (`findings/yq_1_linkroot.ps1`, out_yq_11.log; fixture yq-min-linkroot):
  - cwd `%TEMP%\yq-lr\target`: `hit=true`, `h_lit=4bb706b9...c880` (same as GitHub).
  - cwd `%TEMP%\yq-lr\link` (junction): `hit=` (empty), `h_lit=` (empty), `h_all=` (empty); `ok=True`, no
    warning. lci writes the run log to `target\.git\lci\runs` (it resolves the link there, but not for hashFiles
    or the cache).
- Expected: the same values as from the plain path (and as on GitHub): the workspace is the same directory.
- Impact: a false result with ok: true. Cache keys with `hashFiles(...)` all collapse to the same key (`-` + ''),
  so caches restore stale content across lockfile changes; steps that test `hashFiles(...) != ''` skip.
  Projects under a symlinked home/projects dir, a Windows junction (e.g. a moved folder) or a Dev Drive
  junction hit it with no hint.
- Likely cause: `config.FindRoot` (internal/config/config.go:677) keeps the cwd text (Go `os.Getwd` takes `$PWD` on
  Unix; on Windows the junction spelling), so GITHUB_WORKSPACE/the hashFiles root is the link path (lci's own
  `log_dir` is the resolved path). `hashFiles` then sees an odd root: `walkStarts` (internal/expr/hashfiles.go:630)
  returns ok=false for a root that `os.Lstat` reports as a link, and the full walk `filepath.WalkDir(root)`
  (hashfiles.go:199) does not descend into a root that is a link. Windows cache: `globFolded`
  (internal/shims/cache.go:328) walks `g.base` (the root) with `filepath.WalkDir` too, so `path: cachedir` matches
  nothing and the save stores nothing. Fix idea: `filepath.EvalSymlinks` (and a junction resolve on Windows) of
  the root once, or walk `root + string(os.PathSeparator)`.
- Duplicate check: sankalphs/lci #274 (a link inside the pattern path, not the workspace root) and #275
  (--follow-symbolic-links with a junction in the tree); Sathvikar01/lci #240 (in-workspace junction), #641 (watch
  with a symlinked root, other feature). None covers the workspace root itself: new. Possibly the same fix area as #274.
- Also (Linux batch rerun with PWD set as a shell sets it, out_yq_9.log, res case `symlink`): yq-paths through
  `~/yq/w/llink -> ltarget`: `hash_txt`, `hash_data`, `hash_lit`, `hash_dot`, `hash_ws`, `call_hash` all `''`;
  `symlink_iso` matches. (`h_all` = `hashFiles('**')` differs from GitHub anyway: it hashes `.git`.)
- Severity: medium (silent wrong result with ok: true; links to a work dir are common).

## 2. Linux: a local node action fails when the clone path holds a double quote (lci drops the quote from the script path)

- OS: linux (a Windows path cannot hold `"`). Shared and `--isolate` (the slot keeps the folder name).
- lci: 5b2d0a9 (WSL).
- Fixture: `fixtures/yq-paths` (branch fx/yq-paths), step `uses: ./.github/actions/nodeact` (`runs.using: node24`,
  `main: index.js`). GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47847287747: the node action
  passes (`node_out=nodeown/beta`, `node_env=alpha`, `node_path=nodepath-ok`).
- Steps: `findings/yq_2_nodequote.sh` (clone fx/yq-paths to `~/yq-nq/plain` and to `~/yq-nq/q"x`, run
  `lci run --json --os-policy strict --no-cache --workflow main.yml --job paths` in each). Output: out_yq_7.log.
- Actual (`/home/sankalp/yq/w/it's"q"`, batch case `quote`):
  ```
  ./.github/actions/nodeact: running with node 24.23.0 from the lci tool cache
  Error: Cannot find module '/home/sankalp/yq/w/it'sq/.github/actions/nodeact/index.js'
  ```
  The step fails (exit 1); its outputs, GITHUB_ENV and GITHUB_PATH writes are lost. The same in `quote_iso`,
  `par_combo` and in the plain-path-free repro (`q"x`). Bash, sh, pwsh, python and composite steps in the same path
  pass.
- Expected: the action runs, as from a plain path (the path is valid; node gets it as one argv entry).
- Likely cause: `runNode` (internal/runner/action.go:519) builds `Args: "\"" + scriptPath + "\""` as one command
  string; on Unix `executor.SplitArgs` (internal/executor/args.go:35) reads each `"` in the path as a quote and drops
  it. Fix: escape `"` and the backslashes before it
  (as SplitArgs expects), or pass argv directly on Unix. Post scripts of node actions use the same code.
- Duplicate check: sankalphs/lci: none ("node action quote", "double quote path", "Cannot find module" -> #334 is
  module resolution of runs.main, other cause). Sathvikar01/lci #505 (custom shell templates break on quoted paths)
  is the shell-template side; this is the node-action argv. New. Severity low (rare path).

## 3. A repository git refuses (safe.directory "dubious ownership", e.g. a UNC path): lci runs it as a non-git folder with no warning; --isolate and status give a wrong cause

- OS: both. Windows: cwd `\localhost\C$\Users\...\yq\w\utarget` (a UNC path; Git for Windows refuses
  non-local repositories). Linux: `GIT_TEST_ASSUME_DIFFERENT_OWNER=1` (git's switch for the same check; real
  cases: a clone owned by another user, an external disk, a network share).
- lci: 5b2d0a9.
- Fixture: `fixtures/yq-min-owner` (branch fx/yq-min-owner). GitHub runs
  https://github.com/sankalphs/lci-difftest/actions/runs/47849527370 (plain.yml: `sha_len=40`,
  `ref=refs/heads/fx/yq-min-owner`) and https://github.com/sankalphs/lci-difftest/actions/runs/47849527643
  (filtered.yml, `branches: ['fx/**']`).
- Steps: Linux `findings/yq_3_owner.sh` (output out_yq_6.log). Windows `findings/yq_3_unc.ps1` (output
  out_yq_16.log): clone to `%TEMP%\yq-unc
`, then run `lci plan/run/run --isolate/status --json` from the local
  path and from `\localhost\C$\...\yq-unc
`. Also yq-paths cases `unc`, `unc_iso` (out_yq_13.log).
- Windows repro result: local path: `sha_len=40`, isolate ok, status ok. UNC path: `git rev-parse HEAD` =
  `fatal: detected dubious ownership ...`; plan `git.sha=''`; run ok with `sha_len=0`, `ref=` and
  `filtered_ran=yes`; isolate `run.job_failed` with the checkout text below; status `guard.no_result`.
- Actual (same on both hosts):
  - `git rev-parse HEAD`: `fatal: detected dubious ownership in repository at ...`.
  - `lci plan --json`: ok true, `git: {"branch": "", "sha": "", ...}`, no warning.
  - `lci run --json`: ok true; the workflow sees `github.sha` = '' (`sha_len=0`) and `github.ref` = ''; the run is
    green. The Windows yq-paths run from UNC is green with all markers equal.
  - `lci run --json --isolate`: every checkout fails: `checkout: the repository is not a git repository; an
    isolated leg needs a commit to fetch` (run.job_failed, failures[].code "").
  - `lci status --json`: `guard.no_result`, `... is not a git repository with a commit`, hint `git init and
    commit, then run: lci run --json`.
  - Windows: run logs go to `%LOCALAPPDATA%\lci\repos\<hash>\runs` instead of `.git\lci\runs`.
- Expected: lci says that git refuses the repository and shows git's message/hint (`git config --global --add
  safe.directory ...`), as an error code, before it runs; at least a warning and no green run with an empty sha.
  The hint "git init and commit" is wrong for a repository that has commits.
- Likely cause: lci treats any failure of its git queries as "no repository". `freshCheckout`
  (internal/shims/fresh.go:38) sees `c.Git.SHA == ""`; `readLocal` (internal/cli/github.go:90-92) maps a
  `git.Head` error to `guard.no_result` with the "git init and commit" hint. Git's stderr is dropped.
- Duplicate check: "dubious ownership", "safe.directory", "not a git repository" on both repos: only #301 (bare
  repository) and #225 (shallow clone). New.
- Severity: medium (a green run with an empty github.sha; the isolate and status errors point to the wrong cause).

## Fixtures

| fixture | branch | windows | linux | GitHub reference |
|---|---|---|---|---|
| yq-paths | fx/yq-paths | batch 1: 60 cases (30 paths x shared/isolate) | batch 1: 52 cases; batch 2: 6 reruns with PWD | harness `all`, out_yq_1.log; run 47847287747 |
| yq-paths2 | fx/yq-paths2 | batch 2: 56 cases (ctx + singles + reruns) | - | runs in out_yq_3.log |
| yq-min-linkroot | fx/yq-min-linkroot | yq_1_linkroot.ps1 | yq_1_linkroot.sh | out_yq_4.log (`h_lit 4bb706b9...`, hit true) |
| yq-min-owner | fx/yq-min-owner | UNC cases | yq_3_owner.sh | 47849527370, 47849527643 |

Driver: `findings/yq_run.py` (clone into the odd path, unpushed branch, `lci run --json --parallel 1`, compare the
normalized result with the plain path). Case files: yq_cases_win1.json, yq_cases_win2.json, yq_cases_wsl1.json,
yq_cases_wsl2.json. Driver logs: out_yq_2.log, out_yq_10.log (Windows), out_yq_5.log, out_yq_9.log (WSL).
All diffs against the plain case: out_yq_12.log (Windows batch 1), out_yq_13.log (Windows batch 2),
out_yq_14.log (WSL batch 1), out_yq_15.log (WSL batch 2).

## Comment candidates

- sankalphs/lci #274 (link inside a hashFiles pattern path): finding 1 is the same code area (`walkStarts` /
  `filepath.WalkDir` do not follow a link); a fix there may cover the root too.
- Sathvikar01/lci #505 (custom shell templates with quoted paths): finding 2 is the node-action side of the same
  quoting rule.
- Sathvikar01/lci #471, #473 (glob characters in the workspace path for cache/upload): look fixed in 5b2d0a9;
  relative cache/upload/download patterns match the plain run in `g[k]`, `par_combo` (Windows + Linux).

## Notes (not filed as findings)

- Remote URL with other letter case (`https://github.com/SankalpHS/LCI-Difftest.git`, case `url_case`):
  `github.repository` = `SankalpHS/LCI-Difftest`, also GITHUB_REPOSITORY_OWNER; GitHub gives the canonical
  `sankalphs/lci-difftest`. Expression `==` is case-insensitive, shell compares are not. lci cannot know the
  canonical name offline; maybe worth a plan warning.
- Origin that is a local path (`url_local`): `github.repository` = '' and no warning. The run passes.
- deep235 (Windows, 235-char work dir, `core.longpaths=true` in the clone and the repo config, cases
  `deep235`, `deep235_iso`; out_yq_17.log, diffs out_yq_18.log): matches the plain run in shared and isolate mode.

## Checked and matching

Each case: same jobs, step outcomes and markers as the plain path (except the folder-name markers `ws_base`,
`ws_parent_base`, by design), shared and `--isolate`.

- Windows: blank (`a b`), `$`, `#` + `%41` (`h#1%41`), `'`, `&`, `^`, `!`, `( )`, `= ,`, `[ ] { }` (relative
  patterns), leading `-`, unicode (`é漢😀`), `~1`-like real name (`LONGDI~1` as a real folder), mixed case,
  deep 190 chars, subst drive `Q:`, `--isolate` through a junction, a directory symlink and a short name, a repo dir
  name other than the repo name, remote URLs (https with credentials, ssh scp form, no `.git`, trailing `/`),
  branch names `fx/yq#h%41`, `fx/漢字-é`, `fx/a$b&c'd(e)!f`, `a/b/c/d/e/f/g/h`. No credential leak in the
  isolated origin.
- Linux (WSL ~): blank, `;`, `%`, `$HOME$(id)` + backtick, `#`, `'` (only with `"`, see finding 2, and in the
  `/mnt` combined name), leading `-`, unicode, deep 200 chars,
  `--isolate` through a symlink, a sub-directory cwd, `/mnt/c/...` (plain and odd name), https with credentials
  and ssh remotes, the same branch names.

## Ruled out (not lci bugs)

- `;` in a Windows clone path, `:` in a Linux clone path: the GITHUB_PATH entry `<ws>/tools` splits at the PATH
  separator, so `yqtool` is not found (bash/pwsh/sh/python which; cmd `call`). The runner adds the entry the same
  way; a tool on GitHub would split too. Cases `shell`, `semi`, `par_combo` (Windows), `colon`, `par_combo` (Linux).
- `%TEMP%` in a Windows clone path: pwsh runs `yqtool.cmd` through cmd.exe, and cmd expands `%TEMP%` inside the
  path ("The filename, directory name, or volume label syntax is incorrect"). The cmd step itself (`call yqtool`,
  lci's `CALL "{0}"` with the script in RUNNER_TEMP) works. pwsh/cmd behavior, not lci.
- Glob characters (`[k]`, `[b]`) in the clone path change only patterns that contain the workspace text:
  `upload-artifact path: ${{ github.workspace }}/out/top.txt` uploads nothing (the `[k]` is a character class), so
  the later download fails. A user glob pattern; GitHub's @actions/glob reads it the same way. All relative
  patterns (hashFiles, cache, upload/download) match the plain run. (lci's hashFiles is more lenient: the
  absolute `hashFiles(format('{0}/data/a.txt', github.workspace))` still hashes the file.)
- Newline in a Linux clone path: the scripts write the path into GITHUB_ENV / GITHUB_OUTPUT as NAME=value, which
  cannot hold a newline ("GITHUB_ENV: line 2: want NAME=value"), and hashFiles splits patterns at newlines.
  User-script and file-command format limits.
- Backslash in a Linux clone path: pwsh alone (no lci) cannot start in such a directory; it falls back to its
  install dir (`LOC=/home/sankalp/.local/opt/pwsh`, findings: wsl_pwsh_bs check). The pwsh and composite (pwsh
  step) failures in cases `bslash`, `par_combo` are pwsh's.
- UNC cwd (`\\localhost\C$\...`), cmd step: cmd.exe cannot use a UNC current directory ("UNC paths are not
  supported. Defaulting to Windows directory"), so `if exist data\sub\b.txt` is false. cmd's limit.
- Trailing dot / trailing blank in a Windows directory name: `git clone` refuses it ("could not create work tree
  dir ... Invalid argument"), and Windows refuses it as a process cwd (WinError 267). lci cannot be reached.
- Deep Windows path without core.longpaths: `git clone` fails above ~190 chars (pack/hook files > 260); a 190-char
  work dir matches the plain run in shared and isolate mode. With core.longpaths a 235-char work dir matches too (see Notes).
- Host memory: 0xC0000142 / "The paging file is too small" step failures (tilde, deep190_iso, url_case first runs):
  reran, match.
- `ws_base` / `ws_parent_base` (workspace folder names): lci uses the local folder name (shared) or
  `lci-slots/<key>/w/<local folder name>` (isolate); GitHub `<repo>/<repo>`. Design (ADR 0030/0122).
- `checkout path:` in shared mode: gap `unsupported:checkout-path` (ADR 0040); `--isolate` supports it and matches
  GitHub in every path.
- Windows 8.3 short-name cwd (`...\w\LONGDI~1
epo` for `longdirectoryname`, case `short`): GITHUB_WORKSPACE
  and the step cwd keep the short spelling (cmd `cd` prints it; bash/python cwd checks match), but pwsh's
  Get-Location expands it, so `(Get-Location).ProviderPath -eq $env:GITHUB_WORKSPACE` is False. pwsh does this
  without lci too (`pwsh -Command (Get-Location).ProviderPath` started in the short path prints the long name).
  pwsh behavior. (lci writes its run log under the long name; no effect on steps.) A mixed-case cwd keeps its
  case in GITHUB_WORKSPACE, with no marker difference.
