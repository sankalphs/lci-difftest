# QR findings: false greens in lci's parity and gap report

lci 0.0.0-dev+138b83f2 (Windows and WSL Ubuntu-26.04). Main source checked: e363bbc7 (no commit after 138b83f2
touches `internal/runner/secrets.go`, `internal/cli/cmd_run.go` `oidcWarnings`, or `internal/workflow/load.go`
`idTokenWrite`). 5b2d0a9 was not built. By source reading, its secret scan (`secretRefs`) has the same holes, and its
`internal/` has no credential handling for steps (`git grep -i credential 5b2d0a9 -- internal`: only container
registry credentials and `init`), so nothing here is "(main only)".
Log: `out_qr_1.log` (ok, parity, gaps, missing_secrets, warnings, jobs and `lci status --json --local` guard of every
local run named below).

## 1. Job `permissions:` that refuse a write do not hold: a step's `git push` or `gh` call uses the user's host credentials, passes, and lci reports parity complete

- OS: Windows (seen). Linux not seen: the WSL here has no credential helper and no `gh`, so its legs fail like
  GitHub's. By source reading, the same applies to a Linux host with a helper or a `gh` login.
- lci version: 0.0.0-dev+138b83f2; same code on e363bbc7 (ADR 0139 keeps the user's credential helpers on purpose).
- Minimal fixture: `qr-min-hostcred`

```yaml
name: rel
on: push
jobs:
  push:
    runs-on: windows-latest
    timeout-minutes: 3
    permissions: {contents: read}
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        env: {GIT_TERMINAL_PROMPT: "0", GCM_INTERACTIVE: never}
        timeout-minutes: 1
        # --dry-run: git asks the server for push access and sends nothing
        run: git push --dry-run origin HEAD:refs/heads/fx/qr-probe-nonexist
  api:
    runs-on: windows-latest
    timeout-minutes: 3
    permissions: {}
    steps:
      - shell: bash
        env: {GH_TOKEN: "${{ secrets.GITHUB_TOKEN }}", GH_PROMPT_DISABLED: "1"}
        timeout-minutes: 1
        run: gh api user --jq '.type'
```

- Steps: clone `fx/qr-min-hostcred` (branch not pushed), then `lci run --json --parallel 1 --no-cache`, also with
  `--isolate` (the default workspace of `lci push`); then `lci status --json --local`. No `--secret`, no token.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/49452468250): failure. `push`:
  `remote: Permission to sankalphs/lci-difftest.git denied to github-actions[bot]`, `fatal: ... error: 403`
  (exit 128). `api`: `gh: Resource not accessible by integration (HTTP 403)` (exit 1).
- Actual (lci, Windows host, shared and `--isolate`): exit 0, `ok: true`, `parity: {status: complete, gaps: 0}`,
  `gaps: []`, `warnings: []`, `guard: null`. Both steps pass.
  - `push` (the permission case): git gets the user's token from Git Credential Manager (`credential.helper=manager`
    in the Git for Windows system config). Nothing in the result names this job: no gap, no warning, no
    `missing_secrets` entry. So `lci push` would post a green `lci` status for a commit whose release job GitHub
    refuses.
  - `api` (the `gh` fallback case): GitHub refuses `GET /user` for any `GITHUB_TOKEN`, so this job does not show a
    `permissions:` effect. It shows that `gh` treats the empty `GH_TOKEN` as unset and uses the user's own `gh`
    login. Here lci gives a sign: `missing_secrets` lists `GITHUB_TOKEN` for `rel.yml/api`.
  - Without `--dry-run`, the step would really push (or write through the API) as the user, with rights that the workflow's
    `permissions:` never grant. The same result came from the wide fixture `qr-sec` (jobs `gitpush`, `ghuser`; GitHub
    run https://github.com/sankalphs/lci-difftest/actions/runs/49451394238, both legs 403).
- Likely cause: steps get the host's credential helpers by design (ADR 0139, `RUNNER_TEMP/_github_home/.gitconfig`
  includes the user's global config; Git for Windows' system config is read anyway) and the host `gh` config (real
  HOME, ADR 0087). lci reads the job `permissions:` (`internal/workflow/load.go` `idTokenWrite`) only for `id-token`.
  Fix idea: a gap or warning for a job whose `permissions:` (job or workflow level) lower `contents`/other scopes
  below write while the host has a credential helper or a `gh` login; or give steps `GH_CONFIG_DIR` of the leg and a
  `credential.helper=` reset when no `GITHUB_TOKEN` secret is given.
- Duplicate check: none. Related: #339 (checkout `token: ''`), #802/#801 (isolate extraheader with a given token),
  #205/#757 (permission validation of reusable calls), #319 (id-token). ADR 0034 says "lci does not read
  `gh auth token` by itself", but steps do.
- Severity: medium (false green for a common release pattern, and a step can write with the user's rights).

## 2. (low) `result.missing_secrets` misses non-constant secret reads: `secrets[matrix.k]`, `secrets[format(...)]`, `secrets[inputs.k]` in a called workflow

- OS: both. lci version: 0.0.0-dev+138b83f2; same scan on e363bbc7 and 5b2d0a9.
- Minimal fixture: `qr-min-secread` (repository secret `QR_A` set on GitHub; lci gets no secrets)

```yaml
# .github/workflows/w.yml
name: w
on: push
jobs:
  ctrl:
    runs-on: ubuntu-latest
    steps:
      - env: {T: "${{ secrets.QR_A }}"}
        run: test -z "$T"
  dynm:
    strategy: {matrix: {k: [QR_A]}}
    runs-on: ubuntu-latest
    steps:
      - env: {T: "${{ secrets[matrix.k] }}"}
        run: test -z "$T"
  fmt:
    runs-on: ubuntu-latest
    steps:
      - env: {T: "${{ secrets[format('QR_{0}', 'A')] }}"}
        run: test -z "$T"
  callinh:
    uses: ./.github/workflows/callee-dyn.yml
    with: {k: QR_A}
    secrets: inherit
# .github/workflows/callee-dyn.yml
name: callee-dyn
on:
  workflow_call:
    inputs:
      k: {type: string, required: true}
jobs:
  c:
    runs-on: ubuntu-latest
    steps:
      - env: {T: "${{ secrets[inputs.k] }}"}
        run: test -z "$T"
```

- Steps: WSL clone of `fx/qr-min-secread`, `lci run --json --parallel 1 --no-cache`, `lci status --json --local`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/49452475816): every job fails (exit 1): all
  four forms read the secret.
- Actual (lci, WSL): exit 0, `ok: true`, `parity: complete`, `gaps: []`, `guard: null`;
  `missing_secrets: [{name: QR_A, jobs: [w.yml/ctrl]}]`. The control job is listed; `dynm`, `fmt` and `callinh/c`
  read the same unset secret and are not. Same on Windows (wide fixture `qr-sec`, jobs `dynm`, `fmt`, `callinh_dyn`,
  GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49451394238).
- ADR 0034 promises `missing_secrets` "so an agent sees why a step got an empty value". A missing secret is not a gap
  (ADR 0034: it reads `""` as on GitHub), so `missing_secrets` is the only sign; for these forms there is none.
- Likely cause: `internal/runner/secrets.go` `contextReads` sets `whole` for a non-constant index, but
  `secretRefs` / `contextRefs` (line 32) drop it, and `addMissing` (line 190) lists only constant names. Fix idea: on
  `whole`, list the given-nowhere case as a `*` entry (or each secret name that the repository could have, which lci
  cannot know) or add a warning that the job reads secrets by a computed name.
- Duplicate check: none. Related: Sathvikar01/lci#465 (closed: `missing_secrets` ignored container and services
  fields; a field-coverage fix, not these index forms). The same hole for `vars` is the QN comment on #372.
- Severity: low (diagnosability only: a missing secret is never a gap, so parity and the guard do not change).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| qr-sec (14 jobs, GitHub run 49451394238) | all secret/token probes: GitHub failure (value present), lci success (empty); `ghuser`, `gitpush`: GitHub 403, lci success (host credentials); `pass` MATCH | probes: same as Windows; `ghuser`, `gitpush` fail (no `gh`, no credential helper in WSL): match |
| qr-misc (GitHub run 49451404272) | `envpol` GitHub failure (branch policy), lci success + warning; `oidcall` (write-all) and `oidccall` (caller grant) GitHub success, lci failure (no OIDC); `pass` MATCH | same; `cont`/`svc` lci `unsupported:container`/`unsupported:services` gaps (no Docker) |
| qr-min-hostcred (run 49452468250) | GitHub failure (403 x2); lci ok, parity complete, guard null (shared and `--isolate`) | not run (windows-latest only) |
| qr-min-secread (run 49452475816) | not run (ubuntu-latest only) | GitHub 6 x failure; lci ok, parity complete, guard null, `missing_secrets` names only `ctrl` |
| qr-min-calltok (run 49452483390) | not run | GitHub 2 x failure; lci ok, parity incomplete only through #677 `vars:GITHUB_TOKEN`, `missing_secrets: []` |
| qr-min-envpol (run 49452490953) | GitHub failure (branch policy); lci ok, parity complete, guard null, warning | not run |

## Comment candidates

- **#272** (checked on main 138b83f2): the code is the same on e363bbc7. Reads of `github.token` that
  `result.missing_secrets` still does not name (lci without `--secret GITHUB_TOKEN`; GitHub gives the token, so a step gated on it differs):
  1. `github[format('{0}', 'token')]` (a non-constant index: `readsToken` sees no `token` property);
  2. a `run:` step of a local composite action with `env: {T: "${{ github.token }}"}` (composite steps are not scanned;
     only an action input default that reads `github.token` is, and that one works, also in a nested composite);
  3. a called job that reads `github.token` when its call has no `secrets: inherit` (no `secrets:` key, or a
     `secrets:` mapping): `contextReads` returns before it scans the called job (`internal/runner/secrets.go:88`).
     Today only the wrong #677 gap `vars:GITHUB_TOKEN` marks these jobs.
  Minimal fixtures: `qr-min-secread` (jobs `ghfmt`, `comptok`; GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/49452475816, both jobs fail because the token is set) and
  `qr-min-calltok` (jobs `calltok/c`, `callmap/c`; GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/49452483390). lci (WSL): `ok: true`; for `qr-min-secread`
  `parity: complete`, `gaps: []`, `missing_secrets` without `GITHUB_TOKEN`; for `qr-min-calltok` `missing_secrets: []`
  and only `vars:GITHUB_TOKEN` gaps. `github['token']`, a composite input default `${{ github.token }}` (also two
  composites deep) and `secrets.github_token` are listed correctly.
- **#319** (checked on main 138b83f2): `oidcWarnings` is the same on e363bbc7. A caller job that grants
  `permissions: {id-token: write, contents: read}` to a local reusable-workflow call gives the called job
  `ACTIONS_ID_TOKEN_REQUEST_URL` on GitHub (the called job has no `permissions:` of its own), but lci gives no
  "has permissions id-token: write" warning for it: `oidcWarnings` (`internal/cli/cmd_run.go:1171`) reads `j.IDToken`
  of the jobs of each file, and the call job never runs as itself, while the called job's `IDToken` comes only from the
  callee's own permissions. The called step that needs the token fails locally with no hint (false red). A
  `permissions: write-all` job gets the warning (correct). Fixture `qr-misc` (job `oidccall` + `callee-oidc.yml`):
  GitHub https://github.com/sankalphs/lci-difftest/actions/runs/49451404272 `oidccall (…) / co` success with the URL
  set; lci both hosts `oidccall/co` failure (exit 5, URL unset), `warnings` name only `misc.yml/oidcall`.

## Notes

- Secrets that a job reads and that lci does not get read `""` (ADR 0034) and are only listed in `missing_secrets`;
  they are never a gap, so `parity` stays `complete` and the guard is `null` while GitHub (which has the secret) may
  take another branch. A `vars.X` read that `.lci.yml` does not set is a `vars:` gap (ADR 0090, #372). This asymmetry
  is by design (no issue or ADR asks for a secret gap; searched both repositories). The `missing_secrets` finding for
  non-constant secret reads and the #272 comment are only about `missing_secrets` being incomplete.
- Prior ruling: XU (its Ruled out list) saw `git push --dry-run` pass in lci through the host Git Credential Manager
  (checkout `persist-credentials: false`) and ruled it out as environment/design (ADR 0040: checkout credential inputs
  are ignored). The host-credential finding here has another angle: the job's own `permissions:` (which lci parses)
  cannot hold, and the run reports `parity: complete` with no warning. ADR 0139 keeps the user's credential helpers on
  purpose. The orchestrator may file it as a design question.
- `lci run` default OS policy on Windows skips the ubuntu leg of a 2-OS matrix as `skip:os-covered` with no gap
  (sec-win in the log); the harness uses `--os-policy strict` and gets `runs-on` gaps instead.
- Dummy secret `QR_A` (value `qrdummyvalue1`) and environment `qr-env` (custom deployment branch policy `main`) were
  created on sankalphs/lci-difftest for these tests and deleted on 2026-12-15 (verified: 0 `QR_*` secrets, 0 `QR_*`
  variables, 0 qr environments).
- The push probe used `git push --dry-run` only; `refs/heads/fx/qr-probe-nonexist` does not exist on the remote
  (checked with `git ls-remote`). The `gh` probe was a GET of `/user`.
- To rerun `qr-sec`, `qr-min-secread`, `qr-min-calltok` on GitHub: set repository secret `QR_A` (any value); for
  `qr-misc` and `qr-min-envpol`: create environment `qr-env` with a custom branch policy that allows only `main`. Delete
  them afterwards.

## Checked and matching

- `missing_secrets` names the job for `secrets.QR_A` in a step `env:` (`ctrl`), `github['token']` (`ghidx`), a composite
  input default `${{ github.token }}` two composites deep (`nestdef`), a called workflow's workflow-level
  `env: {T: ${{ secrets.QR_A }}}` under `secrets: inherit` (`callinh_wenv/cw`), and `secrets.GITHUB_TOKEN` (`api`).
- `container:` and `services:` jobs on the WSL host without Docker: `unsupported:container` /
  `unsupported:services` job gaps, parity incomplete (correct, ADR 0002/0081). On Windows the same gaps.
- `permissions: write-all` gets the OIDC warning (#319 fix).
- `envpol` and `qr-min-envpol`: lci adds the documented warning "uses environment qr-env: protection rules ... are not
  applied locally".

## Ruled out

- `environment: qr-env` with a deployment branch policy that excludes the branch: GitHub fails the job before it starts
  ("Branch "fx/qr-misc" is not allowed to deploy to qr-env due to environment protection rules", runs 49451404272 and
  49452490953); lci runs it: `ok: true`, `parity: complete`, `gaps: []`, `guard: null`, one warning. Documented
  (ARCHITECTURE.md "Known limits": protection rules not applied, a warning per job, Sathvikar01/lci#72); warnings do not
  block the guard by design.
- `permissions: id-token: write` job: OIDC request URL unset in lci (false red, warned): #319 design.
- Secrets in `strategy`, `runs-on`, `concurrency`, job `timeout-minutes`/`continue-on-error`, `defaults.run`: GitHub
  refuses the file; covered by WO (context-availability load cases matched).
- `runs-on` labels that GitHub cannot serve: #373 (closed), #190, #725 (open). Not rerun.
- `github.token` read gives the gap `vars:GITHUB_TOKEN`: #677 (open, main only).
