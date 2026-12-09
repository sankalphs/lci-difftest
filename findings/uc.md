# UC: environment variable name semantics (mostly Windows)

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci` 5b2d0a9. Harness `python harness/difftest.py all <fixture>`,
`lci_args: ["--parallel", "1"]`. Source lines are from commit 5b2d0a9 (`git show 5b2d0a9:<file>`),
the tested build; main (d3dfd14b) is noted where it differs.

Method: fixtures print `DIFF::` markers from bash, pwsh, powershell 5.1, cmd, python and node. They print
only the variables under test: exact name spellings (`tools/names.sh|ps1|js` list every variable whose name is
equal without case), short user values, or classes (`user`, `empty`, `other`, `unset`). User paths are never
printed. `findings/xh.md` (XH) already covered values, precedence in one case, big values, odd names and
GITHUB_PATH contents; this round looks at name spelling, case collisions, the shell lookup and Windows-only names.

## 1. (Windows) Composite action: a caller step env: name that differs only in case from a job/workflow/GITHUB_ENV name wins in lci; GitHub keeps the older value

- OS: windows (Linux names are distinct: MATCH).
- Severity: low.
- Minimal fixture: `fixtures/uc-min-compcase` (branch fx/uc-min-compcase), GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48210597622. First seen in `uc-case` `dup.yml/composite`
  (run https://github.com/sankalphs/lci-difftest/actions/runs/48210153483).

```yaml
# .github/actions/rd/action.yml (composite): one bash step that prints the spelling and value of every
# variable named uca/ucb/ucg/ucw/ucn in any case, and ${{ env.uca }}|${{ env.ucb }}|${{ env.ucg }}|...
env:
  UCW: wf
jobs:
  cc:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    env: { UCA: job, ucb: job }
    steps:
      - uses: actions/checkout@v4
      - run: echo "UCG=ge" >> "$GITHUB_ENV"
        shell: bash
      - { uses: ./.github/actions/rd, with: { tag: c1 }, env: { uca: step } }   # lower over job UCA
      - { uses: ./.github/actions/rd, with: { tag: c2 }, env: { UCB: step } }   # upper over job ucb
      - { uses: ./.github/actions/rd, with: { tag: c3 }, env: { UCA: step } }   # same case (control)
      - { uses: ./.github/actions/rd, with: { tag: c4 }, env: { ucg: step } }   # over GITHUB_ENV UCG
      - { uses: ./.github/actions/rd, with: { tag: c5 }, env: { ucw: step } }   # over workflow UCW
      - { uses: ./.github/actions/rd, with: { tag: c6 }, env: { ucn: step } }   # new name (control)
      - name: run step (control)
        shell: bash
        env: { uca: step, UCB: step, ucg: step, ucw: step }
        run: bash tools/names.sh r1 uca ucb ucg ucw
```

- Steps: `python harness/difftest.py all uc-min-compcase`.
- Expected (GitHub, windows-latest): inside the composite the caller's case-variant value is not seen.
  - Process and `${{ env }}`: `c1_uca=UCA:job`, `c2_ucb=ucb:job`, `c4_ucg=UCG:ge`, `c5_ucw=UCW:wf`.
  - The `*_expr` markers are all `job|job|ge|wf|`.
  - Controls: same case `c3_uca=UCA:step`; new name `c6_ucn=ucn:step`.
  - A run step with the same `env:` gets `step` for all four (`r1_*`).
  - A local node action with `env: {ucj: step}` over job `UCJ` also gets `UCJ:step` (`uc-case` `nd1_ucj`).
- Actual (lci, Windows): `c1_uca=UCA:step`, `c2_ucb=ucb:step`, `c4_ucg=UCG:step`, `c5_ucw=UCW:step`.
  - `c1_expr=step|job|ge|wf|` (and the same pattern for c2, c4, c5).
  - Controls and the run step match GitHub.
- Bound (`fixtures/uc-min-compcase2`, run https://github.com/sankalphs/lci-difftest/actions/runs/48211580057):
  - The rule covers the `env:` of a step that calls a composite action, also a nested call. A composite `outer`
    calls `./.github/actions/in2` with `env: {uca: mid}` over job `UCA: job`. GitHub gives `n2_uca=UCA:job` and
    `n2_expr=job`; lci gives `UCA:mid` and `mid`.
  - An inner run step's own `env: {uca: inner}` wins on both (`n1_uca=UCA:inner`; the next inner step gives `UCA:job`).
    So the Sathvikar01/lci#625 inner-step rule matches GitHub; only the caller-step layer differs.
- Impact: low. A composite action called with a step `env:` name in another case than the job, workflow or
  GITHUB_ENV name sees another value in lci than on GitHub. Both the process and `${{ env.X }}` are affected.
  - Spelling stays the same on both sides (the first spelling). Only the value differs.
- Likely cause: `internal/runner/action.go:113` (5b2d0a9; main :156) `envNow` sets the frame env (the caller step
  `env:`) over the leg env with `envMap.set`. The layer is built with `setName` (action.go:176/181 on 5b2d0a9),
  where the newest spelling wins (Sathvikar01/lci#625).
  - GitHub's composite env (Windows) keeps an existing case-insensitive key when the caller step env adds a
    case variant: it only adds new names and same-spelling overrides.
- Duplicate check: searched "composite env case", "composite step env Windows case" on both repos.
  - Sathvikar01/lci#625 (closed) changed the inner/outer composite layers so that the newest spelling wins. It had no
    GitHub evidence, and it is about nested frames, not about caller step env vs job env.
  - #233 and #536 are other composite env bugs. No match.

## 2. (Windows) Shell lookup: a GITHUB_PATH entry in double quotes or with a leading blank is used to find the step's shell; GitHub skips such entries ("command not found")

- OS: windows (Linux: lci does not trim, MATCH).
- Severity: low.
- Minimal fixture: `fixtures/uc-min-pathquote` (branch fx/uc-min-pathquote), GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48210609588. Also `uc-pathlook`
  (run https://github.com/sankalphs/lci-difftest/actions/runs/48210169031).

```yaml
steps:
  - shell: pwsh
    run: |
      $rt = $env:RUNNER_TEMP
      foreach ($d in 'ucpq','ucps','ucpc') { New-Item -ItemType Directory -Force -Path (Join-Path $rt $d) | Out-Null }
      Set-Content "$rt\ucpq\ucq.cmd" '@echo DIFF::pq_ucq=ran' -Encoding ascii
      Set-Content "$rt\ucps\ucs.cmd" '@echo DIFF::pq_ucs=ran' -Encoding ascii
      Set-Content "$rt\ucpc\ucc.cmd" '@echo DIFF::pq_ucc=ran' -Encoding ascii
      Set-Content "$rt\ucpq\python.cmd" '@echo DIFF::pq_python=fake' -Encoding ascii
      Add-Content $env:GITHUB_PATH @(('"' + "$rt\ucpq" + '"'), (' ' + "$rt\ucps"), "$rt\ucpc")
  - { id: c, continue-on-error: true, shell: 'ucc {0}', run: control }
  - { id: q, continue-on-error: true, shell: 'ucq {0}', run: quoted entry }
  - { id: s, continue-on-error: true, shell: 'ucs {0}', run: leading blank entry }
  - { id: py, continue-on-error: true, shell: python, run: 'print("DIFF::pq_python=real")' }
  - if: always()
    shell: bash
    run: echo "DIFF::pq_outcomes=${{ steps.c.outcome }}-${{ steps.q.outcome }}-${{ steps.s.outcome }}-${{ steps.py.outcome }}"
```

- Steps: `python harness/difftest.py all uc-min-pathquote`.
- Expected (GitHub, windows-latest): `pq_outcomes=success-failure-failure-success`.
  - `ucq` and `ucs` fail with `##[error]ucq: command not found` and `##[error]ucs: command not found`.
  - `shell: python` runs the real python: `pq_python=real`.
  - The runner's WhichUtil takes each entry as written. `Directory.Exists("\"C:\...\"")` and
    `Directory.Exists(" C:\...")` are false.
- Actual (lci, Windows): `pq_outcomes=success-success-success-success`, `pq_ucq=ran`, `pq_ucs=ran`.
  - `shell: python` runs the `python.cmd` from the quoted entry: `pq_python=fake`.
- Same in `uc-pathlook`: quoted and leading-blank entries are found by lci and not by GitHub.
  - These forms match: plain, forward slashes, `%TEMP%\x` (found on both), `%RUNNER_TEMP%\x`,
    `%UCPV%\x` (a GITHUB_ENV variable) and `\\?\C:\...` (not found on both).
  - cmd `where` and pwsh `Get-Command` in the step process match too (the process PATH is the same).
- Impact: low. A step can run another program than on GitHub (a false green, or the wrong interpreter). This
  happens when the only copy of the shell, or an earlier copy, is in a quoted or blank-led GITHUB_PATH entry.
- Likely cause: `internal/executor/local.go:477` (5b2d0a9; main :633) `findInPath` does
  `dir = strings.Trim(strings.TrimSpace(dir), "\"")` on Windows ("as its own lookup does", since 028ee163).
  - The runner's WhichUtil does not trim or unquote. A trailing blank still works on GitHub (Win32 drops it, XH).
  - The trim should keep trailing blanks only and drop the quote removal and the leading-blank trim.
- Duplicate check: searched "GITHUB_PATH quoted", "PATH entry quote", "leading space PATH", "WhichUtil quote" on both
  repos: no match. Related lookup fixes: #330 (relative entry), #231 (PATHEXT), #253, Sathvikar01/lci#843 (closed, `%VAR%`
  expansion). This is another case in the same lookup.

## 3. A literal expression env key that repeats another key (UCK1 + "${{ 'UCK1' }}", any case): GitHub refuses the file ("'UCK1' is already defined"); lci runs it green

- OS: both.
- Severity: low (false green for an invalid file).
- Fixture: `fixtures/uc-ckey` (branch fx/uc-ckey). The GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48210161018 has no jobs ("Invalid workflow file").

```yaml
# excerpt: the fixture also has UCK4 (expression key before the literal, other case) and step key UCS2
jobs:
  computed:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    env:
      UCK1: lit
      "${{ 'UCK1' }}": expr      # line 9
      "${{ 'UCK2' }}": expr
      UCK2: lit                  # line 11
      UCK3: lit
      "${{ 'uck3' }}": expr      # line 13: other case
    steps:
      - shell: bash
        env:
          UCS1: lit
          "${{ 'UCS1' }}": expr  # line 24
        run: echo "DIFF::ck=${UCK1-unset}/${UCK2-unset}/${UCK3-unset}"
```

- Steps: `python harness/difftest.py all uc-ckey`.
- Expected (GitHub): the file is refused at startup. The errors are `(Line: 9, Col: 7): 'UCK1' is already defined`,
  `(Line: 11, ...): 'UCK2' is already defined`, `(Line: 13, ...): 'uck3' is already defined`, `'UCK4'`, and
  `(Line: 24, Col: 11): 'UCS1'`, `'UCS2'`.
  - GitHub folds a literal-only expression key at load and compares it, without case, with the other keys.
    This happens in either order.
- Actual (lci, Windows and WSL): exit 0, the job passes. On 5b2d0a9 the expression keys set nothing (#105 was
  fixed after this build): `ck_job=lit/lit/lit/unset/lit/unset`.
- Impact: low. A false green for a file that GitHub cannot run.
  - On main the expression keys are evaluated (#105). By source reading (not run), `DuplicateKey` still skips
    them there, so the run stays green and a later key replaces an earlier one.
- Likely cause: `internal/workflow/load.go:282` (5b2d0a9; main :412) `DuplicateKey` skips every key that contains `${{` (ADR 0087: "a key
  with `${{ }}` is not compared"). The fix: fold literal-only expression keys (as GitHub does at load) before the
  compare. Keys that need run-time contexts are not checked at load (not tested).
- Duplicate check: searched "already defined expression key", "env key expression duplicate" on both repos.
  - #105 (closed) is about evaluating expression keys at all, and #281 is about null keys.
  - #293 (literal expressions not type-checked at load) is the nearest class, but it is about values, not keys.
    No match.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| uc-case | diffs: finding 1 (`composite`) | MATCH | 48210153483 (dup), 48210153494 (runnerlow) |
| uc-ckey | lci runs, GitHub refuses (finding 3) | same | 48210161018 |
| uc-pathlook | diffs: finding 2 (quoted, leading blank) | MATCH | 48210169031 |
| uc-winvars | 2 diffs, ruled out (ps5 empty read, GetTempPath) | 1 diff, ruled out (PSModulePath host env) | 48210176320 |
| uc-eqname | MATCH | MATCH | 48210186183 |
| uc-min-compcase | diffs (finding 1) | MATCH | 48210597622 |
| uc-rlow2 | MATCH | MATCH | 48210603876 |
| uc-min-pathquote | diffs (finding 2) | MATCH | 48210609588 |
| uc-inputcase | MATCH | MATCH | 48210785200 |
| uc-min-compcase2 | diffs (finding 1, nested call) | MATCH | 48211580057 |

## Comment candidates

- none

## Notes

- 5b2d0a9 gives steps the host TEMP. `uc-pathlook` therefore wrote `%TEMP%\ucpe\uce.cmd` on the host; it is deleted.
  On main (per-leg TEMP, ADR 0030), the shell lookup still expands `%TEMP%` in PATH entries with the raw host env
  (`local.go:427` `host := w.environ()`), while the step gets the per-leg TEMP. A `%TEMP%\x` GITHUB_PATH entry would
  then not be found by lci but would be found on GitHub. This is source reading only, not run.
- Not tested: a node action called inside a composite with a case-variant `env:`; a lower-case step `path:` (XH did `Path`), the 32767-char name/value boundary (XH did big values),
  HOME/HOMEDRIVE overrides for Git bash (the host env of the harness has HOME).
- On GitHub Windows, a job `env:` name in lower case for a runner variable (`github_sha`, `runner_temp`,
  `github_repository`) keeps the user spelling with the runner value. So bash `$GITHUB_SHA` is empty and
  `printenv GITHUB_SHA` fails the step. lci does the same (`uc-case` `runnerlow`: GitHub and lci fail `read bash`).
- A step `env: github_output: x` (also `github_env`, `Github_Path`) on Windows breaks the step's file command on
  both. The variable keeps the user spelling with the runner value, so bash `>> "$GITHUB_OUTPUT"` fails. pwsh
  `$env:GITHUB_OUTPUT` still works (`uc-rlow2`: `failure-failure-failure-success` on both).

## Checked and matching

- GITHUB_ENV case pairs (`uc-case` `dupsame`, `duptwo`):
  - `ucfoo=1` then `UCFOO=2` in one file, and `UcBar=3` then `UCBAR=4` in two steps.
  - The first spelling stays with the newest value, in bash, pwsh, powershell 5.1, node and cmd.
  - `toJSON(env)` keeps the first spelling. `${{ env.<any case> }}` gives the value on Windows.
  - Linux keeps two variables. All match.
- Job `UCJ` + step `ucj` (run step and node action): the process gets `UCJ:step` on Windows on both.
  GITHUB_ENV `ucj=ge` after it gives `UCJ:ge`. Step `Ucj: mixed` gives `UCJ:mixed`.
- `${{ env.ucx }}` with only `UCX` set: the value on Windows, `''` on Linux, on both (ADR 0083).
- Lower-case runner names in job env (`ci` → `CI:user` on Windows; `github_sha` etc. keep the runner value with the
  user spelling): match.
- Windows names (`uc-winvars` `presence`): set on both: USERPROFILE, HOMEDRIVE, HOMEPATH, PSModulePath, ComSpec
  (`cmd.exe`), SystemRoot, windir, APPDATA, LOCALAPPDATA, ProgramData, ProgramFiles, `ProgramFiles(x86)` (also in
  cmd `if defined`), CommonProgramFiles, ALLUSERSPROFILE, PUBLIC, USERNAME, COMPUTERNAME, TEMP, TMP, PATHEXT
  (has `.CMD`), OS=`Windows_NT`, PROCESSOR_ARCHITECTURE=`AMD64`, NUMBER_OF_PROCESSORS (digits), SystemDrive=`C:`,
  DriverData.
  - `TEMP == RUNNER_TEMP` is False on both (`uc-min-compcase2`).
  - TMPDIR is unset on both. TEMP equals TMP and is a directory. python `gettempdir()` and node `os.tmpdir()` equal
    TEMP. node `os.homedir()` equals USERPROFILE. USERPROFILE equals HOMEDRIVE+HOMEPATH.
- PSModulePath (`psmod`): a module dir added with GITHUB_ENV `PSModulePath=` (pwsh and powershell 5.1), with a
  step `env: psmodulepath:` (lower case, only that dir; `Get-FileHash` still loads), and with GITHUB_ENV
  `psmodulepath=` (lower case): `Import-Module` works on both, Linux and Windows.
- Empty vs unset (`empties`): GITHUB_ENV `UCE=`, step `env: UCE2: ''`, job `UCE3: ''`, GITHUB_ENV `UCE4=x` then
  `UCE4=`, and unset `UCE5`.
  - cmd `if defined` is false for all of them. node, python, bash and pwsh see the four empty ones as set and
    empty. `${{ env.X == '' }}` is true. Everything matches except one powershell 5.1 read (Ruled out).
- Odd names (`uc-eqname`): step env keys `=UC`, `=Z:`, `UCA=B` are accepted on both.
  - `UCA=B: abv` gives the variable `UCA` = `B=abv`. cmd `%=Z:%` and `%=UC%` read the values.
  - python and node do not list `=` names. pwsh `GetEnvironmentVariable('=UC')` reads it.
  - GITHUB_ENV `=UCG=x` fails the step on both.
- GITHUB_PATH entry forms (`uc-pathlook`), apart from finding 2: plain, forward slashes, `%TEMP%\x`,
  `%RUNNER_TEMP%\x`, `%UCPV%\x` (GITHUB_ENV var), `\\?\` prefix. The shell lookup and the process lookups (cmd
  `where`, pwsh `Get-Command`) match.
- `uc-inputcase` (local node action, run https://github.com/sankalphs/lci-difftest/actions/runs/48210785200):
  - Windows: a step `env: input_foo: env` with `with: foo: with` (or the default) gives one variable `input_foo` with
    the input value. A step `INPUT_FOO: env` gives `INPUT_FOO:with`. A GITHUB_ENV `input_foo=ge` loses to the input.
  - Step `UCZ: step` over job `ucz` gives `ucz:step`.
  - Linux keeps the two names. All match.

## Ruled out

- `em_ps5_UCE2` (powershell 5.1, step `env: UCE2: ''`): GitHub `Test-Path False / GetEnvironmentVariable null`,
  lci `False / ""`.
  - The same reader gives `True / ""` for the GITHUB_ENV `UCE=` and `False / null` for job `UCE3: ''` on both
    sides.
    Likely cause: .NET Framework's GetEnvironmentVariable cannot tell an empty variable from a missing one
    (it reads the last-error value). Not confirmed with another loop order.
  - All the other readers (cmd, pwsh, node, python, bash) see `UCE2` the same on both. This is a reader artifact.
- `wv_gettemppath_eq_temp` (pwsh `[IO.Path]::GetTempPath()` vs TEMP): GitHub False, lci True. GitHub's TEMP is the
  8.3 form (`RUNNER~1`). 5b2d0a9 gives steps the host TEMP (the per-leg TEMP of ADR 0030/#429 is on main only).
  This is host environment.
- Linux `pv_set_PSModulePath`: set on GitHub, unset in WSL: host environment (as XH).
