# Findings: prefix `yv` (how the repository reaches the job; file modes)

lci build: 5b2d0a9 (Windows and WSL). Helpers: `findings/yv_pub.py` (publish with gitlinks/exec/symlinks via
xu_pub, then run lci through `findings/yv_local.py`; `local` re-runs the local legs and compares without a new
publish), `findings/yv_local.py` (makes a dirty working tree before `lci run`: the clone is at the published
commit D; a commit B is made from the index only, so D - B are uncommitted changes that an isolated leg copies
per ADR 0121). GitHub runs D, the same files committed. Expected: an isolated leg of the dirty tree = GitHub run of D
(ADR 0121: "`--isolate` and `push` test what the user sees on a dirty tree").

## 1. --isolate: an uncommitted gitlink change (submodule moved, added or removed) is not applied to the submodules; the leg tests HEAD's submodule commit, an empty directory or a removed submodule, with no note

- OS: both (Windows and Linux). `lci run --isolate` (and `isolate: true` in .lci.yml). Not `lci push`: its guard
  refuses a dirty tree (`internal/cli/cmd_push.go:127`), so no false green commit status.
- Severity: medium. The leg tests other submodule code than the working tree and than GitHub after the commit, with
  no note and no gap. Both directions: a false red (yv-min-subbump) and a false green (yv-min-subback: the working
  tree moves the submodule to the broken commit; GitHub fails, lci passes).
- Shared mode (same dirty clones, no `--isolate`) tests the working tree (lib=2, newsub present) and lists the gap
  `unsupported:checkout-submodules` (ADR 0040). Only the isolated leg is silent.
- Fixtures: `fixtures/yv-min-subbump` (bump, false red), `fixtures/yv-min-subback` (bump, false green),
  `fixtures/yv-min-subadd` (new submodule), `fixtures/yv-dirty` (`sub` job: bump + new), `fixtures/yv-dirty2`
  (`types` job: removed submodule). Submodule commits: `fx/yv-sublib1` (VERSION 1, b269fef838), `fx/yv-sublib2` (VERSION 2, c38ca48bbe).

Minimal workflow (yv-min-subbump; `.gitmodules`: `lib` -> https://github.com/sankalphs/lci-difftest.git):

```yaml
on: push
jobs:
  sub:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
        with:
          submodules: true
      - run: echo "DIFF::lib=$(cat lib/VERSION 2>/dev/null || echo missing)"
      - name: planted - the code needs lib version 2
        run: test "$(cat lib/VERSION)" = 2
```

Repro (what `findings/yv_local.py` does; any repo with a submodule):

```sh
git clone https://github.com/sankalphs/lci-difftest.git -b fx/yv-min-subbump w && cd w
# HEAD has lib at VERSION 1; the user moves the submodule to VERSION 2 and does not commit:
git update-index --cacheinfo 160000,b269fef83869351e142de7117a54e58e09894219,lib && git commit -qm base
git submodule update --init lib && git -C lib fetch -q origin c38ca48bbe71686101edcbb02a21027b266b09f0 && git -C lib checkout -q c38ca48bbe
git status --short          #  M lib
lci run --json --isolate    # lib/VERSION is 1 in the leg
```

New submodule (yv-min-subadd): HEAD has no `.gitmodules` and no `newsub`; the user runs `git submodule add`
(here: a repo at `newsub` + `git add .gitmodules newsub`, so both are staged) and does not commit.

- Expected (GitHub, the same change committed): `lib` = 2 / `newsub/VERSION` present; the planted step passes.
  yv-dirty: https://github.com/sankalphs/lci-difftest/actions/runs/47881327390 (`sub` jobs: lib=2, lib_head=c38ca48bbe,
  newsub=1). Minimal: https://github.com/sankalphs/lci-difftest/actions/runs/47882329161 (yv-min-subbump, lib=2),
  https://github.com/sankalphs/lci-difftest/actions/runs/47882352889 (yv-min-subadd, newsub=1).
- Actual (lci, Windows and Linux, `--isolate`): `lib/VERSION` = 1 (lib HEAD b269fef838, the committed gitlink),
  `newsub` is an empty directory; the planted step fails. The checkout step log says only
  `checkout: copied 1 uncommitted change(s) of the working tree into the workspace (ADR 0121)`; `shimmed[].notes` has
  only the persist-credentials note; no gap, no skip (the `dirtySubmodules` note covers only edits inside a submodule).
- False green (yv-min-subback, swapped): HEAD has lib at VERSION 2, the working tree moves lib to VERSION 1 (the
  broken commit), the planted step needs 2. GitHub with the change committed fails
  (https://github.com/sankalphs/lci-difftest/actions/runs/47884341320, lib=1); lci `--isolate` passes on both OSes
  (lib=2, lci exit 0).
- Removed submodule (yv-dirty2 `types` job): HEAD has submodule `old` (+ `.gitmodules`), the working tree removed
  both (`git rm old`, uncommitted). GitHub: `old` absent (https://github.com/sankalphs/lci-difftest/actions/runs/47884334025);
  lci `--isolate`: `old/` is populated (3 entries, VERSION of HEAD's gitlink); a planted check fails, both OSes.
  Seen in yv-dirty2 only (not reduced to its own minimal fixture); fresh slot (first run of a new clone), so not the
  slot-reuse case of Sathvikar01#915.
- Likely cause (source at 3a15f9f7; overlay.go/fresh.go unchanged since 5b2d0a9): `internal/shims/fresh.go:229-247` runs `updateSubmodules` BEFORE `ov.apply` copies the uncommitted
  tree. `overlay.apply` (`internal/shims/overlay.go:86`) runs `git read-tree --reset -u <tree>`, which writes the new
  gitlink into the index but does not check out submodules, and then `git reset` puts the index back at HEAD. So the
  slot keeps the submodules of HEAD. `dirtySubmodules` (`overlay.go:98-113`) checks only the `M`/`U` flags of
  `git status --porcelain=v2` (`S.MU`), not `C` (commit changed), and a new submodule is not listed at all. Fix idea:
  apply the overlay first and then update submodules (with the overlay's `.gitmodules`), or `git submodule update`
  again after the overlay; at least add the note for a changed or added gitlink.
- Duplicates: none. sankalphs/lci: `uncommitted submodule`, `gitlink`, `submodule isolate`, `dirty submodule`;
  Sathvikar01/lci: the same plus `overlay`, `isolated checkout`, `uncommitted changes isolated`, `submodule commit
  isolated`. Related, not the same: Sathvikar01#915 (closed; a reused slot kept a submodule of an earlier run after
  `submodules:` was removed; here one fresh checkout keeps HEAD's submodules). Also Sathvikar01#854 (closed; edits INSIDE a submodule were dropped silently; its fix added the
  `dirtySubmodules` note, ADR 0121 "an edit inside a submodule is not copied"). This case is the gitlink itself,
  which git sees and which `git add -A` stages.

## 2. --isolate: an uncommitted `.gitattributes` change is not applied to files whose content did not change (eol stays as in HEAD's attributes)

- OS: both. `lci run --isolate` only (`lci push` refuses a dirty tree). Shared mode (same clone) gives cr=2.
- Severity: medium/low. A test that reads a file with the new line ends (or a working-tree-encoding) fails or passes
  only in lci. GitHub checks out every file with the committed `.gitattributes`.
- Fixture: `fixtures/yv-min-attr` (also `fixtures/yv-dirty`, marker `crlf_same_blob`).

```yaml
# .gitattributes in the working tree (uncommitted change: the second line is new)
#   * text=auto eol=lf
#   *.crlf text eol=crlf
# data.crlf: "a\nb\n" (unchanged)
on: push
jobs:
  attr:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - run: echo "DIFF::cr=$(tr -cd '\r' < data.crlf | wc -c | tr -d ' ')"
      - name: planted - test reads data.crlf and expects CRLF
        run: test "$(tr -cd '\r' < data.crlf | wc -c | tr -d ' ')" = 2
```

Repro: clone `fx/yv-min-attr`; `git update-index --cacheinfo 100644,$(printf '* text=auto eol=lf\n' | git hash-object -w --stdin),.gitattributes && git commit -qm base`
(HEAD lacks the eol=crlf line, the working tree has it); `lci run --json --isolate`.

- Expected (GitHub, the new `.gitattributes` committed): `data.crlf` has CRLF (cr=2), the step passes, ubuntu and
  windows. https://github.com/sankalphs/lci-difftest/actions/runs/47882303667 (yv-min-attr) and
  https://github.com/sankalphs/lci-difftest/actions/runs/47881327390 (yv-dirty, `crlf_same_blob=2`).
- Note on the setup: the harness clone is at D, so `data.crlf` is CRLF on disk in the user's tree. A user who only
  edits `.gitattributes` keeps LF on disk until `git add --renormalize`/re-checkout; the reference here is GitHub
  after the commit (ADR 0121: the checkout's own eol settings write the files), not the bytes on disk.
- Actual (lci, Windows and Linux, `--isolate`): cr=0, the planted step fails. A file whose content also changed
  (`data2.crlf` in yv-dirty) gets CRLF (`crlf_changed_blob=2` on both sides): read-tree uses the new attributes
  only for the entries it rewrites.
- Likely cause: `internal/shims/overlay.go:86`: the slot is checked out at HEAD with HEAD's attributes, then
  `git read-tree --reset -u <tree>` rewrites only the entries whose blob or mode changed. When `.gitattributes`
  (or `.git/info/attributes`-like rules in the tree) changed, the other files keep the old conversion. Fix idea: when
  the overlay changes a `.gitattributes` file, re-checkout the affected files (`git checkout -f -- .` after the
  read-tree, or `rm` + `checkout-index -a -f`), or check out the overlay tree directly instead of HEAD.
- Duplicates: none (sankalphs/lci and Sathvikar01/lci: `uncommitted gitattributes`, `gitattributes isolate`,
  `read-tree`, `overlay`, `line endings isolated`, `isolated checkout`). Related: #69 (fresh checkout git config),
  #193 (leg cache key and line-ending config), Sathvikar01#306 (closed; isolated worktrees inherit core.autocrlf).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| yv-dirty (--isolate, dirty tree) | 2 jobs differ (findings 1, 2); rest MATCH | 2 jobs differ (findings 1, 2); rest MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47881327390 |
| yv-min-subbump (--isolate, dirty) | finding 1 (lib 1 vs 2) | finding 1 | https://github.com/sankalphs/lci-difftest/actions/runs/47882329161 |
| yv-min-subadd (--isolate, dirty) | finding 1 (newsub empty) | finding 1 | https://github.com/sankalphs/lci-difftest/actions/runs/47882352889 |
| yv-min-subback (--isolate, dirty) | finding 1, false green (lci 0, GitHub fail) | same | https://github.com/sankalphs/lci-difftest/actions/runs/47884341320 |
| yv-min-attr (--isolate, dirty) | finding 2 (cr 0 vs 2) | finding 2 | https://github.com/sankalphs/lci-difftest/actions/runs/47882303667 |
| yv-dirty2 (--isolate, dirty) | finding 1 (removed submodule `old` stays); rest MATCH | same | https://github.com/sankalphs/lci-difftest/actions/runs/47884334025 |
| yv-modes (shared, clean) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47882366771 |
| yv-modes-iso (--isolate, clean) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47882401104 |
| yv-sublib1, yv-sublib2 | (no workflows; submodule targets VERSION 1 / 2) | | |

Dirty fixtures: `python findings/yv_pub.py all <fixture>` (setup in `fixtures/<name>/yv.json`). Shared-mode check of an
existing dirty clone: `python findings/yv_shared.py <work clone> [lci args]`.

## Comment candidates

- None. (#69 already holds the Windows `core.symlinks` and Linux `core.autocrlf` notes of isolated legs.)

## Notes

- Findings 1 and 2 need a dirty tree, so they hit `lci run --isolate` / `isolate: true`, not `lci push`
  (guard.dirty_tree). `watch` was not checked. They make the isolated run differ from the shared run of the same tree too
  (shared: lib=2, newsub present, cr=2; shared lists `unsupported:checkout-submodules` for the gitlink mismatch).
- Not tested: a nested gitlink bump under `submodules: recursive` (same root cause as finding 1: the top-level
  update runs before the overlay), `working-tree-encoding`/`-text` added to `.gitattributes` uncommitted (same
  root cause as finding 2), LFS (`lfs: true`; WSL has no git-lfs; XU #287), `ssh-key` inputs.
- A network outage (DNS for github.com) broke one batch (out_yv_3.log); the local legs were rerun (out_yv_4.log).
- Host: a manual `lci run --isolate` with submodules without the 1 MiB `http.postBuffer` override fails with
  "Out of memory, malloc failed (tried to allocate 1048576000 bytes)" (global 1 GB postBuffer; environment).

## Checked and matching

- yv-dirty / yv-dirty2 (`--isolate`, dirty tree, both OSes): uncommitted edit of a tracked file, a new untracked
  file, a deleted tracked file, a new file with a non-ASCII name (`ünï.txt`), a new file under an ignored directory
  with a `!` negation (`build/*` + `!build/keep.txt`), exec bit added (`./tool.sh` runs) and removed (marker `nox`
  only: on Linux lci failed the earlier planted `old` step, so its `./nox.sh` step did not run), a changed file under a new eol attribute (CRLF), `.gitmodules` edits, type changes (file to
  directory, directory to file, file to symlink, retargeted symlink; links Linux only), a second default checkout
  after a step edits/deletes overlay files and adds a junk file (D restored, junk removed), `clean: false` (tracked
  files reset, junk kept), a second checkout with `path: copy` (copy gets the overlay; top level unchanged).
- yv-modes / yv-modes-iso (clean tree, shared and `--isolate`, both OSes): CR counts for `text=auto`, `binary`,
  `eol=lf`, `eol=crlf`, `-text`, no attribute (Windows: autocrlf CRLF on both) and a CRLF blob with `-text`;
  `git ls-files --eol`; `git status --porcelain` empty after checkout and after a step writes an untracked file
  (the "generated files committed" check); `git branch --show-current`; HEAD = GITHUB_SHA; NFC and NFD file names
  side by side (both readable, `git ls-files` quoting); exec bit (`100755`, `test -x`, `stat` 755/644, dir 755);
  a script without the x bit run as `./nox.sh` fails 126 on Linux on both sides; planted `a.auto must be LF`
  fails on windows-latest on both sides.

## Ruled out

- Dirty isolated leg: `git status` in the leg shows the copied changes as uncommitted (GitHub: clean, the change is
  committed). ADR 0121 design ("the changes stay uncommitted and new files untracked"); markers not compared.
- `repository:` naming another repo: `unsupported:checkout-other-repo` in shared and isolated legs (ADR 0040, listed gap).
- Untracked/ignored files in the shared workspace: design (ADR 0030/0040; ZC, YP). Isolated legs copy untracked
  non-ignored files (checked above); that ignored files stay out is ADR 0121 text, not run by YV.
- Already covered by earlier children, not repeated: `submodules` true/recursive/relative URL clean (U, XU),
  `sparse-checkout` (XU, #147 filter), `fetch-depth`/`fetch-tags`/`ref:`/`set-safe-directory`/`persist-credentials`
  (YH, U, #120, #121, #337-#341), LFS (#287), committed symlinks on Windows (#69 comment), case twins (XU),
  `--isolate` slot state (ZC, #145).
