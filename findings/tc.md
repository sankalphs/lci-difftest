# TC: hard repository content, step output encoding, permissions and cleanup

lci 5b2d0a9 on both hosts (Windows `0.0.0-dev+5b2d0a9`, WSL Ubuntu-26.04 `0.0.0-20261206211229-5b2d0a9df5d2`). Driver: `findings/tc_tool.py` (private
`LCI_STATE_DIR`/`LCI_ACTIONS_DIR` under `%TEMP%\tc` and `/tmp/tc`; `all2` runs each lci leg twice in the same
clone path, for slot reuse).

## 1. (Windows) --isolate: names ending in a dot or a space that a step leaves in the slot survive into the next run's "fresh workspace" (dirty tree, false red)

- OS: Windows. lci 5b2d0a9 (the same code is on main 4e2d132b). Severity: medium (false red on every later run of
  that leg, a polluted workspace with no warning, slot reuse lost for good).
- GitHub (every job starts on a new runner): https://github.com/sankalphs/lci-difftest/actions/runs/48253959242 —
  `entries=.git .gitattributes .github README.md difftest.json`, `status=[]`, job success.
- lci, second `lci run --isolate` (the first run passed and left the names): `entries=... gen. notes  report.`,
  `status=[?? "notes " ?? report. ]`; the clean-tree check fails (exit 1). The checkout note says:
  `checkout: the workspace of the last run is not reused: checkout: git clean -ffdxq: exit status 1: warning: could
  not open directory 'gen./': No such file or directory`, then `fetched 1 commit(s) ... into the fresh workspace`.
- Such names are easy to make on Windows: Git Bash (MSYS) keeps them (`echo hi > 'report.'`, `> 'notes '`), as do
  Linux-made archives and tools that use `\\?\` paths. A plain `out/` dir in the same step is removed as expected.
- Minimal fixture `fixtures/tc-min-slotdot` (`lci_args: --isolate --parallel 1`):

```yaml
jobs:
  build:
    runs-on: windows-latest
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - run: test -z "$(git status --porcelain --ignored)"
      - run: echo hi > 'report.'; echo hi > 'notes '; mkdir -p 'gen.' && echo hi > 'gen./x.txt'
```

- Repro: `python findings/tc_tool.py all2 tc-min-slotdot` (two lci runs in the same clone path; the second is
  compared). Linux legs match (checked again in one WSL session: the slot was reused and `entries`/`status` were
  clean).
- Likely cause: `internal/shims/fresh.go` checkout. The scrub's `git clean -ffdxq` (scrubClone) fails on these names
  (Git for Windows uses Win32 paths), so the checkout falls back to "Any other directory is emptied": `os.RemoveAll(
  filepath.Join(dir, e.Name()))` (5b2d0a9 line 147; main line 232). Win32 path normalization strips the trailing dot
  or space, so `RemoveAll` finds no file and returns nil; the entry stays and no error is reported. The #505 fix
  (`osPath` in `internal/shims/osname_windows.go`, closed after 5b2d0a9) is used only by the cache and artifact shims,
  not by this loop. (A RUNNER_TEMP that holds such names is removed: RemoveAll of the parent dir works.)
- Duplicates: #428 (Linux, read-only dir in the slot: an error, not a silent leftover), #427 (runner.workspace),
  #505 (same Win32 cause in cache/artifact shims). Searches "slot leftover", "trailing dot", "trailing space" on both
  repositories: no match.

## 2. (Windows) hashFiles() over names that end in a dot or a space, or a file named `nul`: the step fails, or the hash is '' or wrong; GitHub hashes the files

- OS: Windows. lci 5b2d0a9 (no change in `internal/expr/hashfiles.go` on main 4e2d132b). Severity: low-medium (a
  cache key such as `hashFiles('**/*.lock')` fails the step when any matched dir holds such a name; silent wrong
  hashes for `nul`).
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/48254127356 (windows-latest; files made by Git
  Bash in an earlier step, each `hashFiles` in its own `continue-on-error` step):

| pattern | GitHub | lci |
|---|---|---|
| `dot.` | `e9b13f...` (hash of `hi\n`) | step fails: `hashFiles: GetFileAttributesEx ...\dot.: The system cannot find the file specified.` |
| `dd./in.txt` | `e9b13f...` | `''` (no error) |
| `dd./*` | `e9b13f...` | step fails |
| `t/**` (dir holds `t/x.`) | `355a36...` | step fails |
| `nul` (real file) | `e9b13f...` | `5df6e0...` (hash of an empty file: lci reads the NUL device) |
| `s/*` and `s/**` (dir holds only `s/x `, trailing space) | `e9b13f...` | step fails (`fixtures/tc-min-hashsp`, https://github.com/sankalphs/lci-difftest/actions/runs/48276200261) |
| `t/sub/con.txt`, `t/aux.txt`, plain | equal | equal |

- Minimal workflow (`fixtures/tc-min-hashnames`, shared workspace, `--parallel 1`):

```yaml
    runs-on: windows-latest
    defaults: {run: {shell: bash}}
    steps:
      - run: echo hi > 'dot.'; echo hi > nul; mkdir -p dd. && echo hi > 'dd./in.txt'
      - run: echo "${{ hashFiles('dot.') }}"        # lci: step fails
      - run: echo "[${{ hashFiles('dd./in.txt') }}]" # lci: []
      - run: echo "${{ hashFiles('nul') }}"         # lci: hash of an empty file
```

- Repro: `python findings/tc_tool.py
  all tc-min-hashnames`. Linux legs match.
- Likely cause: hashFiles stats and opens plain Win32 paths (`os.Lstat`/`os.Open` in `internal/expr/hashfiles.go`,
  lookupEntry and the hash loop); Win32 normalization drops a trailing dot or space and maps `nul` to the device.
  GitHub's hashFiles (Node, libuv) reaches the real names. The #505 fix (`osPath`, `walkDir` in
  `internal/shims/osname_windows.go`) covers only the cache and artifact shims; hashFiles is another site of the same
  cause.
- Duplicates: #505 (closed 2026-12-09, after 5b2d0a9; cache/artifact only), #280 (pattern text), #274/#380 (links).
  Searches "hashFiles nul", "hashFiles reserved", "trailing dot": no other match. #505 closed after 5b2d0a9, so it is
  not a comment candidate; its fix did not touch hashFiles (checked on main).

## 3. (Windows) --isolate: a reused slot keeps the read-only attribute and a case-only rename that a step made to tracked files; the next run fails to write them (false red)

- OS: Windows (Linux legs match: modes come back 644/755). lci 5b2d0a9; the scrub code is the same on main
  (`update-index -q --refresh`, then `checkout --force`). Severity: medium (false red on every later run until the
  slot is deleted; seen as a permission error far from its cause).
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/48254318414 — `w_data=yes`, `w_ini=yes`,
  `names=Readme.md ...`, `append=ok`, job success.
- lci, second `lci run --isolate` (note: `checkout: reused the workspace of the last run of this leg; only changed
  files are written`): `w_data=no`, `w_ini=no` (read-only), `names=README.md ...` (the case of the last run), and
  `echo appended >> data.txt` fails the step (exit 1). The first lci run matched GitHub.
- Minimal fixture `fixtures/tc-min-slotmode` (`lci_args: --isolate --parallel 1`):

```yaml
    runs-on: windows-latest
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - run: |
          echo "DIFF::names=$(ls | tr '\n' ' ')"
          echo appended >> data.txt
      - run: |
          git checkout -- data.txt
          attrib +r data.txt
          mv Readme.md tmp.md && mv tmp.md README.md
```

- Repro: `python findings/tc_tool.py all2 tc-min-slotmode` (the second lci run is compared).
- Linux check in one WSL session (`/tmp` is tmpfs): the second run logged `checkout: reused the workspace of the
  last run of this leg`, and `data.txt=644 conf/app.ini=644 docs=755 secret.txt=644`, `names=Readme.md ...`: Linux
  matches GitHub. (Script: two `lci run --isolate` in one `wsl bash` call.)
- Likely cause: `scrubClone` in `internal/shims/fresh.go` (5b2d0a9 ~line 696, main ~line 1202) runs `git update-index
  -q --refresh` so that "a file whose stat data changed but not its content" is not written again. On Windows the
  read-only attribute and the name case are not in git's stat data, so the refresh accepts the file and `checkout
  --force` leaves it as the last run left it. Build tools that mark outputs read-only (or `attrib +r`, `chmod a-w` in
  Git Bash) and case-only renames by code generators hit this. GitHub: every job gets a new clone.
- Duplicates: #145 (slot keeps git state: assume-unchanged, index v4, ...), #428 (read-only dir, untracked, Linux),
  #476 (line endings after a .gitattributes-only commit: same "only changed files are written" design). Searches
  "attrib", "read-only slot", "case rename slot": no match. #145, #428 and #476 closed after 5b2d0a9 (no comment
  candidates); the scrub code on main still has this shortcut.

## 4. (low, Linux) RUNNER_TEMP is mode 0700 in lci; GitHub's is 0755

- OS: Linux (WSL). lci 5b2d0a9; main still makes it with `os.MkdirTemp` (`internal/executor/local.go`, also the
  per-leg `lci-tmp-*` OS temp dir). Severity: low.
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/48254120420 — `rt_mode=755`. lci: `rt_mode=700`.
  All other modes match (umask 0022, workspace 755, GITHUB_OUTPUT/ENV/STEP_SUMMARY/event file 644, script 644, new
  file 644, new dir 755, tracked 644/755, `mktemp` 600, python umask 0022).
- Effect: a process of another user cannot read files that a step puts in `runner.temp` (for example `sudo -u
  postgres psql -f "$RUNNER_TEMP/init.sql"`, or a container job whose image runs as a non-root user and reads the
  step script under `/__w/_temp`). Not run locally: WSL has no passwordless sudo, and Docker is not running.
- Fixtures `fixtures/tc-perm`, minimal `fixtures/tc-min-rtmode`:

```yaml
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::rt_mode=$(stat -c %a "$RUNNER_TEMP")"
```

- `--hosted` (ADR 0083) was not checked for this mode.
- Duplicates: searches "RUNNER_TEMP 700", "RUNNER_TEMP permission": none.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| tc-slotnames (`--isolate`, run twice) | diffs: slot leftovers (finding 1), hashFiles fails (finding 2) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48253617667 |
| tc-min-slotdot (`--isolate`, run twice) | diffs: finding 1 | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48253959242 |
| tc-min-hashnames | diffs: finding 2 | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48254127356 |
| tc-min-slotmode (`--isolate`, run twice) | diffs: finding 3 | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48254318414 |
| tc-perm | MATCH | diff: `rt_mode` (finding 4) | https://github.com/sankalphs/lci-difftest/actions/runs/48254120420 |
| tc-enc | diff: NUL output into env (#123) | diff: same (#123) | https://github.com/sankalphs/lci-difftest/actions/runs/48274979200 |
| tc-min-hashsp | diffs: finding 2 (trailing space) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48276200261 |
| tc-min-rtmode | MATCH (no Windows job) | diff: finding 4 | https://github.com/sankalphs/lci-difftest/actions/runs/48276207451 |
| tc-names-star (`*`, `<`, `|`, `con.txt`) | host clone fails (`invalid path 'c/a<b.txt'`); GitHub windows checkout fails too | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48276181847 |
| tc-names-fdcase (file `c/foo` + dir `c/FOO/`) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48276190542 |
| tc-enc2 | diff: `after_bad` (#309) | diff: same (#309) | https://github.com/sankalphs/lci-difftest/actions/runs/48275214546 |

Logs: `findings/out_tc_1..6.log` (no tokens). Driver: `findings/tc_tool.py` (`all2` = two lci runs per leg).

## Comment candidates

- None. The related issues (#123, #145, #309, #427, #428, #476, #505) were closed after 5b2d0a9
  (2026-12-06T21:12Z), so no comment is proposed. #309 already has the `FF FE` stdout comment.

## Notes

- Root cause shared by findings 1 and 2 (and #505): Win32 path normalization drops a trailing dot or space and maps
  `nul` to the device, unless the path has the `\\?\` prefix. Git Bash (MSYS) makes such names easily, for example
  `cmd > nul` habits in Git Bash make a real `nul` file. The #505 helper `osPath` could serve hashFiles and the
  checkout emptying loop too.
- Finding 3 is the same scrub shortcut as #476 (closed): "only changed files are written". On Windows the read-only
  attribute and the case of a name are not in git's stat data.
- A slot that holds `nul` (no trailing dot) is emptied correctly; so are `aux/`, `sub/con.txt` and a 420-char deep
  path (fallback `os.RemoveAll` handles long paths).
- WSL has no passwordless sudo and no running Docker, so the effect of finding 4 was not run locally.
- Reserved names and case twins: XU covered `aux.txt`, `a:b.txt`, `dot.`, `space `, `nul.txt`, `q?.txt` (xu-names-bad,
  GitHub windows-latest fails that checkout: https://github.com/sankalphs/lci-difftest/actions/runs/47759639331) and
  file twins / dir twins (xu-names-case, -iso). TC added `*`, `<`, `|`, `con.txt` (tc-names-star) and a file/dir
  collision by case (tc-names-fdcase). These branches were built with `git update-index --cacheinfo` blobs
  (`findings/xu_pub.py` "extra"), not from WSL: the names never exist on the Windows disk, and WSL has no git
  credentials. The README of each fixture says so.

- Cleanup (2026-12-09): deleted `%TEMP%\tc` (clones, private state/actions dirs, scratch repos e1-e4, junction
  target), the 5 `%TEMP%\lci-slots\<key>` slots of my runs (they held `dot.`/`sp ` names; removed with Git Bash
  `rm -rf`), `%TEMP%\tc_issues.json`. WSL: `/tmp/tc`, the tc slots and the leaked `/tmp/lci-*` dir were gone (the WSL
  VM restarted, `/tmp` is tmpfs); checked with `ls`. No secrets, variables or environments were made.
- Left on purpose: branches `fx/tc-*` (11) on sankalphs/lci-difftest; `fixtures/tc-*` (11, a few KB each); `out/tc-*`;
  `findings/tc.md`, `findings/tc_tool.py`, `findings/out_tc_1..6.log` (no tokens).

## Checked and matching

- tc-names-fdcase: GitHub windows-latest checks out `c/foo` (file) and drops `c/FOO/bar.txt` (`status=[ D c/FOO/bar.txt ]`);
  lci Windows (host clone) gives the same; Linux keeps both on both sides.
- tc-names-star: Linux MATCH; Windows cannot hold the names on GitHub or on the host (environment).
- Junctions made by a step (`mklink /J`) to a dir outside the workspace, in the workspace, in `node_modules` and in
  `runner.temp`: the slot scrub (`git clean`), the fallback `os.RemoveAll` (with a `dot.` file to force it) and the
  RUNNER_TEMP removal do not follow them; the target files stay (local runs, Windows).
- RUNNER_TEMP that holds `nul`, `dot.`, read-only attribute files and a read-only attribute dir: removed after the
  leg (Windows, local runs).
- Linux modes: umask 0022 (bash and python), workspace 755, GITHUB_OUTPUT/ENV/STEP_SUMMARY/event file 644, step
  script 644, new file 644, new dir 755, tracked 644 and exec 755 (`./run.sh` runs), `mktemp` 600, TMPDIR unset,
  owner of workspace and RUNNER_TEMP is the step user.
- `--isolate` slot on Linux (slot reuse seen in the note `reused the workspace of the last run`): tracked files made 444/600 and a tracked dir made 555 come back 644/755 in the next run;
  a case-only rename comes back as the commit has it.
- hashFiles on Windows over `t/sub/con.txt` and `t/aux.txt` (Windows 11 does not map these to devices): equal.
- Output bytes: NUL inside a line (`DIFF::nul_mid=a\0b` kept raw on both), a line that starts with NUL (no marker on
  both), backspace and VT kept, `::add-mask::sec\0ret` masks nothing on both, `::notice` after a NUL line, a last
  line without a newline; `toJSON` of a set-output value with a NUL (both cut it to `a`); Python stdout encoding
  `cp1252` (Windows) and `utf-8` (Linux), errors `surrogateescape`, raw bytes `caf\xc3\xa9 \xe9`. All match.

## Ruled out

- tc-enc `outputs seen later`: a set-output value with a NUL read into step `env:` fails the step start in lci
  (GitHub cuts the value): #123 (closed 2026-12-07, after 5b2d0a9).
- tc-enc2 `after_bad`: stdout that starts with `\xff\xfe` is read as UTF-16 by GitHub, so the next marker is lost
  there; lci keeps the bytes: #309.
- Linux: a read-only tree (`chmod -R a-w`) in `runner.temp` stays in `/tmp/lci-*` after the run (Close ignores the
  RemoveAll error): the #428 class, fixed on main by `removeTree` (`internal/executor/removetree.go`).
- Shared workspace: files a step leaves (and git-ignored files of the user tree) stay for later runs: design (ADR
  0030/0040). `--isolate` ignored files: uk-ign-iso (UK).
- Locale, `LANG`/`LC_ALL`, console code page, `chcp`, Python `PYTHONIOENCODING`: XY, UK (#144 and host environment).
- `\r` progress lines (#236), lines over 64 KiB (#409, #410), ANSI colour codes (XY): not rerun.
- `.gitattributes` eol/text/binary, exec bit, long paths over 260 chars on the Windows host clone, NFC/NFD: WU, YV,
  UK (#475, #476, #477; host Git has no `core.longpaths`). `export-ignore`: only `git archive` (#377). Empty dirs:
  git does not store them.
