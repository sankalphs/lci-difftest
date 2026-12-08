# VT findings: default shell semantics and runner-provided environment

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (same commit 5b2d0a9).
GitHub: ubuntu-latest, windows-latest.

Status: done. 3 fixtures. No new bug. 1 comment candidate (#254). All other diffs are known.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| vt-env1 (runs 48112186069, 48112186386, 48112185768, 48112186116) | 15 marker diffs, all known | 13 marker diffs, all known |
| vt-proc1 (run 48112640192) | bash argv (#254 comment); exit code `-2` vs `4294967294` (#72) | bash argv (#254 comment) |
| vt-min-bashargv (run 48113046328) | bash argv (#254 comment) | bash argv (#254 comment) |

## Comment candidates

- **#254** (side note in its body: built-in bash starts as `-eo pipefail`, GitHub `-e -o pipefail`; the note says
  "Linux, visible only to a fake bash"). New evidence: it is the same on Windows (Git bash), and a plain step sees it
  in `/proc/$$/cmdline`. GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48113046328 (fixture
  `vt-min-bashargv`, also vt-proc1 run 48112640192). GitHub logs `shell: /usr/bin/bash --noprofile --norc -e -o
  pipefail {0}` and `shell: C:\Program Files\Git\bin\bash.EXE --noprofile --norc -e -o pipefail {0}`.
  - Expected (GitHub, both OS): `argc=7`, `args=[--noprofile][--norc][-e][-o][pipefail]`.
  - Actual (lci, Windows and WSL): `argc=6`, `args=[--noprofile][--norc][-eo][pipefail]`. Shell options are the same
    (`$-` = `ehB`, pipefail on).
  - Cause: `internal/shell/command.go:21` (still on main); ADR 0009 line 14 quotes `-eo` too. lci's act copy has
    `-e -o pipefail` (`internal/act/model/workflow.go:640`). One edit of `commands[Bash]` fixes it (`shell.Line` uses
    the map value).
  - Step: `shell: bash` with `tr '\0' '\n' < /proc/$$/cmdline | sed '1d;$d'` printed as `[%s]` tokens.
  - Duplicate check: "pipefail" and "shell bash in:title" on sankalphs/lci and Sathvikar01/lci: only #254 has it
    (side note). Low.

Every other diff is already in the issue text (#33, #58, #68, #72, #91, #94, #115).

## Notes

- Prior coverage read first: XN (shell/script fuzz, 45 exit-code cases, proc1), YY (step shells), WJ (templates,
  exit codes, working-directory), YD/YA (default env), XH (env/PATH fuzz), YF (working-directory).
- vt-env1 known diffs:
  - `GITHUB_RETENTION_DAYS` unset (GitHub `90`): #58 comment / #94 (YD).
  - `ImageOS`, `ImageVersion` unset: #68, acceptable gap.
  - `RUNNER_ENVIRONMENT` = `self-hosted` (GitHub `github-hosted`): design, `internal/runner/env.go:253` (`github-hosted` only under `--hosted`).
  - `GITHUB_ACTION_REPOSITORY` / `GITHUB_ACTION_REF` unset in run steps (GitHub empty): #58 comment.
  - `GITHUB_ACTION` inside a composite is `__run_3` (GitHub `__self`), and later anonymous run steps are renumbered
    (`__run_5`, GitHub `__run_3`): #33.
  - Linux `SigIgn` lacks SIGPIPE (GitHub `0x1004`, lci `0x4`): #115.
  - Linux open fd count in the step 7 (GitHub) vs 5: the GitHub runner leaks 2 fds into steps; not an lci bug.
  - Windows bash `$0` not in `RUNNER_TEMP` spelling (`C:/...` vs `C:\...`): #91.
  - Windows Git bash `MSYSTEM` UCRT64 vs MINGW64 and `curl` from `/mingw64/bin`: host Git 2.55 vs GitHub 2.56 (environment).

## Checked and matching

vt-env1 (both OS unless noted):
- Workflow-level `defaults.run` (`shell: bash`, `working-directory: sub`) on both OS: cwd `sub`, pipefail on, `.sh`
  extension, a `false | true` step fails; step `shell: pwsh` and `shell: python` overrides keep the workflow
  working-directory; step `working-directory: .` = workspace.
- Workflow-level `defaults.run.shell: cmd` and `shell: powershell` on ubuntu: the step fails (cmd/powershell not
  found), `continue-on-error` covers it, the `always()` step runs; same on Windows (success). A job without
  `continue-on-error` fails the same way.
- `INPUT_*`: none in a run step after `actions/checkout` with `with:`, none in composite inner run/python steps
  (inputs `my-in`, `other`), none after the composite.
- Presence of `ACTIONS_RUNTIME_URL`, `ACTIONS_RUNTIME_TOKEN`, `ACTIONS_CACHE_URL`, `ACTIONS_RESULTS_URL`,
  `ACTIONS_ID_TOKEN_REQUEST_*` (unset), `GITHUB_TOKEN` (unset), `RUNNER_DEBUG` (unset), `GITHUB_STEP_SUMMARY`,
  `GITHUB_RUN_ATTEMPT` set, value 1, `RUNNER_ARCH`/`RUNNER_OS`/`CI`/`GITHUB_ACTIONS` values, read from bash, sh, python,
  powershell 5.1 and cmd.
- `RUNNER_WORKSPACE` = parent of `GITHUB_WORKSPACE`.
- Linux script file: mode 644, owned by the step user, `.sh`.
- Step env values with `"`, `'`, `$`, `%`, `!`, backticks, `\`, newlines, `é` and an emoji: same bytes in sh (dash
  and Git sh) and powershell 5.1 (UTF-16 code units).
- pwsh `$?` after a failing cmdlet with `-ErrorAction SilentlyContinue` (False), `$LASTEXITCODE` prints empty, `$ErrorActionPreference` = `Stop`.
- Planted red job (`shell: bash`, `false | true`): fails on both OS in both.

vt-proc1 (both OS unless noted):
- Command lines (`/proc/$$/cmdline`, python `sys.orig_argv`; bash `echo` swallows a lone `-e` token): default Linux
  shell `/usr/bin/bash -e S`, Linux `sh -e S`, Windows `sh` printed `bash  S` (Git sh.exe runs bash), `python S`, `python -u S` (`.py` for both), `bash -x {0}` (`$-` = `hxB`, no `-e`), `perl {0}` (no
  extension, Linux). `$-`: default `ehB`, bash `ehB`, sh `e` (dash) / `ehB` (Windows Git sh).
- Exit codes and outcomes: python `sys.exit(256)` (Linux success: truncated to 0; Windows failure, 256),
  `sys.exit("msg")` (1), `sys.exit(-2)` (failure; Windows exit code see #72), cmd `exit /b 65536` (65536), pwsh `exit 300`
  (failure), `raise SystemExit(3)` red job.

## Ruled out

- Linux step fd count (GitHub 7, lci 5): the GitHub runner passes 2 extra fds to steps. Not an lci bug.
- `RUNNER_ENVIRONMENT` `self-hosted`: lci sets `github-hosted` only for `--hosted` legs (`internal/runner/env.go:253`, `:275`), on purpose.
- Windows Git bash `MSYSTEM`/`curl` location: host Git 2.55 (MINGW64) vs GitHub Git 2.56.1 (UCRT64), environment (BRIEF).
- Step process group leader on Linux (lci `Setpgid`): ADR 0115 (proctree), design; not tested on GitHub (`kill 0` would hit the runner).
- Script line endings on Windows: lci writes LF for bash/sh and CRLF for the rest (ADR 0031). Git bash 5.3 drops the CR
  on read (checked locally: a CRLF and an LF script with a multi-line string, a heredoc and `$(...)` give the same bytes).
