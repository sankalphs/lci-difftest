# XJ: workflow commands and file commands (other than GITHUB_ENV / GITHUB_PATH)

lci version: `lci 0.0.0-dev+5b2d0a9` (Windows host and WSL Ubuntu-26.04). All findings show on both hosts
(windows-latest and ubuntu-latest legs on GitHub).

Method: `findings/xj_gen.py` writes `fixtures/xj-fuzz1` (10 workflow files, 54 jobs): 74 GITHUB_OUTPUT byte cases,
~90 stdout command cases (`::set-output`, parsing edge cases, writes split in time, stderr, child processes, very
long lines), 34 `::stop-commands::` cases (one job each), 26 `::add-mask::` cases, 54 annotation commands,
a node action with pre/main/post state, a composite action with an outputs map, job outputs, a late child and
GITHUB_STEP_SUMMARY cases. Each case step has `continue-on-error`; a reader step prints
`DIFF::<id>=<toJSON(steps.<id>.outputs)>` (keys sorted), the outcome, and lookups by name. Annotations were compared
with `findings/o_annot_cmp.py`. `findings/xj_min.py` writes the minimal fixtures.

GitHub runs of xj-fuzz1: https://github.com/sankalphs/lci-difftest/actions/runs/47742019352 (and the other runs of
the same sha listed in `out/xj-fuzz1/report.md`: cmd 47742019384, out 47742019372, stop 47742019408,
state 47742019420, jobout 47742019474, jobobj 47742019543, late 47742019336).

---

## 1. `::stop-commands::` state carries into the next steps in lci; on GitHub every step starts with commands on

- OS: both. Fixture `xj-min-stop-steps`, run https://github.com/sankalphs/lci-difftest/actions/runs/47742986167
- Minimal workflow:

```yaml
on: push
jobs:
  stop:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - id: t1
        run: echo "::stop-commands::xjtok99"          # never resumed in this step
      - id: t2
        run: echo "::set-output name=a::1"
      - id: t3
        run: echo "::stop-commands::xj tok98"         # a token with a space can never be resumed
      - id: t4
        run: echo "::set-output name=b::2"
      - if: always()
        run: |
          echo "DIFF::T2=${{ toJSON(steps.t2.outputs) }}"
          echo "DIFF::T4=${{ toJSON(steps.t4.outputs) }}"
```
  (the fixture writes the lines with `shell: python` and `sys.stdout.buffer.write`.)
- Steps: `python harness/difftest.py all xj-min-stop-steps`.
- Expected (GitHub): `T2={"a": "1"}`, `T4={"b": "2"}`: a stop token ends with its step.
- Actual (lci): `T2={}`, `T4={}`. Every later step of the leg runs with workflow commands off: `set-output`,
  `add-mask`, annotations and `save-state` are ignored until a line equal to the token appears. If the token can never
  be resumed (a space in it, `::stop-commands::  `), the rest of the job loses all commands. In xj-fuzz1 the
  same shows in 8 jobs (`stop06`, `stop23`, `stop24`, `stop29`, `stop31`, `stop32`, `stop33` marker `S..NEXT`,
  and `stopx` marker `T2`).
- Likely cause: `internal/runner/leg.go:89-91` `stopToken` on the leg, and `internal/runner/step.go:231,247`
  `out.stop = &lr.stopToken`, added for Sathvikar01/lci#596 ("Stop command state resets at each step", closed).
  That issue read the runner source but had no GitHub run; this run shows that the reset is GitHub's behavior.
  ADR 0033 (`docs/decisions/0033-env-files-commands-and-outputs.md:18`) states the same premise ("also in the later
  steps of the leg, as the runner keeps one command manager for the job (#596)"). The runs above disprove it on both
  OSes, so the ADR line needs a fix too. The fix is to undo the leg-wide token: `stop` per `stepOutput`, as before #596.
- Duplicate check: "stop-commands persists", "stop-commands next step": none on sankalphs/lci. Sathvikar01/lci#596
  asked for the opposite (closed, fixed). #97 is about refused tokens (see also "Known issues seen again").

## 2. A lone carriage return does not end a line: `::set-output`, `::add-mask::` and annotations after or before a `\r` differ

- OS: both. Fixture `xj-min-cr`, run https://github.com/sankalphs/lci-difftest/actions/runs/47742990470
- Minimal workflow (the bytes are written with python `sys.stdout.buffer.write`):

```yaml
      - id: c1
        shell: python
        run: |
          import sys; sys.stdout.buffer.write(b'::set-output name=a::x\ry\n')
      - id: c2
        shell: python
        run: |
          import sys; sys.stdout.buffer.write(b'progress 50%\r::set-output name=b::v\n')
      - id: c3
        shell: python
        run: |
          import sys; sys.stdout.buffer.write(b'::add-mask::xjcra\rxjcrb\nDIFF::cr_masked=xjcrb\n')
      - id: c4
        shell: python
        run: |
          import sys; sys.stdout.buffer.write(b'::warning::xjcr-ann\rtail\n')
```
- Expected (GitHub): the runner reads step output with `StreamReader.ReadLine`, which also ends a line at a lone `\r`.
  So `c1` outputs `{"a": "x"}` (`y` is a plain log line); `c2` outputs `{"b": "v"}` (the command after a progress
  bar `\r` is processed); `c3` masks only `xjcra`, `cr_masked=xjcrb` stays visible; `c4` makes a warning
  `xjcr-ann` and logs `tail`.
- Actual (lci): `c1` `{"a": "x\ry"}`; `c2` `{}` (the command is not seen: the line does not start with `::`);
  `c3` masks `xjcrb` too (`cr_masked=***`); `c4` warning message `xjcr-ann\rtail`.
  In xj-fuzz1: `C035`, `C036`, `C037` (`::set-output name=a::x\r\r\n` gives `x\r`), mask `M13_crb`, annotations
  `xj-a22` (message) and `xj-a24` (`title=a\rb`: GitHub makes no annotation from the first part, as it has no closing
  `::`).
- Impact: a tool that draws a progress bar with `\r` and then prints a command on the same line (common in
  scripts that print `\r` before a status line) works on GitHub and is ignored in lci. Values keep a stray `\r`.
- Likely cause: `internal/runner/output.go:232-271` `stepOutput.Write` splits only at `\n`; `flush` (`:281-283`)
  removes one trailing `\r`. GitHub's split points are `\n`, `\r\n` and a lone `\r`. Note `tailLine` (`:165`) already
  knows about `\r` for the failure tail (#53), but command parsing and the log lines do not.
- Duplicate check: "carriage return command", "lone CR": only #53 (Sathvikar01, closed: failure tail of progress bars).
  No match for command parsing.

## 3. Command properties `key==value`: GitHub drops the empty part (`name==x` is `x`), lci keeps `=x`

- OS: both. Fixture `xj-min-propeq`, run https://github.com/sankalphs/lci-difftest/actions/runs/47742995764
- Minimal workflow:

```yaml
      - id: p1
        run: echo "::set-output name==x::v"
      - run: |
          echo "::error title==T1::xj-propeq"
          echo "::warning file==src/a.txt,line=2::xj-propeq2"
```
- Expected (GitHub): output `{"x": "v"}`; error annotation title `T1`; warning on `src/a.txt` line 2.
- Actual (lci): output `{"=x": "v"}`; title `=T1`; file `=src/a.txt` (a path that does not exist).
  Also `name===x` gives `x` on GitHub and `==x` in lci (xj-fuzz1 `C003`).
- Likely cause: `internal/runner/output.go:552-561` `commandProperty` uses `strings.Cut(kv, "=")`. The runner
  splits each property with `Split('=', 2, StringSplitOptions.RemoveEmptyEntries)`: .NET skips the empty entries
  between the first `=` and the next text, so the value starts after the run of `=`. Entries with an empty key
  (`=a`) are dropped on both sides (match).
- Impact: low (needs a typo). Listed because one helper fixes set-output, save-state, set-env and all annotation
  properties.
- Duplicate check: "set-output name property split", "property ==": none.

## 4. Unicode case: lci folds Kelvin sign, long s, capital sharp s and Angstrom sign to other letters; GitHub's OrdinalIgnoreCase does not

- OS: both. Fixture `xj-min-fold`, run https://github.com/sankalphs/lci-difftest/actions/runs/47743001074
- Minimal workflow (`K` is KELVIN SIGN, `ẞ` LATIN CAPITAL LETTER SHARP S, `İ` I WITH DOT ABOVE):

```yaml
      - id: o1          # GITHUB_OUTPUT: "k=1\nK=2\n"
      - id: o2          # GITHUB_OUTPUT: "ß=1\nẞ=2\n"
      - id: o3          # GITHUB_OUTPUT: "k=1\n"
      - id: s1          # stdout: "::stop-commands::Ktok79\n::ktok79::\n::set-output name=b::2\n::Ktok79::\n"
      - id: m1          # stdout: "::add-masK::xjkelvin8\nDIFF::kelvin_mask=xjkelvin8\n::NOTİCE::xj-fold-notice\n"
      - run: echo "${{ toJSON(steps.o1.outputs) }} ${{ steps.o3.outputs['K'] }} ..."
```
- Expected (GitHub):
  - `o1` `{"k": "1", "K": "2"}` and `o2` `{"ß": "1", "ẞ": "2"}`: two outputs.
  - `steps.o3.outputs['K']` is `""`: no match for `k`.
  - `s1` `{}`: `::ktok79::` does not resume the token `Ktok79`.
  - `::add-masK::` is not a command (`kelvin_mask=xjkelvin8` is visible).
  - `::NOTİCE::` makes no annotation.
- Actual (lci):
  - `o1` `{"k": "2"}` and `o2` `{"ß": "2"}`: one output, the second write wins.
  - `steps.o3.outputs['K']` is `"1"`.
  - `s1` `{"b": "2"}`: lci resumes at `::ktok79::`.
  - `::add-masK::` adds a mask (`kelvin_mask=***`).
  - `::NOTİCE::` makes a notice.
  In xj-fuzz1 also `s`/`ſ` (long s) and `å`/`Å` (Angstrom sign) for output names (`F020`, `F024`),
  and tokens `ſtok81`/`stok81`, `ßtok82`/`ẞtok82` (`S04`, `S05`).
- The rule, from the GitHub values of xj-fuzz1 output names (two writes, `toJSON(steps.<id>.outputs)`):

  | pair | GitHub | lci | marker |
  |---|---|---|---|
  | `é` / `É` | one name (folds) | folds | F014 (lookup by `É` gives `1`) |
  | `σ` / `ς` | folds | folds | F021 |
  | `µ` (U+00B5) / `μ` | folds | folds | F022 |
  | `ǅ` / `Ǆ` | folds | folds | F023 |
  | `ı` / `i` | two names | two names | F018 |
  | `İ` / `i` | two names | two names | F019 |
  | `ſ` / `s` | two names | **folds** | F020 |
  | `K` (Kelvin) / `k` | two names | **folds** | F017 |
  | `ẞ` / `ß` | two names | **folds** | F016 |
  | `Å` (Angstrom) / `å` | two names | **folds** | F024 |

  GitHub's `OrdinalIgnoreCase` compares simple upper-case forms, and never maps a non-ASCII letter to an ASCII one
  (`ſ`, `ı` stay apart from `s`, `i`). Go's `strings.EqualFold` walks the whole case-folding orbit (`k`/`K`/Kelvin,
  `s`/`S`/`ſ`, `ß`/`ẞ`, `å`/`Å`/Angstrom). Command names use `strings.ToLower`, which maps `İ` to `i` and Kelvin to `k`.
- Likely cause: Go's Unicode folding against .NET `StringComparer.OrdinalIgnoreCase`:
  - `internal/runner/output.go:567-575` `setOutput` (`strings.EqualFold`; also used for state).
  - `:316` and `:423`: the stop token compare (`strings.EqualFold`).
  - `:322` and `:527`: command names (`strings.ToLower` maps U+212A to `k` and U+0130 to `i`).
  - `internal/act/exprparser/interpreter.go:267,293`: property lookup (`strings.EqualFold`).
  A helper that compares `unicode.ToUpper` of each rune (simple upper case) but keeps a non-ASCII rune whose upper
  case is ASCII would match the table; use it in the four places.
- Impact: low (exotic names). It is one cause in several places. XD checked the comparison operators (`==`) with these
  letters and saw a match, so only the lookup and command paths differ.
- Duplicate check: "case fold", "EqualFold", "Kelvin": none for outputs or commands. XH covers GITHUB_ENV names (same
  helper on Windows may apply there).

## 5. Adjacent mask matches: GitHub writes one `***`, lci writes one `***` per match

- OS: both. Fixture `xj-min-maskadj`, run https://github.com/sankalphs/lci-difftest/actions/runs/47743007348
- Minimal workflow:

```yaml
      - run: |
          echo "::add-mask::xjAdj1"
          echo "::add-mask::xjQb2"
          echo "DIFF::adj=xjAdj1xjAdj1"
          echo "DIFF::touch=xjAdj1xjQb2"
          echo "DIFF::sep=xjAdj1 xjAdj1"
```
- Expected (GitHub): `adj=***`, `touch=***`, `sep=*** ***`.
- Actual (lci): `adj=******`, `touch=******`, `sep=*** ***`. In xj-fuzz1 also `adj3` (`*********`), a one-letter
  mask `Q` with `QQ` (`MSHORT_s2`) and `format('{0}{0}', masked)` (`MO_fmt`).
- Impact: low (log text only). The number of `***` tells how many times a secret repeats.
- Likely cause: `internal/runner/output.go:126` `masker.ranges` merges only overlapping ranges (`r[0] < last[1]`).
  The runner's SecretMasker merges a range that starts at or before the end of the last one (`<=`).
- Duplicate check: "mask adjacent", "mask merge": none (#32 and #174 are other mask rules).

## 6. `::set-output` (or any held command) longer than 1 MiB is dropped; GitHub sets it

- OS: both. Fixture `xj-min-bigcmd`, run https://github.com/sankalphs/lci-difftest/actions/runs/47743011409
- Minimal workflow:

```yaml
      - id: b1
        shell: python
        run: |
          import sys
          sys.stdout.buffer.write(b'::set-output name=v::' + b'x' * (1024 * 1024 + 16) + b'XJEND\n')
      - if: always()
        run: echo "DIFF::B1END=${{ endsWith(steps.b1.outputs.v, 'XJEND') }}"
```
- Expected (GitHub): `B1END=true` (also a 3 MiB value, xj-fuzz1 `LG2END`); the step passes.
- Actual (lci): `B1END=false`, and the log has `lci: a workflow command longer than 1 MiB was dropped`. The step passes.
  A value of 900 KiB matches (`LG0`). GITHUB_OUTPUT with the same sizes matches (xj-fuzz1 `G0`..`G3`).
- Likely cause: `internal/runner/output.go:180-186` `maxCommand = 1 MiB` and `:259-262`. ADR 0033 (line 21)
  documents the drop as a memory bound (#560 on Sathvikar01), so this is a documented difference, not an oversight.
  GitHub has no such limit for the line. The orchestrator decides: a higher bound (job outputs stop at 1 MiB anyway,
  #137), or a run warning/gap that names the difference (the step passes silently now).
- Duplicate check: "set-output 1 MiB", "longer than 1 MiB dropped": none.

## 7. A child that writes after the step's main process exits: GitHub reads its output for about 5 s, lci for 2 s (output and commands lost)

- OS: both. Fixture `xj-min-late`, run https://github.com/sankalphs/lci-difftest/actions/runs/47743016645.
  Bound: `xj-min-late3` (children at 4-9 s, run https://github.com/sankalphs/lci-difftest/actions/runs/47743468968):
  GitHub keeps the child's output at 4 s (ubuntu) and 5 s (windows), drops it from 5 s / 6 s on.
  `xj-min-late2` (10 s and 40 s, run 47743235202): dropped on both sides, steps do not wait. lci drops all of them
  (2 s).
- Minimal workflow:

```yaml
      - id: lt
        shell: python
        run: |
          import subprocess, sys
          subprocess.Popen([sys.executable, '-c', "import time, sys; time.sleep(3); sys.stdout.write('::set-output name=late::v\\nDIFF::late_child=printed\\n'); sys.stdout.flush()"])
          print('DIFF::late_parent=exit', flush=True)
      - run: python -c "import time; time.sleep(6)"
      - if: always()
        run: echo "DIFF::LT=${{ toJSON(steps.lt.outputs) }}"
```
- Expected (GitHub): the step `lt` lasts until the child writes (3 s, under the runner's ~5 s bound); the log has
  `late_child=printed` and `LT={"late": "v"}`.
- Actual (lci): `lt` ends after about 2 s; `late_child` is not in any log, `LT={}`.
- Likely cause: `internal/executor/local.go:20-23,213` `cmd.WaitDelay = 2 * time.Second`: after the step process
  exits, Go closes the output pipes after 2 s. ADR 0030 says a process left running lives on until the leg ends, but
  not that its output is cut. The GitHub runner waits about 5 s for the output streams after the process exits.
  A `waitDelay` of 5 s would match. Impact: low-medium; a step that starts a helper which prints a command or a result 2-5 s
  after the parent exits passes data on GitHub only.
- Duplicate check: "background process output", "WaitDelay": none. #73/#74 are about orphan lifetime, not output.

## 8. `::echo::` with a value other than on/off fails the step on GitHub; lci ignores `::echo::`

- OS: both. Fixture `xj-min-echo2`, run https://github.com/sankalphs/lci-difftest/actions/runs/47743230210
  (`E1OC`: GitHub `failure`, lci `success`), and xj-fuzz1 case `C054` (run 47742019384).
- Minimal step: `echo "::echo::bogus"`.
- Expected (GitHub): `##[error]Unable to process command '::echo::bogus' successfully.` /
  `##[error]Invalid echo command value. Possible values can be: 'on', 'off'. Current value is: 'bogus'.`; the step
  outcome is `failure`. Later commands in the step still work.
- Actual (lci): the line is logged and the step passes (`C054OC=success`).
- Likely cause: `internal/runner/output.go:406-409` `workflowCommands` has no `echo`, and `command` (`:322`) has no
  case for it. `::echo::on`/`off` only change the log on GitHub (match: `ON` passes on both).
- Impact: low. Related to #99 (command errors without annotations), but here the step result differs.
- Duplicate check: "echo command": none.

## 9. A job output that evaluates to an object or array: GitHub fails the job; lci passes and gives the JSON text

- OS: both. Fixture `xj-min-jobobj`, run https://github.com/sankalphs/lci-difftest/actions/runs/47743026311
- Minimal workflow:

```yaml
jobs:
  src:
    runs-on: ${{ matrix.os }}
    outputs:
      obj: ${{ steps.ok.outputs }}
      s: fine
    steps:
      - id: ok
        run: echo "v=ok" >> "$GITHUB_OUTPUT"
  use:
    needs: src
    if: always()
    steps:
      - run: echo "DIFF::OBJ=${{ toJSON(needs.src.outputs) }} RES=${{ needs.src.result }}"
```
- Expected (GitHub): job `src` fails after its steps: `##[error]Fail to evaluate job outputs` /
  `The template is not valid. .github/workflows/ci.yml (Line: 11, Col: 12): A mapping was not expected`
  (an array gives `A sequence was not expected`, xj-fuzz1 jobobj). `needs.src.result` is `failure` and
  `needs.src.outputs` is `{}`.
- Actual (lci): `src` passes; `needs.src.outputs` is `{"obj": "{\"v\":\"ok\"}", "s": "fine"}`; result `success`.
- Likely cause: `internal/runner/leg.go:316-333` `jobOutputs` uses `expr.InterpolateString`, which turns an
  object into JSON text. A job output must be a string: a whole-value expression that gives an object or array
  should be a `CodeJobOutputs` error (then #100 applies for the other outputs).
- Duplicate check: "job output object mapping": none. #100 is about outputs that fail to evaluate; #183/#184 are
  call inputs.

## 10. GITHUB_STEP_SUMMARY replaced by a directory: lci fails the step; GitHub ignores it

- OS: both. Fixture `xj-min-sumdir`, run https://github.com/sankalphs/lci-difftest/actions/runs/47743031388
- Minimal step (python): `os.remove(p); os.mkdir(p)` where `p = os.environ['GITHUB_STEP_SUMMARY']`.
- Expected (GitHub): the step passes (`U1=success`).
- Actual (lci): the step fails (`U1=failure`). Windows log:
  `##[error]read GITHUB_STEP_SUMMARY: read C:\Users\...\_runner_file_commands\step_summary_1: Incorrect function.`
  The Linux leg also fails (`U1=failure`).
- The same for GITHUB_OUTPUT fails on both sides (`Access to the path ... is denied`, xj-fuzz1 `DIROC`): GitHub
  ignores only a bad summary file. A deleted summary passes on both.
- Likely cause: `internal/runner/step.go:597-600`: any read error of GITHUB_STEP_SUMMARY goes to `errList`. The
  runner's summary handler catches errors and does not fail the step.
- Impact: low.
- Duplicate check: "summary directory": none.

## 11. (low) Annotation line numbers above int32: GitHub drops the line, lci keeps it

- OS: both. Fixture `xj-min-annline`, run https://github.com/sankalphs/lci-difftest/actions/runs/47743037007
- Step: `echo "::error file=src/a.txt,line=2147483648::xj-big-line"`.
- Expected (GitHub): annotation on `src/a.txt` without a line. `line=2147483647` keeps the line on both sides.
- Actual (lci): `line=2147483648` (also `99999999999`, xj-fuzz1 `xj-a14`).
- Likely cause: `internal/runner/annotation.go:102` `strconv.Atoi` is 64-bit; the runner uses `int.TryParse`
  (32-bit). `strconv.ParseInt(s, 10, 32)` would match.
- Duplicate check: "annotation line overflow": none.

---

## Known issues seen again (not reported)

- Refused stop tokens that are runner command names (`set-output`, `error`, `group`, `endgroup`, `add-matcher`,
  `save-state`, `set-env`, `warning`, `echo`, `add-path`, `remove-matcher`, `debug`, `notice`, `add-mask`,
  `Pause-Logging`): GitHub drops the rest of the step's output (`{"zz0": "1"}`, no later command); lci refuses the
  token (step fails on both) but keeps processing (`b` and `zz9` set). This is #97 (which names empty and
  pause-logging); worth a comment on #97 that every command name behaves the same. Tokens that GitHub accepts:
  `issue`, `set-secret`, `internal-set-repo-path`, `  ` (lci too).
- `::add-mask::` encoded forms (#32): `xj5%25pct` and `xj14%3Bsemi` are masked on GitHub (URL-escaped form).
- Masks are trimmed on GitHub (#174): `::add-mask::xj18 ` masks `xj18x` as `***x`.
- `set-output` / `save-state` deprecation warnings: annotations only on GitHub (#99).
- toJSON key order of step outputs, composite outputs and `needs.*.outputs` (#65, ADR 0117).
- Annotation message cut to 4096 characters on GitHub (#203).
- Exit codes in the harness report (`GitHub=[] lci=[1]`, `GitHub=[4] lci=[1]`): command errors and the composite's
  inner `exit 4`; harness noise, as in d.md.

## Checked and matching (no finding)

- GITHUB_OUTPUT: `a==b`, `a=b=c`, empty values, leading/trailing spaces in names, `A`/`a` (first spelling kept, last
  value wins), `-`, `.`, space, tab, `$`, `:`, `[0]`, digits, non-ASCII names, `ı` and `İ` names; heredocs (empty,
  blank lines, CRLF on both OSes, `\r\n` inside, delimiter `=`, `b=c`, `EOF<<F`, nested-looking, trailing space on
  the delimiter, no newline after the end delimiter, missing end, "EOF marker missing new line"); `=v` (both fail:
  GitHub "Value cannot be null"), `<<EOF`, `a<<`, `a`, blank and tab lines (all fail on both, entries before apply);
  BOM at start and in the middle; `%0A` kept raw; U+2028/U+0085 in values; empty file; no final newline;
  values of 900 KiB, 1 MiB + 16, a 1.6 MiB heredoc, two 600 KiB values; `::set-output` and the file in one step
  (file wins); outputs of a failed step (kept); a skipped step (`{}`, `steps.skp.outputs.a` is `""`); an unknown
  step (`toJSON(steps.nostep.outputs)` is `null` on both); file removed by the step
  (passes, `{}`); `GITHUB_STATE` set in run steps; new empty files per step.
- Commands: whitespace before `::` (space, tab, NBSP, U+3000, U+2028, U+0085, \x0b, \x1c: all run; ZWSP, BOM,
  U+180E: all not), `\t` after the name, `,,` and empty entries, `name=a=`, `=a`, `name=a,name=b` (last wins),
  `name= a` / `name=a ` (props trimmed as a whole), `%2C`/`%3A`/`%0A`/`%25` in names, `%0a` (no unescape), `%250A`,
  `::` in the data, empty data, no closing `::`, `SET-OUTPUT`, `nAme=`, `ſet-output` (no command on both),
  legacy `##[set-output name=a]` and `xx ##[set-output ...]`, the last line without a newline, writes split in time,
  stderr, a child process, a background child that is waited for (python and bash `&` + `wait`), a 100 KiB command,
  a command after 200 KiB of text on the same line (not a command on both), `::echo::on/off`, `::debug::`,
  nested `::group::` and a stray `::endgroup::`, `::save-state` in a run step, `::save-state::`/`::set-output::`
  without a name (step fails on both).
- stop-commands (inside one step): resume with any case, with properties, with leading spaces (`  ::tok::`), not with
  `##[tok]`, a second `::stop-commands::` while stopped is ignored, token with a leading space, token in a property.
- Masks: overlapping secrets (one `***`), multi-line values (`%0A` and `%0D%0A`: each line masked), regex characters,
  properties on `add-mask`, `::` in the value, `ADD-MASK`, legacy `##[add-mask]`, NFC/NFD and case (literal match),
  quotes, stop tokens of more than 6 UTF-16 units masked (6 not; 3 emoji + 1 letter masked), masks from stderr,
  a masked value split across writes, masked values read back through step outputs and expressions, masked job
  outputs (`needs.*.outputs` empty on both: `MN_mo`, `MN_mw`), one-letter mask, blank masks (no mask on both:
  `MBLANK_b1=a   b`).
- Canary audit: every `::set-output` case step on GitHub has `zz0` in its outputs, so no case ran with commands off.
- Annotations: `line=+2`, `02`, ` 2 `, `1_0`, Arabic digits, `0`, `col= 3`, `1 `, `endLine` alone, `col` alone,
  reversed ranges, `./`, `\`, `//`, upper-case and missing file paths, `../outside`, spaces around `file`, empty
  properties, `%`, `%2`, `%2c%3a`, duplicate/unknown keys, `::notice   ::`, `,`, `=`, `title` without a value,
  legacy `##[warning ...]`, a 1000-char title, emoji and RTL characters (only the lines with findings 3, 4, 2, 11
  and #203 differ).
- Node action state: `pre:` is not run for a local action on either side (`main_state=[]`); `save-state` and
  GITHUB_STATE names merge by case (first spelling), last write wins, multi-line, empty and spaced names,
  `INPUT_TAG` in post; the step fails on `::save-state::noname` on both.
- Composite outputs: unmapped inner outputs hidden, missing/skipped/no-id steps `""`, `steps.in.outputs.X` case,
  `O6` read as `o6`, literal and `${{ 3 }}` values, failed inner step with `continue-on-error`
  (`badval-failure-success`), `toJSON(steps.in.outputs)` (values; key order is #65).
- Job outputs: missing step, failed step (`continue-on-error`) output kept, skipped step, upper-case lookup,
  `Mixed` read as `mixed`, `a-b`, numbers and booleans, `${{ null }}` and `''` (dropped), multi-line value,
  a failed job's outputs (`afterred`: matches).
- GITHUB_STEP_SUMMARY: a new empty file per step, append, a failed step's summary, over 1 MiB (step passes on both),
  deleted, invalid UTF-16 bytes.

## Not covered

- `::debug::` with `ACTIONS_STEP_DEBUG` needs a repository secret/variable (#132: lci has no debug mode).
- The text of the step summary and the rendered groups: GitHub does not expose them in the API (w.md, o.md).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| xj-fuzz1 | findings 1-10 + known (#97, #32, #174, #65, #99, #203) + exit-code noise | same | 47742019352 (+ 9 runs, same sha) |
| xj-min-stop-steps | 2 diffs (finding 1) | 2 diffs (finding 1) | 47742986167 |
| xj-min-cr | 3 diffs + annotation (finding 2) | same | 47742990470 |
| xj-min-propeq | 1 diff + 2 annotations (finding 3) | same | 47742995764 |
| xj-min-fold | 5 diffs + 1 annotation (finding 4) | same | 47743001074 |
| xj-min-maskadj | 2 diffs (finding 5) | 2 diffs (finding 5) | 47743007348 |
| xj-min-bigcmd | 1 diff (finding 6) | 1 diff (finding 6) | 47743011409 |
| xj-min-late | 2 diffs (finding 7) | 2 diffs (finding 7) | 47743016645 |
| xj-min-echo (key collision in my reader: outcome not printed; superseded by echo2) | MATCH | MATCH | 47743021517 |
| xj-min-echo2 | 1 diff (finding 8) | 1 diff (finding 8) | 47743230210 |
| xj-min-late2 (children at 10 s and 40 s) | MATCH (GitHub does not wait either) | MATCH | 47743235202 |
| xj-min-late3 (children at 4-9 s) | 4 diffs (finding 7: 4 s, 5 s) | 2 diffs (finding 7: 4 s) | 47743468968 |
| xj-min-jobobj | 3 diffs (finding 9) | 3 diffs (finding 9) | 47743026311 |
| xj-min-sumdir | 1 diff (finding 10) | 1 diff (finding 10) | 47743031388 |
| xj-min-annline | MATCH; 1 annotation diff (finding 11) | same | 47743037007 |
