# Findings: prefix `uk` (filesystem and platform semantics after checkout and in steps)

lci build: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL Ubuntu-26.04). Runs: `python findings/yv_pub.py all <fixture>`
(xu_pub publish with gitlinks; Windows and WSL legs one after another).

## 1. Shared workspace: checkout `submodules: true` passes for a gitlink with no `.gitmodules` entry or a malformed `.gitmodules`; GitHub fails the checkout (false green)

- OS: both (Windows and Linux legs), shared workspace (the `lci run` default). `--isolate` matches GitHub for the
  two variants run isolated (uk-gl-none-iso, uk-gl-nomap-iso); the bad/bad2/case variants were run shared only.
- lci: 0.0.0-dev+5b2d0a9. `pendingSubmodules` is unchanged on main 4e2d132b.
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/48233001763 (no `.gitmodules`) and
  https://github.com/sankalphs/lci-difftest/actions/runs/48233007653 (`.gitmodules` maps only another path):
  the checkout step fails on ubuntu-latest and windows-latest:
  `##[error]fatal: No url found for submodule path 'orphan' in .gitmodules` / `The process '/usr/bin/git' failed with exit code 128`.
- Actual (lci, shared): the checkout step is `success`, no gap (`result.skipped` empty), `ok: true` without the
  planted job. The step has only the generic note `submodules are not updated in the shared workspace; run: git
  submodule update --init --recursive` (`result.shimmed[].notes`), the same note as for a repo with healthy
  submodules. `--isolate` (uk-gl-none-iso https://github.com/sankalphs/lci-difftest/actions/runs/48233026534,
  uk-gl-nomap-iso https://github.com/sankalphs/lci-difftest/actions/runs/48233032630): checkout fails as on GitHub.
- ADR 0040 says a submodule "not initialized or at another commit" is `unsupported:checkout-submodules`, and
  "Initialized submodules, or none, give only a note"; Consequences: "`submodules: true` with no local submodules
  ... is still green". These repos are not "no submodules": they have a gitlink that git cannot map, or a
  `.gitmodules` git cannot parse, so GitHub's checkout fails. The ADR does not cover it; new bug, not an ADR gap.
- Scope: `lci push` isolates by default (ADR 0109), so the push gate should catch it (by code path; `lci push` was not
  run). It hits `lci run`, `isolate: false`, and leg caches of shared runs.
- Real case: `git add` of a folder that holds its own `.git` (git prints "You've added another git repository inside
  your current repository") commits a gitlink with no `.gitmodules` entry. A workflow with `submodules: true` then
  fails on GitHub; `lci run` says green.
- Fixture `fixtures/uk-gl-none` (4 jobs; published with `findings/yv_pub.py`, `xu.json`
  `{"gitlinks": {"orphan": "<any sha>"}}`, no `.gitmodules`). Excerpt:

```yaml
on: push
jobs:
  subtrue:
    runs-on: ${{ matrix.os }}
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    steps:
      - id: co
        uses: actions/checkout@v4
        with:
          submodules: true
      - if: always()
        shell: bash
        run: echo "DIFF::true_co=${{ steps.co.outcome }}"
```

- Repro (run on Windows, 5b2d0a9, `findings/uk_repro.sh`): in a new repo with the workflow committed, an empty
  `orphan/` folder (so the tree is clean) and `git update-index --add --cacheinfo 160000,<any sha>,orphan &&
  git commit -m gitlink`, `lci run --json`: `ok: true`, checkout `success`, no gap. GitHub: checkout failure.
- `git submodule status` in the repro repos (Git 2.55 on Windows):
  - no `.gitmodules`, unmapped path, other-case path: `fatal: no submodule mapping found in .gitmodules for path 'orphan'`;
  - malformed `.gitmodules` + gitlink: `fatal: bad config line 2 in file .../.gitmodules`;
  - malformed `.gitmodules`, no gitlink: empty output, exit 0 (GitHub fails in `git submodule sync`, which reads
    `.gitmodules`).
- Likely cause: `internal/shims/checkout.go` `pendingSubmodules` (line ~249): returns false when `.gitmodules` does
  not exist (`os.Stat`), and when `git submodule status` fails (`if err != nil { return false }`); a malformed file
  with no gitlink gives empty status. Then no gap and no failure. GitHub runs `git submodule sync` and
  `git submodule update --init --force`, which fail. A fix: treat a status error (and a `.gitmodules` that
  `git config -f .gitmodules -l` cannot read) as a failure or gap; also check gitlinks when `.gitmodules` is absent.
- Same cause, same result (checkout fails on GitHub, lci green, both OSes, `submodules: false` passes on both):
  - malformed `.gitmodules` (`[submodule "orphan"` with no `]`) with a gitlink (uk-gl-bad,
    https://github.com/sankalphs/lci-difftest/actions/runs/48233590155) and with NO gitlink at all (uk-gl-bad2,
    https://github.com/sankalphs/lci-difftest/actions/runs/48233595631): GitHub `fatal: bad config line 2 in file
    .../.gitmodules`. So a repo without submodules but with a broken `.gitmodules` is green in lci.
  - `.gitmodules` maps `path = Orphan` and the gitlink is `orphan` (uk-gl-case,
    https://github.com/sankalphs/lci-difftest/actions/runs/48233601643): GitHub fails "No url found" on Windows too
    (index paths compare with case).
- Related: a mapped submodule without `url` (uk-gl-nourl, https://github.com/sankalphs/lci-difftest/actions/runs/48233020263)
  gives the gap `unsupported:checkout-submodules` (GitHub fails "No url found"): a listed gap, not a false green.
- Duplicate check: sankalphs/lci "submodule", "gitmodules", "No url found", "gitlink": only #389 (--isolate uncommitted
  gitlink) and #538 (SSH submodule). Sathvikar01/lci#71 (initialize submodules or report coverage, the origin of
  the gap) and Sathvikar01/lci#321 (strict checkout, submodule at the wrong commit) are related, not this case. Not a duplicate.
- Severity: medium (false green; the embedded-repository mistake is common).

## Fixtures

All published with `python findings/yv_pub.py all <fixture>` (gitlinks from `xu.json`). `lci_args`: `--parallel 1`
(`-iso`: `--isolate --parallel 1`).

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| uk-gl-none (orphan gitlink, no .gitmodules) | 2 jobs differ (finding 1) | 2 jobs differ (finding 1) | 48233001763 |
| uk-gl-nomap (.gitmodules maps another path) | 2 jobs differ (finding 1) | 2 jobs differ (finding 1) | 48233007653 |
| uk-gl-empty (.gitmodules entry, no gitlink) | MATCH | MATCH | 48233013945 |
| uk-gl-nourl (entry without url) | gap `unsupported:checkout-submodules` (GitHub fails) | same | 48233020263 |
| uk-gl-none-iso | MATCH | MATCH | 48233026534 |
| uk-gl-nomap-iso | MATCH | MATCH | 48233032630 |
| uk-gl-bad (malformed .gitmodules + gitlink) | 2 jobs differ (finding 1) | 2 jobs differ (finding 1) | 48233590155 |
| uk-gl-bad2 (malformed .gitmodules, no gitlink) | 2 jobs differ (finding 1) | 2 jobs differ (finding 1) | 48233595631 |
| uk-gl-case (mapping path in other case) | 2 jobs differ (finding 1) | 2 jobs differ (finding 1) | 48233601643 |
| uk-rtemp | MATCH | MATCH | 48233302066 |
| uk-rtemp-iso | MATCH | MATCH | 48233315940 |
| uk-case | MATCH | MATCH | 48233309128 |
| uk-case-iso | MATCH | MATCH | 48233321586 |
| uk-ign-iso (dirty tree via `yv.json`) | 2 markers differ (ADR 0121 design) | same | 48234282783 |

Run URLs: `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`. Each fixture has a planted red job
(`planted`), red on both sides.

## Comment candidates

- None. (uk-gl-nourl is a listed gap, `unsupported:checkout-submodules`; GitHub fails there. It is ADR 0040 behavior,
  not a false green.)

## Notes

- `%TEMP%` holds 19 `lci-<n>` dirs (2026-12-06..08) and ~390 empty `lci-hosted-<hash>.lock` files (2026-12-06/07,
  `internal/executor/hosted.go` hostedLock). Not attributed: other children and test suites ran on this host. Not
  deleted (some may be live RUNNER_TEMP dirs). Not compared (no GitHub side).
- The harness report drops lci step notes; finding 1's note text comes from the local repro (`findings/uk_repro.sh`,
  run on Windows in a scratch dir, then deleted).
- Cleanup (2026-12-09), checked with `ls` after `rm`: Windows `%TEMP%\lci-difftest-work\fx_uk-*` (14 clones, ~8 MB
  each), the `%TEMP%\lci-slots\<key>` slots that held only `fx_uk-*` clones (17 + 1); WSL `~/difftest-work/fx_uk-*`
  (108 MB + 8 MB) and 17 `/tmp/lci-slots/<key>` slots (`findings/uk_cleanup.sh`). No `lci-<n>` RUNNER_TEMP dir with a
  uk marker is left on either host. No secrets, variables or environments were made.
- Left behind on purpose: branches `fx/uk-*` (14) on sankalphs/lci-difftest; fixture dirs `fixtures/uk-*` (14, a few
  KB each); `out/uk-*` (~1.6 MB); `findings/out_uk_{1..4}.log` (~25 KB, no tokens), `findings/uk_repro.sh`,
  `findings/uk_cleanup.sh`.

## Checked and matching

- uk-gl-* `submodules: false` (default) with an orphan gitlink, an unmapped gitlink, a `.gitmodules` entry with no
  gitlink: checkout passes on both sides, both OSes, shared and `--isolate`. uk-gl-empty (entry, no gitlink) with
  `submodules: true`/`recursive`: passes on both (MATCH).
- uk-rtemp / uk-rtemp-iso (both OSes; GitHub https://github.com/sankalphs/lci-difftest/actions/runs/48233302066):
  - a file written to `runner.temp` in one step is seen in the next (bash -> pwsh);
  - a step that empties `runner.temp` (bash `rm -rf "$RUNNER_TEMP"/*`, pwsh `Remove-Item` of every child): the next
    steps start (bash, pwsh, python), `GITHUB_EVENT_PATH` exists again, the file-command dir exists, and
    `GITHUB_OUTPUT`, `GITHUB_ENV`, `GITHUB_PATH`, `GITHUB_STEP_SUMMARY` work;
  - a step that removes the `runner.temp` dir itself: the next steps run and the file commands work (both OSes).
- uk-case / uk-case-iso (GitHub https://github.com/sankalphs/lci-difftest/actions/runs/48233309128):
  - `working-directory: SUB` for a dir `sub`: Windows runs with bash `basename $PWD` = `SUB`, pwsh leaf `sub`,
    python `SUB`, cmd `%~nxI` `sub`; Linux fails bash/pwsh/python steps. Same on lci.
  - `working-directory: ${{ env.UPWS }}/sub` (workspace upper-cased) and a lower-case first character: same
    outcomes (Windows success; Linux upper fails, lower `/` unchanged).
  - hashFiles: `SUB/*.TXT`, `**/A.TXT`, `SUB/A.TXT` equal the lower-case hash on Windows and are '' on Linux;
    absolute `<workspace>/sub/a.txt` matches; the workspace prefix upper-cased (also as a glob) or with a lower-case
    drive letter gives '' on Windows (GitHub's under-workspace check compares with case). lci gives the same.
  - `uses: ./ACT` for dir `act`, and a local action whose file is `Action.yml`: run on Windows, fail on Linux. Same.
- uk-ign-iso (`--isolate`, dirty clone made by `yv.json`; GitHub https://github.com/sankalphs/lci-difftest/actions/runs/48234282783):
  files ignored by the committed `.gitignore` (`a.log`, `sub/c.log`), a file in an ignored directory (`build/b.txt`)
  and a file ignored only through `.git/info/exclude` (`ex.txt`) are not in the isolated leg (both OSes), as on
  GitHub. The two other markers differ by ADR 0121 design: a modified tracked file under an ignore rule (`keep.log`,
  committed with `extra`) and an untracked file are copied into the leg.

## Ruled out

- Locale, `LANG`/`LC_ALL`, timezone (`date +%Z`), console code page, Python preferred encoding: lci 5b2d0a9 sets
  none of them for steps (only `LC_ALL=C` for its own git calls), so steps see the host values: host environment
  (ADR 0032; XY). Windows code page is #144.
- umask and modes of new files (Linux 0022, 644/755): covered by VG and G (`--hosted` sets 022, ADR 0083).
- `TEMP`/`TMP`/`TMPDIR` not per leg on 5b2d0a9: #429 (ADR 0030 on main adds a per-leg OS temp dir).
- Checkout content already covered by other children, not repeated: exec bit, NFC/NFD names, eol/`text=auto`/
  `eol=crlf`/`binary`/`working-tree-encoding` (WU, YV); paths over 260 chars (WU, #477; host Git has no
  `core.longpaths`); case-twin files (XU MATCH); LFS pointers (XU); odd names, blanks, `#`, `%`, `&`, leading `-`, 8.3
  names in the workspace path (YQ); path shapes of `GITHUB_WORKSPACE`/`RUNNER_TEMP`/`PWD` (WG, #441); dirty tree in `--isolate` (ADR 0121, YV; ignored
  files: uk-ign-iso above); shared tree untracked/ignored files (ADR 0040 design).
- `export-ignore`: it changes only `git archive`, not a checkout (remote actions: #377). Not run.
- Empty directories: git does not store them. Not run.
