# UM findings: upload/download-artifact option combinations

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (same commit 5b2d0a9). Main read
at 4e2d132b for "still on main".

Method:
- Earlier children covered most of the area (XO, WL, ZH, L, W; see their "Matched" lists). UM tests what is
  left: the minor-tag input/output sets of the actions (action.yml and `src/download-artifact.ts` /
  `src/shared/upload-artifact.ts` read at each tag with `gh api`), same-job `overwrite` and old/new
  `artifact-id`s, `artifact-ids` forms (duplicates, blanks, found + missing), `retention-days` above the
  maximum, `if-no-files-found: warn`.
- Status: done. 5 fixtures, 2 findings (both OSes).

## 1. download-artifact shim reads `pattern`/`merge-multiple` on `@v4.0.0` and `artifact-ids` on `@v4.1.x`-`@v4.2.1` (inputs those tags lack); `@v4.0.0` passes with no artifact

- OS: both. lci 5b2d0a9 (Windows, WSL). Still on main 4e2d132b: `downloadArtifact`
  (internal/shims/artifact_shims.go:255-388) reads `pattern`, `merge-multiple` and `artifact-ids` for every tag and
  has no zero-artifact error; only upload-artifact got minor-tag rules (`actionAtLeast`, fix 18920fc0 for #458).
- Tags (action.yml + `src/download-artifact.ts` read with `gh api`): `v4.0.0` inputs `name, path, github-token,
  repository, run-id` (no `pattern`, no `merge-multiple`) and it throws `No artifacts found for run '<id>' in
  '<repo>'` when a no-name download finds no artifact; `v4.1.0`-`v4.2.1` add `pattern`/`merge-multiple` (no
  `artifact-ids`); `v4.3.0` adds `artifact-ids`.
- GitHub (minimal fixture `um-min-dlv4`, branch fx/um-min-dlv4):
  - dl.yml run https://github.com/sankalphs/lci-difftest/actions/runs/48236132636, jobs
    https://github.com/sankalphs/lci-difftest/actions/runs/48236132636/job/148071628178 (ubuntu),
    https://github.com/sankalphs/lci-difftest/actions/runs/48236132636/job/148071628326 (windows):
    `@v4.2.1` with `artifact-ids: 999999999` warns `Unexpected input(s) 'artifact-ids', valid inputs are ['name',
    'path', 'pattern', 'merge-multiple', 'github-token', 'repository', 'run-id']`, downloads all 4 artifacts into
    `path/<name>/`, success. `@v4.0.0` with `pattern: um-ma-<OS>` + `merge-multiple: true` warns `Unexpected
    input(s) 'pattern', 'merge-multiple'`, downloads every artifact into `path/<name>/` (not flat).
  - none.yml run https://github.com/sankalphs/lci-difftest/actions/runs/48236132615 (jobs .../job/148071571526,
    .../job/148071571837): `@v4.0.0` with no artifact in the run fails `No artifacts found for run ...`.
- Actual (lci, both OSes): `@v4.2.1` fails `none of the provided artifact IDs were found in this run: 999999999`
  (marker `d421` success vs failure, `d421_b` y vs n); `@v4.0.0` applies the pattern and flattens (`d400_flat_a`
  n vs y, `d400_sub_b` y vs n); `@v4.0.0` with no artifact passes (`e400` failure vs success). In the larger
  fixture `um-ver` also: `@v4.0.0` `merge-multiple: yes` fails in lci (getBooleanInput), GitHub ignores the input
  and passes; `@v4.1.9` with `artifact-ids` + `pattern` applies the pattern on GitHub, lci fails on the ID.
- Repro: `python harness/difftest.py all um-min-dlv4`.

```yaml
  down:
    needs: up          # up uploads um-ma-<OS> (a.txt) and um-mb-<OS> (b.txt) with upload-artifact@v4
    runs-on: ubuntu-latest
    steps:
      - id: d421
        continue-on-error: true
        uses: actions/download-artifact@v4.2.1            # no artifact-ids input before v4.3.0
        with: {artifact-ids: "999999999", path: md/d421}  # GitHub: all artifacts, success; lci: fails
      - id: d400
        continue-on-error: true
        uses: actions/download-artifact@v4.0.0            # no pattern/merge-multiple before v4.1.0
        with: {pattern: "um-ma-${{ runner.os }}", merge-multiple: true, path: md/d400}
        # GitHub: md/d400/<every name>/...; lci: md/d400/a.txt only
# none.yml (no artifact in the run):
      - uses: actions/download-artifact@v4.0.0            # GitHub fails "No artifacts found for run"; lci passes
        with: {path: mn-e400}
```

- Severity: medium-low. Only tag refs (`@v4.0.0`-`@v4.2.1`); a SHA ref gets the newest rules by design (ADR 0042).
  Such a step gets another file set, and a step that fails on GitHub passes in lci (and the reverse). lci reports
  no gap (`gaps: []`, `skipped_actions: []`).
- ADR: 0116 "Not done" says shim versions are not tracked in general, but #458 (minor-tag rules of upload-artifact)
  was taken as a bug and fixed (18920fc0, 2026-12-08, after ADR 0116), and ADR 0042 models per-version rules for
  the artifact shims. So this is a new bug, not a documented gap. On main only `uploadArtifact` calls
  `actionAtLeast` (lines 75, 82); no other gate exists for the download inputs.
- Duplicates: #458 (closed) is the upload-artifact half; its body lists these download inputs as "not run", and
  fix 18920fc0 changed only upload-artifact. Could be filed new or as a reopen/comment on #458. Sathvikar01/lci:
  all 59 issues of the `artifact` search read; none about versions, tags or `Unexpected input`.

## 2. (low) upload-artifact shim sets `artifact-url` for `@v4.0.0` and `artifact-digest` for every tag before `@v4.5.0`; those tags give the outputs empty

- OS: both. lci 5b2d0a9. Still on main: `storeArtifact` (internal/shims/artifact_shims.go:213-218) sets all three
  outputs for every tag.
- Tags (read with `gh api`): `src/upload-artifact.ts@v4.0.0` sets only `artifact-id`; `v4.1.0`-`v4.4.3` add
  `artifact-url`; `v4.5.0` adds `artifact-digest` (`src/shared/upload-artifact.ts:22`).
- GitHub: fixture `um-min-upout` (branch fx/um-min-upout), run
  https://github.com/sankalphs/lci-difftest/actions/runs/48236139670 (jobs .../job/148071594631 ubuntu,
  .../job/148071594968 windows): `@v4.0.0` `artifact-url` and `artifact-digest` empty, `@v4.4.3` `artifact-digest`
  empty. lci both OSes: all `set` (markers `u400_url`, `u400_digest`, `u443_digest`).
- Repro: `python harness/difftest.py all um-min-upout`.

```yaml
      - id: u400
        uses: actions/upload-artifact@v4.0.0
        with: {name: "um-o400-${{ runner.os }}", path: mo/x.txt}
      - id: u443
        uses: actions/upload-artifact@v4.4.3
        with: {name: "um-o443-${{ runner.os }}", path: mo/x.txt}
      - shell: bash
        env:
          URL400: ${{ steps.u400.outputs.artifact-url }}
          DG400: ${{ steps.u400.outputs.artifact-digest }}
          DG443: ${{ steps.u443.outputs.artifact-digest }}
        run: |
          echo "DIFF::u400_url=${URL400:+set}"      # GitHub '' / lci set
          echo "DIFF::u400_digest=${DG400:+set}"    # GitHub '' / lci set
          echo "DIFF::u443_digest=${DG443:+set}"    # GitHub '' / lci set
```

- Severity: low (a step that tests the output, e.g. `if: steps.u.outputs.artifact-digest != ''`, takes another
  branch). Same class as #458 and finding 1; could be one issue with finding 1.
- No gap reported. ADR 0116 "Not done" and #458: as finding 1.
- Duplicates: none in sankalphs/lci (#458 covers only inputs). Sathvikar01/lci (59 `artifact` issues read):
  Sathvikar01/lci#44 asked to add `artifact-digest` (done), not to drop it for old tags.

## Fixtures

| fixture | GitHub runs | windows | linux |
|---|---|---|---|
| um-ver | 48235852432, 48235852609 | 15 diffs (findings 1, 2) | 15 diffs (findings 1, 2) |
| um-opts | 48235858414 | MATCH (annotations: #99) | MATCH (annotations: #99) |
| um-min-dlv4 | 48236132615, 48236132636 | 5 diffs (finding 1) | 5 diffs (finding 1) |
| um-min-upout | 48236139670 | 3 diffs (finding 2) | 3 diffs (finding 2) |
| um-probe | 48236362009, 48236362013, 48236362067 | MATCH | MATCH |

Run URLs: https://github.com/sankalphs/lci-difftest/actions/runs/<id>. Harness logs: findings/out_um_1.log (um-ver,
um-opts), out_um_2.log (minimal fixtures), out_um_3.log (um-probe).

## Comment candidates

- **#99** upload-artifact `retention-days: 400` (above the repo maximum 90): GitHub warns `Retention days cannot be
  greater than the maximum allowed retention set within the repository. Using 90 instead.`; lci writes only a
  notice (`retention-days is not applied ...`). download-artifact `artifact-ids: "<id>,<id>"` (one ID twice): GitHub
  warns `Could not find the following artifact IDs: ` (empty list, a quirk of `artifacts.length <
  artifactIds.length`); lci gives no warning. The other shim warnings (no files found, missing IDs) exist in the
  lci step log as `##[warning]` but are not in `result.json` annotations (already in #99). Fixture um-opts, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48235858414 (`python findings/o_annot_cmp.py um-opts`).

## Notes

- lci 5b2d0a9 and main 4e2d132b were both read: findings 1 and 2 are unchanged on main.
- `actions/upload-artifact/merge@v4`: 5b2d0a9 has no shim (`internal/shims/artifact_merge.go` added later, #153).
  Every merge difference on 5b2d0a9 is #153, so no merge fixture was run.
- Fixtures put `runner.os` in every artifact name and pattern, because a GitHub run holds the artifacts of both
  matrix legs and each lci host runs one leg. The v5 single-artifact rule was tested with one workflow per OS
  (no matrix), so the run has exactly one artifact.
- Free commit memory was 3.4-4.9 GB before each run; WSL ran normally.

## Checked and matching

- um-opts (both OSes): `overwrite: true` in the same job gives a new `artifact-id`; a third upload of the name
  without `overwrite` fails (409 on GitHub); a later job's download by the old ID fails (`None of the provided
  artifact IDs were found`), by the new ID, by `"<id>,<id>"`, `"<id>, 999999999"` (warning, success) and
  `" <id> , "` succeed and give the overwritten content; download-artifact@v5 by one ID is flat in `path`;
  download by name gives the new content; `retention-days: 400` uploads; `if-no-files-found: warn` with no match
  passes with an empty `artifact-id`.
- um-probe (both OSes): download by name and by pattern in the same job right after the upload (GitHub had no
  listing lag this time); `merge-multiple: true` with one file name in two artifacts (success, one `k.txt`;
  winner not compared); `merge-multiple: true` where one artifact has a file `x` and the other a directory `x/`
  fails on both, in both orders of the pattern; a run with exactly one artifact: v5 with no selector and v5 with
  `merge-multiple: false` are flat, v4 is `path/<name>/`.
- um-ver controls: `upload-artifact@v4.5.0` and `@v4` set `artifact-digest`; `@v4.4.3` sets `artifact-url`;
  `download-artifact@v4.3.0` with an unknown ID fails on both; `@v4.1.0` `pattern` + `merge-multiple` flat on both;
  `@v4.1.0` and `@v4` with no artifact in the run pass on both.

## Ruled out

- Annotation differences in um-opts (lci has none in `result.json`): #99 (shim warnings without annotations);
  Node 20 deprecation warnings: GitHub runner, #99.
- `~` in download `path:`: checked only by reading `inputs.path.replace('~', os.homedir())` in
  `src/download-artifact.ts` (v4.0.0-v5.0.0) against `downloadArtifact` + `nodeHomedir` (main): same rule.
- Not tested again (covered by XO, WL, ZH, L, W): path globs, `!` excludes, LCA, hidden files, symlinks, empty
  files/dirs, file names, `compression-level`, `retention-days` 0/invalid, empty inputs, `..`, case, upload v4
  minor input rules (#458).
