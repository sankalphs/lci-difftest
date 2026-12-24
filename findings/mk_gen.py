import json, re
R='https://github.com/sankalphs/lci-difftest/actions/runs/'
FX='/home/user/lci-difftest/fixtures/'
def wf(fx, f='ci.yml'): return open(f'{FX}{fx}/.github/workflows/{f}').read().rstrip()
def src(fx, f): return open(f'{FX}{fx}/{f}').read().rstrip()
def y(t, l='yaml'): return f'```{l}\n{t}\n```\n'
def clone(fx, cmds, har=True):
    h = f'# in a checkout of sankalphs/lci-difftest\npython3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares\n# or by hand\n' if har else ''
    return '**Repro**\n\n```sh\n'+h+f'git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r\ngit branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}\n'+cmds+'\n```\n'
V='**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). '
I=[]
def add(k,fx,title,body): I.append(dict(key=k,fx=fx,title=title,body=body.strip()+'\n',label='bug'))

add('mk1','mk-min-order','A job without the needed `needs:` finds the artifact or cache of an earlier job, because legs run one after the other: green in lci in every mode, fails on GitHub, no gap or warning (false green)',
'Minimal workflow (fixture `mk-min-order`):\n\n'+y(wf('mk-min-order'))+'\nSecond file, `e2e.yml`:\n\n'+y(wf('mk-min-order','e2e.yml'))+f'''
**Expected (GitHub):** {R}51495023365 (`ci`) and {R}51495023368 (`e2e`). The jobs start together. `test` fails (the artifact is not there yet), `e2e` fails (cache miss with `fail-on-cache-miss`).

**Actual (lci):** exit 0, `ok: true`, all three jobs `success`, `gaps` and `warnings` empty. Same in default mode, with `--isolate`, with `--hosted` and with `--hosted --require-parity`. With `--parallel 3` `test` and `e2e` fail as on GitHub.

A bigger fixture (`mk-order`, {R}51486775181) has two more forms:

- `actions/cache/restore` without `fail-on-cache-miss` and then a step that needs `cache-hit`: GitHub fails, lci passes.
- `download-artifact` with `pattern:` in a gate job that counts the reports: GitHub finds 0 files and fails, lci finds 3 and passes. `lci status` then says that the commit is ready to post.

**Design:** ADR 0035 sets `--parallel 1` and plan order as the default, so that a run gives the same order every time. This is not a request to change that, but to name the case. lci already does so for one relative of it: a job-level `concurrency` group gets the gap `unsupported:concurrency-parallel-1` when two legs share a group and "no `needs:` orders them" (`internal/runner/concurrency.go`, `serialGroups.note` and `needs`).

**Idea:** the artifact and cache shims know which job made the entry that they give. When that job is in the same run and is not above the reading job in `needs:` (or is in another workflow), add a gap or a warning such as "`test` downloads `dist` of `build`, but does not need `build`; on GitHub they start at the same time".

**Likely cause:** not a wrong step, but a missing check: `internal/shims/artifact_shims.go:downloadArtifact` and the restore in `internal/shims/cache.go` do not compare the maker of the entry with the `needs:` of the job.

'''+clone('mk-min-order','lci run --json --isolate --no-cache                # exit 0\nlci run --json --isolate --no-cache --parallel 3   # exit 1')+'\n'+V+'5b2d0a9 behaves the same (`--isolate`), so this is not "(main only)".')

add('mk10','mk-min-keepcache','(main only) `lci run --failed`: actions/cache entries of the first attempt are lost, also those of a kept (passed) matrix leg; a later job that restores them fails, GitHub keeps them (false red)',
'Minimal workflow (fixture `mk-min-keepcache`):\n\n'+y(wf('mk-min-keepcache'))+f'''
**Expected (GitHub):** {R}51494053604. Attempt 1: `build (flaky)` fails, `link` is skipped. Attempt 2 ("re-run failed jobs"): `build (core)` keeps its result, `build (flaky)` passes, and `link` restores the entry that `build (core)` saved in attempt 1: success.

**Actual (lci):** `lci run`, then `lci run --rerun last --failed`: `build (core)` is `success:cached`, `build (flaky)` passes, and `link` fails:

```text
cache: no cache for key mk-keepcache-core-... 
##[error]failed to restore cache entry: no cache for key mk-keepcache-core-... or the restore keys
```

Same in default mode, with `--isolate` and with `--hosted`. With `--actions-cache persist` in both runs it passes. A third attempt has the same problem.

The other direction exists too: a job that saves its state when it fails and goes on from it in the next attempt gets `cache-hit: true` on GitHub in attempt 2 and no hit in lci (job `resume` of `mk-rerun2`, {R}51493470314).

"Re-run all jobs" (`lci run --rerun last`) has the same difference, there also as a false green and in 5b2d0a9 too: job `state` of `mk-rerunall` ({R}51496125818) saves under a key with `github.run_id` and does not expect old state. GitHub attempt 2: `cache-hit: true`, failure. lci: no hit, success; with `--actions-cache persist` it fails as on GitHub.

**Design:** #684 fixed the same thing for artifacts: `run --failed` now copies the artifacts of the run that it reruns. ADR 0095 keeps cache entries for one run only (`--actions-cache run`), but a rerun is the same run on GitHub, with the same `run_id`.

**Likely cause:** `internal/cli/cmd_run.go` calls `shims.SeedArtifacts(b.priorArtifacts, ...)` for the artifacts, and nothing like it for the actions/cache store of the earlier run. It came with the kept legs (`keptLegs`, #417): 5b2d0a9 runs `build (core)` again, so the entry is there.

'''+clone('mk-min-keepcache','lci run --json --isolate                          # exit 1, build (flaky) fails as planned\nlci run --json --isolate --rerun last --failed    # link fails; GitHub: success',False)+'\n'+V+'"(main only)": with 5b2d0a9 `link` passes in all three modes, as on GitHub.')

add('mk3','mk-min-samename','Two jobs or legs that upload the same artifact name: GitHub gives one of them by chance, also an older one; lci always gives the newest and says nothing (false green)',
'Minimal workflow (fixture `mk-min-samename`):\n\n'+y(wf('mk-min-samename'))+f'''
**Expected (GitHub):** {R}51489157441. `package-arm64` gets a mix, and another mix in each attempt:

| attempt | from x64 (wrong) | from arm64 |
|---|---|---|
| 1 | a, c, d, e, f | b |
| 2 | a, b, d, e | c, f |

The job fails in both attempts.

**Actual (lci):** all six are `arm64` in every run (default, `--isolate`, `--hosted`), exit 0, no warning, no gap.

The order of the uploads does not help on GitHub: in `mk-twins` ({R}51488937047) the second job starts after the first one ended (`needs:`), and still some of the names come back with the older content (attempt 1: 4 of them, attempt 2: 2).

The same with `merge-multiple: true` and equal file names in differently named artifacts, the usual form for coverage reports of shards (fixture `mk-min-mergefiles`, {R}51493775046): GitHub keeps the file of shard 3, 3 and 1 in three downloads of one job, lci always that of the last shard. With files of 3 MB the result on GitHub was once a file with the bytes of two artifacts (`mk-merge`, {R}51493555893). lci is always green there, also 5b2d0a9.

**Design:** ADR 0042 knows it: "GitHub keeps both artifacts and a download gets one of them; lci keeps the newest" (#85). A fixed choice is fine for a local run; the request is a sign. lci has all it needs: a second upload of a name by another job or leg, and two artifacts that write the same path in one `merge-multiple` download. A warning or a gap ("artifact `app-a` was uploaded by 2 legs; on GitHub a download gets one of them by chance") would keep such a run from looking complete.

**Likely cause:** `internal/shims/artifact_shims.go` (upload: a name of another job is replaced without a message; `downloadArtifact`: merged files are overwritten without a message).

'''+clone('mk-min-samename','lci run --json --isolate --no-cache     # exit 0, all arm64')+'\n'+V+'For `mk-min-samename` 5b2d0a9 stops at the second upload with the error of #85: red for another reason, not the GitHub behaviour either, so this is not "(main only)".')

add('mk4','mk-min-raceout','Matrix legs run one after the other, so the leg that wins a race is always the same: a job output that two legs set, or a cache key that two legs save, has another value on GitHub (false green, no warning)',
'Minimal workflow (fixture `mk-min-raceout`; the sleeps stand for a slow and a fast build):\n\n'+y(wf('mk-min-raceout'))+f'''
**Expected (GitHub):** {R}51492245447

| job | GitHub | lci |
|---|---|---|
| `deploy-arm64` | `image=app-amd64` (the slow leg ends last): failure | `image=app-arm64` (the last leg in matrix order): **success** |
| `test-amd64` | `cached=arm64` (the fast leg saves first, the other save is refused): failure | `cached=amd64` (the first leg in matrix order): **success** |

**Actual (lci):** exit 0, `warnings` and `gaps` empty, in default mode, with `--isolate` and with `--hosted`. The log of the second leg has only the plain line `cache: not saved: key ... exists, or no files match path`. With `--isolate --parallel 4` lci gives the GitHub result and both jobs fail.

**Design:** ADR 0035: one leg at a time in plan order is the default, on purpose. The request is a sign, as for a shared `concurrency` group (`unsupported:concurrency-parallel-1`). lci sees that two legs of one job set an output to different non-empty values, and that a leg could not save a key that another leg of the same run saved. It could also use the measured seconds of the legs to say who would have won.

**Likely cause:** `internal/runner/runner.go` (the outputs of the legs are merged in the order in which they end, `jr.Outputs[k] = v`, without a look at an earlier different value) and `internal/shims/cache.go` (the "not saved" line).

Related: #1131 (the leg cache changes this winner in the second run), #1221 (outputs of a matrix call).

'''+clone('mk-min-raceout','lci run --json --isolate --no-cache                 # exit 0\nlci run --json --isolate --no-cache --parallel 4    # exit 1, as GitHub')+'\n'+V+'5b2d0a9 behaves the same (`--isolate`), so this is not "(main only)".')

add('mk6','mk-hidden','`lci run --rerun last` ("re-run all jobs") runs nothing for a job whose script or local composite action reads GITHUB_RUN_ATTEMPT: `success:cached`, while GitHub runs it again and it fails (false green)',
'Minimal workflow (fixture `mk-hidden`): a randomized test with a seed from the run, so that a re-run tries another seed.\n\n'+y(wf('mk-hidden'))+'\n'+y(src('mk-hidden','test_sortlib.py'),'python')+f'''
`.github/actions/smoke` is a composite action with `env: {{ ATTEMPT: '${{{{ github.run_attempt }}}}' }}` that runs the same test.

**Expected (GitHub):** {R}51488445493. Attempt 1: all three jobs pass. Attempt 2 ("re-run all jobs"): `unit`, `smoke` and `named` run with the next seed and all three fail.

**Actual (lci):** `lci run`, then `lci run --rerun last`: `unit` and `smoke` are `success:cached` and run no step, only `named` runs and fails. A repository with only the first two jobs stays green in each re-run. `lci run --rerun last --no-cache` gives the GitHub result.

**Design:** ADR 0108: a job that names the attempt or the run number in the workflow has it in its cache key, "other jobs keep the key", and "a local composite action that reads it is not seen by the scan". For a plain `lci run` of the same tree that is a fair trade. But `--rerun last` asks for a new attempt of the run, and the usual reason for it is to see if a test is flaky. A cached result cannot answer that.

**Idea:** let `--rerun` without `--failed` skip the leg cache (as "re-run all jobs"), or put the attempt in the key of every job then. Smaller: also scan local composite actions, and say in the output that nothing ran.

**Likely cause:** `internal/runner/cache.go:readsRunMeta` / `jobReads` (looks at the job of the workflow file only), used for the key without a look at the rerun flag.

Related: #188, #734.

'''+clone('mk-hidden','lci run --json --isolate                              # exit 0\nlci run --json --isolate --rerun last                 # unit, smoke: success:cached\nlci run --json --isolate --rerun last --no-cache      # all three fail, as GitHub')+'\n'+V+'5b2d0a9 behaves the same, so this is not "(main only)".')

add('mk5','mk-min-keepjob','`lci run --rerun last --failed` runs a passed needed job again and gives its new output and artifact to the failed job; GitHub keeps those of the first attempt (a failed test turns green)',
'Minimal workflow (fixture `mk-min-keepjob`):\n\n'+y(wf('mk-min-keepjob'))+f'''
**Expected (GitHub):** {R}51488942825. "Re-run failed jobs" runs only `test`. `data` keeps its result, output and artifact of attempt 1, so `test` sees seed 42 again and fails again: `DIFF::seed=42 42`.

**Actual (lci):** `lci run`, then `lci run --rerun last --failed`: `data` runs again as attempt 2, `test` gets `seed=43 43` and passes. Exit 0, `ok: true`. Same in default mode and with `--isolate`.

More forms, from `mk-rerun` ({R}51488185983) and `mk-rerun2` ({R}51493470314), attempt 2:

| case | GitHub | lci |
|---|---|---|
| a needed job with `if: github.run_attempt == 2`, skipped in attempt 1 | stays skipped | runs |
| output of a needed called workflow (`needs.call.outputs.*`) | of attempt 1 | of attempt 2 |
| job `a` of a called workflow whose job `b` failed | kept (`ay1`) | runs again (`ay2`) |

It happens when the leg cache cannot give the job: it uploads an artifact or saves a cache, reads the run number, attempt or id, or the tree is dirty.

**Design:** ADR 0097 says that `--failed` runs the failed jobs "and the jobs they need". Since then `--failed` has moved to the GitHub rule for matrix legs (#417) and for artifacts (#684, ADR 0141), so the data to keep a whole passed job (result, outputs, artifacts) is there. When the tree changed since the run, running the needed jobs again is right for a fix loop; for the same commit GitHub's rule is the useful one, as a flaky failure stays repeatable.

**Likely cause:** `internal/cli/cmd_run.go:keptLegs` keeps legs only of a job that runs again itself and has more than one leg (`!again[j.Key] || len(j.Legs) < 2`); a passed needed job is not kept.

'''+clone('mk-min-keepjob','lci run --json --isolate                          # exit 1, seed=42 42\nlci run --json --isolate --rerun last --failed    # exit 0, seed=43 43; GitHub: failure, seed=42 42',False)+'\n'+V+'5b2d0a9 behaves the same, so this is not "(main only)".')

add('mk7','mk-names','(Linux) Named shared memory (`/dev/shm`) and System V IPC of a job stay for the next job and the next run, also with --isolate and --hosted: a job that never makes its segment passes (false green)',
'Minimal workflow (fixture `mk-names`):\n\n'+y(wf('mk-names'))+'\n'+y(src('mk-names','shm.py'),'python')+f'''
**Expected (GitHub):** {R}51491937352. `init` passes. `read` is on a new machine: `DIFF::sysv=0`, then `FileNotFoundError` for `/mk_names_cfg`, failure.

**Actual (lci):** `read` finds both segments (`sysv=1`, `shm=v1`) and passes: exit 0, no warning. Same in default mode, with `--isolate` and with `--hosted`. The segments are still there after the run, so they take memory until the next boot, and the second run fails in `init` with `FileExistsError: '/mk_names_cfg'`.

**Design:** ADR 0030 gives each leg its own temp folder and names "a literal `/tmp` path" as what stays shared (#429). `/dev/shm` and System V segments, semaphores and queues are not named there or in the README.

**Idea:** list `/dev/shm` and `/proc/sysvipc/*` before and after a leg, warn about new entries of the user (as for ignored files that jobs leave in the shared workspace), and name the limit in the docs. An own IPC namespace per leg would need user namespaces, which Ubuntu 24.04 restricts.

'''+clone('mk-names','lci run --json --isolate --no-cache     # exit 0; GitHub: `read` fails\nrm /dev/shm/mk_names_cfg; ipcs -m       # then `ipcrm -m <id>` for the segment of 4096 bytes')+'\n'+V+'5b2d0a9 behaves the same (`--isolate`), so this is not "(main only)".')

add('mk2','mk-min-timewait','(Linux) A server on a fixed port fails with "Address already in use" in the second matrix leg or in a second `lci run` within 60 seconds: the port is in TIME_WAIT from the leg before (false red that comes and goes)',
'Minimal workflow (fixture `mk-min-timewait`):\n\n'+y(wf('mk-min-timewait'))+'\n'+y('# app.py\n'+src('mk-min-timewait','app.py'),'python')+f'''
**Expected (GitHub):** {R}51492257962, both legs pass (each has its own machine).

**Actual (lci):** `smoke (1)` passes, `smoke (2)` fails: `OSError: [Errno 98] Address already in use`. Same in default mode and with `--isolate`. The server of leg 1 is gone, but the closed connection keeps the port for 60 seconds (TIME_WAIT), and a server without `SO_REUSEADDR` (Python `socketserver.TCPServer`, and others that do not set the option) cannot bind. A minute later the same command starts well again. A second run directly after the first one fails in both legs. With three legs (`mk-port`, {R}51486782238) legs 2 and 3 fail. When the client closes first the port is free, so in one of three repeats of `mk-port` everything passed: the failure comes and goes.

**Design:** jobs share the network of the machine (ADR 0030). #1097 asks for a message when a port is in use by a running process; here nobody listens, so a check for listeners finds nothing, and the text of the error sends the user to look for a process that does not exist.

**Idea:** when a step fails and its log has `EADDRINUSE` / `Address already in use`, look in `/proc/net/tcp` for TIME_WAIT entries of ports that a leg before used, and add a hint ("port 9471 is in TIME_WAIT from an earlier job; on GitHub each job has its own machine; wait 60 s or set SO_REUSEADDR"). Or name it under "Known limits".

'''+clone('mk-min-timewait','lci run --json --isolate --no-cache     # smoke (2) fails; GitHub: success')+'\n'+V+'5b2d0a9 behaves the same, so this is not "(main only)".')

add('mk11','mk-min-root','(enhancement, Linux) lci run by root (dev container, cloud VM): permission tests are skipped, ports below 1024 and writes to /etc work; on GitHub steps run as a normal user and fail (false green). `lci doctor`, --hosted and `gaps` say nothing',
'Minimal workflow (fixture `mk-min-root`):\n\n'+y(wf('mk-min-root'))+'\n'+y('# test_store.py\n'+src('mk-min-root','test_store.py'),'python')+f'''
**Expected (GitHub):** {R}51494304923, all three jobs fail. Steps run as the user `runner`: the unreadable file raises `PermissionError`, port 81 is refused, `/etc` is not writable.

**Actual (lci, run by root):** all three jobs pass, exit 0, `gaps` and `warnings` empty, also with `--hosted`. `unit` skips the test (`root can read every file`); without the `skipIf` an unreadable file is simply read. `lci doctor` has no line about the user.

lci run by a normal user should behave as GitHub here (not tested on this machine).

**Design:** lci runs steps as the user who calls it, which is right. But root is the default user in many dev containers and cloud machines, where agents run lci, and lci can see it with `os.Geteuid() == 0`. `internal/shims/restore_other.go` already looks at it.

**Idea:** a warning in `lci run` and a check in `lci doctor` ("lci runs as root; on GitHub steps run as a normal user, so permission errors do not show"), and a gap with `--hosted`, which promises the state of the hosted runner. Job containers need another rule: their steps run as root on GitHub too.

'''+clone('mk-min-root','lci run --json --hosted --no-cache     # as root: exit 0; GitHub: 3 failures')+'\n'+V+'5b2d0a9 behaves the same (`--hosted`), so this is not "(main only)".')

add('mk8','mk-min-slim','(enhancement, low) `runs-on: ubuntu-slim` has 1 CPU on GitHub; lci gives the steps all CPUs of the machine, also with --hosted: a deadlock or timeout with one worker does not show (false green)',
'Minimal workflow (fixture `mk-min-slim`):\n\n'+y(wf('mk-min-slim'))+'\n'+y(src('mk-min-slim','pool.py'),'python')+f'''
**Expected (GitHub):** {R}51492263304, `DIFF::cpus=1`, the pool waits for itself and the job fails.

**Actual (lci):** `cpus=4` on a machine with 4 CPUs, `pool=done`, exit 0, no gap, also with `--hosted`.

**Design:** the CPU count of the machine is a plain difference for `ubuntu-latest`. For `ubuntu-slim` it is a documented property of the label, like the limit of 15 minutes (#989) and the missing docker daemon (#1181). `internal/planner/os.go` treats the label as `ubuntu-latest`.

**Idea:** with the label `ubuntu-slim` run the steps with one CPU (`sched_setaffinity`, which needs no rights; `nproc` and most runtimes follow it), or add a gap or note that names the three differences together.

'''+clone('mk-min-slim','lci run --json --hosted --no-cache     # exit 0; GitHub: failure')+'\n'+V+'5b2d0a9 behaves the same (`--hosted`), so this is not "(main only)".')

add('mk9','mk-min-rename','(low, Linux) Default mode on a machine whose /tmp is a tmpfs (Fedora, Arch, Debian 13): moving a file from RUNNER_TEMP to the workspace fails with "Invalid cross-device link"; on GitHub both are on one disk (false red)',
'Minimal workflow (fixture `mk-min-rename`):\n\n'+y(wf('mk-min-rename'))+'\n'+y(src('mk-min-rename','export.py'),'python')+f'''
**Expected (GitHub):** {R}51492251671, success. `/home/runner/work/_temp` and the workspace are on the same file system.

**Actual (lci):** with a temp folder on a tmpfs:

| mode | result |
|---|---|
| default | **failure**: `OSError: [Errno 18] Invalid cross-device link` |
| `--isolate`, `--hosted` | success (the workspace is in the temp folder too) |

In the isolated modes the other direction breaks: a rename between the workspace and the home folder works on GitHub and fails there (`home` in `mk-machine`, {R}51488668558). Tested on Ubuntu 24.04 with a tmpfs mounted over the temp folder in an own mount namespace, not on one of the named distributions.

`os.rename`, `fs.renameSync`, Go `os.Rename` and Rust `fs::rename` all fail across devices; `mv` copies.

**Design:** ADR 0030 puts `RUNNER_TEMP` in the temp folder of the OS. The README does not say that it can be another device.

**Idea:** a hint when a step fails with `EXDEV` / `Invalid cross-device link` in its log, or a sentence under "Known limits" with the way out (`TMPDIR=<folder on the same disk> lci run`).

**Likely cause:** `internal/executor/local.go` (`os.MkdirTemp(tempBase, ...)`, base from the OS temp folder).

'''+clone('mk-min-rename',"""export TMPDIR=$PWD/../t; mkdir -p "$TMPDIR"
# as root, in an own mount namespace, so nothing on the machine changes:
unshare -m sh -c 'mount --make-rprivate / && mount -t tmpfs tmpfs "$TMPDIR" && lci run --json --no-cache'     # exit 1""",False)+'\n'+V+'5b2d0a9 behaves the same, so this is not "(main only)".')
json.dump(I,open('/home/user/lci-difftest/findings/issues-mk.json','w'),indent=1,ensure_ascii=False)
for i in I: print(i['key'],len(i['title']),i['title'][:90])
