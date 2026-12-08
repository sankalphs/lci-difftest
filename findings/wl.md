# Findings, prefix wl (upload-artifact@v4 / download-artifact@v4: layout, versions, job flow)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows and WSL). Each finding was checked against HEAD source (still present).

Earlier artifact work that this child does not repeat: XO (`findings/xo.md`), issues #85 #138 #153 #154 #155 #201
#262-#270 #320 #324.

## 1. (design, ADR 0042) Artifact shims read a commit-SHA ref as the newest major: `download-artifact@<v4 SHA>` puts one pattern match flat (v5 rule), `upload-artifact@<v4 SHA>` applies `archive: false` (v7 rule)

- OS: both. Severity: medium (SHA pins are common: Dependabot, StepSecurity, org policies that require pinned actions).
  Design note: ADR 0042 says "A ref that is not a version tag (a commit SHA, a branch) gets the newest rule". This
  finding asks to change that design: GitHub runs the code of the pinned commit.
- Fixture `wl-ver` (jobs `vup`, `vdl`). GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47999703543
  (jobs `vup (ubuntu-latest)` https://github.com/sankalphs/lci-difftest/actions/runs/47999703543/job/147251563775,
  `vdl (ubuntu-latest)` https://github.com/sankalphs/lci-difftest/actions/runs/47999703543/job/147251664718).
- Minimal workflow:
  ```yaml
  on: push
  jobs:
    up:
      runs-on: ubuntu-latest
      steps:
        - run: mkdir -p d && echo alpha > d/a.txt
        - uses: actions/upload-artifact@v4
          with: {name: wl-v4, path: d}
        # v4.6.2 pinned by SHA; v4 has no archive input
        - uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02
          with: {name: wl-vpin, path: d/a.txt, archive: false}
    down:
      needs: up
      runs-on: ubuntu-latest
      steps:
        # v4.1.8 pinned by SHA, pattern matches one artifact
        - uses: actions/download-artifact@fa0a91b85d4f404e444e00e005971372dc801d16
          with: {pattern: wl-v4, path: pin}
        - run: find pin -type f
        - uses: actions/download-artifact@v4
          with: {name: wl-vpin, path: p2}
  ```
- Expected (GitHub, both OSes):
  - SHA-pinned upload: `##[warning]Unexpected input(s) 'archive', valid inputs are ['name', 'path', ...]`; the
    artifact is the zip `wl-vpin-<OS>` with `a.txt`. No artifact `a.txt`.
  - SHA-pinned download v4.1.8 with one match: `pin/wl-v4-<OS>/a.txt` (v4 always makes `<path>/<name>/`).
- Actual (lci Windows and WSL): the upload stores a raw artifact named `a.txt` (the `name:` is dropped, the run has an
  artifact `a.txt`, a download of `wl-vpin-<OS>` finds nothing); the download writes `pin/a.txt` (flat).
  Markers: `m.pin` GitHub `wl-v4-Linux/a.txt` / lci `a.txt`; `m.v.wl-vpin` GitHub `a.txt` / lci none;
  `names_other` GitHub `` / lci `a.txt,`.
- Minimal confirmation `wl-min-shapin`: https://github.com/sankalphs/lci-difftest/actions/runs/48001317075 (job
  `down (ubuntu-latest)` https://github.com/sankalphs/lci-difftest/actions/runs/48001317075/job/147256925995).
  Marker `pin`: GitHub `./wl-sp4-<OS>/a.txt,`, lci `./a.txt,`. Marker `byname` (download `wl-sppin-<OS>` by name after
  the SHA-pinned `archive: false` upload): GitHub `success|./a.txt,`, lci `failure|` (artifact not found). Both OSes.
- Control: `actions/download-artifact@v4.1.8` (tag) gives `tag/wl-v4-<OS>/a.txt` on both; `upload-artifact@v4`
  with `archive: false` zips on both (`utag`).
- Reproduce: `cd D:\Coding\lci-difftest && python harness/difftest.py all wl-ver` (or clone branch `fx/wl-ver` and run
  `lci run --json --os-policy strict --no-cache`).
- Likely cause: `internal/shims/artifact_shims.go:341` `actionMajor` returns 0 for a ref that does not start with
  `v`, and callers read 0 as newest (`:45` archive, `:199` v8 inputs, `:274` v5 flat rule). HEAD is the same
  (`artifact_shims.go:53`, `:257`, `:339`). Possible fix: resolve the SHA to a tag (lci already fetches action repos
  for `remote_actions`), or treat an unknown ref as the major of the nearest tag, or at least report a gap.
- Duplicate check: #320 (blocked/unknown refs run green) is about refs GitHub refuses; this is a ref GitHub runs.
  Sathvikar01/lci#76 (closed, "Detect invalid action refs even when a shim exists", an all-zero SHA) ends with
  "track the action versions a shim supports" but reports only an invalid SHA. Searches "SHA ref shim", "pinned sha",
  "artifact archive": no other match on sankalphs/lci or Sathvikar01/lci. Closest class: #50 (closed, setup-node/
  python/uv shims apply newer-major rules to older majors); fixed per major for setup shims (ede7914f), not for SHA
  refs and not for the artifact shims.

## 2. Artifact shims apply the newest v4 minor rules to every `v4.x.y` tag: `upload-artifact@v4.3.6` drops dotfiles, `@v4.0.0` honours `overwrite: true`

- OS: both. Severity: low-medium (a pinned older minor gives another artifact; with v4.3.x a deploy that reads a
  dotfile works on GitHub and fails in lci; with v4.0.x/v4.1.x a re-upload passes in lci and fails on GitHub).
- Fixture `wl-ver` (jobs `v436`, `v400`). GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47999703543
  (`v436 (ubuntu-latest)` https://github.com/sankalphs/lci-difftest/actions/runs/47999703543/job/147251563563,
  `v400 (ubuntu-latest)` https://github.com/sankalphs/lci-difftest/actions/runs/47999703543/job/147251563851).
- Minimal workflow:
  ```yaml
  on: push
  jobs:
    v436:
      runs-on: ubuntu-latest
      steps:
        - run: mkdir -p d && echo alpha > d/a.txt && echo X=dummy > d/.env
        - uses: actions/upload-artifact@v4.3.6     # hidden files excluded only from v4.4.0
          with: {name: wl-v436, path: d}
    v400:
      runs-on: ubuntu-latest
      steps:
        - run: mkdir -p d e && echo alpha > d/a.txt && echo one > e/one.txt
        - uses: actions/upload-artifact@v4.0.0
          with: {name: wl-v400, path: d}
        - uses: actions/upload-artifact@v4.0.0     # overwrite exists only from v4.2.0
          continue-on-error: true
          with: {name: wl-v400, path: e, overwrite: true}
  ```
- Expected (GitHub, both OSes): `wl-v436-<OS>` holds `.env` and `a.txt`. The second v4.0.0 upload warns
  `Unexpected input(s) 'overwrite', valid inputs are ['name', 'path', 'if-no-files-found', 'retention-days', 'compression-level']`
  and fails `(409) Conflict: an artifact with this name already exists on the workflow run`; the artifact keeps `a.txt`.
- Actual (lci Windows and WSL): `wl-v436-<OS>` holds only `a.txt`; the second v4.0.0 upload passes and replaces the
  artifact (`one.txt`). Markers `m.v.wl-v436`, `m.v.wl-v400`, `o.u400b` (GitHub `failure`, lci `success`).
- Minimal confirmation `wl-min-v4minor`: https://github.com/sankalphs/lci-difftest/actions/runs/48001324748 (job
  `down (ubuntu-latest)` https://github.com/sankalphs/lci-difftest/actions/runs/48001324748/job/147256943571). Markers on
  both OSes: `m436` GitHub `./.env,./a.txt,` / lci `./a.txt,`; `again` GitHub `failure` / lci `success`; `m400` GitHub
  `./a.txt,` / lci `./one.txt,`.
- Release notes: upload-artifact v4.2.0 "Ability to overwrite an Artifact"; v4.4.0 "no longer include hidden files
  and folders by default". Other minor-gated inputs: download-artifact `pattern`/`merge-multiple` from v4.1.0,
  `artifact-ids` from v4.3.0 (not run).
- Likely cause: `internal/shims/artifact_shims.go:341` `actionMajor` keeps only the major; `collect` and `put` apply
  the v4.4+/v4.2+ rules for every v4 ref. HEAD is the same.
- Duplicate check: #320 covers refs GitHub refuses (v1-v3); `@v4.x` runs on GitHub. No match for "include-hidden-files
  version", "v4.3", "overwrite v4.0". Closest class: #50 (closed; newer-major rules in setup shims, majors only).

## 3. (Windows) upload-artifact: `path:` lines that differ only in letter case get a case-folded artifact root; GitHub compares case-sensitively and keeps the top directory

- OS: windows. Severity: low (needs two lines that spell one directory in two cases; the downloaded layout loses a
  directory level, so a later `dl/Out/s1/a.txt` is missing in lci).
- Fixtures `wl-art2` (cases c1, c2, c3) and minimal `wl-min-caselca` (https://github.com/sankalphs/lci-difftest/actions/runs/48000690547, job `down`
  https://github.com/sankalphs/lci-difftest/actions/runs/48000690547/job/147254844227: `./Out/s1/a.txt,./Out/s2/b.txt,`;
  lci Windows `./s1/a.txt,./s2/b.txt,`; the control with one spelling gives `./s1/a.txt,./s2/b.txt,` on both).
  GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48000182229 (job `up (windows-latest)`
  https://github.com/sankalphs/lci-difftest/actions/runs/48000182229/job/147253128311 logs
  `The least common ancestor is D:\a\lci-difftest\lci-difftest. This will be the root directory of the artifact`
  for c1-c3).
- Minimal workflow (real directory `out`):
  ```yaml
  on: push
  jobs:
    up:
      runs-on: windows-latest
      steps:
        - run: mkdir -p out/s1 out/s2 && echo alpha > out/s1/a.txt && echo bravo > out/s2/b.txt
          shell: bash
        - uses: actions/upload-artifact@v4
          with:
            name: wl-lca-mixed
            path: |
              Out/s1
              out/s2
    down:
      needs: up
      runs-on: windows-latest
      steps:
        - uses: actions/download-artifact@v4
          with: {name: wl-lca-mixed, path: m}
        - run: find m -type f
          shell: bash
  ```
- Expected (GitHub): the root is the workspace (`getMultiPathLCA` compares segments with `!==`); the artifact holds
  `Out/s1/a.txt` and `out/s2/b.txt`, extracted on Windows as `m/Out/s1/a.txt`, `m/Out/s2/b.txt`. wl-art2 markers:
  c1 (`T/s1/a.txt` + `t/s2/b.txt`) `T/s1/a.txt;T/s2/b.txt`, c2 (`t/s1/a.txt` + `T/s2/b.txt`) `t/s1/a.txt;t/s2/b.txt`,
  c3 (`T/s1` + `t/s2`) `T/s1/a.txt;T/s2/b.txt`.
- Actual (lci Windows): root `.../t` (case-folded common prefix); the artifact holds `s1/a.txt`, `s2/b.txt` for c1-c3.
  Linux matches (the other spelling does not exist there).
- Control: `T/s*/a.txt` + `t/s2/b.txt` (c4) matches: there `getSearchPaths` drops the second line (an ancestor in
  upper case), so GitHub also has one search path.
- Likely cause: `internal/shims/artifact_shims.go:692` `commonDir` compares with `strings.EqualFold` when `fold`
  (Windows, macOS), and `artifactRel` (`:497`) maps the files below the folded root. Sathvikar01/lci#510 added the fold to
  stop `../` paths on macOS. GitHub: `upload-artifact` `src/shared/search.ts` `getMultiPathLCA` (case-sensitive) after
  `@actions/glob` `getSearchPaths` (dedupe case-insensitive on Windows). HEAD is the same (`artifact_shims.go:887`).
- Duplicate check: Sathvikar01/lci#510 (closed) is the macOS `../` crash that made the fold; it does not compare with
  GitHub. Searches "least common ancestor case", "artifact root case": no other match.

## 4. (Linux) upload-artifact: a `path:` line below a file (ENOTDIR) fails the step, also when another line already covers it; GitHub never stats that line

- OS: linux. Severity: low (a stale or generated path list such as `dist` + `dist/app.js/extra`).
- Fixtures `wl-art2` (c11) and minimal `wl-min-notdir`. GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48000191335 (job `up (ubuntu-latest)`
  https://github.com/sankalphs/lci-difftest/actions/runs/48000191335/job/147253154935).
- Minimal workflow:
  ```yaml
  on: push
  jobs:
    up:
      runs-on: ubuntu-latest
      steps:
        - run: mkdir -p t/sub && echo alpha > t/a.txt && echo bravo > t/sub/b.txt
        - uses: actions/upload-artifact@v4
          with:
            name: wl-n2
            path: |
              t
              t/a.txt/none.txt
  ```
- Expected (GitHub ubuntu): n1 (`t/a.txt` + `t/a.txt/none.txt`) and n2 (`t` + `t/a.txt/none.txt`) pass and upload
  (`a.txt`, `sub/b.txt` for n2): `@actions/glob` `getSearchPaths` drops a search path that has an ancestor search path,
  so the line below the file is never `lstat`ed. n3 (only that line) and n4 (`t/sub/b.txt` + that line) fail on GitHub
  too (lstat ENOTDIR is not ENOENT). Windows: all four pass on both (Windows reports a missing path).
- Actual (lci WSL): n1 and n2 fail, no artifact; the later download of `wl-n2-Linux` fails (marker `d2` empty).
  n3, n4 and the `actions/cache/save` case n5 match GitHub.
- Likely cause: `internal/shims/artifact_shims.go:558` `collect` stats every include line and returns any error that is not
  `fs.ErrNotExist`; it does not drop lines below another include line first. HEAD: same (`artifact_shims.go:752`,
  `invalidName` is false off Windows).
- Duplicate check: searches "ENOTDIR", "not a directory", "upload path below a file": no match on either repo.

## 5. (low) download-artifact: `path: ~name` (no slash) is a workspace directory `~name`; GitHub replaces the `~` with the home directory (`$HOME` + `name`)

- OS: both. Severity: low (rare spelling). On GitHub ubuntu the step fails, on Windows it writes beside the profile.
- Fixtures `wl-art2` (step `tl`) and minimal `wl-min-tilde` (https://github.com/sankalphs/lci-difftest/actions/runs/48000698811:
  ubuntu outcome `failure`; Windows `download-path` `C:\Users\runneradminwl-td-48000698811`; lci both `success`,
  `<workspace>/~wl-td-<id>`). GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48000182229
  (job `down (ubuntu-latest)` https://github.com/sankalphs/lci-difftest/actions/runs/48000182229/job/147253326069:
  `##[error]Unable to download artifact(s): EACCES: permission denied, mkdir '/home/runnerwl-tl-48000182229-Linux'`;
  job `down (windows-latest)` https://github.com/sankalphs/lci-difftest/actions/runs/48000182229/job/147253326120: success,
  files in `C:\Users\runneradminwl-tl-…`, `download-path` = that directory).
- Minimal workflow:
  ```yaml
  - uses: actions/download-artifact@v4
    with: {name: wl-td, path: ~wl-td}
  ```
- Expected: download-artifact v4 `src/download-artifact.ts:36-38`: `if (inputs.path.startsWith('~')) inputs.path =
  inputs.path.replace('~', os.homedir())`, so `~wl-td` is `/home/runnerwl-td` (EACCES on ubuntu, step fails) or
  `C:\Users\runneradminwl-td` (Windows, passes).
- Actual (lci Windows and WSL): success; the files go to `<workspace>/~wl-td`; `download-path` is that path.
- Likely cause: `internal/shims/artifact_shims.go:404` `pathLine` expands only `~`, `~/` and `~\` (the `@actions/glob`
  rule, right for upload-artifact and cache), and `downloadArtifact` (`:235`) uses the same `absPath`. HEAD: same (`:484`).
- Duplicate check: Sathvikar01/lci#892 (closed) is HOME vs USERPROFILE for `~/x`; searches "tilde download": no other match.

## Fixtures

All run with `lci_args: ["--parallel", "1"]`. Harness logs: `findings/out_wl_1.log` (wl-art, wl-ver),
`out_wl_2.log` (wl-art2, wl-min-notdir), `out_wl_3.log` (wl-min-caselca, wl-min-tilde, wl-min-dneg).

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| wl-art (first try; fixture slip: c5 used the k1 name, `up` failed on both, downstream skipped) | 2 marker diffs: #85 at 5b2d0a9 (`mx2`), shared workspace (`m.ow`) | 3: same + F4 (`c11`) | https://github.com/sankalphs/lci-difftest/actions/runs/47999696715 |
| wl-ver | 7 diffs: F1 (`m.pin`, `m.v.wl-vpin`, `m.v.a.txt`, `names_other`), F2 (`m.v.wl-v436`, `m.v.wl-v400`, `o.u400b`) | same 7 | https://github.com/sankalphs/lci-difftest/actions/runs/47999703543 |
| wl-art2 | 7 diffs: F3 (`m.c.wl-c1/c2/c3`), F5 (`tl`, `s.down.tl`), `!!` comment (`m.c.wl-c5`), `m.rw` (shared workspace, ruled out) | 6 diffs: F4 (`s.up.c11`, `m.c.wl-c11`), F5, `!!` comment, `m.rw` | https://github.com/sankalphs/lci-difftest/actions/runs/48000182229 |
| wl-min-notdir | MATCH | 3 diffs: F4 (`n1`, `n2`, `d2`) | https://github.com/sankalphs/lci-difftest/actions/runs/48000191335 |
| wl-min-caselca (windows-only) | 1 diff: F3 (`mixed`) | MATCH (no legs) | https://github.com/sankalphs/lci-difftest/actions/runs/48000690547 |
| wl-min-tilde | 2 diffs: F5 | 3 diffs: F5 | https://github.com/sankalphs/lci-difftest/actions/runs/48000698811 |
| wl-min-dneg | 1 diff (`!!` comment) | 1 diff (same) | https://github.com/sankalphs/lci-difftest/actions/runs/48000707070 |
| wl-min-shapin | 2 diffs: F1 (`pin`, `byname`) | same 2 | https://github.com/sankalphs/lci-difftest/actions/runs/48001317075 |
| wl-min-v4minor | 3 diffs: F2 (`m436`, `again`, `m400`) | same 3 | https://github.com/sankalphs/lci-difftest/actions/runs/48001324748 |

Harness log of the last two: `findings/out_wl_4.log`.

Total: 9 fixtures, 4 harness commands (one fixture slip, rerun as wl-art2). Full MATCH on both hosts: none.

## Comment candidates

- **#324** (open, `actions/cache` `!!` double negation): upload-artifact has the same `!!` bug. `path: |` with
  `t/s1/a.txt` and `!!t/s2/b.txt`: GitHub reads `!!` as an include (two search paths, root `t`, the artifact holds
  `s1/a.txt` and `s2/b.txt`); lci reads it as an exclude of the literal `!t/s2/b.txt` and uploads only `a.txt` (root
  `t/s1`). Both OSes. Fixture `wl-min-dneg`, https://github.com/sankalphs/lci-difftest/actions/runs/48000707070
  (download marker `files`: GitHub `./s1/a.txt,./s2/b.txt,`, lci `./a.txt,`). Cause: `internal/shims/artifact_shims.go:527`
  `collect` strips one `!` only (HEAD `:721` same). `@actions/glob` `Pattern` flips `negate` for each leading `!`.

## Notes

- HEAD (205 commits after 5b2d0a9) was read for each finding: `actionMajor`, `commonDir` with `EqualFold`,
  `pathLine` `~` rule and the `collect` stat error path are unchanged.
- `upload-artifact` v4 `getSearchPaths`/`getMultiPathLCA` were read from `actions/upload-artifact@v4`
  (`src/shared/search.ts`) and `download-artifact@v4` (`src/download-artifact.ts`) to predict cases.
- Lci runs in the shared workspace (no `--isolate`), so two jobs that write one directory see each other's files.
  Fixtures must give each job its own directories (wl-art `ow1`/`ow2`, wl-art2 `callee` `rb` vs `runbin` `rb`).

## Checked and matching

- Upload: `.hdir/f.txt` literal file below a hidden dir (uploaded on both; basename rule), `.hdir/*.txt` with
  `if-no-files-found: error` (fails on both), `t/.hs/x.txt` literal (uploaded on both), `T/s*/a.txt` + `t/s2/b.txt` on
  Windows (one search path on both), `t/s1/a.txt` + `t/s1/a.txt/none.txt` + `T/S1/A.TXT` on Windows, Linux
  `cc/Case.txt` + `cc/case.txt` (both kept), exec bit lost (`runbin` fails exit 126 on Linux on both, passes on Windows),
  outputs shape (`artifact-id` digits, `artifact-url` GitHub URL, `artifact-digest` hex64).
- Download: pattern `wl-c*-<OS>` into subdirs, the same artifact twice into one path, download over a read-only file
  (fails on both; GitHub retries 5 times), a pattern with no match (success, no dir), `defaults.run.working-directory`
  (actions use the workspace: no path → workspace root, `path: dlw` → `<ws>/dlw`), `merge-multiple: true` (flat) and
  false (subdirs; planted `cat mg/a.txt` fails on both), `download-path` relative values.
- Job flow: upload in a job that fails later + `if: always()` upload after the failure, download in an `always()`
  job (`needs.fail.result` = failure, both artifacts there); planted dotfile deploy (hidden `.env` dropped: fails on
  both), `include-hidden-files: true` deploy (passes on both); upload/download in local composite actions (outputs
  mapped from `steps.u.outputs.artifact-id`); upload in a local reusable workflow under a matrix, download in the
  caller; `overwrite: true` from another job (download gets only the new files, after the fixture used separate dirs).
- `actions/cache/save@v4` with `t` + `t/a.txt/none.txt` passes on both (wl-min-notdir n5).
- `download-artifact@v4.1.8` (tag) with one pattern match: subdir on both; `upload-artifact@v4` with `archive: false`:
  warning + zip on GitHub, zip in lci.

## Ruled out

- `mx2` in wl-art (matrix legs of one job upload one name; lci 5b2d0a9 fails the second leg): #85, fixed after
  5b2d0a9 (b6da5d39).
- `m.ow` in wl-art (lci artifact had an extra `f1.txt`) and `m.rw` in wl-art2 (extra `run.sh`): shared workspace,
  two jobs wrote one directory (fixture artifact, design).
- Job naming of the matrix reusable call (`call (windows-latest) / build` vs `call / build (windows-latest)`): #37.
- Not tested again (covered by XO / filed): names with invalid characters, `compression-level`/`retention-days`
  invalid values (#154), empty inputs (#262), `..` paths (#155), `artifact-ids` (zh), trailing `/` (#263), symlinks,
  empty dirs, CRLF (xo matched).
