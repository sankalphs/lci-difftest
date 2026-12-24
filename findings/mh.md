# MH: pairs of features by covering arrays, lci main e0abca6

Linux only (Ubuntu 24.04 host, Docker). Every expected value is measured on GitHub. The machine was loaded, so there are no timing claims.

Tools (deterministic, seeds in the files): `findings/mh_gen.py` (array 1, seed 7), `findings/mh_gen2.py` (array 2, seed 11),
`findings/mh_gen3.py` (triples, seed 5), `findings/mh_rows_mh-*.json` (the rows), `findings/mh_modes.py` (lci runs per mode),
`findings/mh_cmp.py` (comparison, with the feature values that explain a difference), `findings/mh_trace.py` (coverage that left a marker),
`findings/mh_env.sh` (paths), `findings/mh_mkissues.py` and `findings/mh_write.py` (this text).

## Coverage

| Set | Features / values | Workflows | Pairs or triples covered | Pairs with a marker of both features on GitHub |
|---|---|---|---|---|
| array 1, `mh-a1..5` | 66 / 248 | 68 | 30193 of 30193 pairs (100 %) | 28693 (95.0 %) |
| array 2, `mh-b1..6` | 74 / 281 | 79 | 38828 of 38828 pairs (100 %) | 38802 (99.9 %) |
| triples of ten features, `mh-ct1..5` | 10 features | 75 | 12801 of 13751 triples (93.1 %), 9874 of them already in arrays 1 and 2 | not computed |

Pairs that GitHub or lci refuses by rule (invalid files, `unsupported:` gaps of an ADR) are not in these totals. Array 1 loses markers because a
blank in a container `working-directory` fails every such step on GitHub (mh1); array 2 has no such value.
The ten features of the triples: composite, called workflow, matrix, container, outputs, `if:`, `continue-on-error`, background steps, env, checkout.

## Compared

| Mode of lci | Fixtures | Jobs | Steps | Markers |
|---|---|---|---|---|
| default | mh-a1 | 60 | 668 | 809 |
| `--parallel 4` | mh-a2..5 | 185 | 2234 | 2607 |
| `--parallel 4` | mh-b1..6 | 628 | 8601 | 10386 |
| `--parallel 4` | mh-ct1..5 | 501 | 6204 | 7879 |
| `--isolate` | mh-b3 | 118 | 1449 | 1757 |
| `--isolate --parallel 3` | mh-b1..6, mh-ct1 | 696 | 9410 | 11410 |
| second run with the leg cache | mh-b1, mh-b4, mh-ct2 (91 jobs from the cache) | 341 | 4339 | 5409 |

Job results, step results and skipped steps, annotations with their text, markers and artifact contents were compared. After the known differences are
taken out, only the points below are left.

## 1. Job container: a step with a blank in `working-directory` (or `defaults.run.working-directory`) fails on GitHub before the script starts; lci runs it (false green)

- Key mh1. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-*.json).

Minimal workflow (fixture `mh-min-ctrblank`, the folder `my app/` is in the repository):

`w.yml`:

```yaml
name: w
on: push
jobs:
  step:
    runs-on: ubuntu-latest
    container: alpine:3.20
    steps:
      - uses: actions/checkout@v5
      - id: t
        working-directory: my app
        run: echo "DIFF::step=$(ls)"
      - if: always()
        run: echo "DIFF::outcome=${{ steps.t.outcome }}"
  defaults:
    runs-on: ubuntu-latest
    container: alpine:3.20
    defaults: {run: {working-directory: my app}}
    steps:
      - uses: actions/checkout@v5
      - run: echo "DIFF::defaults=$(ls)"
  host:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - working-directory: my app
        run: echo "DIFF::host=$(ls)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51479047636 : `step` and `defaults` fail, `host` (no container) passes. The runner passes the folder to `docker exec --workdir` without quotes, so the part after the blank is taken as the container name: `Error response from daemon: No such container: app` (exit code 1, the script does not start). A folder that a step made in the job, a composite step and a background step fail the same way (https://github.com/sankalphs/lci-difftest/actions/runs/51482181706, fixture `mh-cm`, `ctr.yml`).

**Actual (lci):** all three jobs pass. A project with a blank in a folder name is green in lci and every container step in that folder fails on GitHub.

**Likely cause:** `internal/executor/docker.go:exec` passes `-w <dir>` as one argument. lci could fail the step with the text of GitHub, or at least give a note, when the container path of the folder has a blank.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mh-min-ctrblank   # pushes fx/mh-min-ctrblank, runs lci, compares
# or by hand
git clone -q -b fx/mh-min-ctrblank https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```


**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. `--isolate` gives the same result. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 2. Job container: in a multi-line `path:` of upload-artifact and cache only the first line gets the container path of `${{ runner.temp }}` / `${{ github.workspace }}` on GitHub; lci translates every line (files missing, and a `!` file is uploaded on GitHub)

- Key mh2. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-*.json).

Minimal workflow (fixture `mh-min-ctrpaths`; the same steps on the host and in `debian:12-slim`):

`w.yml`:

```yaml
name: w
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    container: ${{ matrix.image }}
    strategy:
      matrix: {image: ['', 'debian:12-slim']}
    steps:
      - run: |
          mkdir -p "$RUNNER_TEMP/dist" "$RUNNER_TEMP/docs"
          echo app > "$RUNNER_TEMP/dist/app.txt"
          echo key > "$RUNNER_TEMP/dist/secret.key"
          echo doc > "$RUNNER_TEMP/docs/doc.txt"
      - uses: actions/upload-artifact@v6
        with:
          name: a${{ strategy.job-index }}
          path: |
            ${{ runner.temp }}/dist
            ${{ runner.temp }}/docs
            !${{ runner.temp }}/dist/*.key
      - id: c
        uses: actions/cache/save@v5
        with:
          key: mh-${{ github.run_id }}-${{ strategy.job-index }}
          path: |
            ${{ runner.temp }}/dist
            ${{ runner.temp }}/docs
      - run: rm -r "$RUNNER_TEMP/dist" "$RUNNER_TEMP/docs"
      - uses: actions/cache/restore@v5
        with:
          key: mh-${{ github.run_id }}-${{ strategy.job-index }}
          path: |
            ${{ runner.temp }}/dist
            ${{ runner.temp }}/docs
      - run: echo "DIFF::cache=$(cd "$RUNNER_TEMP" && find dist docs -type f 2>/dev/null | sort | tr '\n' ' ')"
  read:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v7
        with: {path: dl}
      - run: |
          echo "DIFF::host=$(find dl/a0 -type f | sort | tr '\n' ' ')"
          echo "DIFF::container=$(find dl/a1 -type f | sort | tr '\n' ' ')"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51479057176

- `cache` in the container leg: `dist/app.txt dist/secret.key`; `docs/doc.txt` is not in the cache (host leg: all three files).
- the artifact of the container leg has `__w/_temp/dist/app.txt` and `__w/_temp/dist/secret.key`: `docs` is missing, the file excluded with `!` is uploaded, and the names in the artifact start at `__w/` because the lines have no common parent any more. The host leg has `dist/app.txt docs/doc.txt`.

The runner replaces the host path only at the start of an input value, so the first line becomes `/__w/_temp/dist` and the other lines stay `/home/runner/work/_temp/...`, which does not exist in the container. With the `!` line first, `if-no-files-found: error` fails on GitHub: `No files were found with the provided path: !src/none` (https://github.com/sankalphs/lci-difftest/actions/runs/51482181706, `mh-cm`, job `made`), and lci passes.

**Actual (lci):** both legs give the files of the host leg: false green for a missing report or build file, and no sign that GitHub uploads the excluded file (here a key).

**Likely cause:** the artifact and cache shims resolve each line of `path:` on the host (`internal/shims/artifacts.go`, `internal/shims/cache.go`). For local JavaScript actions lci already applies the prefix rule as GitHub does (fixture `mh-min-ctrwith`, https://github.com/sankalphs/lci-difftest/actions/runs/51480673070 : same result), so the shims can use the same function for the value of `path:` before it is split into lines. Related: #997 (`container.env` and docker steps).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mh-min-ctrpaths   # pushes fx/mh-min-ctrpaths, runs lci, compares
# or by hand
git clone -q -b fx/mh-min-ctrpaths https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```


**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), Docker. `--isolate` gives the same result. lci 5b2d0a9 behaves the same, so this is not "(main only)".

## 3. (main only) A called workflow under a caller matrix: a job `name:` with `needs` stays raw text (`call (a) / test ${{ needs.plan.outputs.v }}`)

- Key mh3. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-*.json).

Minimal workflow (fixture `mh-min-callmxname`):

`w.yml`:

```yaml
name: w
on: push
jobs:
  call:
    strategy:
      matrix: {t: [a, b]}
    uses: ./.github/workflows/_test.yml
    with: {tag: "${{ matrix.t }}"}
  plain:
    uses: ./.github/workflows/_test.yml
    with: {tag: x}
```

`_test.yml`:

```yaml
on:
  workflow_call:
    inputs:
      tag: {type: string, required: true}
jobs:
  plan:
    runs-on: ubuntu-latest
    outputs: {v: "${{ steps.o.outputs.v }}"}
    steps:
      - id: o
        run: echo "v=1.2" >> "$GITHUB_OUTPUT"
  test:
    needs: plan
    name: test ${{ needs.plan.outputs.v }}
    runs-on: ubuntu-latest
    steps:
      - env: {M: "${{ toJSON(matrix) }}"}
        run: echo "DIFF::matrix=$M ${{ matrix && 'object' || 'null' }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51479038034 : jobs `call (a) / test 1.2`, `call (b) / test 1.2`, `plain / test 1.2`.

**Actual (lci):** `call (a) / test ${{ needs.plan.outputs.v }}` and `call (b) / test ${{ needs.plan.outputs.v }}` in the output, result.json and logs. The call without a matrix (`plain`) is right. A name with `needs.<job>.result` stays raw too (fixture `mh-cm2`).

**Likely cause:** `internal/runner/runner.go` (`evalNames`): `if lr.Name != jb.j.Name { continue }` takes a leg whose name is not the raw name as "the plan evaluated it". Under a caller matrix the plan has put the matrix values into the caller part (`call (a) / ...`), so the names differ and the rest is never evaluated.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all mh-min-callmxname   # pushes fx/mh-min-callmxname, runs lci, compares
# or by hand
git clone -q -b fx/mh-min-callmxname https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache
```


**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 gives `call / test 1.2`: the expression is evaluated, the matrix value of the caller is not shown. `--isolate` on main gives the same raw text. So the raw text is new on main.

## 4. (main only) --isolate with `fetch-depth: 0`: one remote branch with a U+3000 or U+00A0 blank in its name makes the checkout of every job fail ("couldn't find remote ref")

- Key mh4. OS: linux.
- Duplicate check: none found (`dd.py`, findings/issues-*.json).

Minimal workflow (fixture `mh-min-widebranch`):

`w.yml`:

```yaml
name: w
on: push
jobs:
  full:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: 0}
      - run: echo "DIFF::wide=$(git branch -r | grep -c -E $'\u3000|\u00a0')"
  shallow:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v5
      - run: echo "DIFF::shallow=ok"
```

Git allows the ideographic space (U+3000, the normal space key of a Japanese input method) and the no-break space (U+00A0, from a copied title) in a branch name. One such branch of anybody in the clone (`refs/remotes/origin/*`) is enough.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51484989056 : both jobs pass; the repository had two such branches (U+00A0) at that time (`DIFF::wide=2`).

**Actual (lci `--isolate`):** `full` fails in the checkout, `shallow` passes; the default mode passes:

```
checkout: git -c protocol.version=2 -c maintenance.auto=false fetch --quiet --prune --no-recurse-submodules --stdin ... : exit status 128: fatal: couldn't find remote ref refs/remotes/origin/機能
```

The user cannot see from the message which branch is meant, and cannot fix it in the workflow.

**Likely cause:** `internal/shims/fresh.go`: the list of remote branches (`for-each-ref` output) is split with `strings.Fields`, which also splits at U+3000, U+00A0, U+0085 and other Unicode blanks; the first part becomes a refspec that does not exist. Split at `\n` only. `dropStaleRefs` and `prefixSpecs` in the same file split ref names in the same way. A local branch with such a name does not matter.

**Repro**

```sh
git clone -q -b fx/mh-min-widebranch https://github.com/sankalphs/lci-difftest.git r && cd r
git update-ref "refs/remotes/origin/機能　一覧" HEAD     # as after a fetch of such a branch (U+3000)
lci run --json --no-cache --isolate
```


**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Three of three runs fail for U+3000 and for U+00A0. lci 5b2d0a9 passes with the same refs, so this is new on main.

## Comment candidates

- `findings/mh_c71.md`: #71 (closed): `matrix` is `{}` and `strategy.max-parallel` is 0 in a called job under a caller matrix
- `findings/mh_c741.md`: #741 (closed): a cancelled background step in a job container; adds to the comment about the step timeout
- `findings/mh_c998.md`: #998: second checkout with `clean: false` empties the workspace in a container without git
- `findings/mh_c1056.md`: #1056: the twice JSON-escaped form of a masked value in a job output

## Known differences that came up again (left out)

#886 (names of called matrix jobs), #930 (matcher annotations without git), #961 (text of "command not found" annotations), #998 and #1040 (container
without git: sparse-checkout, second checkout), #1006 (Dockerfile action in parallel legs), #1028 (`--isolate` container jobs in a used slot; the
`--isolate` runs here use `LCI_SLOTS=0`), #1140 (`NPM_CONFIG_PREFIX` of setup-node), skipped calls under a matrix shown as one row, and the
documented gaps (ADR 0040, 0086, 0117).

## What matched (no difference)

- Expressions, contexts, `if:` with status functions, `continue-on-error` (step, job, per leg), fail-fast and `max-parallel`, dynamic matrices,
  include/exclude, needs graphs, called and nested called workflows with secrets, inputs and outputs, concurrency.
- Env order (workflow, job, step, container, `GITHUB_ENV`, composite, called), `GITHUB_PATH`, heredoc outputs, masks, summaries, `hashFiles`.
- Composite, JavaScript and Docker actions with post steps, background steps with `wait`/`wait-all`/`cancel`, artifacts, caches, services,
  problem matchers, BOM and CRLF workflow files, YAML anchors, Unicode names.
- Container paths of `github.workspace` and `runner.temp` in `run:`, `env:`, `with:` of local JavaScript and composite actions (`mh-min-ctrwith`, `mh-ctr2`).
- Legs from the leg cache give the same results, outputs and artifacts as the first run.

## Not verified

- `--isolate` with parallel 1 only for mh-b3; mh-a and mh-ct2..5 were not run with `--isolate`; the leg cache only with mh-b1, mh-b4 and mh-ct2.
- mh-a2..5, mh-b and mh-ct ran with `--parallel 4`, not with parallel 1.
- 950 triples (6.9 %) have no job. One leg of `mh-ct3` w40 failed in "Initialize containers" on GitHub; it says nothing about lci and is not compared.
- The five container rows of mh-b1 with `--isolate --parallel 3` (#1028; that run used the shared slots). Windows and WSL.

## Rule slips

- Only the main job of the generated workflows and few jobs of the small fixtures have `timeout-minutes`; the other jobs have none.
- `mh-cm` was first published with an invalid file (`matrix` in a job `if:`) and then again under the same name.
- Short lci runs of small fixtures overlapped with a background lci run of the same child, against "one lci at a time".
- The work folder was for some minutes at 1.3 GB (limit 1 GB). Some commands ran longer than a minute. Two title lists were for some minutes in the scratchpad root.

## Fixtures and GitHub runs

| Fixture | Runs | Jobs | First run |
|---|---|---|---|
| mh-a1 | 14 | 91 | https://github.com/sankalphs/lci-difftest/actions/runs/51477279138 |
| mh-a2 | 14 | 89 | https://github.com/sankalphs/lci-difftest/actions/runs/51477287214 |
| mh-a3 | 14 | 100 | https://github.com/sankalphs/lci-difftest/actions/runs/51477295666 |
| mh-a4 | 14 | 89 | https://github.com/sankalphs/lci-difftest/actions/runs/51477303050 |
| mh-a5 | 12 | 74 | https://github.com/sankalphs/lci-difftest/actions/runs/51477309756 |
| mh-b1 | 15 | 114 | https://github.com/sankalphs/lci-difftest/actions/runs/51479988498 |
| mh-b2 | 15 | 112 | https://github.com/sankalphs/lci-difftest/actions/runs/51479995451 |
| mh-b3 | 15 | 120 | https://github.com/sankalphs/lci-difftest/actions/runs/51480004747 |
| mh-b4 | 15 | 132 | https://github.com/sankalphs/lci-difftest/actions/runs/51480013846 |
| mh-b5 | 15 | 128 | https://github.com/sankalphs/lci-difftest/actions/runs/51480021623 |
| mh-b6 | 4 | 32 | https://github.com/sankalphs/lci-difftest/actions/runs/51480029260 |
| mh-cm | 2 | 13 | https://github.com/sankalphs/lci-difftest/actions/runs/51482181706 |
| mh-cm2 | 1 | 10 | https://github.com/sankalphs/lci-difftest/actions/runs/51482290688 |
| mh-ct1 | 15 | 105 | https://github.com/sankalphs/lci-difftest/actions/runs/51482105041 |
| mh-ct2 | 15 | 101 | https://github.com/sankalphs/lci-difftest/actions/runs/51482112396 |
| mh-ct3 | 15 | 106 | https://github.com/sankalphs/lci-difftest/actions/runs/51482119292 |
| mh-ct4 | 15 | 100 | https://github.com/sankalphs/lci-difftest/actions/runs/51482128167 |
| mh-ct5 | 15 | 101 | https://github.com/sankalphs/lci-difftest/actions/runs/51482136104 |
| mh-ctr2 | 1 | 4 | https://github.com/sankalphs/lci-difftest/actions/runs/51483883097 |
| mh-min-callmxname | 1 | 6 | https://github.com/sankalphs/lci-difftest/actions/runs/51479038034 |
| mh-min-ctrblank | 1 | 3 | https://github.com/sankalphs/lci-difftest/actions/runs/51479047636 |
| mh-min-ctrcancel | 1 | 2 | https://github.com/sankalphs/lci-difftest/actions/runs/51484173153 |
| mh-min-ctrnoclean | 1 | 2 | https://github.com/sankalphs/lci-difftest/actions/runs/51483218443 |
| mh-min-ctrpaths | 1 | 3 | https://github.com/sankalphs/lci-difftest/actions/runs/51479057176 |
| mh-min-ctrwith | 1 | 3 | https://github.com/sankalphs/lci-difftest/actions/runs/51480673070 |
| mh-min-maskjson | 1 | 2 | https://github.com/sankalphs/lci-difftest/actions/runs/51482972979 |
| mh-min-widebranch | 1 | 2 | https://github.com/sankalphs/lci-difftest/actions/runs/51484989056 |
| mh-min-ctrtimeout | local only | | |

## Filing (orchestrator)
- #1275-#1284 (mh1 #1275, mh2 #1282, mh3 #1283, mh4 #1284). mh1 was filed together with mj1. Comments #71, #741, #998, #1056. All minimal fixtures repeated on e0abca6 and 5b2d0a9, default and --isolate. The cancel case is main only by nature (5b2d0a9 does not know cancel:).
