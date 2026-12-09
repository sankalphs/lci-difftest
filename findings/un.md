# UN: run-step script files and interpreters (lci 5b2d0a9)

Area: how `run:` steps become script files and how each interpreter runs them; odd RUNNER_TEMP paths;
composite shells. Work in progress.

## 1. (low) Composite action.yml with a run step that has no `shell:`: lci runs the inner steps before it; GitHub refuses to load the action and runs no inner step

- OS: both. lci 5b2d0a9 (Windows and WSL). Severity: low (the composite step fails on both sides; in lci the earlier
  inner steps run first, with their side effects: files, outputs, env, uploads).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48236976214 (fixture `un-min-compshell`, steps
  `a` and `b`); also un-comp1 job `ns`, run https://github.com/sankalphs/lci-difftest/actions/runs/48236557593.
- Minimal fixture `un-min-compshell`:

```yaml
# .github/actions/noshell-a/action.yml
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::a.pre=ran"
    - run: echo "DIFF::a.mid=ran"        # no shell:
# .github/actions/noshell-b/action.yml: the same, the shell-less step has `if: false`, then a third bash step
# workflow: uses: ./.github/actions/noshell-a (continue-on-error: true), then the same for noshell-b
```

- Expected (GitHub, both OS): `##[error].../noshell-a/action.yml (Line: 8, Col: 7): Required property is missing:
  shell`, `Failed to load .../action.yml`; the `uses:` step fails, no inner step runs (`a.pre` is not printed). The same
  for `noshell-b` (the `if: false` does not help: the load fails first).
- Actual (lci, both hosts): `DIFF::a.pre=ran` and `DIFF::b.pre=ran` are printed, then the step fails with
  `config.workflow_invalid: .github/actions/noshell-a/action.yml:8: step 2: shell is required for a run step of a
  composite action`. Outcome `failure` on both sides.
- Repro: `python harness/difftest.py all un-min-compshell` (markers `a.pre`, `b.pre`).
- Likely cause: act's schema code reads `required` of a mapping property (`internal/act/schema/schema.go:75`
  `MappingProperty.Required`, main `:76`) but never checks it, so `action_schema.json` `run-step.shell` (`required:
  true`) does not fail the load. lci checks the shell only when the step runs (`planner.ActionStep`,
  `internal/planner/steps.go:216`, main `:320`). The same gap applies to other `required: true` properties of the
  action schema. Main has the same code (b99ae29c, the #404 fix, checks only composite `if:` at load).
- ADR note: ADR 0043 (main, "Classification") says each composite step is classified at run time and that "a run step
  needs `shell:` (else the composite step fails with the file and line)". The step result matches that. The ADR does
  not say that the inner steps before it run; for `if:` the same ADR says a load error means "no step of the action
  runs" (#404). The orchestrator may judge this as an ADR gap instead of a bug.
- Duplicates: #404 (closed) is the same class (GitHub cannot load action.yml, lci runs inner steps) for `if:` only;
  #586 (open) is `shell: ""` / `shell: ~` (GitHub runs it with the default shell); #585 (open) is `""`/null values.
  No issue has the missing `shell:` key. Searched "composite shell empty", "Required property is missing shell",
  "shell is required composite", "action.yml shell missing".

## 2. (low) Composite step `shell: ${{ inputs.sh }}` with a leading blank (`' bash'`, `' pwsh'`) runs in lci; GitHub fails the step (#455 fixed only job defaults)

- OS: both. lci 5b2d0a9 (Windows and WSL); main has the same composite code. Severity: low (false green).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48236976214 (fixture `un-min-compshell`, steps
  `s1`, `s2`); also un-comp1 `c3` (run 48236557593).
- Minimal fixture `un-min-compshell`:

```yaml
# .github/actions/blank/action.yml
inputs:
  sh: {description: shell, required: true}
  tag: {description: marker key, required: true}
runs:
  using: composite
  steps:
    - shell: ${{ inputs.sh }}
      run: echo "DIFF::${{ inputs.tag }}=ran"
# workflow steps (continue-on-error: true): with: {sh: ' bash', tag: s1}, {sh: ' pwsh', tag: s2}, {sh: 'bash', tag: s3}
```

- Expected (GitHub, both OS): `s1` and `s2` fail with `##[error]Value cannot be null. (Parameter 'command')` (no
  marker); `s3` passes.
- Actual (lci, both hosts): all three pass and print `DIFF::s1=ran`, `DIFF::s2=ran` (outcomes
  `s1:success,s2:success`).
- Repro: `python harness/difftest.py all un-min-compshell` (marker `outcomes`).
- Likely cause: the composite path evaluates the shell (`internal/runner/action.go:295`, main `:426`) and passes it to
  `planner.ActionStep`, which resolves it with `shell.Resolve` (trims, `internal/shell/command.go:53` main). The #455
  fix (51e1b579, `shell.ResolveValue`/`ValueError`) is used only for a deferred job `defaults.run.shell`
  (`internal/runner/step.go`).
- Duplicates: #455 (closed, fixed by 51e1b579 after 5b2d0a9) has the same GitHub rule for job `defaults.run.shell`
  from a matrix; its fix does not cover composite steps. #586 (open) is the empty composite shell. No other match.

## 3. (low) Job `defaults.run.shell` evaluated at plan time has no `github.job` (GitHub: the job id): `github.job == 'k2'` is false, another shell runs

- OS: Linux shown (k2 is ubuntu-only); the k1 part on both. lci 5b2d0a9. Severity: low (rare in real workflows; the
  step runs under another interpreter).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/48237310557 (fixture `un-defs4`); first seen in
  un-defs1 `j11` (run https://github.com/sankalphs/lci-difftest/actions/runs/48236993124).
- Minimal fixture `un-defs4` (`jobctx.yml`):

```yaml
jobs:
  k2:
    runs-on: ubuntu-latest
    defaults:
      run:
        shell: ${{ github.job == 'k2' && 'python' || 'sh' }}
    steps:
      - run: |
          """:"
          echo "DIFF::k2=sh"
          exit 0
          ":"""
          print("DIFF::k2=python")
  k1:   # matrix ubuntu/windows; a value that lci defers to run time
    defaults:
      run:
        shell: ${{ format('python -c "import sys; print(''DIFF::k1='' + sys.argv[2])" {{0}} [{0}|{1}|{2}|{3}]', github.job, github.workspace != '', github.run_id != '', github.action) }}
    steps:
      - run: echo body
```

- Expected (GitHub): `DIFF::k2=python` (GitHub logs `shell: /usr/bin/python {0}`): `github.job` is `k2` in job
  `defaults.run`. k1: `[k1|true|true|]` (`github.action` is empty there).
- Actual (lci, WSL): `DIFF::k2=sh`: the plan-time value of `github.job` is not `k2`. k1 (deferred to run time, because
  it reads `github.run_id`/`github.action`): `[k1|true|true|__run]` on both hosts: `github.job` is right there, but
  `github.action` is the step's `__run` (GitHub `''`).
- Repro: `python harness/difftest.py all un-defs4`.
- Plan check (installed 5b2d0a9, `lci plan --json --os-policy all` on a clone of `fx/un-defs4`): k2 step 1 has
  `shell: sh`, `shell_source: job`, no `shell_deferred`: the value is fixed at plan time without `github.job`. k1 has
  `shell_deferred` set, so its value is evaluated at run time, where `github.job` is right.
- Likely cause: `resolveShell` (`internal/planner/steps.go`, main `:424`) evaluates a job default that is not deferred
  with the plan's job context, which has no `github.job`; the runner sets it "for the steps only"
  (`internal/runner/runner.go:628` on main). Main is not verified by a run; `git log -S'Github.Job' 5b2d0a9..main`
  over planner, runner and expr has no commit.
- Side diff, other cause: in the deferred k1 value lci gives `github.action` = `__run` (the step's id), GitHub `''`;
  the deferred value is evaluated in the step context (`internal/runner/step.go`). Low; report with this finding or
  drop.
- Not tested: `defaults.run.working-directory` with `github.job` (probably the same path).
- Duplicates: #413 (closed) is the opposite direction (lci sets `github.job` in job `if:`/`name:`/`runs-on:` where GitHub
  has null); #232 (closed) is `env.X` in job defaults. Searched "defaults.run github.job", "github.job defaults",
  "defaults.run shell expression", "github.action defaults.run" on sankalphs/lci and Sathvikar01/lci: no match.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| un-tmp1 | MATCH; odd TEMP reruns: see Checked/Ruled out | MATCH; odd TMPDIR reruns: see Checked/Ruled out | https://github.com/sankalphs/lci-difftest/actions/runs/48235884095 |
| un-comp1 | 7 diffs: #586 (c1, expression ''), finding 2 (c3), finding 1 (ns), #494 (mix exit code) | 11 diffs: same + #88 (c2 `BASH`, c12 `Python`) | https://github.com/sankalphs/lci-difftest/actions/runs/48236557593 |
| un-rmtemp1 | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48236564442 |
| un-min-compshell | 5 diffs (findings 1, 2) | 5 diffs (findings 1, 2) | https://github.com/sankalphs/lci-difftest/actions/runs/48236976214 |
| un-defs1 | MATCH (only `red`) | 3 diffs: #232 (j8), #162 comment class (j9), finding 3 (j11) | https://github.com/sankalphs/lci-difftest/actions/runs/48236993124 |
| un-defs2 | lci refuses runnerctx.yml (match, GitHub fails it), #49 hides wfexpr.yml | same | https://github.com/sankalphs/lci-difftest/actions/runs/48236998513, https://github.com/sankalphs/lci-difftest/actions/runs/48237000066 |
| un-defs3 | lci refuses the file: #105 (fixed on main) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48237306044 |
| un-defs4 | 1 diff (finding 3, `github.action`) | 2 diffs (finding 3) | https://github.com/sankalphs/lci-difftest/actions/runs/48237310557 |
| un-defs5 | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48237316403 |
| un-exit1 | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48238203340 |

## Comment candidates

- **#586** (open; composite `shell: ""` / `~` fails in lci, GitHub runs the default shell): the same holds when an
  expression gives `''`: a composite step `shell: ${{ inputs.sh }}` with `sh: ''` runs on GitHub with
  `shell: /usr/bin/bash -e {0}` (Linux) / `pwsh ... -command ". '{0}'"` (Windows); lci fails it with `shell is required
  for a run step of a composite action` (5b2d0a9 `internal/runner/action.go:296` evaluates the value, then
  `planner.ActionStep` refuses it; main `:427` the same). un-comp1 `c1`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48236557593.
- **#162** (closed by a7d5b76e "refuse empty values at load"; still present on 5b2d0a9 and, by source, on main): a job
  `defaults.run.shell` whose expression reads an unset env var (`${{ env.UN_NOPE }}`, value `''`) fails the job at
  start on GitHub (`##[error]The template is not valid. .github/workflows/defs.yml (Line: 111, Col: 16): Unexpected
  value ''`, no step runs); lci runs the job with the default shell and passes (false green). un-defs1 `j9`, job
  https://github.com/sankalphs/lci-difftest/actions/runs/48236993124/job/148074425577. Main `resolveShell`
  (`internal/planner/steps.go:424`) still treats an empty value as "use the default". The YF comment on #162 has the
  matrix form (`${{ matrix.sh }}` = `''`); this is the env form of the same rule. If #162 stays closed, file it as a
  new low issue.

## Notes

- Prior coverage read first: XN, YY, WJ, VT (extensions, GUID names, RUNNER_TEMP dir, BOM/CRLF bytes, fix-ups,
  template argv, exit codes, job/workflow defaults all matched). UN targets what they did not test.
- WSL ran for every fixture. Every harness run used `--parallel 1`; free commit memory was 3100-4500 MB before each
  run (no waits needed).
- Main checks (source only, no build): findings 1 and 2 have the same code on main (`steps.go:320`,
  `action.go:426`, `schema.go:76`); finding 3 is not verified on main (see its section).
- Odd-temp driver: `findings/un_tool.py win|linux <fixture> <tag> <name-file> [work]` reruns the lci leg with TMP/TEMP
  or TMPDIR in a dir with that name and compares with `gh.json` (results `out/<fixture>/<side>_<tag>.json`).
- un-defs1 jobs j1-j7, j10: my python polyglot used `sys.flags.unbuffered` (no such field), so the python branch fails
  with AttributeError on both sides; the steps still show the shell choice (python on both). un-defs4 has a fixed
  probe.
- GitHub facts measured: a composite `shell: ${{ inputs.sh }}` that gives `''` runs with the default shell; a job
  `defaults.run.shell` that gives `''` fails the job at start. `github.job` is the job id in job `defaults.run`;
  `github.action` is `''` there. Workflow-level `defaults.run.shell: ${{ 'python' }}` runs python. A job
  `defaults.run.shell` that reads `runner.os` makes GitHub refuse the workflow (lci refuses it too).

## Checked and matching

un-tmp1 (run https://github.com/sankalphs/lci-difftest/actions/runs/48235884095; harness: Windows MATCH, Linux MATCH):
- Windows: default pwsh, pwsh, powershell, cmd, bash, sh, python; custom `python -u {0}`, `python "{0}" x`,
  `bash --noprofile --norc -e {0}`, `bash {0} a1 "b 2"`, `sh -e {0}`, `cmd /D /C {0}`,
  `cmd /D /E:ON /V:OFF /S /C "CALL "{0}""`, `pwsh -NoProfile -File {0} a1`,
  `powershell -NoProfile -ExecutionPolicy Bypass -File {0}`, `pwsh -command ". '{0}'"`, `node {0}`: extension, file
  exists, argv, `$-`. `working-directory: ${{ runner.temp }}`; GITHUB_OUTPUT/ENV/STEP_SUMMARY from cmd, pwsh, bash;
  a `.cmd` tool in a RUNNER_TEMP dir on GITHUB_PATH (pwsh and `call` from cmd); a local composite with bash, pwsh,
  python, `${{ inputs.sh }}` = cmd, `python -u {0}`; GITHUB_EVENT_PATH.
- Linux: default, bash, sh, pwsh, python, `python -u {0}`, `python3 {0}` (no extension), `perl {0}`, the bash/sh
  templates, `pwsh -NoProfile -File {0} a1`, `pwsh -command ". '{0}'"`, `python "{0}" x`, file commands, GITHUB_PATH
  tool from bash and pwsh, composite with `sh`.
- U+FEFF as first character of `run:`: pwsh, powershell 5.1, bash and cmd fail; python and perl pass (both OS).
- Odd RUNNER_TEMP (lci legs rerun with `findings/un_tool.py`, TMP/TEMP or TMPDIR changed; no GitHub equivalent,
  baseline = GitHub run above):
  - Windows `un tmp é'x`, RUNNER_TEMP and workspace inside: 0 diffs (`out_un_4.log`).
  - WSL `un tmp é'x $x`#;&!(a)`, RUNNER_TEMP and workspace inside: 0 diffs (`out_un_6.log`).

un-comp1 (run https://github.com/sankalphs/lci-difftest/actions/runs/48236557593), apart from the diffs triaged below:
- Composite `shell: ${{ inputs.sh }}` with `bash `, `python -u {0}`, `pwsh`, `python`, cmd/sh by matrix, powershell/pwsh,
  `sh -e {0}`, `python {0} a1`; `perl` (no `{0}`) and `bash -c "..."` (no `{0}`) fail on both.
- Composite inner python/sh/pwsh/`bash --noprofile --norc -e {0}` steps under a job `defaults.run.shell` (cmd on
  Windows, sh on Linux from a matrix expression): the composite does not inherit it (extensions, `$-`,
  `$ErrorActionPreference`); a job step without `shell:` uses the job default (`.cmd` / `.sh`); workflow
  `defaults.run.shell: python` for a job without its own defaults (`.py`, exit 5 fails the job).
- Python `sys.exit(4)` as the last composite step fails the composite step on both.

un-rmtemp1 (run https://github.com/sankalphs/lci-difftest/actions/runs/48236564442; MATCH on both hosts):
- A python step empties RUNNER_TEMP (0 entries left on both, also on Windows): later bash/pwsh/python steps run,
  GITHUB_OUTPUT, GITHUB_ENV and GITHUB_STEP_SUMMARY still work, GITHUB_EVENT_PATH still exists on both.
- A python step removes RUNNER_TEMP itself: on both, the next bash and python steps run, RUNNER_TEMP exists again and
  GITHUB_OUTPUT works.

un-defs1/un-defs5: job `defaults.run.shell` from workflow `env`, job `env`, `github.event_name`, `needs.*.outputs`,
`vars.X || 'python'`, `strategy.job-index`, a `python -u {0}` template from env, `inputs.sh || 'python'`,
`format('{0}', 'sh')`; `GITHUB_ENV` change of the env var does not change the default (j8b); workflow-level
`defaults.run.working-directory: ${{ 'sub' }}` on both OS.

un-exit1 (both OS unless noted): sh `exit 256` (success), `exit 257` (failure, 1), python `raise ValueError` (1),
pwsh `Continue` + failing `Get-Item` as last command (success), `-ErrorAction SilentlyContinue` (success), a child
`sys.exit(6)` code; Windows cmd `dir` failure then `if errorlevel 1 echo` as the last line (fails, 1),
`if not errorlevel 1 echo` (fails, 1), `cmd /c exit 3` then `exit /b` (3), then `goto :eof` (4), powershell 5.1
`Continue` + failing `Get-Item` (success).

## Ruled out

- un-comp1 `c2` (`BASH`) and `c12` (`Python`) on Linux: GitHub fails (name case), lci runs: #88.
- un-comp1 `mix`: no "exit code 4" line for the failed composite python step in lci: #494 (closed, fixed after
  5b2d0a9).
- un-defs1 `j8`: job `defaults.run.shell: ${{ env.UN_SH }}` reads the step `env:` in lci: #232 (closed, fixed after
  5b2d0a9; ADR 0031 on main).
- un-defs3: workflow `defaults.run.shell: ${{ 'python' }}` refused at load by lci, GitHub runs python: #105 class,
  fixed on main by 6dd797f6 (lone string literals folded at load).
- un-defs2: `wfexpr.yml` has no lci result because `runnerctx.yml` (refused on both sides) stops the lci run: #49
  (closed).

- Odd RUNNER_TEMP names that fail in lci only because the interpreter or the template cannot take the path (GitHub
  would fail the same way with that path; GitHub's own `_temp` never has these characters):
  - `^` (Windows): cmd `CALL "path"` doubles the caret, "The system cannot find the path specified" (built-in `cmd`,
    custom `CALL` templates, composite `cmd`). Checked with the bare command line outside lci (scratch
    `un_cmdchars.py`): of 20 characters only `^` fails.
  - `&` or `(` (Windows): custom `cmd /D /C {0}` (lci quotes `{0}`, cmd /C strips the quotes when special characters are
    inside). Rerun `w5` (name `un&%x%!(a)$x`#`, `out_un_12.log`): only `w13` fails.
  - `;` (Windows): a GITHUB_PATH entry under RUNNER_TEMP that holds `;` is split as two PATH entries, so the `.cmd` tool
    is not found from pwsh (`w23`) or cmd (`w23b`). Same PATH rule on GitHub with such a path.
  - `[a]` (Windows): pwsh `>> $env:GITHUB_OUTPUT` reads the path as a wildcard (script problem).
  - `\` (Linux): pwsh turns `\` into `/` (`pwsh -File` cannot find the file, `$PSCommandPath` changes).
  - `"` (Linux): custom `python "{0}" x` (template quotes `{0}`, the path ends the quote; string.Format does the same).
