#!/usr/bin/env python3
"""Writes findings/issues-pc.json and the finding sections of findings/pc.md from one list."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'


def repro(fx, extra=''):
    return (f'- Repro: `python3 harness/linux_host.py all {fx}` in a clone of sankalphs/lci-difftest, or '
            f'`git clone -b fx/{fx} https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache{extra}`.\n'
            '- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.\n')


I = []


def add(key, fx, title, body, extra=''):
    I.append({'key': key, 'fx': fx, 'title': title, 'body': body.strip('\n') + '\n' + repro(fx, extra), 'label': 'bug'})


add('pc1', 'pc-min-badaction', "Repository action whose action.yml GitHub cannot load (YAML error, unknown key, bad expression, no steps): lci skips it as a gap and the job passes; GitHub fails \"Set up job\"", f'''
With `remote_actions: true`, a repository action whose `action.yml` does not load is `unsupported:remote-action-missing`. The other steps run and the job is green. GitHub loads every action in "Set up job" and fails the job there: no step runs, also with `if: false` and with `continue-on-error: true` on the step. With `if: false` lci does not even list a gap.

`badyml/action.yml` on branch `fx/pc-lib3` is `runs: {{using: composite, steps: [` (cut off); `nomain/action.yml` is `runs: {{using: node24}}` without `main`.

```yaml
# .lci.yml: remote_actions: true
on: push
jobs:
  bad:
    runs-on: ubuntu-latest
    steps:
      - run: echo before
      - uses: sankalphs/lci-difftest/badyml@fx/pc-lib3
  badiff:
    runs-on: ubuntu-latest
    steps:
      - run: echo before
      - if: false
        uses: sankalphs/lci-difftest/badyml@fx/pc-lib3
  nomaincoe:
    runs-on: ubuntu-latest
    steps:
      - run: echo before
      - uses: sankalphs/lci-difftest/nomain@fx/pc-lib3
        continue-on-error: true
```

- Expected (GitHub, {RUN}51241916873): all three jobs fail in "Set up job", no step runs: `##[error]Failed to load sankalphs/lci-difftest/fx/pc-lib3/badyml/action.yml` (nomain: `There's not enough info to determine what you meant. Add one of these properties: ...`, then `Failed to load ...`).
- Actual (lci): exit 0, `ok: true`, all three jobs `success`. `bad`: step `skipped`, gap `unsupported:remote-action-missing`. `badiff`: no gap at all. `nomaincoe`: the action is accepted, the step fails when it runs and continue-on-error hides it.
- The same gap for more broken files (fixture `pc-load1`, {RUN}51239687279, GitHub fails "Set up job" for each): `action.yml` is a scalar or a sequence, composite without `steps`, unknown key in `runs` or in a composite step (`timeout-minutes`), repeated root key, `if: nofunc()`. A composite `run` step without `shell:` and node24 without `main` fail in lci too, but only when the step runs, so the steps before it and `if: always()` steps run.
- lci already does the right thing for a missing action file and for a refused `runs.using` (#150, #678, ADR 0181).
- Likely cause: `internal/planner/steps.go` `remoteAction`: the case `err != nil && !errors.Is(err, workflow.ErrNoAction)` sets only `ReasonRemoteActionMissing`, not `RefNotFound`/`SetupError`. Missing `main` and `shell` are not checked in `workflow.ReadLocalAction`.
- Not a regression: 5b2d0a9 gives the same result.
''')

add('pc2', 'pc-min-nestbad', 'An action used inside a composite action that GitHub cannot load (refused runs.using, broken action.yml) runs green in lci, with no gap under if: false; GitHub fails "Set up job" or the composite step', f'''
#681 and #678 fixed the nested action with a bad ref or without an action file, and the job step with a refused `runs.using`. A nested action whose `runs.using` GitHub refuses, or whose `action.yml` does not load, is still accepted.

`fx/pc-lib3`: `node99/action.yml` has `using: node99`; `n-iff-node99/action.yml` is a composite with one inner step `uses: sankalphs/lci-difftest/node99@fx/pc-lib3` under `if: false`; `n-iff-badyml` is the same with a broken YAML file.

```yaml
# .lci.yml: remote_actions: true
on: push
jobs:
  remote:
    runs-on: ubuntu-latest
    steps:
      - uses: sankalphs/lci-difftest/n-iff-node99@fx/pc-lib3
  rembad:
    runs-on: ubuntu-latest
    steps:
      - uses: sankalphs/lci-difftest/n-iff-badyml@fx/pc-lib3
  local:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./acts/l   # composite: inner step "if: false, uses: sankalphs/lci-difftest/node99@fx/pc-lib3"
```

- Expected (GitHub, {RUN}51241923225): `remote` and `rembad` fail in "Set up job" (`##[error]Failed to load sankalphs/lci-difftest/fx/pc-lib3/node99/action.yml`), no step runs. `local`: the step `./acts/l` fails with the same error and no inner step runs.
- Actual (lci): exit 0, `ok: true`, all three jobs `success`, the inner steps of the composites run. `rembad` lists no gap; the `node99` ones list `unsupported:remote-action-type` although the inner step has `if: false`.
- Without `if: false` it is the same (fixtures `pc-load2` {RUN}51239198318 and `pc-load3` {RUN}51239204099: nested `badyml`, `node99`, no `runs:`, `if: nofunc()`, empty file, composite without steps; one or two levels deep; also `continue-on-error: true` on the job step): GitHub fails, lci is green with a gap.
- Likely cause: `internal/planner/steps.go` `nestedRefNotFound`: after `workflow.ReadLocalAction` it reports only `na == nil` with no error or `ErrNoAction`. Another error (the file does not load) and `!na.Known` are ignored.
- Not a regression: 5b2d0a9 gives green too.
''')

add('pc3', 'pc-min-nosha', 'A repository action pinned to a full commit SHA that does not exist (`uses: owner/repo/path@<40 hex>`, or a commit in actions.lock) is a gap and the job passes; GitHub fails "Set up job"', f'''
```yaml
# .lci.yml: remote_actions: true
on: push
jobs:
  sha:
    runs-on: ubuntu-latest
    steps:
      - run: echo before
      - uses: sankalphs/lci-difftest/say@0123456789012345678901234567890123456789
  shaiff:
    runs-on: ubuntu-latest
    steps:
      - run: echo before
      - if: false
        uses: sankalphs/lci-difftest/say@0123456789012345678901234567890123456789
```

- Expected (GitHub, {RUN}51242003706): both jobs fail in "Set up job", no step runs: ``##[error]Unable to resolve action `sankalphs/lci-difftest@0123...`, unable to find version `0123...` ``.
- Actual (lci): exit 0, `ok: true`, both jobs `success`. `sha`: the step is `skipped`, gap `skip:remote-action-unavailable`, note `git fetch ... exit 128: fatal: remote error: upload-pack: not our ref 0123...`. `shaiff`: no gap.
- The same for a workflow lockfile that locks a commit which does not exist (fixture `pc-min-lknosha`, file `nosha.yml`): GitHub {RUN}51241981784 fails "Set up job" with the same text; lci skips the step and passes. Also for a locked commit of another repository (`pc-lk-othersha`).
- ADR 0141 says that a ref that names nothing (a missing tag, branch or commit) fails the leg before its first step. A missing branch or tag does; a full SHA does not.
- Likely cause: `internal/remote/remote.go` `(*Fetcher).fetch`: the error of `f.download` is returned as it is. `fetchErr`, which turns `not our ref` into the not-found error, is used by `probe` (shims) and `resolveRevision` only.
- Not a regression: 5b2d0a9 gives the same result.
''')

add('pc4', 'pc-min-coesetup', '(main only) Job with `continue-on-error: true` that fails in "Set up job" (unresolvable or unloadable action): lci fails the run and skips the jobs that need it; GitHub gives needs.result success and passes', f'''
```yaml
# .lci.yml: remote_actions: true
on: push
jobs:
  noref:
    runs-on: ubuntu-latest
    continue-on-error: true
    steps:
      - uses: sankalphs/lci-difftest/say@pc-no-such-branch
  d-noref:
    needs: [noref]
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::d-noref=${{{{ needs.noref.result }}}}"
```

The fixture also has the job `setup` (an action with `using: node99`) and the control job `step` (`run: exit 1`).

- Expected (GitHub, {RUN}51242174174, run conclusion `success`): `noref` and `setup` are red, but the jobs that need them run and print `d-noref=success`, `d-setup=success`.
- Actual (lci): exit 1, `run.job_failed` "2 of 6 jobs failed". `d-noref` and `d-setup` are `skip:needs-failed`. The control is right: `step` is `failure:continue-on-error` and `d-step` prints `success`.
- ADR 0035: with job continue-on-error the leg is `failure` with the reason `failure:continue-on-error`, the job is `success` and `needs.<id>.result` is `success`.
- Likely cause: `internal/runner/leg.go` `runLeg`: the branch for an unresolved action (`ps != nil`) sets `StatusFailure` and returns before the code that applies `continueOnError` (`ReasonContinueOnError`). By code the other setup failures that go through `fail(...)` and `prepareFailed` have the same problem, and such a leg also starts fail-fast; not tested.
- Main only: in 5b2d0a9 the action was a gap, so `noref` passed and `d-noref` printed `success`, as on GitHub.
''')

add('pc5', 'pc-min-selfws', 'A `$/` action step runs the files of the workspace, not of the commit: fails without checkout (--isolate) or after a step removes the files, and runs edited files; GitHub downloads the action at the commit', f'''
On GitHub `uses: $/acts/say` is the repository action `owner/repo/acts/say@<github.sha>`: it is downloaded in "Set up job". The step does not need a checkout, and changes in the workspace have no effect. lci changes `$/` to `./`.

```yaml
on: push
jobs:
  nocheckout:
    runs-on: ubuntu-latest
    steps:
      - uses: $/acts/say          # composite: echo "DIFF::say=commit"
  edited:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: sed -i s/=commit/=edited/ acts/say/action.yml
      - uses: $/acts/say
  removed:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: rm -rf acts
      - uses: $/acts/say
```

- Expected (GitHub, {RUN}51241933447): all three jobs pass and print `say=commit`. The step name is `Run sankalphs/lci-difftest/acts/say@<sha>`.
- Actual (lci, `--isolate` as in the fixture): `nocheckout` fails (no action file in the empty workspace), `removed` fails, `edited` prints `say=edited` (wrong code, green). Without `--isolate`, `edited` and `removed` differ in the same way (fixture `pc-self`, {RUN}51239231962).
- `github.action_path` is in the workspace in lci; on GitHub it is under `_actions` (`pc-selfi` {RUN}51239683798). So an action that writes next to itself changes the workspace in lci.
- A comment in the source notes that `$/` "needs a checkout, which GitHub does not need" with `--isolate`. No ADR or doc page describes it. `lci push` uses isolated workspaces by default, so it is a false red there.
- Likely cause: `internal/workflow/load.go` `selfRef` (from #702) rewrites `$/x` to `./x`. A fix can treat `$/x` as `owner/repo/x@<sha>`, read from the local commit.
- Related: #702 (closed). Before it (5b2d0a9) the step was a gap.
''', ' --isolate')

add('pc6', 'pc-min-selfsetup', 'A `$/` action that GitHub cannot load passes in lci under `if: false` or `continue-on-error: true`, and `$/path@ref` under `if: false` is accepted; GitHub fails "Set up job" or refuses the file', f'''
```yaml
on: push
jobs:
  iff:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - if: false
        uses: $/acts/nope        # no such directory
  coe:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: $/acts/nope
        continue-on-error: true
  bad:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: $/acts/bad         # action.yml with a YAML error
        continue-on-error: true
```

- Expected (GitHub, {RUN}51241939412): all three jobs fail in "Set up job", no step runs: `##[error]Can't find 'action.yml', 'action.yaml' or 'Dockerfile' for action 'sankalphs/lci-difftest/acts/nope@<sha>'.` (`bad`: `Failed to load sankalphs/lci-difftest/<sha>/acts/bad/action.yml`).
- Actual (lci): exit 0, `ok: true`, no gaps, all three jobs `success`. Without `if:` and `continue-on-error` lci fails the step, but the steps before it and `if: always()` steps run (`pc-self` `fails.yml`, {RUN}51239232289).
- `uses: $//acts/say` (two slashes) fails "Set up job" on GitHub ({RUN}51239232174); in lci it is a gap `unsupported:local-action-missing` and the job is green.
- With a ref (`uses: $/acts/say@main`, fixture `pc-min-selfat`, step under `if: false`) GitHub refuses the workflow file: {RUN}51241963758, no jobs. lci runs the file green. `$/.github/workflows/x.yml@main` as a job `uses:` is refused on both sides.
- Likely cause: `internal/workflow/load.go` `selfRef` makes `$/x` a `./x` action, which lci checks only when the step runs; `ActionRefFormat` accepts every value that starts with `$/`.
- Related: #702 (closed).
''')

add('pc7', 'pc-min-selfpre', 'The `pre:` hook of a `$/` JavaScript action does not run in lci; GitHub runs it at the job start (`$/` is a repository action)', f'''
```yaml
on: push
jobs:
  pre:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: $/acts/node
# acts/node/action.yml: runs: {{using: node24, pre: pre.js, main: main.js, post: post.js}}
# pre.js appends PC_PRE=ran to GITHUB_ENV; main.js prints DIFF::node.pre=<PC_PRE>
```

- Expected (GitHub, {RUN}51241944730): the step `Pre Run sankalphs/lci-difftest/acts/node@<sha>` runs after "Set up job" and main prints `node.pre=ran`. With `if: false` on the step the pre hook still runs (`pc-selfi` job `nodeiff`, {RUN}51239683798).
- Actual (lci): the pre hook does not run; main prints `node.pre=undefined`; the job is green. An action whose main needs the work of its pre hook fails or gives a wrong result.
- For `uses: ./acts/node` both sides run no pre hook, so lci is right there.
- Likely cause: `internal/workflow/load.go` `selfRef` turns `$/x` into the local form `./x`, and only repository actions have pre hooks (`internal/runner/pre.go` `runPres`, ADR 0114).
- Related: #702 (closed).
''')

add('pc8', 'pc-min-selfcomp', '`$/` inside a composite action is skipped as a gap, and in a workflow called from another repository it looks in the caller\'s workspace; GitHub resolves it in the repository of the action or workflow', f'''
`$/` works in `runs.steps` of a composite action on GitHub. It names the repository and commit of the file that holds it.

```yaml
# .lci.yml: remote_actions: true
on: push
jobs:
  local:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./acts/outer        # composite, inner step: uses: $/acts/say
  remote:
    runs-on: ubuntu-latest
    steps:
      - uses: sankalphs/lci-difftest/selfd@fx/pc-lib1   # composite, inner step: uses: $/say
```

- Expected (GitHub, {RUN}51241952790): `local` prints `say=commit`; `remote` runs `say` of lci-difftest at `fx/pc-lib1` and prints `remote.n0=B`.
- Actual (lci): exit 0, both jobs `success`, but the inner action does not run: gaps `action:$/acts/say` and `action:$/say`, `skip:remote-action-unavailable`. Its output and its failures are lost. Without `remote_actions` the inner step is a gap too (by code; not run).
- A remote reusable workflow (fixture `pc-min-selfcall`): the caller has only

  ```yaml
  on: push
  jobs:
    r:
      uses: sankalphs/lci-difftest/.github/workflows/pc-called-self.yml@fx/pc-lib2   # its job s has the step "uses: $/say"
  ```

  GitHub ({RUN}51241958441) runs `say` of the called repository (`cself.say=D`), green. lci runs the step as `./say` in the caller's workspace; there is no such directory, so the job fails and the run is red. If the caller has a directory of that name, lci runs the caller's action (by code). The job form `uses: $/.github/workflows/pc-called-leaf.yml` in the called file works in lci.
- Likely cause: `selfRef` (`internal/workflow/load.go`) is applied only to the steps of workflow files, not to composite steps, and gives `./x` without the called repository. `planner.classify` then sends `$/x` of a composite step to `remoteAction`.
- Related: #702 (closed) covers `$/` in the workflow of the repository itself.
''')

add('pc9', 'pc-min-lkunlisted', 'actions.lock: a pin that the entry of the workflow does not list is used, and a listed dependency without a pin is ignored; GitHub does not start the workflow (startup_failure) or fails "Set up job"', f'''
In `.github/workflows/actions.lock` each workflow has its own list of dependencies. GitHub uses only the pins that this list names. lci reads the list but never uses it: every pin in `dependencies` serves every onboarded workflow.

```yaml
# .github/workflows/actions.lock (<A>, <C>: commits of fx/pc-lib1 and fx/pc-lib2)
version: 'v0.0.3'
workflows:
    '.github/workflows/direct.yml': []
    '.github/workflows/nested.yml':
        - 'sankalphs/lci-difftest@fx/pc-lib1'
    '.github/workflows/stale.yml':
        - 'sankalphs/lci-difftest@fx/pc-lib1'
        - 'actions/cache@v1'
dependencies:
    'sankalphs/lci-difftest@fx/pc-lib1': {{ref: 'fx/pc-lib1', commit: 'sha1-<A>', owner_id: 140191187, repo_id: 1485655976}}
    'sankalphs/lci-difftest@fx/pc-lib2': {{ref: 'fx/pc-lib2', commit: 'sha1-<C>', owner_id: 140191187, repo_id: 1485655976}}
```

`direct.yml` and `stale.yml` use `sankalphs/lci-difftest/say@fx/pc-lib1`; `nested.yml` uses the composite `nest2@fx/pc-lib1`, which uses `say@fx/pc-lib2`.

- Expected (GitHub): `direct.yml` {RUN}51241971468 `startup_failure`, no job. `stale.yml` {RUN}51241973175 `startup_failure`, no job. `nested.yml` {RUN}51241969607: the job fails in "Set up job", `##[error]lockfile missing pin for sankalphs/lci-difftest@fx/pc-lib2`. The control `ok.yml` {RUN}51241969570 passes.
- Actual (lci, `remote_actions: true`): exit 0, `ok: true`, all jobs `success`.
- This is the usual state after a new `uses:` is added to one workflow while another workflow already has the pin: GitHub does not start the workflow, lci is green.
- The same for an action in a local composite action, a `$/` composite action, and an onboarded local reusable workflow whose own list lacks the pin (fixture `pc-sem`: {RUN}51239693875, {RUN}51239693472, {RUN}51239692993), and for a `null` list (`pc-lk-wfnull`).
- Likely cause: `internal/actlock/actlock.go` `(*File).Pin(uses)` has no workflow path and looks in `f.Deps` only; `internal/planner/lock.go` `missingPin` and `Locked` do not read `f.Workflows[path]`.
- Follow-up of #726 (closed). 5b2d0a9 did not read the file at all.
''')

add('pc10', 'pc-min-lkform', 'actions.lock files that GitHub refuses run green in lci: missing owner_id/repo_id/ref, unknown keys, ref that does not fit the key, key with a sub-path, versions v0.0.1/v0.0.4/v0.1.0', f'''
```yaml
# .github/workflows/actions.lock; each workflow uses one action of the ref that it lists
version: 'v0.0.3'
workflows:
    '.github/workflows/noids.yml': ['sankalphs/lci-difftest@fx/pc-lib1']
    '.github/workflows/refdiff.yml': ['sankalphs/lci-difftest@fx/pc-lib2']
    '.github/workflows/extra.yml': ['sankalphs/lci-difftest@fx/pc-lib3']
dependencies:
    'sankalphs/lci-difftest@fx/pc-lib1':        # no owner_id, no repo_id
        ref: 'fx/pc-lib1'
        commit: 'sha1-<A>'
    'sankalphs/lci-difftest@fx/pc-lib2':        # ref is not the ref of the key
        ref: 'main'
        commit: 'sha1-<C>'
        owner_id: 140191187
        repo_id: 1485655976
    'sankalphs/lci-difftest@fx/pc-lib3':        # unknown key
        ref: 'fx/pc-lib3'
        commit: 'sha1-<E>'
        owner_id: 140191187
        repo_id: 1485655976
        digest: 'x'
```

- Expected (GitHub): `startup_failure`, no job: noids {RUN}51241978912, refdiff {RUN}51241977366, extra {RUN}51241975947. The control `ok.yml` ({RUN}51241974332, a complete pin in the same file) passes.
- Actual (lci, `remote_actions: true`): exit 0, `ok: true`, all jobs `success` at the locked commits.
- One variant per fixture (`pc-lk-<name>`; `on.yml` is onboarded, `off.yml` is not listed). lci is green in every row:

  | variant | GitHub `on.yml` | GitHub `off.yml` |
  |---|---|---|
  | `noids`, `noref`, `refdiff`, `extradep` | startup_failure | runs |
  | `v1` (version `v0.0.1`) | startup_failure | runs |
  | `v4`, `v10`, `vjunk` (`v0.0.4`, `v0.1.0`, `v0.x`) | startup_failure | startup_failure |
  | `extratop` (unknown top-level key) | startup_failure | startup_failure |
  | `subkey`, `subrootkey` (key `owner/repo/say@ref`) | startup_failure | startup_failure |
  | `dupcase` (two keys that differ only in the case of the owner) | startup_failure | startup_failure |
  | `pathslash` (workflow path with a leading `/`) | startup_failure | startup_failure |

  Accepted by GitHub and by lci: versions `v0.0.2` and `v0.0.3`, JSON text, a BOM with CRLF, an anchor, a second YAML document, a pin that no workflow lists, an entry for a workflow file that does not exist, the owner in another letter case.
- ADR 0194 accepts each `v0.x` and a pin of a directory by its own key (`owner/repo/path@ref`); GitHub refuses both.
- Likely cause: `internal/actlock/actlock.go` `Parse` checks only the version prefix `v0.` and the form of `commit`; `rawFile`/`rawDep` are decoded without `KnownFields` and `Ref`, `OwnerID`, `RepoID` are not checked.
- Follow-up of #726 (closed). 5b2d0a9 did not read the file.
''')

add('pc11', 'pc-min-lkdot', '(main only) actions.lock: a workflow entry written `./.github/workflows/x.yml` onboards the workflow in lci (locked commit runs); GitHub does not match it and runs the head of the ref', f'''
```yaml
# .github/workflows/actions.lock
version: 'v0.0.3'
workflows:
    './.github/workflows/dot.yml':
        - 'sankalphs/lci-difftest@fx/pc-lib1'
dependencies:
    'sankalphs/lci-difftest@fx/pc-lib1':
        ref: 'fx/pc-lib1'
        commit: 'sha1-<A>'          # the branch head is B
        owner_id: 140191187
        repo_id: 1485655976
```

`dot.yml` uses `sankalphs/lci-difftest/say@fx/pc-lib1`, which prints the version of the commit.

- Expected (GitHub, {RUN}51241986494): `dot=B`, the branch head: the entry does not match, the workflow is not locked. The control entry without `./` ({RUN}51241986545) prints `on1=A`.
- Actual (lci, `remote_actions: true`): `dot=A` with no note. lci tests the locked commit while GitHub runs other code, so the user also does not learn that the lock has no effect.
- Severity: low (`gh actions-lock` does not write this form; a hand edit can).
- Likely cause: `internal/actlock/actlock.go` `cleanPath` removes `./`, trims blanks and changes `\\` to `/`. GitHub compares the path as written: `on.yml` and another letter case do not match on both sides.
- Main only: 5b2d0a9 ignores the lockfile and prints `dot=B`.
''')

add('pc12', 'pc-min-lknora', 'actions.lock without `remote_actions`: a shimmed action without a pin inside a local composite action passes in lci; GitHub fails the step ("lockfile missing pin for actions/checkout@v5")', f'''
```yaml
# no remote_actions in .lci.yml (the default)
# .github/workflows/l.yml
on: push
jobs:
  l:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./acts/l
# acts/l/action.yml: composite; inner step: uses: actions/checkout@v5
# .github/workflows/actions.lock: onboards l.yml and pins only actions/checkout@v4
```

- Expected (GitHub, {RUN}51241998428): the step `./acts/l` fails before its first inner step: `##[error]lockfile missing pin for actions/checkout@v5`. Later steps are skipped.
- Actual (lci): exit 0, `ok: true`, `gaps: []`. The composite runs, also the `actions/checkout@v5` shim.
- With `remote_actions: true` lci gives GitHub's result and text, so only the default configuration is wrong. A missing pin needs no network: for a step of the workflow itself ADR 0194 says that the check "applies also without `remote_actions`". For a local composite action it says that the step fails when it starts.
- Likely cause: `internal/planner/lock.go` `(Options).Locked` puts the pin check only into `CheckRef` and `Remote`, and both are nil without `remote_actions`; `nestedRefNotFound` (`internal/planner/steps.go`) then finds nothing.
- Follow-up of #726 (closed). 5b2d0a9 did not read the file.
''')

add('pc13', 'pc-min-lkshim', '(low) actions.lock: a shim follows the newest version of the ref, not the locked commit: `actions/checkout@v4` locked to v4.1.7 still sets the `ref` and `commit` outputs', f'''
```yaml
# locked.yml (onboarded; actions.lock pins actions/checkout@v4 to 692973e3..., the commit of tag v4.1.7) and unlocked.yml, same content
on: push
jobs:
  co:
    runs-on: ubuntu-latest
    steps:
      - {{id: co, uses: "actions/checkout@v4"}}
      - run: echo "DIFF::co.out=${{{{ steps.co.outputs.ref }}}}|$([ -n "${{{{ steps.co.outputs.commit }}}}" ] && echo yes || echo no)"
```

- Expected (GitHub): locked {RUN}51241893485 prints `co.out=|no` (v4.1.7 has no such outputs). Unlocked {RUN}51241893322 prints `co.out=refs/heads/fx/pc-min-lkshim|yes`.
- Actual (lci): both print `co.out=refs/heads/fx/pc-min-lkshim|yes`.
- lci has rules by version tag for the shims (#596, #458, ADR 0159) and uses the older behaviour for `actions/checkout@v4.1.7`. For an onboarded workflow the plan shows the locked commit as `sha`, but the shim reads the version from the text `v4`, which "moves with the newest". A lockfile is made to stay behind the tag, so this is the normal state of a locked workflow. By code the same holds for the setup-*, cache and artifact shims; not tested.
- ADR 0159 says that a ref that is not a version tag is the newest version. It does not speak about a locked commit. A fix can look for the version tag of the locked commit (`git ls-remote --tags`), or give a note when the locked commit is not the head of the ref.
- Likely cause: `internal/shims/artifact_shims.go` `actionMajor`/`actionAtLeast` read `c.Uses`; `internal/planner/lock.go` gives the locked commit only to `RefCheck.SHA`.
''')

add('pc14', 'pc-min-flowaction', 'action.yml: a plain value with `:` inside `{ }` or `[ ]` (`{run: echo a:b}`, `env: {URL: http://x}`) runs in lci; GitHub cannot load the action ("While scanning a plain scalar, find unexpected \':\'")', f'''
The YAML reader of the GitHub runner (for `action.yml`) refuses a `:` inside an unquoted scalar in flow style. The reader for workflow files accepts it, and lci uses one reader for both.

```yaml
# acts/f/action.yml
name: x
inputs:
  url: {{default: "http://localhost"}}
runs:
  using: composite
  steps:
    - {{shell: bash, run: echo DIFF::url=http://example.com}}
# .github/workflows/flow.yml
on: push
jobs:
  local:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./acts/f
```

- Expected (GitHub, {RUN}51241928210): the step fails, nothing in the action runs: `##[error].../acts/f/action.yml: (Line: 7, Col: 26, Idx: 112) - (Line: 7, Col: 35, Idx: 121): While scanning a plain scalar, find unexpected ':'.`, then `Failed to load .../acts/f/action.yml`. A repository action with such a file fails "Set up job" (job `remote` of the same run).
- Actual (lci): exit 0, `ok: true`, no gaps; the action runs and prints `url=http://example.com`.
- More forms (fixture `pc-aread`, {RUN}51241910888; the step fails on GitHub and passes in lci): `env: {{U: http://x.y/z}}`, `env: {{U: 10:30}}`, `env: {{U: a:}}`, `branding: [a:b]`. Fine on both sides: the quoted value, block style, JSON style with quotes.
- In a workflow file GitHub accepts these forms, as lci does (fixture `pc-flow`, for example `image: [node:22, debian:12]` {RUN}51239674413 and `env: {{A: http://example.com/x}}` {RUN}51239674332), so the check must be for action files only.
- Likely cause: `internal/workflow/action.go` `parseAction` reads the file with yaml.v3, which follows the YAML 1.2 rule for `:` in flow scalars.
- Not a regression: 5b2d0a9 gives the same result.
''')

add('pc15', 'pc-min-ctrl', '(low) action.yml with a control character (U+0007, U+007F) in a quoted value fails the step in lci ("control characters are not allowed"); GitHub runs the action', f'''
```yaml
# acts/bell/action.yml, the first line has a raw U+0007 byte (acts/del: U+007F)
name: "bell <U+0007> x"
runs:
  using: composite
  steps:
    - {{shell: bash, run: "echo DIFF::in=1"}}
# workflow: actions/checkout@v4, then uses: ./acts/bell
```

- Expected (GitHub, {RUN}51242010085): both jobs pass and print `in=1`.
- Actual (lci): exit 1, both steps fail: `config.workflow_invalid: acts/bell/action.yml:1: control characters are not allowed`.
- Severity: low (false red; rare, for example a byte left by a copy from a terminal).
- Likely cause: yaml.v3 refuses these bytes; `internal/workflow/action.go` `actionText`/`parseAction` pass them on. #607 (closed) had the same yaml.v3 message for UTF-32 workflow files.
- Not a regression: 5b2d0a9 gives the same result.
''')

C150 = [x for x in I if x['key'] == 'pc3'][0]
open(os.path.join(H, 'pc_c150.md'), 'w').write('One part of this issue still happens on main e0abca6 (Linux, Ubuntu 24.04): the "unknown 40-hex SHA". A missing branch, tag or action file fails the leg now; a full commit SHA that does not exist is still a gap, and with `if: false` it is not listed at all.\n\n' + C150['body'])
json.dump([x for x in I if x['key'] != 'pc3'], open(os.path.join(H, 'issues-pc.json'), 'w'), indent=1, ensure_ascii=False)
NOTES = open(os.path.join(H, 'pc_notes.txt')).read().split('=====SPLIT=====\n')
with open(os.path.join(H, 'pc.md'), 'w') as f:
    f.write(NOTES[0])
    for n, x in enumerate(I, 1):
        f.write(f"## {n}. {x['title']}\n\nOS: Linux only tested. Fixture: `{x['fx']}` (branch `fx/{x['fx']}`). Key: {x['key']}.\n\n{x['body']}- Duplicates: {DUP[x['key']] if (DUP := {
            'pc1': '#678, #150 (closed) cover the refused `runs.using` and the missing file only.', 'pc2': '#681, #678 (closed) cover a bad ref, a missing file and the job step.',
            'pc3': '#150 (closed) names "unknown 40-hex SHA" and this part is not fixed: post findings/pc_c150.md as a comment on #150, not a new issue.', 'pc4': 'none (#418, #391 are other cases).', 'pc5': '#702 (closed), another part.', 'pc6': '#702 (closed), another part.',
            'pc7': '#702, #198 (closed), other cases.', 'pc8': '#702 (closed), another part.', 'pc9': '#726 (closed), the first version of the feature.', 'pc10': '#726 (closed).', 'pc11': '#726 (closed).',
            'pc12': '#726 (closed).', 'pc13': '#596, #458, #320 (closed): by tag, not by locked commit.', 'pc14': 'none.', 'pc15': '#607 (closed), workflow file in UTF-32.'}) else ''}\n\n")
    f.write(NOTES[1])
print(len(I))
