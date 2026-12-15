# QH: workflow commands on stdout (parsing corners)

lci: Windows and WSL `lci` = main 138b83f2. `internal/runner/output.go` is the same on e363bbc7 (`git diff --stat 138b83f2 e363bbc7 -- internal/runner/output.go` is empty).
Regression check: a Windows build of 5b2d0a9 (`lci 0.0.0-dev+5b2d0a9d`), run by hand on clones of the fixture branches.

## 1. (main only) (low) A line written up to 200 ms before `::stop-commands::<token>` is logged with the token masked; GitHub masks the token only in later lines

- OS: both (Windows and WSL Linux). lci main 138b83f2. Severity: low (a log line is masked too much; no leak, no change of outputs or outcome).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49442934493 (ubuntu-latest and windows-latest the same).
- Expected (GitHub): the runner masks a stop token of more than 6 characters from the stop line on. A line that the step wrote before the stop line keeps the token:
  `DIFF::s1pre=qhStopTok71` (stdout), `DIFF::s2pre=qhStopTok72` (stderr), `DIFF::s3pre=qhStopTok73` (50 ms before the stop),
  `DIFF::s6pre=qhStopTok76` (legacy `##[stop-commands]`). Lines after the stop are `***` (`s1post`, `s7later`).
- Actual (lci main, Windows and WSL): `DIFF::s1pre=***`, `DIFF::s2pre=***`, `DIFF::s3pre=***`, `DIFF::s6pre=***`. With 1 s between the
  line and the stop (`s5pre`), lci logs the token, as GitHub does. The `::add-mask::` control (`s4pre` raw, `s4post` `***`) is the same on both.
- 5b2d0a9 (Windows build) logs all four `pre` lines with the token, as GitHub does. So this is a regression.
- Likely cause: since 577c6d7d (the #570 fix), a log line waits `crossStreamHold` (200 ms, `internal/runner/output.go:550`). It is masked
  when it is written (`write`, `output.go:814-838`). An `::add-mask::` records a `maskEvent` (`addMask`, `output.go:802-808`), so `write`
  skips the new value for older lines of the same stream. The stop-commands case registers the token with `o.masker.addValue(tok)`
  (`output.go:931-933`) and records no `maskEvent`. So every line that still waits is masked with the token.
- Repro: `python harness/difftest.py all qh-min-stopmask` (lci flags: `--parallel 1` only, from difftest.json).
- Minimal fixture: `qh-min-stopmask`
  ```yaml
  on: push
  jobs:
    t:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      steps:
        - shell: python
          run: |
            import sys
            sys.stdout.write('DIFF::s1pre=qhStopTok71\n::stop-commands::qhStopTok71\n::qhStopTok71::\nDIFF::s1post=qhStopTok71\n')
            sys.stdout.flush()
  ```
- Duplicates: none. #620 (closed) is about the token text (unescape) and the mask of the unescaped token, not the time of the mask. #570 (closed) is the change that added the hold.

## 2. (low) `::echo::` and `::add-matcher::` lines over 64 KiB are logged as text and not run: an invalid echo value or a missing matcher file passes in lci; GitHub fails the step

- OS: both (Windows and WSL Linux). lci main 138b83f2. Severity: low (false green; it needs a command line over 64 KiB).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49443114298 (ubuntu-latest and windows-latest the same).
- Expected (GitHub): each step below fails (`outcome` `failure`). The errors are `Unable to process command '::echo::xxx...' successfully.` +
  `Invalid echo command value. Possible values can be: 'on', 'off'. Current value is: 'xxx...'`, and for the matcher
  `Unable to process command '::add-matcher::ppp...' successfully.` + `Could not find file '...ppp....json'` (Windows: `The path '...' ...`).
  - `echolong`: `'::echo::' + 'x' * 70000`
  - `echolegacy`: `'##[echo]' + 'x' * 70000`
  - `echoonpad`: `'::echo::' + ' ' * 70000 + 'bad'`
  - `matcherlong`: `'::add-matcher::' + 'p' * 70000 + '.json'`
- Actual (lci main, Windows and WSL): all four `success`. The line is in the log as text. The short controls (`echoshort`, 100 characters;
  `matchershort`) fail on both.
- 5b2d0a9 ignores `::echo::` and `::add-matcher::` at any length (#241 and #356, both closed), so this is not a regression. It is a
  case that those fixes and the fix of Sathvikar01/lci#560 (closed: the same 64 KiB cut for `set-env`, `add-path` and annotations) left out.
- Likely cause: `heldCommands` (`internal/runner/output.go:1258-1261`) lists `add-mask`, `set-output`, `save-state`, `stop-commands`,
  `set-env`, `add-path` and the annotations, but not `echo`, `add-matcher` and `remove-matcher`. A line with no newline in the first
  64 KiB (`maxLine`) that is not held is cut and logged (`feed`, `output.go:630-662`, sets `fragmented`). Then `flush` does not run
  `command()` for the rest (`output.go:711`). `remove-matcher` has the same gap by the code; it was not tested, because GitHub does not
  fail an unknown owner.
- Repro: `python harness/difftest.py all qh-min-longcmd` (lci flags: `--parallel 1` only).
- Minimal fixture: `qh-min-longcmd`
  ```yaml
  on: push
  jobs:
    t:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      steps:
        - id: echolong
          continue-on-error: true
          shell: python
          run: |
            import sys
            sys.stdout.write('::echo::' + 'x' * 70000 + '\n'); sys.stdout.flush()
        - id: matcherlong
          continue-on-error: true
          shell: python
          run: |
            import sys
            sys.stdout.write('::add-matcher::' + 'p' * 70000 + '.json\n'); sys.stdout.flush()
        - run: |
            echo "DIFF::echolong=${{ steps.echolong.outcome }}"
            echo "DIFF::matcherlong=${{ steps.matcherlong.outcome }}"
          shell: bash
  ```
- ADR 0033 lists the commands that are "not cut" at 64 KiB (`::add-mask::`, `::set-output::`, `::save-state::`, `::stop-commands::`,
  `::set-env::`, `::add-path::`, the annotations). `echo` and `add-matcher` are not in the list. The same ADR says that an invalid
  echo value and a missing matcher file fail the step, so the list reads as an omission, not as a documented limit.
- Duplicates: #410 (closed) is a `::` command after 64 KiB of leading whitespace before `::`. #409 (closed) is legacy commands. #242
  (closed) is held commands over 1 MiB. None covers commands that are not held.

## 3. (low) `::echo::on` is not applied: GitHub then logs each command line (`::set-output ...`, `::add-mask::***`) in the step log; lci never echoes commands

- OS: both (Windows and WSL Linux). lci main 138b83f2. Severity: low (step log text only; outputs, masks and outcome match).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49444511228 (ubuntu-latest and windows-latest the same).
  Also seen in fixture `qh-cmds` (steps `E1`, `E2`, `E4`, `LE2`), run https://github.com/sankalphs/lci-difftest/actions/runs/49442559397.
- Step output: `line-a`, `::set-output name=x::1`, `::echo::on`, `line-b`, `::set-output name=y::2`, `::add-mask::qhEchoMask1`,
  `::notice::qh-echo-note`, `::group::qh-grp`, `::endgroup::`, `::echo::off`, `line-c`, `::set-output name=z::3`.
- Expected (GitHub step log, without the deprecation warnings): `line-a`, `line-b`, `::set-output name=y::2`, `::add-mask::***`,
  `##[notice]qh-echo-note`, `::group::qh-grp`, `##[group]qh-grp`, `::endgroup::`, `##[endgroup]`, `::echo::off`, `line-c`.
  The runner's `EchoOnActionCommand` logs the command line (masked) before it runs the command. `::echo::on` itself is not logged
  (echo was off), `::echo::off` is (echo was on). `::set-output name=x::1` and `::set-output name=z::3` (echo off) are not logged.
- Actual (lci, Windows and WSL): `line-a`, `::echo::on`, `line-b`, `::notice::qh-echo-note`, `::group::qh-grp`, `::endgroup::`,
  `::echo::off`, `line-c`. No `::set-output name=y::2` and no `::add-mask::***` line.
- ADR 0033 says that `::set-output::` and `::add-mask::` lines are not logged and that `::group::` and the annotations stay in the log
  as text. It says nothing about echo. The `##[group]`/`##[notice]` rendering is that documented design. The missing echo is not:
  `stepOutput` has no echo state, and the `echo` case returns false for `on`/`off` (`internal/runner/output.go:946-954`), so the
  line is logged as text. The `add-mask`, `set-output`, `save-state` and `set-env` cases return true without a log line
  (`output.go:889-913`, `959-987`).
- 5b2d0a9 ignores `::echo::` (#241, closed: it fixed only the invalid value), so this is not a regression.
- Repro: `python harness/difftest.py all qh-min-echo` (lci flags: `--parallel 1` only); the markers match, so compare the step log of
  step 1 (`gh run view --log`) with `lci logs t --step 1`.
- Minimal fixture: `qh-min-echo`
  ```yaml
  on: push
  jobs:
    t:
      strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      steps:
        - id: e
          shell: python
          run: |
            import sys
            sys.stdout.write('line-a\n::set-output name=x::1\n::echo::on\nline-b\n::set-output name=y::2\n::add-mask::qhEchoMask1\n::echo::off\nline-c\n')
            sys.stdout.flush()
  ```
- Duplicates: #241 (closed) is the invalid echo value. None for the echo itself.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| qh-xjreg (copy of xj-fuzz1: 10 workflows, about 400 cases) | key order only (ADR 0117) + exit-code noise | same | 49441623446 (+ 9 runs, same sha) |
| qh-wwreg (copy of ww-cmds3) | 3 diffs, job `keycase` (#360, already commented on 138b83f2) + exit-code noise | exit-code noise only | 49441632487 |
| qh-tbreg (copy of tb-stop) | MATCH | MATCH | 49441641205 |
| qh-cmds (44 new cases) | MATCH (+ exit-code noise); annotations MATCH (50); step log: echo not applied | same | 49442559397 |
| qh-min-echo | MATCH (markers); step log: echo not applied | same | 49444511228 |
| qh-min-stopmask | 4 diffs (stop token masked before the stop) | same | 49442934493 |
| qh-min-longcmd | 4 diffs (`::echo::`/`::add-matcher::` over 64 KiB pass) + exit-code noise | same | 49443114298 |

## Comment candidates

- **#99** (checked on main 138b83f2): two runner-made error annotations are still missing in lci. (1) A refused
  `::stop-commands::` token (empty, `pause-logging` or a command name): GitHub makes an error annotation "You cannot use a endToken
  that is an empty string, the string 'pause-logging', or another workflow command. ..."; lci writes the `##[error]` line to the log
  but makes no annotation (`internal/runner/output.go:924` uses `writeLine`, not `issue`). Seen in 15 jobs (`stop13`-`stop30`) of
  fixture `qh-xjreg`, both OSes, run https://github.com/sankalphs/lci-difftest/actions/runs/49441623446. (2) A job output that
  evaluates to an object or array (#235): GitHub makes two error annotations ("The template is not valid. ... A mapping was not
  expected ..." and "Fail to evaluate job outputs"); lci fails the job with no annotation. Fixture `qh-xjreg` job `jobobj.yml/objsrc`,
  same run, both OSes.
- #360 job `keycase` still differs on Windows; it already has a comment for 138b83f2 (2026-12-14), so no new entry.

## Notes

- Regression sweep: copies of xj-fuzz1, ww-cmds3 and tb-stop ran on main 138b83f2. They were first run on 5b2d0a9. The issues they found
  (#234, #236, #238, #240, #241, #242, #97, #478-#481, #620) match GitHub now in outputs, outcomes and markers. The 5b2d0a9-era
  marker differences that still show are only toJSON key order (ADR 0117) and #360. Annotations (`findings/o_annot_cmp.py`): see the
  #99 comment candidate and Ruled out. The stop exit-code lines (`GitHub=[] lci=[1]`) are harness noise: the markers match.
- The `::echo::`/`::add-matcher::` 64 KiB finding could also be a comment on Sathvikar01/lci#560 (same root, closed). I wrote it as a finding, because the fork issue
  names other commands.
- The 5b2d0a9 check of the stop-token mask finding ran on Windows only. The code that causes it is not OS-specific, and main fails the same on WSL.
- ADR 0033 says that `::group::` and the annotations stay in the log as text, so I did not report the `##[group]`/`##[notice]`
  rendering. `::debug::` (hidden on GitHub without step debug, #132) was not compared.

## Checked and matching

qh-cmds (both OSes; outputs, outcome, mask markers and annotations):
- Legacy `##[...]` escapes: `%25` is `%` in data and in property values (GitHub does not use `%AZP25`); `%AZP25`, `%aZp25`, `%AZP%25`
  stay as text; `%0A`, `%0D`, `%3B`, `%5D` are decoded, `%2C`/`%3A` are not; `%3B`/`%5D` in output names; `##[save-state]`.
- Legacy `##[add-mask]` with `%25`, `%AZP25` and `%0A`; legacy `##[stop-commands]`; resume with `##[token]` (then `::token::` is text);
  `##[echo]bogus` fails, `##[echo]on` passes.
- `::add-mask::` with `%0D`, `%0D%0D%0A`, `%0A%0D`, leading and trailing `%0A` (each line masked on both); `\v`, `\f`, U+2028 and U+0085
  inside the value (one value: the parts are not masked on both); a trailing NUL (no mask of the part before it).
- `::echo::` values: `ON`, ` on `, `on%0A`, `off%0D` pass; full-width `ｏｎ`, `of`, `o%6E` fail.
- NUL in a set-output value and name (kept, `\u0000`), a NUL before `::` and between the name and the properties (no command).
- pwsh (Windows): `Write-Host`, `Write-Output`, `[Console]::Error`, `Write-Information`, `$Host.UI.WriteErrorLine`, `Out-Host`,
  `-NoNewline` joins, a lone CR in `[Console]::Out.Write` run commands; `Write-Verbose`, `Write-Warning` (prefixes) and `Write-Error` do not.
  Windows PowerShell 5.1 the same set. `Write-Host "::add-mask::"` masks.
- cmd (Windows): `echo` on stdout and on stderr (`1>&2` keeps the trailing blank), `&` joins, `::add-mask::`.
- Composite actions: a `::stop-commands::` without resume in one inner step does not carry into the next inner step; a stop token
  `set-output` (with the flag) unregisters `set-output` only in its own inner step; `::echo::on` in an inner step.
- qh-min-stopmask: a line 1 s before the stop and the `::add-mask::` control (raw before, `***` after).

## Ruled out

- `failing exit codes GitHub=[] lci=[1, ...]`: steps that a refused command fails; GitHub prints no exit-code line for them (harness noise).
- qh-xjreg annotations: `Process completed with exit code N.` only in lci (the compare script drops it on the GitHub side only);
  the Node.js 20 deprecation warning only on GitHub (#62, environment); an annotation with a `line` but no `file` (`xj-a03`,
  `xj-a04`, `xj-a44`) has line 0 in the GitHub API and the line in lci (`xj-a03` is new only because #238 is fixed); `outfile`
  file-command error texts (outside this area; #632/#243).
- qh-xjreg `jobout.yml` `ALL` and `state.yml` `COMP`: only the key order inside toJSON text differs (ADR 0117).
- qh-wwreg `keycase` (Windows): #360 (closed); the comment of 2026-12-14 already says it still differs on 138b83f2.
