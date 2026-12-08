# WU: work tree after checkout (line endings, paths, symlinks, modes)

lci 5b2d0a9 (Windows `lci 0.0.0-dev+5b2d0a9`, WSL `~/.local/bin/lci`). Host Git 2.55.0.windows.3 (system
`core.autocrlf=true`, `core.symlinks=false`, no `core.longpaths`); WSL Git 2.53.0 (no core keys).
Publisher: `python findings/wu_pub.py all <fixture>` (raw blobs from `fixtures/<name>/wu.json`).

## 1. --isolate: a committed CRLF file under a `text`/`eol=lf` rule is copied as an "uncommitted change" and checked out with LF; GitHub keeps CRLF (false green)

- OS: both (`lci run --isolate`; also `isolate: true` in `.lci.yml`). Shared mode matches. `lci push` refuses the
  tree (git status shows ` M`), so only `run` is hit.
- lci version: 5b2d0a9.
- Severity: medium. A repository that added `*.sh text eol=lf` (or `* text eol=lf`) after it committed CRLF files
  is common. Each such file is " M" in `git status` right after a clone, with no user edit. A Linux step that runs the
  CRLF script fails on GitHub (`set: Illegal option -`) and passes in lci. A byte-compare test sees other bytes.
- Minimal fixture: `fixtures/wu-min-eolnorm-iso` (`--isolate`), control `fixtures/wu-min-eolnorm` (shared: MATCH).

```yaml
# .gitattributes: "*.sh text eol=lf"
# run.sh: committed blob "set -eu\r\necho DIFF::ran=yes\r\n" (CRLF in the index)
on: push
jobs:
  crlf:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - run: |
          echo "DIFF::status=$(git status --porcelain | tr '\n' ';')"
          echo "DIFF::eol=$(git ls-files --eol run.sh | cut -f1 | tr -s ' ')"
          echo "DIFF::cr=$(tr -cd '\r' < run.sh | wc -c)"
      - name: committed CRLF script (planted, fails on Linux)
        run: sh run.sh
```

- Steps: `python findings/wu_pub.py all wu-min-eolnorm wu-min-eolnorm-iso`. By hand: clone `fx/wu-min-eolnorm-iso`,
  `git status --porcelain` (` M run.sh`, no edit), `lci run --json --isolate`.
- Expected (GitHub): `run.sh` keeps the committed CRLF (`cr=2`, `i/crlf w/crlf`); the ubuntu leg fails at
  `sh run.sh` (exit 2). https://github.com/sankalphs/lci-difftest/actions/runs/48019685211
- Actual (lci --isolate, Windows and WSL): `cr=0`, `i/crlf w/lf`; the ubuntu leg passes (`ran=yes`). The checkout
  log says `checkout: copied 1 uncommitted change(s) of the working tree into the workspace (ADR 0121)`. The user's
  file on disk still has CRLF, so the leg matches neither the user's tree nor GitHub.
- Same in the larger fixture `fixtures/wu-eol-iso` (`sh/crlf.sh`; `bat/crlf.bat` with `eol=crlf` is also copied, but
  its bytes come back the same). https://github.com/sankalphs/lci-difftest/actions/runs/48019233972
- Likely cause: `internal/shims/overlay.go:41` `readOverlay` / `workingTree` stage the work tree with `git add -A`
  semantics, so the clean filter normalizes the CRLF file to an LF blob that differs from HEAD's CRLF blob; `apply`
  (`overlay.go:86`, `read-tree --reset -u`) then writes that LF blob. Fix idea: skip a path whose work-tree bytes are
  what the checkout of HEAD writes (`git hash-object --no-filters` of the file equals the HEAD blob, or `git diff
  --quiet -- <path>` after `--renormalize`-free compare), or copy the raw bytes of changed files.
- Design check: ADR 0121 says the overlay stages "as `git add -A` would" and that "the clean filters and eol rules of
  the repository write the tree, those of the checkout write the files". That covers real edits. Here nothing was
  edited, and the stated goal (`overlay.go:24`: "an isolated run of a dirty tree then tests what the user sees, as a
  shared run does") breaks: the shared run (wu-min-eolnorm) has CRLF and MATCHES GitHub, the isolated run has LF.
- Duplicates: none. Related: #390 (a real uncommitted `.gitattributes` edit; here nothing was edited), #69, #193,
  Sathvikar01/lci#306 (closed, autocrlf in isolated worktrees), Sathvikar01/lci#877 (overlay drops skip-worktree
  edits; other cause). Searched `overlay`, `uncommitted changes`, `eol=lf`, `renormalize`, `line ending`,
  `normalized` on both repos.

## 2. --isolate stable slot: after a commit changes `.gitattributes`, files whose blob did not change keep the line endings of the last run (false red / false green)

- OS: both. Every `--isolate` run that reuses the slot of the last run (ADR 0122; also `lci push`, which isolates by
  default, ADR 0109). `LCI_SLOTS=0` (new workspace) matches GitHub.
- lci version: 5b2d0a9.
- Severity: medium. The usual fix for a line-ending failure is a `.gitattributes` commit (`*.sh text eol=lf`,
  `golden/* -text`, ...). With a reused slot the fix does not reach the leg: the leg stays red after the fix on GitHub
  is green (or stays green after a rule change that GitHub fails). It persists in later runs while the blob is the same.
- Minimal case (`findings/wu_slot_wu-min-slot.json`, branch `fx/wu-min-slot`, two commits):

```yaml
# commit A: .gitattributes "want.txt text eol=crlf"; commit B: "want.txt text eol=lf"; want.txt is the same blob
# "alpha\nbeta\n" in both; test_golden.py: exit 0 only when want.txt is b"alpha\nbeta\n", prints DIFF::cr=<CR count>
on: push
jobs:
  golden:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: |
          if [ "$RUNNER_OS" = Windows ]; then PY=python; else PY=python3; fi
          $PY test_golden.py
```

- Steps (do not re-publish the branch; it is already on GitHub): `git clone --no-checkout -b fx/wu-min-slot
  https://github.com/sankalphs/lci-difftest r && cd r`; `git checkout -B fx/wu-min-slot 9752dc9d90` (A);
  `lci run --json --isolate --no-cache`; `git checkout -B fx/wu-min-slot f503ed4755` (B); `lci run --json --isolate
  --no-cache` (reused slot: fails); `LCI_SLOTS=0 lci run --json --isolate --no-cache` (passes). Scripted:
  `python findings/wu_slot.py local wu-min-slot win` (WSL: `findings/wu_slot_wsl.sh wu-min-slot linux`), then
  `python findings/wu_slot.py cmp wu-min-slot win|linux`. Output: `findings/out_wu_4.log`.
- Expected (GitHub): A fails (`cr=2`), B passes (`cr=0`) on both OSes.
  A: https://github.com/sankalphs/lci-difftest/actions/runs/48020196796
  B: https://github.com/sankalphs/lci-difftest/actions/runs/48020267570
- Actual (lci, Windows and WSL): A fails (`cr=2`, as GitHub). B with the reused slot (`checkout: reused the workspace
  of the last run of this leg`) fails with `cr=2` (false red). B with `LCI_SLOTS=0` passes (`cr=0`). The user's tree
  is clean at A and B (`git status` empty).
- Also seen in `fixtures`-less case `findings/wu_slot_wu-slot1.json` (`fx/wu-slot1`): Windows, B adds `*.sh text
  eol=lf`: reused slot keeps CRLF in `s/a.sh` (GitHub B LF,
  https://github.com/sankalphs/lci-difftest/actions/runs/48019481932); Linux, back to A (rule `d/*.txt text eol=crlf`
  removed): `d/x.txt` keeps CRLF (GitHub A LF, https://github.com/sankalphs/lci-difftest/actions/runs/48019418101).
- Likely cause: `internal/shims/fresh.go:654` `scrubClone` keeps the index and the work tree of the last run, and
  the `checkout -q --force` at `fresh.go:223` writes only entries whose blob or stat changed. Git does not re-convert
  unchanged entries when `.gitattributes` changes. Fix idea: when `.gitattributes` files (or the eol config) differ
  between the slot's last commit and the tested commit, drop the index (`rm .git/index`, then `checkout --force`
  rewrites all), or run `git add --renormalize`-style refresh: `git rm --cached -r -q . && git reset --hard`.
- Design check: ADR 0122 F1 says the checkout "makes it equal to a new clone"; `scrubClone` (`fresh.go:646`) says
  "equal to a new clone before the fetch, as far as a step can see it". A step sees other bytes here.
- Duplicates: none. Related: #145 (slot keeps git state; its body says modes/changed files are handled), #390
  (uncommitted `.gitattributes`, same git behavior in the overlay), #193 (leg cache key), Sathvikar01/lci#915, Sathvikar01/lci#916,
  Sathvikar01/lci#926 (other slot leftovers: submodule files, stash, npm ci skip). Searched `slot`, `stable slot`, `reused
  workspace`, `slot gitattributes`, `slot line endings` on both repos.

## 3. (low, Windows) --isolate: a path that fits on GitHub (under 260 chars) fails the checkout in the lci slot (deep temp path, no core.longpaths)

- OS: windows. Shared mode passes (the user's clone). Linux: MATCH.
- lci version: 5b2d0a9.
- Severity: low (false red with a clear git error; no false green). GitHub's workspace is `D:\a\<repo>\<repo>\`
  (31 chars for this repo); lci's isolated workspace is `%TEMP%\lci-slots\<16 hex>\w\<repo basename>\` (65 chars
  for basename `r`, more for a longer user name or repo name). Neither has `core.longpaths`, so a repo path of about
  195-229 chars passes on GitHub and fails in every isolated lci leg (also `lci push`, which isolates by default).
- Fixture: `fixtures/wu-long2` (`q/` + 100 x `m` + `/` + 100 x `n` + `/o.txt`, 209 chars; built by `wu_pub.py`).

```yaml
on: push
jobs:
  tree:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - run: test "$(cat q/m*/n*/o.txt)" = long
```

- Steps: `python findings/wu_pub.py publish wu-long2`; `git clone -b fx/wu-long2 https://github.com/sankalphs/lci-difftest D:\wl\r`
  (short path, so the host clone works); `lci run --json --isolate` (and without `--isolate`).
- Expected (GitHub): checkout and the step pass on windows-latest (`core.longpaths` unset there too).
  https://github.com/sankalphs/lci-difftest/actions/runs/48019693829 (`fixtures/wu-long`, a 238-char path, fails
  the GitHub checkout: `unable to create file ... Filename too long`,
  https://github.com/sankalphs/lci-difftest/actions/runs/48019269092).
- Actual (lci Windows --isolate): `checkout: git checkout -q --force -B fx/wu-long2 refs/remotes/origin/fx/wu-long2:
  exit status 128: fatal: cannot create directory at 'q/mmm.../nnn...'`; the leg fails. Without `--isolate`: passes.
  Output: `findings/out_wu_6.log`. ADR 0122 documents the slot path in the temp dir, but not a path-length limit.
- Likely cause: `internal/executor/slot.go:42` `takeSlot` puts the workspace under the system temp dir, and
  `internal/shims/fresh.go:152` (`git init` of the slot) / `fresh.go:223` (checkout) run without `core.longpaths`.
  Fix idea: set `core.longpaths=true` for the isolated clone on Windows (then also refuse, or note, a path that would
  be over 260 under `D:\a\<repo>\<repo>`), or use a shorter slot root.
- Duplicates: none (`long path`, `260`, `MAX_PATH`, `too long`, `longpaths`, `path length` on both repos).
- Note: the slot path also holds the user's temp dir, so the budget shrinks with a long user name.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| wu-eol | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48019216004 |
| wu-eol-iso | 2 diffs (finding 1: `sh/crlf.sh` LF) | 5 diffs (finding 1, false green `sh sh/crlf.sh`) | https://github.com/sankalphs/lci-difftest/actions/runs/48019233972 |
| wu-min-eolnorm | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48019676565 |
| wu-min-eolnorm-iso | 2 diffs (finding 1) | false green (finding 1) | https://github.com/sankalphs/lci-difftest/actions/runs/48019685211 |
| wu-link | symlink diffs only (#69 comment: `core.symlinks=false`) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48019247403 |
| wu-link-iso | same as wu-link | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48019259254 |
| wu-long | not run (238-char path; GitHub windows checkout fails too) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48019269092 |
| wu-long2 | by hand: shared MATCH, --isolate checkout fails (finding 3) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48019693829 |
| wu-slot1 (2 commits, `wu_slot.py`) | reused slot keeps CRLF `s/a.sh` (finding 2); `LCI_SLOTS=0` MATCH | reused slot keeps CRLF `d/x.txt` going back to A (finding 2) | A https://github.com/sankalphs/lci-difftest/actions/runs/48019418101, B https://github.com/sankalphs/lci-difftest/actions/runs/48019481932 |
| wu-min-slot (2 commits) | B false red (finding 2); `LCI_SLOTS=0` MATCH | B false red (finding 2); `LCI_SLOTS=0` MATCH | A https://github.com/sankalphs/lci-difftest/actions/runs/48020196796, B https://github.com/sankalphs/lci-difftest/actions/runs/48020267570 |
| wu-eol-iso + global `core.autocrlf=false` (by hand) | golden false green (#69 comment) | - | https://github.com/sankalphs/lci-difftest/actions/runs/48019233972 |

## Comment candidates

- **#69** (Windows legs, autocrlf; same root as the XU `core.symlinks` comment: the isolated clone takes the host
  git config, GitHub's image has its own). An isolated Windows leg (`--isolate`, `isolate: true`, `lci push`) takes the
  user's global `core.autocrlf`. With `false` or `input` (common on Windows), text files without an eol rule are LF
  in lci; GitHub windows-latest has system `core.autocrlf=true` and checks out CRLF. A golden-file test then passes in
  lci and fails on GitHub (false green). lci forces the runner value only for Linux/macOS legs (`fresh.go:165`,
  Sathvikar01/lci#306). Fix idea: write `core.autocrlf=true` into the local config of a Windows leg's clone.
  Repro (no host config change): clone `fx/wu-eol-iso`; scratch file `gcfg` = `[core] autocrlf = false`;
  `LCI_SLOTS=0 GIT_CONFIG_GLOBAL=<gcfg> lci run --json --isolate --job golden` (`LCI_SLOTS=0`: a reused slot hides
  it, finding 2). GitHub windows-latest fails, `golden.want=616c7068610d0a626574610d0a`:
  https://github.com/sankalphs/lci-difftest/actions/runs/48019233972/job/147315861473. lci passes,
  `golden.want=616c7068610a626574610a`; with the default host config it fails as GitHub. Output: `findings/out_wu_5.log`.
  lci 5b2d0a9. Searched `autocrlf`, `CRLF`, `eol` on both repos.
  Also: dangling and chained committed symlinks (`link/dangle -> ../t/nowhere.txt`, `link/absdangle ->
  /nonexistent-wu-dir/x`, `link/chain -> tofile`) are text files on Windows in lci (shared and isolated), real links on
  GitHub (`test -L` true; wu-link, https://github.com/sankalphs/lci-difftest/actions/runs/48019247403). Same
  `core.symlinks=false` cause; add only if useful.

## Notes

- Git status on GitHub right after checkout is ` M` for a committed CRLF blob under an explicit `text`/`eol` rule
  (`sh/crlf.sh` with `eol=lf`, `bat/crlf.bat` with `eol=crlf`), on both OSes. lci shared mode gives the same status.
  This "dirty after clone" state is what finding 1 builds on.
- Git for Windows bash on GitHub windows-latest runs CRLF scripts (`sh sh/crlf.sh` with `set -u\r`, `bash
  scripts/run_crlf.bash` with `cd .\r`) green; lci Windows matches. Only Linux fails them.
- A step that rewrites line endings (a formatter: dos2unix on Windows, unix2dos on Linux) does not leak into the next
  run of a reused slot (wu-slot1 `m/w.txt`, `m/l.txt`): the checkout writes the file again. Only `.gitattributes`
  changes leak (finding 2).
- `lci push` isolates by default (ADR 0109), so findings 2 and 3 and the #69 comment also apply to it (by the code
  path; `lci push` was not run, no statuses posted). Finding 1 is `run` only, because push refuses a tree with ` M`
  files (ADR 0007; not run here either).

## Checked and matching

- wu-eol, shared and --isolate, both OSes (except finding 1): per-file bytes and CR/LF counts, `git ls-files --eol`,
  `git status --porcelain`, `git diff --stat`, `git diff --quiet` for: LF, CRLF, mixed, no final newline (LF and
  CRLF), lone CR, empty file; `text=auto` (LF, CRLF, mixed, no newline); `-text`; `binary` (CR, NUL);
  `working-tree-encoding=UTF-16LE` (no BOM); `*.sh text eol=lf` LF; `*.bat text eol=crlf` from LF and CRLF blobs;
  `sh`/`bash`/`./x.sh`/cmd `call x.bat` with LF and CRLF; golden byte test (windows red, ubuntu green).
- wu-link (Linux, shared and --isolate): symlink to file, dir, dangling, absolute dangling, chain; `test -L`/`-e`/`-x`;
  exec bit (`./t/run.sh`, link to it, 100644 script exit 126); `stat` modes 755/644/755 dir; NFC and NFD names
  (`café.txt` and `café.txt` both kept, both OSes).
- wu-long / wu-long2 Linux: 209- and 238-char paths. GitHub windows has no `core.longpaths` (checkout of the 238-char
  path fails there, as on a host without the key).
- Reused slot: case-only directory rename `C/` -> `c/` between commits (Windows) gives `c` as on GitHub.

## Ruled out

- wu-link Windows: committed symlinks are text files in lci (host `core.symlinks=false`); already the #69 comment.
- wu-long Windows: the harness clone cannot hold a 238-char path under `%TEMP%` (host has no `core.longpaths`);
  GitHub windows fails that checkout too. Environment.
- Invalid Windows names (`aux.txt`, `con`, `a:b`, trailing dot/space): not run. The Windows host clone cannot check
  them out (GitHub windows fails too), and the Linux side is covered by xu-names-bad (MATCH).
- Case twins: covered by xu-names-case(-iso) (MATCH).
- Shared mode Windows with a user-local `core.longpaths=true` or `core.autocrlf=false`: the user's own tree (ADR 0040
  design), not compared.
