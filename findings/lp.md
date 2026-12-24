# LP: does batch 13 break something?

sankalphs/lci pull request #1444 (`batch/13`, 8d724e65) next to main e0abca6 and the older 5b2d0a9, one Linux host
(Ubuntu 24.04), 2026-12-24. Problems are here and in `lp_problems.json`; two faults that e0abca6 has too are in
`issues-lp.json` (lp1: key order of `toJSON(<context>)`; lp2: replies of the results service).

Short answer: one regression that can turn a result (lp-p1, a `wait:` step with an expression in its `name:`), one new
wrong name (lp-p4), four fixes with a rest (lp-p2, lp-p3, lp-p5, lp-p6). No other case was found where batch/13 is worse than
e0abca6 (1703 fixtures with `--isolate`, 1110 in the default mode).

## The 35 fixes

| issue | commit (merge) | verdict | attacked with; what is left |
|---|---|---|---|
| #859 | c30d8516 | fixed completely | steps without id at `wait-all`, `parallel`, end of job (`lp-bg`) |
| #860 | 35b141d4 | fixed completely | corpus `pb-*`; every refused form of the issue |
| #861 | 3b7e0494 | fixed completely | id in another case gives no wait and no `steps` entry, as the ADR says |
| #862 | 5c5f240a | **fixed with a new problem** | lp-p1: an evaluated `name:` overwrites `steps.<id>` |
| #863 | 478a1942 | fixed completely | `lp-bg` |
| #864 | 56fe4b98 | fixed completely | cancel + wait lists, wait twice, cancel of a finished step |
| #865 | db014458 | fixed completely | order of `[b, a]`, second wait, PATH moves (`lp-bg`, `pq-min-pathmove`) |
| #886 | 4f0fe9df | **fixed with a new problem (low)** | lp-p4: skipped legs. Names of all legs that run are equal to GitHub (`lp-callnames`: null, `""`, 1.10, objects, lists, 100 characters, nested call) |
| #887 | ec9a23c5 | fixed completely | 12 more forms (`lp-cmnest`): nested, workflow level, `if: false`, matrix: 12 of 12 as GitHub |
| #888 | ffb452cd | fixed completely | 17 forms; `fetch-tags: true` with v4 to v6.0.1 fails at depth 1 and passes at depth 0, also on GitHub (`lp-fetchtags`). A SHA pin of v4 keeps the tag object: open #1253 |
| #893 | 6fd60f88 | fixed completely | v3 to v7, `recursive`, `persist-credentials: false`, `path:`, failed job; no token stays on disk. Container job: open #1243 |
| #913 | 2527567d | fixed completely | short circuit, nested to depth 24, no slow case |
| #914 | abd200a4 | fixed completely | outputs of a call, also of a failed call (`lp-srv`) |
| #915 | 96cdc710 | fixed completely | `lp-srv` |
| #916 | 662c43f5 | fixed completely | matrix and `if:` from loose JSON |
| #926 | 345b88a4 | fixed completely | node action, docker action, container job, `exec 2>&1`, remove and add between lines (`lp-streams`, `lp-ann`): equal |
| #927 | 540f6952 | **fixed in part (low)** | all value checks; lp-p6: patterns that .NET refuses |
| #928 | b1f3315a | fixed completely | UTF-16 file (`lp-ann`), corpus `ph-enc` |
| #929 | c7c2478c | fixed completely | 18 tags of setup-node, setup-go, setup-java (`lp-mtags`): annotations equal. Not tried: setup-dotnet, setup-rust-toolchain. A SHA pin counts as the newest tag (#1253) |
| #935 | ba02a4f3 | fixed completely | matrix, background, composite, `--parallel 2`, post steps. A job container cannot reach the service (ADR 0200 says so) |
| #936 | ee6098c6 | fixed completely | all 8 methods round trip (`lp-proto`). Replies that differ in JSON too: lp2 |
| #937 | 14b0ce76 | fixed completely | 18 forms (`lp-range`). Trivial rest: `bytes= 0-3` and `Bytes=0-3` give 200 (GitHub 206); a 416 has no XML body |
| #947 | 463021a5 | **fixed in part** | loop, timeout and cancel are right; 26 of 28 patterns equal; lp-p2: below a selected directory |
| #948 | 8d724e65 | **fixed in part (low)** | lp-p5: artifact without files |
| #966 | 2a19cb90 | fixed completely | 11 git configurations; runs ended by SIGINT and SIGKILL while a step edits, adds, renames and hides files |
| #980 | e02e977e | fixed completely | `lp-ann` |
| #981 | bf99cf60 | fixed completely | `lp-ann`, long lines |
| #1053 | f522ecd1 | fixed completely | inherit, nested, named, optional and missing secret; a real `vars.X` still gives its gap |
| #1054 | 547cbd24 | fixed completely | inherit, nested, renamed secret; an output with a secret that the job reads is still dropped |
| #1055 | 9b760947 | fixed completely | link, file, other owner, 0777, private or linked TMPDIR, blank in the path, `--hosted`, containers with uid 1001 and 1002 (the read by a second user was not run: needs sudo) |
| #1071 | ce31fee9 | fixed completely | pre-commit, `commit -a`, amend, commit-msg, post-commit, pre-push, `rebase --exec`, alias, worktree |
| #1072 | d605f1ef | fixed completely | the same with `--isolate` |
| #1073 | e3102ff0 | fixed completely as claimed | old hook + new lci, and `env -i`, still loop: both are in ADR 0199. A pre-commit hook written by hand that calls `lci run` loops too (case 1073-c1) |
| #1074 | 08e395f5 | **fixed in part** | about 45 changes, undo commands work in order; lp-p3: branch without a commit |
| #1076 | 5b0389ea | fixed completely | SIGHUP, SIGKILL, nohup, link, mode 600, blocked cache, 9 orders of overlapping and killed runs, old and new version mixed. Two runs without a kill still leave `bot`: open #1117. A kill of e0abca6 cannot be repaired (no journal) |

## Cases that turned to `fixed` without being named in the pull request

| case | really solved? | commit | what is left on batch/13 |
|---|---|---|---|
| #908-c1 | only this case | 40ea2576 (#886) | The names differ now, the cause is there: a called or a top-level job with two legs of one name (`name: t ${{ inputs.n }}`, values null and `""`) gives `--failed` exit 0 with the failed leg `success:cached`. #908 stays open |
| #972 | yes | 9f77e746 (#865) | - |
| #1063 | in part | 666e0c14 (#1076) | SIGHUP leaves nothing. SIGKILL leaves both containers and the next run fails with `port is already allocated`. A second Ctrl-C after 0.15 to 0.3 s still leaves the network (2 of 4; e0abca6 1 of 4) |
| #1094 | in part | 666e0c14 (#1076) | SIGHUP ends the server. After SIGKILL (also SIGHUP, then SIGKILL 0.3 s later) the server lives and the next run with the broken server is **green**, both modes, no warning: the false green stays |
| #1095 | no, only the path moved | 0963e22c (#1055) | The workspace is `<temp>/lci-u<uid>/lci-slots/...`, still below the temp folder; `require()` still finds `<temp>/node_modules` (green, GitHub red). The case only looks for the folder `<temp>/lci-slots` |
| #1096 | yes | 0963e22c (#1055) | Each uid has its own folder. When somebody else owns `lci-u<uid>`, the path is random again. Two real users not run |
| #1114 | yes | 0963e22c (#1055) | A folder of another owner is not used, neither `lci-slots` nor `lci-u<uid>`; a link or a file neither |
| #1265, #1265-c1 | yes | f800a6fe (#966) | v5, v6 with depth 0, `path:`, artifact jobs with one workspace path: the committed file is tested |
| #1313 | in part | 93eb9ee5 (#916) | Only the leg name `num (0)`. In the same fixture `-0 && 'x'`, `-0 \|\| -0`, `format('{0}', -0 && 'x')`, `'' \|\| -0` and `-0.0 && 1` still give `0` (GitHub `-0`) |
| #1111 | in part | 93c5c2e3 (#948) | A named pipe fails the step at once (GitHub: after 120 s, the same result). A link to an endless device still hangs: `timeout-minutes: 1` did not end it, killed after 75 s |

## Regression sweep: `--isolate`, all stored fixtures

1703 fixtures of the corpus (all with a stored e0abca6 result and a GitHub log), batch/13 next to the stored e0abca6 result and
GitHub. When a fixture differs, e0abca6 and batch/13 ran again, one after the other; a difference counts only when both runs
of batch/13 have it. 2 fixtures were not run (too many jobs for the time limit of the driver).

| result | fixtures |
|---|---|
| no difference from the stored e0abca6 result | 1437 |
| differs from the stored result, but not from a new run of e0abca6, or not in both runs | 66 |
| differs, neutral: only the path of the private folder (#1055) or a run id in a message | about 90 |
| differs, better: nearer to GitHub | about 108 |
| differs, worse: wrong result of a job or step | **0** |
| worse in a name or a text (lp-p4 and messages of matchers) | see below |
| not run | 2 |

Better, by commit:

| commit | fixtures |
|---|---|
| 40ea2576 (#886) | about 55, all with a matrix leg of a called workflow (`mq-g07` to `mq-g38`, `sv-*`, `zq-call-*`, `qd-out*`, `xp-min-*`, `i-reuse-*`) |
| 93eb9ee5, #913, #915, #916 (server JSON, short circuit) | `pi-json`, `pi-lazy`, `pi-min-eager`, `pi-min-srvjson`, `pi-min-negzero`, `pi-min-withjson`, `pg-min-srvcomment`, `qo-*`, `rn-negz`, `rn-vals`, `mn-min-negzero`, `nk-min-trailcomma`, `na-s2` |
| #914 | `pi-min-callout`, `pf-min-callout`, `pf-sinks` (also #1054), `nx-min-callfailout` |
| #1053 | `pf-min-varsgap`, `nx-sec`, `se-sec` (false gap gone) |
| f800a6fe (#966) | `po-min-slotmtime`, `po-min-slotperl`, `mu-min-bumpmake` (red as on GitHub: #1265) |
| #887 | `pe-cmcall`, `pe-min-cmcall` |
| #859 to #864 | `pb-min-accept`, `pb-min-noid`, `pb-min-parbg`, `pb-min-ctlid`, `pb-min-skipped` |
| #926 to #928 | `ph-min-streams`, `ph-min-badmatch`, `ph-min-utf16match`, `ph-enc`, `ra-mfile`, `va-match` |
| #893 | `rt-co2-iso` |
| #947 | `mj-min-hashname`, `mj-min-hashbytes` (one entry of the glob, not two) |
| #948 | `pm-min-socket` |
| #1055 | `pu-min-rtemp` |

Rows that batch/13 has and e0abca6 has not, each looked at:

- `mq-g21`: a skipped matrix job of a call is `pack / last (x)`, `pack / last (y)`; GitHub has one `pack / last`: lp-p4.
- `ph-enc`, `ra-mfile`, `va-match`, `ph-min-badmatch`: the step fails now as on GitHub, but the message has no `line N, position M` (for
  example "Additional text encountered after finished reading JSON content: x. Path '', line 1, position 113."). Neutral.
- `pi-json`, `sj-tmx2`, `sv-lit`: GitHub fails the job without a step; lci lists the failed job with other words. Neutral.
- `na-r1`, `sv-dflt`, `sv-str`: the leg has GitHub's name now, so its older differences are compared for the first time (`"5"` and `5`,
  `"-0"` and `"0"`, `'[]'` and `'null'`): the values are the same in e0abca6.
- `mq-g18`: a leg cancelled by its concurrency group in e0abca6 only: order of the legs, chance.
- `nd-min-cachehome`: exit code 127 in place of 126 after the known failure of the restore. Neutral.
- `wx-v7-native`: time limit of the driver while a tool was downloaded; passes in 29 s when run again.

## Regression sweep: default (shared) mode, sample

1110 fixtures (of the 1464 that need less than 4 s, in random order until the time was over), each with a first and a second
`lci run` in one clone, so the results of the second run come from the stored legs where lci stores them.

| result | fixtures |
|---|---|
| no difference from the stored e0abca6 result | 1030 |
| differs from the stored result only | 7 |
| differs, better | 66 |
| better, with a new row | 7, the neutral ones above: `ph-min-badmatch`, `va-match`, `pi-json`, `pi-min-srvjson`, `sv-dflt`, `sv-str`, `ni-call10` (`mq-g21` is with the better ones, its leg names are lp-p4) |
| differs, worse: wrong result of a job or step | **0** |

The warnings of #1074 came in 9 of the 1110 fixtures (`h-git`, `mc-min-benchbase`, `md-slot`, `mu-min-autocrlf`, `mu-min-autocrlf2`,
`mv-min-commitloop`, `ne-min-husky`, `pe-slot`, `pv-min-filter`), each time for a real change of a step. No false warning.


## Two versions and two fixes together

- A run of e0abca6 continued by batch/13 and back (`lci run`, `--failed`, `--rerun <id>`, shared and isolated, matrix, called
  workflow, artifacts): never a wrong pass. The first run after a change of the version starts every job again; an old
  record is read. The old `<temp>/lci-slots` stays on the disk (ADR 0209 says so).
- Home files after a kill, next to other running lci: right in 6 of 6 orders with a kill of batch/13.
- Hook of git + push in a step + `--isolate`: one run. Matchers on both streams in node, docker and container steps: equal
  to GitHub.
- Job timeout while a step runs: `always()` steps with upload, cache save and download still work (they use the context
  now). Fail-fast with `--parallel 2`, 3 times: the same as e0abca6.
- JSON: `run`, `plan`, `status`, `list`, `trace`, `cache info`, `doctor`, `hook install|uninstall` of 7 fixtures are valid
  against `lci schema`. README and ADR 0204 promise a warning for each change of HEAD: see lp-p3.

## Not verified

- A second real user on one machine (needs sudo): only folders of a foreign owner were tried.
- Windows and macOS; `lci push`; `git bisect run` with the hook; `--hosted` with more than two simple runs.
- setup-dotnet and setup-rust-toolchain for #929; #929 for go v2.0.1 (GitHub had a 403 on its download).
- #1055 by its own case (needs sudo). Default mode: 354 of the 1464 short fixtures and all long ones did not run.
- The exact cause of #1063 (second Ctrl-C) was not traced; `internal/executor/docker.go` has no change in the batch.

## Problems, in order of severity

### lp-p1: After #862: a `wait:`/`cancel:` step whose `name:` has an expression overwrites `steps.<id>` of the background step (`name: build ${{ matrix.x }}` with `id: build`): a failed step reads as `success` and its `if:` is skipped

Kind: regression, belongs to #862.

Fixture `lp-min-ctlname`:

```yaml
name: lp-min-ctlname
on: push
permissions: {contents: read}
jobs:
  j:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    strategy: {matrix: {os: [linux]}}
    steps:
      - {id: build, background: true, continue-on-error: true, run: 'echo "log=build.log" >> "$GITHUB_OUTPUT"; exit 3'}
      - run: echo "other work"
      - {name: 'build ${{ matrix.none }}', wait: build}
      - run: echo "DIFF::outcome=${{ steps.build.outcome }}"
      - if: steps.build.outcome == 'failure'
        run: echo "DIFF::report=the build failed, see ${{ steps.build.outputs.log }}"
      - {id: test, background: true, continue-on-error: true, run: 'exit 4'}
      - {name: 'test', wait: test}
      - {id: lint, background: true, continue-on-error: true, run: 'exit 5'}
      - {name: "${{ 'lint' }}", wait: lint}
      - {id: x, background: true, continue-on-error: true, run: 'exit 6'}
      - {name: 'x ${{ matrix.os }}', wait: x}
      - run: echo "DIFF::t=${{ steps.test.outcome }} l=${{ steps.lint.outcome }} x=${{ steps.x.outcome }}"
      - env: {S: '${{ toJSON(steps) }}'}
        run: echo "DIFF::keys=$(echo "$S" | jq -c 'keys')"
```

**GitHub:** https://github.com/sankalphs/lci-difftest/actions/runs/51569991377: `outcome=failure`, `report=the build failed, see build.log`, `x=failure`. The key that a control step gets in `steps` is its name **before** evaluation: `format('build {0}', matrix.none)`. Only a name without an expression (`test`) or with a literal one (`${{ 'lint' }}`) is equal to an id and takes its place.

**batch/13:** `outcome=success`; the step with `if: steps.build.outcome == 'failure'` is skipped. The name is evaluated first (`build`), so the control step takes the place of the background step `build`. In a matrix job the same happens in the leg whose value makes the name equal to an id.

**main e0abca6:** `outcome=failure`, the report step runs, as on GitHub (`test` and `lint` differ there, which #862 fixes).

**Files:** `internal/runner/leg.go:397` calls `lr.setControlContext(ps.Name, sr)` with the evaluated name; `setControlContext` is at `leg.go:541`.

**Proposal:** take the name as the server sends it: the text, or for a name with an expression the form `format('build {0}', matrix.none)`, not evaluated. The smallest repair: when the `name:` has an expression that is not a string literal, do not write into an entry that a step `id:` already has.

**Repro**

```sh
git clone -q --single-branch -b fx/lp-min-ctlname https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lp-min-ctlname
lci run --json --os-policy strict --no-cache --isolate > ../out.json
grep -rhoE '^DIFF::.*' .git/lci/runs
```

**Versions:** batch/13 (8d724e65), Linux (Ubuntu 24.04), next to main e0abca6. 5b2d0a9 refuses `wait:`.

### lp-p2: After #947: the cache glob still does not look below a selected directory, so a linked package's `node_modules` (`packages/app/**/node_modules`) or a linked folder (`.cache/**`) is restored without its files, with `cache-hit` `true` (false red)

Kind: incomplete, belongs to #947.

The loop of #947 is gone, but ADR 0206 says "The archive holds all of that directory, and lci already dropped the paths inside it". That is not so when the path below goes through a link: tar stores the link, and the files behind it only when the glob names them. `@actions/glob` goes on below a match (it follows links) and names them.

Fixture `lp-min-linkbelow`:

```yaml
name: lp-min-linkbelow
on: push
permissions: {contents: read}
jobs:
  j:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: app uses the workspace package lib, linked as npm and pnpm do it
        run: |
          mkdir -p packages/app/node_modules/dep packages/lib/node_modules/left data/store
          echo d > packages/app/node_modules/dep/i.js; echo l > packages/lib/node_modules/left/i.js; echo b > data/store/big.bin
          ln -s ../../lib packages/app/node_modules/lib; ln -s data/store .cache
      - uses: actions/cache/save@v5
        with: {key: 'lp-app-${{ github.run_id }}', path: 'packages/app/**/node_modules'}
      - uses: actions/cache/save@v5
        with: {key: 'lp-link-${{ github.run_id }}', path: '.cache/**'}
      - run: rm -rf packages/app/node_modules packages/lib/node_modules .cache data/store/big.bin
      - {id: a, uses: actions/cache/restore@v5, with: {key: 'lp-app-${{ github.run_id }}', path: 'packages/app/**/node_modules'}}
      - {id: b, uses: actions/cache/restore@v5, with: {key: 'lp-link-${{ github.run_id }}', path: '.cache/**'}}
      - run: |
          echo "DIFF::hit=${{ steps.a.outputs.cache-hit }} ${{ steps.b.outputs.cache-hit }}"
          echo "DIFF::files=$(find packages data -type f | LC_ALL=C sort | tr '\n' ' ')"
          test -f packages/app/node_modules/lib/node_modules/left/i.js
          test -f .cache/big.bin
```

**GitHub:** https://github.com/sankalphs/lci-difftest/actions/runs/51570387106: green, `hit=true true`, `files=data/store/big.bin packages/app/node_modules/dep/i.js packages/lib/node_modules/left/i.js`.

**batch/13:** `hit=true true`, `files=packages/app/node_modules/dep/i.js`; the last step fails with exit code 1. main e0abca6 and 5b2d0a9 do the same, so this is what is left of the issue, not a regression.

**Files:** `internal/shims/cache.go:resolveCachePaths`, `if d.IsDir() { return fs.SkipDir }` for a selected directory.

**Proposal:** do not stop at a selected directory when the line can match below it (`mayLead`); keep a path below a selected directory only when a link lies between the two, or let the archive writer drop the paths that it has already. The loop check of `walkFollow` still ends the walk.

**Repro**

```sh
git clone -q --single-branch -b fx/lp-min-linkbelow https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lp-min-linkbelow
lci run --json --os-policy strict --no-cache --isolate > ../out.json
grep -rhoE '^DIFF::.*' .git/lci/runs
```

**Versions:** batch/13 (8d724e65), Linux (Ubuntu 24.04), next to main e0abca6.

### lp-p3: After #1074: `git checkout --orphan gh-pages` of a step leaves the repository on a branch without a commit and lci gives no warning, although README and ADR 0204 say that `result.warnings` names each change of HEAD

Kind: incomplete, belongs to #1074.

Minimal workflow (the usual gh-pages deploy that fails before its commit):

```yaml
on: push
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          git checkout -q --orphan gh-pages
          test -f missing/index.html
```

**GitHub:** no counterpart: the clone is gone after the job. This is only about the state of the user's repository.

**batch/13:** exit 1, `result.warnings` is `[]`. `git status` of the user says `No commits yet on gh-pages`, every file is a new file, and the next `git commit` makes a root commit. The same with a step that passes, with `git switch --orphan x` and `git symbolic-ref HEAD refs/heads/none`. With one commit on the new branch the warnings are right.

**main e0abca6:** the same state, no warning.

**Files:** `internal/cli/repochange.go`: `readRepoState` reads HEAD with `git rev-parse HEAD --symbolic-full-name HEAD`, which fails on an unborn branch, and `repoChanges` stops at `case before.head == "" || after.head == ""` ("Nothing to go back to, or git does not answer").

**Proposal:** when `rev-parse` fails, ask `git symbolic-ref -q HEAD`, and add a line: `repository: HEAD is on branch gh-pages, which has no commit, was on branch main; undo: git symbolic-ref HEAD refs/heads/main`. This command keeps every file and the index (tried by hand with an unfinished edit: `git status` is as before the run).

**Repro**

```sh
git init -q -b main r && cd r && mkdir -p .github/workflows && echo 1 > a.txt
git config user.name me && git config user.email me@example.invalid
git remote add origin https://github.com/sankalphs/lci-difftest.git
cat > .github/workflows/w.yml <<'E'
on: push
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          git checkout -q --orphan gh-pages
          test -f missing/index.html
E
git add . && git commit -qm c
lci run --json --no-cache > ../out.json; jq -c .result.warnings ../out.json     # []
git status -sb                                                                  # ## No commits yet on gh-pages
```

**Versions:** batch/13 (8d724e65), Linux (Ubuntu 24.04), next to main e0abca6.

### lp-p4: After #886 (low): a skipped matrix job of a called workflow is listed as `build / docs (en)` and `build / docs (de)`; GitHub has one skipped job `build / docs`

Kind: new-problem, belongs to #886.

Fixture `lp-min-skipcall` (`callee.yml`, called by a job `build`):

```yaml
on: workflow_call
jobs:
  changes:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    outputs: {docs: 'false'}
    steps: [{run: 'true'}]
  docs:
    needs: changes
    if: needs.changes.outputs.docs == 'true'
    runs-on: ubuntu-latest
    timeout-minutes: 3
    strategy: {matrix: {lang: [en, de]}}
    steps: [{run: 'true'}]
  static:
    if: github.event_name == 'release'
    runs-on: ubuntu-latest
    timeout-minutes: 3
    strategy: {matrix: {lang: [en, de]}}
    steps: [{run: 'true'}]
```

**GitHub:** https://github.com/sankalphs/lci-difftest/actions/runs/51573173246: `build / changes` (success), `build / docs` (skipped), `build / static` (skipped).

**batch/13:** `result.jobs[].legs[].name` for `docs` is `build / docs (en)` and `build / docs (de)`. The plan-time skip (`static`) and matrix jobs that are not in a call are right.

**main e0abca6:** two legs that are both named `build / docs`: GitHub's name, but twice (#1421 has the double entry). 5b2d0a9 gives the same names as batch/13. So a comparison of the names with GitHub, or a list of required checks, was right by name before and is wrong now.

**Files:** `internal/planner/matrix.go:787` (`lateName`) and `internal/runner/runner.go:893`: the matrix values are added before the `if:` of the job is known.

**Proposal:** when the whole job is skipped (its `if:` is false or a needed job failed), take the values off again, as for a job that is not in a call. One leg instead of two is #1421.

**Repro**

```sh
git clone -q --single-branch -b fx/lp-min-skipcall https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lp-min-skipcall
lci run --json --os-policy strict --no-cache --isolate > ../out.json
jq -r '.result.jobs[].legs[]? | [.name, .status] | @tsv' ../out.json
```

**Versions:** batch/13 (8d724e65), Linux (Ubuntu 24.04), next to main e0abca6.

### lp-p5: After #948 (low): an artifact whose only file is a named pipe is uploaded, but `download-artifact` without a name makes no folder for it; GitHub makes the empty folder

Kind: incomplete, belongs to #948.

Fixture `lp-min-fifoart`:

```yaml
name: lp-min-fifoart
on: push
permissions: {contents: read}
jobs:
  up:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - run: mkdir -p run full && mkfifo run/ctl && echo x > full/x
      - {id: a, uses: actions/upload-artifact@v5, with: {name: onlypipe, path: run, if-no-files-found: error}}
      - {id: b, uses: actions/upload-artifact@v5, with: {name: full, path: full}}
      - run: echo "DIFF::up=${{ steps.a.outcome }} ${{ steps.a.outputs.artifact-id != '' }}"
      - {uses: actions/download-artifact@v5, with: {path: all}}
      - {id: d, continue-on-error: true, uses: actions/download-artifact@v5, with: {path: one, name: onlypipe}}
      - run: |
          echo "DIFF::all=$(find all | LC_ALL=C sort | tr '\n' ' ')"
          echo "DIFF::one=${{ steps.d.outcome }} $(find one 2>/dev/null | LC_ALL=C sort | tr '\n' ' ')"
```

**GitHub:** https://github.com/sankalphs/lci-difftest/actions/runs/51573179577: `up=success true`, `all=all all/full all/full/x all/onlypipe`, `one=success one`.

**batch/13:** `up=success true`, `all=all all/full all/full/x`, `one=success` (the folder `one` is missing too). A later `ls all/onlypipe` or `cd one` fails only in lci. An empty artifact is not possible without a pipe, so nobody saw this before.

**main e0abca6:** the upload does not end (this is #948).

**Proposal:** the download creates the target folder of each artifact also when the artifact has no file.

**Repro**

```sh
git clone -q --single-branch -b fx/lp-min-fifoart https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lp-min-fifoart
lci run --json --os-policy strict --no-cache --isolate > ../out.json
grep -rhoE '^DIFF::.*' .git/lci/runs
```

**Versions:** batch/13 (8d724e65), Linux (Ubuntu 24.04), next to main e0abca6.

### lp-p6: After #927 (low): `::add-matcher::` still accepts a `regexp` that .NET refuses (`\w++`, `\w**`, `(?U)`, `\x{41}`, `\pN`, `\p{Greek}`): the step passes and the matcher never matches or matches by Go's rules; GitHub fails the step

Kind: incomplete, belongs to #927.

The checks of the values are complete, but the pattern text is not checked against .NET. One pattern of this kind is in the fixture of #927 (`ph-min-badmatch`, marker `possessive`: GitHub `failure`, batch/13 `success`). Fixture `lp-regexquant` has one matcher file for each row:

| `regexp` | GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51576580224) | batch/13 |
|---|---|---|
| `^X (\w++)$`, `(\w*+)`, `(\w?+)`, `(\w{2}+)`, `(\w**)`, `(\w+?+)`, `(\w{1,2}{3})` | failure: `Nested quantifier` | success |
| `^X (?U)(\w+)$` | failure: `Unrecognized grouping construct` | success |
| `^X (\x{41})$` | failure: `Insufficient or invalid hexadecimal digits` | success |
| `^X (\pN)$`, `^X (\p{Greek})$` | failure: `Malformed \p{X} character escape`, `Unknown property 'Greek'` | success |
| `(\w+)*`, `(?>(\w+))`, `\Q`, `[\w-z]`, `\C`, `{,3}`, `\z` | success | success |
| `(?P<a>\w+)` | failure | failure |

**main e0abca6:** the same (it also accepts the last row, which #927 fixes).

**Files:** `internal/runner/matcher_regex.go`: `compileMatcherPattern` returns nil for a pattern that Go cannot compile and the load goes on; ADR 0137 says "The checks of ADR 0033 still accept it, as GitHub does", which is right for a lookaround and wrong for these.

**Proposal:** refuse a quantifier directly after a quantifier (after an optional `?`), and the four forms that only Go or PCRE knows, in the translator, which walks over the pattern already.

**Repro**

```sh
git clone -q --single-branch -b fx/lp-regexquant https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/lp-regexquant
lci run --json --os-policy strict --no-cache --isolate > ../out.json
grep -rhoE '^DIFF::.*' .git/lci/runs
```

**Versions:** batch/13 (8d724e65), Linux (Ubuntu 24.04), next to main e0abca6.

## Filing (orchestrator)
- #1466-#1467 (lp1 #1466, lp2 #1467). Comments #862, #886, #927, #947, #948, #1074. All blocks repeated.
