# Findings, prefix zz (isolation between the workflows of one push)

lci version: Windows `lci 0.0.0-dev+5b2d0a9 (5b2d0a9df5d2..., windows/amd64)`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2 (linux/amd64)`.
Harness runs use `lci run --json --os-policy strict --no-cache` (default `--parallel 1`, shared workspace). The extra modes
(`--isolate`, `--isolate --parallel 3`) are local reruns of the same published commits on both hosts (`difftest.py win linux compare`
with a temporary `lci_args`).

## F1. Artifacts are shared by all workflows of one lci run: workflow B downloads workflow A's artifacts, and an upload of a name that A used fails

- OS: both. All modes: `--parallel 1`, `--parallel 3`, `--isolate`.
- Minimal workflows (`fixtures/zz-min-artifact2`):
  ```yaml
  # a.yml
  name: zz-min-artifact2-a
  on: push
  jobs:
    up:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      defaults: {run: {shell: bash}}
      steps:
        - run: mkdir -p oa && echo a > oa/who.txt
        - uses: actions/upload-artifact@v4
          with: {name: 'zzm-${{ runner.os }}', path: oa}
  # b.yml
  name: zz-min-artifact2-b
  on: push
  jobs:
    down:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      defaults: {run: {shell: bash}}
      steps:
        - run: sleep 30
        - name: download all artifacts of this run
          uses: actions/download-artifact@v4
          with: {path: all}
        - run: echo "DIFF::all=$(ls all 2>/dev/null | tr '\n' ' ')"
        - name: download the artifact of a.yml by name
          id: other
          continue-on-error: true
          uses: actions/download-artifact@v4
          with: {name: 'zzm-${{ runner.os }}', path: other}
        - run: echo "DIFF::other=${{ steps.other.outcome }} $(cat other/who.txt 2>/dev/null)"
        - run: mkdir -p ob && echo b > ob/who.txt
        - name: upload the name that a.yml used
          uses: actions/upload-artifact@v4
          with: {name: 'zzm-${{ runner.os }}', path: ob}
  ```
- Steps: `python harness/difftest.py all zz-min-artifact2` (or in a copy: `lci run --json --os-policy strict --no-cache`).
- Expected (GitHub): each workflow is its own run with its own artifacts. In b.yml, "download all" finds nothing (`all=`),
  the download by name fails (`##[error]Unable to download artifact(s): Artifact not found for name: zzm-Linux`), and the
  upload of `zzm-<os>` passes. Job green.
  b.yml run: https://github.com/sankalphs/lci-difftest/actions/runs/47730159399 (jobs .../job/146337441533, .../job/146337441906);
  a.yml run: https://github.com/sankalphs/lci-difftest/actions/runs/47730159435.
- Actual (lci, both hosts): `DIFF::all=zzm-Windows` / `zzm-Linux` (a.yml's artifact), `DIFF::other=success a` (a.yml's file),
  and the last step fails: `##[error]an artifact named "zzm-Windows" already exists in this run; set overwrite: true to replace it`.
  `b.yml/down` = failure, lci exit 1, where GitHub is green.
- Larger fixture `fixtures/zz-art-dl` (two identical workflows, each uploads `zzdl-<wf>-<os>`; after `sleep 30` each downloads all,
  `pattern: zzdl-*` with `merge-multiple: true`, and the other workflow's name):
  GitHub https://github.com/sankalphs/lci-difftest/actions/runs/47728502334, https://github.com/sankalphs/lci-difftest/actions/runs/47728502344.
  lci: the later workflow lists both workflows' artifacts, merges `only-a.txt` into b's download, and the by-name download of the
  other workflow succeeds (GitHub: failure). With `--isolate --parallel 3` both workflows see each other's artifacts, and
  `merge-multiple` gives a.yml the **content of b.yml's `who.txt`** (`a_mm_who`: GitHub `a`, lci `b`). So a workflow can pass
  or fail on files of another workflow, and the result depends on the order.
  Note for counting: the `a_all` diff at `--parallel 1` (and the missing other-OS name in `b_all`) is NOT F1: the harness uses
  `--os-policy strict`, so the other-OS upload leg does not run locally. Only the names of the other workflow are the leak.
- `fixtures/zz-art-same` (both workflows upload `zzsame-<os>`, then download it by name): GitHub both green
  (https://github.com/sankalphs/lci-difftest/actions/runs/47728507135, https://github.com/sankalphs/lci-difftest/actions/runs/47728507155);
  lci: `b.yml/up` fails with the "already exists in this run" error, `b.yml/down` is `skip:needs-failed`, exit 1. (Not
  tested: with `overwrite: true` b would likely replace a's artifact, so a later download in a.yml would get b's files.)
- Likely cause: one artifact store for the whole lci run: `internal/runner/runner.go:199`
  `artifacts: shims.NewArtifacts(opt.ArtifactDir)` with `ArtifactDir: filepath.Join(run.Dir, "artifacts")`
  (`internal/cli/cmd_run.go:608`). The names are not scoped by workflow: `internal/shims/artifacts.go:121` `free` (the
  "already exists in this run" error), `names()` (:177) and `get()` (:201) list every artifact of every workflow. ADR 0042 says
  "the jobs of one run must still see each other's artifacts"; on GitHub a run is one workflow, so the store should be per
  workflow file (for example `<run-dir>/artifacts/<workflow file>/<name>`; reusable called workflows share the caller's run).
  `artifact-id` numbering should then also be per workflow run. `workflow_run` replays (ADR 0112) are separate lci runs and
  do not use this store ("cross-run artifact download is not part of this"), so a per-workflow store breaks no chain.
  A `download-artifact` with `github-token` and `run-id: ${{ github.run_id }}` counts as this run (`thisRun`,
  `artifact_shims.go:311`); with the shared run id (#194) it also reads every workflow's artifacts.
- Duplicate check: sankalphs/lci "artifact workflow", "artifact another workflow", "artifact already exists",
  "download-artifact other workflow", "merge-multiple": only #85 (upload of the same name from another job of the same
  workflow fails). #85 shares the upload check (`artifacts.go:121`) but is about one workflow; the download leaks are not in it.
  A fix of #85 alone (allow the upload) would make b.yml replace or mix with a.yml's artifact. Sathvikar01/lci: #897, #475,
  #393 (other artifact bugs), none about workflows. Not a duplicate. Related: #194 (one `github.run_id` for all workflows).

## F2. (low, likely by design) `$HOME` is shared by every job and workflow of the run, also with `--isolate`; lci says nothing

- OS: both. Fixture `fixtures/zz-ctx` (j1 writes `$HOME/zz-<sha8>-<wf>-j1.mark`, j2 `needs: j1` lists them after `sleep 20`, then
  removes its own).
- Expected (GitHub): each job is a new VM, so j2 sees no file (`a_j2_home=`):
  https://github.com/sankalphs/lci-difftest/actions/runs/47728512303, https://github.com/sankalphs/lci-difftest/actions/runs/47728512316.
- Actual (lci): `--parallel 1` (with or without `--isolate`): `a_j2_home=zz-dc82e8d8-a-j1.mark`; `--isolate --parallel 3`:
  `a_j2_home=zz-dc82e8d8-a-j1.mark zz-dc82e8d8-b-j1.mark` (the other workflow's file too). Exit 0, no note or warning.
- Likely cause: the step env starts from the host environment (`internal/executor/local.go:171` `Environ()`, used in
  `internal/runner/step.go:686`), so `HOME`/`USERPROFILE` are the user's (`--hosted` on Linux only
  moves the workspace and temp under `$HOME/work`, ADR 0083). ADR 0079 says an isolated leg runs "as on a fresh runner", but no
  ADR says that `$HOME` stays shared. Files in `~` (for example `~/.npmrc`, `~/.m2/settings.xml`, `~/.cargo/credentials`,
  `~/.gitconfig` that a step writes) reach later jobs and later runs. Probably a documented-limit candidate, not a fix: a per-leg
  `HOME` would lose the user's tool caches.
- Duplicate check: sankalphs/lci "HOME leak": #45 (tool cache, not `$HOME`). Sathvikar01/lci #517 (HOME vs USERPROFILE in the
  cache shim, different). Not a duplicate. Worth at most a docs note.

## F3. (low) With `--parallel 1` the workflows of a push run one after another, so a workflow never sees side effects that another workflow makes while it runs

- OS: both. Fixture `fixtures/zz-cache`: each workflow's j1 saves `zzc-<wf>-<os>-<sha>` with `actions/cache/save@v4`; j2
  (`needs: j1`) sleeps 40 s and restores the other workflow's key.
- Expected (GitHub): the two workflow runs start together, so each j2 hits the other's cache (caches are per branch):
  `a_other_hit=true who=b`. https://github.com/sankalphs/lci-difftest/actions/runs/47728517508, https://github.com/sankalphs/lci-difftest/actions/runs/47728517526.
- Actual (lci, default `--parallel 1`): all jobs of a.yml run before any job of b.yml, so a.yml/j2 misses
  (`a_other_hit= who=a` in the shared workspace, `who=` with `--isolate`). With `--isolate --parallel 3` it matches (plain
  `--parallel 3` not run for zz-cache).
- Likely cause: scheduling order at one slot (`internal/runner/runner.go:288` `schedule(order)`: whole workflows in file order). The same order causes #197 (job groups never
  overlap). Not worth its own issue; it could be a comment on #197 (the note that #197 asks for at `--parallel 1` could also say
  that workflows run one after another).

## Ruled out / matches

- Per-workflow context values match on both hosts, in all modes: `github.workflow`, `GITHUB_WORKFLOW_REF` (path@ref),
  `github.workflow_ref == env.GITHUB_WORKFLOW_REF`, `github.workflow_sha == github.sha`, `github.job_workflow_sha` (empty),
  `github.run_attempt`/`GITHUB_RUN_ATTEMPT` (1/1), `github.run_number` > 0, `GITHUB_JOB` (zz-ctx). `github.run_id` is #194.
- `RUNNER_TEMP` is a new directory per leg (no mark of j1 in j2, none across workflows), in all modes (`internal/executor/local.go:88`).
- `GITHUB_ENV`/`GITHUB_OUTPUT`: 50 writes per job in two workflows at `--parallel 3`: each job got its own value (`a_env=a`,
  `a_j2_out=a`); the files are in `<leg RUNNER_TEMP>/_runner_file_commands` (`internal/runner/step.go:499`).
- Annotations: `python findings/o_annot_cmp.py zz-ctx`: MATCH on both hosts. Step summaries are stored per workflow file and job
  (`.git/lci/runs/<run>/a.yml/j1/1/4-summary.md`, `b.yml/j1/...`).
- Workspace: with the default shared tree (`lci run`), files that a job writes are seen by later jobs of its workflow and by
  the other workflow (`b_j1_ws=zz-a-j1.mark`). Documented (ADR 0030, 0079, 0091; `push` isolates since ADR 0109). With
  `--isolate` no file crosses. `result.json` has `workspace: shared` and no warning (the fixture `.gitignore` hides the marks,
  so the cmd_run.go:891 left-files warning cannot show). Plain `--parallel 3` (zz-ctx, both hosts): j2 of each workflow sees
  both workflows' workspace marks, as expected for the shared tree.
- Leg cache key has the job key `<workflow file>/<job>` and the workflow (`internal/runner/cache.go:255`): identical jobs in
  a.yml and b.yml do not share a leg cache entry (read only; the harness uses `--no-cache`).
- `--isolate` slot key is per job key `<workflow file>/<job id>` (`internal/runner/leg.go:140`, `slotKey`), and a busy slot
  falls back to a fresh tree (`internal/executor/slot.go:58`): two workflows with the same job id do not share a slot.
- actions/cache across workflows: lci has one cache store per run, GitHub one per branch; with `--parallel 3` the result matches
  (zz-cache). See F3 for `--parallel 1`.
- Tool cache (`RUNNER_TOOL_CACHE`): not tested by writing (side effects, #45 covers it).

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| zz-art-dl (p1) | 4 diffs (3 F1, 1 os-policy strict) | 4 diffs (3 F1, 1 os-policy strict) |
| zz-art-dl (--isolate) | 4 diffs (3 F1, 1 os-policy strict) | 4 diffs (same) |
| zz-art-dl (--isolate --parallel 3) | 7 diffs (F1) | 7 diffs (F1) |
| zz-art-same | 5 diffs (F1) | 5 diffs (F1) |
| zz-ctx (p1) | 5 diffs (workspace: design; F2) | 5 diffs (same) |
| zz-ctx (--isolate) | 2 diffs (F2) | 2 diffs (F2) |
| zz-ctx (--parallel 3) | 4 diffs (workspace: design; F2) | 4 diffs (same) |
| zz-ctx (--isolate --parallel 3) | 2 diffs (F2) | 2 diffs (F2) |
| zz-cache (p1) | 1 diff (F3 + shared workspace) | 1 diff (same) |
| zz-cache (--isolate) | 1 diff (F3) | 1 diff (F3) |
| zz-cache (--isolate --parallel 3) | MATCH | MATCH |
| zz-min-artifact | 5 diffs (F1; fixture mistake: `mkdir o` met a.yml's `o` in the shared tree, so the upload did not run; replaced by zz-min-artifact2) | same |
| zz-min-artifact2 | 4 diffs (F1) | 4 diffs (F1) |

Outputs in `out/<fixture>/`: `report.md`/`windows.json`/`linux.json` are the harness (`--parallel 1`) runs; `report-iso.md`,
`report-iso-p3.md`, `report-p3.md` (zz-ctx) are the local reruns. No `zz-min-*` fixture for F2/F3 (low notes); zz-ctx and
zz-cache are their evidence. All `$HOME` marks were removed (checked on both hosts).
