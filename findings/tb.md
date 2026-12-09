# TB: problem matchers, step summaries, stop-commands/echo/debug, node pre/post (lci 5b2d0a9)

lci `0.0.0-dev+5b2d0a9` on Windows 11 and WSL Ubuntu 26.04. Harness `python harness/difftest.py`, `--parallel 1`,
private `LCI_STATE_DIR`.

## 1. (low) `::stop-commands::` token is not unescaped: lci resumes on `::a%25b::` (GitHub only on `::a%b::`), a `%0A` token resumes, the unescaped token is not masked

- OS: both (Windows and Linux). lci 5b2d0a9; main 4e2d132b has the same code (code read, not run).
- GitHub run (expected): https://github.com/sankalphs/lci-difftest/actions/runs/48250710162 (fixture `tb-stop`).
- Expected (GitHub): the runner unescapes the command data (`%25` -> `%`, `%0A` -> LF; `%0D` -> CR likely too, not
  run) before it uses it as the stop token. Likely code: ActionCommand.TryParseV2 sets `Data` unescaped and
  TryProcessCommand compares the next command name with that token (not checked here; the run markers are the
  evidence). So:
  - `::stop-commands::a%25b`: `::a%25b::` does not resume, `::a%b::` resumes (`s1` = `0y123y4`).
  - `::stop-commands::%25`: `::%25::` does not resume, `::%::` resumes (`s9` = `0y123y4`).
  - `::stop-commands::ab%0Acd`: the token holds a line break, so no command line can resume it (`s5` = `0y1234`).
- Actual (lci, both OSes): the raw text is the token: `::a%25b::`, `::%25::` and `::ab%0Acd::` resume
  (`s1`, `s9`, `s5` = `0y12y3y4`). Commands that GitHub ignores (set-output, add-mask, set-env, ...) run in lci, and
  commands that run on GitHub after `::a%b::` stay off in lci.
- Not escaped forms match: `%3A` and `%2C` stay raw on both (`s2`, `s17`).
- Mask side effect (minimal fixture, case `mask`): GitHub masks the unescaped token of more than 6 characters, so
  `DIFF::plain=tbmask%tok` prints `***`; lci masks only the raw text and prints `tbmask%tok`. (`tbmask%25tok` prints
  `***` on both: on GitHub likely because it also masks the URL-encoded form of a mask, #32; no control case.)
- Confirmed on the minimal fixture, run https://github.com/sankalphs/lci-difftest/actions/runs/48251371884, both OSes:
  `pct` GitHub `0y123y` / lci `0y12y3y`; `nl` GitHub `0y123` / lci `0y12y3`; `plain` GitHub `***` / lci `tbmask%tok`.
- Severity: low (a `%` or an escape in a stop token is rare; a step's commands run or are ignored differently, a mask
  differs), in line with #241, #481.
- Likely cause: `internal/runner/output.go:342` (5b2d0a9, `case "stop-commands"`: `tok := c.msg`, the raw data;
  `c.data()` / `unescapeData` is not used). Same on main 4e2d132b (`output.go:655`, code read). The mask (`o.masker.add(tok)`)
  and the length check use the same raw text.
- Duplicate check: `gh issue list --search "stop-commands token"` / `"stop-commands unescape OR %25"` on
  sankalphs/lci and Sathvikar01/lci: #97, #234, #478-#481 (other token rules), Sathvikar01/lci#596 (state per step).
  No match.

Minimal workflow (`fixtures/tb-min-stopesc`, file `cases.sh` with LF line ends):

```yaml
on: push
jobs:
  stop:
    strategy:
      fail-fast: false
      matrix: {os: [ubuntu-latest, windows-latest], case: [pct, nl, mask]}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - id: c
        shell: bash
        run: bash cases.sh ${{ matrix.case }}
      - shell: bash
        run: echo "DIFF::${{ matrix.case }}=0${{ steps.c.outputs.o0 }}1${{ steps.c.outputs.o1 }}2${{ steps.c.outputs.o2 }}3${{ steps.c.outputs.o3 }}"
```

```bash
o() { printf '%s\n' "::set-output name=o$1::y"; }
case "$1" in
  pct) o 0; printf '%s\n' '::stop-commands::a%25b'; o 1; printf '%s\n' '::a%25b::'; o 2; printf '%s\n' '::a%b::'; o 3 ;;
  nl) o 0; printf '%s\n' '::stop-commands::ab%0Acd'; o 1; printf '%s\n' '::ab%0Acd::'; o 2 ;;
  mask)
    printf '%s\n' '::stop-commands::tbmask%25tok'
    printf '%s\n' '::tbmask%tok::'
    printf '%s\n' '::tbmask%25tok::'
    printf '%s\n' 'DIFF::plain=tbmask%tok'
    printf '%s\n' 'DIFF::raw=tbmask%25tok' ;;
esac
```

Repro: `python harness/difftest.py all tb-min-stopesc` (from `D:\Coding\lci-difftest`).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| tb-stop | finding 1 (s1, s5, s9); 13 other cases MATCH | finding 1 (s1, s5, s9); 13 other cases MATCH | 48250710162 |
| tb-min-stopesc | finding 1 (pct, nl, plain) | finding 1 (pct, nl, plain) | 48251371884 |
| tb-pre | MATCH (steps differ: `Pre` result order, ADR 0114) | MATCH (same) | 48251365065 |
| tb-post | MATCH (exit-code rows are harness noise) | MATCH (exit-code rows are harness noise) | 48250718220 |

## Comment candidates

- None.

## Notes

- All four fixtures ran on GitHub, on Windows lci and on WSL lci (no WSL restart). Free commit memory before the
  local legs: 7066, 5906 MB (run 1); 3798, 7562 MB (run 2). No waits were needed.
- Not run, with the reason:
  - Problem matchers: no fixture. 5b2d0a9 has no matcher engine (#96), so annotations from `::add-matcher::`,
    `loop`, `fromPath`, `defaultSeverity`, same-owner matchers and setup-* matchers are all #96; step outcomes for
    invalid or missing matcher files are #356 (VA, YM covered them). Matchers never change a step outcome on GitHub.
  - Step summaries: no fixture. The GitHub summary content cannot be read through the API, and VA/YC covered the
    lifecycle (append, overwrite, failed/composite/post steps, encodings, CRLF, empty file).
  - Summary over 1 MiB: not run (BRIEF: it hangs the GitHub job). lci warns and passes (`internal/runner/step.go`
    `maxStepSummary`); GitHub reports an error: #99 family.
  - `::echo::`, `::debug::`, a command split over two writes, a command on stderr: not rerun, covered by XJ (#241,
    #308).
  - Local `pre:`: GitHub does not run it (ADR 0043); remote pre/pre-if forms are covered by YS (`ys-life2`), so tb-pre
    tested only input/env timing and the step timeout.

- lci 5b2d0a9 has no problem-matcher engine (#96, closed 2026-12-09, after the build): every matcher annotation
  difference is #96.

## Checked and matching

- tb-stop (16 token cases, one leg per case): `%3A` and `%2C` in the token (raw on both), a trailing blank on the
  token (`tok3 `: resumes on neither `::tok3::` nor `::tok3 ::`), a blank inside (`my tok`) and `x::y` (never resume),
  `k=v,z` (resumes), CRLF after the token, resume line with data (`::tok11:: trailing data`), properties on
  `stop-commands`, `tök15` resumed by `::TÖK15::`, a leading blank in the data (never resumes), `::STOP-COMMANDS::`,
  a second `stop-commands` while stopped (ignored; only the first token resumes).
- tb-post (local node actions, both OSes): a failed post makes the job failed for later posts (`post-if: failure()`
  runs, `success()` skipped); a failed post under step `continue-on-error` keeps the job green and later
  `post-if: success()` posts run; a post under the main step's `timeout-minutes: 1` is stopped at the timeout and
  fails the job (post inherits the step timeout on both; GitHub log: "'Post Run ./.github/actions/dflt' has timed out
  after 1 minutes."); a failed post under job-level `continue-on-error` (job
  `failure`, posts after it run).

- tb-pre (repository node action with `pre`, ref `fx/tb-pre`, both OSes): `with:` and step `env:` reading
  `steps.a.outputs.v`, `env.E1` (from GITHUB_ENV), `env.JV`, `job.status` are evaluated at pre time
  (`||job|success`), again at main time and at post time (`A|e1|job|success`); the pre hook runs under the step's
  `timeout-minutes: 1` and is stopped (GitHub: "... has timed out after 1 minutes."; pre `failure`, all main steps skipped, post runs); a main step skipped after a
  failed step: pre saw `job.status` `success`, post sees `failure`.

## Ruled out

- tb-pre "steps differ": lci lists `Pre ...` results after the main steps (ADR 0114); markers and conclusions match.

- tb-post `failing exit codes GitHub=[] lci=[4]`: GitHub prints no exit-code line for node action posts; harness
  noise (d.md:155).
