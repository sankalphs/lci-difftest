# ta: remote action ref resolution (`uses: owner/repo[/path]@ref`, `remote_actions: true`)

lci: Windows `lci 0.0.0-dev+5b2d0a9` (windows/amd64); WSL `~/.local/bin/lci` (5b2d0a9, linux/amd64). Code notes for main
are for `4e2d132b` (code read only).
Every lci run used a private `LCI_ACTIONS_DIR` / `LCI_STATE_DIR` (`%TEMP%\ta\...`, WSL `/tmp/ta/...`) through
`findings/ta_tool.py` (harness publish/gh/compare; own lci legs). The shared caches got no entry of the library commits
(checked on both hosts).

Action library (no push-triggered workflows; `findings/ta_pub.py`, SHAs in `findings/ta_refs.json`):

| ref | commit | content |
|---|---|---|
| `fx/ta-lib`; tags `fxtag-ta-ann` (annotated), `fxtag-ta-lw`, `fxtag-ta-ü`; odd branches `fx/ta-a+b`, `fx/ta-a<b>`, ... (15) | A 412de8d6 | `VERSION`=a, `n/` (node24: prints `GITHUB_ACTION_REF`, `GITHUB_ACTION_REPOSITORY`, tails of `GITHUB_ACTION_PATH` and `__dirname`), `c/`, `dirtest/` (directory `action.yml/` + file `action.yaml`), `sp ace/`, `ünï/`, `pct%41/`, `hash#x/`, `symyml/action.yml` -> `../c/action.yml` |
| `fx/ta-lib2` | B f1dbe08f (child of A) | `VERSION`=b |
| `fx/ta-wf` | C 03b6e3e4 (child of A) | `.github/workflows/ta-called.yml` (`on: workflow_call` only) |
| `fxtag-ta-tree` (annotated tag of A's root tree) | tree 914574ec | - |

Consumers: `fixtures/ta-refs` (40 workflow files, one case each; generator `findings/ta_gen.py`), `fixtures/ta-min-rev`,
`fixtures/ta-min-dir`. Compact compare: `python findings/yr_cmp.py <fixture>`.

---

## 1. Git revision forms in a remote action ref (`@branch~1`, `@branch^`, `@tag^{commit}`, `@<sha>~1`, `@HEAD`, a tree SHA): GitHub runs the action, lci skips it as a gap

- Severity: medium (5b2d0a9: gap that blocks `lci push` for a file GitHub runs; main: false red, see below).
- OS: both. lci version: 5b2d0a9.
- GitHub resolves the `uses:` ref of an action like `git rev-parse`: revision suffixes and `HEAD` work. lci asks
  `git ls-remote` only for `refs/tags/<ref>^{}`, `refs/tags/<ref>`, `refs/heads/<ref>` and finds nothing.
- Minimal workflow (`fixtures/ta-min-rev`, `.lci.yml`: `remote_actions: true`):

```yaml
on: push
jobs:
  rev:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - id: a
        uses: sankalphs/lci-difftest/n@fx/ta-lib2~1   # also revcommit.yml: n@fx/ta-lib2^{commit}; revshim.yml: actions/checkout@v4~0
        with:
          tag: rev
      - if: always()
        shell: bash
        run: echo "DIFF::rev.outcome=${{ steps.a.outcome }}"
  plain_rev:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::plain_rev=ok"
```

- Steps: `python findings/ta_tool.py all ta-min-rev` (needs `fx/ta-lib`, `fx/ta-lib2`; `python findings/ta_pub.py publish`
  re-creates them with the same SHAs). Or `git clone -b fx/ta-min-rev https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --no-cache`.
- Expected (GitHub): the action runs, outcome `success`, `GITHUB_ACTION_REF` as written:
  - `n@fx/ta-lib2~1` -> commit A (`ver=a`, `aref=fx/ta-lib2~1`): https://github.com/sankalphs/lci-difftest/actions/runs/48250748411/job/148120233709 (ubuntu), .../job/148120233645 (windows).
  - `n@fx/ta-lib2^{commit}` -> commit B (`ver=b`): https://github.com/sankalphs/lci-difftest/actions/runs/48250748417/job/148120234428, .../job/148120234328.
  - shim `actions/checkout@v4~0`: https://github.com/sankalphs/lci-difftest/actions/runs/48250748386/job/148120233673, .../job/148120233814.
  - In `fixtures/ta-refs` (both OS legs `success`, `ver=a`): `@fx/ta-lib2^` (run 48249955171), `@fxtag-ta-ann^{commit}`
    (48249955715), `@fxtag-ta-lw^{}` on a LIGHTWEIGHT tag (48249955320), `@<sha B>~1` (48249955211), and even a 40-hex
    TREE SHA `@914574ec…` (the root tree of A; 48249955330). `@HEAD` resolves to the default branch: "Download action
    repository 'sankalphs/lci-difftest@HEAD' (SHA:533e2319…)" (then fails only because `main` has no `n/`;
    https://github.com/sankalphs/lci-difftest/actions/runs/48249955492/job/148117604720).
- Actual (lci 5b2d0a9, Windows and WSL): step `skipped`, `skip:remote-action-unavailable`, note
  `sankalphs/lci-difftest@fx/ta-lib2~1: no tag or branch of that name` (shim: `unsupported:invalid-step`,
  `ref not found: actions/checkout@v4~0: no tag or branch of that name`); the job is green with a gap, exit 0. The tree SHA:
  `skip:remote-action-unavailable` (cause presumed: `git checkout` of a tree fails; not checked).
- On main (code read, not run): the leg fails. `internal/cli/remote.go:44-46` maps the same `notFoundError` to `planner.ErrRefNotFound`, and ADR
  0093/0141 fail the leg before its first step for "a ref that names nothing": the job GitHub runs green fails in lci.
- Likely cause: `internal/remote/remote.go:424-441` `resolve` (main: `remote.go:504-530`), also used by `Verify`
  (ADR 0116, shims). Fix idea: when `ls-remote` finds no ref, and the ref has a revision suffix (`~`, `^`) or is `HEAD`,
  fetch the base ref and run `git rev-parse <ref>^{commit}` in the fetch repository (a tree SHA is a corner case).
- Not the same for reusable workflows: GitHub REFUSES `uses: sankalphs/lci-difftest/.github/workflows/ta-called.yml@fx/ta-wf~0`
  (run 48250746302, no jobs), while the control `@fx/ta-wf` runs (`fixtures/ta-min-wfctl`,
  https://github.com/sankalphs/lci-difftest/actions/runs/48252311755); 5b2d0a9 gives `unsupported:remote-workflow-unavailable` (the #206 class), main refuses (match).
- Duplicates: none. Searched sankalphs/lci and Sathvikar01/lci: "rev-parse", "revision ref", "HEAD uses", "tree sha".
  Related: #149 (`refs/...`, `tags/`, `heads/` forms; same function), #378 (other `uses:` forms GitHub runs become gaps),
  #337 (the opposite for `actions/checkout` `ref:` input: lci passes revision forms, GitHub fails).

## 2. A directory named `action.yml` beside an `action.yaml` file: GitHub runs `action.yaml`; lci fails a local action step (false red) and skips a remote one (gap)

- Severity: low (rare layout), but a false red for a local action.
- OS: both. lci version: 5b2d0a9 (main reads the file the same way).
- Minimal workflow (`fixtures/ta-min-dir`): `.github/actions/d/action.yml/keep.txt` (a directory) and
  `.github/actions/d/action.yaml` (composite, prints `DIFF::dirloc.which=yaml`):

```yaml
on: push
jobs:
  dirloc:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - id: a
        uses: ./.github/actions/d          # dirrem.yml: sankalphs/lci-difftest/dirtest@fx/ta-lib (same layout)
      - if: always()
        shell: bash
        run: echo "DIFF::dirloc.outcome=${{ steps.a.outcome }}"
```

- Steps: `python findings/ta_tool.py all ta-min-dir`.
- Expected (GitHub): `which=yaml`, outcome `success` on both OS: https://github.com/sankalphs/lci-difftest/actions/runs/48250753644/job/148120251252 (ubuntu),
  .../job/148120251662 (windows). Remote form: `which=dirtest-yaml`, https://github.com/sankalphs/lci-difftest/actions/runs/48250753727/job/148120252261, .../job/148120252251
  (also `ta-refs` `p_dir`, run 48249955278).
- Actual (lci, Windows and WSL): local: the step fails, job `failure`, `lci run` exit 1: `config.workflow_invalid: read
  %TEMP%\ta\work\fx_ta-min-dir-5be22ce4\.github\actions\d\action.yml: Incorrect function.` (WSL: the same step failure; error text not captured).
  Remote: step skipped, `unsupported:remote-action-missing` (gap).
- Likely cause: `internal/workflow/action.go:100-110` `ReadLocalAction` (main: `action.go:198-206`) skips a name only for
  `fs.ErrNotExist` / `ENOTDIR`; a directory gives another `os.ReadFile` error and stops the lookup. GitHub goes on to
  `action.yaml` (inferred from the result: the runner likely tests the name with `File.Exists`, false for a directory). `localActionMissing`
  (`internal/runner/step.go:879`, `os.Stat`) has the same view. Fix: skip a name whose `Stat` is a directory.
- Duplicates: none. Searched: "action.yml directory", "Incorrect function", "is a directory action". Related only: #587
  (runs.main trailing separator), #243 (summary path replaced by a directory).

## 3. (low, Windows) A ref with a character NTFS refuses (`<`, `>`, `|`, `"`): GitHub's Windows runner fails "Set up job"; lci runs the action green

- OS: Windows legs. lci version: 5b2d0a9.
- Git allows these characters in branch names. GitHub's runner keeps an action in `_actions\<owner>\<repo>\<ref>`, so on
  Windows the directory cannot be made. lci keeps actions by commit SHA, so the ref never becomes a path.
- Minimal workflow: `fixtures/ta-min-ntfs` (one job, `uses: 'sankalphs/lci-difftest/n@fx/ta-a<b>'`, same shape as
  finding 1). Steps: `python findings/ta_tool.py all ta-min-ntfs`. Also in `ta-refs`: `o_lt.yml`, `o_pipe.yml` (`fx/ta-a|b`), `o_quote.yml` (`fx/ta-a"b`). These three branches are KEPT for
  the repro (`python findings/ta_pub.py publish` re-creates all library refs with the same SHAs).
- Expected (GitHub): ubuntu legs `success`; windows legs fail in "Set up job": `##[error]The filename, directory name, or
  volume label syntax is incorrect. : 'D:\a\_actions\sankalphs\lci-difftest\fx\ta-a<b>'`
  https://github.com/sankalphs/lci-difftest/actions/runs/48252304503/job/148125436416 (ta-min-ntfs; ubuntu leg success),
  https://github.com/sankalphs/lci-difftest/actions/runs/48249955202/job/148117603105 (`<b>`),
  https://github.com/sankalphs/lci-difftest/actions/runs/48249955306/job/148117604473 (`|`),
  https://github.com/sankalphs/lci-difftest/actions/runs/48249955323/job/148117603662 (`"`).
- Actual (lci Windows): the action runs, job `success`, no gap.
- Likely cause: design difference of the cache layout (`internal/remote/remote.go:256` `r.Dir = base/<sha>`). Fix idea (if
  wanted): on a Windows leg, fail a ref that holds `<>:"|?*` or a control character as GitHub does. Classify as low; the
  orchestrator may decide it is a GitHub runner limit, not an lci bug.
- Duplicates: none. Searched "NTFS ref", "filename, directory name". Related: #268 (upload-artifact NTFS characters).

---

## Fixtures

| fixture | windows | linux |
|---|---|---|
| ta-refs (40 files) | finding 1 (v_tilde, v_caret, v_anncommit, v_lwpeel, v_shatilde, v_treesha; v_head), finding 2 (p_dir), finding 3 (o_lt, o_pipe, o_quote); design gaps (v_tree, v_slash, o_nfd, p_sym); rest MATCH | finding 1, finding 2; design gaps (v_tree, v_slash, o_nfd); rest MATCH |
| ta-min-rev | finding 1 (rev, revcommit, revshim); revwf: GitHub refuses the file, lci gap (#206 class) | same |
| ta-min-dir | finding 2 (dirloc false red, dirrem gap) | same |
| ta-min-ntfs | finding 3 | MATCH |
| ta-min-wfctl (control for revwf) | MATCH except called-job names (#37) | same |

Logs: `findings/out_ta_1.log` (ta-refs), `findings/out_ta_2.log` (ta-min-rev, ta-min-dir), `findings/out_ta_3.log` (ta-min-ntfs, ta-min-wfctl).

## Comment candidates

- **#378** (uses: forms GitHub runs become gaps): finding 1 could be merged there (other cause: `resolve`, not `Parse`).
- **#206** (remote reusable workflow refused by GitHub is only a gap): also a revision ref
  `.../ta-called.yml@fx/ta-wf~0`: GitHub refuses the file (https://github.com/sankalphs/lci-difftest/actions/runs/48250746302);
  control `@fx/ta-wf` runs (run 48252311755); 5b2d0a9 `unsupported:remote-workflow-unavailable`, exit 0. (Main refuses it: fixed.)

## Notes

- GitHub resolves action refs with rev-parse rules (finding 1) but reusable-workflow refs only as branch, tag or SHA.
- `GITHUB_ACTION_PATH` is EMPTY in a node action's process on GitHub (both OS) and in lci: match.
- Process slip: one `lci run --json --no-cache --parallel 1` started by mistake in `D:\Coding\lci` (a failed `cd` also skipped
  the `export`, so it used the DEFAULT state dir and shared action cache), about 12:49-12:51 local (07:19-07:21Z); stopped
  after < 2 min. Checked after: no lci/go/test processes left; `git status` of `D:\Coding\lci` clean; `lci status --json`
  unchanged (newest run still c6265a8f); nothing new under `%LOCALAPPDATA%\lci\repos` or the shared `actions` dir from it.
  It left Go test temp entries in `%TEMP%` (`go-build*`, `Test*`, `lci-e2e-*`, `lci-tmp-*`, `lci-<n>` leg dirs,
  `lci-hosted-*.lock`; 58 entries, 245 MB) and 3 `%TEMP%\lci-slots` entries (an `lci` clone, two e2e `repo`s, ~9.6 MB): all deleted.
- WSL `/tmp/ta` was empty after run 1 (WSL VM restart, tmpfs); run 2 re-created it. The WSL legs of run 1 had finished.

## Checked and matching (GitHub = lci Windows and WSL)

- Controls: branch `fx/ta-lib`, annotated tag, lightweight tag, full SHA: same commit, same `GITHUB_ACTION_REF`/`_REPOSITORY`.
- `@fxtag-ta-ann^{}` (peeled annotated tag): runs on both (lci finds the `^{}` line of `ls-remote`).
- Odd ref characters (all at commit A): `ü/ß` (NFC), emoji, `+`, `#`, `%41` (not decoded), `&`, `'`, `,;=`, `$`, `(){}`,
  `!`, `` ` ``, unicode tag `fxtag-ta-ü`: run on both, `GITHUB_ACTION_REF` as written. (`<>|"` on Linux too.)
- `GITHUB_ACTION_REPOSITORY` keeps the written case (`Sankalphs/LCI-Difftest`); `GITHUB_ACTION_REF` keeps an upper-case SHA.
- Path forms: `sp ace/`, `ünï/`, `pct%41/`, `hash#x/`: run on both. `symyml/action.yml` symlink: runs on Linux (both);
  on Windows GitHub fails ("Unexpected value '../c/action.yml'"), lci gap (`unsupported:remote-action-missing`, ADR 0093).

## Ruled out

- GitHub fails "Set up job", lci gap (ADR 0093 / #150 class on 5b2d0a9; main fails the leg = match): ref with a trailing
  slash `fx/ta-lib/` ("unable to find version"), NFD spelling of the NFC branch `fx/ta-ü/ß`, an annotated tag of a tree
  (`fxtag-ta-tree`), `@HEAD` when the default branch has no action.
- Covered before, not rerun: a subdirectory with no action file, a trailing-slash path (`info/`) and path case (YR),
  same-name tag and branch, `action.yml`+`action.yaml`, `..` paths, `@` in ref (#376), `.git`
  (#375), `refs/` forms (#149), short SHA (ZD), force-moved/deleted refs and cache freshness (UD, #571), owner/repo case (UD).

## Cleanup

- Deleted: tags `fxtag-ta-ann`, `fxtag-ta-lw`, `fxtag-ta-ü`, `fxtag-ta-tree`; branches `fx/ta-ü/ß`, `fx/ta-a+b`, `fx/ta-a#b`,
  `fx/ta-a%41`, `fx/ta-a&b`, `fx/ta-a'b`, `fx/ta-a,b;c=d`, `fx/ta-a$b`, `fx/ta-(x){y}`, `fx/ta-a!b`, ``fx/ta-a`b``, `fx/ta-🙂`;
  `%TEMP%\ta` (27 MB: library build, private actions/state dirs, clones), WSL `/tmp/ta`. No `xk-*` dirs were made.
- KEPT (repro): library `fx/ta-lib`, `fx/ta-lib2`, `fx/ta-wf`; finding 3 refs `fx/ta-a<b>`, `fx/ta-a|b`, `fx/ta-a"b`;
  fixture branches `fx/ta-refs`, `fx/ta-min-rev`, `fx/ta-min-dir`, `fx/ta-min-ntfs`, `fx/ta-min-wfctl`. `ta-refs` cases that read the deleted tags or odd
  branches need `python findings/ta_pub.py publish` first (same SHAs), then `python findings/ta_pub.py delete` (keeps
  the library and finding 3 branches; `--all` deletes those too).
- Token scan of `findings/out_ta_1..3.log` and `out/ta-*`: no ghp_/ghs_/JWT/v1 strings.
