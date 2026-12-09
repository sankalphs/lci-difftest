# UD findings: freshness and identity of the remote action / reusable workflow cache

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL same commit 5b2d0a9.

Method:
- Action source branch `fx/ud-act` (actions `ud/a` composite, `ud/n` node20, `ud/nest` composite that uses
  `ud/a@fxtag-ud-lw`), workflow source branch `fx/ud-wf` (`ud-lib.yml` calls `./.github/workflows/ud-lib2.yml`
  and runs `./.github/actions/udloc` after checkout), tags `fxtag-ud-lw` / `fxtag-ud-an`. Built and moved by
  `findings/ud_tool.py state N` (states 1-4: new commits, action.yml -> action.yaml, node -> composite,
  lightweight <-> annotated tags, force-push back to state 1, tag deleted).
- Consumer fixture `fixtures/ud-consume` (branch `fx/ud-consume`, `on: [push, workflow_dispatch]`,
  `remote_actions: true`). Each round: `ud_tool.py round <tag> ud-consume consume.yml` dispatches the workflow on
  GitHub and runs lci (no `--no-cache`) in one persistent clone per host (`findings/ud_local.py`) with a private
  `LCI_ACTIONS_DIR`, then compares markers, GitHub "Download action repository ... (SHA:...)" lines and
  `result.remote[]`. Round files: `out/ud-rounds/*.json`.

## 1. Any failed `git ls-remote` (also a local git error) runs the saved old commit of a moved remote action ref: no warning, ok true, old leg replayed (false green)

- Severity: medium (false green with an outdated action; by code `lci push` would then post green, not run). OS: both.
- lci: 5b2d0a9. Main (d3dfd14b, read from code, not run) has the same fallback in `internal/remote/remote.go` `fetch()`: every
  `resolve()` error that is not `notFoundError` reads the saved ref and sets `Offline` (no change after 5b2d0a9 in
  that branch of the code; `git grep offline` finds no warning in `internal/cli` or `internal/runner`).
- How it was found: in round r3 (state 3, `out/ud-rounds/r3.json`) Windows lci resolved
  `sankalphs/lci-difftest@fx/ud-act` and `Sankalphs/LCI-Difftest@fx/ud-act` to the state-2 commit 6e405a3
  (`offline: true`), while `fxtag-ud-an` and `fx/ud-wf` of the SAME repository resolved online in the same run.
  Legs `br`, `casej`, `node`, `pin` came from the leg cache of round 2 (`mode: cached`), and `nest`/`wrap` ran the
  state-2 files (`nest-v2`, `a-v2/file-v2`). GitHub ran state 3 (`a-v3/file-v3`, `ncomp-v3`, SHA b9306aab8d).
  Cause on this host: the global git config has `http.postBuffer` = 1 GB; lci runs up to 4 `git ls-remote` at once
  (ADR 0099), and each fails with `fatal: Out of memory, malloc failed (tried to allocate 1048576000 bytes)` when commit
  memory is low (8 concurrent plain `git ls-remote` calls: 7 failed). Three more Windows runs at state 3: 1-3 refs
  `offline: true` in each. So the trigger is a local git failure, not "the server cannot be reached" (ADR 0093).
- Minimal fixture `fixtures/ud-min-offline` (branch `fx/ud-min-offline`), `.lci.yml` `remote_actions: true`:

```yaml
on: [push, workflow_dispatch]
jobs:
  use:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: sankalphs/lci-difftest/ud/a@fx/ud-mv
        with:
          key: mv_${{ runner.os }}
```

  `ud/a` is a composite action that prints `DIFF::<key>=a-<version>/<ver.txt>`.
- Repro (deterministic, both OS; a local git refusal in place of the out-of-memory error):
  1. `fx/ud-mv` = 6e405a3 (state 2, prints `a-v2/file-v2`). `lci run --json` (no `--no-cache`): `remote` sha 6e405a3,
     online; leg executed, `a-v2/file-v2`. lci saves the ref.
  2. Force-push `fx/ud-mv` to 2fd9870 (state 1, `a-v1/file-v1`).
  3. `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=protocol.https.allow GIT_CONFIG_VALUE_0=never lci run --json`
     (git refuses at once: `fatal: transport 'https' not allowed`).
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/48212770058, same ref state):
  `Download action repository 'sankalphs/lci-difftest@fx/ud-mv' (SHA:2fd98703d1...)`, `mv=a-v1/file-v1`. lci without
  the injected config: Linux sha 2fd9870 online, `a-v1/file-v1` (round m2).
- Actual (lci Windows and WSL, rounds m7/m8): `remote: [{ref: fx/ud-mv, sha: 6e405a3..., cached: true, offline: true}]`,
  exit 0, `ok: true`, `warnings: []`, `gaps: []`, `parity: {status: complete, gaps: 0}`. Default run: the leg is
  `mode: cached` from step 1 (`success:cached`). `--no-cache`: the leg runs the OLD action, `mv=a-v2/file-v2`.
  Windows with `http.postBuffer=100000000000` injected (round m2): the same (`offline: true`, cached leg); the natural
  1 GB-postBuffer evidence is r3 and the three reruns r3w1-r3w3 (1-3 refs `offline: true` each, stale `casej` leg in r3w1).
- Against ADR 0093: the saved ref is for "when the server cannot be reached", but lci takes it for every git error
  (out of memory, refused protocol; by code also proxy/TLS or credential-helper errors), and in r3 the same server
  answered other refs of the same repository in the same run.
- Design question (separate): an offline resolution gives no warning, no note and `parity: complete`; only
  `result.remote[].offline` shows it, and the leg cache key holds the old SHA, so the old pass is replayed.
- Likely cause: `internal/remote/remote.go` `fetch()` (5b2d0a9 lines 241-253): `case err != nil:` uses the saved ref
  for any `resolve()` error. No warning is raised for `Offline` in `internal/cli` / `internal/runner`.
- Duplicate check: #379 (closed; the server's "repository not found" counted as offline) is the nearest; this is
  another trigger (local git failure) and the missing warning. Sathvikar01/lci#644, Sathvikar01/lci#822 are other
  offline-ref cache bugs (other server, long ref). No match for "offline warning", "ls-remote".

## 2. Concurrent lci runs: an action that wrote into its own directory makes the other run delete and re-download that directory while the first run's step uses it

- Severity: low-medium (random false red in a concurrent run, for actions that write into their own directory, e.g.
  Python `__pycache__`, generated config). OS: both.
- lci: 5b2d0a9. Main: same by code, not run (`internal/remote/remote.go` fetch: "A directory with a marker and missing files is
  damaged", `removeAll(entry)` at HEAD line ~304, then a new download).
- Minimal fixture `fixtures/ud-min-mut` (branch `fx/ud-min-mut`), action `ud/mut@fx/ud-mut` (commit e839b74b):

```yaml
# ud/mut/action.yml (ver.txt holds "mut-v1")
runs:
  using: composite
  steps:
    - shell: bash
      run: |
        d="$GITHUB_ACTION_PATH"
        echo "DIFF::mut_pre_${RUNNER_OS}=$( [ -e "$d/gen.txt" ] && echo yes || echo no )"
        echo x > "$d/gen.txt"
        gone=no
        for i in $(seq 1 60); do [ -e "$d/ver.txt" ] || gone=yes; sleep 0.25; done
        echo "DIFF::mut_gone_${RUNNER_OS}=$gone"
# .github/workflows/mut.yml: on: [push, workflow_dispatch]; matrix os ubuntu/windows; one step
#   - uses: sankalphs/lci-difftest/ud/mut@fx/ud-mut
```

- Repro: `python findings/ud_race.py <work_root> <empty actions dir> <out_prefix> 6`: two clones, one shared
  `LCI_ACTIONS_DIR`, run A (`lci run --json --os-policy strict --parallel 1 --no-cache`) and 6 s later run B. A's step
  writes `gen.txt` into the action directory; B's fetch finds the tree sum changed (extra file), removes
  `<actions>/sankalphs/lci-difftest/<sha>` and downloads it again (`cached: false` in B's `remote`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/48213423222): every job has its own action
  copy: `mut_gone=no` on both OS.
- Actual (Windows `out/ud-rounds/raceWA.json`, WSL `raceLA.json`): run A `mut_gone=yes` (its `ver.txt` was missing for
  a moment during B's download), run B `cached: false`. Here A still passed because the file came back before the
  loop ended; a step that reads an action file in that window (node `require`, `python $GITHUB_ACTION_PATH/x.py`)
  fails. Without A's write, B uses the entry as is (rounds above, `cached: true`).
- Control (Windows, `out/ud-rounds/raceCA.json`/`raceCB.json`, B starts 25 s later, after A ended): A `mut_gone=no`;
  B `cached: false`, `mut_pre=no` (B fetched the commit again because of A's `gen.txt`). So the re-fetch itself is
  tested; the bug is only the deletion while another process runs the action.
- Likely cause: one shared commit directory serves all processes and all jobs (ADR 0093); the intact check of
  Sathvikar01/lci#645 / #44 treats a change made by a running action as damage and removes the directory with no
  cross-process lock (ADR 0099: "There is no cross-process lock").
- Duplicate check: #192 (open) covers files that an action changes staying for later jobs/runs and notes, by code,
  that a new file makes the next run fetch again; it does not cover the deletion under a running step of another
  process. #535 is the same pattern for the tool cache. Could be a comment on #192 if the orchestrator prefers.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| ud-consume (4 ref states, rounds r1a-r4n; driver `findings/ud_tool.py`; jobs `lw`/`nest` need tag `fxtag-ud-lw` re-created) | MATCH except finding 1 (r3, host postBuffer) and the #150 nested case (r4) | MATCH except the #150 nested case (r4) |
| ud-min-offline (finding 1) | diff (offline stale SHA) | diff (offline stale SHA) |
| ud-min-mut (finding 2, `findings/ud_race.py`) | diff (`mut_gone=yes`) | diff (`mut_gone=yes`) |
| ud-refs (ref forms, harness `all`; job `pobj` needs tag `fxtag-ud-obj` re-created on 2fd9870, new tag object SHA) | MATCH except gaps for short SHA / case ref (#150) and my fixture's missing `udloc` | same |
| ud-wfcase (case owner/repo + SHA-pinned reusable workflow) | MATCH (umbrella rows only) | MATCH (umbrella rows only) |
| ud-py314 (side task, private LCI_TOOL_CACHE) | diff: 3.11.9 (host uv too old, environment) | not run (WSL uv 0.13.13 lists 3.14.10) |

GitHub runs: ud-consume rounds r1b https://github.com/sankalphs/lci-difftest/actions/runs/48211449205 (state 1),
r2 https://github.com/sankalphs/lci-difftest/actions/runs/48211696790, r3
https://github.com/sankalphs/lci-difftest/actions/runs/48211917056, r4
https://github.com/sankalphs/lci-difftest/actions/runs/48212329555; ud-min-offline
https://github.com/sankalphs/lci-difftest/actions/runs/48212770058; ud-min-mut
https://github.com/sankalphs/lci-difftest/actions/runs/48213423222; ud-refs
https://github.com/sankalphs/lci-difftest/actions/runs/48212875415; ud-wfcase
https://github.com/sankalphs/lci-difftest/actions/runs/48213151529; ud-py314
https://github.com/sankalphs/lci-difftest/actions/runs/48213733312.

Kept branches: fx/ud-act (state 1), fx/ud-wf, fx/ud-keep1 (2fd9870, state 1), fx/ud-keep2 (6e405a3, state 2),
fx/ud-keepw1, fx/ud-mv (now 6e405a3), fx/ud-mut, and the fixture branches. Finding 1 repro moves fx/ud-mv between
fx/ud-keep2 and fx/ud-keep1. Tags fxtag-ud-* were deleted at the end.

## Comment candidates

- **#150** (Set up job resolution): GitHub also resolves the actions NESTED in a remote composite in "Set up job"
  (the log of job `nest` has `Download action repository 'sankalphs/lci-difftest@fxtag-ud-lw'` before any step). With
  the nested ref deleted (round r4), GitHub fails the job before any step:
  `Unable to resolve action sankalphs/lci-difftest@fxtag-ud-lw, unable to find version fxtag-ud-lw`
  (https://github.com/sankalphs/lci-difftest/actions/runs/48212329555/job/147991428157). lci (both OS) runs the
  composite's first step (`nest_self=nest-v1`), then skips the inner step as a gap
  (`skip:remote-action-unavailable`), leg `success`, exit 0. Also (ud-refs,
  https://github.com/sankalphs/lci-difftest/actions/runs/48212875415): the GitHub messages for a short SHA
  (`the provided ref 2fd9870 is the shortened version of a commit SHA, which is not supported`) and a case-changed
  ref (`FX/UD-KEEP1`: unable to find version); lci gives gaps for both (as #150's design note says).
## Notes

- Side task verdict (setup-python 3.14 on Windows): environment, not an lci bug (#116 is closed and about other forms). `setup-python` `python-version: '3.14'` with host uv 0.8.13 (2025-08,
  `~/.local/bin/uv.exe`): uv's own list has only `cpython-3.14.0rc2`, so `uv python install 3.14` installs the rc, lci
  refuses it (`uv installed python 3.14, but no installed version matches 3.14`), keeps it in the tool cache (58 MiB,
  never used) and runs host 3.11.9 with the mismatch warning (ADR 0041/0073 fallback, `ok: true`). GitHub:
  3.14.10 (run above). WSL uv 0.13.13 lists 3.14.10. Not an lci bug; only if wanted: lci does not check the uv
  version or ask uv for a final release only.
  Repro: private `LCI_TOOL_CACHE` under %TEMP%, fixture `fixtures/ud-py314`, `lci run --json --os-policy strict --no-cache`.
- Host: the global git config has `http.postBuffer` = 1 GB. Every plain `git ls-remote` that lci (and other tools)
  run allocates it; with 2-3 GB of free commit memory, parallel ls-remote calls fail with "Out of memory" (8
  concurrent: 7 failed). Other children: lci's remote-action runs on this host can go offline at random (finding 1).
  `findings/ud_local.py` sets `GIT_CONFIG_*` `http.postBuffer=1048576` for lci's git.
- A matrix call of a remote reusable workflow whose callee makes a nested call is `unsupported:reusable-workflow`
  (documented in `internal/workflow/call.go`: "A call stays as written (unsupported) when its matrix cannot be given
  to the called jobs"). ud-consume uses two plain calls (`lib_u`, `lib_w`).
- Not tested: a moving ref that is both a branch and a tag (the names cannot be both `fx/ud-*` and `fxtag-ud-*`; YR
  covered the static case, tag wins on both). `refs/pull/N/head` refs (#149 area). Two jobs of one run while the ref
  moves between them (lci resolves once per invocation by design, ADR 0099).
- ADR 0095 (`--actions-cache persist`, ref scopes) is in this area but was not tested.
- The leg cache key holds the remote commits (`internal/runner/cache.go` legCacheKeys); a remote action inside a
  local or remote composite turns the leg cache off (`action.go` remoteAction, `noCache`): seen as `nest`/`wrap`
  always `executed`.

## Checked and matching

GitHub = lci (Windows and WSL), round by round, with the leg cache and a persistent private `LCI_ACTIONS_DIR` (no
`--no-cache`); a warm rerun with nothing moved (r1c) proved both caches live (legs `cached`, remote `cached: true`):
- Branch with `/` moved by a new commit (r2, r3) and force-pushed back to an older commit (r4, A->B->A): new SHA at
  once; r4 legs came from the state-1 leg cache entries (same SHA, valid). r4 again with `--no-cache` (r4n, both OS): every
  executed marker = GitHub r4 (`a-v1`, `n-v1`, `wf-v1`, `wf2-v1`, `loc=consumer`), except the #150 `nest` case.
- Lightweight tag moved; annotated tag re-created on a new commit; lightweight -> annotated and annotated ->
  lightweight at the same name (r3); tag deleted (r4: GitHub fails the job, lci gap, documented ADR 0093 / #150).
- `action.yml` -> `action.yaml` and node20 -> composite at the same branch (r3).
- `Sankalphs/LCI-Difftest` (case) for an action and for a reusable workflow: GitHub runs both; lci the same (on
  Windows both spellings share the commit directory; a cold parallel fetch of both is benign).
- Same action at a pinned SHA and at the moving branch in one job (`pin`): the SHA step keeps state 1, the branch
  step follows the branch.
- Upper-case 40-hex SHA and the SHA of an annotated tag object as the ref: run on both.
- Remote composite that uses another ref of the same repository (`nest` -> `ud/a@fxtag-ud-lw`): follows the tag.
- Local composite that uses a remote action at a branch (`wrap`): follows the branch; leg never cached.
- Remote reusable workflow at a moving branch: `./.github/actions/udloc` after checkout is the CALLER's copy
  (`loc=consumer`) on both; the nested `./.github/workflows/ud-lib2.yml` call reads the callee commit; a change of
  only the nested file (r2) is seen at once (called-job leg cache key holds `workflow` owner/repo/path@sha). SHA-pinned
  reusable workflow (ud-wfcase).
- Four lci processes with one cold `LCI_ACTIONS_DIR` while the branch moves between the second and third start:
  each run is consistent (SHA = files that ran), no `fetch-*` left over.
- An action that adds a file in its own directory: the NEXT run fetches the commit again (tree sum), so later runs
  match GitHub (only the concurrent case is finding 2; same-size changes are #192).

## Ruled out

- r3 Windows stale SHA: host config trigger, but kept as finding 1 because the fallback and its silence are lci's.
- `lib` unsupported in r1a: documented matrix-call limit (Notes), fixture changed.
- ud-refs `pwfcase / lib` failure on GitHub: my fixture had no `.github/actions/udloc` (GitHub: "Can't find
  'action.yml'"), not the case spelling; retested in ud-wfcase (match).
- Missing GitHub markers in r1a: my driver fetched logs without `--allow-escape-sequences` (fixed).
