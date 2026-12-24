"""Writes findings/issues-my.json and the comment candidates my_c*.md."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
RUN = "https://github.com/sankalphs/lci-difftest/actions/runs/"
V = "lci main e0abca6, Linux (Ubuntu 24.04)."


def clone(fx, d="r"):
    return (f"git clone -q --single-branch -b fx/{fx} https://github.com/sankalphs/lci-difftest.git {d} && cd {d}\n"
            f"git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}\n")


I = []


def add(key, fx, title, body, label="bug"):
    assert len(title) <= 256, (key, len(title))
    I.append({"key": key, "fx": fx, "title": title, "body": body.strip() + "\n", "label": label})


add("my1", "my-min-doctor",
"`lci doctor` ignores that lci downloads tools: on a machine without the Node of the workflow it exits 3 and says `nvm install 20`, or reports a mismatch, but `lci run --strict` downloads Node 20 and passes",
f"""
Minimal workflow (fixture `my-min-doctor`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-node@v6
        with: {{ node-version: 20 }}
      - run: echo "DIFF::node=$(node -p 'process.versions.node.split(".")[0]')"
```

GitHub: {RUN}51517596587, green, `DIFF::node=20`. `lci run` agrees.

**Expected:** `lci doctor --json` answers "can this machine run these workflows" (ADR 0044). README, getting-started and agents.md tell a new user or agent to run it first, and `env.doctor_failed` says "apply the fix field of each failed check". With `toolchains: download`, the default since ADR 0073, a missing or other Node is not a problem: the shim downloads it. So doctor should pass and say that the first run downloads Node 20.

**Actual (lci, empty tool cache):**

| host | `lci doctor --json` | `lci run --strict --json` |
|---|---|---|
| no node | exit **3**, `env.doctor_failed`, `node`: `ok: false`, `fix: "nvm install 20"` | exit 0, no gap, no warning |
| node 22 | exit 0, `match: "mismatch"`, `wants 20, found 22.24.0 ... (install: nvm install 20)` | exit 0, no gap, no warning |

After the first run, doctor passes on the same machine (`node 20.20.2 from the lci tool cache matches 20`). An agent that follows the documents installs software on the host (`nvm install 20`, for Python `sudo apt-get install python3.10`), or stops, for nothing.

Two texts are wrong for the same reason: `lci schema doctor`, `checks.match`: "a mismatch warns in run and fails run --strict", and ADR 0044: "A missing tool fails the check". Both are right only with `toolchains: local`.

The other way round: a workflow with `actions/setup-dotnet` gets no doctor check at all, although agents.md says that doctor checks "the tools that setup-* steps ask for". With `toolchains: local` and no .NET SDK, doctor is ok and the run fails with `env.tool_missing`, whose fix ends with "then check it with: lci doctor".

**Likely cause:** `internal/doctor/tools.go`: a host tool that does not match is replaced only by an entry that is already in the cache (`shims.BestInstalled`). When there is none and `shims.CanDownload(tool, spec)` is true, the check could be ok with a detail such as "lci run downloads it".

**Repro**

```sh
{clone('my-min-doctor')}export LCI_TOOL_CACHE="$(dirname "$PWD")/toolcache" LCI="$(command -v lci)"
"$LCI" doctor --json                       # with another node on PATH: match "mismatch", install: nvm install 20
mkdir ../bin && for t in git sh bash env cat uname tar xz; do ln -s "$(command -v $t)" ../bin/$t; done
PATH="$(dirname "$PWD")/bin" "$LCI" doctor --json; echo "exit $?"        # exit 3, fix: nvm install 20
PATH="$(dirname "$PWD")/bin" "$LCI" run --strict --json; echo "exit $?"  # exit 0
PATH="$(dirname "$PWD")/bin" "$LCI" doctor --json; echo "exit $?"        # exit 0 now
```

**Versions:** {V} 5b2d0a9 does the same.
""")

add("my2", "my-min-bomtrigger",
"`lci init --triggers --write` on a workflow file with a byte order mark whose first line is `on:`: lci does not see its own marker, so the workflow never runs again, on GitHub or locally, and `lci status` is ready (false green)",
f"""
Two workflows (fixture `my-min-bomtrigger`). `lint.yml` is a normal file; `test.yml` starts with a UTF-8 byte order mark (some Windows editors and `Set-Content -Encoding utf8` of Windows PowerShell write one) and has no `name:` line:

```yaml
<BOM>on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::test=ran"
```

**Expected:** GitHub runs both: {RUN}51517602786 and {RUN}51517602716. lci agrees before the patch (`2/2 jobs passed`). ADR 0065: after `init --triggers --write` "a plain `lci run --json` and `lci push --json` run the same jobs as before".

**Actual (lci):** the patch puts the marker on the first line, after the byte order mark:

```diff
-<BOM>on: push
+<BOM># lci:local-triggers push - lci runs these on this machine
+on: workflow_dispatch
```

The next `lci run` passes with `1/1 jobs passed`: `test.yml` is `skip:event`. There is no warning and no gap, `full` is true, and `lci status --local` has `guard: null`, so `lci push` would post green. GitHub does not run `test.yml` either, because its `push` trigger is gone. A bug that this workflow would find is found nowhere.

A file whose first line is `name:` is fine, as the marker is then on its own line. In a sweep over about 1,100 fixtures of the test repository, this was the only cause of a job that was lost by the patch (`mh-b1/w10.yml`, `mh-ct5/w61.yml`).

**Likely cause:** `internal/workflow/local.go`, `localTriggerRE` (`(?m)^[ \\t]*#...`) is matched against the raw file, and the first line starts with U+FEFF. `ManualPatch` in `internal/initcmd/triggers.go` takes the mark off before it patches and puts it back; `parseLocalTriggers` does not.

**Repro**

```sh
{clone('my-min-bomtrigger')}lci run                                  # 2/2 jobs passed
lci init --triggers --write && git commit -qam triggers
lci run                                  # 1/1 jobs passed: lint.yml only
lci status --local --json                # guard: null
```

**Versions:** {V} 5b2d0a9 does the same.
""")

add("my3", "my-min-cwdhint",
"`lci --cwd <dir>`: the `hint` commands leave out `--cwd`, so the logs hint of a failure ends with `usage.unknown_run`, and `lci run --json` in a hint runs the workflows of another repository",
f"""
Minimal workflow (fixture `my-min-cwdhint`, GitHub {RUN}51517982825, red as planted):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - name: unit tests (planted red)
        run: echo "1 test failed"; exit 1
```

**Expected:** agents.md: `hint` is "the command that prints the whole log", and "On any error, read `error.code` and run the command in `error.hint`". cli-contract.md: `error.hint` is "the next command to run", "with real flags". An agent that calls `lci run --json --cwd <dir>` runs the hint from the same folder.

**Actual (lci):** no hint has the `--cwd` of the call:

| call | hint | what the hint does |
|---|---|---|
| `lci run --json --cwd r` | `lci logs ci.yml/test --step 1 --run <id> --tail 0` | exit 2, `usage.unknown_run` |
| `lci status --local --json --cwd r` | `fix the failures of lci run --json and rerun; ...` | runs the repository of the current folder |
| `lci plan --json --cwd r --job nope` | `lci list --json (...)` | lists the current folder |

When the current folder is a repository too (a monorepo with submodules, an agent with several checkouts), `lci run --json` from a hint runs the jobs of the wrong repository, and the agent reads a green result for code that was not tested. Text mode prints the same commands.

**Likely cause:** the hints are built from the job, step and run id only (`internal/runner/failures.go`, the registry in `internal/errs`). The place that writes the envelope knows `Invocation.Dir`; it could add `--cwd <dir>` to `lci` commands when the flag was given.

**Repro**

```sh
git clone -q --single-branch -b fx/my-min-cwdhint https://github.com/sankalphs/lci-difftest.git r
git -C r branch --unset-upstream && git -C r update-ref -d refs/remotes/origin/fx/my-min-cwdhint
lci run --json --cwd r > out.json; echo "exit $?"      # exit 1
hint=$(python3 -c 'import json; print(json.load(open("out.json"))["result"]["failures"][0]["hint"])')
echo "$hint"
$hint; echo "exit $?"                                  # exit 2: usage.unknown_run
$hint --cwd r                                          # the log
```

**Versions:** {V} 5b2d0a9 does the same.
""")

add("my4", "my-min-skiptypo",
"(low) A name in `skip_jobs` of `.lci.yml` that matches no job (a typo, a renamed job) is ignored without a word: the job that the user wanted to keep off this machine runs",
f"""
Minimal workflow (fixture `my-min-skiptypo`, GitHub {RUN}51517976295; GitHub does not read `.lci.yml`, both jobs run there):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::test=ran"
  deploy:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::deploy=ran"     # kubectl apply, npm publish, ...
```

```yaml
# .lci.yml
skip_jobs: [deplyo]
```

**Expected:** an error or a warning, as for every other name that lci cannot find: an unknown key in `.lci.yml` is `config.unknown_key`, `--job deplyo` is `usage.unknown_job`, and a `task_cache` entry with an unknown job gives a line in `result.warnings`. ADR 0021: "Jobs never run".

**Actual (lci):** `lci run` runs `deploy`. Exit 0, `warnings: []`; `plan` and `doctor` do not name `deplyo` either. In the default mode the job has the logins of the user on this machine, which is the usual reason to list it. A job that is renamed later in the workflow has the same effect.

**Likely cause:** `config.SkipsJob` only compares names; nothing checks the list against the loaded jobs. A warning is enough, because a workflow file can be missing on some branches.

**Repro**

```sh
{clone('my-min-skiptypo')}cat .lci.yml                                     # skip_jobs: [deplyo]
lci run --json                                   # deploy: success, warnings: []
lci logs deploy                                  # DIFF::deploy=ran
```

**Versions:** {V} 5b2d0a9 does the same.
""")

add("my5", "my-min-cancelonly",
"(low) A run in which a job was only cancelled by its `concurrency:` group is `run.job_failed` \"1 of 2 jobs failed\" with `failures: []`: the agent loop has nothing to read, and no text says that nothing failed",
f"""
Minimal workflow (fixture `my-min-cancelonly`):

```yaml
on: push
jobs:
  a:
    runs-on: ubuntu-latest
    concurrency: {{ group: my-cancelonly, cancel-in-progress: true }}
    steps:
      - run: sleep 20
  b:
    runs-on: ubuntu-latest
    concurrency: {{ group: my-cancelonly, cancel-in-progress: true }}
    steps:
      - run: sleep 20
```

**Expected (GitHub):** {RUN}51517609547: one job is `cancelled`, one is `success`, and the run is `cancelled`, not `failure`.

**Actual (`lci run --json --parallel 2`):** the jobs are the same, `cancelled` and `success`, but around them the result is that of a failure:

- exit 1, `error.code` `run.job_failed`, message `1 of 2 jobs failed`, `summary.jobs_failed: 1`;
- `failures: []`, `failures_omitted: 0`, `warnings: []`, `gaps: []`;
- the hint is "read result.failures (job, step, code, ...), fix the cause, then run: lci run --json", and agents.md gives the same step ("If `ok` is `false`, read `result.failures`").

So an agent has an error with no failure. Only `result.jobs` (agents.md: "Read `result.failures`, not `result.jobs`") has the word `cancelled`, and a second run is the same. Exit 1 is fine, as GitHub is not green either; what is missing is an entry or a warning such as "ci.yml/a was cancelled by concurrency group my-cancelonly", and a message that does not say "failed".

**Likely cause:** the failure list is built from failed legs only (`internal/runner/failures.go`), and the message counts every job that is not green.

**Repro**

```sh
{clone('my-min-cancelonly')}lci run --json --no-cache --parallel 2; echo "exit $?"    # exit 1, failures: []
```

**Versions:** {V} 5b2d0a9 does the same.
""")

add("my6", "my-min-blockedwarn",
"(low) The warning of an unsupported job lists the blocked jobs of the whole workflow as \"the jobs that need it\": `svc did not run ..., nor the jobs that need it (after-box, after-svc)`",
f"""
Minimal workflow (fixture `my-min-blockedwarn`, GitHub {RUN}51517615570, four green jobs):

```yaml
on: push
jobs:
  box:       {{ runs-on: ubuntu-latest, container: alpine:3.20, steps: [{{ run: echo box }}] }}
  after-box: {{ runs-on: ubuntu-latest, needs: box, steps: [{{ run: echo after-box }}] }}
  svc:       {{ runs-on: ubuntu-latest, services: {{ web: {{ image: "nginx:alpine" }} }}, steps: [{{ run: echo svc }}] }}
  after-svc: {{ runs-on: ubuntu-latest, needs: svc, steps: [{{ run: echo after-svc }}] }}
```

**Expected:** README: "`result.warnings` names each unsupported job and the jobs skipped because they need it": `box` with `after-box`, `svc` with `after-svc`.

**Actual (lci on a machine without docker, or with `LCI_DOCKER=0`):** both warnings have both jobs:

```
ci.yml/box did not run (unsupported:container); GitHub runs it, so this run does not test it, nor the jobs that need it (after-box, after-svc). ...
ci.yml/svc did not run (unsupported:services); GitHub runs it, so this run does not test it, nor the jobs that need it (after-box, after-svc). ...
```

A user who starts docker for `svc` only, or who tests `svc` another way and accepts its gaps, gets the wrong list.

**Likely cause:** `internal/cli/cmd_run.go:unsupportedWarnings` collects `blocked` once for each workflow, not for each job.

**Repro**

```sh
{clone('my-min-blockedwarn')}LCI_DOCKER=0 lci run
```

**Versions:** {V} 5b2d0a9 does the same.
""")

add("my7", "my-min-start",
"(low) After 20 more runs `lci logs <job>` of a cached leg fails: the run that made the leg is deleted while its cache entry stays, and the hint of the error is the command that just failed",
f"""
Any repository with a passing job (fixture `my-min-start`, GitHub {RUN}51517623069).

**Expected:** `lci help logs`: "Without --run: the last run", "A cached leg shows the logs of the run it came from". agents.md: an error hint is the next command.

**Actual (lci):** lci keeps 20 runs. The passed leg stays in the cache for the commit, so after 20 more runs (each `git push` with the hook is one) every run says `success:cached` with `cached_from: <first run>`, and that run is gone:

```
$ lci logs notes --json          # exit 2
usage.unknown_run: leg 0 of job ci.yml/notes was cached from run <id>, which is not stored: its logs are gone
hint: lci logs <job> --json (without --run: the last run), or pass an id from error.details.known
```

The hint names the call that was just made. The ids in `error.details.known` do not help either, as each of those runs has the same cached leg. `lci trace --run <cached_from>`, which `lci help trace` gives for the steps of a cached leg, fails in the same way. What works is `lci run --no-cache`.

**Likely cause:** `internal/state` prunes runs without a look at the cache entries that name them. The error is made in `internal/cli/cmd_logs.go:cachedSource` with the default hint of `usage.unknown_run`; `lci run --no-cache --json` would be the right next command there.

**Repro**

```sh
{clone('my-min-start')}lci run --quiet
for i in $(seq 1 20); do lci run --quiet; done
lci logs notes; echo "exit $?"           # exit 2, "its logs are gone"
```

**Versions:** {V} 5b2d0a9 does the same.
""")

add("my8", "my-min-start",
"(docs) getting-started.md: `lci init`, `lci run`, `lci push` as printed stops at the push with `guard.dirty_tree`; \"passed legs come from the cache\" is not true for that push; a missing `gh` stops more than post and push",
f"""
The document was followed from the first to the last line in a new folder. Sections 1 to 4 work as printed. `lci push` was not run: the statements about it come from `internal/cli/cmd_push.go`, from `lci status --local` (which gives the answer of the guard) and from ADR 0109.

1. **Section 5: the three commands do not work in this order** (the README has the same list in "Quick start for agents"). `lci init` writes `AGENTS.md` and `.claude/skills/lci/SKILL.md`, and nothing commits them. After `lci init && lci run`, `lci status --local --json` has `guard.dirty_tree`, and `lci push` checks the tree before anything else. The line `git add AGENTS.md .claude && git commit -m "Add the lci guide"` is missing after `lci init`. The text that `lci init` prints could say it too.
2. **Section 5: "`lci push` runs again (passed legs come from the cache)".** Not after a plain `lci run`: push runs isolated since ADR 0109, the workspace mode is part of the cache key, and the ADR says "A first `push` after `lci run` runs every leg again". Only `isolate: true` in `.lci.yml` or a second push gets hits. README ("cached legs are fast") and agents.md, loop step 4, have the same sentence. A user with a long suite plans for a fast push and gets the whole suite again.
3. **Section 1: "A missing `gh` only stops `lci post` and `lci push`".** Also `lci status` without `--local`, `lci run` and `lci plan` with `--pr` or with `--workflow-run` of a GitHub run, and `lci init --require-check` end with exit 3.
4. **Section 4: the list of gaps** (skipped action, unsupported job, substituted leg, version mismatch) lacks the kinds `vars`, `token` and `concurrency` that agents.md has. A workflow that reads `${{{{ vars.X }}}}` is refused with `guard.incomplete`, and the list does not explain it.

**Repro** (items 1 and 2; fixture `my-min-start`, GitHub {RUN}51517623069)

```sh
{clone('my-min-start')}lci init && lci run
lci status --local                       # guard.dirty_tree
git add AGENTS.md .claude && git commit -qm "Add the lci guide"
lci run                                  # shared, as a user runs it
lci run --isolate                        # as lci push runs: no leg cached
lci run --isolate                        # 2 legs cached
```

**Versions:** {V}
""", "documentation")

add("my9", "",
"(docs) README.md: setup-java downloads its JDK, `--strict` of `lci run` does not refuse gaps, the gap list lacks vars, token and concurrency, step 0 also has other codes, `triggers.undo` is not a command",
f"""
Sentences of README.md at e0abca6 that do not hold. Each was run with lci on Linux.

| line | text | what lci does |
|---|---|---|
| 47, 107 | "`setup-node`, `setup-go` and `setup-python` use a host tool that matches the request. Else they take the version from the global tool cache"; "setup-java, setup-uv and setup-bun use the installed tool and warn on a version mismatch" | setup-java with `distribution: temurin` downloads the JDK like the others: host Java 21, `java-version: 17`, the job gets 17 from the tool cache, no mismatch, no warning. `lci help tools` is right |
| 49 | `lci cache clean [--tools] [--legs] [--runs] [--dry-run]` | also `--actions` and `--npm` |
| 64-65 | the quick start `lci init`, `lci run --json`, ..., `lci push --json` | needs a commit after `init` (`guard.dirty_tree`); see the issue on getting-started.md |
| 70 | "A failure with `step` 0 happened before the first step ...: it has `exit_code` -1, a `setup.*` code, and a `hint` that names the field to fix" | also `job.outputs` and `job.annotations` (after the last step), `call.failed`, `duplicate.failed` and `config.workflow_invalid`. The schema has the full list (`lci schema run`, `failure.code`) |
| 72 | "runs again (cached legs are fast)" | the first push after a plain `lci run` runs every leg (ADR 0109) |
| 92 | "After a write, `triggers.undo` gives the undo command" | the value is `git checkout -- .github/workflows (before the commit; after it: git revert <commit>)`. A shell stops at the `(`, and in a subfolder the path does not exist |
| 101 | "a gap (a skipped action, an unsupported job, a substituted leg or a tool version mismatch)" | also `vars:<NAME>`, `token:<job>` and `concurrency:<job>` |
| 102 | "`--strict` refuses every gap, also the accepted ones: an action was skipped, ..." | true for `lci post` and `lci push` (from the code). `lci run --strict` with a skipped action exits 0; there it is about tool versions and reuse only. The list should name the two commands |

**Repro** (lines 107, 92 and 102)

```sh
git init -q -b main r && cd r && mkdir -p .github/workflows && printf 'on: push\\njobs:\\n  t:\\n    runs-on: ubuntu-latest\\n    steps:\\n      - uses: some/action@v1\\n      - uses: actions/setup-java@v4\\n        with: {{distribution: temurin, java-version: 17}}\\n      - run: java -version\\n' > .github/workflows/ci.yml
git add -A && git commit -qm init
lci run --strict --json; echo "exit $?"          # exit 0; shimmed[0].mismatch: false; gaps: action:some/action
lci logs t --step 3                              # version "17..., also with another Java on the host
printf 'accept_skips: ["action:some/action"]\\n' > .lci.yml && git add -A && git commit -qm accept
lci run --quiet && lci init --triggers --write --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["triggers"]["undo"])'
```

**Versions:** {V}
""", "documentation")

add("my10", "my-min-start",
"(docs) agents.md and the text of `lci init`: wrong input type is not always an error, `--memory-headroom` alone does not run legs in parallel, passed runs are cut to 4096 bytes too, `fix` is empty for codes of the workflow, task cache lines",
f"""
Sentences of docs/agents.md at e0abca6 that lead an agent wrong. Each was run with lci on Linux.

1. **Line 41: "A missing required input, a wrong type or a value that is not a choice option is `usage.flag_value`"** (`lci help run --json`, `--inputs`, has the same text). A `number` input with the value `"z"` passes: exit 0, the job runs with `z`. ADR 0106 says that this is on purpose, as GitHub does not check numbers. Only `boolean` and `choice` are checked.
2. **Line 358: "On a host with 16 GB or less, use `--memory-headroom` in place of `--parallel 1`."** `--parallel` is 1 by default, and `--memory-headroom 2000` alone keeps it (`result.scheduler`: `mode: memory`, `parallel: 1`): the legs run one after the other and the gate never has work. The advice needs `--memory-headroom <MiB> --parallel <n>`.
3. **Line 254: "50 of the run at most ... `result.annotations_omitted` counts the rest, also those cut to keep a failed run within 4096 bytes"**, and line 246, "The whole failed run stays within 4096 bytes". A passed run is cut too: 40 warnings in one green job give 30 or so in `result.annotations`. An agent that reads the lint warnings of a green run must know that it needs `result.json`.
4. **Line 248: "A failure with a non-empty `code` did not fail in your code ... Apply its `fix`."** Line 15 describes `setup.env`, `setup.if` and others: a mistake in the workflow file, with a code. Their `fix` is `""`, and so is that of `config.workflow_invalid`, `job.outputs` and `job.annotations`. The rule holds for `env.*` only; for the others the next step is in `hint`.
5. **Line 15: "A failure with `step` 0 happened before the first step"**: `job.outputs` and `job.annotations` have `step` 0 and come after the last step.
6. **Line 362: "`result.warnings` has one `task cache: <job>: hit|miss|off: <why>` line per declared job"**. With a changed work tree, `--strict`, `--hosted` or `--no-cache` it is one line for all jobs, `task cache: off for a, b: ...`. A program that looks for `task cache: a:` finds nothing.
7. **Line 362: "the working directory of each `run` step ... [is] in the key"**. A changed file in the `working-directory` of a step is a hit when no input matches it. Only the existence of the folder is checked. Read as written, the sentence promises more safety than there is.
8. **Lines 14-18 have no commit after `lci init`**, see the issue on getting-started.md. The text that `lci init` writes into `AGENTS.md` does not say either that this file must be committed before `lci push`.
9. **Step 5 "run the command in `error.hint`"**: see cli-contract.md; several hints hold no command.

**Repro** (items 1, 2 and 3; fixture `my-min-start`)

```sh
{clone('my-min-start')}lci run --json > green.json; echo "exit $?"      # exit 0
python3 -c 'import json; r=json.load(open("green.json"))["result"]; print(len(r["annotations"]), r["annotations_omitted"])'   # fewer than 40
lci run --no-cache --memory-headroom 100 --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["scheduler"])'   # parallel: 1
printf 'on:\\n  workflow_dispatch:\\n    inputs:\\n      n: {{type: number}}\\njobs:\\n  t:\\n    runs-on: ubuntu-latest\\n    steps:\\n      - run: echo "n=${{{{ inputs.n }}}}"\\n' > .github/workflows/num.yml
lci run --workflow num.yml --event workflow_dispatch --inputs '{{"n":"z"}}'; echo "exit $?"    # exit 0
```

**Versions:** {V}
""", "documentation")

add("my11", "",
"(docs) install.md and README.md: the tag `v0.1.0` does not exist, so `git checkout v0.1.0` and `go install ...@v0.1.0` fail for a new user",
f"""
install.md says "Releases are git tags (`v0.1.0`)" and has `git checkout v0.1.0` in both install blocks (lines 16 and 35) and `go install github.com/sankalphs/lci/cmd/lci@v0.1.0` (lines 67 and 74). README.md has the `go install` line too (line 31).

**Actual:** the repository has no tag:

```
$ gh api repos/sankalphs/lci/tags --jq length
0
$ git checkout v0.1.0
error: pathspec 'v0.1.0' did not match any file(s) known to git
```

A new user who follows the block stops at its second command. After `go install` fails, the troubleshooting table sends the user to `GOPRIVATE` and to the access rights, which are not the problem (from the text; `go install` was not run against GitHub).

**Expected:** a tag `v0.1.0` on the remote, or `git checkout main` and `@main` in the text.

What was tested and holds: `scripts/install.sh` (`--prefix`, a second run, exit codes 2 and 3, no change after an error, the `export PATH` line), `scripts/build.sh -o`, and the version table with a local tag (at the tag, 3 commits after it, no tag, uncommitted changes).

**Repro**

```sh
gh api repos/sankalphs/lci/tags --jq length       # 0
git clone -q --depth 1 https://github.com/sankalphs/lci.git r && cd r && git fetch -q --tags --depth 1
git checkout v0.1.0                               # error: pathspec
```

**Versions:** {V}
""", "documentation")

add("my12", "my-min-oddnames",
"(low) cli-contract.md: \"Every hint names a concrete next command\" does not hold for nine hints, and the escape for a backslash in `--job` finds no file with a backslash, so `lci run --failed` cannot rerun it",
f"""
1. **Lines 30 and 150: `error.hint` is "the next command to run", "Every hint names a concrete next command with real flags; a test checks the registry, the `WithHint` literals and real error output".** An agent that runs the hint as agents.md says gets nowhere with these:

   | hint | place |
   |---|---|
   | `install gh, or use --event-file` | `internal/cli/replay.go`, `cmd_plan.go` |
   | `unset LCI_TOOLCHAINS, or set it to download or local` | `internal/cli/cmd_run.go` |
   | `declared inputs: b, c` | `internal/planner/inputs.go` |
   | `give it: --inputs '...'` | `internal/planner/inputs.go` |
   | `update the branch from <base>, then run again` | `internal/cli/replay.go` |
   | the hints for a missing bash, a bad line in a secret file, a duplicate leg | `internal/shell/bash.go`, `internal/config/config.go`, `internal/runner/duplicate.go` |
   | `lci help --json` for a bad `boolean` or `choice` value: a command, but the help has nothing on the inputs of the workflow | `internal/planner/inputs.go` |

   The test walks the `WithHint` literals; a hint that is built at run time is checked only where a test sees the real error output (`internal/cli/hintcheck_test.go`), and most of these are built at run time.
2. **Line 73: "In `--workflow` and `--job`, write `\\,` for a comma ... and `\\\\` for a backslash".** For a file `b\\c.yml`, which Linux and GitHub allow ({RUN}51517988116), `lci run --job 'b\\\\c.yml/test'` is `usage.unknown_job`, and `error.details.known` lists `b\\c.yml/test`. `--workflow` with the same name fails as well. `lci run --failed` uses the same path: after a failure of this job it exits 2.
3. **The logs hint of a file name that starts with a dash** (`-dash.yml`) is `lci logs -dash.yml/test --step 1 ...`, which is `usage.unknown_flag`. `lci logs --step 1 -- -dash.yml/test` works.
4. **Lines 45 and 51:** `lci watch` takes `--events` too, and the list of events lacks `leg.delayed`.

Items 2 and 3 need rare file names; they are here because the document promises them.

**Repro** (items 2 and 3)

```sh
{clone('my-min-oddnames')}lci run --json                                    # both jobs fail as planted
lci run --job 'b\\\\c.yml/test' --json; echo "exit $?"   # exit 2, usage.unknown_job
lci run --failed --json; echo "exit $?"           # exit 2, usage.unknown_job
lci logs -dash.yml/test --step 1; echo "exit $?"  # exit 2, usage.unknown_flag
```

**Versions:** {V}
""")

add("my13", "",
"(docs, low) ARCHITECTURE.md: internal/runner imports internal/act too, the package table lacks fswatch, ordinal and sysmem, and the envelope example has a hint that lci never prints",
f"""
Checked against the source at e0abca6:

- Line 68: "Only `internal/workflow` and `internal/expr` import `internal/act`." `internal/runner/matcher.go` imports `internal/act/exprparser`.
- The package table (lines 34 to 66) has no row for `internal/fswatch` (the native watcher of ADR 0101), `internal/ordinal` and `internal/sysmem` (the memory reading of ADR 0096).
- Line 74: the example has `"code":"run.job_failed"` with `"hint":"lci logs build --step 3"`. The hint of that code is "read result.failures ...". The logs command is in `result.failures[].hint` and always has `--run <id> --tail 0`.

**Repro**

```sh
git clone -q --depth 1 https://github.com/sankalphs/lci.git r && cd r
grep -rn 'lci/internal/act/' internal --include='*.go' | grep -v '^internal/act/' | cut -d: -f1 | xargs -n1 dirname | sort -u
for p in fswatch ordinal sysmem; do grep -c "internal/$p" docs/ARCHITECTURE.md; done    # 0 0 0
```

**Versions:** {V}
""", "documentation")

add("my14", "",
"(docs, low) Help texts: `uninstall` keeps quiet that a java folder in LCI_TOOL_CACHE is removed, `--inputs` promises a type check for numbers, `--require-parity` and `guard.incomplete` leave out the vars, token and concurrency gaps",
f"""
Texts that `lci help --json`, `lci schema` and the generated tables of cli-contract.md share:

- **`lci help uninstall`**: with LCI_TOOL_CACHE, `--purge` "removes only the go, node and python directories there". `toolcache.Managed` is go, java, node and python, so a `java` folder goes too. LCI_TOOL_CACHE can be a folder that other programs use, for example the tool cache of a self-hosted runner. From the code only (`internal/cli/cmd_uninstall.go`, `internal/toolcache/toolcache.go`); the command was not run.
- **`--inputs` of `plan`, `run` and `watch`**: "a value of the wrong type ... [is an error]". A `number` input accepts every text (ADR 0106, as GitHub).
- **`--require-parity`** and the meaning of **`guard.incomplete`** list "a skipped action or step, an unsupported job, a leg on a substituted OS or a tool version mismatch". `vars:<NAME>`, `token:<job>` and `concurrency:<job>` give exit 4 as well.
- **LCI_TOOL_CACHE** is only in the help of `tools` and `uninstall`. **LCI_STATE_DIR**, **LCI_SLOTS** and **LCI_ACTIONS_URL** are in no help text, README or guide, only in ADRs. A user with a read-only `.git` needs the first one.
- No user document lists the keys of `.lci.yml` with their values. The only full list is the hint of `config.unknown_key`. The keys `secret_file`, `shells.bash`, `reuse`, `os_policy` and `memory_headroom` are only named in flag texts.

**Repro**

```sh
git init -q -b main r && cd r && mkdir -p .github/workflows && printf 'on: push\\njobs:\\n  t:\\n    runs-on: ubuntu-latest\\n    steps:\\n      - run: echo "${{{{ vars.X }}}}"\\n' > .github/workflows/ci.yml
git add -A && git commit -qm init
lci run --require-parity --json; echo "exit $?"      # exit 4, gap vars:X
lci help run | grep -A3 -e --require-parity          # does not name it
lci help uninstall | grep -n 'go, node and python'
```

**Versions:** {V}
""", "documentation")

add("my15", "",
"(low) `lci cache info` and `lci cache clean` do not know the folder of fetched remote actions: with `remote_actions: true` no command shows or empties it and it has no limit (822 MB after planning about 1,100 small workflows)",
f"""
**Expected:** `lci help cache`: "Show or clean what lci keeps on disk", "info lists five areas". The schema of `areas` says "info: every area". README: "`lci cache info` shows the disk use". The other stores have a limit (`actions` 10 GiB, `npm`, 20 runs) or a command that empties them.

**Actual (lci):** with `remote_actions: true` lci downloads each action repository, one copy per commit, into `LCI_ACTIONS_DIR` (default `<user cache dir>/lci/actions`). Already `lci plan` does it. `lci cache info` has no line for this folder, `lci cache clean` has no flag for it (from the code, not run), and nothing removes old commits. A workflow that uses `@main` or `@v4` adds a copy each time the ref moves. In a test that planned about 1,100 small workflows, 822 MB came together. The line `actions` of `cache info` is another store, the one of `actions/cache --actions-cache persist`, so a user who sees `actions ... (none)` thinks that there is nothing.

What frees it today is `rm -rf` by hand, or `lci uninstall --purge` (from the code), which removes the tool cache too.

**Likely cause:** `internal/cli/cmd_cache.go` lists tools, legs, runs, actions and npm; `internal/remote` has no eviction. ADR 0093 says nothing on cleaning up.

**Repro**

```sh
export LCI_ACTIONS_DIR="$PWD/fetched"
git init -q -b main r && cd r && mkdir -p .github/workflows && printf 'on: push\\njobs:\\n  t:\\n    runs-on: ubuntu-latest\\n    steps:\\n      - uses: actions/stale@v9\\n      - uses: actions/labeler@v5\\n' > .github/workflows/ci.yml
printf 'remote_actions: true\\n' > .lci.yml && git add -A && git commit -qm init
lci plan                       # fetches both
du -sh "$LCI_ACTIONS_DIR"
lci cache info                 # the folder is not in the list
```

**Versions:** {V} 5b2d0a9 does the same.
""")

json.dump(I, open(os.path.join(HERE, "issues-my.json"), "w"), indent=1, ensure_ascii=False)

C = {}
C["my_c1264.md"] = f"""The same sentence is in two more places, and there it is what an agent reads first:

- the text that `lci init` writes into `AGENTS.md` and `.claude/skills/lci/SKILL.md` (`internal/initcmd/guide.go`): "3. Fix the code and commit. Run `lci run --json` again; passed legs come from the cache.";
- docs/agents.md, step 3 of the loop.

After a commit the tree is another one, so no leg comes from the cache (only `lci run --failed`, or a job in `task_cache`). Files that `lci init` wrote before keep the text until the command runs again.

{V}
"""
C["my_c1143.md"] = f"""One more command has this gap: `lci hook install` in a repository that git refuses says `usage.invalid_cwd`, "... is not in a git repository", exit 2, with the hint `lci hook install --cwd <repository>`. `lci run`, `plan` and `status` say `env.git_refused` with the `safe.directory` command. `lci logs`, `lci trace` and `lci run --failed` say `usage.no_run`.

Repro, as root: `git clone ... r && cd r && chown 1000 . .git && lci hook install --json`.

Likely cause: `internal/hook/hook.go` turns every error of `git rev-parse` into `usage.invalid_cwd`.

{V}
"""
for k, v in C.items():
    open(os.path.join(HERE, k), "w").write(v)
print(len(I), [(x["key"], len(x["title"])) for x in I])
