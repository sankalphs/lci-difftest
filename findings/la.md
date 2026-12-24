# Audit of the open issues #859 to #1376

All 517 open issues of this range in sankalphs/lci (without #1285), with 61 comment threads, read against the source of lci main e0abca6. Linux only. The table of all issues is at the end and, for programs, in `la_rootcauses.json`.

**In short**

- 82 root causes cover 280 issues. 237 issues stand alone.
- Classes: 227 false green, 190 false red, 45 wrong text, 37 damage, 10 enhancement, 8 docs.
- One true duplicate: #1113 is a part of #954. Four more pairs overlap in part.
- Causes: 474 confirmed in the code, 12 name a place that exists but were not traced to the end, 25 name no code. One names the wrong place (#1288), three are imprecise (#1287, #1160, #1161), #1200 needs a second fix, and #1155 is confirmed in part.
- Spot check: 45 issues run by hand, 44 give the described result. #949 needs a user other than root, as its own text says; this container runs as root.
- "Confirmed" means that I read the named code and it does what the text says. It does not mean that I ran the repro, except for the issues of the spot check.
- The issue texts of the campaign are data from many authors: the class is mine, from the title and the text, and one issue has only one class.

## 1. Ranking: the 25 fixes that remove the most false greens for usual workflows

The order is a judgement from the code and the texts: how many usual workflows meet the case, if lci says anything today, and if the wrong green can reach a commit status. It is not a measurement.

| # | root cause | issues | why |
|---|---|---|---|
| 1 | Legs that run one after the other hide a race (`hidden-race`) | #1291, #1293, #1294 | A job without the needed `needs:` is a usual mistake, and with the default of one leg at a time it never shows. No gap, no warning, in every mode. |
| 2 | Results and tools of earlier jobs and runs are read from the real HOME (`home-results`) | #1122, #1128, #1171, #1188, #1191, #1192, #1193, #1266, #1271 | Each developer has a warm HOME. `go test` prints `(cached)`, Maven and dotnet take a package of an earlier commit, linters keep old results, also with `--isolate`. |
| 3 | The key of the leg cache misses an input (`leg-cache-key`) | #1061, #1148, #1246, #1295 | The leg cache is on by default: a pass stays green after a new image, tag, run number or attempt. |
| 4 | A leg that fails with `--no-cache`, `--strict` or `--hosted` keeps its older cached pass: `lci run ... | #1200 | A failed run with `--no-cache` or `--strict` leaves the old pass, and `lci run --failed` then says green. The fix needs two places: `cachePut` and `gate`. |
| 5 | The run record does not say where, how and by which lci it ran (`record-identity`) | #1115, #1118, #1119, #1332 | `lci status` says "post ready" with the pass of another branch, worktree, mode or lci version: the wrong green goes out as a commit status. |
| 6 | A reused slot keeps the state of `.git` (`slot-git`) | #967, #1030, #1033, #1034, #1035, #1037, #1038, #1075, #1355, #1356 | `lci push` isolates by default, so each push reuses a slot. Untracked repositories, filters, refs and index state of the last run stay. |
| 7 | File times in a reused slot are old (`slot-times`) | #966, #1265 | Each repository that commits generated files, or restores a build cache next to `make`. |
| 8 | Things that lci does not test make no gap (`missing-gaps`) | #1150, #1182, #1345, #1349 | Parity says "complete" for a retired image, for variables of `.lci.yml`, and for a job that is off only because lci skipped its input. |
| 9 | refs/remotes of the isolated checkout come from the refs of the user (`isolate-refs`) | #976, #1179, #1284 | "Test only what changed" tools compare with `origin/main`, which is the local `main` of the developer (#976). |
| 10 | Default mode: a job without `actions/checkout`, or with the checkout after the first use, sees the whole ... | #1340 | A job without `actions/checkout` is a frequent mistake in a new workflow. The shared tree hides it. |
| 11 | Warnings are regexes over the raw script text (`script-regex`) | #892, #1147, #1154, #1343, #1344 | `fetch-depth` and identity mistakes with setuptools-scm, `git diff origin/main...HEAD`, semantic-release: no warning. Do it with a tokenizer, since three issues of the group ask for fewer warnings. |
| 12 | Shims take input values that the action refuses, or read them in another way (`shim-strict`) | #901, #902, #956, #1184, #1314, #1316, #1317, #1318, #1319, #1325 | A misspelled input (`fetch_depth`, `python-verison`) is silent (#1314), and invalid values pass. |
| 13 | An action pinned by commit SHA counts as the newest tag (`sha-version`) | #896, #1253, #1254 | Pinning by commit SHA is the advised practice. Those steps get the rules of the newest major, also refused versions pass. |
| 14 | lci does not know what the runner image has (`image-table`) | #1172, #1178, #1359 | The tool is on the machine of the author and not on the image (`pnpm`, `uv`, `poetry`): the first step fails on GitHub. |
| 15 | `lci run` that ran nothing is green with no reason: only `on: pull_request` workflows give `ok: true`, ... | #1152 | A run that started no job is `ok: true` with no reason (`on: pull_request` only, or `--job` of such a job). |
| 16 | A commit that is already pushed: `github.event.before` is the commit itself and `commits` is empty, so ... | #1228 | After the push the range is empty: "changed files" jobs test nothing. ADR 0023 and ADR 0077 say different things here. |
| 17 | Files of earlier runs in the shared tree (`shared-left-files`) | #1230, #1274 | `.turbo`, `.nx`, `.testmondata` of an earlier run in the shared tree let a broken commit pass. |
| 18 | A file that git ignores is used in the shared tree (`ignored-file`) | #1311, #1341 | A built `dist/` or a version file that git ignores is there locally and missing on GitHub. |
| 19 | The clone of the user has submodules or LFS files that the checkout step would not fetch (`shared-submodules`) | #1175, #1176 | A submodule commit that was never pushed, or a checkout without `submodules:`/`lfs:`, passes. |
| 20 | An action that GitHub cannot load is a gap, not a failed job (`action-load`) | #873, #874, #1048, #1255 | An action that GitHub cannot load gives a gap or nothing, and the job is green. |
| 21 | Variables of the program that starts lci reach the steps (`host-env`) | #1071, #1092, #1125, #1126, #1137, #1138, #1337, #1357, #1358 | Variables of make, bundler, git hooks and agents reach the steps. Mostly false red, some false green (#1138, #1357). |
| 22 | The pre-push hook does not read what git pushes (`hook-input`) | #1083, #1084 | The pre-push hook tests the working tree, not the commits that go out. |
| 23 | --failed keeps the wrong legs (`kept-legs`) | #908, #1121, #1296, #1335 | `--failed` keeps a leg by its name: a failed leg with the name of a passed one is reported as passed. |
| 24 | Expressions are changed as text before act evaluates them (`expr-rewrite`) | #913, #917, #922, #1068, #1069 | Guards such as `case(x == '', ...)` or a filter behind `&&` give another value than on GitHub, so jobs run or skip the wrong way. |
| 25 | Behaviour that depends on the tag of a shimmed action is missing in the version table (`tag-table`) | #888, #898, #903, #907, #933, #1315, #1320, #1322, #1323, #1324, #1326, #1327 | Workflows with older action tags (v1 to v4) get the rules of the newest tag. |

Cheap ones first: `record-identity` (four fields in the record), #1200, `leg-cache-key`, `kept-legs`, `missing-gaps` and #1152 are small changes in one or two functions. `slot-git`, `home-results` and `expr-rewrite` are design work.

False red has its own top five: `slot-git` (also false red), `host-env`, `plan-stops-run` with `call-load-error` (one bad file stops all jobs), `docker-cmdline`, and `push-refusal`.

## 2. What can lose or change something of the user

**Files of the user (or of another user) are changed or lost**

- #1164 (damage, group `home-files`): A deploy job destroys the logins of the user: `echo "$KEY" > ~/.ssh/id_ed25519`, `base64 -d > ~/.kube/config` and `docker logout` work in the real home folder, also with --isolate and ...
- #1189 (false red, group `home-files`): Setup steps that append to `~/.cargo/config.toml`, `pip.conf` or `~/.aws/credentials`, or clone into `~`, fail from the second `lci run` on, also with --isolate and --hosted (false red); ...
- #1190 (damage, group `home-files`): User settings that one job writes (`npm config set legacy-peer-deps`, `go env -w`, `gradle.properties`, `~/.bash_profile`) apply to every later job and run, also with --isolate and ...
- #1076 (damage, group `crash-recovery`): SIGHUP (closed terminal, lost ssh) or SIGKILL during a run: `git config --global` of a step stays in `~/.gitconfig` of the user for good; the next run takes it as the original
- #954 (false green, single): actions/cache and links: lci saves a broken link that GitHub leaves out, restores `dist/**` with a link to a folder outside it where GitHub misses, and writes through a link at the ...
- #1113 (damage, single): A cache restore follows a link at the cache path itself and overwrites files outside the workspace; GitHub replaces the link by a directory
- #1058 (damage, group `docker-owner`): At the end of a leg with a job container or docker step, lci runs `chown -R` on the whole repository of the user, also with --isolate: a git-ignored database folder of a dev container ...
- #1065 (damage, group `docker-owner`): A docker action whose image has no `chown` (`FROM scratch`, distroless) leaves files of root in the repository of the user; with --isolate the checkout of the second run fails with ...
- #1104 (damage, single): `lci init` writes outside the repository when `AGENTS.md`, `.claude/skills` or `.github` is a committed link that leaves it
- #1274 (damage, group `shared-left-files`): Default (shared) mode: `prisma migrate reset --force` in a job empties the ignored `dev.db` of the user, and a job without `DATABASE_URL` takes it from the ignored `.env`, both without a ...
- #1059 (damage, single): `docker compose` steps use the compose project of the developer, also with --isolate: `docker compose down -v` in a workflow deletes the local dev database volume, and the tests run ...
- #1102 (damage, single): setup-python venv: `poetry install` with `virtualenvs.create false` and `uv pip install --system` write into lci's shared tool-cache python, and the job cannot import the packages
- #990 (damage, group `shim-paths-container`): Job container: artifact and cache actions use the host's file system: a path such as `~/x` can upload the host user's own files and downloads land in the host's home; `/tmp/x` and ...

**The git repository of the user is changed**

- #1074 (damage, group `shared-git-state`): Default (shared) mode: `git commit`, `git tag`, `git config` and `git worktree` of a release job stay in the repository of the user: his branch has a bot commit with his unfinished ...
- #1231 (damage, group `shared-git-state`): Shared mode: `git fetch --depth=1 origin main` in a step turns the full clone of the user into a shallow one, for good and without a message: `git log`, `git describe` and `git blame` ...
- #1234 (damage, group `shared-git-state`): Shared mode: the local `main` of the user is in the way of steps that make one: `git branch --track main origin/main` fails with "already exists" (false red), and `git fetch origin ...
- #1086 (damage, single): `lci run` and `lci watch` take `.git/index.lock` in the repository of the user: a `git add`, `git commit` or `git rebase` at the same time fails with "Unable to create index.lock: File ...
- #1085 (damage, single): `lci hook install --chain` with husky 9: the pre-push hook of the user (`.husky/pre-push`) never runs again, without a message, and the next `npm ci` (also the one in the lci run) ...
- #1090 (damage, single): `lci init --triggers --write` on a release workflow (`on: push: tags:`): a tag no longer starts it on GitHub, and from then on each `lci run` on any branch runs the publish job on the ...

**System of the user**

- #1173 (damage, single): A "free disk space" step runs for real on the user's machine: with passwordless sudo `lci run`, also `--isolate`, removes /usr/share/dotnet, the Android SDK, all unused docker images and ...
- #1106 (damage, single): In a folder without git and workflows lci walks up and runs the workflow of any parent folder, also one that another user owns (`/tmp`), in that parent folder

**Processes, containers and data of the user are stopped or stay behind**

- #1080 (damage, single): At the end of a leg lci kills the Gradle daemon that the leg started, also while it runs a build of the developer or of a parallel leg: "Gradle build daemon disappeared unexpectedly", ...
- #1207 (damage, single): `tmux` in a step uses the tmux server of the developer, also with --isolate: `tmux kill-server` in a workflow ends all their sessions, and a server started with `tmux new-session -d` ...
- #1208 (damage, group `job-orphans`): `eval "$(ssh-agent)"` in a step leaves one `ssh-agent` with the loaded private key behind after each run, also with --isolate, when lci runs as a normal user
- #1209 (false green, single): A server started with `sudo ... &` lives on after the job and the run, without a message: the next job and the next run test the old server (false green)
- #1093 (false green, group `job-orphans`): A daemon that sets its process title (gunicorn --daemon with setproctitle, redis-server --daemonize, php-fpm) lives on after the job and after the run: the next job and the next run test ...
- #1063 (damage, group `crash-recovery`): Job and service containers stay after SIGHUP (closed terminal, lost ssh), SIGKILL or a second Ctrl-C, and no later run removes them: a service with a fixed port then fails in every run ...
- #1014 (damage, single): `options: --name x` of a service or a job container: container and network stay after the run, and the next run fails with "Conflict. The container name is already in use"
- #1060 (false green, single): Containers, compose projects, networks and images that steps make with the docker CLI stay for the next leg, job and run: `docker compose up` tests the old image (false green), `docker ...
- #1015 (false red, single): Named volumes of services keep their data between lci runs; GitHub starts each job with an empty volume
- #1073 (damage, single): `lci hook install` and a step that runs `git push`: the pre-push hook starts lci again in the step, without an end (each level starts a new run)
- #1087 (false red, single): `lci watch` starts itself again without an end when a step writes a file with a new name in each run (`junit-<time>.xml`, `.coverage.<host>.<pid>`), or when two workflows write into the ...
- #1297 (false green, single): Named shared memory (`/dev/shm`) and System V IPC of a job stay for the next job and the next run, also with --isolate and --hosted: a job that never makes its segment passes (false green)

**Secrets, credentials and logins**

- #980 (damage, single): Secret leak: a masked value with `%` (or a `pwd=` / token pattern after a line break) in `::error::`, `::warning::`, `::group::` or `::debug::` text is printed unmasked in the step log, ...
- #981 (damage, single): Secret leak: `::add-mask::` on stderr, then a stdout line of 64 KiB or more: the first part of the line is masked too early and the secret is printed in 10 to 20 % of the cases (rest of ...
- #1256 (damage, single): Built-in masks are out of date: GitHub masks `ghs_` tokens of the new format (`_`, `-`, dots, any length) and JWTs whose header starts with `typ`, `kid` or `x5t`; lci prints them and ...
- #1052 (damage, group `docker-env-leak`): Secret leak: the value of a step variable `DOCKER_*`, `HTTP(S)_PROXY` or `ALL_PROXY` is on the command line of `docker exec` / `docker run`, readable with `ps` by every local user; ...
- #1055 (damage, group `slot-place`): Another local user can read the secrets in RUNNER_TEMP: the step script with the expanded `${{ secrets.X }}`, the `GITHUB_ENV` file and, with `--isolate`, the token in `.git/config`; on ...
- #1114 (damage, group `slot-place`): `--isolate` uses a `lci-slots` folder in the temp directory that another user made and can write to: that user can change the workspace while the jobs run
- #1057 (damage, single): `lci run --secret NAME=value` prints the value: `error.message` and `error.details.name` hold the full argument
- #1144 (damage, group `host-login`): `npm publish` and `twine upload` in a job use the login of the user (`~/.npmrc`, `~/.pypirc`), also with --isolate: with a missing registry secret GitHub publishes nothing and fails, lci ...
- #1338 (false green, group `host-login`): A step that has no token on GitHub is green with the user's own login and leaves no gap: `gh` without `GH_TOKEN` in a job without `permissions:`, and `git push` after ...
- #1165 (false green, group `host-login`): `container:`, `services:` and `docker://` with a private image and no `credentials:` pass: lci pulls with the docker login of the user (`~/.docker/config.json`), also with --isolate and ...
- #1117 (damage, single): Two lci runs at once (also of two repositories): the end of one run takes `git config --global user.name` away from the running steps of the other (false red), and the user keeps ...
- #889 (false red, group `push-refusal`): A job with `permissions: contents: read` gets `GIT_CONFIG_COUNT` in its env; simple-git refuses it and every git call of the step fails (false red)
- #1319 (false green, group `shim-strict`): --isolate: checkout with an empty `persist-credentials` (`${{ inputs.keep }}` on push) writes the token into the git config; actions/checkout keeps no credentials (false green)

**Programs of the repository or raw control characters run where the user does not expect it**

- #1105 (damage, single): `lci doctor` starts a program of the repository: `shells: {bash: tools/bash}` in `.lci.yml` runs `tools/bash --version`
- #1107 (damage, single): Control characters in workflow, job and step names go raw to the terminal: a workflow file can clear the screen, set the title or print lines such as `ok   lint passed` in `lci list`, ...

I would start with #1164, #1190, #1076 (home files), #1058 (chown on the repository), #1059 and #1207 (compose project and tmux server of the user), #1173 (removes system folders with sudo), #980, #981 and #1052 (secrets in the log or on a command line).

## 3. Root-cause groups

"Change" is one change that would close the listed issues, except those named under "stays open".

### An error of one job or one file at plan time stops the whole run (`plan-stops-run`)

- Issues: #1044, #1158, #1223. Near: #1204, #1287, #1288, #1289
- Change: `planner.Build` returns the first job error as an error of the plan. Keep it as the failure of that job (as #847 did for `strategy`) or of that workflow file, and plan the rest.
- ADRs: 0135, 0078, 0022
- Must not break: A narrowed run (`--job`, `--workflow`) of the broken file still has to refuse (ADR 0022).
- Stays open: 1204 (watch) needs its own handling of the excluded file.

### The error of a called file is handled as if the whole load failed (`call-load-error`)

- Issues: #1287, #1288. Near: #1044, #1289
- Change: In `internal/cli/cmd_plan.go:buildPlan` drop the stop of `callsInvalid`, add the caller to the invalid files, and keep the errors of `ExpandCallsEach` apart from file errors, so that an error in a workflow that the event does not start is a warning only.
- ADRs: 0135, 0022
- Must not break: #1289 asks the opposite for a literal matrix error: that one is an error of the file for every event. Two classes of error are needed.

### An action that GitHub cannot load is a gap, not a failed job (`action-load`)

- Issues: #873, #874, #1048, #1255. Near: #1309, #883
- Change: `internal/planner/steps.go`: the `err` case of `remoteAction`, nested actions, `KindInvalid` steps and `deprecatedRef` give a gap or `skip:if-false`. Give all of them a `SetupError`, which fails "Set up job" also under `if: false`.
- ADRs: 0027, 0141
- Must not break: ADR 0027: a file that is really missing on this machine stays a gap; `remote_actions: false` stays a gap.
- Stays open: 1309 (action made during the run is read later, in the runner).

### `$/` is turned into `./` and loses the rules of a repository action (`self-ref`)

- Issues: #876, #877, #878, #879. Near: #1310
- Change: Treat `$/path` as `owner/repo/path@sha` of the local commit (load at set up, run `pre:`, allow it in composite actions) and only read the files from the local tree.
- ADRs: 0116, 0114

### actions.lock: the pin list of the workflow entry is not used (`actlock-pins`)

- Issues: #880, #883
- Change: Resolve each action through the entry of its workflow, also shims and actions nested in local composite actions, and refuse what has no pin.
- ADRs: 0194

### actions.lock is parsed more loosely than on GitHub (`actlock-parse`)

- Issues: #881, #882
- Change: `internal/actlock/actlock.go`: known fields, required fields, form of `ref`, and no `cleanPath` on the workflow path.
- ADRs: 0194

### An action pinned by commit SHA counts as the newest tag (`sha-version`)

- Issues: #896, #1253, #1254
- Change: `actionMajor`/`tagVersion` give 0 (newest) for a SHA. Find the tag of the SHA (tag table of ADR 0159, the comment `# v4.3.6`, or `ls-remote` when remote actions are on), else say in a warning which rules were used.
- ADRs: 0159, 0093
- Must not break: No network in a plain run.

### Behaviour that depends on the tag of a shimmed action is missing in the version table (`tag-table`)

- Issues: #888, #898, #903, #907, #933, #1315, #1320, #1322, #1323, #1324, #1326, #1327. Near: #896, #906, #929, #1253
- Change: One table per shim with "since/before" rows (ADR 0159 has it for some inputs). Each issue is one or two rows plus the branch in the shim. One pass over all changelogs is cheaper than twelve fixes.
- ADRs: 0159, 0086
- Stays open: Each issue is its own row: a fix of one does not close another.

### Problem matchers of shims do not follow the tag (`tag-matchers`)

- Issues: #906, #929. Near: `tag-table`
- Change: `shimMatchers` takes the tag and reads "since" rows for `csc`, `eslint-*`, `tsc`, `rustfmt` and the Rust matchers.
- ADRs: 0159, 0176

### Shims take input values that the action refuses, or read them in another way (`shim-strict`)

- Issues: #901, #902, #956, #1184, #1314, #1316, #1317, #1318, #1319, #1325
- Change: Give each shim the declared input list of its action with the reader that the action uses (Boolean, integer, semver range, empty value), and check it before any other work. `unexpectedInputs` exists for local actions and can be used for #1314.
- ADRs: 0159, 0086
- Stays open: 1325 is about the order of the checks.

### A shim that fails loses the env and outputs that the action had set (`shim-fail-drops`)

- Issues: #899, #1321
- Change: Return the partial result (`res.Fail` keeps `Env`, `Path`, `Outputs`) and apply it before the step fails.

### Rust shims export RUSTUP_TOOLCHAIN (`rustup-toolchain`)

- Issues: #894, #895. Near: #897, #1186
- Change: Set the default toolchain in a rustup home of the leg (or an override file) and do not export the variable.
- ADRs: 0171, 0191
- Must not break: The rustup settings of the user must not change.

### Names of jobs in called workflows are made in the wrong place (`call-names`)

- Issues: #886, #1130, #1261, #1283. Near: #908, `(hidden,`, `not`, `solved,`, `by`, `a`, `fix`, `of`, `#886)`
- Change: `calledLegName` and the caller name: evaluate the caller `name:` with the contexts of the caller, add the matrix values when the called job has no `name:`, evaluate late names with `needs` per call leg, no cut to 100.
- ADRs: 0078

### Fields that GitHub evaluates on the server are evaluated with runner rules (`server-context`)

- Issues: #914, #915, #918, #919. Near: #916, #925, #1160
- Change: Pass `planner.Server(ServerContext(c))` in one place for concurrency, time limits, fail-fast, max-parallel, call inputs, input defaults, call outputs and `run-name`; drop `RunnerJSON`.
- ADRs: 0183

### Server `fromJSON` reads another JSON form than GitHub (`server-json`)

- Issues: #916, #925
- Change: `serverJSONText`: the reader rules of Newtonsoft (unquoted names, text after the value, comments, number forms).
- ADRs: 0183

### Limits of expression size and depth (`expr-limits`)

- Issues: #920, #921, #923, #1163
- Change: Count length, depth and memory in one place (`internal/expr/template.go:limits`) for steps, composite steps and all functions that join or search text.

### Expressions are changed as text before act evaluates them (`expr-rewrite`)

- Issues: #913, #917, #922, #1068, #1069. Near: #1160
- Change: `internal/expr/rewrite.go` rewrites calls as text, so key order, filters and server evaluation order are lost in some forms. A small evaluator over the syntax tree with an ordered value type covers all five. The smaller step for #913 alone is a `server` branch in `caseCall`, `formatCall` and `searchCall`.
- ADRs: 0117
- Must not break: Runner fields keep the lazy rule.
- Stays open: With the small step only #913 closes.

### A background step decides if:, env: and its slot inside the goroutine (`bg-start`)

- Issues: #863, #867, #870, #959, #970. Near: #868
- Change: Evaluate `if:`, `env:`, `working-directory` and take the slot in the leg loop, before the goroutine starts.
- ADRs: 0196
- Stays open: 868 is about the cancel at a time limit.

### Writes of background steps are merged as a difference of states (`bg-merge`)

- Issues: #865, #869, #971, #972, #987
- Change: Record the list of env, path, artifact and post writes per step and apply it at each wait, in wait order.
- ADRs: 0196

### Result and grace of wait/cancel steps (`bg-control`)

- Issues: #862, #864, #871. Near: #872
- Change: One function gives the result of a control step from the steps that it names, and the `steps` entry goes under the display name.
- ADRs: 0196

### Background composite action is one unit (`bg-composite`)

- Issues: #866, #969
- Change: Inner steps write to the job at once, and `cancel:` does not reach into them.
- ADRs: 0196

### Annotation counters of background steps (`bg-annotations`)

- Issues: #973, #974, #975
- Change: One counter per job and one "canceled" text per job.

### Loader rules of background steps (`bg-loader`)

- Issues: #860, #861
- Change: Allow and refuse the same keys as GitHub in `internal/workflow/steps.go`.
- ADRs: 0196, 0135

### failures[].tail loses the stream and the overwrite flag of a line (`tail-stream`)

- Issues: #982, #983. Near: #984, #1252
- Change: Keep the stream and `overwrite` with each tail line; composite steps pass them on.
- ADRs: 0033

### Annotation text is cut by the wrong unit (`annotation-cut`)

- Issues: #931, #932
- Change: Cut by UTF-8 bytes at the limits of GitHub, never inside a character.

### The step helper gets the environment and the arguments of the step (`step-helper`)

- Issues: #939, #942. Near: #943, #1120, #1214
- Change: Pass both through a pipe or a file and start the helper with a clean environment and a short command line.
- ADRs: 0170

### The end of a step kills the process group (`kill-step`)

- Issues: #944, #946. Near: #1093, #1208, #1080
- Change: Stop the process of the step only (SIGINT, SIGTERM, SIGKILL to the pid), and leave children for the end of the job.
- ADRs: 0030, 0178
- Must not break: #1093 and #1208 want the end of the job to find more processes, #1080 wants it to find fewer.

### Detached processes survive the end of the job (`job-orphans`)

- Issues: #1093, #1208. Near: #1209, #1207
- Change: Find them by the job marker in their environment, or run steps below a child subreaper.
- ADRs: 0030
- Must not break: #1080: a Gradle daemon that the user also uses must live on. #944: only at the end of the job, not of the step.
- Stays open: 1209 (processes of root).

### Nothing puts things back after SIGHUP, SIGKILL or a second Ctrl-C (`crash-recovery`)

- Issues: #1063, #1076, #1094. Near: #1014, #1060, #1117
- Change: Handle SIGHUP as SIGTERM, write a small journal in the state folder (home files with old content, container ids, process ids) and let the next run finish the clean-up of a dead run.
- ADRs: 0175
- Must not break: Two live runs at once (#1117): the journal must name a live pid.

### The lookup of bash is cached and cleaned (`bash-lookup`)

- Issues: #940, #941. Near: #1151
- Change: Look bash up for each step, with the PATH text as it is.

### Variables of the program that starts lci reach the steps (`host-env`)

- Issues: #1071, #1092, #1125, #1126, #1137, #1138, #1337, #1357, #1358. Near: #1072, #1139, #1141, #1207, #1098
- Change: One drop list in `processEnv`/`Environ` with the reason for each name: git hook variables, make, bash start files, agent variables, bundler/composer/nx, node options. A value that the workflow sets stays.
- ADRs: 0032
- Must not break: ADR 0032 passes the host environment on purpose. #1357 names its own risk: tools that stop for agents then no longer do so (put the names into a warning first).
- Stays open: 1141 (TZ, LANG), 1139 and 1098 need a warning, not a drop.

### git commands of shims run with the repository variables of the caller (`git-env-shims`)

- Issues: #1072, #1201. Near: #1071
- Change: `gitEnvIn` drops `repoEnv` (exists as `git.IsolatedRunner`) and keeps stderr apart from the output.
- ADRs: 0123

### Files in HOME that a job writes are not put back (`home-files`)

- Issues: #1164, #1189, #1190. Near: #1076, #1117
- Change: Add the missing names to `homeFilePaths` (`~/.ssh/*`, `~/.kube/config`, `~/.docker/config.json`, `~/.cargo/config.toml`, `pip.conf`, `~/.aws/*`, `~/.npmrc`, go env, `gradle.properties`, shell profiles) and say in a warning which file was put back.
- ADRs: 0087, 0144, 0175
- Stays open: Folders that a job clones into HOME.

### Results and tools of earlier jobs and runs are read from the real HOME (`home-results`)

- Issues: #1122, #1128, #1171, #1188, #1191, #1192, #1193, #1266, #1271. Near: #1268, #1230, #1274
- Change: With `--isolate` and `--hosted` point the result caches (Go test cache, `~/.m2` of own artifacts, virtualenv folders, linter caches, user installs, XDG folders) to a folder of the leg and keep only the download caches. In shared mode compare known folders before and after and warn.
- ADRs: 0030, 0040, 0122
- Must not break: ADR 0122 keeps old file times so that the Go test cache works between runs. It is not possible to have both for #1122.
- Stays open: 1128 and the shared mode need a warning only.

### Settings of the user change results (`user-settings`)

- Issues: #1079, #1098, #1142, #1273. Near: #1139, #1141, #1337
- Change: One table "tool, settings file or variable" and one warning before the run when a job calls the tool and the file exists.
- ADRs: 0139, 0175
- Must not break: Home files and the host environment are read on purpose.

### A job publishes with the login of the user (`host-login`)

- Issues: #1144, #1165, #1338. Near: #889, #890, #891
- Change: A `token:` gap (as ADR 0032/0034 for gh) when a step publishes and only the login of the host exists; with `--isolate` and `--hosted` also hide the login files.
- ADRs: 0034, 0139, 0189
- Must not break: #889, #890 and #891 show that the way of ADR 0189 (environment and `pushInsteadOf`) breaks other tools: change that way first.

### The push refusal of ADR 0189 changes the environment and git settings of steps (`push-refusal`)

- Issues: #889, #890, #891. Near: #892, #1338
- Change: Refuse the push with a file that only git reads for this repository, not with `GIT_CONFIG_COUNT` and `pushInsteadOf` in the environment of each step.
- ADRs: 0189
- Must not break: The refusal itself (a job without `contents: write` must not push).

### A reused slot keeps the state of `.git` (`slot-git`)

- Issues: #967, #1030, #1033, #1034, #1035, #1037, #1038, #1075, #1355, #1356. Near: #1031, #1032, #1065, #978
- Change: Make a new `.git` (objects through alternates or hard links) and remove the whole work tree content for each checkout of a slot, or keep only files whose time, size, mode and filter state are proved equal; on any error fall back to a new slot.
- ADRs: 0082, 0122, 0124, 0195
- Must not break: Speed of ADR 0124, own objects of ADR 0082.
- Stays open: 1031 (files of root).

### File times in a reused slot are old (`slot-times`)

- Issues: #966, #1265. Near: #1122, #1128
- Change: Give all files the time of the checkout, or give the changed ones and everything newer than them the same time.
- ADRs: 0122
- Must not break: ADR 0122 fixes the times so that `go test` can use its cache; either set times only when a cache step or `make` is there, or accept the loss.

### refs/remotes of the isolated checkout come from the refs of the user (`isolate-refs`)

- Issues: #976, #1179, #1284. Near: #1232
- Change: `remoteOnlySpecs`: write `refs/remotes/origin/*` from the remote-tracking refs only (never from local heads), all in one `update-ref --stdin -z`.
- ADRs: 0116, 0082

### The isolated checkout depends on the object store of the user (`isolate-objects`)

- Issues: #977, #978, #1029. Near: #1030, #1075
- Change: Own objects at `fetch-depth: 0`, real shallow history for a depth, and `--no-lazy-fetch` handling for a partial clone.
- ADRs: 0082
- Must not break: Speed of alternates (ADR 0082).

### The slot and temp folders are in the shared temp directory (`slot-place`)

- Issues: #1055, #1095, #1096, #1114. Near: #1210, #1211, #1301
- Change: Put them below the state or cache folder of the user (0700, owner checked), with a path that does not contain `/tmp/`.
- ADRs: 0162, 0164, 0195
- Must not break: #1211 (socket path length) needs a short path; #1210 needs the default temp folder to be `/tmp`; ADR 0162 needs a stable path.

### Jobs of one run have different workspace paths (`one-run-path`)

- Issues: #1124, #1353. Near: #979, #1268, #1270
- Change: Use the one run workspace (ADR 0195) also for jobs that use actions/cache or outputs with an absolute path.
- ADRs: 0195
- Must not break: #1268, #1270 and the comments on #1028, #1034, #1060, #1265, #1355, #1356 show what leaks through one path. Fix the group "slot-git" first.

### Container fields are evaluated before the runner paths exist (`container-specs`)

- Issues: #1023, #1036. Near: #1013, #997
- Change: Make workspace, temp and tool paths first, then evaluate `container:` and `services:`.
- ADRs: 0081

### Docker arguments are not built as the runner builds them (`docker-cmdline`)

- Issues: #1001, #1004, #1024, #1026, #1275, #1302, #1303, #1306. Near: #1067, #1005
- Change: The runner makes one command text and splits it. Build the same text in one function, split it by the same rule, put `--entrypoint` after the options, pass `-e NAME` for empty values, and take only the mount modes that the runner knows.
- ADRs: 0081
- Must not break: #1067 (colon in the path) needs `--mount` for the mounts of lci itself.

### The docker CLI gets step variables on its command line or in its environment (`docker-env-leak`)

- Issues: #1052, #1304
- Change: `cliEnvKey`: pass values with `--env-file` or a file descriptor, never as `-e NAME=value`.
- ADRs: 0034, 0081

### Files that root in a container makes, and the chown at the end (`docker-owner`)

- Issues: #991, #1058, #1065, #1066. Near: #1031
- Change: Record what the job changed and give back only those files, with a small helper image instead of `chown` in the image, and before the next shim that needs the file.
- ADRs: 0081
- Must not break: #991 wants more chown, #1058 less: only files made by the job, never the whole repository.

### Shims in a container job use host paths (`shim-paths-container`)

- Issues: #990, #1041, #1282. Near: #1039
- Change: One path translation for each line of a `path:` input and each link target, with an error for a path that is not mounted.
- ADRs: 0081

### Job container without git (`no-git-image`)

- Issues: #998, #1040. Near: #1028
- Change: The checkout shim writes files without `.git` (the REST archive way of the action) and refuses `fetch-depth`, submodules and `ref` forms as the action does.
- ADRs: 0040, 0081

### No process starts for a shimmed node action (`node-probe`)

- Issues: #1180, #1205, #1206, #1354. Near: #999
- Change: Before the first shim of a leg (and again when `NODE_OPTIONS`, the size of the environment, the working directory or the container changes) start `node -e 0` in the same place and fail as the action does.
- ADRs: 0081
- Must not break: A machine without node: skip the probe.
- Stays open: 999 (user of the container cannot write the files).

### musl images get glibc tools (`musl`)

- Issues: #992, #1135, #1185
- Change: One libc check per leg in the tool cache lookup, used by all setup shims.
- ADRs: 0081, 0191

### Shims look for tools of the host in a container job (`container-tools`)

- Issues: #995, #1186
- Change: Use `LookPath` of the leg workspace (container) in all shims.
- ADRs: 0081, 0171

### A whole mapping given as one expression (`expr-fields`)

- Issues: #993, #1046. Near: #1045, #1011
- Change: act model fields with fixed Go types: read them as raw nodes with an "expression" form, as done for `strategy:` and `env:`.

### ubuntu-slim is handled like ubuntu-latest (`ubuntu-slim`)

- Issues: #989, #1181, #1300. Near: #1183, #1167
- Change: One table of label properties (container, time limit, no services, CPU).
- ADRs: 0008

### Each concurrency level has its own table (`conc-model`)

- Issues: #1196, #1216, #1217, #1219. Near: #1218, #1286
- Change: One table of groups for workflows, calls and jobs, with the owner chain, so that a member of the same chain is a deadlock that ends as on GitHub.
- ADRs: 0113
- Must not break: #1219 alone (one name space) without #1217 makes a run wait for itself.

### When a leg enters its concurrency group (`conc-order`)

- Issues: #1235, #1238, #1239. Near: #1240, #1199
- Change: A leg enters the group when its needs are done, not when it gets a slot; the waiting entry is cancelled by fail-fast.
- ADRs: 0113, 0035
- Must not break: #1240 asks for fewer gaps with `--parallel 1`.

### Reading of `concurrency:` values (`conc-value`)

- Issues: #985, #1257, #1258, #1259. Near: #1157, #918
- Change: One reader for the group text (type, length in bytes, case fold) and cancel value, used at load and at run time.
- ADRs: 0113

### A cancelled part skips its always() and cancelled() jobs (`cancel-if`)

- Issues: #1194, #1225. Near: #1236
- Change: On cancel evaluate the `if:` of each open job with `cancelled()` true instead of marking all as cancelled.
- ADRs: 0113

### Unknown keys below an `on:` event refuse the file (`dispatch-keys`)

- Issues: #1156, #1169
- Change: Check the inputs of `workflow_dispatch` only for this event and take the keys that GitHub ignores.
- ADRs: 0135

### The key of the leg cache misses an input (`leg-cache-key`)

- Issues: #1061, #1148, #1246, #1295. Near: #1131, #1174, #1200, #1237, #1366
- Change: In `legCacheKeys`: image ids (or no cache) for container jobs, the tag hash for every job with full history or tags, `container:` and `services:` in `jobReads`, and no cache with `--rerun`.
- ADRs: 0037, 0108, 0169
- Must not break: Tags in the key make a miss after each new tag.

### task_cache does not know all files that a job reads (`task-cache-files`)

- Issues: #909, #910. Near: #911
- Change: Turn the task cache off when a word of a step cannot be resolved, and add the default files of the setup shims.
- ADRs: 0103
- Must not break: Too strict a rule makes the cache useless; a warning that names the word is the middle way.

### reuse: [npm-ci] checks too little before it skips (`npm-ci-check`)

- Issues: #912, #1123, #1267, #1269. Near: #1270
- Change: Restore the tree from the snapshot (`npm-ci-snapshot`, ADR 0100) in place of the marker check, add the manifests of all workspace folders to the key and treat `binding.gyp` as an install script.
- ADRs: 0071, 0100

### --failed keeps the wrong legs (`kept-legs`)

- Issues: #908, #1121, #1296, #1335. Near: #1292, #886
- Change: `keptLegs` compares leg index and matrix (not the name), needs `leg_outputs` in the record, keeps passed needed jobs, and looks at call legs.
- ADRs: 0097, 0108

### The run record does not say where, how and by which lci it ran (`record-identity`)

- Issues: #1115, #1118, #1119, #1332. Near: #1330, #1331, #1347, #1350
- Change: Add lci version, worktree, branch or tag and mode to the record; `guard.Local`, `latestRootRun` and `--failed` compare them.
- ADRs: 0011, 0097, 0109

### A narrowed run counts as a full one (`narrowed-record`)

- Issues: #1330, #1331. Near: #1200, #1115
- Change: `upstreamRuns` and `claimRunNumbers` leave out jobs with `skip:not-selected`; `--rerun` keeps the selection.
- ADRs: 0022, 0108

### Things that lci does not test make no gap (`missing-gaps`)

- Issues: #1150, #1182, #1345, #1349. Near: #1187, #1166, #1255
- Change: `gaps()` gets four sources: `env:`/`vars:` of `.lci.yml`, a retired image, an `if:` that is false because of a gap, and an empty `secrets.GITHUB_TOKEN`.
- ADRs: 0008, 0021, 0032, 0034
- Must not break: `skip:os-covered` of a live image stays no gap.

### Warnings are regexes over the raw script text (`script-regex`)

- Issues: #892, #1147, #1154, #1343, #1344
- Change: A small shell tokenizer (words, comments, strings, here-documents) and one table "command, needs history / identity / token"; also read `if:` and `fetch-depth`.
- Must not break: #1147 and #1343 want more warnings, #1154, #1344 and #892 fewer false ones: without the tokenizer each fix makes the other worse.

### The pre-push hook does not read what git pushes (`hook-input`)

- Issues: #1083, #1084. Near: #1073, #1085
- Change: Read `$input`: nothing or only deletes, exit 0; a sha that is not HEAD or a dirty tree, refuse or warn.
- ADRs: 0051, 0109

### A shared run changes the repository of the user (`shared-git-state`)

- Issues: #1074, #1231, #1234. Near: #1274, #1230
- Change: Compare HEAD, refs, stash, shallow file and config before and after a shared run and name each change with the command that undoes it.
- ADRs: 0030, 0040
- Must not break: ADR 0030: the shared tree stays the default.
- Stays open: 1234 (false red because of an existing branch).

### Files of earlier runs in the shared tree (`shared-left-files`)

- Issues: #1230, #1274. Near: #1340
- Change: `leftFilesWarning`: also after a green run, and also for known files that changed (cache folders, ignored databases).
- ADRs: 0030
- Must not break: No warning in each run for each `node_modules`.

### Reads of pipes, sockets, devices and link loops never end (`blocking-files`)

- Issues: #947, #948, #1110, #1111
- Change: One file walker with the context of the leg that skips or refuses non-regular files and does not follow a link twice.

### archive: false is not stored with the artifact (`raw-artifact`)

- Issues: #950, #951. Near: #952
- Change: `put` keeps a `raw` mark in the store; the download reads it.
- ADRs: 0042, 0132

### Post steps evaluate the step again (`post-frame`)

- Issues: #960, #1129, #1133. Near: #1307, #1308
- Change: Keep the evaluated env and inputs of the main step for the post step.
- ADRs: 0114

### Legs that run one after the other hide a race (`hidden-race`)

- Issues: #1291, #1293, #1294. Near: #1131
- Change: With `--parallel 1` note who made an artifact, cache or output, and warn when a job reads one from a job that it does not need, or when two write the same name.
- ADRs: 0035, 0042

### Local results service (`results-protocol`)

- Issues: #935, #936. Near: #937
- Change: Take the protobuf form and the exported token.
- ADRs: 0132, 0139

### Hints leave out the flags of the call (`hint-flags`)

- Issues: #1251, #1362. Near: #1371
- Change: Build `lci` commands in hints from the invocation (`--cwd`, `--event`, `--inputs`, mode).

### action.yml is read by yaml.v3 rules (`action-yaml`)

- Issues: #884, #885. Near: #1161, #1250, #1262
- Change: A reader with the YAML 1.1 scanner rules of GitHub for flow scalars and control characters.

### Documents (`docs`)

- Issues: #1264, #1367, #1368, #1369, #1370, #1371, #1372, #1373
- Change: One pass over README, install, getting-started, agents.md, cli-contract, ARCHITECTURE and the help texts.

### lci does not know what the runner image has (`image-table`)

- Issues: #1172, #1178, #1359. Near: #1103
- Change: One table per image (tools, variables, PATH folders from the public image list): warn when a step uses a tool that the image does not have and no step installs it, and when a script hides a missing image tool.
- ADRs: 0032, 0089
- Must not break: No warning for tools that a step of the job installs.

### A file that git ignores is used in the shared tree (`ignored-file`)

- Issues: #1311, #1341. Near: #1340, #1175
- Change: Before the run compare the files that the workflow names (`runs.main`, `*-version-file`, lock files, `cache-dependency-path`) with `git ls-files` and warn (or fail as GitHub does for `runs.main`).
- ADRs: 0030, 0040
- Must not break: A file that an earlier step makes is right.

### The clone of the user has submodules or LFS files that the checkout step would not fetch (`shared-submodules`)

- Issues: #1175, #1176. Near: #1174, #1340
- Change: Compare the inputs `submodules`/`lfs` and the reachability of the submodule commit with the state of the clone and warn.
- ADRs: 0030, 0040

### Paths of problem matchers in containers (`matcher-paths`)

- Issues: #1003, #1018. Near: #990, #1041, #1282
- Change: One path translation for `::add-matcher::` and `file=` with the mounts of the step.
- ADRs: 0081, 0176

## 4. Duplicates

Strict rule: same trigger, same cause and same effect.

- **#1113 is a duplicate of the third case of #954** (a cache restore writes through a link at the cached path itself). Same place, same effect. Both name ADR 0102. Keep #954, which has more cases; #1113 has the clearer example of a link to a folder that the user keeps.

Overlaps, not duplicates (each has a part of its own, keep both):

- #954 and #1276: a cache path that starts with `-` is in both. #1276 also has backslashes and newlines in file names.
- #906 and #929: the `csc` matcher of setup-dotnet before v5.4.0 is in both. #906 also has the Rust tags, #929 the setup-node matchers.
- #966 and #1265: the issue text of #966 needs a file from actions/cache, but two of its comments describe the case of #1265 (a committed generated file, no cache). Fix together.
- #1031 and #1065: the second `--isolate` run fails on files of root. #1031 has root files from a user command, #1065 an image without `chown`.

Pairs that look equal and are not: #998 and #1040 (no `.git` against refused inputs), #1096 and #1114, #1023 and #1036, #1044 and #1158, #1287 and #1288, #1251 and #1332, #1082 and #1161, #1124 and #1353.

## 5. Contradictions

**Two issues ask for opposite things**

- #1147, #1343 (more history and identity warnings) against #1154, #1344, #892 (fewer false ones). One tokenizer first, then both.
- #1338 (use the push refusal of ADR 0189 in more jobs) against #889, #890, #891 (this refusal breaks tools). Change the way of the refusal first.
- #1093, #1208, #1209 (stop more processes at the end of the job) against #1080 (do not stop the Gradle daemon that the developer uses) and #944 (children live on after a step is stopped). Only the marker of the job can tell them apart, and only at the end of the job.
- #1124, #1353 (one workspace path for more jobs) against #1268, #1270, #1075 and the comments on #1028, #1034, #1060, #1265, #1355, #1356 (what leaks through one path). `slot-git` first.
- #991 (give files back to the user earlier and more often) against #1058 (the chown touches files that no step made). Give back only what the job made.
- #1287 (an error in a call of a workflow that does not start must not count) against #1289 (a literal matrix error always counts). GitHub does both: two classes of error in the loader.
- #1217 and #1219: one name space of groups (#1219) without the deadlock rule (#1217) makes a run wait for itself (ADR 0113).
- #1238 (a gap when there are fewer slots than jobs) against #1240 (no gap for `max-parallel: 1`). Compatible when the note knows `MaxParallel`.
- #1211 (short temp path) against #1095 (not below `/tmp`): a path below the state folder is longer.
- #1122 (no Go test cache of the user) against the reason of ADR 0122 (old file times, so that this cache works), and #966, #1265 (new file times).

**An issue against an ADR that its text does not name**

- #1228: the text names ADR 0023 (an empty diff is unknown, the workflow runs). ADR 0077 says that a path-filtered workflow does not run; only a comment names it. The two ADRs contradict each other: decide this before the fix.
- #1210 and #1211 name ADR 0030 only. ADR 0162 (stable temp slots) also depends on the temp path, so a change has to keep both.

**An issue against an ADR that it names: a decision for the maintainer, not a plain bug**

- #1204 (watch goes on with the valid workflows): ADR 0022, a narrowed run refuses invalid files.
- #1288: ADR 0135 lets the error of the called file stop the command.
- #1226 (staged files stay staged): ADR 0121, all changes come as uncommitted.
- #978 (own objects): ADR 0082, alternates for speed.
- #1055 and #1096: ADR 0162 and ADR 0164, place and modes of the temp slots.
- #954 and #1113: ADR 0102 follows a link at the cache path on purpose.
- #1357: ADR 0032 passes the host environment. The issue names a risk of its own proposal: tools that stop a dangerous command for an agent (Prisma) run it when the variable is gone.

## 6. Causes that are wrong or imprecise

- **#1288**: names `internal/workflow/call.go:ExpandCallsWith`. The stop comes from `internal/cli/cmd_plan.go:buildPlan` through `callsInvalid`, before a call is expanded. Text for a comment: `la_c1288.md`.
- **#1287**: names `ExpandCallsWith` in `workflow.LoadAll`. `LoadAll` expands no calls; `buildPlan` calls `ExpandCallsEach`. Text: `la_c1287.md`.
- **#1160**: names the act parser. The parser gets the text without the comma; the error is made on purpose in `internal/expr/syntax.go:runTimeSyntax`. Text: `la_c1160.md`.
- **#1161**: names only the YAML decoder. Two of the four values are refused by a rule of lci. Text: `la_c1161.md`.
- **#1200**: the cause is right but not complete. `gate` in `internal/cli/github.go` also takes the last full run although a newer narrowed run failed (its comment says it). No text needed.
- **#1273**: the sentence that `GIT_CONFIG_GLOBAL` has an empty value since ADR 0139 is out of date: since ADR 0175 steps get no `GIT_CONFIG_GLOBAL` from lci. The cause itself is right.

Not traced to the end (the place exists and fits the text): #884, #885, #979, #1082, #1170, #1187, #1250, #1252, #1275, #1282, #1299, #1371.

No code named in the text: #965, #1097, #1098, #1103, #1142, #1171, #1188, #1191, #1192, #1193, #1198, #1203, #1227, #1231, #1264, #1266, #1271, #1273, #1278, #1297, #1298, #1341, #1368, #1369, #1370.

## 7. Spot check on e0abca6

A new clone of the fixture branch for each issue, `HOME` and `TMPDIR` of its own, one lci at a time. I cloned with `--single-branch`, also where the text does not have it, and used the "by hand" commands, not the harness. Three were not the block as written: #1161 (my own small workflow with the four values), #1200 (the steps of its script, with my wrapper around lci) and #1116 (the same steps from Python).

- Gives the described result: #859, #870, #875, #886, #889, #908, #913, #917, #926, #938, #940, #947, #953, #958, #976, #982, #1001, #1024, #1043, #1044, #1048, #1053, #1068, #1116, #1132, #1151, #1157, #1160, #1161, #1182, #1195, #1200, #1221, #1222, #1235, #1237, #1255, #1283, #1288, #1309, #1328, #1345, #1356, #1361.
- #949: both steps pass here, because root can read the file. The issue says so. The cause (each error of the save fails the step) was read in the code. Its result as a normal user is not checked by me.
- #870 is a race: at least 2 of 4 runs started a late step before an early one.
- #947: stopped after 25 s, only SIGKILL ends lci, as described.
- #1255: `result.gaps` has one entry, but it belongs to the control job in `composite.yml`, not to the two jobs of the issue.
- #889: the environment of my shell had `GIT_CONFIG_COUNT`; then the control job fails too. The issue warns about it. With a clean environment only the job of the issue fails.

The repro text of 418 issues clones without `--single-branch`. The fixture repository has more than 4,000 branches, so each clone takes all of them, and their `refs/remotes/origin/fx/*` stay in the clone. Add `--single-branch`.

## 8. All issues

Class, modes, "main only" (the older build 5b2d0a9 is right), code place and cause status. `single` in the group column: no other issue has this root cause.

| issue | claim | class | modes | main only | place | cause | group |
|---|---|---|---|---|---|---|---|
| #859 | lci crashes (nil pointer panic) at `wait-all:` or the end of a `parallel:` group when a background step without an ... | false red | any |  | internal/runner/background.go:control | confirmed | single |
| #860 | Background steps: lci accepts `continue-on-error:` on a `wait:`, `wait-all:` or `cancel:` step, `parallel: []` and ... | false green | any |  | internal/act/schema/workflow_schema.json | confirmed | bg-loader |
| #861 | Background steps: lci refuses files that GitHub runs: `background:` on a member of a `parallel:` group, and ... | false red | any |  | internal/workflow/steps.go | confirmed | bg-loader |
| #862 | `steps.<id>` of a `wait:`, `wait-all:` or `cancel:` step is empty on GitHub; lci gives it outcome and conclusion, so ... | false green | any |  | internal/runner/leg.go | confirmed | bg-control |
| #863 | A skipped background step (`if:` false, also in a `parallel:` group) has no `steps.<id>` entry on GitHub, also after ... | false red | any |  | internal/runner/background.go:mergeBackground | confirmed | bg-start |
| #864 | Wait after `cancel:`: a `wait:` that includes a cancelled step ends `cancelled` and the job goes on even when ... | false green | any |  | internal/runner/background.go:control | confirmed | bg-control |
| #865 | GITHUB_ENV/GITHUB_PATH of background steps: GitHub merges in the order of the `wait:` list and merges again at a ... | false red | any |  | internal/runner/background.go:control | confirmed | bg-merge |
| #866 | Background composite action: GITHUB_ENV, GITHUB_PATH and outputs reach the job at once on GitHub (no wait), and its ... | false red | any |  | internal/runner/background.go:forBackground | confirmed | bg-composite |
| #867 | An error before a background step starts (expression error in `env:`, `if:` or `run:`, missing `working-directory`) ... | false red | any |  | internal/runner/background.go:startBackground | confirmed | bg-start |
| #868 | Job timeout with background steps: GitHub cancels a running background step with `if: always()` and does not start a ... | false red | any |  | internal/runner/background.go:startBackground | confirmed | single |
| #869 | Post steps of background actions run in another order: GitHub uses the reverse start order, lci registers the post ... | false red | any |  | internal/runner/background.go:mergeBackground | confirmed | bg-merge |
| #870 | More than 10 background steps: lci gives the 10 slots in random order, so steps 11-14 can start before steps 1-10; ... | false red | any |  | internal/runner/background.go:startBackground | confirmed | bg-start |
| #871 | `cancel:` of a bash step whose child does not end on SIGINT: after the 7.5 s grace GitHub drops the outputs and env ... | false red | any |  | internal/runner/background.go:control | confirmed | bg-control |
| #872 | Step names of background control steps: `Parallel group` (lci `Wait for parallel steps`), no expression evaluation ... | wrong text | any |  | internal/workflow/types.go:ParallelWaitName | confirmed | single |
| #873 | Repository action whose action.yml GitHub cannot load (YAML error, unknown key, bad expression, no steps): lci skips ... | false green | any |  | internal/planner/steps.go:remoteAction | confirmed | action-load |
| #874 | An action used inside a composite action that GitHub cannot load (refused runs.using, broken action.yml) runs green ... | false green | any |  | internal/planner/steps.go:nestedRefNotFound | confirmed | action-load |
| #875 | Job with `continue-on-error: true` that fails in "Set up job" (unresolvable or unloadable action): lci fails the run ... | false red | any | yes | internal/runner/leg.go:runLeg | confirmed | single |
| #876 | A `$/` action step runs the files of the workspace, not of the commit: fails without checkout (--isolate) or after a ... | false red | isolate |  | internal/workflow/load.go:selfRef | confirmed | self-ref |
| #877 | A `$/` action that GitHub cannot load passes in lci under `if: false` or `continue-on-error: true`, and `$/path@ref` ... | false green | any |  | internal/workflow/load.go:selfRef | confirmed | self-ref |
| #878 | The `pre:` hook of a `$/` JavaScript action does not run in lci; GitHub runs it at the job start (`$/` is a ... | false red | any |  | internal/workflow/load.go:selfRef | confirmed | self-ref |
| #879 | `$/` inside a composite action is skipped as a gap, and in a workflow called from another repository it looks in the ... | false green | any |  | internal/workflow/load.go | confirmed | self-ref |
| #880 | actions.lock: a pin that the entry of the workflow does not list is used, and a listed dependency without a pin is ... | false green | any |  | internal/actlock/actlock.go | confirmed | actlock-pins |
| #881 | actions.lock files that GitHub refuses run green in lci: missing owner_id/repo_id/ref, unknown keys, ref that does ... | false green | any |  | internal/actlock/actlock.go:Parse | confirmed | actlock-parse |
| #882 | actions.lock: a workflow entry written `./.github/workflows/x.yml` onboards the workflow in lci (locked commit ... | false green | any | yes | internal/actlock/actlock.go:cleanPath | confirmed | actlock-parse |
| #883 | actions.lock without `remote_actions`: a shimmed action without a pin inside a local composite action passes in lci; ... | false green | any |  | internal/planner/lock.go | confirmed | actlock-pins |
| #884 | action.yml: a plain value with `:` inside `{ }` or `[ ]` (`{run: echo a:b}`, `env: {URL: http://x}`) runs in lci; ... | false green | any |  | internal/workflow/action.go:parseAction | place exists, not traced | action-yaml |
| #885 | action.yml with a control character (U+0007, U+007F) in a quoted value fails the step in lci ("control characters ... | false red | any |  | internal/workflow/action.go:actionText | place exists, not traced | action-yaml |
| #886 | Matrix legs of a called (reusable) workflow lose their values in the name: lci shows two legs `call / test`; GitHub ... | wrong text | any | yes | internal/planner/matrix.go:calledLegName | confirmed | call-names |
| #887 | A called workflow whose `cache-mode` asks for more than its caller gives runs green; GitHub refuses the caller at ... | false green | any |  | internal/workflow/call.go | confirmed | single |
| #888 | --isolate: on an annotated tag push, checkout v4/v5 (and v6.0.0/v6.0.1) keeps the tag object; on GitHub the tag ... | false green | isolate |  | internal/shims/fresh.go | confirmed | tag-table |
| #889 | A job with `permissions: contents: read` gets `GIT_CONFIG_COUNT` in its env; simple-git refuses it and every git ... | false red | any | yes | internal/runner/jobtoken.go:addPushRefusal | confirmed | push-refusal |
| #890 | In a job with `permissions: contents: read`, `git remote -v` and `git remote get-url --push` print ... | false red | any | yes | internal/runner/jobtoken.go:pushRefusalConfig | confirmed | push-refusal |
| #891 | A push with the job's own SSH key or credential helper is refused under `permissions: contents: read`, and a ... | false red | any | yes | internal/workflow/permissions.go | confirmed | push-refusal |
| #892 | The word `gh` in a comment or a string of a `run:` step gives a `token:` gap (unsupported:gh-host-login) under ... | wrong text | any | yes | internal/runner/jobtoken.go | confirmed | script-regex |
| #893 | --isolate: checkout `submodules:` does not persist the credentials (extraheader or includeIf) or `gc.auto=0` in the ... | false red | isolate |  | internal/shims/fresh.go | confirmed | single |
| #894 | A second rust toolchain action in a job does not switch the toolchain: `dtolnay/rust-toolchain@stable`, then ... | false green | any | yes | internal/shims/rust.go:rustSelect | confirmed | rustup-toolchain |
| #895 | `rustup default` / `rustup override set` in a `run:` step after a rust toolchain action has no effect ... | false red | any | yes | internal/shims/rust.go:rustSelect | confirmed | rustup-toolchain |
| #896 | `dtolnay/rust-toolchain` pinned to a commit SHA (or `@refs/heads/stable`) without `toolchain:` fails with ... | false red | any | yes | internal/shims/rust.go:dtolnayRequest | confirmed | sha-version |
| #897 | Rust shims replace an env variable that the job sets to an empty value: `RUSTFLAGS: ""` becomes `-D warnings` (false ... | false red | any | yes | internal/shims/rust.go:setUnset | confirmed | single |
| #898 | setup-rust-toolchain shim: tags before v1.5.0 do not set `RUSTFLAGS=-D warnings` (false green), and tags before ... | false green | any | yes | internal/shims/rust.go:setupRustEnv | confirmed | tag-table |
| #899 | A failed rust toolchain step drops the env and outputs that the action sets before it fails (`name`, `CARGO_HOME`, ... | false red | any | yes | internal/shims/rust.go:dtolnayRust | confirmed | shim-fail-drops |
| #900 | setup-dotnet shim ignores `DOTNET_INSTALL_DIR`: `$DOTNET_INSTALL_DIR/dotnet` does not exist and `DOTNET_ROOT` is ... | false red | any | yes | internal/shims/dotnet.go:dotnetEnsure | confirmed | single |
| #901 | setup-dotnet shim does not check `cache: true`: no lock file, an unmatched `cache-dependency-path` or a missing ... | false green | any |  | internal/shims/dotnet.go:dotnetNotes | confirmed | shim-strict |
| #902 | setup-dotnet shim passes invalid Boolean inputs (`cache: "yes"`, `skip-lts-prepass: "1"`, `check-latest: "no"`) and ... | false green | any | yes | internal/shims/dotnet.go | confirmed | shim-strict |
| #903 | setup-dotnet shim applies v5.3/v5.4 rules to v4: `dotnet-version: latest` passes, `dotnet-quality: validated` and a ... | false green | any | yes | internal/shims/dotnet.go:setupDotnet | confirmed | tag-table |
| #904 | setup-dotnet shim: `latest`, `LTS` and `8.0.x` take an old SDK that an earlier step or run left in the tool cache; ... | false red | any | yes | internal/shims/dotnet.go:dotnetMatch | confirmed | single |
| #905 | setup-dotnet shim: a `global.json` with unquoted keys or single quotes fails the step; the action reads the file ... | false red | any | yes | internal/shims/dotnet.go:dotnetGlobalJSON | confirmed | single |
| #906 | Problem matchers of the .NET and Rust shims do not follow the tag: setup-dotnet before v5.4.0 gets the v5.4.0 `csc` ... | wrong text | any |  | internal/runner/matcher.go:shimMatchers | confirmed | tag-matchers |
| #907 | setup-java `java-version: latest` passes on `@v4`/`@v5` (GitHub fails), and on `@v6` it runs the host JDK, not the ... | false green | any |  | internal/shims/version.go:MatchVersion | confirmed | tag-table |
| #908 | `lci run --failed`: a failed matrix leg that has the same name as a passed leg is reported `success:cached` and ... | false green | any | yes | internal/cli/cmd_run.go:keptLegs | confirmed | kept-legs |
| #909 | task_cache: a script that a `run` step names through `${{ env.X }}`, an env value with arguments, `$PWD/`, ... | false green | any |  | internal/cli/taskcache.go:runInputs | confirmed | task-cache-files |
| #910 | task_cache: files that a setup-* or checkout step reads without `cache-dependency-path` are not key files (default ... | false green | any |  | internal/cli/taskcache.go:setupInputs | confirmed | task-cache-files |
| #911 | task_cache: `job.workflow_sha` does not turn the task cache off (`github.workflow_sha` does); a later job gets the ... | false red | any |  | internal/runner/taskcache.go:taskExprRE | confirmed | single |
| #912 | reuse: [npm-ci]: a reused `npm ci` does not make the `bin` file of a workspace executable (or fix its CRLF shebang); ... | false red | any |  | internal/runner/reuse.go:current | confirmed | npm-ci-check |
| #913 | GitHub's server evaluates every argument of `case()`, `format()`, `contains()`, `startsWith()` and `endsWith()`; lci ... | false green | any |  | internal/expr/rewrite.go | confirmed | expr-rewrite |
| #914 | `workflow_call` `outputs:` values are evaluated with the runner's expression rules; GitHub uses the server rules ... | false green | any |  | internal/runner/leg.go:evalOutputs | confirmed | server-context |
| #915 | Call `with:` and `secrets:`: `toJSON()` keeps `<`, `>` and `&` in lci; GitHub writes `\u003c`, `\u003e`, `\u0026` ... | wrong text | any |  | internal/planner/plan.go:callContext | confirmed | server-context |
| #916 | Server `fromJSON` (matrix, job `if:`): lci refuses unquoted object names and text after the value, which GitHub ... | false red | any |  | internal/expr | confirmed | server-json |
| #917 | `fromJSON(x)[0]` loses the key order: `toJSON(fromJSON(list)[0])` is sorted, and a matrix from an index or `case()` ... | false red | any |  | internal/expr/rewrite.go | confirmed | expr-rewrite |
| #918 | `concurrency:`, `timeout-minutes`, `strategy.fail-fast`/`max-parallel`, call `with:`, `workflow_call` input defaults ... | false green | any |  | internal/runner/concurrency.go:groupName | confirmed | server-context |
| #919 | `run-name:` is evaluated with the runner's rules: `fromJSON('NaN')`, `fromJSON('0x10')` or a failing argument that ... | false green | any |  | internal/planner/plan.go | confirmed | server-context |
| #920 | The 21000 limit of a workflow `run:` with an expression counts UTF-8 bytes on GitHub's server; lci counts UTF-16 ... | false green | any |  | internal/expr/template.go:limits | confirmed | expr-limits |
| #921 | Composite action: a `run:` with an expression over 21000 characters runs in lci; GitHub fails the step (the limit is ... | false green | any |  | internal/workflow/load.go | confirmed | expr-limits |
| #922 | Runner: the index of a null or a string is evaluated in lci: `github.event.nope[fromJSON('')]` fails the step; ... | false red | any |  | internal/expr/rewrite.go:floatIndexes | confirmed | expr-rewrite |
| #923 | Expression depth 50: GitHub adds one level for each open `\|\|` and each open `&&` group; lci counts none, so 49 ... | false red | any |  | internal/expr/template.go:limits | confirmed | expr-limits |
| #924 | `action.yml` keys are compared with the server's lower-case rule: composite `env:` `TEMP_K` + `TEMP_` with U+212A ... | false red | any |  | internal/workflow/action.go | confirmed | single |
| #925 | Server `fromJSON` (job `name:`, matrix) refuses every block comment, e.g. `[1,/*c*/2]`; GitHub accepts them (the ... | false red | any |  |  | confirmed | server-json |
| #926 | Multi-line problem matchers: GitHub keeps the state of stdout and stderr apart; lci shares it, so a traceback on ... | wrong text | any |  | internal/runner/output.go:flush | confirmed | single |
| #927 | `::add-matcher::` accepts matcher files that GitHub refuses: a property set twice, a group number out of range, ... | false green | any |  | internal/runner/matcher.go:checkMatcher | confirmed | single |
| #928 | `::add-matcher::` fails for a matcher file in UTF-16 or UTF-32 with a BOM; GitHub reads it | false red | any | yes | internal/runner/matcher.go:parseMatcherFile | confirmed | single |
| #929 | setup-dotnet, setup-node and setup-rust-toolchain shims add the newest problem matchers at every tag: setup-dotnet ... | wrong text | any |  | internal/runner/matcher.go:shimMatchers | confirmed | tag-matchers |
| #930 | Problem matcher annotation keeps its file when the workspace is no checkout of the repository: GitHub drops the file ... | wrong text | any |  | internal/runner/matcher.go:repoRelative | confirmed | single |
| #931 | A job that fails on an annotation cut inside a surrogate pair (ADR 0188): GitHub drops its outputs; lci keeps them. ... | false green | any |  | internal/runner/annotation.go:annotated | confirmed | annotation-cut |
| #932 | Annotation message, title and file: GitHub cuts at 4096, 1024 and 1024 UTF-8 bytes; lci cuts message and title by ... | wrong text | any |  | internal/runner/annotation.go:annotated | confirmed | annotation-cut |
| #933 | `actions/setup-go@v1` always fails on GitHub now; the setup-go shim passes (false green) | false green | any |  | internal/shims/setup.go | confirmed | tag-table |
| #934 | `::add-matcher::` refuses a pattern with `[[:alpha:]+` ("missing closing ]"); GitHub accepts it, `[` is a plain ... | false red | any | yes | internal/runner/matcher.go | confirmed | single |
| #935 | A runtime token that an action exports for later `run:` steps gets 401 "the token is not valid": sccache-action + ... | false red | any |  | internal/shims/results.go:Done | confirmed | results-protocol |
| #936 | Local cache service answers protobuf requests with 400 "malformed": sccache with SCCACHE_GHA_ENABLED cannot start, ... | false red | containers |  | internal/shims/results_cache.go:cacheTwirp | confirmed | results-protocol |
| #937 | Signed cache download URL ignores `Range` / `x-ms-range` (200 with the whole file, GitHub 206 with the part) and ... | false red | any |  | internal/shims/results_cache.go:cacheDownload | confirmed | single |
| #938 | Default step name `Run <script>` shows github.job, job.status, github.workspace and github.action; GitHub leaves ... | wrong text | any |  | internal/runner/step.go | confirmed | single |
| #939 | `GOMEMLIMIT` or `GODEBUG` in a workflow `env:` also configures lci's step helper: a value that Go refuses ... | false red | any | yes | internal/executor/spawn_unix.go:spawnMain | confirmed | step-helper |
| #940 | The path of `bash` is looked up once per PATH value: a bash that a step installs into a directory already on PATH is ... | false green | any |  | internal/executor/local.go:lookBash | confirmed | bash-lookup |
| #941 | The bash lookup trims and cleans GITHUB_PATH entries: `<dir>/fk ` (trailing blank) and `<dir>/build/../fk` (no ... | false green | any |  | internal/shell/bash.go:ResolveBash | confirmed | bash-lookup |
| #942 | The step helper repeats the step's command line, so `pgrep -f`, `pkill -f` and single-instance guards see each step ... | false red | any | yes | internal/executor/proc_unix.go:command | confirmed | step-helper |
| #943 | `RUNNER_TRACKING_ID` from `env:` or GITHUB_ENV is overwritten in every step; GitHub keeps the value of the workflow | false red | any | yes | internal/executor/local.go:withTrackID | confirmed | single |
| #944 | A step timeout or job cancel still kills the step's background server and children when one of them holds the step's ... | false red | any |  | internal/executor/local.go:stop | confirmed | kill-step |
| #945 | A step `timeout-minutes` that ends an `if: always()` step after the job was cancelled (job timeout, fail-fast) gives ... | false red | any |  | internal/runner/step.go | confirmed | single |
| #946 | A step process that leads its own process group (`exec setsid ...`, `os.setsid()`) and ignores SIGTERM lives on ... | false red | any |  | internal/executor/local.go:stop | confirmed | kill-step |
| #947 | actions/cache save with `path: "**/node_modules"` never ends in a workspace whose packages link each other (pnpm, ... | false red | any |  | internal/shims/cache.go:globPaths | confirmed | blocking-files |
| #948 | upload-artifact: a named pipe in the uploaded folder blocks lci forever (`timeout-minutes` does not stop it) and a ... | false red | any |  | internal/shims/artifacts.go:copyFile | confirmed | blocking-files |
| #949 | actions/cache: a save that cannot read a file fails the step or the post step and the job; GitHub only warns "Failed ... | false red | any |  | internal/shims/cache.go:cacheStep | confirmed | single |
| #950 | upload-artifact `archive: false` of a `.zip` file: download-artifact extracts it on GitHub (the folder has the ... | false green | any |  | internal/shims/artifact_shims.go:uploadArtifact | confirmed | raw-artifact |
| #951 | download-artifact v4 to v7 of an artifact that upload-artifact v7 stored with `archive: false` fails on GitHub ... | false green | any |  | internal/shims/artifact_shims.go:downloadArtifact | confirmed | raw-artifact |
| #952 | upload-artifact `archive: false` with `overwrite: true` deletes the artifact named by `name:` (default `artifact`), ... | false green | any |  | internal/shims/artifact_shims.go:uploadArtifact | confirmed | single |
| #953 | upload-artifact `path: dist/**/` leaves out the files directly in `dist`; GitHub uploads all files | false red | any | yes | internal/shims/artifact_shims.go | confirmed | single |
| #954 | actions/cache and links: lci saves a broken link that GitHub leaves out, restores `dist/**` with a link to a folder ... | false green | any |  | internal/shims/cache.go | confirmed | single |
| #955 | @actions/glob rest: `hashFiles('go.mod/go.sum')` (a path below a file) fails on GitHub and is `''` in lci; escaped ... | false green | any |  | internal/expr/hashfiles.go | confirmed | single |
| #956 | setup-bun v1 shim: `bun-version: 1`, `=1.2.5` and `LATEST` pass (GitHub: "Unexpected HTTP response: 400"), and ... | false green | any |  | internal/shims/bunrange.go:bunV1Request | confirmed | shim-strict |
| #957 | Job `if:`: on GitHub `needs` also holds the indirect needs (the needs of the needed jobs), so `always() && ... | false green | any |  | internal/runner/runner.go:Needs | confirmed | single |
| #958 | `continue-on-error: ${{ inputs.x }}` on a step that uses a composite action: GitHub reads the inputs of the action, ... | false green | any |  | internal/runner/step.go | confirmed | single |
| #959 | A background step that must be skipped (`if: false`, or after a failed step) and is then the target of `cancel:` is ... | false red | any |  | internal/runner/background.go:startBackground | confirmed | bg-start |
| #960 | Post step of a node action two composite actions deep: lci adds the `env:` of the inner `uses:` step; GitHub ... | false red | any |  | internal/runner/action.go:nodeAction | confirmed | post-frame |
| #961 | No error annotation for a step that fails before it starts (expression error, missing `working-directory`, missing ... | wrong text | any |  | internal/runner/step.go | confirmed | single |
| #962 | Name of a skipped job: GitHub does not evaluate a `name:` with an expression (`after ${{ github.event_name }}`); lci ... | wrong text | any |  | internal/planner/plan.go | confirmed | single |
| #963 | Server `<` and `>` order strings by the fold of `==`: `if: ${{ 'ß' < 'ẞ' }}` is true on GitHub and false in lci ... | false green | any | yes | internal/expr/nullcmp.go | confirmed | single |
| #964 | A NUL character after the last token of an expression (`"${{ 1\^@ }}"`) is accepted; GitHub refuses the workflow file | false green | any | yes | internal/expr | confirmed | single |
| #965 | Job `name:` that is a constant of blanks (`${{ '   ' }}`) becomes the job id in lci; GitHub keeps the blanks | wrong text | any | yes | internal/planner:legName | no code cause named | single |
| #966 | --isolate: a reused slot keeps old file times, so `make` takes a file restored by actions/cache as up to date; ... | false green | isolate |  | internal/shims/fresh.go:Checkout | confirmed | slot-times |
| #967 | --isolate: a nested git repository (staged with `git add -A`, or `git init` in a tracked folder) survives the ... | false green | isolate |  | internal/shims/fresh.go:scrubClone | confirmed | slot-git |
| #968 | `continue-on-error:` of a background step that reads the step's own outputs or GITHUB_ENV writes: GitHub does not ... | false green | any |  | internal/runner/step.go:step | confirmed | single |
| #969 | `cancel:` of a background composite action: GitHub does not stop its inner step (a server stays up, the later inner ... | false red | any |  | internal/runner/background.go:control | confirmed | bg-composite |
| #970 | `cancel:` of a background step that still waits for one of the 10 slots: on GitHub the cancel step is `cancelled`, ... | false red | any |  | internal/runner/background.go:startBackground | confirmed | bg-start |
| #971 | A background step that writes `http_proxy` and `HTTP_PROXY` to GITHUB_ENV: GitHub keeps one variable (first name, ... | false red | any |  | internal/runner/background.go:mergeBackground | confirmed | bg-merge |
| #972 | GITHUB_PATH of a background step: a directory that is already in the list moves every later directory in lci at the ... | false red | any |  | internal/runner/background.go:mergeBackground | confirmed | bg-merge |
| #973 | Fail-fast cancel with background steps: lci writes `The strategy configuration was canceled ...` once per background ... | wrong text | any |  | internal/runner/leg.go:failFastCanceled | confirmed | bg-annotations |
| #974 | A background step whose annotation message is cut inside a surrogate pair does not fail the job in lci; GitHub fails ... | false green | any |  | internal/runner/annotation.go:annotated | confirmed | bg-annotations |
| #975 | The limit of 50 annotations per job does not hold for background steps that run at the same time: lci keeps up to 10 ... | wrong text | any |  | internal/runner/annotation.go | confirmed | bg-annotations |
| #976 | --isolate: `origin/main` in a `fetch-depth: 0` checkout is the local `main` of the developer, not the remote branch: ... | false green | isolate |  | internal/shims/fresh.go | confirmed | isolate-refs |
| #977 | --isolate: `git fetch --unshallow` and `git fetch --deepen` in a step get no history for a commit that is not pushed ... | false red | isolate |  | internal/shims/fresh.go | confirmed | isolate-objects |
| #978 | --isolate with `fetch-depth: 0`: the clone has no objects of its own (`objects/info/alternates`), so go-git, ... | false red | isolate, containers |  | internal/shims/fresh.go | confirmed | isolate-objects |
| #979 | setup-python: site-packages is below the RUNNER_TEMP of the leg, so its path differs between legs that run in ... | false red | any |  | internal/shims/setup.go | place exists, not traced | single |
| #980 | Secret leak: a masked value with `%` (or a `pwd=` / token pattern after a line break) in `::error::`, `::warning::`, ... | damage | any |  | internal/runner/output.go | confirmed | single |
| #981 | Secret leak: `::add-mask::` on stderr, then a stdout line of 64 KiB or more: the first part of the line is masked ... | damage | any | yes | internal/runner/output.go:feed | confirmed | single |
| #982 | `failures[].tail` loses an error line: a progress bar on stderr (`\r`) overwrites the last tail line also when that ... | wrong text | any | yes | internal/runner/output.go | confirmed | tail-stream |
| #983 | Composite action step: every state of a `\r` progress bar takes a line of `failures[].tail`, so 30 updates push the ... | wrong text | any | yes | internal/runner/action.go:lineWriter.Write | confirmed | tail-stream |
| #984 | `failures[].tail` fills up with `::debug::` lines, which GitHub does not show, and with blank lines: the error above ... | wrong text | any |  | internal/runner/output.go:write | confirmed | single |
| #985 | `concurrency.queue` given as an expression that reads a context makes lci refuse the whole file; and `queue: max` ... | false red | any |  | internal/runner/concurrency.go | confirmed | conc-value |
| #986 | Expressions in service `command`/`entrypoint`, `environment.deployment` and `snapshot.if` are not checked, and ... | false green | containers |  | internal/workflow/load.go | confirmed | single |
| #987 | A background step's `GITHUB_ARTIFACTS` entry is missing from the list until the `wait` (GitHub shows it as soon as ... | false red | any |  | internal/runner/artifacts.go:fileSubject | confirmed | bg-merge |
| #988 | Composite `outputs.*.value` sees another github context: `github.action_status` is `success` (GitHub: empty) and ... | false red | any |  | internal/runner/action.go:composite | confirmed | single |
| #989 | `runs-on: ubuntu-slim`: GitHub cancels the job after 15 minutes, also with `timeout-minutes: 30`; lci has no such ... | false green | any |  | internal/planner/os.go | confirmed | ubuntu-slim |
| #990 | Job container: artifact and cache actions use the host's file system: a path such as `~/x` can upload the host ... | damage | containers |  | internal/shims/artifact_shims.go | confirmed | shim-paths-container |
| #991 | Job container, lci run by a normal user: download-artifact, cache restore, upload-artifact and a second checkout ... | false red | containers |  | internal/executor/docker.go | confirmed | docker-owner |
| #992 | Job container on Alpine (musl): a local JavaScript action fails with "exec /__t/node/.../bin/node: no such file or ... | false red | containers |  | internal/runner/action.go:actionNode | confirmed | musl |
| #993 | Job container and services from an expression: a mapping from the matrix or `fromJSON` as `container:`, `services:` ... | false red | containers |  | internal/act/model/workflow.go:ContainerSpec | confirmed | expr-fields |
| #994 | Job container: the parent of the workspace is not mounted: `../build`, `runner.workspace` and `RUNNER_WORKSPACE` do ... | false red | containers |  | internal/executor/docker.go | confirmed | single |
| #995 | Job container: setup-python cannot install a version (it looks for uv inside the image, although the host has it) ... | false red | containers |  | internal/shims/toolchain.go | confirmed | container-tools |
| #996 | Job container: after a `GITHUB_PATH` entry, GitHub ignores `PATH` from a step `env:` and from `GITHUB_ENV`; lci uses ... | false green | containers |  | internal/runner/step.go:withPaths | confirmed | single |
| #997 | Job container: `${{ github.workspace }}` in `container.env`, and after the first `:` of a list in a step `env:`, ... | false green | containers |  | internal/executor/docker.go:toCtr | confirmed | single |
| #998 | Job container without git: GitHub's checkout downloads the files with the REST API (no `.git`, `submodules: true` ... | false green | containers |  | internal/shims/checkout.go | confirmed | no-git-image |
| #999 | Job container with a user that is not the runner user (`options: --user node`, or `USER` in the image): checkout and ... | false green | containers |  |  | confirmed | single |
| #1000 | Job container: `HOME` from a job or step `env:` or from `GITHUB_ENV` is ignored, HOME is always `/github/home` ... | false red | containers |  | internal/executor/docker.go:exec | confirmed | single |
| #1001 | `container.options: --entrypoint ...` breaks the job container; GitHub overrides it (false red) | false red | containers |  | internal/executor/docker.go:startJob | confirmed | docker-cmdline |
| #1002 | Job container: the workspace is `/__w/<clone folder>/<clone folder>`, not `/__w/<repo>/<repo>`; a literal path fails ... | false red | containers |  | internal/executor/docker.go:jobMounts | confirmed | single |
| #1003 | Job container: `::add-matcher::` with a file that exists only in the container (`/tmp/m.json`) passes in lci; GitHub ... | false green | containers |  | internal/runner/matcher.go:loadMatchers | confirmed | matcher-paths |
| #1004 | `options:` that GitHub refuses pass in lci: `--detach` / `-d` of a job container or service, and `--no-healthcheck` ... | false green | containers |  | internal/executor/docker.go:startJob | confirmed | docker-cmdline |
| #1005 | Job container: a custom `shell:` whose program is a builtin of sh (`echo {0}`, `test -s {0}`) is "not on PATH"; and ... | false red | containers |  | internal/executor/docker.go:lookPath | confirmed | single |
| #1006 | A Dockerfile action used twice in a job, or by parallel legs, fails with "No such image: sha256:..." (exit 125) when ... | false red | containers |  | internal/executor/docker.go:BuildImage | confirmed | single |
| #1007 | Docker action with `image: docker/Dockerfile` or `image: ../../../Dockerfile`: lci builds with the action directory ... | false red | containers |  | internal/executor/docker.go:BuildImage | confirmed | single |
| #1008 | Images of `docker://` steps and of repository docker actions are pulled or built only when the step runs; GitHub ... | false green | containers |  | internal/runner/docker.go:dockerStep | confirmed | single |
| #1009 | A service that does not start: GitHub still runs the `always()`, `failure()` and `cancelled()` steps, lci runs no step | false green | containers |  | internal/runner/leg.go | confirmed | single |
| #1010 | Services start in alphabetical order; GitHub starts them in file order, so a service that needs an earlier one fails ... | false red | containers |  | internal/executor/docker.go:startContainers | confirmed | single |
| #1011 | Expressions in a service id or in a key of a service `env:` are not evaluated (false red) | false red | containers |  | internal/runner/leg.go:containerSpecs | confirmed | single |
| #1012 | `credentials:` of a service with empty values (secrets that are not set) pass in lci; GitHub fails the job before ... | false green | containers |  | internal/runner/leg.go:evalContainer | confirmed | single |
| #1013 | A service volume below `${{ github.workspace }}` sees the files of the repository; on GitHub the workspace is empty ... | false green | containers |  | internal/executor/docker.go | confirmed | single |
| #1014 | `options: --name x` of a service or a job container: container and network stay after the run, and the next run ... | damage | containers |  | internal/executor/docker.go | confirmed | single |
| #1015 | Named volumes of services keep their data between lci runs; GitHub starts each job with an empty volume | false red | containers |  | internal/executor/docker.go:containerArgs | confirmed | single |
| #1016 | With `--parallel 2`, matrix legs or jobs with the same fixed host port fail with "port is already allocated"; on ... | false red | any |  | internal/executor/docker.go:startContainers | confirmed | single |
| #1017 | Docker actions: RUNNER_TEMP is an unmounted host path; GitHub mounts it at `/github/runner_temp` (false red) | false red | containers |  | internal/executor/docker.go:imageMounts | confirmed | single |
| #1018 | Docker action: `::add-matcher::/github/workspace/...` fails the step with "Could not find file"; and `::error ... | false red | containers | yes | internal/runner/matcher.go:matcherPath | confirmed | matcher-paths |
| #1019 | Local docker action: `image: alpine:3.20` and `image: Docker://...` run on GitHub and fail in lci; `image: ... | false red | containers |  | internal/runner/docker.go:dockerAction | confirmed | single |
| #1020 | GITHUB_ACTION_PATH of docker steps: empty for a `docker://` step in a composite action, where GitHub gives the ... | false red | containers |  | internal/runner/docker.go:dockerAction | confirmed | single |
| #1021 | Step timeout of a docker step: lci kills the container at once; GitHub sends SIGINT, then SIGTERM, and the process ... | false red | containers |  | internal/executor/docker.go:RunImage | confirmed | single |
| #1022 | `--hosted`: `docker://` steps and docker actions use an old local image; only job and service containers are pulled | false green | hosted, containers |  | internal/executor/docker.go | confirmed | single |
| #1023 | `runner.temp`, `runner.tool_cache` and `runner.workspace` are empty in the `env:` of a service or job container | false red | containers |  | internal/runner/leg.go | confirmed | container-specs |
| #1024 | An empty value in the `env:` of a service or job container: GitHub leaves the variable unset, or gives the value of ... | false green | containers |  | internal/executor/docker.go:containerArgs | confirmed | docker-cmdline |
| #1025 | `job.services.<id>.ports[...]` for a container port that is mapped twice: GitHub gives the last mapping, lci the first | false red | containers |  | internal/executor/docker.go:parsePorts | confirmed | single |
| #1026 | `runs.args` of a docker action: an item that ends in a backslash takes the next items with it on GitHub, and an ... | false green | containers |  | internal/runner/docker.go:dockerAction | confirmed | docker-cmdline |
| #1027 | lci does not keep the logs of service containers; GitHub prints them at the end of each job | enhancement | containers |  | internal/executor/docker.go:close | confirmed | single |
| #1028 | --isolate: from the second run on, every step after the checkout of a `container:` job fails with "sh is not on PATH ... | false red | isolate, containers |  | internal/executor/docker.go:startJob | confirmed | single |
| #1029 | --isolate: in a partial clone (`git clone --filter=blob:none`) the checkout of a commit that is not pushed fails ... | false red | isolate |  | internal/shims/fresh.go | confirmed | isolate-objects |
| #1030 | --isolate with `fetch-depth: 0`: when the last tested commit is gone from the local repository (pruned after an ... | false red | isolate |  | internal/shims/fresh.go:scrubClone | confirmed | slot-git |
| #1031 | --isolate: files of another owner in the slot (`docker run -v "$PWD:/src"` as root, `sudo chown -R`) make the ... | false red | isolate, containers |  | internal/shims/fresh.go:freshCheckout | confirmed | single |
| #1032 | --isolate: a Unix socket or named pipe that a step leaves in the workspace survives in the reused slot: the server ... | false red | isolate |  | internal/shims/fresh.go:scrubClone | confirmed | single |
| #1033 | --isolate: files that `git lfs pull` or `git-crypt unlock` (a git filter) wrote in one job stay in the reused slot: ... | false green | isolate |  | internal/shims/fresh.go:scrubClone | confirmed | slot-git |
| #1034 | --isolate: a reused slot keeps the commits of earlier runs in `.git/shallow`: `git fetch --deepen=N` in a step fails ... | false red | isolate | yes | internal/shims/fresh.go | confirmed | slot-git |
| #1035 | --isolate with `fetch-depth: 0`: after a step ran `git fetch --depth=1 origin <branch>`, the next run starts as a ... | false red | isolate |  | internal/shims/fresh.go:scrubClone | confirmed | slot-git |
| #1036 | --isolate: `${{ github.workspace }}` in the `volumes:` of a service is the working tree of the user, not the ... | false red | isolate, containers |  | internal/runner/leg.go | confirmed | container-specs |
| #1037 | --isolate: the HEAD reflog of a reused slot names the commit of the last run, so `git fsck` fails with "invalid ... | false red | isolate |  | internal/shims/fresh.go | confirmed | slot-git |
| #1038 | --isolate: after a step ran `git update-index --split-index`, the next checkout fails with "sharedindex...: index ... | false red | isolate |  | internal/shims/fresh.go | confirmed | slot-git |
| #1039 | actions/cache between a job container and the host, or in an Alpine/busybox image: GitHub misses or cannot save (no ... | false green | containers |  | internal/shims/cache.go:entryVersion | confirmed | single |
| #1040 | Job container without git: the checkout is GitHub's source archive, so files with `export-ignore` are missing, ... | false green | containers |  | internal/shims/fresh.go:freshCheckout | confirmed | no-git-image |
| #1041 | Job container: upload-artifact and download-artifact follow absolute symlinks on the host: linked files are missing ... | false green | containers |  | internal/shims/artifact_shims.go:collect | confirmed | shim-paths-container |
| #1042 | The warnings `No files were found with the provided path` of upload-artifact and `Cache save failed.` of cache/save ... | wrong text | any |  | internal/shims/artifact_shims.go | confirmed | single |
| #1043 | Reusable call: a quoted `'true'` or `'5'` for a boolean or number input (in `with:` or as the input's `default:`) ... | false green | any |  | internal/workflow/call.go:literalFits | confirmed | single |
| #1044 | A needs cycle, an unknown `needs`, a bad matrix or a `run-name`/`runs-on` expression error in one workflow file ... | false red | any |  | internal/planner/plan.go:Build | confirmed | plan-stops-run |
| #1045 | The `${{ insert }}` key is not supported: in `env:`, `with:` and matrix `include` lci fails the step or loses the ... | false red | any |  | internal/act/schema/schema.go:checkMapping | confirmed | single |
| #1046 | A whole step `with:` or job `defaults.run:` given as one expression (`with: ${{ matrix.args }}`) makes lci refuse ... | false red | any |  | internal/act/model/workflow.go | confirmed | expr-fields |
| #1047 | Expressions in the parts of a local action.yml that the runner ignores (input `description:`/`required:`, `author:`, ... | false green | any | yes | internal/workflow/action.go | confirmed | single |
| #1048 | A composite action step without `run:` or `uses:` (also `{}`) is skipped as a gap (`unsupported:invalid-step`) and ... | false green | any |  | internal/planner/steps.go | confirmed | action-load |
| #1049 | Where no expression is allowed, lci accepts any expression that starts with a string literal (`contents: ${{ 'read' ... | false green | any |  | internal/act/schema/schema.go:checkSingleExpression | confirmed | single |
| #1050 | A mapping entry whose key is an expression is not checked: a bad expression in its value, and an expression key in ... | false green | any |  | internal/act/schema/schema.go:checkMapping | confirmed | single |
| #1051 | An empty `strategy.max-parallel:` or `cancel-timeout-minutes:`, and an empty `timeout-minutes:` or `if:` in newer ... | false green | any |  | internal/workflow/load.go:nullTimeout | confirmed | single |
| #1052 | Secret leak: the value of a step variable `DOCKER_*`, `HTTP(S)_PROXY` or `ALL_PROXY` is on the command line of ... | damage | containers |  | internal/executor/docker.go:cliEnvKey | confirmed | docker-env-leak |
| #1053 | `secrets: inherit` to a workflow with a `required: true` secret gives a false gap `vars:<SECRET>` ("var-not-set"): ... | false red | any | yes | internal/runner/secrets.go:contextReads | confirmed | single |
| #1054 | A called job that does not read a passed secret loses its job outputs that hold a line of it: a JSON key secret (`{` ... | false red | any | yes | internal/runner/secrets.go:maskUnreadSecrets | confirmed | single |
| #1055 | Another local user can read the secrets in RUNNER_TEMP: the step script with the expanded `${{ secrets.X }}`, the ... | damage | isolate | yes | internal/executor/local.go:Prepare | confirmed | slot-place |
| #1056 | A job output with the `\u00e9` form of a masked non-ASCII value (Python `json.dumps`) is dropped and masked; GitHub ... | false red | any | yes | internal/runner/mask_quote.go:quotedForms | confirmed | single |
| #1057 | `lci run --secret NAME=value` prints the value: `error.message` and `error.details.name` hold the full argument | damage | any |  | internal/config/secrets.go:GatherSecrets | confirmed | single |
| #1058 | At the end of a leg with a job container or docker step, lci runs `chown -R` on the whole repository of the user, ... | damage | isolate, containers |  | internal/executor/docker.go | confirmed | docker-owner |
| #1059 | `docker compose` steps use the compose project of the developer, also with --isolate: `docker compose down -v` in a ... | damage | isolate, containers |  | internal/runner/env.go | confirmed | single |
| #1060 | Containers, compose projects, networks and images that steps make with the docker CLI stay for the next leg, job and ... | false green | containers |  | internal/executor/local.go:Close | confirmed | single |
| #1061 | Leg cache: a cached pass of a job that uses a container image stays green when the tag points to a new image ... | false green | containers |  | internal/runner/cache.go:legCacheKeys | confirmed | leg-cache-key |
| #1062 | `reuse: [duplicate-legs]`: a matrix value that is used only in `command:` or `entrypoint:` of a service is not seen, ... | false green | containers |  | internal/runner/duplicate.go:newDupJob | confirmed | single |
| #1063 | Job and service containers stay after SIGHUP (closed terminal, lost ssh), SIGKILL or a second Ctrl-C, and no later ... | damage | containers |  | cmd/lci/main.go | confirmed | crash-recovery |
| #1064 | In a linked git worktree or a submodule, git does not work in container jobs, docker actions and `docker run -v ... | false red | containers |  | internal/executor/docker.go:jobMounts | confirmed | single |
| #1065 | A docker action whose image has no `chown` (`FROM scratch`, distroless) leaves files of root in the repository of ... | damage | isolate, containers |  | internal/executor/docker.go:RunImage | confirmed | docker-owner |
| #1066 | Job container: a cache restore gives all files to root and drops the setuid bit; GitHub keeps the owner, so a ... | false red | containers |  | internal/shims/cache_archive.go | confirmed | docker-owner |
| #1067 | Container jobs and docker steps fail when the path of the repository has a colon: `docker: invalid spec: ... too ... | false red | containers |  | internal/executor/docker.go:mountArgs | confirmed | single |
| #1068 | An object filter that `&&`, `\|\|` or `case()` returns loses its filter: `contains((cond && needs.*.outputs \|\| ... | false green | any | yes | internal/expr/rewrite.go:wildcards | confirmed | expr-rewrite |
| #1069 | A part of an expression that calls `hashFiles()` gets none of lci's GitHub rules: ... | false green | any |  | internal/expr/rewrite.go:skipEval | confirmed | expr-rewrite |
| #1070 | Blanks around a literal `working-directory:` or `shell:` of a composite action step, and around `working-directory: ... | false green | any | yes | internal/runner/step.go:workingDirShown | confirmed | single |
| #1071 | lci started by git (pre-push hook in a linked worktree, `git rebase -x`, alias) passes `GIT_DIR` to the steps: a ... | false red | any |  | internal/executor/local.go | confirmed | host-env |
| #1072 | --isolate from a git hook: the checkout shim runs git with the `GIT_DIR` / `GIT_INDEX_FILE` of the user: `git commit ... | false red | isolate |  | internal/shims/overlay.go:gitEnvIn | confirmed | git-env-shims |
| #1073 | `lci hook install` and a step that runs `git push`: the pre-push hook starts lci again in the step, without an end ... | damage | any |  | internal/hook/hook.go:Script | confirmed | single |
| #1074 | Default (shared) mode: `git commit`, `git tag`, `git config` and `git worktree` of a release job stay in the ... | damage | shared |  | internal/cli/cmd_run.go:dirtyRunWarning | confirmed | shared-git-state |
| #1075 | --isolate: jobs that share the run workspace (artifact jobs, ADR 0195) see the commits of the earlier job with ... | false green | isolate | yes | internal/shims/fresh.go:scrubClone | confirmed | slot-git |
| #1076 | SIGHUP (closed terminal, lost ssh) or SIGKILL during a run: `git config --global` of a step stays in `~/.gitconfig` ... | damage | any |  | internal/runner/homefiles.go | confirmed | crash-recovery |
| #1077 | --isolate: a second actions/checkout after `git rebase` stopped on a conflict, or with a branch in a linked ... | false green | isolate |  | internal/shims/fresh.go:dropStaleRefs | confirmed | single |
| #1078 | --isolate: a second actions/checkout with `fetch-depth: 0` and `ref:` of a commit made in the job fails with "could ... | false red | isolate |  | internal/shims/checkout.go:checkoutFresh | confirmed | single |
| #1079 | Settings of the user's global git config change results, also with --isolate: `status.showUntrackedFiles=no` or a ... | enhancement | isolate |  | internal/cli/gitwarn.go | confirmed | user-settings |
| #1080 | At the end of a leg lci kills the Gradle daemon that the leg started, also while it runs a build of the developer or ... | damage | any | yes | internal/executor/local.go | confirmed | single |
| #1081 | A leg joins a Gradle daemon that the developer or a parallel leg started and gets its time zone: `TZ` of the step ... | damage | any |  | internal/executor/local.go | confirmed | single |
| #1082 | A job with an infinite or NaN number in its contexts (`matrix: {tol: [0.5, .inf]}`, `.nan`, a call input `limit: ... | false green | any |  | internal/planner/matrix.go | place exists, not traced | single |
| #1083 | `lci hook install`: the pre-push hook tests the working tree, not the commits that git pushes: a push of a broken ... | false green | any |  | internal/hook/hook.go:Script | confirmed | hook-input |
| #1084 | `lci hook install`: the pre-push hook also runs, and blocks, pushes that start no workflow on GitHub: delete a ... | false red | any |  | internal/hook/hook.go:Script | confirmed | hook-input |
| #1085 | `lci hook install --chain` with husky 9: the pre-push hook of the user (`.husky/pre-push`) never runs again, without ... | damage | any |  | internal/hook/hook.go:Script | confirmed | single |
| #1086 | `lci run` and `lci watch` take `.git/index.lock` in the repository of the user: a `git add`, `git commit` or `git ... | damage | any |  | internal/git/git.go:hostRun | confirmed | single |
| #1087 | `lci watch` starts itself again without an end when a step writes a file with a new name in each run ... | false red | any |  | internal/cli/cmd_watch.go:runWatch | confirmed | single |
| #1088 | `lci watch` does not see `chmod` during a run: after `chmod +x tool.sh` it stays red, after `chmod -x` it stays ... | false green | any |  | internal/fswatch/contents.go | confirmed | single |
| #1089 | `lci watch` does not see changes that lci itself counts as input: a new HEAD with the same files (`git commit ... | enhancement | any |  | internal/fswatch/watcher.go:gitDirKind | confirmed | single |
| #1090 | `lci init --triggers --write` on a release workflow (`on: push: tags:`): a tag no longer starts it on GitHub, and ... | damage | any |  | internal/initcmd/triggers.go:ManualPatch | confirmed | single |
| #1091 | `lci watch --json \| head -3`: watch goes on after the reader of its output is gone and runs the workflows at each ... | enhancement | any | yes | internal/executor/proc_unix.go:ignoreSIGPIPE | confirmed | single |
| #1092 | lci started by npm (`npm run ci`, `npm exec`, `pnpm run`) gives npm's environment to the steps, also with --isolate ... | false green | isolate, hosted |  | internal/runner/step.go:processEnv | confirmed | host-env |
| #1093 | A daemon that sets its process title (gunicorn --daemon with setproctitle, redis-server --daemonize, php-fpm) lives ... | false green | any |  | internal/proctree/tracked_linux.go:KillTracked | confirmed | job-orphans |
| #1094 | SIGHUP (closed terminal, lost ssh) or SIGKILL during a run: the background servers of the steps live on, and the ... | false green | any |  | cmd/lci/main.go | confirmed | crash-recovery |
| #1095 | --isolate: the workspace is below `/tmp`, so tools that ignore `/tmp/` in a path find no tests (`jest ... | false green | isolate |  | internal/executor/slot.go | confirmed | slot-place |
| #1096 | A second user of the machine (or the user after one `sudo lci run`) gets no slots, without a message: ... | false red | any |  | internal/executor/slot.go:slotLock | confirmed | slot-place |
| #1097 | A port that is already in use on this machine gives a false green: the server of the step does not start, the ... | false green | any |  | docs/getting-started.md | no code cause named | single |
| #1098 | Exported variables and the `~/.npmrc` of the user change results, also with --isolate and --hosted: `DATABASE_URL`, ... | enhancement | isolate, hosted |  |  | no code cause named | user-settings |
| #1099 | `--parallel`: legs that restore the same actions/cache path below HOME at the same time fail with "file exists"; ... | false red | any | yes | internal/shims/cache_archive.go:writeRestored | confirmed | single |
| #1100 | setup-python: the `sqlite3` module of lci's cached CPython has other SQLite build options (32766 variables, no ... | false green | any |  | internal/toolcache/python.go | confirmed | single |
| #1101 | setup-python: the job gets the pip bundled with that Python (23.0.1 for 3.10, 24.0 for 3.12), GitHub has the current ... | false red | any |  | internal/shims/pyvenv.py | confirmed | single |
| #1102 | setup-python venv: `poetry install` with `virtualenvs.create false` and `uv pip install --system` write into lci's ... | damage | any |  | internal/shims/setup.go:pythonVenv | confirmed | single |
| #1103 | `~/.local/bin`, `~/.cargo/bin` and `~/.dotnet/tools` are on PATH on GitHub; lci uses only the PATH of the host, so a ... | false red | any |  |  | no code cause named | single |
| #1104 | `lci init` writes outside the repository when `AGENTS.md`, `.claude/skills` or `.github` is a committed link that ... | damage | any |  | internal/initcmd/guide.go:writeFile | confirmed | single |
| #1105 | `lci doctor` starts a program of the repository: `shells: {bash: tools/bash}` in `.lci.yml` runs `tools/bash --version` | damage | any |  | internal/doctor/checks.go:checkBash | confirmed | single |
| #1106 | In a folder without git and workflows lci walks up and runs the workflow of any parent folder, also one that another ... | damage | any |  | internal/config/config.go:FindRoot | confirmed | single |
| #1107 | Control characters in workflow, job and step names go raw to the terminal: a workflow file can clear the screen, set ... | damage | any |  | internal/cli/cmd_plan.go | confirmed | single |
| #1108 | A step log that cannot be written (disk full, file size limit) loses its lines without a message: the run is green, ... | false green | any |  | internal/runner/output.go | confirmed | single |
| #1109 | `.github` or `.github/workflows` committed as a link to a folder: GitHub starts no workflow at all, lci runs it ... | false green | any |  | internal/workflow/load.go | confirmed | single |
| #1110 | A committed link to a device, or a pipe, in place of `.lci.yml`, `action.yml`, `actions.lock` or `AGENTS.md` makes ... | false red | any |  | internal/config/config.go:Load | confirmed | blocking-files |
| #1111 | `hashFiles()` that matches a named pipe never ends: `timeout-minutes` of the step and the job and Ctrl-C do not stop ... | false red | any |  | internal/expr/hashfiles.go:hashFiles | confirmed | blocking-files |
| #1112 | `uses: ./../dir` (a local action next to the workspace): GitHub runs it, lci skips it as ... | false red | any |  | internal/workflow/action.go:ReadLocalActionOn | confirmed | single |
| #1113 | A cache restore follows a link at the cache path itself and overwrites files outside the workspace; GitHub replaces ... | damage | any |  | internal/shims/cache.go | confirmed | single |
| #1114 | `--isolate` uses a `lci-slots` folder in the temp directory that another user made and can write to: that user can ... | damage | isolate |  | internal/executor/slot.go:slotLock | confirmed | slot-place |
| #1115 | Linked worktrees: `lci run --failed` takes the failed jobs of the newest run of ANY worktree: `ok: true`, exit 0 ... | false green | any |  | internal/cli/record.go | confirmed | record-identity |
| #1116 | --isolate: `git commit` of the edits while a run goes on: later jobs check out the OLD commit without the edits, and ... | false green | isolate |  | internal/shims/overlay.go | confirmed | single |
| #1117 | Two lci runs at once (also of two repositories): the end of one run takes `git config --global user.name` away from ... | damage | any | yes | internal/runner/homefiles.go | confirmed | single |
| #1118 | After an upgrade, `lci status` is "ready" with a pass of the older lci: the run record does not name its lci ... | false green | any |  | internal/cli/record.go | confirmed | record-identity |
| #1119 | `lci status` is "ready" on `main` after a fast-forward merge of a branch that passed: the workflows with `branches: ... | false green | any |  | internal/cli/record.go | confirmed | record-identity |
| #1120 | Steps start through the path of the lci binary: when lci is removed, moved or downgraded during a run, every later ... | false red | any | yes | internal/executor/spawn_unix.go | confirmed | single |
| #1121 | After an upgrade, `lci run --failed` keeps matrix legs of a run of the older lci without their outputs: the job ... | false red | any | yes | internal/cli/cmd_run.go | confirmed | kept-legs |
| #1122 | `go test` prints `ok (cached)` for a commit that breaks the code: jobs without a restored Go cache use the Go test ... | false green | isolate, hosted |  | internal/runner/step.go:processEnv | confirmed | home-results |
| #1123 | `reuse: [npm-ci]`: `npm ci` is skipped in a package with a `binding.gyp`, so the native addon is not built again: a ... | false green | isolate |  | internal/runner/reuse.go:lifecycleScript | confirmed | npm-ci-check |
| #1124 | --isolate: jobs that pass a build folder or a `.venv` with actions/cache have different workspace paths: the job ... | false red | isolate |  | internal/runner/leg.go:sharesPath | confirmed | one-run-path |
| #1125 | lci started by cargo (`cargo xtask ci`, `cargo run`) gives `RUSTUP_TOOLCHAIN` of the user to the steps: the ... | false green | any |  | internal/runner/step.go:processEnv | confirmed | host-env |
| #1126 | lci started by make (`make ci`) gives make's own variables to the steps: `echo "version=$(make version)" >> ... | false red | any |  | internal/runner/step.go:processEnv | confirmed | host-env |
| #1127 | setup-python: `python3-config` is the one of the host, not of the selected Python: extensions are built with the ... | false red | any |  | internal/shims/setup.go | confirmed | single |
| #1128 | Shared mode: `uv sync` and `uv run` install the old build of the project after a change of its C source: uv finds ... | false green | shared |  | internal/shims/fresh.go:gitModes | confirmed | home-results |
| #1129 | Docker action `post-entrypoint`: `with:`, `env:`, input defaults and `runs.args`/`runs.env` keep the values of the ... | false red | containers |  | internal/runner/docker.go | confirmed | post-frame |
| #1130 | `name:` of a job that calls a reusable workflow is evaluated with the contexts of the called job: `Release ${{ ... | wrong text | any |  | internal/planner/matrix.go:calledLegName | confirmed | call-names |
| #1131 | Leg cache: the second run changes the outputs of a matrix job (and of a matrix call): a tolerated failed leg runs ... | false green | any |  |  | confirmed | single |
| #1132 | Composite action: a step whose `if:` is false fails when its `env:` cannot be evaluated (`if: inputs.list != ''` ... | false red | any |  | internal/runner/step.go | confirmed | single |
| #1133 | Post step inside a composite action: the `env:` and the `with:` of the composite step keep the values of the main ... | false red | any |  | internal/runner/action.go | confirmed | post-frame |
| #1134 | setup-node with asdf, Volta or nodenv: lci says "node 22", but a step in a subfolder with its own version file runs ... | false green | any |  | internal/shims/setup.go:setup | confirmed | single |
| #1135 | On an Alpine (musl) machine setup-node puts the glibc build of Node on PATH: `sh` skips it and runs the Node of the ... | false green | any |  | internal/toolcache/release.go | confirmed | musl |
| #1136 | setup-python on Debian/Ubuntu without `python3-venv`: the job runs in the system Python with all apt packages, so a ... | false green | any |  | internal/shims/setup.go:pythonVenv | confirmed | single |
| #1137 | setup-python: `PYTHONPATH` and the active virtual environment (`VIRTUAL_ENV`, `CONDA_PREFIX`) of the user go into ... | false green | isolate |  | internal/shims/setup.go:pythonVenv | confirmed | host-env |
| #1138 | `BASH_ENV` of the user runs before every `run:` step and undoes setup-node: a `node: [20, 22]` matrix runs 22 twice ... | false green | isolate |  | internal/runner/step.go:processEnv | confirmed | host-env |
| #1139 | setup-java and setup-go: `~/.mavenrc`, `org.gradle.java.home` and `go env -w GOTOOLCHAIN` of the user select another ... | false green | any |  | internal/shims/setup.go:Probe | confirmed | single |
| #1140 | After setup-node, every `nvm use` fails with exit code 11: the shim sets `NPM_CONFIG_PREFIX`, which nvm refuses ... | false red | any | yes | internal/shims/toolchain.go:nodePrefix | confirmed | single |
| #1141 | The time zone and the language of the machine reach the steps, also with --hosted: a test that passes only in New ... | false green | hosted |  | internal/runner/imageos.go:imageVars | confirmed | single |
| #1142 | Shared mode: files in the folders above the repository change the build: a `go.work` or `node_modules` in the parent ... | false green | shared |  |  | no code cause named | user-settings |
| #1143 | `lci doctor` says `ok: true` in a repository that git refuses ("dubious ownership", root in a dev container): each ... | wrong text | any |  | internal/doctor/checks.go:checkGit | confirmed | single |
| #1144 | `npm publish` and `twine upload` in a job use the login of the user (`~/.npmrc`, `~/.pypirc`), also with --isolate: ... | damage | isolate |  | internal/cli/gitwarn.go | confirmed | host-login |
| #1145 | `github.event.repository.default_branch` is empty when the clone has no `origin/HEAD` (a repository made with `git ... | false green | any |  | internal/git/git.go:DefaultBranch | confirmed | single |
| #1146 | An SSH host alias in the origin URL (`git@github-work:owner/repo.git`) is taken for a GitHub Enterprise server: ... | false green | any |  | internal/git/git.go | confirmed | single |
| #1147 | The history and identity warnings know only plain git commands: setuptools-scm and git-cliff after a shallow ... | false green | any |  | internal/cli/gitwarn.go | confirmed | script-regex |
| #1148 | The leg cache does not see a new tag when the step reads tags through a tool (setuptools-scm, `go build`, `git ... | false green | any |  | internal/runner/cache.go | confirmed | leg-cache-key |
| #1149 | `--event pull_request` gives an empty `github.event.pull_request.base.sha` (and `title`, `commits`) without a ... | false green | any |  | internal/runner/event.go:basePayload | confirmed | single |
| #1150 | `env:` in `.lci.yml` gives jobs variables that GitHub does not have and overrides the workflow's `env:` with no gap ... | false green | hosted |  | internal/runner/gaps.go:gaps | confirmed | missing-gaps |
| #1151 | `shells.bash` or `LCI_BASH` that names a missing file: `run:` steps without `shell:` silently run with `sh`, so `[[ ... | false green | any |  | internal/runner/step.go | confirmed | single |
| #1152 | `lci run` that ran nothing is green with no reason: only `on: pull_request` workflows give `ok: true`, `jobs: []` ... | wrong text | any |  | internal/cli/cmd_run.go:filteredWarning | confirmed | single |
| #1153 | `lci run --json` and `--events` do not validate against `lci schema` when an annotation has `step: 0` (job timeout, ... | wrong text | any |  | docs/agents.md | confirmed | single |
| #1154 | False warning "reads git history (HEAD~), but actions/checkout fetches 1 commit" for `fetch-depth: 2`, and for a ... | wrong text | any |  | internal/cli/gitwarn.go:gitWarnings | confirmed | script-regex |
| #1155 | A reusable workflow call whose jobs are all skipped has no outputs in lci: `needs.<call>.outputs.x` is empty and a ... | false green | any |  | internal/runner/runner.go | confirmed in part | single |
| #1156 | `workflow_dispatch` input with an unknown `type:` (`bool`, `Boolean`, `int`) or a scalar `options:` makes lci refuse ... | false red | any |  | internal/workflow/load.go | confirmed | dispatch-keys |
| #1157 | Job `concurrency:` that fails for one matrix leg: GitHub fails the job and starts no leg; lci runs all legs green ... | false green | any |  | internal/runner/concurrency.go | confirmed | single |
| #1158 | `defaults.run.shell` that fails for one matrix leg stops the whole `lci run` (exit 2); GitHub fails only that leg ... | false red | any |  | internal/planner/steps.go | confirmed | plan-stops-run |
| #1159 | Composite step with a failing `env:` that `uses:` another composite action: lci runs the default steps of the inner ... | false red | any | yes | internal/runner/step.go | confirmed | single |
| #1160 | A comma after the last argument of a function (`format('{0}', x,)`) in a job `name:`, `if:` or `strategy:`: GitHub ... | false red | any |  | internal/act/exprparser | imprecise | single |
| #1161 | `!!float .inf`, `!!float .nan`, `!!int 2.0` and `!!int 1e2` make lci refuse the workflow file; GitHub reads them as ... | false red | any |  | internal/workflow/scalar.go | partly wrong | single |
| #1162 | Composite step whose `shell:` expression fails: GitHub still runs the later `if: always()` steps of the action; lci ... | false red | any |  | internal/runner/action.go | confirmed | single |
| #1163 | `startsWith()`, `endsWith()` and `contains()` of two strings that are together over the memory limit pass in lci; ... | false green | any |  | internal/act/exprparser/interpreter.go | confirmed | expr-limits |
| #1164 | A deploy job destroys the logins of the user: `echo "$KEY" > ~/.ssh/id_ed25519`, `base64 -d > ~/.kube/config` and ... | damage | isolate, hosted, containers |  | internal/runner/homefiles.go:homeFilePaths | confirmed | home-files |
| #1165 | `container:`, `services:` and `docker://` with a private image and no `credentials:` pass: lci pulls with the docker ... | false green | isolate, hosted, containers |  | internal/executor/docker.go | confirmed | host-login |
| #1166 | setup-python with `pypy3.11` or `graalpy` runs CPython, and setup-java with `semeru`, `graalvm`, `zulu`, ... runs ... | false green | hosted |  | internal/shims/version.go | confirmed | single |
| #1167 | setup-python: Python 3.8 and 3.9 do not exist for `ubuntu-latest` (now Ubuntu 26.04): GitHub fails the step, lci ... | false green | any |  | internal/shims/setup.go | confirmed | single |
| #1168 | setup-node with Node 5 or older: every `npm` command fails with exit code 127 (`exec: ... | false red | any | yes | internal/shims/toolchain.go:nodePrefix | confirmed | single |
| #1169 | An unknown key directly below `on.workflow_dispatch:` (`secrets:`, `branches:`, `outputs:`) or ... | false red | any |  | internal/act/schema/workflow_schema.json | confirmed | dispatch-keys |
| #1170 | A step name that ends in an expression with an empty value: GitHub keeps the blank before it (`Setup Go `), lci cuts ... | wrong text | any |  | internal/workflow/types.go:FormatStepName | place exists, not traced | single |
| #1171 | Hatch, Pipenv and Poetry keep the project environment in HOME under the path of the project: after a dependency is ... | false green | isolate, hosted |  |  | no code cause named | home-results |
| #1172 | Variables of the runner image (`JAVA_HOME_17_X64`, `VCPKG_INSTALLATION_ROOT`, `AGENT_TOOLSDIRECTORY`, ... | false green | any |  | internal/runner/env.go | confirmed | image-table |
| #1173 | A "free disk space" step runs for real on the user's machine: with passwordless sudo `lci run`, also `--isolate`, ... | damage | isolate, containers |  | internal/cli/parity.go:parityWarnings | confirmed | single |
| #1174 | In a clone with the user's own `git sparse-checkout`, lci tests only the folders that are on disk: missing tests do ... | false green | any |  | internal/git/git.go:hiddenChanges | confirmed | single |
| #1175 | Shared workspace: a checkout step without `submodules: true` or `lfs: true` passes when the user's clone has the ... | false green | shared |  | internal/shims/checkout.go:checkout | confirmed | shared-submodules |
| #1176 | Shared workspace: checkout with `submodules: true` passes when the commit of the submodule was never pushed, and the ... | false green | shared |  | internal/shims/checkout.go:pendingSubmodules | confirmed | shared-submodules |
| #1177 | --isolate in a clone with the user's own `git sparse-checkout`: an uncommitted edit outside the sparse folders is ... | false green | isolate |  | internal/shims/overlay.go:workingTree | confirmed | single |
| #1178 | A tool of the runner image that the machine does not have is not named when the script hides it: `if command -v ... | false green | any |  | internal/runner/missing.go:markMissingTool | confirmed | image-table |
| #1179 | --isolate with `fetch-depth: 0` in a clone with thousands of remote branches: the checkout takes 7 s with 5,000 ... | false red | isolate | yes | internal/shims/fresh.go:remoteOnlySpecs | confirmed | isolate-refs |
| #1180 | Job container with an image in which the runner's Node.js cannot start (`ubuntu:18.04`, `centos:7`, `amazonlinux:2`, ... | false green | containers |  |  | confirmed | node-probe |
| #1181 | `runs-on: ubuntu-slim` has no docker daemon on GitHub: `container:`, `services:`, `docker://` steps and docker ... | false green | containers |  | internal/planner/os.go | confirmed | ubuntu-slim |
| #1182 | A matrix leg with a retired image (`os: [ubuntu-20.04, ubuntu-22.04]`) is `skip:os-covered` with no gap: `parity: ... | false green | any |  | internal/planner/os.go:applyOSPolicy | confirmed | missing-gaps |
| #1183 | Labels that name another CPU (`ubuntu-24.04-ppc64le`, `ubuntu-24.04-s390x`, `ubuntu-24.04-riscv`) run on the x64 ... | false green | any |  | internal/planner/os.go:LabelArch | confirmed | single |
| #1184 | setup-java: a `java-version` that is no SemVer or has no build (`21.0.13.1`, `21.0.13.1+2`, `021`, `1.21`, ... | false green | any |  | internal/shims/version.go:MatchVersion | confirmed | shim-strict |
| #1185 | setup-java in an Alpine job container installs the glibc build of Temurin: `java: not found`, exit code 127; ... | false red | containers |  | internal/toolcache/java.go:javaOS | confirmed | musl |
| #1186 | dtolnay/rust-toolchain and setup-rust-toolchain in a job container without rustup fail with "rustup is not ... | false red | containers |  | internal/shims/rust.go | confirmed | container-tools |
| #1187 | A job that downloads the artifact of a `skip:os-covered` leg fails in lci with "Artifact not found", and the result ... | false red | any |  | internal/runner/gaps.go:gaps | place exists, not traced | single |
| #1188 | A package that a job builds and then installs to test it (`dotnet pack` with a local feed, `yarn add ../pkg.tgz`, ... | false green | isolate, hosted |  |  | no code cause named | home-results |
| #1189 | Setup steps that append to `~/.cargo/config.toml`, `pip.conf` or `~/.aws/credentials`, or clone into `~`, fail from ... | false red | isolate, hosted |  | internal/runner/homefiles.go:homeFilePaths | confirmed | home-files |
| #1190 | User settings that one job writes (`npm config set legacy-peer-deps`, `go env -w`, `gradle.properties`, ... | damage | isolate, hosted |  | internal/runner/homefiles.go:homeFilePaths | confirmed | home-files |
| #1191 | `mvn install` and `publishToMavenLocal` of an earlier commit or job stay in `~/.m2`: a version bump that forgets one ... | false green | isolate, hosted |  |  | no code cause named | home-results |
| #1192 | A tool that one job installs in the home folder (`go install`, `cargo install`, `pip install --user`, `composer ... | false green | isolate, hosted |  |  | no code cause named | home-results |
| #1193 | The program under test finds its own files of an earlier run in `~/.config`: an end-to-end test (`login`, then ... | false green | isolate, hosted |  |  | no code cause named | home-results |
| #1194 | Matrix call leg cancelled by fail-fast: `if: cancelled()` jobs of the called workflow are skipped in lci and ... | false red | any |  | internal/planner/callif.go:LegIf | confirmed | cancel-if |
| #1195 | A called workflow behind a caller `if:` that is true: a nested call with one skipped job gets the result `skipped`, ... | false green | any |  | internal/workflow/call.go:expandCall | confirmed | single |
| #1196 | `concurrency:` of a job that calls a reusable workflow is ignored: two calls of one group run at the same time and ... | false green | any |  | internal/runner/concurrency.go:legGroup | confirmed | conc-model |
| #1197 | `max-parallel` and fail-fast of a matrix that calls a reusable workflow work per called job, not per call: with ... | false red | any |  | internal/workflow/call.go | confirmed | single |
| #1198 | In a job with `container:` or `services:`, GitHub's `steps` context has one more entry (outcome `success`) from the ... | false red | containers |  | internal/runner | no code cause named | single |
| #1199 | Annotations of a cancelled job: `Canceling since a higher priority waiting request for <group> exists` is missing ... | wrong text | any |  | internal/runner/output.go:canceled | confirmed | single |
| #1200 | A leg that fails with `--no-cache`, `--strict` or `--hosted` keeps its older cached pass: `lci run --failed` then ... | false green | hosted |  | internal/runner/cache.go:cachePut | confirmed, incomplete | single |
| #1201 | --isolate: one git warning on stderr (`core.fsyncObjectFiles` in `~/.gitconfig`, `GIT_TRACE=1`) makes the checkout ... | false green | isolate |  | internal/shims/overlay.go:gitEnvIn | confirmed | git-env-shims |
| #1202 | User git settings change `github.event`: `i18n.logOutputEncoding` / `i18n.commitEncoding` give a commit message and ... | false green | any |  | internal/git/git.go | confirmed | single |
| #1203 | A workflow with `paths:` whose files are changed only by the uncommitted edit does not run and nothing says so: `lci ... | enhancement | isolate |  |  | no code cause named | single |
| #1204 | `lci watch`: while one workflow calls a missing (or refused) reusable workflow and another has `paths:`, each run ... | false green | any |  | internal/cli/cmd_watch.go:affectedWorkflows | confirmed | single |
| #1205 | An `env` value or an input over 128 KiB: `actions/checkout`, `upload-artifact`, `cache` and `setup-*` fail on GitHub ... | false green | any |  | internal/runner/shim.go | confirmed | node-probe |
| #1206 | `NODE_OPTIONS` in the `env:` of a job or workflow (`--require ./test/setup.cjs`, `--import=tsx`, a typo): ... | false green | any |  | internal/runner/shim.go | confirmed | node-probe |
| #1207 | `tmux` in a step uses the tmux server of the developer, also with --isolate: `tmux kill-server` in a workflow ends ... | damage | isolate |  | internal/runner/env.go | confirmed | single |
| #1208 | `eval "$(ssh-agent)"` in a step leaves one `ssh-agent` with the loaded private key behind after each run, also with ... | damage | isolate |  | internal/proctree/tracked_linux.go:KillTracked | confirmed | job-orphans |
| #1209 | A server started with `sudo ... &` lives on after the job and the run, without a message: the next job and the next ... | false green | any |  | internal/executor/local.go:Close | confirmed | single |
| #1210 | A file that a tool writes to the default temp folder is not in `/tmp`: `cat /tmp/report.json` fails (false red), and ... | false red | any | yes | internal/executor/local.go:tempEnv | confirmed | single |
| #1211 | The longer temp folder of a leg breaks Unix sockets: `OSError: AF_UNIX path too long` in a test that passes on ... | false red | any | yes | internal/executor/local.go | confirmed | single |
| #1212 | `fromJSON()` of an object with thousands of keys takes quadratic time (12,000 keys: 49 s for one read, GitHub under ... | false red | any |  | internal/expr/rewrite.go:readJSON | confirmed | single |
| #1213 | A step with many outputs takes quadratic time: 20,000 `::set-output` lines run 87 s and hit `timeout-minutes: 1` ... | false red | any | yes | internal/runner/output.go:setOutput | confirmed | single |
| #1214 | `nohup lci run` gives the ignored SIGHUP to the steps: a bash `trap ... HUP` never runs and `kill -HUP` does not end ... | false red | any |  | internal/executor/spawn_unix.go:spawnMain | confirmed | single |
| #1215 | The outputs of all jobs of a run are limited to 52,428,800 bytes on GitHub ("Job outputs would exceed run limit"); ... | false green | any |  | internal/runner/leg.go | confirmed | single |
| #1216 | `concurrency:` of a called workflow: with three calls, a matrix call, a nested call or a second workflow, lci runs ... | false green | any |  | internal/runner/wfconc.go:callReady | confirmed | conc-model |
| #1217 | Concurrency deadlock inside a run: a nested called workflow, a called job or a calling job whose group is held by a ... | false green | any |  | internal/runner/concurrency.go:deadlock | confirmed | conc-model |
| #1218 | A called workflow whose `concurrency:` group is empty, or whose `cancel-in-progress:` is the string `'true'`, runs ... | false green | any |  | internal/runner/wfconc.go:evalCallGroup | confirmed | single |
| #1219 | A job `concurrency:` group and a workflow (or called workflow) group with the same name do not see each other in ... | false green | any |  | internal/runner/concurrency.go:legGroup | confirmed | conc-model |
| #1220 | `jobs.*` in an output of a reusable workflow also lists the jobs of nested calls in lci: `!contains(jobs.*.result, ... | false green | any |  | internal/workflow/call.go:jobsToNeeds | confirmed | single |
| #1221 | Matrix call: the outputs of the call mix job outputs of different legs (and lci can take another leg as the last); ... | false red | any |  | internal/runner/runner.go:lastCallLeg | confirmed | single |
| #1222 | `timeout-minutes: ${{ inputs.x }}` in a workflow that is called with a matrix fails the call: "the expression gives ... | false red | any | yes | internal/runner/runner.go:startJob | confirmed | single |
| #1223 | A `with:` value of a call that fails at plan time (one matrix leg without the key) stops the whole `lci run` with ... | false red | any |  |  | confirmed | plan-stops-run |
| #1224 | A call that fails before a job of it starts (empty run-time matrix, bad `timeout-minutes`, `concurrency` or nested ... | false red | any |  | internal/runner/runner.go:startJob | confirmed | single |
| #1225 | A workflow that a newer run cancels (`cancel-in-progress: true`): the jobs with `if: always()` or `if: cancelled()` ... | false green | any |  | internal/runner/wfconc.go:cancelWorkflow | confirmed | cancel-if |
| #1226 | --isolate on a tree with uncommitted changes: also staged files are unstaged in the workspace, so jobs that ask git ... | false red | isolate |  | internal/shims/overlay.go | confirmed | single |
| #1227 | setup-java without a Maven input: lci does not write `~/.m2/toolchains.xml` and says nothing, so a build with ... | false red | any |  |  | no code cause named | single |
| #1228 | A commit that is already pushed: `github.event.before` is the commit itself and `commits` is empty, so jobs that ... | false green | any |  | internal/git/git.go:PushRange | confirmed | single |
| #1229 | A run with uncommitted changes does not say so: `git diff $BEFORE $SHA` and `nx affected` do not test the edit, a ... | enhancement | any |  | internal/shims/fresh.go | confirmed | single |
| #1230 | Shared mode: a tool cache of an earlier run in the repository folder (`.turbo`, `.nx`, `.testmondata`, a sqlite ... | false green | shared |  | internal/cli/cache.go:leftFilesWarning | confirmed | shared-left-files |
| #1231 | Shared mode: `git fetch --depth=1 origin main` in a step turns the full clone of the user into a shallow one, for ... | damage | shared |  |  | no code cause named | shared-git-state |
| #1232 | Shared mode: `origin/<branch>` of the pushed branch is the old tip or missing; on GitHub it is the tested commit: a ... | false green | shared |  | internal/shims/checkout.go | confirmed | single |
| #1233 | Service containers are named after the service id, not the image: `docker ps --filter name=postgres` finds nothing ... | false red | containers |  | internal/executor/docker.go:startContainers | confirmed | single |
| #1234 | Shared mode: the local `main` of the user is in the way of steps that make one: `git branch --track main ... | damage | shared |  | internal/cli/cmd_run.go | confirmed | shared-git-state |
| #1235 | Job `concurrency:`: when the running job of a group ends, the jobs and legs that it starts enter the group first on ... | false green | any |  | internal/runner/runner.go:schedule | confirmed | conc-order |
| #1236 | Matrix or call with a cancelled and a failed part: on GitHub the one that ends first gives `needs.<job>.result`; lci ... | false red | any |  | internal/runner/runner.go:jobStatus | confirmed | single |
| #1237 | Leg cache: the second `lci run` of a workflow with a job `concurrency:` group is green: the cancelled leg passes ... | false green | any |  | internal/runner/runner.go:schedule | confirmed | single |
| #1238 | `--parallel 2` or more, but fewer slots than jobs: legs of one `concurrency:` group arrive one after the other, ... | false green | any |  | internal/runner/runner.go:schedule | confirmed | conc-order |
| #1239 | A matrix leg that waits for its `concurrency:` group is not cancelled by fail-fast until the group is free: the jobs ... | false red | any |  | internal/runner/runner.go:legFinished | confirmed | conc-order |
| #1240 | Default `--parallel 1`: a matrix with `max-parallel: 1` and a `concurrency:` group gets the gap ... | false red | any | yes | internal/runner/concurrency.go:serialGroups.note | confirmed | single |
| #1241 | A job that `cancel-timeout-minutes` ends has no outputs on GitHub; lci still gives the outputs that were set before ... | false red | any |  | internal/runner/leg.go:runLeg | confirmed | single |
| #1242 | Jobs in stages (each job needs all jobs of the stage before) take exponential time: 55 `echo` jobs in 11 stages of 5 ... | false red | any |  | internal/act/exprparser/functions.go | confirmed | single |
| #1243 | --isolate: in a `container:` job, git does not get the credentials of actions/checkout@v6: `git push` and `git ... | false red | isolate, containers | yes | internal/shims/fresh.go | confirmed | single |
| #1244 | New branch in a clone without `origin/HEAD`: each `lci plan` and `lci run` asks the remote, also when git has no ... | false red | any | yes | internal/git/git.go | confirmed | single |
| #1245 | setup-python with a Python that is already in the tool cache waits for python.org when the network does not answer ... | false red | any | yes | internal/toolcache/pythontests.go | confirmed | single |
| #1246 | Leg cache: `github.run_number` or `github.run_attempt` in the `container:` or `services:` of a job is not in the ... | false green | containers |  | internal/runner/cache.go | confirmed | leg-cache-key |
| #1247 | A job of a called workflow that fails before its first step: `error` and `hint` name the caller file (`fix ... | wrong text | any |  | internal/runner/failures.go:fieldHint | confirmed | single |
| #1248 | An unhealthy service shows no cause: `service db is unhealthy: ` with nothing after the colon, because lci drops the ... | wrong text | containers |  | internal/executor/docker.go:waitHealthy | confirmed | single |
| #1249 | False `env.tool_missing`: `node is not installed`, `fix: nvm install --lts` for a tool that the machine has (missing ... | wrong text | any |  | internal/runner/missing.go:missingTool | confirmed | single |
| #1250 | YAML errors point at the wrong line: a wrong indentation names the first line of the block (line 6 for an error on ... | wrong text | any |  | internal/workflow/load.go:yamlLine | place exists, not traced | single |
| #1251 | After a failed `lci run --event <x>` the hint says `fix the cause, then run: lci run --json`: without `--event` this ... | wrong text | any |  | internal/errs/errs.go | confirmed | hint-flags |
| #1252 | The answer of a failed run often leaves out the line with the cause: `tail: []` without a sign when the workflow has ... | enhancement | any |  | internal/cli/budget.go:shrinkFailures | place exists, not traced | single |
| #1253 | An action pinned by commit SHA gets the rules of the newest major: `upload-artifact@<v4.3.6>` drops hidden files, ... | false red | any |  | internal/shims/artifact_shims.go:actionMajor | confirmed | sha-version |
| #1254 | A deprecated `actions/cache` or artifact action pinned by commit SHA (or a tag such as `v3-node20`) runs green in ... | false green | any |  | internal/planner/steps.go:deprecatedRef | confirmed | sha-version |
| #1255 | A deprecated action version (`actions/cache@v2`, `upload-artifact@v3`) on a step that its `if:` skips leaves no gap ... | false green | any |  | internal/planner/steps.go | confirmed | action-load |
| #1256 | Built-in masks are out of date: GitHub masks `ghs_` tokens of the new format (`_`, `-`, dots, any length) and JWTs ... | damage | any |  | internal/runner/output.go:maskPatterns | confirmed | single |
| #1257 | `concurrency: ${{ fromJSON(...) }}` with an object works on GitHub (group, cancel-in-progress, queue); lci ignores ... | false red | any |  | internal/runner/concurrency.go:groupName | confirmed | conc-value |
| #1258 | Concurrency group from an expression: lci trims blanks (`'x '` and `'x'` become one group, so a job is cancelled) ... | false red | any |  | internal/runner/concurrency.go:groupName | confirmed | conc-value |
| #1259 | A literal `concurrency` group over 400 bytes: GitHub refuses the whole workflow file; lci runs it | false green | any |  | internal/runner/concurrency.go:groupName | confirmed | conc-value |
| #1260 | Fail-fast annotation in a called workflow: GitHub writes `"it.test.fail" failed`, lci writes `"it/test.fail"` | wrong text | any |  | internal/runner/runner.go:legFinished | confirmed | single |
| #1261 | The `name:` of a job that calls a reusable workflow is cut to 100 characters in lci; GitHub keeps it whole | wrong text | any | yes | internal/planner/matrix.go:calledLegName | confirmed | call-names |
| #1262 | A local `action.yml` in UTF-16 keeps the source text of typed values (`0x10`, `True`, `1.50`), and one in UTF-32 ... | false green | any |  | internal/workflow/encoding.go:actionText | confirmed | single |
| #1263 | Hex floats with `P`, a sign or no digit before the point (`0x1P4`, `-0x1p4`, `0x.8p1`) are numbers in a workflow ... | false red | any |  | internal/workflow/scalar.go:hexFloatRE | confirmed | single |
| #1264 | Docs: three sentences in README and agents.md that lci does not follow (container paths, "same tree" cache, node major) | docs | any |  |  | no code cause named | docs |
| #1265 | --isolate: a commit that changes a source but forgets its committed generated file passes: in a reused slot only the ... | false green | isolate |  | internal/shims/fresh.go:scrubClone | confirmed | slot-times |
| #1266 | A dependency that GitHub cannot download passes: `npm ci`, `go run` and `cargo --offline` take it from the user's ... | false green | isolate, hosted |  |  | no code cause named | home-results |
| #1267 | reuse: [npm-ci]: a step that changes `node_modules` after `npm ci` (`patch`, `patch-package`, a generated client) is ... | false green | isolate |  | internal/runner/reuse.go | confirmed | npm-ci-check |
| #1268 | --isolate: jobs of a run with artifacts share one workspace path, so home-folder state named after the path goes ... | false green | isolate | yes |  | confirmed | single |
| #1269 | reuse: [npm-ci]: the `package.json` of a workspace that is a second clone or a submodule is not in the key: `npm ci` ... | false green | any |  | internal/runner/reuse.go:npmManifests | confirmed | npm-ci-check |
| #1270 | --isolate with reuse: [npm-ci]: in a run with artifacts a job gets the `node_modules` of ANOTHER job, with the ... | false green | isolate | yes | internal/shims/fresh.go:parkNodeModules | confirmed | single |
| #1271 | `rubocop` and `golangci-lint` pass a commit that breaks a rule: they keep their results in the home folder of the ... | false green | isolate, hosted |  | internal/runner | no code cause named | home-results |
| #1272 | `lci run --event pull_request`: `HEAD^1` is the commit before the last one, not the base branch, so the usual "what ... | false green | any |  | internal/planner/plan.go | confirmed | single |
| #1273 | Linter settings in the home folder of the user (`~/.rubocop.yml`, `~/.golangci.yml`, `~/.config/ruff`, ... | false green | isolate, hosted |  | internal/runner | no code cause named | user-settings |
| #1274 | Default (shared) mode: `prisma migrate reset --force` in a job empties the ignored `dev.db` of the user, and a job ... | damage | shared |  | internal/cli/cache.go:leftFilesWarning | confirmed | shared-left-files |
| #1275 | Job container: a `working-directory` (step or `defaults.run`) with a blank, a local JavaScript action in a folder ... | false green | containers |  | internal/executor/docker.go | place exists, not traced | docker-cmdline |
| #1276 | actions/cache: a path that starts with `-`, or a file name with a backslash escape (`a\tb.txt`) or a newline, cannot ... | false red | any |  | internal/shims/cache.go | confirmed | single |
| #1277 | Artifacts: a file name with a backslash comes back as a folder (`ns\Class.html` -> `ns/Class.html`), and control ... | false red | any |  | internal/shims/artifact_shims.go:storeArtifact | confirmed | single |
| #1278 | A workflow file whose name has a control character, a newline or U+2028 is a startup failure on GitHub; lci runs it ... | false green | any |  | internal/runner | no code cause named | single |
| #1279 | actions/cache: a cache key with a newline: the action prints the key, so GitHub runs a workflow command in it ... | false red | any |  | internal/shims/cache.go | confirmed | single |
| #1280 | `hashFiles` fails on GitHub when the search meets a file whose name is not valid UTF-8, also one that the pattern ... | false green | any |  | internal/expr/hashfiles.go | confirmed | single |
| #1281 | Job container: a custom `shell:` with an absolute path that is only in the image (`/bin/ash -e {0}` in Alpine) fails ... | false green | containers |  | internal/executor/docker.go:lookPath | confirmed | single |
| #1282 | Job container: in a multi-line `path:` of upload-artifact and cache only the first line gets the container path of ... | false green | containers |  | internal/shims/artifacts.go | place exists, not traced | shim-paths-container |
| #1283 | A called workflow under a caller matrix: a job `name:` with `needs` stays raw text (`call (a) / test ${{ ... | wrong text | any | yes | internal/runner/runner.go:evalNames | confirmed | call-names |
| #1284 | --isolate with `fetch-depth: 0`: one remote branch with a U+3000 or U+00A0 blank in its name makes the checkout of ... | false red | isolate | yes | internal/shims/fresh.go | confirmed | isolate-refs |
| #1286 | A workflow whose jobs are all skipped by `if:` does not enter its workflow-level `concurrency:` group in lci; on ... | false green | any |  | internal/runner/wfconc.go:workflowGroups | confirmed | single |
| #1287 | A reusable workflow call error in a file that the event does not start (`workflow_dispatch`, `schedule`, other ... | false red | any |  | internal/workflow/call.go:ExpandCallsWith | imprecise | call-load-error |
| #1288 | A workflow that calls an invalid local workflow file stops the whole `lci run` (exit 2, no job of any file runs); ... | false red | any |  | internal/workflow/call.go:ExpandCallsWith | wrong place | call-load-error |
| #1289 | A bad `strategy.matrix` (exclude key that is no matrix key, `[]`, `{}`, empty include/exclude entry) in a skipped ... | false green | any |  | internal/planner/plan.go | confirmed | single |
| #1290 | `CI.yml` and `ci.yml` in one repository on Linux: neither can be selected by file name, `--workflow ci.yml` and ... | false red | any |  | internal/planner/dag.go:findWorkflows | confirmed | single |
| #1291 | A job without the needed `needs:` finds the artifact or cache of an earlier job, because legs run one after the ... | false green | any |  | internal/shims/artifact_shims.go:downloadArtifact | confirmed | hidden-race |
| #1292 | `lci run --failed`: actions/cache entries of the first attempt are lost, also those of a kept (passed) matrix leg; a ... | false red | any | yes | internal/cli/cmd_run.go | confirmed | single |
| #1293 | Two jobs or legs that upload the same artifact name: GitHub gives one of them by chance, also an older one; lci ... | false green | any |  | internal/shims/artifact_shims.go | confirmed | hidden-race |
| #1294 | Matrix legs run one after the other, so the leg that wins a race is always the same: a job output that two legs set, ... | false green | any |  | internal/runner/runner.go | confirmed | hidden-race |
| #1295 | `lci run --rerun last` ("re-run all jobs") runs nothing for a job whose script or local composite action reads ... | false green | any |  | internal/runner/cache.go:readsRunMeta | confirmed | leg-cache-key |
| #1296 | `lci run --rerun last --failed` runs a passed needed job again and gives its new output and artifact to the failed ... | false red | any |  | internal/cli/cmd_run.go:keptLegs | confirmed | kept-legs |
| #1297 | Named shared memory (`/dev/shm`) and System V IPC of a job stay for the next job and the next run, also with ... | false green | isolate, hosted |  |  | no code cause named | single |
| #1298 | A server on a fixed port fails with "Address already in use" in the second matrix leg or in a second `lci run` ... | false red | any |  |  | no code cause named | single |
| #1299 | lci run by root (dev container, cloud VM): permission tests are skipped, ports below 1024 and writes to /etc work; ... | false green | hosted |  | internal/shims/restore_other.go | place exists, not traced | single |
| #1300 | `runs-on: ubuntu-slim` has 1 CPU on GitHub; lci gives the steps all CPUs of the machine, also with --hosted: a ... | false green | hosted |  | internal/planner/os.go | confirmed | ubuntu-slim |
| #1301 | Default mode on a machine whose /tmp is a tmpfs (Fedora, Arch, Debian 13): moving a file from RUNNER_TEMP to the ... | false red | shared |  | internal/executor/local.go | confirmed | single |
| #1302 | `options: >` / `command: >` of a service or job container and `args: >` of a `docker://` step: the last value keeps ... | false red | containers |  | internal/runner/leg.go:evalContainer | confirmed | docker-cmdline |
| #1303 | `volumes:` of a job container or service: GitHub knows only the mode `:ro` (any letter case) and drops every other ... | false red | containers |  | internal/executor/docker.go:containerArgs | confirmed | docker-cmdline |
| #1304 | `DOCKER_HOST`, `DOCKER_CONTEXT`, `DOCKER_TLS_VERIFY` in the `env:` of a job or step, or in GITHUB_ENV, break every ... | false green | containers |  | internal/executor/docker.go:cliEnvKey | confirmed | docker-env-leak |
| #1305 | `toJSON(job)`, `job.*` and `fromJSON(toJSON(job))` have only the `id` of a service: `ports` and `network` are ... | false red | containers |  | internal/expr/expr.go:jobContext | confirmed | single |
| #1306 | Fields of `container:` and `services:` that GitHub puts into the docker command line as text: a repeated `ports` ... | false red | containers |  | internal/executor/docker.go:startContainers | confirmed | docker-cmdline |
| #1307 | Post step of a composite (or docker) action: GitHub reads its action.yml again and fails the job when a step removed ... | false green | containers |  | internal/runner/action.go | confirmed | single |
| #1308 | Post step of a composite action: after one inner post fails, lci gives the next inner posts the failed status ... | false red | any |  | internal/runner/action.go:runStage | confirmed | single |
| #1309 | A local action that an earlier step generates with an action.yml that GitHub cannot load (YAML error, unknown key, ... | false green | any |  | internal/runner/step.go:appearedAction | confirmed | single |
| #1310 | A repository that calls its own action or reusable workflow by its own branch (`uses: owner/repo/path@<this ... | false green | any |  | internal/remote | confirmed | single |
| #1311 | A local action whose `runs.main` is git-ignored (`dist/` built but not committed) passes in default mode without a ... | false green | shared |  | internal/runner/step.go:ignoredAction | confirmed | ignored-file |
| #1312 | A status function inside an index (`fromJSON(...)[failure()] == 'on'`) does not count as one for GitHub, so the step ... | false green | any |  | internal/runner/runner.go:callsStatusFunction | confirmed | single |
| #1313 | Negative zero, rest of #406 and #60: `-0 && x` and `x \|\| -0` give `0` in lci and `-0` on GitHub; a matrix value ... | false red | any |  | internal/act/exprparser/interpreter.go:getSafeValue | confirmed | single |
| #1314 | A misspelled or unknown input of a shimmed action (`fetch_depth: 0` on checkout, `python-verison`, `restore-key` on ... | false green | any |  | internal/shims | confirmed | shim-strict |
| #1315 | `actions/cache@v3`: a step with an error passes on GitHub (`fail-on-cache-miss: true` with a miss, no `key`, no ... | false red | any |  | internal/shims/cache.go | confirmed | tag-table |
| #1316 | download-artifact with `github-token` and an empty `run-id` or `repository` (`run-id: ${{ inputs.run_id }}` on push) ... | false green | any |  | internal/shims/artifact_shims.go | confirmed | shim-strict |
| #1317 | Version words in another letter case pass in lci, GitHub fails: `node-version: LTS/*` or `Latest`, `go-version: ... | false green | any |  | internal/shims/version.go | confirmed | shim-strict |
| #1318 | setup-uv v7 and later: a space-separated `version: '>=0.9 <0.12'`, `resolution-strategy: Highest` and an empty ... | false green | any |  | internal/shims/setup.go | confirmed | shim-strict |
| #1319 | --isolate: checkout with an empty `persist-credentials` (`${{ inputs.keep }}` on push) writes the token into the git ... | false green | isolate |  | internal/shims/fresh.go | confirmed | shim-strict |
| #1320 | --isolate: checkout v3 and v4.0.0-v4.1.1 keep an earlier `sparse-checkout` in a second checkout without it; lci ... | false green | isolate |  | internal/shims/fresh.go | confirmed | tag-table |
| #1321 | setup-python v6 with a `pip-install` that fails: lci drops the outputs, `pythonLocation` and PATH; on GitHub they ... | false red | any |  | internal/shims/setup.go | confirmed | shim-fail-drops |
| #1322 | setup-go v3 with `cache: true` and no `go.sum`: GitHub fails the step, lci only warns "Restore cache failed" (false ... | false green | any |  | internal/shims/setup.go | confirmed | tag-table |
| #1323 | `actions/upload-artifact/merge` before v4.4.0 (`@v4.3.6`) drops hidden files in lci; the action keeps them (false red) | false red | any |  | internal/shims/artifact_merge.go | confirmed | tag-table |
| #1324 | setup-node v7.1.0 and later: `node-version-file: ${{ github.workspace }}/.nvmrc` works on GitHub, lci fails with ... | false red | any | yes | internal/shims/setup.go | confirmed | tag-table |
| #1325 | Artifact and cache shims check in another order than the action: `overwrite: true` with a failing upload keeps the ... | false red | any |  | internal/shims/artifact_shims.go | confirmed | shim-strict |
| #1326 | setup-python v4 and v5.0-v5.4: `python-version-file: .tool-versions` (and `pyproject.toml` before v4.7.0) works in ... | false green | any |  | internal/shims/versionfile.go | confirmed | tag-table |
| #1327 | setup-bun v2.0.1-v2.1.0 with a range (`bun-version: 1.3.x`): GitHub fails with HTTP 400, lci passes; it has this ... | false green | any |  | internal/shims/setup.go | confirmed | tag-table |
| #1328 | `--job <caller>/<job>` runs nothing and is green when the called file has the name of the calling job (`checks:` ... | false green | any |  | internal/planner/dag.go:resolveSelection | confirmed | single |
| #1329 | `lci run --job <caller>` does not override `skip_jobs` for a reusable workflow call: the called jobs stay ... | false green | any |  | internal/planner/plan.go | confirmed | single |
| #1330 | `lci run --workflow-run <id>` of a run narrowed with `--job`: the upstream conclusion is `success` though its other ... | false green | any |  | internal/cli/replay.go:upstreamRuns | confirmed | narrowed-record |
| #1331 | `lci run --rerun last` after `lci run --job lint` gives attempt 2 to jobs and whole workflows that never ran: `if: ... | false green | any |  | internal/cli/cmd_run.go:claimRunNumbers | confirmed | narrowed-record |
| #1332 | `lci run --failed` and `--rerun last` do not keep `--isolate` or `--hosted` of the failed run: with nothing fixed, ... | false green | isolate, hosted, shared |  | internal/cli/cmd_run.go:restoreRunEvent | confirmed | record-identity |
| #1333 | `lci plan` always uses `github.run_number` 1: from the second run on it names the wrong jobs and matrix legs (`if ... | wrong text | any |  | internal/planner/plan.go | confirmed | single |
| #1334 | `strategy.max-parallel` is 0 in a called job when the caller has a matrix; GitHub gives 1 (as without a matrix): ... | false red | any |  | internal/planner/plan.go:callLeg | confirmed | single |
| #1335 | `lci run --rerun last --failed` with a matrix that calls a reusable workflow: the later jobs of a call that passed ... | false red | any |  | internal/cli/cmd_run.go:keptLegs | confirmed | kept-legs |
| #1336 | `lci plan` marks a local action that an earlier step makes as `unsupported:local-action-missing`, but `lci run` runs ... | wrong text | shared |  | internal/planner/steps.go | confirmed | single |
| #1337 | `TERM` of the user's terminal reaches the steps, also with --isolate and --hosted: `tput` passes, GitHub fails with ... | false green | isolate, hosted |  | internal/executor/local.go | confirmed | host-env |
| #1338 | A step that has no token on GitHub is green with the user's own login and leaves no gap: `gh` without `GH_TOKEN` in ... | false green | isolate, hosted |  | internal/runner/jobtoken.go:ghLogin | confirmed | host-login |
| #1339 | An image that exists only on this machine (`docker build -t app:dev .`) passes in `container:`, `services:` and ... | false green | isolate, containers |  | internal/executor/docker.go:pullArgs | confirmed | single |
| #1340 | Default mode: a job without `actions/checkout`, or with the checkout after the first use, sees the whole repository ... | false green | shared |  | internal/cli/gitwarn.go | confirmed | single |
| #1341 | Default mode: a git-ignored file that the workflow names itself (`node-version-file: .nvmrc`, the lock file of ... | false green | shared |  |  | no code cause named | ignored-file |
| #1342 | `core.fileMode=false`: a script that git stores as 100644 passes in the default mode without the exec bit warning ... | false green | shared |  | internal/cli/parity.go:parityWarnings | confirmed | single |
| #1343 | Default mode: the "reads git history" warning does not know the base branch or tags: `git diff origin/main...HEAD`, ... | false green | shared |  | internal/cli/gitwarn.go:historyRe | confirmed | script-regex |
| #1344 | False warnings "reads git history" and "no step sets git user.name": `HEAD^{tree}`, `git describe --always`, `git ... | wrong text | any |  | internal/cli/gitwarn.go | confirmed | script-regex |
| #1345 | A job or step whose `if:` is false only because lci skipped something (output of a skipped action, `needs.x.result` ... | false green | any |  | internal/runner/gaps.go:untestedJobs | confirmed | missing-gaps |
| #1346 | `lci run` plans the push for `origin/<same branch name>`, not for where `git push` goes (`push.default=upstream`, ... | false green | any |  | internal/git/git.go | confirmed | single |
| #1347 | `lci run` in a subfolder that has its own `.github/workflows` (which GitHub never runs) makes `lci status --local` ... | false green | any |  | internal/config:FindRoot | confirmed | single |
| #1348 | Shared mode: a tree that `git status` calls clean can differ from the checkout (LF in a file with `eol=crlf`, an ... | false green | isolate, shared |  | internal/git/git.go:Clean | confirmed | single |
| #1349 | A step that `if: env.TOKEN != ''` skips because `secrets.GITHUB_TOKEN` has no local value leaves no gap: parity is ... | false green | any |  | internal/runner/gaps.go:gaps | confirmed | missing-gaps |
| #1350 | `lci status` does not name the event of a run with `--event-file`: after `--event-file issue.json` the text is ... | wrong text | any |  | internal/cli/github.go:replayNote | confirmed | single |
| #1351 | `guard.dirty_tree` for a file that `git status` does not show (assume-unchanged flag, ... | wrong text | any |  | internal/errs/errs.go | confirmed | single |
| #1352 | A run that fails only for an invalid workflow file is described as "failed locally on linux: 0 of 1 job failed": ... | wrong text | any |  | internal/cli/github.go:describe | confirmed | single |
| #1353 | --isolate: a job output with an absolute path (`echo "app=$PWD/bin/app" >> "$GITHUB_OUTPUT"`) points into the ... | false red | isolate |  | internal/executor/slot.go:close | confirmed | one-run-path |
| #1354 | A step that deletes the workspace folder (`rm -rf "$GITHUB_WORKSPACE"` as a clean-up): on GitHub each later action ... | false green | any |  | internal/shims/fresh.go | confirmed | node-probe |
| #1355 | --isolate: after a step leaves a tracked folder unreadable (`chmod 000 testdata/private`, a permission test), the ... | false red | isolate |  | internal/shims/fresh.go:scrubClone | confirmed | slot-git |
| #1356 | --isolate: after a step made CRLF files (`git config core.autocrlf true` + `git reset --hard`, or a changed ... | false red | isolate |  | internal/shims/fresh.go:scrubClone | confirmed | slot-git |
| #1357 | The variables of the AI agent that starts lci (`CLAUDECODE`, `GEMINI_CLI`, `CODEX_*`, `CURSOR_AGENT`) reach the ... | false green | any |  | internal/runner/step.go:processEnv | confirmed | host-env |
| #1358 | lci started by `bundle exec`, `bin/ci` of Rails 8.1, `composer run` or `nx run` gives their environment to the ... | false red | any |  | internal/runner/step.go:processEnv | confirmed | host-env |
| #1359 | A `run:` step that uses pnpm, uv, bun, poetry or ruff without its setup step passes when the user has the tool; ... | enhancement | hosted |  | internal/cli/gitwarn.go | confirmed | image-table |
| #1360 | `lci doctor` ignores that lci downloads tools: on a machine without the Node of the workflow it exits 3 and says ... | wrong text | any |  | internal/doctor/tools.go | confirmed | single |
| #1361 | `lci init --triggers --write` on a workflow file with a byte order mark whose first line is `on:`: lci does not see ... | false green | any |  | internal/workflow/local.go:localTriggerRE | confirmed | single |
| #1362 | `lci --cwd <dir>`: the `hint` commands leave out `--cwd`, so the logs hint of a failure ends with ... | wrong text | any |  | internal/runner/failures.go | confirmed | hint-flags |
| #1363 | A name in `skip_jobs` of `.lci.yml` that matches no job (a typo, a renamed job) is ignored without a word: the job ... | false green | any |  |  | confirmed | single |
| #1364 | A run in which a job was only cancelled by its `concurrency:` group is `run.job_failed` "1 of 2 jobs failed" with ... | wrong text | any |  | internal/runner/failures.go | confirmed | single |
| #1365 | The warning of an unsupported job lists the blocked jobs of the whole workflow as "the jobs that need it": `svc did ... | wrong text | any |  | internal/cli/cmd_run.go:unsupportedWarnings | confirmed | single |
| #1366 | After 20 more runs `lci logs <job>` of a cached leg fails: the run that made the leg is deleted while its cache ... | wrong text | any |  | internal/state | confirmed | single |
| #1367 | getting-started.md: `lci init`, `lci run`, `lci push` as printed stops at the push with `guard.dirty_tree`; "passed ... | docs | any |  | internal/cli/cmd_push.go | confirmed | docs |
| #1368 | README.md: setup-java downloads its JDK, `--strict` of `lci run` does not refuse gaps, the gap list lacks vars, ... | docs | any |  |  | no code cause named | docs |
| #1369 | agents.md and the text of `lci init`: wrong input type is not always an error, `--memory-headroom` alone does not ... | docs | any |  | AGENTS.md | no code cause named | docs |
| #1370 | install.md and README.md: the tag `v0.1.0` does not exist, so `git checkout v0.1.0` and `go install ...@v0.1.0` fail ... | docs | any |  |  | no code cause named | docs |
| #1371 | cli-contract.md: "Every hint names a concrete next command" does not hold for nine hints, and the escape for a ... | docs | any |  | internal/cli/replay.go | place exists, not traced | docs |
| #1372 | ARCHITECTURE.md: internal/runner imports internal/act too, the package table lacks fswatch, ordinal and sysmem, and ... | docs | any |  | internal/workflow | confirmed | docs |
| #1373 | Help texts: `uninstall` keeps quiet that a java folder in LCI_TOOL_CACHE is removed, `--inputs` promises a type ... | docs | any |  | internal/cli/cmd_uninstall.go | confirmed | docs |
| #1374 | `lci cache info` and `lci cache clean` do not know the folder of fetched remote actions: with `remote_actions: true` ... | enhancement | any |  | internal/cli/cmd_cache.go | confirmed | single |
| #1375 | `secret_file`, `--secret` and `vars:` take names that GitHub does not let anyone create (`GITHUB_PAT`, ... | false green | any |  | internal/config/secrets.go:secretName | confirmed | single |
| #1376 | A `.lci.yml` that is a link to a missing file is read as "no configuration", without a word: `hosted: true`, ... | false green | any |  | internal/config/config.go:Load | confirmed | single |

## Filing (orchestrator)
- No new issues. Comments with the right cause: #1288, #1287, #1160, #1161 (code places checked by me). #1113 is a part of #954; it is left open for the maintainer to close.
