# zs findings: jobs lci cannot run on this host (macOS, arm, self-hosted, groups) and the truth of the verdict

lci version: Windows `lci 0.0.0-dev+5b2d0a9 (5b2d0a9df5d2..., windows/amd64)`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2 (linux/amd64)`.

Method: the harness always runs `lci run --json --os-policy strict --no-cache` (`harness/local.py:45`). A second
`--os-policy` is refused (`usage.flag_value`), so I ran the default `host` policy by hand. I ran every fixture in a scratch
`git init` repo with no remote (Windows: session scratchpad; WSL: `~/zs-scratch/<fixture>`). Then I ran `lci run --json`
and `lci status --json --local` there. `guard: null` in `status` means a plain `lci post` passes. `lci push` runs
`guard.Local` with the same facts before `git push` (`internal/cli/cmd_push.go:171-178`). So `guard: null` means
`lci push --json` would push and post a green `lci`. I did not post or push a status. `lci push` in the scratch repo stops
early with `gh.no_repo`, because the repo has no `origin`.

## Summary of the truth check

| case | GitHub | lci `host` (default) | lci `strict` (flag or `.lci.yml`) |
|---|---|---|---|
| `macos-latest`/`macos-15` job | runs (planted BSD-sed failure: red) | substituted, gap `runs-on:macos-latest` | skipped `skip:os-mismatch`, **no gap**, green (**F1**) |
| `macos-13` | **queues forever** (retired image; cancelled) | substituted, gap `runs-on:macos-13` | skipped, no gap (F1) |
| `ubuntu-24.04-arm`, `windows-11-arm` | runs (planted arch check: red) | substituted, gap, note `arm64 runner on an amd64 host` | skipped, no gap (F1) |
| `[self-hosted, gpu]` | queues | substituted, gap `runs-on:self-hosted,gpu` | skipped, no gap (F1) |
| `[self-hosted, linux]` | queues | Windows: substituted + gap; **WSL: runs as a match, no gap** | Windows skipped, no gap; WSL runs, no gap (both run; note N2) |
| `windows-latest` job on WSL; `ubuntu-latest` job on Windows | runs | substituted, gap `runs-on:windows-latest` / `runs-on:ubuntu-latest` (both run) | skipped, no gap (F1) |
| `runs-on: {group: nosuchgroup}` | **fails**: `Required runner group 'nosuchgroup' not found` | runs as a match, **no gap** (**F2**) | same (F2) |
| `runs-on: my-custom-label` (no `self-hosted`) | queues | runs as a match, **no gap** (F2) | same (F2) |
| `ubuntu-latest-16-cores` (larger runner) | queues (the account has no larger runner) | Windows: substituted + gap; WSL: runs, no gap | Windows skipped; WSL runs (note N2) |
| matrix leg `macos-latest`/`ubuntu-24.04-arm` next to a host leg | runs (planted: red) | `skip:os-covered`, **no gap** (**F3**) | `skip:os-mismatch`, no gap (F1) |
| `needs` on a mismatched job | runs | runs (root is substituted) | `skip:needs-skipped`, no gap (F1) |
| `if: always()` aggregator, `contains(needs.*.result,'failure')` | **fails** | (root substituted: honest gap) | **passes**: sees `skipped` (F1) |
| `if: always()` aggregator, every need `== 'success'` | passes | passes | **fails**: sees `skipped` (F1, false red) |
| `if: failure()` after a failing macOS job | runs | `skip:if-false` (substituted root passed; gap listed) | `skip:if-false` (F1) |
| outputs of a macOS job in an `if: always()` job | `mac-out` | value of the substituted run | empty (F1) |
| `continue-on-error: true` macOS job that fails | job `failure`, `needs.x.result` = `success` | substituted, gap | skipped; dependents `skip:needs-skipped` (F1) |
| reusable call, called job `macos-latest` | called job red; `needs.call.result` = `failure`, outputs set | substituted, gap `runs-on:macos-latest` under `call.yml/callmac/inner` | inner `skip:os-mismatch`; the call job is `skip:needs-skipped` (note N3); `needs.callmac.result` = `skipped`, outputs empty |
| `include`/`exclude` leave only a macOS leg | red | substituted, gap | skipped, no gap (F1) |
| `runs-on` from an expression / from a needs output (ADR 0105) | red | substituted, gap (run-time label check works) | skipped (`skip:os-mismatch` at run time on WSL), no gap (F1) |
| `runs-on` matrix with 4 OS/arch legs | macOS and arm legs red | only the host leg runs; others `skip:os-covered`, no gap (F3) | no gap (F1) |

The `host` column holds for both hosts: I ran `zs-labels`, `zs-needs` and `zs-call` by hand on Windows and in WSL, and the gap
ids match. One difference: on WSL, the substituted `windows-11-arm` job `warm` (pwsh) fails, because
`$env:PROCESSOR_ARCHITECTURE` is empty on Linux. That is an honest substitution result, and the gap is listed.
`--os-policy all`: every leg runs, and each non-host leg has a `runs-on` gap (for example `zs-min-covered`:
`runs-on:ubuntu-latest` and `runs-on:macos-latest` on Windows). The exception is F2: `{group: ...}` and bare labels have no gap.

Correct and not findings:
- Under `host`, every substituted leg has a `runs-on:<labels>` gap with the right job key. For a called job, the key is
  `call.yml/callmac/inner`. For a run-time `runs-on` from a needs output (`dynmac`), the key is the job. #179 (gap id has no
  job/OS) also applies here: `runs-on:macos-latest` accepted once covers every macOS job.
- `if: needs.macok.result == 'skipped'` (no status function) is skipped on both sides.

## F1. `--os-policy strict` (or `os_policy: strict` in `.lci.yml`): a job or leg skipped as `skip:os-mismatch` is not a gap, and `lci push` posts green for a commit whose macOS/arm job GitHub fails

- OS: both.
- Minimal workflow (`fixtures/zs-min-strict-nogap`; `.lci.yml` is `os_policy: strict`; `.gitignore` has `f.txt`):

```yaml
name: w
on: push
jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::test=ok"
  mac:
    # planted: GNU sed syntax fails with BSD sed on a real macOS runner
    runs-on: macos-latest
    steps:
      - run: |
          echo a > f.txt
          sed -i 's/a/b/' f.txt
```

- Steps: `python harness/difftest.py all zs-min-strict-nogap`. Guard probe: copy the fixture into an empty dir, `git init`,
  commit, run `lci run --json`, then `lci status --json --local`. The probe does not need `--os-policy`, because `.lci.yml`
  sets it.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47726180621): `mac` fails
  (`sed: 1: "f.txt": ...`, exit 1). The run is red.
- Actual (lci, Windows and WSL): `mac` is `skipped` `skip:os-mismatch`, `ok: true`, exit 0, `gaps: []`,
  `parity: {status: complete, gaps: 0, unaccepted: 0}`. `lci status --json --local` gives `guard: null` and the description
  `passed locally on windows: 1 job` (WSL: `passed locally on linux: 1 job`), with no word about the skipped job. So
  `lci push --json` would post a green `lci` status.
- `--strict` does not catch it either. `lci post` runs the guard before it reads the remote (`internal/cli/github.go:341-344`).
  So in a scratch repo with no remote, `lci post --strict --json` gives `guard.strict` for a refusal and `gh.no_repo` for a
  pass. After the strict-policy run of `zs-min-strict-nogap` (and of `zs-queue`), it gives **`gh.no_repo`** on both hosts:
  the guard passed. Control: after `--os-policy all` on `zs-min-covered`/`zs-min-group` (substituted legs), it gives
  `guard.strict`. `strictItems` (`internal/guard/guard.go:183`) counts only skipped actions, unsupported jobs, substituted
  legs, version mismatches and reuse. ADR 0006 says "`--strict` ... makes any skip, OS substitution or setup-* version
  mismatch a refusal". The flag form `lci push --json --os-policy strict` is accepted (`lci help --json` lists
  `os-policy` for `push`). So a command-line flag that is not committed turns a `guard.incomplete` refusal (under `host`)
  into green. Example: `zs-queue` under `host` gives `guard.incomplete`; under `strict` it gives `guard: null`.
- The jobs after the skipped job make it worse. They differ from GitHub, and they also get no gap. Evidence is in `zs-needs`
  (https://github.com/sankalphs/lci-difftest/actions/runs/47722772181) and `zs-call`
  (https://github.com/sankalphs/lci-difftest/actions/runs/47722776530). Both hosts give the same results:
  - `agg_nofail` (`if: always()`, exit 1 when `contains(needs.*.result, 'failure')`): GitHub **failure**
    (`success,failure,success`), lci **success** (`success,skipped,skipped`). This is a false green from the alls-green
    pattern.
  - `agg_allok` (every need must be `success`): GitHub success (`success,success`; a `continue-on-error` job that failed
    still gives `needs.x.result == 'success'`), lci **failure** (`skipped,skipped`). This is a false red.
  - `on_failure` (`needs: macbad`, `if: failure()`): GitHub ran it; lci `skip:if-false`.
  - `plain_after`, `on_skipped`, `after_mac15` (`zs-labels`), `dynmac`: lci `skip:needs-skipped`, with no gap. This is the
    same hole as #178, but for an os-mismatch root.
  - `always_out`: GitHub `[mac-out]`; lci `[]`. `after_call`: GitHub `failure/called-out`; lci `skipped/`.
  - `zs-call` under strict on Windows: `ok: true`, `gaps: []`, while GitHub fails 5 jobs (`callmac / inner`, `onlymac`,
    `exprmac`, `dynmac`, the `mixed` macOS and arm legs).
- Is this design? No. ADR 0008 defines `strict` ("run only legs whose OS matches... A job with no matching leg is skipped") but
  says nothing about the green status. ADR 0006 line 18 names "OS-mismatch legs" as one of the skips that did not block
  `success`, and that rule is marked "Superseded by 0090: a skip blocks `success` unless `.lci.yml` `accept_skips` lists it".
  ADR 0090 says "A green `lci` means: every selected job ran on this machine, or the
  repository named each gap in `accept_skips`". The gap table has a row for substituted legs but none for os-mismatch skips.
  `docs/agents.md` "What green means" says "every job selected for the event passed". Upstream Sathvikar01/lci#64 (closed)
  asked: "In strict mode, report architecture mismatches and unresolved labels as coverage gaps with stable reason codes".
  The fix made them `skip:os-mismatch`, but it added no gap.
- Likely cause: `internal/runner/gaps.go:29-35` adds a `runs-on` gap only for `l.substituted` legs with success/failure. Legs
  and jobs with `ReasonOSMismatch` (set in `internal/planner/os.go:194-202`) are ignored. `internal/guard/guard.go:183`
  (`strictItems`) has no os-mismatch count, and the status description (`passed locally on windows: 1 job`) does not count
  skipped jobs. A fix could add a `runs-on:<labels>` gap (reason `skip:os-mismatch`) for each mismatched leg, and for each
  job that is skipped only because of one (`skip:needs-skipped` with an os-mismatch ancestor, compare #178).
- Duplicate check: none on sankalphs/lci ("os-mismatch", "os-policy strict", "skipped job gap": only #178, whose root is an
  unsupported job). Sathvikar01/lci: #64 (closed, asked for this gap), #426 (closed, the fail-closed P0; its acceptance
  tests do not cover strict os-mismatch). Related: #178, #179.

## F2. `runs-on: {group: <name>}` and a bare custom label (`runs-on: my-custom-label`) run on the host as a full match: no substitution, no note, no gap. GitHub fails the group job and queues the label job

- OS: both, under every `--os-policy`.
- Minimal workflow (`fixtures/zs-min-group`):

```yaml
name: w
on: push
jobs:
  test:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::test=ok"
  grp:
    runs-on:
      group: nosuchgroup
    steps:
      - run: echo "DIFF::grp=ran"
```

- Steps: `python harness/difftest.py all zs-min-group`. Guard probe in a scratch repo: `lci run --json` (default `host`),
  then `lci status --json --local`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47726187258): `grp` fails at once with the
  annotation `Required runner group 'nosuchgroup' not found`. The run is red. The bare label `my-custom-label` (job `unk` of
  `fixtures/zs-queue`, run https://github.com/sankalphs/lci-difftest/actions/runs/47722698768) waits for a runner forever. I
  cancelled the run after about 1 minute. `grp` failed in that run too.
- Actual (lci, Windows and WSL, under `host`, `strict` and `all`): `grp` = `success` (`DIFF::grp=ran`), plan leg reason `""`
  (a match), no `note`, no gap. Under `host`/`strict`: `gaps: []`, `parity: complete`, `guard: null`
  (`passed locally on windows: 2 jobs`; WSL `... on linux: 2 jobs`). So `lci push` would post green. Under `all`, the only
  gap is the substituted `test` leg (`runs-on:ubuntu-latest` on Windows, `runs-on:windows-latest` on WSL); `grp` still has
  none. `unk` behaves the same.
- Split: the group part is the clear bug, because no ADR mentions `group`. The bare custom label is documented: ADR 0025
  line 21 says "A label with no OS (`self-hosted`, custom) counts as the host OS". That part is a design question (GitHub
  never runs such a job on a standard hosted runner), and it differs from the self-hosted rule of ADR 0008.
- Compare: `[self-hosted, gpu]` gets `run:os-substituted`, the note `unknown self-hosted label gpu (lci has no local labels)`
  and a gap. ADR 0008 says "self-hosted and other labels: no OS opinion (treated as host)" and "A `self-hosted` runs-on with
  a label that is not ... a hosted name (a custom label) never matches". A group-only or custom-label `runs-on` names a
  runner that lci is not. A group can only be a self-hosted or larger-runner pool. On GitHub such a job never runs on a
  standard hosted runner, but lci reports full coverage.
- Likely cause: `internal/workflow/load.go:555` reads `j.RunsOnGroup`, but nothing reads it after that (no use outside
  `load.go`/`types.go:166`). `internal/planner/plan.go:836` builds the leg from the labels only, and
  `internal/planner/os.go:117` (`UnknownLabels`) returns custom labels only when `self-hosted` is in the list. So an empty
  label list (group only) or a custom label without `self-hosted` passes `matches()` (`os.go:185-189`). A fix could treat a
  non-empty group and a non-hosted label like an unknown self-hosted label: substituted (`host`/`all`) or skipped (`strict`),
  with a note and a gap.
- Duplicate check: sankalphs/lci: #163 covers only the empty group (`{group: ''}`). Searches "runner group", "custom label"
  and "unknown label" found nothing else. Sathvikar01/lci: #184 (closed: the group name was read as an arch label; the fix
  split the group out, and now it is ignored); #680 (closed: OS-prefixed custom labels, self-hosted only); #64 (closed).

## F3 (design question, low). Under the default `host` policy, a matrix leg on macOS, arm or a custom label that sits beside a host-OS leg is `skip:os-covered` with no gap, so green hides a leg that GitHub fails

- OS: both.
- Minimal workflow (`fixtures/zs-min-covered`; `.gitignore` has `f.txt`):

```yaml
name: w
on: push
jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest, macos-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      # planted: GNU sed syntax fails with BSD sed on the macOS leg only
      - run: |
          echo a > f.txt
          sed -i 's/a/b/' f.txt
          echo "DIFF::test=$(cat f.txt)"
```

- Steps: `python harness/difftest.py all zs-min-covered` (GitHub; the harness side is strict). Host policy by hand: copy the
  fixture into an empty dir, `git init`, commit, `lci run --json`, `lci status --json --local` (Windows and WSL).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47726192751): `test (macos-latest)` fails
  (`sed: 1: "f.txt"`). The ubuntu and windows legs pass. The run is red. The same happens with `ubuntu-24.04-arm`
  (`zs-call` `mixed`, run 47722776530: macOS and arm legs exit 4).
- Actual (scratch repo, default `host`): Windows: the windows leg runs; ubuntu and macOS are `skip:os-covered`. WSL: the
  ubuntu leg runs; windows and macOS are `skip:os-covered`. Both hosts: `gaps: []`, `parity: complete`, `guard: null`, so
  `lci push` would post green. Note that a matrix `[ubuntu-latest, macos-latest]` on Windows gets only `runs-on:ubuntu-latest`
  (the substituted leg). If a repository accepts that id (lci's own `.lci.yml` does), the macOS leg is accepted without
  being named.
- Is this design? ADR 0008 says so plainly: "In each group, run the legs whose OS is the host OS... Other legs are
  `skip:os-covered`". The doc says "It does not mean passed on ubuntu-latest". But ADR 0090 says gaps list "each thing it did
  not test as GitHub does", and a covered macOS or arm leg is such a thing. The orchestrator should decide if a macOS/arm or
  custom-label covered leg (as opposed to the usual ubuntu-vs-windows pair) should give a gap such as
  `runs-on:macos-latest` with reason `skip:os-covered`.
- Likely cause: `internal/runner/gaps.go:33` (substituted legs only); `internal/planner/os.go:237-238`.
- Duplicate check: none on sankalphs/lci ("os-covered", "covered leg", "macos gap"). Sathvikar01/lci: #4 (warns about
  Linux-only failures hidden by Windows substitution, not covered legs), #181 (os-covered with object matrices, other topic).

## Notes (not findings)

- N1. `macos-13` is retired on GitHub: the job waits for a runner forever (`zs-labels`, run 47722766184; I cancelled it, and
  it made the harness `gh` step time out). lci still maps it to an amd64 hosted macOS (`os.go:100`): substituted with a
  gap, or skipped under strict. It is not a false green under `host`. Low: lci cannot know about image retirement.
- N2. On a Linux host, `[self-hosted, linux]` and `ubuntu-latest-16-cores` (a larger-runner label without `self-hosted`) run
  as a full match with no gap. On GitHub (this account) both queue. ADR 0008 treats a self-hosted job with only known labels
  as runnable on the host, and `ubuntu-*` as linux, so this looks deliberate. On Windows both are substituted with a gap.
- N3. Under strict, a reusable-workflow call job whose only called job is `skip:os-mismatch` gets the reason
  `skip:needs-skipped` (`zs-call` `callmac`), though the call has no `needs`. The reason is misleading. Cause:
  `callBlocked` (`internal/planner/plan.go:665`).
- N4. Under `host`, a substituted macOS job really runs on the host, so a planted macOS-only failure passes (`macbad`, BSD
  sed). Downstream `if: failure()` and aggregators then differ from GitHub, but the root gap `runs-on:macos-latest` is listed.
  This is ADR 0008 by design (runner.os is honest), and #179 covers the gap id with no job/OS.

## Fixtures run

| fixture | windows | linux | notes |
|---|---|---|---|
| zs-labels | diffs (all non-windows jobs `skip:os-mismatch`, `after_mac15` skipped) | diffs (same, non-linux) | GitHub run 47722766184 cancelled: `macos-13` queues (N1) |
| zs-needs | diffs: `agg_nofail` success vs failure, `agg_allok` failure vs success, `on_failure`, `plain_after`, `always_out` | same | F1 |
| zs-call | diffs: call/onlymac/exprmac/dynmac/mixed skipped, `after_call` `skipped/` | same | F1, N3 |
| zs-queue | by hand only (publish + cancel), run 47722698768 | by hand | F2, N2; queued jobs cancelled within a minute |
| zs-min-strict-nogap | `mac` skipped, no gap (GitHub red) | same | F1 |
| zs-min-group | `grp` success, no gap (GitHub fails) | same | F2 |
| zs-min-covered | strict: legs skipped; host by hand: covered, no gap (GitHub macOS leg red) | same | F3 |
