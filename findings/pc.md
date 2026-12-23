# pc: workflow lockfile (ADR 0194), `$/` refs (#702), action load failures (ADR 0181)

lci main e0abca6, Linux (Ubuntu 24.04) only. Old build for "(main only)": 5b2d0a9. No Windows result.
Generators: `findings/pc_pub.py` (library branches), `pc_gen.py`, `pc_gen2.py`, `pc_gen3.py` (fixtures), `pc_mkissues.py` (this file and the issues). Compact compare: `python3 findings/pc_cmp.py [-d] <fixture>`.
docs.github.com was not reachable from this host, so the rules below are measured, not quoted.

Library branches (KEEP, the fixtures use them):

| branch | commits | content |
|---|---|---|
| `fx/pc-lib1` | A cc1d6d0b91, B 5054c73255 (head) | `say`, `calc` (node median; B has a planted bug), `pylint` (python composite linter; B also finds unused imports), `nest`, `nest2`, `selfd` (`$/`), `selfl` (`./`) |
| `fx/pc-lib2` | C aa344a75f8, D b589dae72a (head) | `say`, `nest`, called workflows `pc-called-*.yml` with their own `actions.lock` |
| `fx/pc-lib3` | E 7c90664a19 | actions that do not load, failing pre/post, composites around them (`n-*`) |
| `fx/pc-lib4` | F d8b20c1b81, G dcfb657df4 (head) | `ctx`, `node` (print action_ref/repository) |

pc3 is not in issues-pc.json: it is a part of #150 that still happens (`findings/pc_c150.md`). Measurements for #726 that disagree with documented ADR 0194 limits: `findings/pc_c726.md`.

## 1. Repository action whose action.yml GitHub cannot load (YAML error, unknown key, bad expression, no steps): lci skips it as a gap and the job passes; GitHub fails "Set up job"

OS: Linux only tested. Fixture: `pc-min-badaction` (branch `fx/pc-min-badaction`). Key: pc1.

With `remote_actions: true`, a repository action whose `action.yml` does not load is `unsupported:remote-action-missing`. The other steps run and the job is green. GitHub loads every action in "Set up job" and fails the job there: no step runs, also with `if: false` and with `continue-on-error: true` on the step. With `if: false` lci does not even list a gap.

`badyml/action.yml` on branch `fx/pc-lib3` is `runs: {using: composite, steps: [` (cut off); `nomain/action.yml` is `runs: {using: node24}` without `main`.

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

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51241916873): all three jobs fail in "Set up job", no step runs: `##[error]Failed to load sankalphs/lci-difftest/fx/pc-lib3/badyml/action.yml` (nomain: `There's not enough info to determine what you meant. Add one of these properties: ...`, then `Failed to load ...`).
- Actual (lci): exit 0, `ok: true`, all three jobs `success`. `bad`: step `skipped`, gap `unsupported:remote-action-missing`. `badiff`: no gap at all. `nomaincoe`: the action is accepted, the step fails when it runs and continue-on-error hides it.
- The same gap for more broken files (fixture `pc-load1`, https://github.com/sankalphs/lci-difftest/actions/runs/51239687279, GitHub fails "Set up job" for each): `action.yml` is a scalar or a sequence, composite without `steps`, unknown key in `runs` or in a composite step (`timeout-minutes`), repeated root key, `if: nofunc()`. A composite `run` step without `shell:` and node24 without `main` fail in lci too, but only when the step runs, so the steps before it and `if: always()` steps run.
- lci already does the right thing for a missing action file and for a refused `runs.using` (#150, #678, ADR 0181).
- Likely cause: `internal/planner/steps.go` `remoteAction`: the case `err != nil && !errors.Is(err, workflow.ErrNoAction)` sets only `ReasonRemoteActionMissing`, not `RefNotFound`/`SetupError`. Missing `main` and `shell` are not checked in `workflow.ReadLocalAction`.
- Not a regression: 5b2d0a9 gives the same result.
- Repro: `python3 harness/linux_host.py all pc-min-badaction` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-badaction https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #678, #150 (closed) cover the refused `runs.using` and the missing file only.

## 2. An action used inside a composite action that GitHub cannot load (refused runs.using, broken action.yml) runs green in lci, with no gap under if: false; GitHub fails "Set up job" or the composite step

OS: Linux only tested. Fixture: `pc-min-nestbad` (branch `fx/pc-min-nestbad`). Key: pc2.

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

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51241923225): `remote` and `rembad` fail in "Set up job" (`##[error]Failed to load sankalphs/lci-difftest/fx/pc-lib3/node99/action.yml`), no step runs. `local`: the step `./acts/l` fails with the same error and no inner step runs.
- Actual (lci): exit 0, `ok: true`, all three jobs `success`, the inner steps of the composites run. `rembad` lists no gap; the `node99` ones list `unsupported:remote-action-type` although the inner step has `if: false`.
- Without `if: false` it is the same (fixtures `pc-load2` https://github.com/sankalphs/lci-difftest/actions/runs/51239198318 and `pc-load3` https://github.com/sankalphs/lci-difftest/actions/runs/51239204099: nested `badyml`, `node99`, no `runs:`, `if: nofunc()`, empty file, composite without steps; one or two levels deep; also `continue-on-error: true` on the job step): GitHub fails, lci is green with a gap.
- Likely cause: `internal/planner/steps.go` `nestedRefNotFound`: after `workflow.ReadLocalAction` it reports only `na == nil` with no error or `ErrNoAction`. Another error (the file does not load) and `!na.Known` are ignored.
- Not a regression: 5b2d0a9 gives green too.
- Repro: `python3 harness/linux_host.py all pc-min-nestbad` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-nestbad https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #681, #678 (closed) cover a bad ref, a missing file and the job step.

## 3. A repository action pinned to a full commit SHA that does not exist (`uses: owner/repo/path@<40 hex>`, or a commit in actions.lock) is a gap and the job passes; GitHub fails "Set up job"

OS: Linux only tested. Fixture: `pc-min-nosha` (branch `fx/pc-min-nosha`). Key: pc3.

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

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51242003706): both jobs fail in "Set up job", no step runs: ``##[error]Unable to resolve action `sankalphs/lci-difftest@0123...`, unable to find version `0123...` ``.
- Actual (lci): exit 0, `ok: true`, both jobs `success`. `sha`: the step is `skipped`, gap `skip:remote-action-unavailable`, note `git fetch ... exit 128: fatal: remote error: upload-pack: not our ref 0123...`. `shaiff`: no gap.
- The same for a workflow lockfile that locks a commit which does not exist (fixture `pc-min-lknosha`, file `nosha.yml`): GitHub https://github.com/sankalphs/lci-difftest/actions/runs/51241981784 fails "Set up job" with the same text; lci skips the step and passes. Also for a locked commit of another repository (`pc-lk-othersha`).
- ADR 0141 says that a ref that names nothing (a missing tag, branch or commit) fails the leg before its first step. A missing branch or tag does; a full SHA does not.
- Likely cause: `internal/remote/remote.go` `(*Fetcher).fetch`: the error of `f.download` is returned as it is. `fetchErr`, which turns `not our ref` into the not-found error, is used by `probe` (shims) and `resolveRevision` only.
- Not a regression: 5b2d0a9 gives the same result.
- Repro: `python3 harness/linux_host.py all pc-min-nosha` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-nosha https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #150 (closed) names "unknown 40-hex SHA" and this part is not fixed: post findings/pc_c150.md as a comment on #150, not a new issue.

## 4. (main only) Job with `continue-on-error: true` that fails in "Set up job" (unresolvable or unloadable action): lci fails the run and skips the jobs that need it; GitHub gives needs.result success and passes

OS: Linux only tested. Fixture: `pc-min-coesetup` (branch `fx/pc-min-coesetup`). Key: pc4.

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
      - run: echo "DIFF::d-noref=${{ needs.noref.result }}"
```

The fixture also has the job `setup` (an action with `using: node99`) and the control job `step` (`run: exit 1`).

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51242174174, run conclusion `success`): `noref` and `setup` are red, but the jobs that need them run and print `d-noref=success`, `d-setup=success`.
- Actual (lci): exit 1, `run.job_failed` "2 of 6 jobs failed". `d-noref` and `d-setup` are `skip:needs-failed`. The control is right: `step` is `failure:continue-on-error` and `d-step` prints `success`.
- ADR 0035: with job continue-on-error the leg is `failure` with the reason `failure:continue-on-error`, the job is `success` and `needs.<id>.result` is `success`.
- Likely cause: `internal/runner/leg.go` `runLeg`: the branch for an unresolved action (`ps != nil`) sets `StatusFailure` and returns before the code that applies `continueOnError` (`ReasonContinueOnError`). By code the other setup failures that go through `fail(...)` and `prepareFailed` have the same problem, and such a leg also starts fail-fast; not tested.
- Main only: in 5b2d0a9 the action was a gap, so `noref` passed and `d-noref` printed `success`, as on GitHub.
- Repro: `python3 harness/linux_host.py all pc-min-coesetup` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-coesetup https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: none (#418, #391 are other cases).

## 5. A `$/` action step runs the files of the workspace, not of the commit: fails without checkout (--isolate) or after a step removes the files, and runs edited files; GitHub downloads the action at the commit

OS: Linux only tested. Fixture: `pc-min-selfws` (branch `fx/pc-min-selfws`). Key: pc5.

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

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51241933447): all three jobs pass and print `say=commit`. The step name is `Run sankalphs/lci-difftest/acts/say@<sha>`.
- Actual (lci, `--isolate` as in the fixture): `nocheckout` fails (no action file in the empty workspace), `removed` fails, `edited` prints `say=edited` (wrong code, green). Without `--isolate`, `edited` and `removed` differ in the same way (fixture `pc-self`, https://github.com/sankalphs/lci-difftest/actions/runs/51239231962).
- `github.action_path` is in the workspace in lci; on GitHub it is under `_actions` (`pc-selfi` https://github.com/sankalphs/lci-difftest/actions/runs/51239683798). So an action that writes next to itself changes the workspace in lci.
- A comment in the source notes that `$/` "needs a checkout, which GitHub does not need" with `--isolate`. No ADR or doc page describes it. `lci push` uses isolated workspaces by default, so it is a false red there.
- Likely cause: `internal/workflow/load.go` `selfRef` (from #702) rewrites `$/x` to `./x`. A fix can treat `$/x` as `owner/repo/x@<sha>`, read from the local commit.
- Related: #702 (closed). Before it (5b2d0a9) the step was a gap.
- Repro: `python3 harness/linux_host.py all pc-min-selfws` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-selfws https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache --isolate`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #702 (closed), another part.

## 6. A `$/` action that GitHub cannot load passes in lci under `if: false` or `continue-on-error: true`, and `$/path@ref` under `if: false` is accepted; GitHub fails "Set up job" or refuses the file

OS: Linux only tested. Fixture: `pc-min-selfsetup` (branch `fx/pc-min-selfsetup`). Key: pc6.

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

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51241939412): all three jobs fail in "Set up job", no step runs: `##[error]Can't find 'action.yml', 'action.yaml' or 'Dockerfile' for action 'sankalphs/lci-difftest/acts/nope@<sha>'.` (`bad`: `Failed to load sankalphs/lci-difftest/<sha>/acts/bad/action.yml`).
- Actual (lci): exit 0, `ok: true`, no gaps, all three jobs `success`. Without `if:` and `continue-on-error` lci fails the step, but the steps before it and `if: always()` steps run (`pc-self` `fails.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/51239232289).
- `uses: $//acts/say` (two slashes) fails "Set up job" on GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51239232174); in lci it is a gap `unsupported:local-action-missing` and the job is green.
- With a ref (`uses: $/acts/say@main`, fixture `pc-min-selfat`, step under `if: false`) GitHub refuses the workflow file: https://github.com/sankalphs/lci-difftest/actions/runs/51241963758, no jobs. lci runs the file green. `$/.github/workflows/x.yml@main` as a job `uses:` is refused on both sides.
- Likely cause: `internal/workflow/load.go` `selfRef` makes `$/x` a `./x` action, which lci checks only when the step runs; `ActionRefFormat` accepts every value that starts with `$/`.
- Related: #702 (closed).
- Repro: `python3 harness/linux_host.py all pc-min-selfsetup` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-selfsetup https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #702 (closed), another part.

## 7. The `pre:` hook of a `$/` JavaScript action does not run in lci; GitHub runs it at the job start (`$/` is a repository action)

OS: Linux only tested. Fixture: `pc-min-selfpre` (branch `fx/pc-min-selfpre`). Key: pc7.

```yaml
on: push
jobs:
  pre:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: $/acts/node
# acts/node/action.yml: runs: {using: node24, pre: pre.js, main: main.js, post: post.js}
# pre.js appends PC_PRE=ran to GITHUB_ENV; main.js prints DIFF::node.pre=<PC_PRE>
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51241944730): the step `Pre Run sankalphs/lci-difftest/acts/node@<sha>` runs after "Set up job" and main prints `node.pre=ran`. With `if: false` on the step the pre hook still runs (`pc-selfi` job `nodeiff`, https://github.com/sankalphs/lci-difftest/actions/runs/51239683798).
- Actual (lci): the pre hook does not run; main prints `node.pre=undefined`; the job is green. An action whose main needs the work of its pre hook fails or gives a wrong result.
- For `uses: ./acts/node` both sides run no pre hook, so lci is right there.
- Likely cause: `internal/workflow/load.go` `selfRef` turns `$/x` into the local form `./x`, and only repository actions have pre hooks (`internal/runner/pre.go` `runPres`, ADR 0114).
- Related: #702 (closed).
- Repro: `python3 harness/linux_host.py all pc-min-selfpre` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-selfpre https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #702, #198 (closed), other cases.

## 8. `$/` inside a composite action is skipped as a gap, and in a workflow called from another repository it looks in the caller's workspace; GitHub resolves it in the repository of the action or workflow

OS: Linux only tested. Fixture: `pc-min-selfcomp` (branch `fx/pc-min-selfcomp`). Key: pc8.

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

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51241952790): `local` prints `say=commit`; `remote` runs `say` of lci-difftest at `fx/pc-lib1` and prints `remote.n0=B`.
- Actual (lci): exit 0, both jobs `success`, but the inner action does not run: gaps `action:$/acts/say` and `action:$/say`, `skip:remote-action-unavailable`. Its output and its failures are lost. Without `remote_actions` the inner step is a gap too (by code; not run).
- A remote reusable workflow (fixture `pc-min-selfcall`): the caller has only

  ```yaml
  on: push
  jobs:
    r:
      uses: sankalphs/lci-difftest/.github/workflows/pc-called-self.yml@fx/pc-lib2   # its job s has the step "uses: $/say"
  ```

  GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51241958441) runs `say` of the called repository (`cself.say=D`), green. lci runs the step as `./say` in the caller's workspace; there is no such directory, so the job fails and the run is red. If the caller has a directory of that name, lci runs the caller's action (by code). The job form `uses: $/.github/workflows/pc-called-leaf.yml` in the called file works in lci.
- Likely cause: `selfRef` (`internal/workflow/load.go`) is applied only to the steps of workflow files, not to composite steps, and gives `./x` without the called repository. `planner.classify` then sends `$/x` of a composite step to `remoteAction`.
- Related: #702 (closed) covers `$/` in the workflow of the repository itself.
- Repro: `python3 harness/linux_host.py all pc-min-selfcomp` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-selfcomp https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #702 (closed), another part.

## 9. actions.lock: a pin that the entry of the workflow does not list is used, and a listed dependency without a pin is ignored; GitHub does not start the workflow (startup_failure) or fails "Set up job"

OS: Linux only tested. Fixture: `pc-min-lkunlisted` (branch `fx/pc-min-lkunlisted`). Key: pc9.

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
    'sankalphs/lci-difftest@fx/pc-lib1': {ref: 'fx/pc-lib1', commit: 'sha1-<A>', owner_id: 140191187, repo_id: 1485655976}
    'sankalphs/lci-difftest@fx/pc-lib2': {ref: 'fx/pc-lib2', commit: 'sha1-<C>', owner_id: 140191187, repo_id: 1485655976}
```

`direct.yml` and `stale.yml` use `sankalphs/lci-difftest/say@fx/pc-lib1`; `nested.yml` uses the composite `nest2@fx/pc-lib1`, which uses `say@fx/pc-lib2`.

- Expected (GitHub): `direct.yml` https://github.com/sankalphs/lci-difftest/actions/runs/51241971468 `startup_failure`, no job. `stale.yml` https://github.com/sankalphs/lci-difftest/actions/runs/51241973175 `startup_failure`, no job. `nested.yml` https://github.com/sankalphs/lci-difftest/actions/runs/51241969607: the job fails in "Set up job", `##[error]lockfile missing pin for sankalphs/lci-difftest@fx/pc-lib2`. The control `ok.yml` https://github.com/sankalphs/lci-difftest/actions/runs/51241969570 passes.
- Actual (lci, `remote_actions: true`): exit 0, `ok: true`, all jobs `success`.
- This is the usual state after a new `uses:` is added to one workflow while another workflow already has the pin: GitHub does not start the workflow, lci is green.
- The same for an action in a local composite action, a `$/` composite action, and an onboarded local reusable workflow whose own list lacks the pin (fixture `pc-sem`: https://github.com/sankalphs/lci-difftest/actions/runs/51239693875, https://github.com/sankalphs/lci-difftest/actions/runs/51239693472, https://github.com/sankalphs/lci-difftest/actions/runs/51239692993), and for a `null` list (`pc-lk-wfnull`).
- Likely cause: `internal/actlock/actlock.go` `(*File).Pin(uses)` has no workflow path and looks in `f.Deps` only; `internal/planner/lock.go` `missingPin` and `Locked` do not read `f.Workflows[path]`.
- Follow-up of #726 (closed). 5b2d0a9 did not read the file at all.
- Repro: `python3 harness/linux_host.py all pc-min-lkunlisted` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-lkunlisted https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #726 (closed), the first version of the feature.

## 10. actions.lock files that GitHub refuses run green in lci: missing owner_id/repo_id/ref, unknown keys, ref that does not fit the key, key with a sub-path, versions v0.0.1/v0.0.4/v0.1.0

OS: Linux only tested. Fixture: `pc-min-lkform` (branch `fx/pc-min-lkform`). Key: pc10.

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

- Expected (GitHub): `startup_failure`, no job: noids https://github.com/sankalphs/lci-difftest/actions/runs/51241978912, refdiff https://github.com/sankalphs/lci-difftest/actions/runs/51241977366, extra https://github.com/sankalphs/lci-difftest/actions/runs/51241975947. The control `ok.yml` (https://github.com/sankalphs/lci-difftest/actions/runs/51241974332, a complete pin in the same file) passes.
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
- Repro: `python3 harness/linux_host.py all pc-min-lkform` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-lkform https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #726 (closed).

## 11. (main only) actions.lock: a workflow entry written `./.github/workflows/x.yml` onboards the workflow in lci (locked commit runs); GitHub does not match it and runs the head of the ref

OS: Linux only tested. Fixture: `pc-min-lkdot` (branch `fx/pc-min-lkdot`). Key: pc11.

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

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51241986494): `dot=B`, the branch head: the entry does not match, the workflow is not locked. The control entry without `./` (https://github.com/sankalphs/lci-difftest/actions/runs/51241986545) prints `on1=A`.
- Actual (lci, `remote_actions: true`): `dot=A` with no note. lci tests the locked commit while GitHub runs other code, so the user also does not learn that the lock has no effect.
- Severity: low (`gh actions-lock` does not write this form; a hand edit can).
- Likely cause: `internal/actlock/actlock.go` `cleanPath` removes `./`, trims blanks and changes `\` to `/`. GitHub compares the path as written: `on.yml` and another letter case do not match on both sides.
- Main only: 5b2d0a9 ignores the lockfile and prints `dot=B`.
- Repro: `python3 harness/linux_host.py all pc-min-lkdot` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-lkdot https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #726 (closed).

## 12. actions.lock without `remote_actions`: a shimmed action without a pin inside a local composite action passes in lci; GitHub fails the step ("lockfile missing pin for actions/checkout@v5")

OS: Linux only tested. Fixture: `pc-min-lknora` (branch `fx/pc-min-lknora`). Key: pc12.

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

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51241998428): the step `./acts/l` fails before its first inner step: `##[error]lockfile missing pin for actions/checkout@v5`. Later steps are skipped.
- Actual (lci): exit 0, `ok: true`, `gaps: []`. The composite runs, also the `actions/checkout@v5` shim.
- With `remote_actions: true` lci gives GitHub's result and text, so only the default configuration is wrong. A missing pin needs no network: for a step of the workflow itself ADR 0194 says that the check "applies also without `remote_actions`". For a local composite action it says that the step fails when it starts.
- Likely cause: `internal/planner/lock.go` `(Options).Locked` puts the pin check only into `CheckRef` and `Remote`, and both are nil without `remote_actions`; `nestedRefNotFound` (`internal/planner/steps.go`) then finds nothing.
- Follow-up of #726 (closed). 5b2d0a9 did not read the file.
- Repro: `python3 harness/linux_host.py all pc-min-lknora` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-lknora https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #726 (closed).

## 13. (low) actions.lock: a shim follows the newest version of the ref, not the locked commit: `actions/checkout@v4` locked to v4.1.7 still sets the `ref` and `commit` outputs

OS: Linux only tested. Fixture: `pc-min-lkshim` (branch `fx/pc-min-lkshim`). Key: pc13.

```yaml
# locked.yml (onboarded; actions.lock pins actions/checkout@v4 to 692973e3..., the commit of tag v4.1.7) and unlocked.yml, same content
on: push
jobs:
  co:
    runs-on: ubuntu-latest
    steps:
      - {id: co, uses: "actions/checkout@v4"}
      - run: echo "DIFF::co.out=${{ steps.co.outputs.ref }}|$([ -n "${{ steps.co.outputs.commit }}" ] && echo yes || echo no)"
```

- Expected (GitHub): locked https://github.com/sankalphs/lci-difftest/actions/runs/51241893485 prints `co.out=|no` (v4.1.7 has no such outputs). Unlocked https://github.com/sankalphs/lci-difftest/actions/runs/51241893322 prints `co.out=refs/heads/fx/pc-min-lkshim|yes`.
- Actual (lci): both print `co.out=refs/heads/fx/pc-min-lkshim|yes`.
- lci has rules by version tag for the shims (#596, #458, ADR 0159) and uses the older behaviour for `actions/checkout@v4.1.7`. For an onboarded workflow the plan shows the locked commit as `sha`, but the shim reads the version from the text `v4`, which "moves with the newest". A lockfile is made to stay behind the tag, so this is the normal state of a locked workflow. By code the same holds for the setup-*, cache and artifact shims; not tested.
- ADR 0159 says that a ref that is not a version tag is the newest version. It does not speak about a locked commit. A fix can look for the version tag of the locked commit (`git ls-remote --tags`), or give a note when the locked commit is not the head of the ref.
- Likely cause: `internal/shims/artifact_shims.go` `actionMajor`/`actionAtLeast` read `c.Uses`; `internal/planner/lock.go` gives the locked commit only to `RefCheck.SHA`.
- Repro: `python3 harness/linux_host.py all pc-min-lkshim` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-lkshim https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #596, #458, #320 (closed): by tag, not by locked commit.

## 14. action.yml: a plain value with `:` inside `{ }` or `[ ]` (`{run: echo a:b}`, `env: {URL: http://x}`) runs in lci; GitHub cannot load the action ("While scanning a plain scalar, find unexpected ':'")

OS: Linux only tested. Fixture: `pc-min-flowaction` (branch `fx/pc-min-flowaction`). Key: pc14.

The YAML reader of the GitHub runner (for `action.yml`) refuses a `:` inside an unquoted scalar in flow style. The reader for workflow files accepts it, and lci uses one reader for both.

```yaml
# acts/f/action.yml
name: x
inputs:
  url: {default: "http://localhost"}
runs:
  using: composite
  steps:
    - {shell: bash, run: echo DIFF::url=http://example.com}
# .github/workflows/flow.yml
on: push
jobs:
  local:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./acts/f
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51241928210): the step fails, nothing in the action runs: `##[error].../acts/f/action.yml: (Line: 7, Col: 26, Idx: 112) - (Line: 7, Col: 35, Idx: 121): While scanning a plain scalar, find unexpected ':'.`, then `Failed to load .../acts/f/action.yml`. A repository action with such a file fails "Set up job" (job `remote` of the same run).
- Actual (lci): exit 0, `ok: true`, no gaps; the action runs and prints `url=http://example.com`.
- More forms (fixture `pc-aread`, https://github.com/sankalphs/lci-difftest/actions/runs/51241910888; the step fails on GitHub and passes in lci): `env: {U: http://x.y/z}`, `env: {U: 10:30}`, `env: {U: a:}`, `branding: [a:b]`. Fine on both sides: the quoted value, block style, JSON style with quotes.
- In a workflow file GitHub accepts these forms, as lci does (fixture `pc-flow`, for example `image: [node:22, debian:12]` https://github.com/sankalphs/lci-difftest/actions/runs/51239674413 and `env: {A: http://example.com/x}` https://github.com/sankalphs/lci-difftest/actions/runs/51239674332), so the check must be for action files only.
- Likely cause: `internal/workflow/action.go` `parseAction` reads the file with yaml.v3, which follows the YAML 1.2 rule for `:` in flow scalars.
- Not a regression: 5b2d0a9 gives the same result.
- Repro: `python3 harness/linux_host.py all pc-min-flowaction` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-flowaction https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: none.

## 15. (low) action.yml with a control character (U+0007, U+007F) in a quoted value fails the step in lci ("control characters are not allowed"); GitHub runs the action

OS: Linux only tested. Fixture: `pc-min-ctrl` (branch `fx/pc-min-ctrl`). Key: pc15.

```yaml
# acts/bell/action.yml, the first line has a raw U+0007 byte (acts/del: U+007F)
name: "bell <U+0007> x"
runs:
  using: composite
  steps:
    - {shell: bash, run: "echo DIFF::in=1"}
# workflow: actions/checkout@v4, then uses: ./acts/bell
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51242010085): both jobs pass and print `in=1`.
- Actual (lci): exit 1, both steps fail: `config.workflow_invalid: acts/bell/action.yml:1: control characters are not allowed`.
- Severity: low (false red; rare, for example a byte left by a copy from a terminal).
- Likely cause: yaml.v3 refuses these bytes; `internal/workflow/action.go` `actionText`/`parseAction` pass them on. #607 (closed) had the same yaml.v3 message for UTF-32 workflow files.
- Not a regression: 5b2d0a9 gives the same result.
- Repro: `python3 harness/linux_host.py all pc-min-ctrl` in a clone of sankalphs/lci-difftest, or `git clone -b fx/pc-min-ctrl https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Versions: lci main e0abca6, Linux (Ubuntu 24.04). Only Linux was tested.
- Duplicates: #607 (closed), workflow file in UTF-32.

## Fixtures

DIFF counts GitHub jobs or workflow files whose conclusion or markers differ (job names only in lci for a call are not counted).

| fixture | GitHub jobs | linux |
|---|---|---|
| pc-aread | 1 | 1 differ |
| pc-calls | 11 | 7 differ |
| pc-flow | 18 | MATCH |
| pc-lk-anchor | 3 | MATCH |
| pc-lk-badids | 0 | MATCH |
| pc-lk-badyaml | 3 | 3 differ |
| pc-lk-comment | 0 | MATCH |
| pc-lk-crlfbom | 3 | MATCH |
| pc-lk-depsnull | 1 | MATCH |
| pc-lk-dupcase | 0 | 3 differ |
| pc-lk-dupdep | 3 | 3 differ |
| pc-lk-empty | 0 | MATCH |
| pc-lk-extradep | 1 | 2 differ |
| pc-lk-extratop | 0 | 3 differ |
| pc-lk-json | 3 | MATCH |
| pc-lk-keycase | 3 | MATCH |
| pc-lk-listnodep | 1 | MATCH |
| pc-lk-nocommit | 1 | 1 differ |
| pc-lk-nodeps | 1 | MATCH |
| pc-lk-noids | 1 | 2 differ |
| pc-lk-nolist | 1 | 2 differ |
| pc-lk-noprefix | 1 | 1 differ |
| pc-lk-noref | 1 | 2 differ |
| pc-lk-nosha | 3 | 1 differ |
| pc-lk-nowfs | 3 | MATCH |
| pc-lk-othersha | 3 | 1 differ |
| pc-lk-pathcase | 3 | MATCH |
| pc-lk-pathdot | 3 | 1 differ |
| pc-lk-pathshort | 3 | MATCH |
| pc-lk-pathslash | 0 | 3 differ |
| pc-lk-refcase | 1 | MATCH |
| pc-lk-refdiff | 1 | 2 differ |
| pc-lk-scalar | 0 | MATCH |
| pc-lk-seq | 0 | MATCH |
| pc-lk-sha256 | 3 | 3 differ |
| pc-lk-short | 1 | 1 differ |
| pc-lk-staledep | 3 | MATCH |
| pc-lk-stalewf | 3 | MATCH |
| pc-lk-strids | 0 | MATCH |
| pc-lk-subkey | 0 | 3 differ |
| pc-lk-subrootkey | 0 | 3 differ |
| pc-lk-twodocs | 3 | MATCH |
| pc-lk-unreach | 3 | 1 differ |
| pc-lk-upkeys | 0 | MATCH |
| pc-lk-uppre | 3 | 3 differ |
| pc-lk-upsha | 3 | 1 differ |
| pc-lk-v1 | 1 | 2 differ |
| pc-lk-v10 | 0 | 3 differ |
| pc-lk-v100 | 0 | MATCH |
| pc-lk-v2 | 3 | MATCH |
| pc-lk-v4 | 0 | 3 differ |
| pc-lk-vjunk | 0 | 3 differ |
| pc-lk-vnone | 0 | MATCH |
| pc-lk-vnov | 0 | MATCH |
| pc-lk-vnum | 0 | MATCH |
| pc-lk-vplain | 3 | MATCH |
| pc-lk-vsp | 0 | MATCH |
| pc-lk-vup | 0 | MATCH |
| pc-lk-wfnull | 1 | 2 differ |
| pc-lk-wfsnull | 3 | MATCH |
| pc-lk-wfsseq | 0 | MATCH |
| pc-lk-wrongids | 3 | 1 differ |
| pc-lkctx | 4 | 2 differ |
| pc-lknora | 2 | 1 differ |
| pc-load1 | 24 | 11 differ |
| pc-load2 | 27 | 16 differ |
| pc-load3 | 20 | 14 differ |
| pc-load4 | 9 | 1 differ |
| pc-min-badaction | 3 | 3 differ |
| pc-min-coesetup | 6 | 2 differ |
| pc-min-ctrl | 2 | 2 differ |
| pc-min-flowaction | 2 | 2 differ |
| pc-min-lkdot | 2 | 1 differ |
| pc-min-lkform | 1 | 4 differ |
| pc-min-lknora | 1 | 1 differ |
| pc-min-lknosha | 3 | 3 differ |
| pc-min-lkshim | 2 | 1 differ |
| pc-min-lkunlisted | 2 | 3 differ |
| pc-min-nestbad | 3 | 3 differ |
| pc-min-nosha | 2 | 2 differ |
| pc-min-selfat | 1 | 1 differ |
| pc-min-selfcall | 2 | 1 differ |
| pc-min-selfcomp | 2 | 2 differ |
| pc-min-selfpre | 1 | 1 differ |
| pc-min-selfsetup | 3 | 3 differ |
| pc-min-selfws | 3 | 3 differ |
| pc-self | 34 | 43 differ |
| pc-selfi | 13 | 11 differ |
| pc-sem | 23 | 12 differ |

Notes on the table: a file that both sides refuse has 0 jobs and is a MATCH. `pc-load2`, `pc-load3` ran before commit E was rebuilt (the change was in `rootkey`, `dupkey`, `flowcolon`). `pc-self` was run once, before `calls.yml` moved to `pc-calls`; its fixture directory no longer has `calls.yml` and `mid.yml`.
The wave 1 markers `*.inws` (action path in the workspace) differ for each `$/` step: finding 5. `ctx.path`/`ok.path` (ref in the action path) differ by design: ADR 0093 keeps an action by commit.

## Checked and matching

- Lockfile: locked commit for root, sub-path, nested, local-composite, `$/` composite and onboarded callee actions; `github.action_ref` stays the ref as written; the planted median bug of commit B and its stricter linter do not run under the lock; an unlisted workflow in the same repo runs the head; a direct use without a pin (also under step `if: false`, job `if: false`, a plain SHA ref, a shim) stops the workflow on both sides; JSON, BOM + CRLF, anchor, second document, stale workflow, stale pin, owner case, ref case.
- `$/`: root action (`$/`, `$/.`), `$/a/../b`, `$/./a`, trailing slash, blanks around the value; `$a`, `$` and `"$\\a"` refused; job calls `$/.github/workflows/x.yml` nested, in a matrix, with outputs, under `if: false`, from a remote callee; refused forms (`@ref`, `..`, `//`, `/./`, wrong directory, missing file, letter case).
- Load failures: missing main/pre/post file, failing pre (exit 3) and post (exit 4), empty file, no `runs:`, no or empty `using`, `steps: []`, unknown root key, unknown `using` in a job step; job `if: false` with a bad action is skipped; a matrix with a bad action fails all legs; `if: failure()` dependents.
- `action.yml` reader (`pc-aread`, 54 action files): all equal except the flow-style `:` (finding 14) and the control characters (finding 15).

## Ruled out

- ADR 0194 documents: reachability of the commit from its ref, `owner_id`/`repo_id` values, the lockfile of a called repository, a bad pin or bad YAML makes the file unreadable. See `pc_c726.md`.
- Commit in upper-case hex (`pc-lk-upsha`, `pc-min-lknosha` `upper.yml`): GitHub fails with "Internal Server Error occurred while resolving"; lci runs it. Seen in 3 of 3 runs, but it looks like a GitHub fault, so not reported.
- Without `--isolate` the jobs share one work tree (ADR 0030): in `pc-self` `steps.yml` the job `removed` breaks later jobs. The `$/` results come from `pc-selfi` and `pc-min-selfws` (`--isolate`).
- `pc-self` `calls.yml` and the remote-call files of the first `pc-sem` push were refused on GitHub because the `actions.lock` of `fx/pc-lib2` then had a sub-path key; that form is finding 10. The library was fixed and the cases ran again.

## Not verified

- Windows and WSL. `workflow_dispatch` with a lockfile. Docker actions (no Docker here). Shims other than checkout under a lock. The text of a GitHub `startup_failure` (the API does not give it).

## Auxiliary GitHub branches

`fx/pc-lib1`, `fx/pc-lib2`, `fx/pc-lib3`, `fx/pc-lib4`. No tags. All other branches are `fx/<fixture>`.
