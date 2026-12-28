# Brief for difftest children

Goal: find NEW lci bugs by differential testing. Build small fixture codebases with planted
bugs, run each on real GitHub Actions and with lci (Windows host + WSL Ubuntu), and report
every behavior where lci differs from GitHub. You do NOT fix lci and you do NOT file issues:
the orchestrator dedupes and files. You write findings.

## Linux-only rounds (2026-12-23, cloud Linux host; overrides the Windows and WSL text in this file)
- No Windows host and no WSL: only the native Linux leg runs. Use `python3 harness/linux_host.py all <fixture>...` from the repo
  root (same out/<name>/report.md). Fixtures use `ubuntu-latest` only. Never claim a Windows result.
- lci on PATH = `~/.local/bin/lci` = main e0abca6 (batches 10-12: 245 commits after 138b83f2, never swept). Old builds: see your task.
- The runner gives lci and the steps a private HOME and removes tokens and CLAUDE*/GITHUB_* variables. Set your own `DT_HOME` and
  `DIFFTEST_WORK` (your task names them), so children do not share a tool cache. For by-hand lci runs use the same env
  (`linux_host.clean_env()`), never the real HOME.
- Host: Ubuntu 24.04, 4 cores, 15 GB. No pwsh, no Docker daemon. All HTTPS goes through a proxy with a host allowlist: a refused
  host (`[agent-proxy]` lines, HTTP 403 on connect) is an environment gap, not an lci bug. Do not try other routes to it.
- Do not `git commit`, `git push` or switch branches in the lci-difftest checkout (the harness pushes only fx/<fixture>); the
  orchestrator commits. Write only `fixtures/<prefix>-*`, `findings/<prefix>*` and `out/<prefix>-*`.
- Issues never hold real paths, user names, e-mail addresses or tokens. Dummy secrets only. No lci push/post, no `lci cache clean`.
- Mark a finding "(main only)" when lci 5b2d0a9 behaves as GitHub there; a file that 5b2d0a9 refuses to load is not "main only".
- GitHub auxiliary branches and tags (not fx/<fixture> of a finding) must be listed in findings and deleted at the end.

## Setup (already done, do not redo)
- Harness: `D:\Coding\lci-difftest\harness\difftest.py` (read its docstring). Run from
  `D:\Coding\lci-difftest`: `python harness/difftest.py all <fixture> [<fixture>...]`.
  It pushes `fixtures/<name>` to branch `fx/<name>` of the PUBLIC repo sankalphs/lci-difftest,
  runs lci on Windows (`lci` on PATH) and in WSL (`Ubuntu-26.04`, `~/.local/bin/lci`, clean PATH),
  waits for GitHub, and writes `out/<name>/report.md` (+ gh.json, windows.json, linux.json, gh-*.log).
- Run `all` with several fixtures at once, in the background (run_in_background), it takes 3-15 min.
- Local runs check out the branch `fx/<name>` (not a detached HEAD) as an UNPUSHED branch (no upstream, no
  origin/fx/<name>), as before a real `lci push`. The repo default branch is `main` (harness only).
- WSL was RESET on 2026-12-10 (fresh Ubuntu-26.04). It now has only: python3 (= python, venv), git, gcc/make
  (build-essential), unzip, zip, jq, curl, uv (~/.local/bin; lci needs it for setup-python). No cargo, Java, dotnet, pwsh, bun, node, go. lci downloads
  node/go/python/java for setup-* (ADR 0073). Other tools: install user-local (~/.local, ~/.cargo) only if
  your area needs them, or apt as root (`wsl -d Ubuntu-26.04 -u root apt-get install -y <pkg>`); note what you added. Windows has python, go, node, java, dotnet, bun, cargo (msvc,
  added to PATH by the harness).
- lci source: `D:\Coding\lci` (read only; do not switch branches there). ADR index: `docs/DECISIONS.md`.

## Fixture rules
- Directory `fixtures/<prefix>-<name>/` with `.github/workflows/*.yml` and a small real codebase.
  Use only your prefix (given in your task). Never edit the harness or other children's fixtures.
- Plant bugs on purpose: failing tests, compile errors, lint errors, panics, wrong exit codes, etc.
  Also keep a passing job, so a fixture shows both green and red.
- Matrix `os: [ubuntu-latest, windows-latest]` so both sides compare. Workflows on `push`.
- Print values to compare as a log line that is exactly `DIFF::<key>=<value>` (bash: `echo "DIFF::k=$v"`,
  pwsh: `Write-Output "DIFF::k=$v"`). Only print values that should be equal on GitHub and lci
  (not paths, run ids, timestamps). Per-fixture ignores: `difftest.json` `{"ignore_markers": [...]}`.
- Keep each fixture fast (< 3 min on GitHub). No secrets. No marketplace actions except common
  ones (checkout, setup-*, cache, upload/download-artifact, dtolnay/rust-toolchain, etc.).

## Triage each mismatch
1. Read `out/<name>/report.md`, the GitHub log (`gh-<jobid>.log`) and the lci step log.
2. Rule out: environment gaps (tool missing or a different preinstalled version), and documented
   design: ADRs in `D:\Coding\lci\docs\DECISIONS.md` (e.g. 0002 no Docker, 0040 checkout fetches
   nothing, 0042 cache, 0076 setup-python venv, 0008 os-policy). Known non-bugs: in_venv marker.
3. Reduce it to a minimal workflow in a new fixture `<prefix>-min-<topic>` and confirm it with the harness
   (GitHub and lci). A finding needs a GitHub run URL as evidence.
4. Check duplicates: `gh issue list -R sankalphs/lci --state all --search "<words>"` and the same with
   `-R Sathvikar01/lci`. Note any close match.
5. Look at the lci source to name the likely file/function (short).

## Output
Append findings to `D:\Coding\lci-difftest\findings\<prefix>.md`, one section per finding:
title (short, like an issue title), OS (windows/linux/both), lci version (`lci version`), minimal
workflow (yaml), steps to reproduce (commands), expected (GitHub, with run URL), actual (lci output),
likely cause (file:line), duplicate check result. Also add a table of every fixture you ran:
fixture | windows MATCH/diffs | linux MATCH/diffs.
Final message: the number of fixtures run, matches, and the finding titles. Short.

## Limits
- No git push to D:\Coding\lci or to sankalphs/lci. No issues, no PRs. The harness push to the
  lci-difftest repo is the only push.
- Do not run `go test` on the lci repo. Keep at most ONE harness `all` command running at once
  (put several fixtures in it). Wave 1 ran out of memory and restarted the WSL VM. It happened again on 2026-12-07 (JVM fixtures from 2 children at once): run JVM, Julia or other heavy toolchains one fixture at a time, and rerun WSL legs that ran during a VM restart.
- Do not leave `corepack enable` or `npm install -g` in fixtures: they write into lci's shared tool cache
  (filed as #45) and change later results for everybody.

## Environment notes (after wave 1)
- (Before the 2026-12-10 WSL reset, WSL also had pwsh 7.7 and bun; gone now.) Windows has no MSVC linker: Rust Windows legs
  cannot build (not an lci bug). The Windows `dotnet` has no SDK.
- lci builds (2026-12-14, R wave 2): Windows `lci` and WSL `~/.local/bin/lci` = main 138b83f2 (smoke-tested). Before
  that (2026-12-13 restart): Windows abdb238b, WSL 6a2dd183 (same tree, ~790 commits after 5b2d0a9). Earlier rounds
  used 5b2d0a9. WSL also has apt `openjdk-25-jdk-headless` (from RV). The WSL lci tool cache was wiped on 2026-12-14
  and refilled in part (node, python, deno).
- PR #139 changed (good places to hunt): Windows downloads run System32 curl.exe (internal/fetch; redirect/header/proxy
  rules in Go); internal/sha256 + internal/osrand replace crypto/* (hashFiles, cache keys, ids); act's model,
  exprparser and schema copied into internal/act (go-git, logrus gone); Git for Windows bash starts WITHOUT its
  launcher (internal/executor/gitbash_windows.go; LCI_GIT_BASH_LAUNCHER=1 restores it); setup-python fast venv pip
  launchers written in Go on Windows; shared checkout reads HEAD from ref files (git.HeadSHA), ignored files read in
  the background; --isolate legs use fastFetch instead of git fetch --depth=1, slot scrub without reset --hard.

## Already filed on sankalphs/lci (do not report again)
#32 add-mask encoded forms; #33 github.action for local/composite actions; #34 strategy.max-parallel default;
#35 job defaults.run merge; #36 failed reusable call outputs; #37 called job name under caller matrix;
#38 object/array matrix values in job names; #39 skipped matrix job expanded per leg;
#40 setup-go@v5 go-version-file toolchain line; #41 setup-uv cache-hit/UV_CACHE_DIR;
#42 setup-java distribution output; #43 setup-java@v4 version files; #44 empty .lci-fetched marker;
#45 corepack/npm -g leak into the tool cache; #46 ! in branches-ignore/paths-ignore; #47 branches with only ! patterns;
#48 on: create not run; #49 one invalid workflow file stops the whole run; #50 newer-major rules on older
majors (node devEngines v4/v5, python plain files v5, uv python-version output v5/v6); #51 package.json non-object;
#52 Windows pythonLocation\python.exe; #53 go.mod without go line; #54 two setup-python share one venv;
#55 unreadable version passes; #56 setup-java version without build; #57 pip cache post-step failure;
#58 GITHUB_HEAD_REF/BASE_REF unset on push; #59 github.env/path in step env:; #60 negative zero (fromJSON, YAML);
#61 stdin is NUL (isatty true on Windows); #62 node20 forced to node24; #63 action_path ./ cleaned;
#64 node action in composite: no GITHUB_ACTION_PATH; #65 X.* order (needs.* random, others sorted);
#66 call skipped by if: still expands its jobs; #67 checkout ref output for a SHA ref; #68 --hosted no ImageOS;
#69 fresh checkout git config (core.autocrlf/eol on Linux legs, no gc.auto=0); #70 literal string into
number/boolean call input passes; #71 called job under caller matrix gets caller strategy/matrix {};
#72 exit codes (signal -1, Windows unsigned); #73 setsid orphan outlives run; #74 Windows start /b lives on;
#75 --pr on the head branch: checkout fails (HEAD != merge); #76 --pr event.before/after empty;
#77 PR replay checkout ref: head_ref keeps merge tree; #78 matrix include/exclude exact match (GitHub loose);
#79 exclude-all skips job (GitHub runs once); #80 job names: fromJSON include key order, empty/null ", ";
#81 fromJSON strict vs Newtonsoft (NaN, comments, ...); #82 number literals (.5, 1e+3, 007, 0o17, +1, -0x10);
#83 fractional job timeout-minutes; #84 non-boolean job continue-on-error per leg;
#85 upload-artifact same name from another job fails; #86 cache key case-insensitive (GitHub sensitive);
#87 cache enableCrossOsArchive ignored on Windows; #88 shell name case (PWSH/CMD/Bash);
#89 empty working-directory expression uses the default; #90 Windows rooted working-directory \ or /;
#91 custom `bash -c ". {0}"` forward-slash path on Windows; #92 index wildcard [*] invalid;
#93 toJSON U+0085 raw; #94 job.workflow_* / check_run_id missing, job.container {} , github.repositoryUrl etc.;
#95 matrix {} (not null) in a job without a matrix; #96 problem matchers ignored; #97 refused stop-commands token;
#98 empty-message annotations; #99 runner-made annotations missing (deprecations, set-env, summary limit, fail-fast).
#100 failed job output keeps other outputs; #101 concurrency group case (job groups, one run);
#102 job timeout-minutes: 0 fails; #103 second YAML document rejected; #104 if: ~/'' rejected,
timeout-minutes .inf rejected / ~ accepted; #105 expressions in shell/needs/env+with+matrix keys/step id;
#106 continue-on-error yes/on accepted; #107 YAML tags; #108 run: "" skipped as invalid;
#109 dispatch number inputs typed/refused; #110 dispatch empty/missing inputs, event.inputs {} vs null;
#111 dispatch boolean True/FALSE, string default yes/off; #112 repository_dispatch types: ~ rejected;
#113 repository_dispatch cannot run (enhancement); #114 setup-java no settings.xml/toolchains.xml;
#115 Linux SIGPIPE not ignored in steps; #116 setup-python allow-prereleases (free-threaded t dropped, uv
~X.Y.0-0 / X.Y-dev not downloaded); #117 setup-go@v5 go-version output with go.mod toolchain switch; #118 push timestamp = author date;
#119 push commits list (new branch only HEAD, distinct, forced); #120 --isolate depth 0 lacks origin/* branches;
#121 --isolate fetch-tags v4/v5 gets all tags; #122 env-file decoding (UTF-16 no BOM, U+FEFF, invalid UTF-8);
#123 NUL in output/env value breaks step start; #124 GITHUB_PATH prepend duplicate;
#125 workflow_run workflows: run-name / case; #126 workflow_run chain head_branch; #127 workflow_run event fields;
#128 case() refused at load; #129 validation gaps (cancel-in-progress, models: write, environment deployment/name,
snapshot.version, secrets: Inherit); #130 GITHUB_ACTION unset for local node action without id;
#131 secrets: inherit skips required-secret check; #132 no debug mode (enhancement);
#133 nested format()/toJSON() exponential time; #134 GitHub size limits (expression length/depth, 500 KB file, run size);
#135 matrix > 256 stops the whole run; #136 reusable depth off by one; #137 job outputs > 1 MiB pass;
#138 artifact name of 256 chars fails; #141 setup-go pre-release forms (1.21.0-rc.2 / 1.22rc1);
#142 setup-node rc versions + mirror without node-versions manifest; #143 Git bash no-launcher MINGW64 on a
ucrt64+mingw64 root; #144 Windows steps inherit host console code page (437, GitHub 65001);
#145 --isolate slot keeps git state (assume-unchanged, index v4, bisect, rr-cache, worktrees); #146 --isolate
checkout ref: <branch> only as origin/<branch> fails; #147 --isolate checkout filter: ignored.
Isolate helpers: harness/zc_pub.py, zc_local.py.
#148 remote action copy: CRLF on Windows + .lci-fetched marker; #149 uses @refs/tags/ @refs/heads/ tags/ heads/ skipped;
#150 unresolvable action ref under if: false: no gap (GitHub fails Set up job); #62 now also covers node12/node16.
Correction: remote actions are fetched with git (internal/remote), NOT curl.exe; only tool downloads use internal/fetch.
Tool cache: ZD added node 12.22.12 on both hosts.
#151 setup-node cache lockfile by stat (case on Windows, directory); #152 setup-python cache: poetry without poetry passes;
#153 upload-artifact/merge no shim (enhancement); #154 upload-artifact invalid inputs upload nothing / negative retention;
#155 . and .. path segments accepted (artifact, cache); #156 cache/restore cache-primary-key empty on failure.
#157 schedule/cron validation; #158 on: refuses files GitHub accepts (event case, types, keys, input decls);
#159 push: [main]/push: main accepted, branches: [] matches nothing; #160 schedule event cannot run (enhancement).
#161 remote JS actions get no toolkit cache service (setup-deno cache lost between jobs, rust-cache skips body; enhancement).
#162 empty values pass (concurrency, shell, id, uses, container {}, include [{}]); #163 empty runs-on under if: false / group ""; #164 max-parallel 0/-1/1.5 refused; #165 unknown shell refused at load; #166 services image shorthand refused; #167 (low) wrong key/line in step type errors. Comment on #102 (timeout-minutes -1).
#168 paths on forced push (merge base); #169 root file HEAD empties head_commit; #170 new branch at known commit runs paths workflows; #171 invalid paths patterns not refused, \a matches a; #172 (low) new branch two lines diff base by date.
Comments: #99 (setup-java v4 deprecation warning not made by shim), #44 (real VM crash left 0-byte cache entry).
#173 call secrets mapping secrets.X empty; #174 masks not trimmed; #175 call-passed secrets not masked; #176 (low) unread-secret job output dropped. Comment on #99 (skip-output and empty add-mask warnings).
#177 --event-file real PR payload (opened null merge sha, synchronize old merge). Comment on #171 (branches patterns too). pull_request_target cannot run (not filed; GitHub blocks it by default since 2026-12-02).
#178 skip:needs-unsupported no gap (green push); #179 container/services/docker on windows-latest acceptable gap; #180 (low) matrix image unsupported. Comment on #162 (service without image). WSL: never run git init in $HOME; quote variables for the right shell.
#181 setup-uv@v5 python-version no .venv activation. Comment on #57 (setup-uv v6 post-step cache path). Do not re-publish a fixture branch with an orphan force-push (GitHub started no run): rename the fixture instead.
#182 call with: re-evaluated on called scope (+github.job); #183 run-time with: wrong type runs; #184 string input keeps non-string type.
#185 --event-file pull_request_review payload taken as pull_request; #186 (enh) release/create/delete/issues/issue_comment/label/milestone/pull_request_review events refused.
#187 leg cache key lacks push range; #188 leg cache toJSON(github) run_attempt not keyed.
#189 strict os-mismatch skip no gap (green push), + covered legs design q; #190 runs-on group nosuchgroup runs as full match.
#191 task_cache commit reads (toJSON(github), checkout commit); #192 action dir mutation persists; #193 (low) leg cache line endings. Comment on #187 (local tag). Do not harness-run fixtures/zw-cache (toJSON(secrets) => action_required); zw-astate mutates the action cache copy.
#194 shared github.run_id across workflows (false red); #195 wf+job same group deadlock; #196 called workflow concurrency ignored; #197 (low) --parallel 1 no note.
#198 pre hook not run under plan-time if; #199 post order (registration); #200 (low) composite inner posts as separate steps.
#201 artifacts shared across workflows of one run.
#202 default step name raw ${{ }}; #203 annotation caps; #204 (low) name edge cases. Comment on #49 (job name expr fails stops run).
#205 called job permissions over caller grant runs green; #206 remote call refused by GitHub only a gap (ok true); #207 (low) toJSON unknown github/job key "" vs null.
XC regression sweep (88 old fixtures on 5b2d0a9): no regressions, no fixed issues. Repo now has ~19 tags: fixtures that read tags differ from old GitHub runs.
#208 Linux /dev/tty SIGTTIN hang; #209 (enh) steps write global ~/.gitconfig. Note: diff.relative=true was in global git config on both hosts 2026-12-07 01:13-02:15 UTC. WSL has no jq: actions that apt-get via sudo hang (#208); avoid them.
#210 (enh) WSL /mnt repo no exec-bit warning; #211 (low) Windows+WSL lci on one repo do not share concurrency locks.
#212 compare operators right-assoc; #213 hashFiles text in operand skips rewrites; #214 (low) paren filter index, runtime parse refused. Comments #65, #82. #215 cancel kills at once (no SIGINT); #216 always() step cancelled by job timeout; #217 (low) composite job.status after timeout. Comment #36.
#218 push refspec plans current branch; #219 skip_jobs not a gap; #220 change+restore during push undetected; #221 skip-worktree deleted file clean; #222 refspec src moves during run; #223 (low) ignored .lci.yml accept_skips; #224 (design) --event status text; #225 (low) shallow clone isolated legs fail. Push-gate (XG) is covered.
#226 matrix include/exclude pattern match (objects, arrays); #227 array expression spliced into matrix sequence; #228 Include/Exclude case are plain keys; #229 (low) fromJSON matrix case-dup keys first wins. Comments #162 (exclude [{}]), #80 (include-leg name order), #204 (literal name suffix), #78 (false vs 0). Matrix fuzz (XI) is covered; findings/xi_tool.py runs ubuntu-only fixtures on the Windows host with --os-policy all.
#230 whole env: expression sets nothing; #231 Windows PATHEXT in env breaks shell lookup; #232 defaults.run env.X evaluated per step; #233 (low) composite outputs see inner GITHUB_ENV. Comment #58 (unset runner vars user-settable). Env/PATH fuzz (XH) is covered.
#234 stop-commands carries into next steps; #235 job output object/array passes; #236 lone CR not a line end; #237 late child output 2 s vs 5 s; #238 (low) prop key==value; #239 (low) unicode case fold; #240 (low) adjacent masks; #241 (low) bogus ::echo::; #242 (low, design) 1 MiB command; #243 (low) summary dir; #244 (low) annotation int32 line. Comment #97 (all command-name stop tokens). Workflow/file-command fuzz (XJ) is covered.
#245 status functions stop at a reusable-workflow call; #246 --parallel: job with all needs skipped starts before ancestors finish. Comment #36 (empty call output dropped). Job-graph fuzz (XK) is covered. Note: fixture folder xk-win2 is published on branch fx/xk-win.
#247 empty with:/inputs: key passes; #248 (low) inputs keys lower-cased; #249 (low) composite output without value is ""; #250 (low) absolute runs.main; #251 (low) runs.using case. Comment #99 (deprecationMessage, pre warnings). Local-action fuzz (XL) is covered.
#252 Linux CRLF stripped from run scripts; #253 Windows cmd ignores PATH; #254 (design) Windows bash/sh ignore PATH. Comments #91 ($0 slashes), #165 ({0,60} refused at load). Shell/script fuzz (XN) is covered; one-file-per-case fixtures run with findings/xk_tool.py.
#255 filter **/ needs / boundary; #256 null filter refused; #257 \d \w regex escapes in filters; #258 (low) number pattern canonicalized; #259 (low) >1000 commits runs all path-filtered workflows. Comments #159 (empty lists), #171 (more refused patterns), #47 #46 (only-! paths/tags, tags-ignore), #158 (push types). on: filter fuzz (XM) is covered.
#260 dispatch defaults/choice options YAML 1.1 vs 1.2; #261 (low) called workflow inputs include dispatch inputs. Comments #182 (with: renamed input lost), #109 (timeout/number call false greens), #111 (quoted typed defaults). Dispatch-input fuzz (XP) is covered: dispatch a fixture with gh workflow run <file> --ref fx/<fixture> when the file also has a push trigger.
#262 artifact empty inputs treated as absent; #263 upload trailing /; #264 upload unmatched [; #265 Linux upload backslash escape; #266 cache paths same three; #267 (low) artifact names (Windows control chars, case collide, "."); #268 (low) Windows NTFS char fails upload; #269 (low) download pattern POSIX class with -; #270 (low) download !(...) extglob. Artifact fuzz (XO) is covered.
#271 --tag payload base_ref/compare/commits; #272 (enh) github.token empty, missing_secrets silent. Third-party actions (XQ) are covered; tag pushes via findings/xq_tag.py. Host has no Visual Studio (msvc-dev-cmd, setup-msbuild cannot run). Docker Desktop is installed but not running.
#273 hashFiles unreadable dir passes; #274 hashFiles link in literal path; #275 Windows --follow-symbolic-links junction; #276 hashFiles bad pattern [!] [^]; #277 (low) ~; #278 (low) **/ root files; #279 (low) UTF-16 ?; #280 (low) pattern text, disguised dots. Comment #239 (Windows fold). hashFiles fuzz (XS) is covered; fixtures/xs-fuzz1 differs from its published branch, use xs-fuzz2.
#281 null mapping key dropped (false green); #282 typed mapping keys + action input collision; #283 alias keeps source text; #284 (low) signed/upper hex/octal; #285 (low) cp1252 file refused; #286 (low) << key refused. Comments #107 #123 #60 #134 #204 #248. YAML syntax fuzz (XR) is covered.
#287 Windows --isolate smudges LFS with lfs: false; #288 Linux symlinked workflow file runs; #289 (low) Windows .github/Workflows case. Comment #69 (core.symlinks). Repo layout/checkout (XU) is covered. Without --isolate a second checkout does not clean the user tree: design (ADR 0040), not a finding. The host Git has no core.longpaths.
#290 setup-node yarn/pnpm probe in root not cache-dependency-path dir. Comment #152 (cache: pip no probe). Package managers (XT) are covered. WSL node 24 times out on some hosts in its 250 ms connect attempt (raise it with NODE_OPTIONS, see fixtures/xt-py-pdm2). taiki-e/install-action runs sudo on Linux (hangs, #208).
#291 concurrency group null/object/400+ chars; #292 run-name never evaluated; #293 literal expressions not type-checked at load; #294 newer permission scope literal refused; #295 concurrency.queue refused; #296 (low) environment name > 255. Comment #162 (required non-empty fields, root cause act schema.go). Job-key schema validation (XV) is covered. Environment-name cases create GitHub environments in this repo: delete them after (gh api -X DELETE repos/sankalphs/lci-difftest/environments/<urlencoded>). Do not regenerate fixtures/xv-perm on Windows (case-only file names).
#297 composite continue-on-error steps.* reads job steps; #298 plan-time if: error stops whole run; #299 node post with:/env: stale job.status, composite not re-evaluated; #300 (low) composite if: error does not stop composite. Step status (XW) is covered; rerun xw-fuzz1/2 from their fx/ branches (local folders were regenerated).
#301 bare repo internal.error; #302 shell-missing failures[].code empty; #303 --pr/--workflow-run exit codes undocumented; #304 (low) --json 4096-byte budget; #305 (low) --json parse error as text; #306 (low) gaps type; #307 (low) hints. CLI contract (XX) is covered. Warning: `wsl -- bash -lc '...'` re-parses the command; variables are lost and the cwd is the Windows repo: put WSL commands in a script file (XX once committed into D:Codingci this way). Scratch repos must be outside any git work tree.
#308 stdout/stderr share one pipe (partial line joins a command; add-mask leak); #309 BOM at start of step stdout/stderr kept raw; #310 (low) invalid UTF-8 in stdout commands not replaced with U+FFFD (comment on #122). Locale/encoding/output capture (XY) is covered; host TZ/culture/TERM pass-through is ADR 0032 design.
#311 steps/needs object filters not flattened; #312 fromJSON depth > 64 accepted; #313 (low) fromJSON duplicate/case-variant keys; #314 (low) fromJSON big ints rounded not truncated; #315 server-side expression rules (toJSON escapes <> in job if/name/matrix). Comments on #81, #65, #229. Expression builtin functions (XZ) are covered; push payload github.event.repository is partial in lci (design).
#316 (low) github.workflow name not trimmed / canonicalized. YA F1 (filters keep entries without the property) = comment on #311; YA comment on #207 (unknown struct fields give "" not null). YA stopped early (API error): runner.* / default env var coverage may be incomplete.
#317 required input with default can be omitted (GitHub startup_failure); #318 malformed local reusable uses: is a gap, not an error. Comments on #182 (github.job in callee default/output), #311 (jobs.* in workflow_call output). Reusable workflows (YB) are covered.
#319 id-token: write gives no OIDC vars and no gap. Comments on #94 (github.output/state/step_summary empty in run:), #58 (GITHUB_ACTION_REPOSITORY/REF unset in local actions). Context fields and default env (YA+YD) are covered; ref_protected: true not tested.
#320 shims ignore the action ref (deprecated/unknown refs green); #321 cache post not registered after a failed main step under continue-on-error; #322 cache post reuses main path:; #323 cache/save empty key/path fails (GitHub warns); #324 (low) cache path # comments and !! negation; #325 (low) restore loses dir modes (Linux); #326 (low) key byte limit; #327 (low) ~ with job HOME; #328 restore fails when a file is in place of a dir. Cache and step summary (YC) are covered; setup-* cache-hit false is ADR 0041/0086 design.
#329 (Linux) working-directory lnk/.. cleaned as text; #330 relative GITHUB_PATH entry used for the shell lookup; #331 relative custom shell path runs (GitHub fails); #332 (low) working-directory blanks not trimmed. Comments on #165 (matrix shell at load), #162 (empty matrix shell/working-directory). Defaults/working-directory/paths (YF) are covered.
#334 node action runs.main/post not a file runs (module resolution); #335 (low) colliding INPUT_ names use map order. Comments on #248, #161, #99. Node action metadata/runtime (YG) is covered. Note: #333 is a PR by Sathvikar01 (hashFiles fixes).
#336 job cancel-timeout-minutes ignored (always() cleanup runs unbounded). Comment on #99 (timeout annotations). Timeouts/fail-fast/concurrency in one run (YE) are covered. Host note: global git http.postBuffer is 1 GB; with low memory set http.postBuffer=1048576 for clones.
#337 checkout ref: short SHA / HEAD / @ pass (ADR 0040 item 4); #338 (Windows) ref case-insensitive; #339 checkout token: empty passes; #340 (low) github-server-url ignored; #341 (low) --isolate fetch-depth ParseFloat. Comments on #121, #67. Checkout options/git state (YH) are covered; yh-co2 tagref and the #121 case need the deleted tags (rename the fixture to rerun). Windows harness clones: GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576.
#342 (low) --isolate merged PR replay detaches HEAD; #343 (low) closed unmerged PR replay fetches only refs/pull/N/merge; #344 (question) --pr on merged/closed PR replays synchronize. Comment on #177 (closed payloads fine). PR events (YI) are covered via real PRs between fx/yi-* branches; workflow_run/repository_dispatch/schedule need workflow files on main (not done).
#345 secret with " or \ leaks in %q error text; #346 (Windows) non-ASCII secret leaks via OEM code page (root #144). Comments on #144, #32. Secrets/masking (YJ) are covered.
#347 (low) 1000+ unnamed run steps accepted; #348 YAML node limit 50k not enforced; #349 local composite depth > 10 fails (GitHub 80+ ok); #350 (low) step timeout-minutes > 71582 runs. Platform limits (YK) are covered; a 1 MiB step summary hangs the GitHub job (do not retest).
#351 setup-bun shim fails on bad bun-version-file (GitHub warns); #352 setup-bun shim accepts rejected version specs; #353 (low) no-cache not a YAML boolean; #354 (low) bun-download-url empty, registry-url ignored. Comments on #208 (setup-php sudo), #96 (setup-dotnet csc matcher). Languages (YL): .NET/bun covered; setup-ruby/setup-php need a hosted image or sudo (not lci bugs). Host env passes into steps (ADR 0032): CLAUDECODE=1 from the agent session changes bun test output on Windows legs.
#356 invalid add-matcher file passes; #357 (low) annotation file path cleaned; #358 mask applied before annotation properties parse; #359 (low) composite annotation cap per level; #360 (low, Windows) ACTIONS_ALLOW_UNSECURE_COMMANDS key case. Comments on #96, #99. Annotations/matchers (YM) are covered. #355 is a Sathvikar01 PR. Do not set ACTIONS_STEP_DEBUG on the shared repo.
#361 setup-python/go empty booleans; #362 (low) setup-uv activate-environment boolean; #363 architecture aliases amd64/x86_64; #364 (low) BOM in pyproject/package.json stripped; #365 setup-python .tool-versions; #366 setup-python ~=; #367 setup-go version files loose; #368 (low) setup-node version files; #369 (Windows) black shim runs python3 Store stub; #370 (low) black src ''; #371 (low) black output-file ignored. Comments on #55 (incl. java-package/use_pyproject notes), #50. setup-* shim inputs (YN) are covered.
#372 unset vars.X reads "" with no report (green); #373 runs-on labels GitHub never serves run as a match. Comment on #190. runs-on/containers/vars/environments (YO) are covered. To rerun yo-vars/yo-min-vars on GitHub, set repo var YO_FLAG (and YO_NAME, YO_SHARED, env yo-env with YO_EV) first, then delete them.
#374 git-ignored workflows/callees/local actions run from disk and reuse cached passes (green guard). Leg cache invalidation (YP) is covered: flags, config, refs, commits, dirty tree all invalidate; host env/PATH/time/ignored files are documented limits.
#375 uses: owner/repo.git runs green; #376 remote ref with @ runs green (GitHub refuses file); #377 remote actions from git checkout, not archive (export-ignore/subst, LFS); #378 (low) uses: forms GitHub runs are gaps; #379 deleted action repo runs from saved ref (offline). Comments on #150, #63, #318. Remote action resolution (YR) is covered; tag yr-pkg@1.0 and fx/yr-lib* branches stay for repro.
#380 run from a symlink/junction path: hashFiles '' and Windows cache miss; #381 (low) Linux node action path with a double quote; #382 repo git refuses (dubious ownership/UNC) runs green as non-git. Comment on #274. Odd host paths (YQ) are covered; yq_cases_*.json need fresh clones in %TEMP%yq to rerun.
#385 (low) deep nested composite posts use innermost scope for post-if/with; #386 remote composite: repo node action pre runs but post skipped when main skipped; #387 (low) nested composite post order; #388 (low) remote composite GITHUB_ACTION_REPOSITORY/REF unset (GitHub ''). Comments on #162, #199, #233. Action pre/post lifecycle (YS) is covered; keep fx/ys-* branches (remote action refs).
YT: Perl (setup-perl, prove), Elixir (setup-beam), OCaml (apt), yt-lang2: no new bugs; comments on #161, #96. Not tested: Haskell (download > 2 GB), setup-beam on Windows, cpanm on Windows (no make). WSL keeps apt ocaml + ocaml-dune for fx/yt-ocaml.
#389 --isolate: uncommitted submodule (gitlink) change not applied; #390 --isolate: uncommitted .gitattributes change applied only to changed files. Checkout inputs and file modes (YV) are covered; keep fx/yv-sublib1, fx/yv-sublib2 (submodule targets). Dirty-tree repro: python findings/yv_pub.py all <fixture>.
#391 job continue-on-error null/'' runs as false (GitHub fails the job); #392 run-time job if: error fails the job (GitHub skips); #393 job if: !success() decided false at plan time. Needs graph and status functions (YX) are covered (Windows only; WSL legs not run: python findings/yx_tool.py wsl <fx>). Do not put --os-policy in difftest.json lci_args (refused twice).
#404 composite action.yml if: with unknown value runs (GitHub cannot load); #405 composite step if: whitespace around ${{ }} trimmed (GitHub: string, step runs); #406 literal -0 becomes 0. Comments on #104, #293. Expression functions and coercion (YW) are covered; case() not compared (5b2d0a9 refuses it, fixed later in aeef119b).
#408 (low) Windows: step program path not quoted in the command line. pwsh.cmd shim on PATH ignored: comment on #254. cmd non-ASCII file names: comment on #144. #391-#393 confirmed on Linux (comments). Step shells (YY) are covered; not tested: chcp/non-ASCII stdout, workflow-level defaults.run.shell.
#409 legacy ##[command] in a line over 64 KiB lost when cut at the 64 KiB flush; #410 (low) :: command after 64 KiB of leading whitespace lost. Comments on #134 (5 MiB output in expressions), #309 (FF FE stdout). Output volume and limits (YU) are covered; not tested: step summary over 1 MiB, annotation counts (#203). file_issues.py now rewrites 'Sathvikar01 #N' to Sathvikar01/lci#N.
#412 matrix reusable call: with: reading strategy.job-index/job-total decided at plan time, called job if: skips every leg. Comments on #34, #66. Reusable workflows (WA) are covered; keep fx/wa-lib (remote callee). Harness pairs jobs by name: compare #37-renamed jobs by hand.
#413 job if:/continue-on-error/runs-on/name/matrix and step name: see github.job and github.workspace (GitHub: null); #414 (low) job outputs: lose the last step's github.action/env/path. Comments on #34 (max-parallel 1 without matrix), #59 (github.event_path in env:). Contexts and env precedence (YZ) are covered.
#416 --rerun/--failed drop dispatch inputs; #417 --failed reruns all matrix legs; #418 --failed skips failed continue-on-error job; #419 --failed skips dependents of failed jobs; #420 (low) --job/--failed fails on another workflow's required input; #421 (low) --tag of a moved tag: before zeros, created true; #422 (enh) dispatch on a tag not replayable; #423 --rerun new run_id. Not filed: --failed reruns passed needs (ADR 0097). Event replay (WB) is covered; do not re-publish fx/wb-tag (hand commits); push new wb-* tags to repeat #421/#422.
#427 runner.workspace never emptied (--isolate/--hosted next run, or OS temp for fresh leg); #428 Linux --isolate: read-only dir breaks slot checkout; #429 (low, design) shared OS temp dir, no per-leg TMPDIR. Comment on #45 (any file in RUNNER_TOOL_CACHE persists). State leaks (WC) are covered; HOME is the real home (ADR 0087): never write there. Cross-run Linux checks need one WSL session (/tmp is tmpfs).
#430 empty ::add-path:: passes, adds empty PATH entry (GitHub fails); #431 (low) GITHUB_PATH duplicates by culture equality; #432 (low) blockedEnv EqualFold (NODE_OPTION + long s). Comment on #243 (GITHUB_PATH replaced by a dir). Workflow/file commands (WD) are covered; DIFF:: keys cannot hold : , or CR.
#433 skip markers ([skip ci] etc.) ignored; #434 push payload commits up to 2048 (GitHub last 20); #435 force push to unrelated history runs path-filtered workflows (GitHub none). Not filed: root-commit new branch paths = unknown (ADR 0077). Comment on #168 (amend, rewind). Push triggers (WE) are covered; a 'GitHub started no run' result needs a control push.
#436 (low) cache version cleans runner.temp path forms; #437 --isolate cache with github.workspace path never hits in later job; #438 (low) Windows rooted version file without drive read from workspace; #439 (low) Windows --isolate checkout path: case passes; #440 (low) setup-node node-version-file not joined to workspace; #441 (low) lower-case drive cwd gives lower-case workspace. Windows path forms (WG) are covered; not tested: 8.3 RUNNER_TEMP, setup-java/dotnet rooted version files.
#442 (low) setup-java no -ntp in MAVEN_ARGS; #443 setup-java v6 invalid boolean passes; #444 setup-java cache-primary-key empty; #445 (low) setup-java failed dep-file check drops outputs and env (WF)
#446 (low) --secret NAME stays in every step env (WH; masking, encoded job outputs (#32), reusable masks all checked)
#448 uses: .\path backslash prefix runs as local action (GitHub refuses); #449 (low) Linux: backslash inside ./ uses path read as slash (WI; @actions/core surface matches)
#450 (low) isolate persist-credentials non-false keeps header; #451 isolate shallow clone reads all local objects (alternates); #452 sparse-checkout-cone-mode non-false gives cone; #453 (low) non-cone after cone replaces sparse file; #454 (low) worktreeConfig left set (WK)
#455 (low) matrix defaults.run.shell with leading blank runs (GitHub fails); #456 (low) Linux GITHUB_STEP_SUMMARY as FIFO hangs past timeout (WJ; shell templates, exit codes, working-directory match)
#457 required dispatch input with default '' can be omitted (GitHub 422); inputs too large (65535) -> comment on #134 (WM; payload types, expressions, odd values match)
#458 artifact shims apply newest v4 minor rules to every v4.x.y tag; #459 (low) Windows upload root case-folded; #460 (low) Linux path line below a file ENOTDIR; #461 (low) download path ~name (WL; SHA ref = newest major is ADR 0042, not filed; !! -> comment #324)
#462 (low) GITHUB_STATE empty name (=x) fails the step (WN; NUL in PATH/STATE = #123 and bad UTF-8 in PATH = #122, both fixed on main; heredocs, CRLF, BOM match)
#463 job if: success('x')/failure('x') ignore job-name args (WO; 72 context-availability load cases match; with: key evaluating to '' -> comment #105)
#466 composite continue-on-error does not cover inner node post (false red) (WP; 46 step if: forms, job graphs, needs.*.result match; ${{ 'true' }} c-o-e -> comment #106)
#467 nested comparison operand skips GitHub compare rules; #468 (low) Unicode 16/17 case pairs match; #469 (low) filters break object identity in contains(); #470 (low) commit message cut at U+001E (WQ; 301 string/compare cases in wq-cmp2 mostly match)
#471 --pr right after a push tests the previous merge commit (WR; PR context values, changed-files shared mode, conflict refusal match; isolate no origin/<base> -> comment #120)
#472 on.workflow_run: ~ / workflows: [] pass; #473 repository_dispatch.types scalar refused; #474 workflow_run replay of --tag run: head_branch is branch not tag (WT; release/issues/create/delete/dispatch/schedule unsupported in lci; unsupported-job upstream = skipped is ADR 0112)
(WS: setup-dotnet v4/v5 version forms, global.json, dtolnay rust-toolchain, cargo all match; comments on #427 nuget.config in runner.workspace and #209 rustup default)
#475 isolate: committed CRLF under eol=lf copied as uncommitted change, LF; #476 reused slot keeps line endings after .gitattributes-only commit; #477 (low) Windows isolate long path fails in slot (WU; eol/text/binary/UTF-16, symlinks, modes, NFC/NFD match; Windows isolate autocrlf -> comment #69)
#478 STOPCOMMAND_TOKENS flag values (1, $true); #479 same-step set-env of unsecure flags; #480 empty stop token stops commands; #481 (low) stop token = command name unregisters it (WW; comments #360 key case, #244 unicode blank line=)
#482 setup-go go-prefixed versions pass; #483 (low) go.mod go/toolchain lines read loosely; #484 go-download-base-url ignored, cached go used (WX; setup-go@v7 outputs = ADR 0116 not done, not filed; comment #99)
#485 setup-node cache: error texts differ (lower case, no final ., generic text for .., pnpm output appended); low
#486-#489 setup-python != / comma / latest specs pass; pip-version/pip-install on majors without them; setup-uv .tool-versions python and uv-as-dependency version-file; comments #445 #320
VA step summaries/problem matchers: no new bugs; comments #243 (unreadable summary file), #356 (more bad matcher files, remove-matcher), #99 (summary/remove-matcher annotations)
#490-#491 skipped run step without id does not take a __run name; action names differing only in case get separate counters; comment #65 (event file inputs sorted)
VB .NET setup-dotnet: no new bugs; comment #209 (dotnet first-run adds RUNNER_TEMP tools dir to persistent HKCU PATH)
#492-#494 actions/cache restore writes through hard links; cache save drops hard links; failed step in composite loses exit code
#499 setup-deno deno-binary-name with a warm shared tool cache never installs the renamed binary (false red; ADR 0030/0073, see #45); comment #99 (custom shell not found: no annotation)
VE Ruby setup-ruby: no new bugs (Windows 11 Home unsupported by setup-ruby); comments #45 (gems stay in shared Ruby prefix), #209 (~/.gemrc written)
#500 Linux: lci sets PWD for python/pwsh/custom shells (GitHub does not); comment #73 (set -m job-control bg process outlives run)
#501-#505 cache restore: empty dir where entry has file fails; umask ignored (Linux); mtimes rounded to 1 s; Windows junction left out of save; trailing dot/space names fail cache save and upload-artifact. vf2 (restore error fails step) is ADR 0102: not filed
#506 called workflow declaring secret GITHUB_TOKEN runs (GitHub refuses); comments #235 #100 #36 (workflow_call outputs: object, one failing, all jobs skipped)
#507-#513 action.yml: quoted/odd required and mapping description fail; Default: in other case ignored; literal expression in runs.main; post reads metadata from main time; type fixed at plan time; pwd=/password= masking; YAML tags in action.yml accepted; comment #500 (node actions get PWD)
#515 GitHub masks credential patterns without a secret (URL user:pass@, ghp_/npm_ tokens, JWT, Bearer) and drops such job outputs; comment #512. Encoder diffs on 5b2d0a9 = #32 (fixed on main)
#516-#519 CR-only line ends keep typed scalar source text; if: -.inf refused; anchors in action.yml accepted; matrix numbers >15 digits not rounded in steps; comments #507 #508 #204
#520 remote JS actions get no artifact service (@actions/artifact upload fails, run ok); comments #161 (setup-gradle cache inputs unread) #209 (~/.m2/toolchains.xml)
#522-#523 expression rewrite order: comparison inside an index / .* receiver uses act rules; nested index evaluated by plain act first; comment #81 (fromJSON trailing comma)
#524-#525 concurrency group '' from expression runs green; workflow-level groups differing in case cancel each other; comment #129 (run-time non-boolean cancel-in-progress)
#526-#529 expr rewrites: operandKind typed by plain act; unevaluated format() disables index rewrites; job/steps falsy before structTruthy; (steps).st not truthy; comments #522 #523
#530-#533 githubWhole copy breaks github['event'] == github.event; job.* not flattened outside composite; stepsCancelled misses computed/filter reads; composite after job timeout skips inner steps
VQ file-command parsers (GITHUB_OUTPUT/ENV/PATH/STATE): no new bugs; comment #99 (file-command error annotations)
#534-#535 setup action overwrites lci's node tool-cache entry (later runs refuse it); parallel legs delete each other's cold tool-cache install. Comments #499, #45. VM Zig/Julia/Lua tool cache. WARNING: vm-nodefork2/vm-noderun/vm-race change the shared tool cache: run only via findings/vm_tool.py (private cache).
#536-#537 composite outputs.*.value sees own github.action_path; step if:/env: read the step's own action_repository/action_ref (GitHub: previous step). Comments #404, #64. VS composite actions deep.
VT default shells + runner env: no new bugs; comment #254 (bash -eo pipefail argv, both OS).
VU github-script + @actions/core/github/glob toolkit (posts, state, masks, context): no new bugs.
#538-#541 --isolate checkout: git@ submodule over SSH (GitHub rewrites to HTTPS); job timeout does not kill checkout git children (hook/ssh); stale index.lock/shallow.lock fail second checkout; clean:false unmerged index fails. Comments #69, #454, #147. VV checkout deep. vv-subssh hangs its WSL leg (kill ssh); reopen PR 37 before rerunning vv-misc.
VW terraform/opentofu/cmake/ninja/dart/beam setup actions (private LCI_TOOL_CACHE via findings/vw_tool.py): no new bugs; comments #499 (setup-opentofu cache:true renames tofu in the kept tool-cache entry), #161 (get-cmake cache service warnings). No VS on host: msvc-dev-cmd untested.
#543-#544 pull_request types: []/~ skipped (GitHub: default types); push paths diff against a differently named upstream (checkout -b feat origin/main). Comment #172. VX event filters (#542 is a Sathvikar01 PR).
#546-#554 YAML: matrix-anchored mapping alias keeps source text; anchor + comment keeps text; LS/PS/NEL shifts line count; blanks around id:/needs: refused; invalid later document refused; << keys outside env/matrix refused; non-UTF-8 action.yml fails; (main 19bae3c2 only) non-UTF-8 callee runs, action.yml -0x10/-0.0. Comments #167, #378. VY YAML parsing. Do not regenerate vy-fuzz1.
#555-#561 npm ci reuse/snapshots (ADR 0071/0100): dep install-script inputs not in key (shared + --isolate snapshot); --isolate restores only root node_modules; workspace npm ci shares root key; git-ignored package.json, .npmrc ${VAR} value, shell not in key. VZ. Harness passes --no-cache (reuse off): use findings/vz_tool.py. Keep branch fx/vz-hookdep (tarball dep).
#562-#566 duplicate-legs ignores setup-python pip-install/pip-version (venv off); task_cache keys ./x.sh at step cwd after cd; task_cache misses cmd %V:~0,3% / pwsh env: drive reads; fast venv .pth not run (distutils on 3.11); nested venv --system-site-packages sees host packages. Comments #487, #45. UA (drivers findings/ua_tool.py, ua_local.py; harness --no-cache turns reuse off). Note: Windows setup-python '3.14' got uv 3.14.0rc2 then fell back to 3.11.9 (untriaged).
#567-#569 (Windows) composite caller step env: case-variant name wins (GitHub keeps older); (Windows) quoted/blank-led GITHUB_PATH entry used for shell lookup; literal expression env key duplicating another key runs (GitHub refuses). UC env var names/PATH. Note: 5b2d0a9 steps get host TEMP (no per-leg TEMP).
#570 (main d3dfd14b only) ::add-mask:: on stderr applies after next stdout line: secret leaks (regression of #308 fix). Comments #59, #486 (still differ on main). UB main regression sweep: 72 fixtures for ~80 closed issues, all else fixed; drivers findings/ub_*.py.
#571-#572 failed git ls-remote silently runs saved old commit of a moved action ref (false green); concurrent runs share actions cache: action writing its own dir gets deleted/re-downloaded mid-step. Comment #150. UD remote action cache (drivers findings/ud_*.py). Host: global http.postBuffer=1000 MB makes parallel ls-remote OOM when memory is low. Windows setup-python 3.14 -> rc2 is host uv 0.8.13 (not lci).
#573-#576 whole strategy: ${{ fromJSON(...) }} refused at load; failed run-time fail-fast/max-parallel: legs reported skip:if-false; reusable call job with run-time matrix from needs fails (needs empty); empty matrix key "" runs. Comments #79 #164 #80 #373 #190 #78. UE run-time matrix/runs-on (Windows reruns with --os-policy host via findings/ue_tool.py).
#578 setup-go shim passes when GOPATH/bin cannot be created or `go env GOPATH` fails (UG, fixture ug-min-gopathbin); comments on #272, #209, #117.
#579 multi-line ::add-mask:: value collapses line breaks in the stored step summary (UI, fixture ui-min-maskml); comment on #122.
#580-#583 setup-node: empty version file, non-object package.json fields, devEngines null/number, cache failure drops PATH/outputs (UF, fixtures uf-min-*); comments on #161, #368, #51, #55. UJ (github-script context): no new bugs.
#584 shared-workspace checkout submodules: true passes with an orphan gitlink or a malformed .gitmodules (UK, fixtures uk-gl-*, published with findings/yv_pub.py).
#585-#587 action.yml empty/null values (false green), composite shell ""/branding "" (false red), runs.main trailing separator (UL, fixtures ul-min-*); comments on #507, #104.
#588-#589 artifact shims use newest-v4 inputs/outputs for older v4 tags (UM, fixtures um-min-dlv4, um-min-upout); comment on #99.
#590-#591 composite shell with leading blank runs; job defaults.run.shell at plan time has no github.job (UN, fixtures un-min-compshell, un-defs4); comments on #586, #162. UN finding 1 (composite run step without shell: runs earlier inner steps) not filed: ADR 0043 run-time classification.
#592-#594 expressions: number literals refused at load (main), github['Event_Name'] null (main regression of #530), server-rule hex/-0.0 wrap to Int32 (UP, fixtures up-min-*); comment on #530.
#595 main regression: npm-ci reuse never applies after setup-node (7344c279, ADR 0138) (UO main 4e2d132b sweep, findings/uo.md); status comments on #546-#576 (fixed on main: #572, #548; partly: #547, #569, #576).
UR (non-shimmed setup-dotnet / setup-rust-toolchain): no new bugs; comment on #209 (rustup override set on the user clone). setup-ruby not run (Windows Home unsupported; WSL writes ~/.gemrc).
#596-#603 shims use newest-tag inputs/outputs for older pinned tags (actionMajor only): checkout, setup-python, setup-go v3, setup-java, setup-uv, setup-bun v1, psf/black, setup-node (UQ, fixtures uq-min-*); comments on #50, #142, #121.
UH (real-world OSS workflows: 4 projects, fixtures uh-*, upstream LICENSE kept): no new bugs; comments on #200, #494, #429.
#604-#607 YAML: UTF-16 workflow keeps source text / if: 'false' runs, 1_0 underscores pass, hex floats, UTF-32 refused (US, fixtures us-min-*; us-min-utf16/utf32 without b are broken); comments on #167, #293, #106. Block-scalar if: literal = ADR 0088 limit, not filed.
UT (reuse layers on main 4e2d132b, findings/ut.md, driver ut_tool.py): no new bugs; comment on #595 (duplicate-legs also lost after setup-node).
#608-#609 Windows Git Bash without launcher: long HOME loses HOME\bin, empty HOMEPATH/USERPROFILE treated as unset (UU, fixtures uu-min-longhome2, uu-min-homepath).
#610 toolchains: local finds the node action runtime on the step PATH (GITHUB_PATH fake node, step env PATH) (UX, fixture ux-min-nodepath); comments on #500, #130, #64, #161. Note: ADR text "#N" refers to Sathvikar01/lci numbers.
#611 (UZ: .lci.yml vars names keep case; case-duplicate names pick a random value). UZ #175 comment skipped: fixed after 5b2d0a9 (c0b301c3).
#612-#614 (TA: uses: revision refs ~1/^/HEAD; action.yml dir beside action.yaml; NTFS chars in ref on Windows). TA #378/#206 comments skipped (closed after 5b2d0a9; #206 fixed on main). Branches fx/ta-* left as action library.
#615 (UY, main only from source: #137 job-output limit counts UTF-16 of values; GitHub 2 x UTF-8 of names+values). UY: comment on #99 (INPUT_ > 32766 warning on Windows); no other new bugs in size/count limits.
#616-#618 (UV: setup-bun multi-line bun-version; black output workflow commands not run; black no PYTHONIOENCODING on Windows). UV: comment on #354; #55/#320 skipped (ADR 0082). Unconfirmed: black summary.
#620 (TB: ::stop-commands:: token not unescaped / not masked). TB: problem matchers not tested (5b2d0a9 has no engine, #96; #356). fx/tb-pre must stay (self-ref action).
#621-#624 (TC: Windows --isolate slot keeps trailing dot/space names; hashFiles over dot/space/nul names; slot keeps read-only + case rename; Linux RUNNER_TEMP 0700). fx/tc-* with Windows-invalid names were published with xu_pub.py (cacheinfo).
#625-#627 (TD: payload commit message trailing whitespace not trimmed; event file \u003c escapes + LF on Windows; message not cut at 65535 bytes). fixtures/td-pay1 uses toJSON(github.event) (rule break; do not rerun it on GitHub).
#628 (TE: step continue-on-error from its own steps.<id>.outputs not seen). TE: status functions/outcome/conclusion/needs.result otherwise match.
#629-#630 (TF: environment name expression error runs green; environment.url expression error passes). TF: comment on #99 (invalid url warning). Env-level vars/secrets not applied is documented (Sathvikar01/lci#72).
#631 (TG: Windows drive-relative working-directory C:/D:a joined to workspace). TG: shell/working-directory matrix otherwise covered (XN, YY, YF, VT, WJ, ZK/XV) or matching. Git Bash converts LCI_STATE_DIR=/tmp/... for wsl: set MSYS2_ENV_CONV_EXCL.
UW (real-world round 2 JS/TS + Go: 4 upstream projects + plants): no new bugs; #272 comment skipped (fixed after 5b2d0a9). Branches fx/ta-a"b, fx/ta-a<b>, fx/ta-a|b (all at 412de8d6d4567dc7bf66a27127376bf28d66be50, #614 repro) DELETED 2026-12-09: a ref with NTFS-invalid chars breaks GitHub Windows checkouts that fetch all refs. Never push such branch names again; recreate only for a short #614 repro and delete at once.
#632 (TH: file command file held by another process at step end is applied in lci; GitHub fails). TH: heredoc/delimiter edges match; findings/th.md has a coverage map of file-command tests by wave.
TJ (local JS actions + real @actions/core): no new bugs. Note: harness started from Git Bash upper-cases Windows env names (Path->PATH) and sets HOME; not lci.
#633 (TL: --isolate sparse-checkout lines starting with - go after --). TL: invalid filter: nope:1 still passes on main by source reading (#147, closed after build) -> check in fix verification of #147. WSL has no git-lfs.
#634 (TK: job/step id starting with __ runs; GitHub refuses). TK: comment on #204 (expression job names: empty -> id, leading blanks trimmed).
#635 (TI: whitespace-only dispatch input is a value in lci). TI: tag filters/contexts match; a dispatch-only workflow on a non-default branch gets 404 -> add a push trigger and gate jobs on workflow_dispatch.
TM (fix verification #404-#480 on main 4b225af1): 66 fixed, #468 partly (Windows Unicode case = ADR 0024), #471 not checked (needs PR pushes), 0 regressions. Comments posted on #271 (moved --tag commits []) and #37 (skipped called job leg name).
#636-#637 (TN, main-only regressions on 4b225af1: Windows case-variant uses: copy fails (from #192 fix eca4d1a2); setup-go v7 1.22rc1 no match (from #141 fix 54443827)). TN: 67/72 fixed; comments on #536, #549 (partly), #595 (more evidence); #557 unverifiable while #595 open.
#639-#640 (TO, main-only regressions on 4b225af1: a call refused at plan time stops the whole run (from #317/#318 fixes); post of pre: node action in 2+ deep remote composite gets outer with: (from #385/#386 fixes)). TO: 97/107 fixed; comments on #317 #318 #385 #386 #320 #329 #343 #358 #341 #147 #121 #50.
#641 (TR, fix verification #233-#299 on main 4b225af1: 63 fixed, partly #237/#239/#243/#244 (comments posted); regression #641 post order in nested remote composite, from e4b2475f (#199 fix), ys-life2 job rnest).
TQ (fix verification #166-#232 on main 4b225af1: 60 fixed, partly #196 (comment posted), 0 regressions; not checked #188/#218/#222 (rules); note: setup-uv@v6 post step fails on GitHub without uv cache, lci runs no post (same on 5b2d0a9), not filed).
TS (fix verification #578-#618 on main be10d2c9: 39 fixed, partly #612 (effect tracked in #639, comment posted there), #614 not runnable (branches deleted); 0 new regressions; notes not filed: ${{ -Infinity }} refused by lci, head_commit.author gets an empty username).
#642 (TP, fix verification #32-#165 on main 4b225af1: 115 fixed, 3 fixed as reported gap (#50/#77/#141), partly #36/#55/#59/#70/#71/#89/#104/#121/#129 (comments posted); regression #642 toolkit cache version differs per-job RUNNER_TEMP, from 045e0a76 (#161 fix), zi-min-toolkit-cache; #143 not checked (writes %ProgramFiles%\Git); notes not filed: snapshot: on ubuntu-latest, toJSON(inputs) key order). CAMPAIGN STOPPED 2026-12-09 by the user.
#859-#872 (PB, background steps, Linux only, main e0abca6: panic without id, forms GitHub refuses/accepts, steps.<id> of control steps and skipped steps, wait after cancel, env merge order, background composite, errors before start, timeout with always(), post order, slot order, cancel grace, step names). Background steps are covered except cancel by user/concurrency/fail-fast, leg/task cache, --isolate. Branch fx/pb-min-merge is a broken draft: the cloud proxy refuses branch deletes, delete it from another host.
#873-#885 (PC, actions.lock, `$/` refs, action load failures); comments #150. pc13 (shim follows newest tag, not the locked commit) not filed: ADR 0159. pc_c726.md (what GitHub does at ADR 0194 limits) not posted. Keep fx/pc-lib1..4 (action libraries).
#886 (PG = orchestrator, old-vs-new sweep: called matrix leg names lose their values, main only).
#887-#893 (PE, cache-mode in calls, annotated tag with --isolate, side effects of the ADR 0189 push refusal, submodule credentials); comments #741, #812. Obsolete branches to delete from another host: fx/pe-min-gitcount, fx/pe-min-bgkill, fx/pe-min-sshpush, fx/pb-min-merge.
Duplicate search: GitHub's issue search needs is:issue in the query.
#894-#907 (PD, rust/.NET/java shims, ADR 0191/0171); comment #55 (java-package jre). pd15 (java-version list installs only the last JDK) not filed: reported gap, ADR 0041. Not tested: ADR 0192, Gradle, Maven files by tag (hosts refused in the cloud). Draft branches to delete: fx/pd-min-javalist, fx/pd-min-dnchannel2.
PJ (reuse and task cache, Linux only): #908 (main only; run --failed keeps passed legs by name, so a failed leg with the same name is success:cached), #909-#911 (task_cache key gaps: indirect script names, files of setup-*/checkout, job.workflow_sha), #912 (reuse npm-ci and workspace bin mode). Comments: #184, #659 (sweep).
PI (server vs runner expression rules, Linux only): #913-#924, comments on #36, #81, #594. `python3 findings/refs.py <issues.json>` prints the title of each #N in a body: run it before filing (ADR numbers are Sathvikar01/lci numbers).
PH (problem matchers and annotations, Linux only): #926-#934, comments on #99, #358. `findings/ph_ann.py` compares annotations. PG sweep: #925 (server fromJSON block comments).
PK (C, C++, bash, PHP, TypeScript monorepo, uv, go.work, Rust workspace, Lua/Tcl/SQL, wasm codebases, Linux only): #935-#938. Left out by decision of the owner: docs-site and marketplace-action fixtures (hugo, mdbook, markdownlint, mise, rust-cache, junit-report). Obsolete branches to delete from another host: fx/pk-distro-langs, fx/pk-matchers, fx/pk-min-exporttoken.
PL (process life of steps, Linux only): #939-#946, comment on #500. PM (cache and artifacts, Linux only): #947-#956. pm-min-loop and pm-min-shimstop hang lci: run them with a hard time limit and SIGKILL.
PN (whole-workflow combination fuzz, Linux only): #957-#962, comment on #862. Tools: findings/pn_gen.py, pn_run.py, pn_cmp.py. PG sweep: also #963-#965.
PO (Ruby, Perl, OCaml, Maven, Gradle codebases, Linux only): #966-#967 (slot reuse with --isolate). Obsolete branches to delete from another host: fx/po-rb-gem, fx/po-pl-dist, fx/po-mvn-multi, fx/po-lang-match, fx/po-min-slotgitlink.
PQ (background steps under cancel, isolate and reuse, Linux only): #968-#975, comments on #868, #872. Obsolete branches: fx/pq-sem1, fx/pq-real, fx/pq-min-queued; keep fx/pq-lib (action library).
PP (test runners, linters and reporters that detect CI, Linux only): #976-#979 (all from --isolate or --parallel). `findings/pp_pub.py` publishes a fixture with a real history; pp-min-originmain, -originstale, -unshallow and -alternates need it (not `linux_host.py all`). Keep the fx/pp-min-*-base branches.
PR (text of the step log, Linux only): #980-#984 (#980 and #981 are secret leaks). `findings/pr_cmp.py <fixture>` compares step logs line by line. Do not rerun pr-log1 (a 1 MiB line of letters keeps the GitHub job busy for more than 20 minutes). Obsolete branch to delete from another host: fx/pr-min-longmask.
PS (GitHub Actions features of 2025 and 2026, Linux only): #985-#989, comments on #157, #724, #58.
PT (jobs in a container, Linux only): #990-#1005, comment on #741. PU (services, docker actions, Linux only): #1006-#1027, comment on #99; keep fx/pu-lib (action library), obsolete branch fx/pu-x1. Expressions for container and services: #993; path mapping: #997; options: #1004.
PV (what stays in an --isolate slot over runs and commits, Linux only): #1028-#1038, comment on #967. Needs more than one run: `findings/pv_run.py local <fixture>` and `findings/pv_seq.py`. Fuzzers that change files must run as a normal user and check the real path of each target (one had written through a link into /etc of the test host).
PW (Elixir, Erlang, Nim, R, Babashka, Prolog, Haxe, Zig, Deno/solc, Racket/Pascal codebases, Linux only): #1039-#1042, comments on #1028, #990.
PX (which workflow and action files load, mutation fuzz with @actions/workflow-parser as a filter, Linux only): #1043-#1051, comments on #108, #551, #592. Fuzzer: findings/px_fuzz/.
PF (each place where a registered secret can surface, Linux only): #1052-#1057, comment on #203. pf-min-tempread and pf-min-slotleft need --isolate (and --secret-file s.env). Open: pf-min-callerr needs a real repository secret on GitHub.
PZ (containers with isolate, reuse, cancel, worktrees, Linux only): #1058-#1067, comment on #1006. Most need lci as a normal user in the docker group and more than one run: use the repro in the issue. Obsolete branches: fx/pz-min-tag, fx/pz-min-cacheown, fx/pz-mix2.
NA (expression values against @actions/expressions and GitHub, 1.8 million expressions, generator in findings/na_fuzz, Linux only): #1068-#1070, #1082, comments on #917, #81; a matrix or call input with .inf/.nan hangs GitHub for 45 minutes.
NC (workflows that write git state, hooks, signing, Linux only): #1071-#1079, comments on #209, #1038. #1071-#1074 change the repository of the user: repeat them only in a throwaway clone with a private HOME. Obsolete branches: fx/nc-release-base, fx/nc-backport-base, fx/nc-patch-base, fx/nc-regen-base.
NB (Dart, Crystal, Verilog, Julia, Lisp, JVM languages, Fortran, .NET, Linux only): #1080, #1081 (shared Gradle daemon). Use a private GRADLE_USER_HOME. Not tried: Swift, Haskell, Ada, VHDL.
NE (lci watch, hook, init, edit histories, Linux only): #1083-#1091, comments on #966, #187, #220. findings/ne_seq.py is a random edit-sequence driver (cached against --no-cache), ne_initfuzz.py a fuzzer for `init --triggers`. Obsolete branch: fx/ne-min-hookref.
NF (web apps, browser tests, TLS, websockets, host ports and host env, Linux only): #1092-#1098. nf-min-npmpath started with `npm run ci` installs is-ci into the Node of the machine: remove it afterwards.
ND (Terraform, Ansible, CloudFormation, dbt, notebooks, ML smoke test, protobuf/OpenAPI/i18n generators, Linux only): #1099-#1103, comments on #966, #909. Not reachable from the container: registry.terraform.io, get.helm.sh, astral.sh.
NG (full disk, limits, large runs, repositories that reach outside, Linux only): #1104-#1114, comment on #949. Keep the memory limits and SIGKILL timeouts of the repros. No broken cache entry was reused after a full disk.
NJ (upgrades between builds, two lci at once, worktrees, moved repositories, Linux only): #1115-#1121. The fixtures match alone; the state or the timing comes from the repro script in the issue.
NH (native extensions, packaging, reproducible builds, Linux only): #1122-#1128, comment on #966. Use private GOCACHE, UV_CACHE_DIR and RUSTUP_HOME; nh-min-gotestcache, -cgolib, -gyp, -uvstale need two commits.
NI (copied starter workflows, deep nesting, random composites and calls, Linux only): #1129-#1133, comment on #908. Starters match. ni-min-cacheout needs `lci run` two times with the cache. Tools: findings/ni_nest_gen.py, ni_call_gen.py.
NL (version managers, shell settings, dev containers and small machines, Linux only): #1134-#1143, comments on #1079, #1098. The fixtures match alone; the host setting comes from the repro in the issue. Not tried: setup-dotnet, setup-ruby, sdkman, corepack, fnm, NixOS.
NN (release and changelog tools, document builds, Linux only): #1144-#1149, comment on #976. `findings/nn_pub.py` publishes with a real history. Keep fx/nn-event-base, fx/nn-changesets-base, fx/nn-pyver-base, fx/nn-min-prbase-base. nn-min-publish only with a private HOME. Not reachable: LaTeX packages.
NM (what lci says about a run: schema, warnings, gaps, hints, config, Linux only): #1150-#1154. Validate `--json` against `.result` of `lci schema <command>`. Not tested: cache clean, tools remove, uninstall.
NK (retest of the 193 issues closed 2026-12-15 to 2026-12-22 on main e0abca6, Linux only): 151 fixed, 7 partly, 11 with a neighbour that differs; table in findings/nk.md. #1155-#1163, comments on #443, #594, #653, #680, #689, #699, #743, #747, #788, #835, #839, #1048, #1112. nk-xsh and nk-xfile hold one case per workflow file: run one file at a time.
NP (logins and cloud tools of the user, setup shims with real projects, Linux only): #1164-#1166, comments on #1144, #1098, #50. Run np-min-homelogin, np-min-cloudlogin and np-logins only with a private HOME: they overwrite login files. Not reachable: PyPy, deno, sdkman, Corretto, Azul.
NQ (retest of the 601 issues closed 2026-11-21 to 2026-12-14 on main e0abca6, Linux only): 463 fixed, 7 partly, 61 fixed with a case of a later comment that still differs (list in findings/nq.md), no regression. Comments on #1133 (nq1, not filed on its own), #162, #104, #71, #37, #59, #89, #536.
NO (458 real packages with their own workflows from crates.io, PyPI, npm, Go proxy, RubyGems, Linux only): #1167-#1171, comment on #933. 27 projects run, 17 match in full; static pass over 865 workflow files. `ubuntu-latest` on GitHub is Ubuntu 26.04 now. Tools in findings/no_tools.
NR (jobs that change the machine, image variables and tools, large repositories, clone states, Linux only): #1172-#1179, comment on #210. Clone states come from findings/nr_state.py, submodules from findings/nr_mklib.sh. Never run nr-image or nr-min-machine with lci on a real host.
NT (runner labels and the Ubuntu image behind them, setup actions per image and in job containers, Linux only): #1180-#1187, comment on #1167. A label that no runner serves waits 24 hours on GitHub: use the fail-fast trick of nt-min-retired.
NS (22 more languages and tool sets: Haskell, F#, VB, Raku, Vala, Coq, VHDL, Verilator, SML, Jsonnet, CUE, Rego, XSLT, GraphQL, bats, Gherkin, Ada, COBOL, Forth, NASM, Objective-C, D, V, gawk; Linux only): #1188. Not tried: Scala 3, Swift, Agda, Lean, Octave, Smalltalk, Solidity, Clojure. Several ns fixtures call `sudo apt-get install`: with lci on a machine with passwordless sudo they change the machine; read the workflow first, use a container.
NW (what a job leaves in the home folder and a later job or run finds, tool by tool, Linux only): #1189-#1193, comments on #1188 and #1122. Java takes its home from the user database: set `-Duser.home` and GRADLE_USER_HOME, a private HOME is not enough. Never `npm -g` with setup-node on the host Node. Not tried: sbt, conda, pre-commit, nox, Terraform, Helm, ccache.
NU (second whole-workflow fuzz, 61 files, 5959 values, Linux only): #1194-#1199 (keys in findings/filed.json). Tools: findings/nu_*.
NV (random developer sessions against a clean clone: 614 counted sequences, 5799 lci commands; 80 git config keys, Linux only): #1200-#1204. The state comes from repro.sh in each fixture; the harness alone says MATCH. Driver: findings/nv_fuzz.py.
MA (process of a step, limits, big and slow steps, Linux only): #1205-#1215. Do not publish ma-probe or ma-runout again (they hang on GitHub). ma-min-sudosrv, ma-min-tmux, ma-min-sshagent only in a container. A 3 MB log line hangs the GitHub runner.
NX (a called reusable workflow as one unit, Linux only): #1216-#1225, comments on #205, #94, #34. Keep fx/nx-sharedlib and fx/nx-lib. Generator: findings/nx_gen.py.
NY (Scala 3, Clojure, Kotlin, Maven multi-module, Ant/Ivy, Agda, Dhall, Solidity, OpenTofu, CMake, Meson, SCons, Bazel, nox, pre-commit, conda A only, Linux only): #1226-#1227, comments on #1081, #1122, #1188, #1191. sbt, Mill, Leiningen, Lean, Swift, Octave, Buck2 not tested. Obsolete branches: fx/ny-min-gitclean-a, -b, fx/ny-min-gittree-a, -b.
MC (tools that test what changed, stale tool caches, coverage gates, databases with migrations, Linux only): #1228-#1234, comments on #1060, #1074, #1097, #1147. State comes from repro.sh in the mc-min-* fixtures. Not run: lerna, pnpm filters, vitest --changed, flyway, liquibase, prisma, eslint/mypy/ruff/tsc caches.
MB (timelines: groups, fail-fast, time limits, cancel, Linux only): #1235-#1241. mb.md has a table of measured GitHub facts on order. Generator findings/mb_gen.py (its seeds no longer give mb-g1 to mb-g3; the published files are in fixtures/). mb3 needs two runs without --no-cache.
MD (regressions by reading the diff 5b2d0a9..e0abca6, Linux only): #1242-#1246. md.md lists commit, assumption, test, result. findings/md_silent.py times a command while the network never answers.
MF (does lci point at the right error: 59 planted failures of about 40 tools, Linux only): #1247-#1252, comment on #1044. Score table in mf.md. Job, leg, step and exit code were right in all.
MG (claims in the ADRs that no GitHub run had tested, Linux only): #1253-#1264 (mg12 #1253, mg1 #1254, mg2 #1255, mg3 #1256, mg4 #1257, mg5 #1258, mg6 #1259, mg7 #1260, mg8 #1261, mg9 #1262, mg10 #1263, mg11 #1264), comments #662, #914, #915, #944. About 40 claims with verdict and run in mg.md; ADR 0110, 0133, 0173 not tested.
ME (release histories of 25 real small packages replayed with planted edits, 336 steps, Linux only): #1265-#1270 (me1 #1265, me2 #1266, me3 #1267, me5 #1268, me6 #1269, me4 #1270; me4 and me5 main only), comments #1230, #1192, #1128. Driver me_walk.py, table in me.md.
MI (linter, test and build caches, monorepo selection, migrations: about 60 tool cases, Linux only): #1271-#1274 (mi1 #1271, mi2 #1272, mi3 #1273, mi4 #1274), comments #966, #1079, #1142, #1144, #1147. prisma, knex, flyway, liquibase, alembic, lerna, pnpm, jest and vitest selection done.
MH (pairs of 74 workflow features in covering arrays, 38828 of 38828 pairs, and triples of ten features, Linux only): #1275-#1284 (mh1 #1275, mh2 #1282, mh3 #1283, mh4 #1284), comments #71, #741, #998, #1056. mh1 = mj1. Generators mh_gen*.py, comparison mh_cmp.py.
MJ (unusual branch, file, workflow and artifact names and content, Linux only): #1275-#1281 (mj1 #1275, mj2 #1276, mj3 #1277, mj4 #1278, mj5 #1279, mj6 #1280, mj7 #1281), comments #270, #744, #909, #955. Generators in findings/mj_gen/ (names that Windows cannot hold).
MM (several workflow files of one repository as one system, push events, Linux only): #1286-#1290 (mm1 #1286, mm2 #1287, mm3 #1288, mm4 #1289, mm5 #1290), comments #1099, #1199, #1225. About 110 invalid files with triggers that a push does not start in mm.md.
MK (flaky, seeded and machine-dependent tests, retries, reruns, Linux only): #1291-#1301 (mk1 #1291, mk10 #1292, mk3 #1293, mk4 #1294, mk6 #1295, mk5 #1296, mk7 #1297, mk2 #1298, mk11 #1299, mk8 #1300, mk9 #1301), comments #1098, #1230. Main only: mk10. Fixture table in mk.md.
ML (job containers, services and docker actions down to the docker command line, Linux only): #1302-#1306 (ml1 #1302, ml2 #1303, ml3 #1304, ml4 #1305, ml5 #1306), comments #64, #997, #1004, #1008, #1018, #1026, #1233, #1275, #1281. Obsolete branches: fx/ml-svc2, fx/ml-mix3, fx/ml-min-ctrhome (same as #1000), fx/ml-min-ctrtimeout (no difference).
MP (repositories that develop their own actions: JavaScript, composite, docker, metadata, usual self-tests, Linux only): #1307-#1311 (mp1 #1307, mp2 #1308, mp3 #1309, mp4 #1310, mp5 #1311), comment #1048. Keep fx/mp-comp and fx/mp-min-genbad; obsolete: fx/mp-post, fx/mp-meta, fx/mp-meta2, fx/mp-misc. mp-min-toolcache with --hosted writes to /opt/hostedtoolcache.
MN (99 meaning-preserving changes of 10 workflows, lci against itself and against GitHub, random expressions and conditions, Linux only): #1312-#1313 (mn1 #1312, mn2 #1313) (both low). mn.md lists the relations that hold on GitHub and the traps. Obsolete branches: fx/mn-min-ctlname, fx/mn-min-ctlnames, fx/mn-rel4, fx/mn-rel5.
MO (pairs of input values and versions of the shimmed actions: checkout, cache, artifacts, setup-node/python/go/java/uv/dotnet/bun, 33,922 pairs in 2,485 calls, Linux only): #1314-#1327 (mo1 #1314, mo2 #1315, mo3 #1316, mo4 #1317, mo5 #1318, mo6 #1319, mo7 #1320, mo8 #1321, mo9 #1322, mo10 #1323, mo11 #1324, mo12 #1325, mo13 #1326, mo14 #1327), comments #41, #99, #363. Main only: mo11. Obsolete branches: fx/mo-co1, fx/mo-min-oldtags.
MQ (partial runs, reruns, plan and list against the full run: 95 fixtures, 1,571 partial runs, Linux only): #1328-#1336 (mq1 #1328, mq2 #1329, mq3 #1330, mq4 #1331, mq5 #1332, mq6 #1333, mq7 #1334, mq8 #1335, mq9 #1336), comments #1152, #1200. Keep fx/mq-min-plannum at two pushes (run numbers 1 and 2).
MS (catalogue of 404 classic CI mistakes, 391 of them run on GitHub and in lci in three modes, Linux only; findings/ms_catalogue.json is a ready corpus): #1337-#1344 (ms1 #1337, ms2 #1338, ms3 #1339, ms4 #1340, ms5 #1341, ms6 #1342, ms7 #1343, ms8 #1344), comment #976. GitHub is red for 275; lci stays green for 55 in default mode, 29 with --isolate, 27 with --hosted, mostly because of things on the developer's machine.
MV (one property: `lci status --local` ready <=> green on GitHub: 210 random sequences, 2,176 operations, Linux only): #1345-#1352 (mv1 #1345, mv2 #1346, mv3 #1347, mv4 #1348, mv5 #1349, mv6 #1350, mv7 #1351, mv8 #1352), comments #1074, #1150, #1228.
MU (artifact pipelines in the shared run workspace of ADR 0195, slots against LCI_SLOTS=0 and GitHub: 90 generated pipelines, 298 compared sequence runs, Linux only): #1353-#1356 (mu1 #1353, mu2 #1354, mu3 #1355, mu4 #1356), comments #966, #1028, #1034, #1060, #1265.
MR (24 projects made by framework generators, with planted bugs, Linux only): #1357-#1359 (mr1 #1357, mr2 #1358, mr3 #1359). In 23 of 24 lci --isolate failed the same jobs and steps as GitHub. Remove CLAUDE*, AI_AGENT and other agent variables from the env before you compare.
MY (1,425 claims of README, the docs, the help and the schema, more than 8,000 JSON outputs validated, Linux only; findings/my_claims.json): #1360-#1374 (my1 #1360, my2 #1361, my3 #1362, my4 #1363, my5 #1364, my6 #1365, my7 #1366, my8 #1367, my9 #1368, my10 #1369, my11 #1370, my12 #1371, my13 #1372, my14 #1373, my15 #1374), comments #1143, #1264.
MT (each key of .lci.yml over 66 commit states with their own GitHub runs, about 1,450 history runs, Linux only): #1375-#1376 (mt1 #1375, mt2 #1376), comments #1110, #1150. The history states are the branches fx/mt-h-*.
MW (same red, same reason: failed step, exit code, annotations, error text and repair loop of 780 jobs that are red on both sides, Linux only): #1377-#1383 (mw1 #1377, mw2 #1378, mw3 #1379, mw4 #1380, mw5 #1381, mw6 #1382, mw7 #1383), comments #961, #1048, #1359.
LA (audit of the 517 open campaign issues #859-#1376 against the source of e0abca6): no new issues, comments #1288, #1287, #1160, #1161. findings/la.md has 82 root causes, a ranking, the damage list and the contradictions; findings/la_rootcauses.json is the same for programs. Clone fixtures with --single-branch (the repository has over 4,000 branches).
MZ (the program that starts lci must not matter: npm, node --test, nox, tox, just, hooks, venvs, cron, no terminal, signals, Linux only): #1384-#1386 (mz1 #1384, mz2 #1385, mz3 #1386), comments #1073, #1092, #1098, #1137, #1141, #1252, #1357, #1358.
MX (parallel and sequential legs must agree: 21 random workflows, about 1,650 legs compared with GitHub, two runs at once, 12 package managers, Linux only): #1387-#1387 (mx1 #1387), comment #949.
LB (crash consistency: 844 kills in 353 random sequences, simulated power cuts on ext4, full disk, 1,092 damaged state files, Linux only): #1388-#1393 (lb1 #1388, lb2 #1389, lb3 #1390, lb4 #1391, lb5 #1392, lb6 #1393), comments #1063, #1086. Tools: findings/lb_crash.py, lb_damage.py.
LD (lci run by a normal user, uid 61999, in place of root: 57 fixtures with 400 runs, 181 small fixtures; sudo accidents, umask, noexec, Linux only): #1394-#1402 (ld1 #1394, ld2 #1395, ld3 #1396, ld4 #1397, ld5 #1398, ld6 #1399, ld7 #1400, ld8 #1401, ld9 #1402), comments #1031, #1299, #1355. findings/ld.md lists the issues that depend on root.
LE (lci with a bad or missing network: faults by a small local proxy at each place where lci uses the network, Linux only): #1403-#1412 (le1 #1403, le2 #1404, le3 #1405, le4 #1406, le5 #1407, le6 #1408, le7 #1409, le8 #1410, le9 #1411, le10 #1412). findings/le_badnet.py runs any command with one spoiled host.
LG (age, size and clock: 3,000 runs, 500 branches, 60,000 files, clock steps, 13 time zones, pruning rules, Linux only): #1413-#1420 (lg1 #1413, lg2 #1414, lg3 #1415, lg4 #1416, lg5 #1417, lg6 #1418, lg7 #1419, lg8 #1420), comment #1131.
LC (the stored corpus against main e0abca6 with --isolate: 1,658 of 3,948 fixtures compared, 9,970 GitHub Linux jobs, no unexplained difference left, Linux only): #1421-#1423 (lc1 #1421, lc2 #1422, lc3 #1423), comments #961, #1042, #1043, #1169. findings/lc_index.json, lc_sweep.py and lc_classes.json are the index, the driver and the class of each fixture.
LI (commands that only look, hostile names, settings files of the repository, Linux only): #1424-#1429 (li1 #1424, li2 #1425, li3 #1426, li4 #1427, li5 #1428, li6 #1429), comments #1107, #1110. 500 random repositories with hostile names and 11,000 commands: no write outside the state folder, no invalid JSON.
LL (what the jobs of one repository leave for another one: leg cache, .NET, Rust, Go, Java, docker layers, Linux only): #1430-#1433 (ll1 #1430, ll2 #1431, ll3 #1432, ll4 #1433), comments #1022, #1189. findings/ll.md has the table of shared places.
LJ (desktop session and GUI tests: Electron, browsers, Tk, Swing, JavaFX, Go and Rust GUI crates, Linux only): #1434-#1435 (lj1 #1434, lj2 #1435), comments #1097, #1098, #1193, #1338. From a plain shell 56 of 56 steps agree, from a desktop session 27 differ.
LH (.NET and JVM code bases in depth, Linux only): #1436-#1438 (lh1 #1436, lh2 #1437, lh3 #1438), comments #1098, #1189, #1211, #1230, #1252, #1266.
LF (executable suite of the open issues #859 to #1387: findings/repro.py, findings/repro/, findings/repro.md, Linux only): no new issue, comment #1050. Every case that ran still happens on main e0abca6.
LK (the stored corpus in the default mode, twice in one clone, and with --hosted: 1,693 and 1,501 fixtures, Linux only): #1439-#1443 (lk1 #1439, lk2 #1440, lk3 #1441, lk4 #1442, lk5 #1443), comments #1230, #977. findings/lk.md ranks the false greens that only the default mode has; lk_sweep.py goes on where it stopped.
LM (random walks over commits with the cache on, 94 walks, 2,371 steps, compared with a clean run, Linux only): #1445-#1448 (lm1 #1445, lm2 #1446, lm3 #1447, lm4 #1448), comment #1148. findings/lm_walk.py is the driver, lm_twice.py runs fixtures twice.
LO (what one run changes on the machine, 64 fixtures in throwaway containers, full file list before and after, Linux only): #1449-#1452 (lo1 #1449, lo2 #1450, lo3 #1451, lo4 #1452), comments #1173, #1207. Driver in findings/lo_dev/ (umask 022 is needed for the sudo cases).
LN (mutation testing of workflows, 12 bases, 660 mutants on GitHub, Linux only): #1453-#1453 (ln1 #1453), comments #1047, #1252. No new parity bug class; findings/ln_mut.py makes and compares the mutants.
LQ (the user works while lci runs: 33 actions x moments x modes, Linux only): #1454-#1459 (lq5 #1454, lq2 #1455, lq3 #1456, lq4 #1457, lq6 #1458, lq7 #1459), comments #220 (closed), #1083, #1116, #1174, #1439. Driver findings/lq_drv.py; gates (files that a step waits for) make the order certain.
LS (security scanners, signing and release gates, Linux only): #1460-#1465 (ls1 #1460, ls3 #1461, ls2 #1462, ls4 #1463, ls5 #1464, ls6 #1465), comments #976, #1074, #1101, #1147, #1273, #1440. Steps use the real ~/.gnupg of the user: give each test a private HOME.
LP (does the open batch/13, 8d724e65, break something: 1,703 fixtures with --isolate, 1,110 in the default mode, each of the 35 fixes attacked, Linux only): #1466-#1467 (lp1 #1466, lp2 #1467); comments with what is left or new on #862 (regression), #886, #927, #947, #948, #1074. #908, #1063, #1094, #1095, #1111 and #1313 look fixed in the suite but are only fixed in part: keep them open.
LR (monorepo build tools: Nx, Turborepo, moon, Lage, wireit, Rush, Bazel, Pants, workspaces; Linux only): #1468-#1470 (lr1 #1468, lr2 #1469, lr3 #1470), comments #1080, #1122, #1147, #1230. Their caches in the home folder (~/.nx, ~/.cache/pants, turbo login, ~/.bazelrc) reach also isolated legs; Nx shares ~/.nx only when the home folder is not below /tmp.
LT (brokers, search, object stores and cloud emulators as services, docker compose; Linux only): #1471-#1477 (lt1 #1471, lt2 #1472, lt3 #1473, lt4 #1474, lt5 #1475, lt6 #1476, lt7 #1477), comments #1002, #1016, #1338. Unset AWS_* variables of the machine in tests of a missing login.
LW (end-to-end workflows and README examples of the official actions checkout, cache, artifacts, setup-*, github-script; Linux only): #1478-#1479 (lw1 #1478, lw2 #1479), comment #1314. Table of all inputs and outputs in findings/lw.md.
LU (test and data tools that keep state: property tests, snapshots, mutation tests, coverage gates, notebooks, dbt, DVC, Airflow; Linux only): #1480-#1483 (lu1 #1480, lu2 #1481, lu3 #1482, lu4 #1483), comments #1122, #1230, #1267, #1273, #1436, #1470. Run lu-min-airflowhome and lu-min-dbthome only with a private HOME: they replace the data of the user.
LV (all 624 workflow examples of the official GitHub docs; Linux only): no new issue; loader and semantics match except known differences. Numbers and feature list in findings/lv.md.
LY (state on disk across lci versions, configuration changes with the leg cache; Linux only): #1485-#1488 (ly1 #1485, ly2 #1486, ly3 #1487, ly4 #1488), comments #1073, #1121. Batch 13 (2e412f57) and batch 14 (0816af9d) are merged: 0816af9d is the new main. Left-overs of batch 13 noted on #862, #886, #927, #947, #948, #1074 (all closed).
LX (lci run by a normal user, uid 1000, instead of root; Linux only): #1489-#1493 (lx1 #1489, lx2 #1490, lx3 #1491, lx4 #1492, lx5 #1493), comment #1451. Drivers findings/lx_env.sh (clean environment as uid 1000) and findings/lx_ns.sh (private mounts, /usr/local/bin with mode 755).
AA (what batch 14, main 0816af9d, changed; Linux only): #1494-#1496 (aa1 #1494, aa2 #1495, aa3 #1496), comments #867, #873 (also for #874), #920, #921, #950, #951, #976. 10 of the 18 fixes are complete, 8 in part. Sweeps over stored fixtures must link the Rust toolchain of the machine under a name of its own (lk_sweep.py, repro.py).
AC (firmware, C/C++ package managers, packaging, infrastructure as code without a cloud; Linux only): #1497-#1502 (ac1 #1497, ac2 #1498, ac3 #1499, ac4 #1500, ac5 #1501, ac6 #1502), comments #1127, #1190, #1191, #1192, #1470. Pulumi ignores HOME: run it only in a mount namespace.
AD (design decisions that no round had tested, about 80 ADRs; Linux only): #1503-#1513 (ad1 #1503, ad2 #1504, ad3 #1505, ad4 #1506, ad5 #1507, ad6 #1508, ad7 #1509, ad8 #1510, ad9 #1511, ad10 #1512, ad11 #1513), comments #553, #906, #1256, #1313. Table ADR x claim x verdict in findings/ad.md.
AB (repro suite: cases for #1388 to #1493 and 39 comments, 709 in all; Linux only): #1514-#1514 (ab1 #1514) (batch 14 breaks fetch-depth: 0 in shallow clones), comment #1445. A sweep over full clones cannot see that.
AF (Android, media, desktop, machine learning; Linux only): #1515-#1522 (af1 #1515, af2 #1516, af3 #1517, af4 #1518, af5 #1519, af6 #1520, af7 #1521, af8 #1522), comments #1098, #1502. adb and ray stop act on the whole machine: look for processes of others first. Ray needs a short TMPDIR (socket path of at most 107 bytes).
AG (sbt cache, Leiningen, git hook tools, signing, scanners, direnv; Linux only): #1523-#1525 (ag1 #1523, ag2 #1524, ag3 #1525), comments #1079, #1085, #1164, #1192, #1273, #1358. Mill, Clojure CLI, scala-cli and Coursier are not tested (Maven Central throttled the machine).
AE (default mode, repeated runs and --hosted on main 0816af9d against e0abca6: 1581, 169 and 556 stored fixtures; Linux only): no new issue, comments #1044 (a refused run-name: now stops all files, main only) and #1313 (call outputs lose the sign of -0 again, main only). `findings/ae_sweep.py` is the driver.
AH (101 shapes of the local clone x 24 sets of checkout inputs on main 0816af9d; Linux only): #1526-#1527 (ah1 #1526, ah2 #1527), comments #1074, #1445, #1514. Full clones are right; the regressions are in shallow clones. Generator: findings/ah_gen.py, ah_shapes.py.
AK (can a program trust the failure answer: 103 planted failures of real tools, following each `fix`, from the answer to the log and to a repeat; Linux only): #1528-#1532 (ak1 #1528, ak2 #1529, ak3 #1530, ak4 #1531, ak5 #1532), comments #574, #1252, #1371. Drivers: findings/ak_gen.py, ak_run.py, ak_score.py.
AJ (front-end tools, desktop apps, service emulators: Puppeteer, Electron, Storybook, Lighthouse, Expo, Capacitor, Angular, Tauri, Vite, pm2, Testcontainers; Linux only): #1533-#1537 (aj1 #1533, aj2 #1534, aj3 #1535, aj4 #1536, aj5 #1537), comments #1060, #1097, #1502, #1518.
AI (repro suite: cases for #1494 to #1525 and 22 comments, 762 in all, ten older cases corrected; Linux only): no new issues. findings/ai.md has the verdict of each case on three builds; #1099 was never fixed (the old case looked at two of four legs).
#88 now also covers pwsh.exe/cmd.exe/path custom shells (fix-ups); #99 now also covers shim errors/warnings without annotations; #57 also covers pipenv/dotnet/java post-step cache checks.
Environment: host Git 2.55 (MINGW64) vs GitHub Git 2.56.1 (UCRT64): MSYSTEM/PATH diffs are environment. Do not run
fixtures that write into %ProgramFiles%\Git.
Tool cache note: ZA added go 1.19.4/1.20.13/1.21.4/1.22rc1, node 16.20.2/18.16.0/18.17.1, python 3.10.8 to both hosts' caches.
Host note: a Sophos proxy re-signs TLS for some hosts (npmmirror.com): environment, not lci. Multi-commit publish helpers: harness/u_pub.py, u_local.py. Dispatch helper: harness/q_dispatch.py.
Annotation compare helper: `python findings/o_annot_cmp.py <fixture>` (after `all`).
Note: `toJSON(secrets)` in a fixture makes the GitHub run `action_required` (no jobs); do not use it.
Harness: difftest.json may hold "exec": ["path"] (commit mode 100755) and "symlinks": {"link": "target"}.
Pushes use http.postBuffer=1 MiB and retry 3 times.
Harness: lci exit code -1 (no process: shim/expression/timeout failures) is no longer listed as an exit-code diff.
Known design, not bugs: setup-python venv (in_venv), setup-go exports GOROOT (ADR 0073), toJSON key order
(ADR 0117), checkout path: unsupported, remote actions skipped unless remote_actions: true, setup-node
registry-url ignored, node aliases lts/* use the host node. See also findings/*.md "Ruled out".
- Never `sleep` in the shell; use run_in_background and wait for the notification.

Campaign paused on 2026-12-28: the user asked to stop filing issues and to fix the open ones. The rounds AL, AM, AN and AO were cut off. Their files (findings/al*, am*, an*, issues-al.json, fixtures/am-*, fixtures/an-*) are unreviewed drafts; nothing of them is filed.
