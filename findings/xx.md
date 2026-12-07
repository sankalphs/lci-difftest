# xx: lci machine interface vs its own contract

Topic: `lci help --json`, `lci schema`, docs/agents.md, docs/cli-contract.md, ADR 0003/0015/0018/0054,
checked against real output. lci 5b2d0a9 (Windows `0.0.0-dev+5b2d0a9`, WSL `0.0.0-20261206211229-5b2d0a9df5d2`).

Tools (kept):
- `findings/xx_check.py <lci> <scratch_root> <out.json> [filter...]`: builds ~20 scratch repos (ok, fail,
  non-ASCII, bad YAML, needs cycle, bad expression, bad/unknown .lci.yml, no workflows, empty repo,
  uncommitted workflow, not a repo, dirty, detached, bare, local bare remote, dispatch inputs), runs
  ~190 cases and checks: one JSON document + `\n` on stdout (no BOM/CR/ANSI/extra text), NDJSON for
  `--events`/watch, validation against `lci schema` / `lci schema events` (jsonschema draft 2020-12),
  `error.code` in the registry, exit == registry exit of the code, exit in the command's `exit_codes`,
  `error.details.X` named in the hint exists, text-mode `error: <msg> [<code>]` + `hint:` on stderr.
- `findings/xx_flags.py <lci> <repo> [skip...]`: every listed flag parses; 60 unlisted flag names are refused.
- `findings/xx_failhint.py <lci> <dir>`: runs each `result.failures[*].hint` (text and `--json`) and checks the
  tail lines are in it; then a negative control: 7 mutated envelopes/event lines (extra key, dropped required
  key, bad error.code, wrong type, ok:false without error, event without ts, unknown event) are all rejected
  by the validator, so the clean schema results are not a loose validator.
- The scratch root must be outside any git work tree (the suggested `lci-difftest/scratch-xx` is inside one:
  the not-a-repo and bare cases then see the parent repo and write run records into its state).

Clean results (no finding): all ~190 envelopes validate against the schema on both hosts; no stdout
noise, BOM, CR or ANSI under `--json`; `--events` lines validate against `schema events`; error codes
are all registered and exit codes match their family; every help flag is accepted and no unlisted flag
is; JSON shape is the same on Windows and WSL (only native absolute paths differ; `failures[].log`
and hints use `/` on both); non-ASCII job/step names and log lines round-trip as UTF-8 on both hosts;
`result.failures[*].hint` commands print the promised log lines on both hosts (xx_failhint.py, non-ASCII
lines included); text mode puts errors
on stderr in the documented form.

---

## 1. status, post and push in a bare repository exit 10 with internal.error ("a bug in lci")

- OS: both (Windows 11, WSL Ubuntu-26.04). lci 5b2d0a9.
- Repro: `bash findings/xx_bare.sh [lci]`

```
git init -q --bare /tmp/x/bare.git && cd /tmp/x/bare.git
lci status --json         # also: status --local, post, push
```

- Expected (docs/cli-contract.md, exit codes): `10 internal: Internal error (a bug in lci).`; a bare
  repository is a user/config situation, like the empty repo (`guard.no_result`, exit 4, "… is not a git
  repository with a commit", hint `git init and commit, then run: lci run --json`) or the
  no-workflows case (`config.no_workflows`, exit 2). `plan`, `run`, `list` in the same bare repo give
  `config.no_workflows` (exit 2); `trace`/`logs` give `usage.no_run` (exit 2).
- Actual (both hosts, identical):

```
lci status --json -> exit 10
{"schema":"lci/v1","command":"status","ok":false,"error":{"code":"internal.error","message":"git status --porcelain --untracked-files=normal --ignore-submodules=none: exit 128: fatal: this operation must be run in a work tree","hint":"open an issue at https://github.com/sankalphs/lci/issues with the output of: lci version --json"}}
lci status --local --json -> exit 10 (same)
lci post --json -> exit 10 (same)
lci push --json -> exit 10 (same)
```

An agent that follows `error.hint` is told to file a bug. The guard's clean-tree check runs
`git status` before it checks for a work tree.
- Likely cause: `internal/git/git.go:563-575` `Clean` returns the `git status --porcelain
  --untracked-files=normal --ignore-submodules=none` error as is, and its callers in status/post/push make it
  `internal.error`;
  status/post/push reach it without a "has a work tree" check (`git rev-parse --is-bare-repository`).
- Duplicates: none (`gh issue list -R sankalphs/lci --state all --search "bare repository" / "bare repo" /
  "must be run in a work tree" / internal.error`; Sathvikar01/lci "bare"). Related pattern: Sathvikar01/lci #437
  (unwritable state dir -> internal.error with an "open an issue" hint).
- Worth an issue: yes (low-medium; exit 10 + "open an issue" hint for a user situation).
- Side note (same cause, no work tree check): `lci init --json` in a bare repo exits 0 and writes `AGENTS.md`
  and `.claude/skills/lci/SKILL.md` into the git directory (`bare.git/AGENTS.md`), where no work tree or agent reads them.

## 2. plan/run --pr, --workflow-run exit 3 or 5, but help --json lists only [0,2,10,130] / [0,1,2,4,10,130]; the gh.no_repo hint names --remote, which plan/run do not take

- OS: both. lci 5b2d0a9.
- Repro: `bash findings/xx_replay_exit.sh [lci]`

```
lci help --json        # commands[plan].exit_codes = [0,2,10,130]; commands[run].exit_codes = [0,1,2,4,10,130]
                       # (same in docs/cli-contract.md "Commands (generated)")
lci plan --pr 1 --json            # repo without a GitHub remote
lci run --pr 1 --json
lci plan --workflow-run 1 --json
GH_CONFIG_DIR=<empty> GH_TOKEN= lci plan --pr 1 --json   # GitHub remote, gh logged out
```

- Actual:

```
lci plan --pr 1 --json -> exit 5: {"schema":"lci/v1","command":"plan","ok":false,"error":{"code":"gh.no_repo","message":"git remote \"origin\" does not exist","hint":"git remote -v; pass --remote <name> of a GitHub remote","details":{"remote":"origin"}}}
lci run --pr 1 --json -> exit 5: (same, command run)
lci plan --workflow-run 1 --json -> exit 5: (same)
Windows, gh logged out: lci plan --pr 1 --json -> exit 3: {"error":{"code":"env.gh_not_logged_in","message":"gh is not logged in to github.com","hint":"gh auth login",...}}
WSL (no gh installed):  lci plan --pr 1 --json -> exit 3: {"error":{"code":"env.tool_missing","message":"gh is not available","hint":"install gh, or use --event-file"}}
```

By code reading (not run), `run --pr` / `plan --pr` with a real remote can also give `gh.api_failed` /
`gh.not_found` (exit 5).
Exit 3 and 5 are not in the documented exit codes of `plan` or `run` (cli-contract.md generated
table; `help --json`). An agent that switches on the documented set does not expect them.
Second part: the `gh.no_repo` hint says `pass --remote <name> of a GitHub remote`, but `plan` and
`run` have no `--remote` flag (`lci plan --pr 1 --remote origin --json` -> `usage.unknown_flag`).
ADR 0054 / cli-contract.md: "Every hint names a concrete next command with real flags".
- Likely cause: `ExitCodes` of `internal/cli/cmd_plan.go:105` and `internal/cli/cmd_run.go:173` (by code reading also
  `cmd_watch.go:160`, not exercised) leave out `exitcode.Environment` and `exitcode.Remote`; the replay path
  (`internal/cli/replay.go` `resolveReplay`) returns gh errors. The `gh.no_repo` default hint
  (internal/errs/errs.go registry) is used as is by plan/run.
- Duplicates: none found ("exit code not in", "exit codes plan", "exit_codes").
- Worth an issue: yes (low; contract drift, one issue for both parts).

## 3. (low) A failed run --json is not "within 4096 bytes": result.jobs[].legs is never cut, and all other failures and tails are dropped for nothing

- OS: both (Windows 5935 bytes, WSL 5893 bytes). lci 5b2d0a9.
- Repro: `bash findings/xx_budget_min.sh [lci]` (one job, matrix of 40 legs, every leg `exit 1`, ASCII names).
  Stress variant with long/non-ASCII names and annotations: `python findings/xx_budget.py <lci> <dir>`.
- Expected (docs/agents.md, "A failed run"): "The whole failed run stays within 4096 bytes: when a long
  path makes it bigger, tails get shorter and more failures move to `failures_omitted`. The first failure
  and its `hint` always stay."
- Actual:

```
exit 1 bytes 5893 failures 1 omitted 39 jobs[].legs 40 bytes of result.jobs 4280
xx_budget.py: plain8 (8 failing jobs, long names) bytes=6023 failures=1 omitted=7 tails=[0];
              annot6 bytes=5048 annotations=0 annotations_omitted=144 tails=[0]
```

`result.jobs` alone is 4280 bytes, so the envelope can never fit. The renderer still drops every
annotation, every tail line (also of the first failure) and every failure but one before it gives up
and prints 5.9 KB: the agent loses the tail and the other failures and still gets more than the budget.
ADR 0056 says "If the output is still too big (for example a log_dir of several KB), it is printed as
is", but agents.md states the 4096-byte limit without that exception, and the cut is not undone when it
cannot reach the budget.
- Likely cause: `internal/cli/budget.go` `runResult.Shrink` / `shrinkFailures` (cuts only annotations,
  tails, failures); `internal/output/render.go:47` loop keeps the shrunk result when it is still > `Budget`.
- Duplicates: none (`4096`, `failures_omitted`, `budget`; #203 is about annotation caps).
- Worth an issue: low (doc says a hard limit; better: cut `result.jobs` legs of passed jobs, or keep the
  original when the budget cannot be met, or document the exception in agents.md).

## 4. (low) A parse error is printed as text when --json is the value of the flag before it, or --json=<not a bool>

- OS: both. lci 5b2d0a9.
- Repro: `bash findings/xx_json_value.sh [lci]`
- Expected (docs/cli-contract.md, Parsing): "A parse error is still one JSON envelope when `--json`
  appears anywhere before `--`."
- Actual (both hosts identical; stdout empty, exit 2):

```
lci run --parallel --json -> stderr: error: flag --parallel wants an integer, got "--json" [usage.flag_value]
lci logs x --step --json  -> stderr: error: flag --step wants an integer, got "--json" [usage.flag_value]
lci plan --event --json   -> stderr: error: flag --event wants one of push, ..., got "--json" [usage.flag_value]
lci version --json=maybe  -> stderr: error: flag --json wants true or false, got "maybe" [usage.flag_value]
```

An agent that forgets a flag value (`lci logs <job> --step --json`) gets no JSON to parse. Related:
`lci run --job --json` runs with job selector `--json` (`usage.unknown_job`, also text).
- Likely cause: `internal/cli/parse.go:25-64` `prescanJSON` skips the next argument after a value flag
  without a `=` (line 48-50, so `--json` is eaten as the value), and `continue`s on a bad bool (line 54-56).
  The parser itself takes a `--`-prefixed word as a flag value.
- Duplicates: none ("parse error JSON envelope", "prescan").
- Worth an issue: low (fix: in the prescan, treat a following `--json`/`--events` as the flag, or as JSON
  mode when it is consumed as a value; a bad `--json=` value is also a request for JSON).

## 5. A step whose shell cannot be resolved (LCI_BASH missing, bash/pwsh not found) fails with failures[].code "" and fix "": the env.* code is only in the error text

- OS: both. lci 5b2d0a9.
- Repro: `bash findings/xx_bash_override.sh [lci]` (a `shell: bash` step, `LCI_BASH=<missing file> lci run --json`).
- Expected (docs/agents.md, "A failed run"): "A failure with a non-empty `code` did not fail in your code:
  for example `env.tool_missing` ... or `env.shell_start_failed` .... Apply its `fix`, then run
  `lci doctor --json`." The registry has `env.bash_override_missing` ("LCI_BASH (or shells.bash) points to
  a file that does not exist", fix `set LCI_BASH to an existing bash.exe or unset it, then run: lci doctor --json`).
- Actual (both hosts):

```
exit 1 error.code run.job_failed | failure: {"code": "", "fix": "", "exit_code": -1, "error": "shell bash: env.bash_override_missing: LCI_BASH is set to /tmp/tmp.YUhR8E7ovq/nope/bash.exe, which does not exist (run: lci doctor --json)"}
```

The failure looks like a failure of the user's code (`code` empty) and has no `fix`; an agent must parse
`error` text, which the contract says not to do. `lci doctor --json` with the same LCI_BASH exits 0 /
`ok: true` (the bash check is `ok: false, required: false`), so the "run lci doctor" hint gives no red signal either.
- Likely cause: `internal/runner/step.go:383-385`: a `lookShell` error returns
  `fmt.Errorf("shell %s: %w (run: lci doctor --json)")` without `sr.Code, sr.Fix = ...`; the start-error path
  at line 402 sets them (`env.shell_start_failed`). The same path carries `env.tool_missing` "bash not found"
  (`internal/shell/bash.go:133`) and "pwsh not found" (`internal/shell/pwsh.go:85`), by code reading.
- Duplicates: none in sankalphs/lci (`bash_override_missing`, `LCI_BASH`); Sathvikar01/lci #534/#205 are
  about LCI_BASH cache keys / re-resolution, not the failure code.
- Worth an issue: yes (low-medium).

## 6. (low) guard.incomplete error.details.gaps is a number from run --require-parity, a list of ids from post/push

- OS: both. lci 5b2d0a9.
- Repro: `bash findings/xx_gaps.sh [lci]` (workflow with `uses: some-owner-xx/unknown-action@v1`, then
  `lci post --json` and `lci run --require-parity --json`; no GitHub remote, post stops at the guard).
- Expected (docs/agents.md, What green means): "`lci post` and `lci push` refuse success
  (`guard.incomplete`, exit 4; `error.details.gaps` lists the ids)". `run --require-parity` gives the same
  code (agents.md: "Exit 4 (`guard.incomplete`) when result.parity.status is incomplete").
- Actual (both hosts):

```
lci post --json                 -> guard.incomplete details {"gaps": ["action:some-owner-xx/unknown-action"], "run_id": "..."}
lci run --require-parity --json -> guard.incomplete details {"gaps": 1, "run_id": "..."}
```

One error code, two types for the same detail key; a client written for the documented list breaks on the
number. (The schema types `details` only as `object`, so both validate.)
- Likely cause: `internal/cli/run_parity.go:115` `.WithDetail("gaps", p.Unaccepted)` (a count) vs
  `internal/guard/guard.go:180` `.WithDetail("gaps", open)` (ids).
- Duplicates: none found ("guard.incomplete", "require-parity").
- Worth an issue: low.

## 7. (low) Error hints that do not fit the flag that failed

- OS: both (identical). lci 5b2d0a9.
- Repro: `bash findings/xx_hints.sh [lci]`
- Expected (docs/cli-contract.md, error codes; ADR 0054): "Every hint names a concrete next command with
  real flags"; `error.hint` "The next command to run".
- Actual:

| Command | code | hint | Problem |
|---|---|---|---|
| `lci run --secret-file <missing> --json` | `config.invalid` | `fix .lci.yml at error.details.line, then run: lci plan --json` (`details.line` 0) | The file came from a flag, not .lci.yml; `--event-file <missing>` gives `usage.flag_value` + `lci help run --json` |
| `lci run --rerun nope --json` | `usage.unknown_run` | `lci logs <job> --json (without --run: the last run), or pass an id from error.details.known` | Hint is for `logs --run`; the fix is `--rerun last` or an id |
| `lci run --tag "" --json` | `usage.flag_value` | `git tag  (on the commit to test)` | `git tag` with no name lists tags; it creates none |
| `lci run --tag --json` (text, see #4) | `usage.flag_value` | `git tag --json (on the commit to test)` | not a valid git command |
| `lci tools install --json` | `usage.flag_value` | `lci tools install node@20 --json` | registry has `usage.missing_argument` ("The command needs an argument that was not given"), as `lci logs --json` and `lci cache --json` give |

- Likely cause: `internal/config/config.go:561` `invalid(path, 0, "secret file %s cannot be read")` (a .lci.yml
  error type for a flag file, line 0); `--rerun` reuses the `logs --run` lookup (`internal/cli/cmd_logs.go:168`,
  `usage.unknown_run` default hint); `internal/cli/replay.go:168` `WithHint("git tag "+name+...)`;
  `internal/cli/cmd_tools.go:140` returns `usage.flag_value` for a missing `<tool>`.
- Duplicates: none found (searched "secret-file", "--rerun", "hint").
- Worth an issue: low (one issue for the group).

## Checked, no finding (ruled out)

- Documented examples (Windows only; `python findings/xx_examples.py <lci> <dir>`): no example of `help --json`
  or the agents.md command table fails flag/argument parsing. Limits: skipped `cache clean` (all but
  `--dry-run`, also `--actions`), `tools install/remove`, `uninstall`, `hook uninstall`, `--pr 42`,
  `--workflow-run`; the 4 watch examples were stopped after 20 s (running, no error); the post, push and
  `init --triggers --write` examples stopped at `guard.dirty_tree`, because `lci init --json` earlier in the
  loop wrote AGENTS.md, so they prove parsing only. `plan --tag v1.2.3` needs that tag (expected).
- agents.md JSON examples (run-failed, push, guard, status, events) validate against `lci schema`.
- cli-contract.md generated tables (command exit codes, error codes, exit, default hint) equal `help --json`.
- `lci schema <command>` exists for every command and `events`; all recorded outputs validate against the
  narrowed schema; `schema` prints JSON without `--json` and with `--quiet`.
- `status.guard` equals the code `post` gives (dirty, failed, partial, no_jobs, incomplete, untested).
- Error codes reached and correct: usage.* (unknown cmd/flag, flag_value, missing/unexpected argument,
  invalid_cwd, ambiguous_job, unknown job/leg/step/run/workflow, no_failed_jobs, secret_not_set, hook_exists),
  config.* (workflow_invalid, needs_cycle, expression_invalid, no_workflows, invalid, unknown_key), guard.*
  (dirty_tree, no_result, run_failed, partial_run, no_jobs, incomplete, strict), gh.no_repo, run.job_failed.
- ADR 0003 write failure: `lci version --json > /dev/full` and `plan --json > /dev/full` exit 10 with
  `lci: write result: ...` on stderr (WSL, `findings/xx_misc.sh`).
- Interrupt: SIGINT to `lci run --json` during a `sleep 30` step -> exit 130, `run.interrupted`, envelope on stdout
  (WSL, `findings/xx_misc.sh`).
- stdin: a `cat` step with lci's stdin an open pipe ends at once (0.16 s Windows, 0.01 s WSL;
  `findings/xx_stdin.sh`).
- Design, not bugs: `--workflow CI` picks `ci.yml` by file stem before names (dag.go `findWorkflows`, files win);
  a `${{ ((( }}` syntax error in `run:` is `config.workflow_invalid` (load time), not `config.expression_invalid`
  (plan-time evaluation); `plan`/`run` outside a git repo work (state of directories outside git);
  `--json=false` gives text.
- Observation (not contract): `lci cache info --json` took ~8 min on the Windows host (large tool cache),
  under 1 min in WSL.

## Not covered

- push/post success paths and `push --events` (need a GitHub remote with a real status; not allowed here),
  `init --require-check` against GitHub, `usage.no_merge_commit`, `gh.api_failed`/`gh.not_found`/`gh.post_failed`
  from a live API.
- Examples on WSL (Windows only); SIGINT and `/dev/full` on Windows (Linux only).
- TTY/colour rules (no terminal in this harness); `--quiet` checked only for `version` and `schema`.

## Side effects of this session (for the orchestrator)

- The first Windows run of xx_check.py used `D:\Coding\lci-difftest\scratch-xx`, which is inside the
  lci-difftest git repo: its "not a repo" cases ran `lci run` there, so `D:\Coding\lci-difftest\.git\lci` has a
  few extra run records. Later runs used a temp dir outside any repo.
- A WSL quoting error (`wsl -- bash -lc '...; cd $d ...'`, `$d` empty) ran a tiny scratch setup in
  `/mnt/d/Coding/lci`: it overwrote `.github/workflows/ci.yml` and made local commit `c6265a8` ("i") on `main`
  of D:\Coding\lci, and `lci run` stored a run for it in `D:\Coding\lci\.git\lci`. Undone at once with
  `git reset --keep 095371a` (main = 095371a, tree clean). Nothing was pushed or posted. The run record for
  the orphan SHA stays in the state dir (not edited by hand); it is the newest stored run there until the next
  `lci run`, so `lci logs`/`trace`/`run --failed` without `--run` read it (it was a WSL run of a one-step
  scratch workflow). `lci status`/`post` for HEAD 095371a are not affected (different SHA).
- Memory note added: `~/.claude/projects/D--Coding-lci/memory/wsl-bash-lc-quoting.md` (+ MEMORY.md line).

## Fixture/run table

No GitHub fixtures (topic is lci's own contract). Hosts: Windows + WSL, xx_check.py ~190 cases each,
xx_flags.py all commands, xx_examples.py (Windows), repro scripts on both.

| Finding | Windows | WSL |
|---|---|---|
| 1 bare repo internal.error | yes | yes |
| 2 replay exit codes / --remote hint | yes | yes |
| 3 4096-byte budget | yes | yes |
| 4 --json as flag value | yes | yes |
| 5 shell resolution failure code | yes | yes |
| 6 details.gaps type | yes | yes |
| 7 hints that do not fit | yes | yes |
