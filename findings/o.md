# Findings, prefix o (workflow commands, problem matchers, status functions)

lci versions: Windows `lci 0.0.0-dev+1bd0c06`, WSL `lci 0.0.0-20261206102113-bfbcbe4062fd` (same tree).

Annotation compare: the harness does not compare annotations. `findings/o_annot_cmp.py <fixture>` pulls
`gh api repos/sankalphs/lci-difftest/check-runs/<job id>/annotations` and diffs them against
`annotations` in lci's `result.json` (`<work>/.git/lci/runs/*/result.json`). Output: `out/<fixture>/annotations.md`.
GitHub's "Process completed with exit code" annotation is filtered out.

## 1. Problem matchers (`::add-matcher::`) are ignored: no annotations from custom matchers or from setup-python/setup-node/setup-go

- OS: both
- Minimal workflow (`fixtures/o-min-matcher`, matcher file `.github/m/m.json`):

```yaml
# .github/m/m.json
# {"problemMatcher":[{"owner":"chk","pattern":[{"regexp":"^CHK (.+):(\\d+):(\\d+): (error|warning): (.+)$",
#   "file":1,"line":2,"column":3,"severity":4,"message":5}]}]}
on: push
jobs:
  m:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - run: echo "::add-matcher::.github/m/m.json"
      - run: |
          echo "CHK src/calc.py:6:5: error: sub adds instead of subtracts"
```

- Reproduce: `python harness/difftest.py all o-min-matcher`, then `python findings/o_annot_cmp.py o-min-matcher`.
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47665791014; also o-match run https://github.com/sankalphs/lci-difftest/actions/runs/47663710305):
  annotation `error` "sub adds instead of subtracts" at `src/calc.py` line 6 col 5. In o-match, GitHub also made:
  - custom multi-line matcher with `loop: true` and matcher-level `severity: warning`: one warning per loop line (`src/calc.py` L1, L5);
  - `fromPath` (capture group): `sub/lib.c`, `error`, "bad thing";
  - after `::remove-matcher owner=single::` the `single` owner stops, `multi` still matches;
  - setup-python matcher: `error` "planted negative input" at `src/bug.py:3` from a traceback;
  - setup-go matcher: `error` "fmt.Printf format %d has arg name of wrong type string" from `go vet`;
  - setup-node `tsc` matcher: `error` "Type 'string' is not assignable to type 'number'." from `tsc --pretty false`.
  The go-vet and tsc annotations have no file on GitHub (the paths are relative to the working-directory, which the
  runner did not resolve). The Rust job (`dtolnay/rust-toolchain`) fired no matcher on GitHub.
- Actual (lci, Windows and WSL): `result.annotations` is empty for all these jobs. The `::add-matcher::` line is only logged.
  Step and job results match GitHub (a matched `error` does not fail the step on either side).
- Likely cause: there is no matcher engine. `internal/runner/output.go:400` lists `add-matcher`/`remove-matcher` only as
  runner command names (for the stop token check); `workflowCommands` (`output.go:406`) does not handle them, and the
  setup-* shims register no matchers. No ADR mentions problem matchers (`grep -ri matcher docs/` is empty).
- Duplicates: `gh issue list --search "matcher"`, `"add-matcher"`, `"problem matcher"` on sankalphs/lci and
  Sathvikar01/lci: no match.

## 2. A refused `::stop-commands::` token (empty or `pause-logging`): GitHub drops the rest of the step's output; lci keeps logging and processing it

- OS: both
- Minimal workflow (`fixtures/o-min-stop-empty`):

```yaml
on: push
jobs:
  stop:
    strategy:
      fail-fast: false
      matrix: { os: [ubuntu-latest, windows-latest], tok: [none, pause-logging] }
    runs-on: ${{ matrix.os }}
    defaults: { run: { shell: bash } }
    steps:
      - id: s1
        continue-on-error: true
        run: |
          echo "::stop-commands::${{ matrix.tok != 'none' && matrix.tok || '' }}"
          echo "plain line after"
          echo "x=1" >> "$GITHUB_OUTPUT"
          echo "::set-output name=y::1"
          touch "$RUNNER_TEMP/after-mark"
      - if: always()
        run: |
          test -f "$RUNNER_TEMP/after-mark" && m=yes || m=no
          echo "DIFF::r=${{ steps.s1.outcome }}/x=${{ steps.s1.outputs.x }}/y=${{ steps.s1.outputs.y }}/ran_after=$m"
```

- Reproduce: `python harness/difftest.py all o-min-stop-empty`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47665620335): `DIFF::r=failure/x=1/y=/ran_after=yes`
  on all 4 legs. The script runs to the end (file command and `touch` work), but the step log has only the
  `##[error]You cannot use a endToken ...` line: "plain line after" is not logged and `::set-output name=y` is not processed.
  There is no "Unable to process command" line. The error is an `error` annotation. The next step processes commands again
  (o-annot `stop-empty`: `::warning::next step` and `set-output y=2` work).
- Actual (lci): `DIFF::r=failure/x=1/y=1/ran_after=yes`. The log has `##[error]Unable to process command '::stop-commands::' successfully.`,
  the endToken error, then `plain line after`. Later commands in the step still run (`y=1`; in o-annot a later
  `::warning::after empty stop` became an annotation). No `error` annotation for the refused token.
- Likely cause: `internal/runner/output.go:340-347` (`case "stop-commands"`) calls `commandFailed` and returns; it does not
  stop the output of the step. Guess, not checked in the runner source: the runner's validation exception escapes the
  output handler, so the rest of the step's output is lost. The observed behaviour above is the claim.
- Duplicates: searches "stop-commands token", "endToken": none. Related, different: Sathvikar01 #596 (stop state resets
  at each step, closed).

## 3. Annotation commands with an empty message make empty annotations; GitHub makes none

- OS: both
- Minimal workflow (`fixtures/o-min-empty-annot`):

```yaml
on: push
jobs:
  empty:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    defaults: { run: { shell: bash } }
    steps:
      - run: |
          echo "::notice::"
          echo "::warning title=t1::"
          echo "::error file=a.py,line=1::"
          echo "::warning:: "
          echo "::notice::kept"
```

- Reproduce: `python harness/difftest.py all o-min-empty-annot`, then `python findings/o_annot_cmp.py o-min-empty-annot`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47665625436): 1 annotation (`notice` "kept").
  The four empty commands make no annotation and no log line (o-annot `cmds` log: nothing between
  `##[error]escaped title and file` and the next notice).
- Actual (lci): 5 annotations: `notice ''`, `warning '' title t1`, `error '' a.py:1`, `warning ' '`, `notice kept`.
  The raw command lines stay in the log.
- Likely cause: `internal/runner/output.go:355-368` annotates every parsed command; `parseAnnotation`
  (`internal/runner/annotation.go:90`) has no check for an empty or blank message.
- Duplicates: searches "empty message annotation", "annotation empty": none. Related: Sathvikar01 #148 (trailing
  spaces, closed).

## 4. Runner-made annotations are missing: command errors, deprecation warnings, step-summary limit, fail-fast cancel (minor)

- OS: both
- Minimal workflow (`fixtures/o-min-cmd-annot`):

```yaml
on: push
jobs:
  c:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    defaults: { run: { shell: bash } }
    steps:
      - run: echo "::set-output name=a::1"
      - id: se
        continue-on-error: true
        run: echo "::set-env name=FOO::bar"
      - run: python -c "import os; open(os.environ['GITHUB_STEP_SUMMARY'],'w').write('z'*(1100*1024))"
```

- Reproduce: `python harness/difftest.py all o-min-cmd-annot`, then `python findings/o_annot_cmp.py o-min-cmd-annot`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47665633994): 4 annotations:
  `warning` "The `set-output` command is deprecated ...", `error` "Unable to process command '::set-env name=FOO::bar' successfully.",
  `error` "The `set-env` command is disabled ...", `error` "$GITHUB_STEP_SUMMARY upload aborted, supports content up to a size of 1024k, got 1100k. For more information see: ...".
  Also seen elsewhere: `save-state` deprecation warning (o-annot), the endToken error (finding 2), and on a fail-fast
  cancelled leg `error` "The strategy configuration was canceled because "ffl.ubuntu-latest_fail" failed" plus
  `error` "The operation was canceled." (o-ff, https://github.com/sankalphs/lci-difftest/actions/runs/47663720598).
- Actual (lci): 0 annotations. The set-env lines are in the log only. No deprecation line at all. The summary line is
  `##[warning]$GITHUB_STEP_SUMMARY upload aborted, ... got 1100k.` (level warning, not error; no "For more information" suffix).
  Step and job results match GitHub.
- Likely cause: `internal/runner/output.go:492` `commandFailed` writes log lines only; `set-output`/`save-state`
  (`output.go:326-339`) emit no deprecation warning; `internal/runner/step.go:602` uses `##[warning]` and adds no annotation.
- Same class: GitHub's `error` "Process completed with exit code N" annotation on a failed step; lci has none
  (`o_annot_cmp.py` filters it out).
- Possibly design: lci's `Annotation` doc comment (`annotation.go:68`) and Sathvikar01 #70 scope annotations to the
  `::error/::warning/::notice` commands. The orchestrator decides. The step-summary part is outside the brief (the job
  result does not differ); it is listed for completeness.
- Duplicates: searches "deprecated set-output", "set-env disabled annotation", "command error annotation",
  "summary upload aborted": none. Related: Sathvikar01 #63 (step summary upload limit, closed; chose a warning),
  #365 (legacy commands in annotations, closed).

## Checked, matches GitHub

- Annotation properties: `file`, `line`, `endLine`, `col`, `endColumn`, `title`; `%0A`/`%25`/`%2C`/`%3A` escapes in data
  and properties; reversed ranges; non-numeric line; absolute workspace path; unknown and upper-case property keys;
  upper-case command name; leading spaces; space before a key; `##[warning]`/`##[error]` legacy form; commands on stderr;
  a command on the second line of one `printf`; 10-per-level-per-step limit (12 notices, 12 warnings).
- `::stop-commands::<token>` with a wrong resume token and the right one; `::set-output` while stopped is ignored.
- `::set-output` with `%0A`, extra properties; `::set-env`/`::add-path` with `ACTIONS_ALLOW_UNSECURE_COMMANDS=true`
  (multi-line value, PATH), refused with `yes` and unset.
- Status functions: `success()`, `failure()`, `always()`, `cancelled()`, `!cancelled()`, `failure() || true`,
  `false || failure()`, implicit `success()` with `steps.x.conclusion`, step `continue-on-error` (literal and expression),
  `steps.x.outcome/conclusion` of failed, continue-on-error and skipped steps, `job.status`.
- Job `if:` over `needs` chains: skipped parent with `always()`, `failure()`, `cancelled()`, `!cancelled()`, transitive
  failure skips a default-`success()` job even when direct needs succeeded, `contains(needs.*.result, ...)`.
  Skipped matrix jobs were compared by hand (the harness drops GitHub skipped jobs as `os: other`): same set on both.
- `fail-fast: true` (`--parallel 4`): sibling leg cancelled, its `if: cancelled()`/`always()` steps run with
  `job.status=cancelled`, `failure()`/`!cancelled()` steps skip; `needs.<matrix>.result` is `failure`; a dependent with
  default `if` and `cancelled()` skips; `failure()` runs; job-level `continue-on-error` leg does not cancel siblings.
- GITHUB_STEP_SUMMARY: empty, markdown, exactly 1 MiB (accepted on both), over 1 MiB (aborted on both); the job result
  never changes.

Marker values (GitHub = lci): `ffl/ffw slow`: `c_slow=ran`, `a_slow=cancelled`; `after-l ffl=failure`; `steps`:
`a_oc=failure/success`, `c_oc=failure/success/failure`, `d_oc=skipped/skipped/failure`, `skip_oc=/`, `s18=failure`;
`jc=skipped`, `jd=failure`, `jh=failure`, `jf=skipped`.

Not covered here: `needs` on a single job that ends `cancelled` (timeout fixtures c-timeout, j-job-timeout cover it);
a workflow command inside a longer multi-line value (only the two-line `printf` case).

## Ruled out

- `failing exit codes GitHub=[] lci=[1]` on steps failed by a command (set-env, refused stop token): harness noise, as d.md:155.
- `o-status` `ja (windows-latest)` cancelled on GitHub: default `fail-fast` across OS legs in my fixture (the Ubuntu leg failed
  first). lci runs one OS per host. Not a bug.
- `o-match` `rust`: `dtolnay/rust-toolchain` skipped (`skip:unknown-action`, remote actions design). Build fails on both.
- "Node.js 20 is deprecated" annotations: GitHub-hosted runner notice (see #62).
- Log presentation: lci logs `::group::`/`::endgroup::`/`::echo::`/`::debug::` lines raw; GitHub renders groups and
  hides them. Presentation only.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| o-annot | 3 diffs (finding 2 + exit-code noise); annotations: findings 2, 3, 4 | same | 47663705680 |
| o-match | MATCH; annotations: finding 1 | 1 diff (dtolnay skipped, design); annotations: finding 1 | 47663710305 |
| o-status | 7 diffs (cross-OS fail-fast, skipped-job harness gap: all checked equal) | 6 diffs (skipped-job harness gap) | 47663715860 |
| o-ff | MATCH; annotations: finding 4 | MATCH; annotations: finding 4 | 47663720598 |
| o-summary | MATCH; annotations: finding 4 | MATCH; annotations: finding 4 | 47663725670 |
| o-min-stop-empty | 4 diffs (finding 2) | 4 diffs (finding 2) | 47665620335 |
| o-min-empty-annot | MATCH; annotations: finding 3 | MATCH; annotations: finding 3 | 47665625436 |
| o-min-cmd-annot | 1 diff (exit-code noise); annotations: finding 4 | same | 47665633994 |
| o-min-matcher | MATCH; annotations: finding 1 | MATCH; annotations: finding 1 | 47665791014 |
