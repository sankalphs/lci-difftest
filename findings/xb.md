# xb: remote reusable workflows (`remote_actions: true`)

lci version: `lci 0.0.0-dev+5b2d0a9` on Windows and in WSL Ubuntu-26.04.
All fixtures have `.lci.yml` `remote_actions: true`. The called workflows were on the branch `xb-host` and
related refs of sankalphs/lci-difftest (see "Host refs" below; they are now deleted).

## Finding 1: a called job that asks for more `permissions` than the caller job grants runs green (GitHub: startup_failure)

OS: both. Local calls and remote calls behave the same.

Minimal workflow (`fixtures/xb-min-perm`):

```yaml
# .github/workflows/main.yml
name: xb-min-perm
on: push
jobs:
  call:
    permissions:
      contents: read
    uses: ./.github/workflows/xb-perm.yml
  plain:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::plain=ok"
# .github/workflows/xb-perm.yml
name: xb-perm
on: workflow_call
jobs:
  wu:
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - run: echo "DIFF::perm_called=ran"
  ww:
    runs-on: windows-latest
    permissions:
      contents: write
    steps:
      - run: echo "DIFF::perm_called=ran"
```

Steps: `git clone -b fx/xb-min-perm https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.

- Expected (GitHub): the run is `startup_failure` and no job runs. Annotation: `Invalid workflow file: .github/workflows/main.yml#L4 ... Error calling workflow '...xb-perm.yml@<sha>'. The nested job 'wu' is requesting 'contents: write', but is only allowed 'contents: read'.` (the same for `ww`).
  - Local call: https://github.com/sankalphs/lci-difftest/actions/runs/47732007386 (xb-min-perm), https://github.com/sankalphs/lci-difftest/actions/runs/47731461042 (xb-err-perm-local).
  - Remote call (`sankalphs/lci-difftest/.github/workflows/xb-perm.yml@xb-host`): https://github.com/sankalphs/lci-difftest/actions/runs/47731457794 (xb-err-perm).
- Actual (lci, Windows and WSL): exit 0, `ok: true`. `call`, `call / wu` (Linux) or `call / ww` (Windows) and `plain` are `success`. This is a false green.
- Likely cause: `internal/workflow/call.go:162` `checkCall` checks only `with:` and `secrets:`. It does not compare the `permissions` of each called job (or of the called workflow) with the caller job's `permissions`. Permissions are parsed in `internal/workflow/load.go` (`newPermissions`). Nested calls were not tested.
- Design check: no ADR in `docs/DECISIONS.md` names `permissions`.
- Duplicate check: none. Searched `permissions nested job requesting` and `reusable permissions caller` on sankalphs/lci and Sathvikar01/lci. #129 covers other validation gaps (`models: write`), not this check.
- Worth an issue: yes (false green).

## Finding 2: a remote reusable workflow that GitHub refuses at startup is a gap in lci, with `ok: true` and the warning "GitHub runs it"

OS: both.

The cases: the file is not at the ref, the called file has a YAML error, the ref does not exist, the ref is a short SHA, the ref is `refs/heads/<b>` or `refs/tags/<t>`.

Minimal workflow (`fixtures/xb-err-noref`; it needs no host ref; the other fixtures change only the `uses:` line):

```yaml
# .lci.yml: remote_actions: true
name: xb-err-noref
on: push
jobs:
  call:
    uses: sankalphs/lci-difftest/.github/workflows/xb-flat.yml@xb-nosuchref
    with:
      os: ubuntu-latest
      tag: call
  plain:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::plain=ok"
```

Steps: `git clone -b fx/xb-err-noref https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
`xb-err-short` and `xb-min-refheads` also reproduce with no host ref. `xb-err-missing` and `xb-err-yaml` need the
branch `xb-host` again (see "Host refs"). Without it, they show the "no tag or branch" sub-case.

| fixture | `uses:` | GitHub (run fails, 0 jobs, "Invalid workflow file") | lci plan note |
|---|---|---|---|
| xb-err-missing | `xb-nofile.yml@xb-host` | `failed to fetch workflow: workflow was not found.` [47731410914](https://github.com/sankalphs/lci-difftest/actions/runs/47731410914) | `.github/workflows/xb-nofile.yml is not in sankalphs/lci-difftest at 3688cf2...` |
| xb-err-yaml | `xb-bad.yml@xb-host` (YAML error) | failure, 0 jobs [47731415753](https://github.com/sankalphs/lci-difftest/actions/runs/47731415753) (the run page does not load its annotation) | `...xb-bad.yml@xb-host:5: did not find expected key` |
| xb-err-noref | `xb-flat.yml@xb-nosuchref` | `reference to workflow should be either a valid branch, tag, or commit` [47731405954](https://github.com/sankalphs/lci-difftest/actions/runs/47731405954) | `sankalphs/lci-difftest@xb-nosuchref: no tag or branch of that name` |
| xb-err-short | `xb-flat.yml@3688cf2` (short SHA) | same message [47731400678](https://github.com/sankalphs/lci-difftest/actions/runs/47731400678) | `...@3688cf2: no tag or branch of that name` |
| xb-min-refheads | `xb-flat.yml@refs/heads/xb-same` | same message [47731996172](https://github.com/sankalphs/lci-difftest/actions/runs/47731996172) | `...@refs/heads/xb-same: no tag or branch of that name` |
| xb-refs-full | `@refs/heads/xb-same` + `@refs/tags/xb-same` | same message for `refs/tags/` [47731390897](https://github.com/sankalphs/lci-difftest/actions/runs/47731390897) | both jobs: `no tag or branch of that name` |

- Expected (GitHub): the whole run fails before any job starts. The `plain` job does not run.
- Actual (lci, Windows and WSL): exit 0, `ok: true`, `plain` is `success`. The call job is `unsupported:remote-workflow-unavailable`, and the gap is in `gaps`. `parity` is `incomplete`. Warning: `main.yml/call did not run (unsupported:remote-workflow-unavailable); GitHub runs it, so this run does not test it. Test it with hosted CI: gh workflow run main.yml`. That warning is wrong: GitHub refuses the workflow.
- Compare: for a local call of a missing file, or of a remote file without `on.workflow_call` (`xb-err-notcall`, GitHub [47731420757](https://github.com/sankalphs/lci-difftest/actions/runs/47731420757)), lci already fails with `config.workflow_invalid`, as GitHub does. ADR 0116 makes a missing ref of a shim action an invalid step, not a gap.
- Guard (tested in WSL, a scratch clone of `fx/xb-err-noref`): without `accept_skips`, `lci status --json --local` gives `guard.incomplete`, so it is not a false green by default. After a commit of `accept_skips: [job:main.yml/call]`, the run gives `parity.status: accepted` and `guard: null`, so `lci post`/`push` would post green for a workflow that GitHub cannot start. A user can accept the gap because the warning says that GitHub runs the job.
- Likely cause: `internal/cli/remote.go:80-91` (`remoteWorkflows`) returns the same plain error for a failed fetch, a ref the server does not have, a file that is not in the fetched commit and a YAML parse error. `internal/workflow/call.go:266-276` (`calledWorkflow`) wraps every loader error as `unavailableError`, which becomes a gap. Only a network or server failure should be a gap. A missing ref, a missing file or a parse error at a fetched commit should be `config.workflow_invalid`, as for local calls (`call.go:281`). lci also accepts no `refs/heads/` and `refs/tags/` forms; GitHub refuses them too, so only the error class differs.
- Duplicate check: none. Searched `remote reusable workflow not found` and `remote-workflow-unavailable`. #150 covers an unresolvable action ref under `if: false`, a different path. #149 covers `@refs/heads/` for actions (GitHub accepts those for actions; for reusable workflows GitHub refuses them, see above).
- Worth an issue: yes (medium). The error class is wrong, the warning is false and an accepted gap gives green.

## Finding 3 (low): `toJSON(github.<unknown key>)` and `toJSON(job.<unknown key>)` are `""`; GitHub gives `null`

OS: both. This includes `github.job_workflow_sha`, which GitHub documents. In a called job and in a plain job, GitHub gives it `null`, not a SHA.

Minimal workflow (`fixtures/xb-min-tojson-missing`):

```yaml
name: xb-min-tojson-missing
on: push
jobs:
  t:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo 'DIFF::gh_nosuch=${{ toJSON(github.nosuch) }}'
          echo 'DIFF::gh_jwsha=${{ toJSON(github.job_workflow_sha) }}'
          echo 'DIFF::job_nosuch=${{ toJSON(job.nosuch) }}'
          echo 'DIFF::runner_nosuch=${{ toJSON(runner.nosuch) }}'
          echo 'DIFF::strategy_nosuch=${{ toJSON(strategy.nosuch) }}'
          echo 'DIFF::event_nosuch=${{ toJSON(github.event.nosuch) }}'
```

(The fixture also prints `github.nosuch == null`, `format('{0}', github.nosuch)` and `toJSON(github.nosuch.deeper)`; they match.)

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47732003256): all are `null`.
- Actual (lci): `gh_nosuch`, `gh_jwsha` and `job_nosuch` are `""`. `runner.nosuch`, `strategy.nosuch` and `github.event.nosuch` are `null`, as on GitHub. `github.nosuch == null` is true on both sides (loose compare), so only `toJSON` and the type of the value differ.
- Likely cause: `internal/act/exprparser/interpreter.go:270-271` (`getPropertyValue`, `reflect.Struct` branch). It returns `""` for a field that the struct does not have; it should return `nil`. The `github` and `job` contexts are structs; `runner` and `event` are maps.
- Duplicate check: none. Searched `unknown property null`, `toJSON empty string struct` and `github context missing key null`. #94 covers missing `job.workflow_*` keys, not the `""`-vs-`null` value.
- Worth an issue: low.

## Known issues that also hit remote calls (not new)

| issue | evidence (remote call) |
|---|---|
| #182 `with:` evaluated again on the called scope (`github.job`) | xb-ctx `s: j-${{ github.job }}`: GitHub `j-`, lci `j-ctx` ([47731379923](https://github.com/sankalphs/lci-difftest/actions/runs/47731379923)) |
| #184 a string input keeps a non-string type | xb-min-remote-calls `s: ${{ 3 }}`: GitHub `toJSON` `"3"`, lci `3` (both OS) ([47732012752](https://github.com/sankalphs/lci-difftest/actions/runs/47732012752)) |
| #183 a wrong run-time `with:` type runs | xb-min-remote-calls `n: ${{ needs.pre.outputs.seven }}` (`'7'` into number): GitHub fails `evaluate reusable workflow inputs: ... Unexpected value '7'`, lci runs `n=7` green (same run; Linux only, because the `pre` job is ubuntu-latest and Windows skips it by os-policy) |
| #37 called job name under a caller matrix | xb-refs `mx`: GitHub `mx (ubuntu-latest) / one`, lci `mx / one (ubuntu-latest)` |
| #173 mapped secret empty | lci only (Windows), a scratch clone of `fx/xb-min-remote-calls` with `secret_file` `XB_S1=...` and the remote `xb-types.yml@xb-host`: `secrets: {s1: ${{ secrets.XB_S1 }}}` gives `secrets.s1 != ''` = `false`, `s1: literal-xb` gives `true`, and a direct `secrets.XB_S1 != ''` gives `true`. GitHub behavior for this form: #173. (The harness run with `secrets.GITHUB_TOKEN` gave GitHub `true`, lci `false`.) |
| matrix caller with a nested call (`matrixCallable`, ZU) | xb-gap-matrix: `unsupported:reusable-workflow` gap, `ok` true, parity incomplete (listed gap) |

## Checked and matching (no finding)

- Ref forms: branch, lightweight tag, annotated tag (peeled), full SHA. A tag and a branch of the same name (`xb-same`): GitHub and lci both take the tag (v1). A branch moved between two runs (xb-refs → xb-refs-moved, `xb-host` c1 → c3): both sides follow it (v1 → v2). Each ref form ran on one lci host only (ubuntu legs in WSL, windows legs on Windows; the other host skips it by os-policy).
- Inside a remote called workflow: `uses: ./.github/actions/x` takes the caller's workspace copy (`ax=caller`, path inside the workspace). An action only in the called repository (`./.github/actions/hostonly`) fails on both sides. `actions/checkout` with no inputs checks out the caller repository at `github.sha` (`who=caller`, `head_is_sha=yes`).
- `github.repository`, `github.workflow_ref`, `GITHUB_WORKFLOW_REF`, `github.workflow`, `GITHUB_WORKFLOW`, `github.job` (the called job id), `github.sha`, `github.workflow_sha`, `GITHUB_WORKFLOW_SHA` and `github.event_name` all name the caller and match.
- Nested calls: remote → remote (`@xb-host`) and remote → `./.github/workflows/xb-leaf.yml`. On GitHub, the `./` path resolves in the called repository at the called commit, not in the caller (`leaf_from=host-v1`, though the caller has its own `xb-leaf.yml`). lci matches (ADR 0093).
- `strategy` in the called job (`strategy.job-total` 2). Number, boolean and string inputs and defaults. Literal mapped secret. `secrets: inherit` gave `false` on both sides, but no secret existed on either side, so it tests nothing. Workflow outputs through `needs.<call>.outputs`. `permissions:` on the caller job (no escalation).
- A remote file without `on: workflow_call`: `config.workflow_invalid` on lci; GitHub fails with `workflow is not reusable as it is missing a on.workflow_call trigger`.
- Not repeated: depth limit (#136), caller and called concurrency (#196), moved-tag leg cache (ZU).

## Fixtures run

| fixture | GitHub run | windows | linux |
|---|---|---|---|
| xb-ctx | [47731379923](https://github.com/sankalphs/lci-difftest/actions/runs/47731379923) success | #182 marker; `jwsha_json` (F3) | same |
| xb-refs | [47731385361](https://github.com/sankalphs/lci-difftest/actions/runs/47731385361) success | MATCH except #37 names | same (report job skipped by os-policy) |
| xb-refs-moved | [47731991314](https://github.com/sankalphs/lci-difftest/actions/runs/47731991314) success | MATCH except #37 | same |
| xb-refs-full | [47731390897](https://github.com/sankalphs/lci-difftest/actions/runs/47731390897) failure | F2 | F2 |
| xb-gap-matrix | [47731395881](https://github.com/sankalphs/lci-difftest/actions/runs/47731395881) success | listed gap | listed gap |
| xb-err-short | [47731400678](https://github.com/sankalphs/lci-difftest/actions/runs/47731400678) failure | F2 | F2 |
| xb-err-noref | [47731405954](https://github.com/sankalphs/lci-difftest/actions/runs/47731405954) failure | F2 | F2 |
| xb-err-missing | [47731410914](https://github.com/sankalphs/lci-difftest/actions/runs/47731410914) failure | F2 | F2 |
| xb-err-yaml | [47731415753](https://github.com/sankalphs/lci-difftest/actions/runs/47731415753) failure | F2 | F2 |
| xb-err-notcall | [47731420757](https://github.com/sankalphs/lci-difftest/actions/runs/47731420757) failure | MATCH (`config.workflow_invalid`) | MATCH |
| xb-err-perm | [47731457794](https://github.com/sankalphs/lci-difftest/actions/runs/47731457794) startup_failure | F1 | F1 |
| xb-err-perm-local | [47731461042](https://github.com/sankalphs/lci-difftest/actions/runs/47731461042) startup_failure | F1 | F1 |
| xb-min-refheads | [47731996172](https://github.com/sankalphs/lci-difftest/actions/runs/47731996172) failure | F2 | F2 |
| xb-min-tojson-missing | [47732003256](https://github.com/sankalphs/lci-difftest/actions/runs/47732003256) success | F3 | F3 |
| xb-min-perm | [47732007386](https://github.com/sankalphs/lci-difftest/actions/runs/47732007386) startup_failure | F1 | F1 |
| xb-min-remote-calls | [47732012752](https://github.com/sankalphs/lci-difftest/actions/runs/47732012752) failure | #184, #173 | #183, #184, #173 |

16 fixtures. 3 findings, 4 known issues confirmed on remote calls.

## Host refs

Made in sankalphs/lci-difftest on 2026-12-07 (01:47Z; `xb-host` moved at ~02:00Z). The host tree (c3 content) is in
`findings/xb_host/`; the fixture generators are `findings/xb_gen.py` and `findings/xb_gen2.py`.

| ref | commit |
|---|---|
| branch `xb-host` | c1 `3688cf2a3bfaa8b8fc8354855a8f17c66fbf1a50`, then c3 `9fefdefde30c4c298e17591aca0c20576516ff4d` |
| branch `xb-same` | c2 `725a341b3f1dc43b680169482be676d236adc32f` |
| tag `xb-same`, tag `xb-t1` | c1 |
| annotated tag `xb-at2` | c2 |

Content: an orphan tree with `on: workflow_call` files only (`xb-ctx.yml`, `xb-leaf.yml`, `xb-flat.yml`, `xb-perm.yml`,
`xb-types.yml` from c3), `xb-noncall.yml` (`on: workflow_dispatch`), `xb-bad.yml` (YAML error), `.github/actions/x`,
`.github/actions/hostonly` and `who.txt` (`host`). c1 has `v1` markers; c2 and c3 have `v2`. `xb-bad.yml` made GitHub
start 0-second "invalid workflow file" runs on the host branches (no jobs).
All five refs were deleted after the runs (`git push :refs/heads/xb-host :refs/heads/xb-same :refs/tags/xb-t1
:refs/tags/xb-at2 :refs/tags/xb-same`). `git ls-remote` then shows only the 16 `fx/xb-*` branches. To recreate them, push
`findings/xb_host/` as an orphan commit with `v1` markers (c1), a second with `v2` (c2) and a third that adds
`xb-types.yml` (c3). Then set the refs as in the table above. Fixtures that name the SHA `3688cf2...` (`xb-refs`,
`xb-refs-moved`) must be generated again with the new c1 SHA.
