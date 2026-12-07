# XH: differential fuzz of environment variables and PATH

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows host and WSL Ubuntu-26.04).

Method:
- `findings/xh_gen.py <round>` writes the fixtures. Run it with Python 3.12 or newer (WSL `python3`), because it uses backslashes in f-strings.
- Readers print `DIFF::<id>=<enc>`. `enc` is `unset`, `json.dumps(value)` (spaces, CR and LF are visible), `len<N>_<sha>` for long values, or a class for reserved names: `user` (the value the case set), `unset`, `empty`, or `other` (a runner value).
- `xh-fuzz1` has about 1900 markers in 80 GitHub jobs:
  - `prec`: W/J/G/S precedence (15 combinations) in the process env and in `${{ env }}`, read in the same step, the step `env:`, the next step, `if:`, `with:`, `name:`, `working-directory`, `continue-on-error`, `timeout-minutes`, job `outputs`, a composite (inner step env, GITHUB_ENV inside), and JS main/post.
  - `rsv*`: 78 reserved or special names (61 "safe" in one job, 17 in 5 isolated groups) at workflow, job, step and GITHUB_ENV level.
  - `vals`: 50 values at job, step and GITHUB_ENV level, read with python, bash, pwsh and cmd, plus 31 GITHUB_ENV syntax cases, one job each.
  - `big`: values up to 140000 chars and a 2000-char name.
  - `unset`: empty, null and unset values with 4 readers.
  - `names`: odd names and case collisions.
  - `path`: GITHUB_PATH order, duplicates, relative entries, whitespace, CR, `;`, step and job `env: PATH`, composite and post.
- `xh-load1`: 36 load-risky files, one case each, compared per file with `findings/xd_files.py`.
- `xh-fuzz2`: the `prec` and `path` workflows again, with `actions/checkout`. Round 1 had no checkout, so the local actions failed on GitHub.
- Note: the generator now adds the checkout in every round, so `xh_gen.py 1` no longer gives exactly the published `xh-fuzz1` (the `prec` and `comppath` jobs differ).

Result: 4 findings plus 1 low note. All the other cases match (see "Checked and matching").

## 1. Windows: a `PATHEXT` value in `env:` or GITHUB_ENV stops lci from finding the step's shell (`shell: python`: "python is not on PATH"); GitHub finds it with the runner's own PATHEXT

- OS: windows
- Fixture: `xh-min-pathext` (also `xh-fuzz1` jobs `rj_pext`, `rs_pext`, `rg_pext`, `rsvw-pext.yml/rw`)

```yaml
jobs:
  pathext:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - id: py
        continue-on-error: true
        shell: python
        env:
          PATHEXT: .XH
        run: print("DIFF::py_step=ran")
      - id: pw
        continue-on-error: true
        shell: pwsh
        env:
          PATHEXT: .XH
        run: Write-Output "DIFF::pwsh_step=ran"
      - id: ba
        continue-on-error: true
        shell: bash
        env:
          PATHEXT: .XH
        run: echo "DIFF::bash_step=ran"
      - shell: bash
        run: echo "PATHEXT=.XH" >> "$GITHUB_ENV"
      - id: py2
        continue-on-error: true
        shell: python
        run: print("DIFF::py_after_github_env=ran")
      - if: always()
        shell: bash
        run: echo "DIFF::outcomes=${{ steps.py.outcome }}-${{ steps.pw.outcome }}-${{ steps.ba.outcome }}-${{ steps.py2.outcome }}"
```

- Steps: `python harness/difftest.py all xh-min-pathext`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47741758145): every step runs, `outcomes=success-success-success-success`. The runner finds the shell program with its own environment. The step still gets `PATHEXT=.XH` (`xh-fuzz1` `sp_PATHEXT=user`, run https://github.com/sankalphs/lci-difftest/actions/runs/47740145665).
- Actual (lci, Windows): `outcomes=failure-success-success-failure`. The python steps fail before they start: `shell python: python is not on PATH: program not found (run: lci doctor --json)`. pwsh and bash run, because lci finds them with their own lookups. The same failure happens for `PATHEXT` in job env, workflow env and GITHUB_ENV, and the whole job fails. Linux matches.
- Impact: a workflow that changes `PATHEXT` at any level (for example, to add `.PY` or to drop `.CMD`) breaks steps on Windows in lci. On GitHub these steps run.
  - lci-only scratch run, NOT run on GitHub: with job `env: PATHEXT: .XH`, `shell: powershell`, `shell: 'node {0}'` and `shell: 'python {0}'` fail with "<program> is not on PATH". `shell: cmd` and `shell: pwsh` run.
  - The GitHub runs above cover only `python`, `pwsh` and `bash`.
- Likely cause: `internal/runner/step.go:725` `shellLookupEnv` replaces only `PATH` (with the host PATH and the GITHUB_PATH entries, #598) and `ComSpec` (#842) with runner values. `PATHEXT` stays from the step env. Then `internal/executor/local.go:345` `findInPath(..., get("PATH"), get("PATHEXT"), ...)` tries only `.XH`. The fix is to take the host `PATHEXT` too, as the runner's WhichUtil does.
- Duplicate check: searched "PATHEXT", "shell lookup PATH", "ComSpec" on both repos. This is the same class as Sathvikar01#598 (step PATH used for the shell lookup) and Sathvikar01#842 (step ComSpec), which are both fixed. PATHEXT was not part of those fixes. Sathvikar01#500 is about FindInPath with explicit paths, not this. No match.

## 2. Job `defaults.run` with `${{ env.X }}` is evaluated again for each step, with the step's `env:` (shell and working-directory) and GITHUB_ENV (working-directory); GitHub evaluates it once from the job env

- OS: both
- Fixture: `xh-min-dfltenv` (also `xh-fuzz1`/`xh-fuzz2` `prec.yml` jobs `dflt` and `dfsh`)

```yaml
jobs:
  dflt:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    env:
      WD: .
      SH: bash
    defaults:
      run:
        working-directory: ${{ env.WD }}
        shell: ${{ env.SH }}
    steps:
      - run: |
          mkdir -p sub
          echo "WD=sub" >> "$GITHUB_ENV"
      - run: echo "DIFF::s2_dir_after_github_env=$(basename "$PWD" | sed 's/^sub$/sub/;t;s/.*/workspace/')"
      - env:
          WD: sub
        run: echo "DIFF::s3_dir_step_env=$(basename "$PWD" | sed 's/^sub$/sub/;t;s/.*/workspace/')"
      - id: py
        continue-on-error: true
        env:
          SH: python
        run: print("DIFF::s4_shell=python")
      - run: echo "DIFF::s4_outcome=${{ steps.py.outcome }}"
```

- Steps: `python harness/difftest.py all xh-min-dfltenv`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47741763955): `s2_dir_after_github_env=workspace`, `s3_dir_step_env=workspace`, and `s4_outcome=failure`. The `print(...)` step runs in bash and exits 2. The job defaults use the job env at job start. A later GITHUB_ENV write and the step's own `env:` do not change them.
- Actual (lci, Windows and WSL): `s2_dir_after_github_env=sub`, `s3_dir_step_env=sub`, `s4_shell=python`, `s4_outcome=success`.
  - The shell default follows the step `env:`, but not GITHUB_ENV. In `xh-fuzz2` `dfsh`, a GITHUB_ENV `SH=bash` leaves python, as on GitHub.
  - The working-directory default follows both.
  - Runs: `xh-fuzz2` https://github.com/sankalphs/lci-difftest/actions/runs/47741716347 (`dwd2`, `dwd3`, `dsh_out`).
- Impact: a step that sets a variable that the job defaults also read runs in another directory or another shell than on GitHub. This also happens with a GITHUB_ENV write of that variable. The same step can pass in lci and fail on GitHub, or the reverse.
- Likely cause:
  - `internal/runner/step.go:790` `workingDir` interpolates `lr.j.Defaults.WorkingDirectory` (and the workflow default) per step, with the step context `c`. That context holds the step env and the GITHUB_ENV values.
  - `internal/planner/steps.go:318` `resolveShell` interpolates `j.Defaults.Shell` with the step's context, which holds the step env.
  - GitHub evaluates `jobs.<id>.defaults.run` once, when the job starts, with the job-level contexts.
- Duplicate check: searched "defaults working-directory env" and "defaults.run env" on both repos: no match.
  - The code comments cite Sathvikar01#406 (matrix expression in the default shell, per leg), #636 (run-time values deferred) and #208 (an empty step working-directory falls back to the default). None of them asks for the step `env:` or GITHUB_ENV, so this does not reverse a fix.
  - No ADR covers it (ADR 0117 covers only the deferred run-time shell). `findings/m.md` (`m-avail`) checked only that `defaults.run` with `env` loads.
  - #35 (job `defaults.run` merge) and #89 (an empty working-directory expression uses the default) are other causes.

## 3. A whole `env:` given as one expression (`env: ${{ matrix.cfg }}`, `env: ${{ fromJSON(...) }}`) sets nothing at step and job level, with no error; at workflow level lci refuses the file. GitHub sets the variables

- OS: both
- Fixtures: `xh-min-envexpr` (step, job, matrix) and `xh-min-envexpr-wf` (workflow). Also `xh-load1` `stepenvexpr`, `jobenvexpr`, `wfenvexpr`.

```yaml
# xh-min-envexpr
jobs:
  envexpr:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    env: ${{ fromJSON('{"JOB_A":"ja"}') }}
    steps:
      - shell: bash
        env: ${{ fromJSON('{"STEP_A":"sa"}') }}
        run: |
          echo "DIFF::job_a=${JOB_A-unset}"
          echo "DIFF::step_a=${STEP_A-unset}"
          echo "DIFF::ctx_job_a=${{ env.JOB_A }}"
          echo "DIFF::ctx_step_a=${{ env.STEP_A }}"
  matrixenv:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        cfg: [{ MODE: fast, LEVEL: '2' }]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env: ${{ matrix.cfg }}
        run: echo "DIFF::matrix_env=${MODE-unset}/${LEVEL-unset}"
# xh-min-envexpr-wf: workflow-level  env: ${{ fromJSON('{"WF_A":"wa"}') }}, one step that prints $WF_A
```

- Steps: `python harness/difftest.py all xh-min-envexpr xh-min-envexpr-wf`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47741769276 and https://github.com/sankalphs/lci-difftest/actions/runs/47741774993):
  - `job_a=ja`, `step_a=sa`, `ctx_job_a=ja`, `ctx_step_a=sa`, `matrix_env=fast/2`.
  - With the workflow-level form, the job runs and `wf_a=wa`.
  - GitHub's schema lets a whole `env` mapping be an expression that gives an object (the `${{ matrix.<obj> }}` pattern).
- Actual (lci, Windows and WSL):
  - `job_a=unset`, `step_a=unset`, `ctx_job_a=`, `ctx_step_a=`, `matrix_env=unset/unset`. The steps pass, with no warning.
  - With the workflow-level form, exit 2, `config.workflow_invalid`: `envexprwf.yml:3: cannot unmarshal !!str `${{ fro...` into map[string]string`. With #49, every other workflow stops too.
  - (The `matrixenv` leg names differ only by #38.)
- Impact: a workflow that passes env sets through the matrix (`env: ${{ matrix.env }}`) runs in lci without those variables. Tests can then pass or fail for the wrong reason, and nothing tells the user. With the workflow-level form, lci refuses to run anything.
- Likely cause:
  - `internal/act/model/workflow.go:375` `environment()` decodes only a `yaml.MappingNode`. For a scalar it returns an empty map. `Job.Environment()` (`:386`) and `Step.Environment()` (`:601`) use it, through `internal/workflow/load.go:543` and `:633`.
  - The workflow `Env map[string]string` (`internal/act/model/workflow.go:26`) fails to unmarshal a scalar, and the load refuses the file.
  - A fix keeps the expression and evaluates it at run time (job env with the job contexts, step env with the step contexts). It must refuse a non-object result.
- Duplicate check: searched "env expression mapping", "env fromJSON", "env: ${{", "env as expression" on both repos: no match. #105 covers expressions in env keys, not a whole-map expression. Sathvikar01#169 (an array from an expression in a step env value) is about values.

## 4. Composite action `outputs.*.value` sees GITHUB_ENV writes made inside the composite; GitHub evaluates them with the env as it was when the composite started

- OS: both
- Fixture: `xh-min-compout` (first seen in `xh-fuzz2` `prec.yml` marker `comp_out`)

```yaml
# .github/actions/co/action.yml
outputs:
  from_github_env: { description: d, value: "${{ env.CG }}" }
  from_caller_step_env: { description: d, value: "${{ env.CS }}" }
  from_job_env: { description: d, value: "${{ env.JE }}" }
  from_earlier_github_env: { description: d, value: "${{ env.EG }}" }
  from_inner_step_env: { description: d, value: "${{ env.IS }}" }
  inner_overrides_job: { description: d, value: "${{ env.JE2 }}" }
runs:
  using: composite
  steps:
    - shell: bash
      env: { IS: inner }
      run: |
        echo "CG=c1" >> "$GITHUB_ENV"
        echo "JE2=ge" >> "$GITHUB_ENV"
    - shell: bash
      run: echo "DIFF::inner_ctx_cg=${{ env.CG }}"
# workflow: job env JE=job, JE2=job; step 1 writes EG=early to GITHUB_ENV; step 2 uses ./.github/actions/co
# with env CS=caller (after actions/checkout); step 3 prints each output as [value] and ${{ env.CG }}.
```

- Steps: `python harness/difftest.py all xh-min-compout`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47741959125): `from_github_env=[]` and `inner_overrides_job=[job]`. The other outputs are `[caller]`, `[job]`, `[early]` and `[]` (an inner step's `env:` is not visible). Inside the composite, `inner_ctx_cg=c1`. After the composite, `${{ env.CG }}` is `c1`.
- Actual (lci, Windows and WSL): `from_github_env=[c1]`, `inner_overrides_job=[ge]`. The other values match.
- Impact: low to medium. A composite that writes a value to GITHUB_ENV and also returns it through `outputs: value: ${{ env.X }}` gets the value in lci. On GitHub it gets an empty value, or the older value. A workflow that works in lci can give an empty output on GitHub.
- Likely cause: `internal/runner/action.go:332-333` sets `oc.Env = lr.envNow().context()` (the env after the inner steps) to evaluate `a.Outputs`. GitHub uses the env context of the composite step, which it froze before the inner steps ran: the caller env plus the step `env:`.
- Duplicate check: searched "composite outputs env" and "composite output GITHUB_ENV" on both repos: no match. Sathvikar01#191 (composite JS post condition scope) is different.

## 5. (low, note for #58) Runner variables that lci does not set can be set by the user through `env:` or GITHUB_ENV; on GitHub the runner value wins

- OS: both
- Fixture: `xh-fuzz1` `rsv.yml` (`rj_safe`, `rs_safe`, `rg_safe`) and `rsvw-safe.yml`. Run https://github.com/sankalphs/lci-difftest/actions/runs/47740145665 and https://github.com/sankalphs/lci-difftest/actions/runs/47740145690.
- Each name gets the value `xhuser` at workflow, job, step or GITHUB_ENV level. On GitHub the process sees the runner value. In lci it sees `xhuser`:
  - `GITHUB_HEAD_REF` and `GITHUB_BASE_REF` on push (GitHub empty, #58).
  - `GITHUB_ACTION_REPOSITORY` and `GITHUB_ACTION_REF` in run steps (GitHub empty).
  - `GITHUB_RETENTION_DAYS`.
  - `GITHUB_ACTOR`, `GITHUB_TRIGGERING_ACTOR`, `GITHUB_ACTOR_ID`, `GITHUB_REPOSITORY_ID`, `GITHUB_REPOSITORY_OWNER_ID` (ADR 0032/0085: not set without `--hosted`).
  - `ACTIONS_ORCHESTRATION_ID`.
  - All names that lci sets in `runnerVars` match GitHub: the user value loses for `GITHUB_SHA`, `GITHUB_REF`, `GITHUB_WORKSPACE`, `RUNNER_TEMP` and the others. The user value wins for `CI`, `GITHUB_TOKEN`, `GITHUB_ACTION_PATH` (run step), `RUNNER_DEBUG`, `ImageOS`, `GITHUB_XHFOO`, `RUNNER_XHFOO`, `INPUT_*`, `STATE_*` and the `ACTIONS_*` URLs and tokens, on both sides.
- This is a side effect of known gaps (#58, ADR 0032/0085), not a new cause. A fix for #58 that sets these to `""` also makes the user value lose. Suggest a comment on #58, not a new issue.

## Checked and matching (no finding)

- Precedence (15 combinations of workflow/job/GITHUB_ENV/step, `xh-fuzz2`):
  - The process env and `${{ env.X }}` match in the same step, the next step, the step `env:` (siblings not visible, `SREF=""`), `if:` (sees the step's own `env:` over GITHUB_ENV on both: `if_GS_s`, `if_WJGS_s` ran) and step `name:` (all step names equal; compared for the ubuntu-latest legs only, the windows-latest names were not compared).
  - They also match in `with:` (sees the step env), `working-directory` and `continue-on-error`/`timeout-minutes` from the step's own `env:` (visible on both), and job `outputs` (GITHUB_ENV value at job end).
  - Inside a composite: inputs, the caller step env, the inner step env, and GITHUB_ENV between inner steps (a GITHUB_ENV write in a composite does not override the caller's step `env:` inside the composite, on both). After the composite, values match.
  - JS main and post: the post sees GITHUB_ENV and GITHUB_PATH writes made after the main, on both.
- GITHUB_ENV syntax (31 jobs):
  - `H <<EOF` and `H =v` make a variable named `H ` (with the space), on both.
  - Delimiter with a trailing space, CRLF heredocs, a heredoc as the last line without LF, nested and two heredocs, `<<` vs `=` order, Unicode delimiter, a lone CR in a value, and a duplicate name.
  - Errors (no `=`, empty name, unclosed heredoc, empty delimiter, a whitespace-only line, a bad line after a good one): the step fails and earlier entries apply, on both.
- Values (50, at three levels, with python/bash/pwsh/cmd readers): empty, spaces, `=`, newlines, `%PATH%`, `!PATH!`, `$HOME`, backticks, backslashes, tabs, Unicode, emoji, DEL, `~`, `null`, `true`. cmd does not expand `%...%` inside values on either side.
- Big values: GITHUB_ENV values of 8191 to 65536 chars run on both. 140000 chars fails the Linux job on both (E2BIG); Windows runs. A 33000-char step env value and a 2000-char name also match.
- Empty and unset:
  - `X: ''`, `X: ~`, `X:`, `null`, `${{ null }}`, `${{ fromJSON('null') }}`, GITHUB_ENV `X=` and an empty heredoc: all give a set, empty variable (bash `${X+set}`=set, pwsh `Test-Path` True) and `""` in `${{ env.X }}`, on both.
  - cmd `if defined` is false for the empty YAML step-env forms, on both. cmd was not read after a GITHUB_ENV `X=` write: the `unsetcmd` job has no GITHUB_ENV step.
  - A job env `X: ~` over a workflow `X` gives empty.
- Names: `-`, `.`, a leading digit, `_`, Unicode, a space, `+`, `:`, `@`, `/`, and 250-char names in step env and GITHUB_ENV, in python, bash, pwsh and cmd children. Case pairs across levels (`xhn_c1` job vs `XHN_C1` step and so on) match on both OSes.
- Reserved names in the `phome`, `ppath`, `pcomspec`, `pfile` groups (PATH, HOME, TEMP, GITHUB_ENV, GITHUB_OUTPUT, NODE_OPTIONS and others) at every level: same classes. A user `GITHUB_OUTPUT` from GITHUB_ENV loses to the runner value on both. `NODE_OPTIONS` in GITHUB_ENV is dropped on both.
- GITHUB_PATH:
  - The order matches for entries from one step and from several steps, a repeated entry (moves to the front) and a relative entry.
  - It also matches for a nonexistent dir, `xhp sp`, a trailing-space entry, a whitespace-only line, CRLF, a lone CR, case duplicates, a trailing separator, `;` inside an entry, and the last line without LF. The full list of `xhp` entries is equal on both sides; it is compared as a hash (`r4_xhp`), so the details are not listed here.
  - It also matches with step `env: PATH` and `Path`, job `env: PATH`, GITHUB_ENV `PATH=` plus entries, the next job (no entries), composite (inner and after), JS post, and `${{ env.PATH }}` (null).
- Load (`xh-load1`, 36 files): GitHub and lci refuse the same 25 files. The refused cases are:
  - `env` in workflow/job env, job `if`, `runs-on`, `concurrency` and job `name`.
  - `runner`/`job`/`matrix`/`steps` contexts in workflow/job env.
  - Case-duplicate keys, an empty key, non-scalar values, `env: ~`/`[]`/`''`, workflow `defaults` with an expression, and a step `env: ~`.
  - Both accept the space, `=`, `-`, tab and 1000-char keys, and `env: {}`. The mismatches are the three finding 3 files.

## Ruled out (not reported)

- Windows `tp_HOME`, `tp_SHELL` set in lci and unset on GitHub; Linux `PSModulePath` set on GitHub and unset in lci: these come from the host environment.
- `rmix`: GITHUB_ENV `Path=`/`home=` give the key spelling `PATH`/`HOME` in lci and `Path`/`home` on GitHub. The harness starts lci from Git Bash, whose environment has `PATH` and `HOME` in upper case (checked; the registry spelling is `Path`). A name that differs only in case keeps the first spelling on Windows, so this comes from the host environment. The other mixed-case names match.
- `*_n` (PATH entry counts) and `LCI_RUN_ID`: host PATH length; lci's own variable.
- Round 1 `prec`/`comppath` diffs: my fixture had no `actions/checkout`, so the local actions failed on GitHub. Fixed in `xh-fuzz2`.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| xh-fuzz1 | diffs: findings 1, 2, 5; host env; round-1 checkout bug | diffs: findings 2, 5; host env; checkout bug | 47740145665 (rsv), 47740145586 (prec), 47740145623 (path), 47740145709 (vals), 47740145771 (unset), 47740145583 (names), 47740145455 (big), rsvw-*: 47740145690, 47740145545, 47740145628, 47740145555, 47740145656, 47740145557 |
| xh-load1 (36 files, per file) | 33 of 36 same; 3 differ (finding 3: `stepenvexpr`, `jobenvexpr`, `wfenvexpr`) | lci refuses the whole run (#49); per file same as Windows | per file in `out/xh-load1/files-gh.json` |
| xh-fuzz2 | diffs: findings 2, 4 | diffs: findings 2, 4 | 47741716347 (prec), 47741716330 (path) |
| xh-min-pathext | diffs (finding 1) | MATCH | 47741758145 |
| xh-min-dfltenv | diffs (finding 2) | diffs (finding 2) | 47741763955 |
| xh-min-envexpr | diffs (finding 3) | diffs (finding 3) | 47741769276 |
| xh-min-envexpr-wf | lci refuses (finding 3) | lci refuses | 47741774993 |
| xh-min-compout | diffs (finding 4) | diffs (finding 4) | 47741959125 |
