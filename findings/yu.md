# YU: output volume, odd bytes and size limits

lci version: 5b2d0a9 (Windows and WSL).

## 1. A legacy `##[command]` in a line longer than 64 KiB is lost when `##[name` is not complete at the 64 KiB point: `##[set-output]` sets nothing and `##[add-mask]` masks nothing (the secret goes into the log)

- OS: both. Severity: medium (a mask that GitHub applies is lost, so the secret is in the lci log; an output is lost).
- GitHub runs the legacy form `##[name props]data` when `##[` is anywhere in the line (runner `ActionCommand.TryParse`,
  `IndexOf("##[")`; xj checked `xx ##[set-output name=a]v`). lci also does this for short lines.
- When a line grows past 64 KiB (`maxLine`) before `##[` and the full command name are in the buffer, lci logs the
  first part and sets `fragmented`. Then `flush()` does not run `command()` for the rest of the line, so the legacy
  command is lost. Two cases: the prefix before `##[` is 64 KiB or more (`yu-min-legacy`), or a shorter prefix where
  the 64 KiB point falls inside `##[set-output` / `##[add-mask` (`yu-min-cut2`, prefix 65,531 bytes).
  With the pipe read at exactly that point (the fixture pauses 1 s there) the result is the same on every run.
- Fixture `yu-vol` (job `legacy`), GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47879014362:
  `legacy1`, `legacy70`, `legacy300` = `success legacyok canary`, `legmask_300` = `***` (both OSes).
- Minimal fixture `yu-min-legacy` (100 KiB prefix), GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47890448221:
  `legacy=legacyok`, `masked=***` on ubuntu-latest and windows-latest. lci (Windows): `legacy=` (empty),
  `masked=yuMinSecret77`. lci (WSL): same as Windows.
- Fixture `yu-min-cut2`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47972839305 (both OSes):
  `leg=legcut`, `legmask=***`. lci (Windows and WSL): `leg=` (empty), `legmask=yuLegCut66`. Control `short` (1,000-byte
  prefix, same split) = `shortok` on both.
- Repro: `python harness/difftest.py all yu-min-legacy yu-min-cut2`.

```yaml
      - id: g300
        shell: python
        run: |
          import sys
          sys.stdout.buffer.write(b'p' * 300 * 1024 + b'##[set-output name=c]legacyok\n')
      - id: k300
        shell: python
        run: |
          import sys
          sys.stdout.buffer.write(b'q' * 300 * 1024 + b'##[add-mask]yuSecretValue42\n')
          print('DIFF::legmask_300=yuSecretValue42')
      - if: always()
        run: echo "DIFF::legacy300=${{ steps.g300.outputs.c }}"
```

- Actual (lci, Windows and WSL): `legacy300=` (empty), `legacy70=` (empty, 70 KiB prefix), `legmask_300=yuSecretValue42`
  (not masked). Control `legacy1` (1 KiB prefix) = `legacyok` on lci.
- Likely cause: `internal/runner/output.go:243-258` (`Write`: the 64 KiB flush when `pendingCommand()` is false) and
  `:513-520` (`pendingCommand` finds a legacy command only when `##[` is already in the buffer). A fix could keep the
  last bytes of the cut (as `maskPrefix` does) and still scan the whole line for `##[`, or keep a flag "legacy
  command started" and parse the line tail.
- Duplicate check: "legacy ##[ command long line", "64 KiB command" on both repos: Sathvikar01/lci#560 is about commands
  longer than 64 KiB that start at column 0, not a command after a long prefix. #242 is the 1 MiB command drop. None.

## 2. (low) A `::` command after 64 KiB of leading whitespace is lost when the 64 KiB flush falls inside `::` or the command name (an `::add-mask::` value goes into the log)

- OS: both. Severity: low (needs about 64 KiB of spaces before the command on one line; then a mask is lost and the
  secret is logged, or an output is lost). Same code as finding 1; they may be filed together.
- GitHub trims leading whitespace before it parses a command (`TrimStart`), so `<spaces>::set-output name=c::v` runs.
  lci also does this (`yu-vol` ws: 100 KiB of spaces). But when the buffer reaches 64 KiB and ends inside the command
  start (`<spaces>::s`, `<spaces>::a`, or `<spaces>:`), `pendingCommand()` finds no known name, so `Write` logs the
  buffer and sets `fragmented`. The rest of the line is then plain text: the command is not run.
- Minimal fixture `yu-min-cut`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47972328676; the
  `<spaces>:` form: `yu-min-cut2` step `colon`, run https://github.com/sankalphs/lci-difftest/actions/runs/47972839305
  (GitHub `colon=colon`, lci `colon=` on both hosts). The fixtures pause 1 s at the 64 KiB point, so the pipe read ends
  there; without the pause the result depends on where the reads end.

```yaml
      - id: ws
        shell: python
        run: |
          import sys, time
          o = sys.stdout.buffer
          o.write(b' ' * (65536 - 3) + b'::s'); o.flush(); time.sleep(1)
          o.write(b'et-output name=c::wscut\n'); o.flush()
      - id: mask
        shell: python
        run: |
          import sys, time
          o = sys.stdout.buffer
          o.write(b' ' * (65536 - 3) + b'::a'); o.flush(); time.sleep(1)
          o.write(b'dd-mask::yuCutSecret55\n'); o.flush()
          o.write(b'DIFF::cutmask=yuCutSecret55\n'); o.flush()
      - if: always()
        shell: bash
        run: echo "DIFF::ws=${{ steps.ws.outputs.c }}"
```

- Expected (GitHub, ubuntu-latest and windows-latest): `ws=wscut`, `cutmask=***`.
- Actual (lci, Windows and WSL): `ws=` (empty), `cutmask=yuCutSecret55`. Control `wsok` (cut after `::set-output `) =
  `wsok` on both. Repro: `python harness/difftest.py all yu-min-cut`.
- Likely cause: `internal/runner/output.go:502-522` (`pendingCommand`: an incomplete `::` or name is not "pending") and
  `:250-257` (`Write` flushes and sets `fragmented`). A fix: treat whitespace + a prefix of `::` + a prefix of a held
  command name as pending.
- Duplicate check: "64 KiB command", "leading whitespace command", "long line command lost", "add-mask long line" on
  both repos: none. Sathvikar01/lci#560 (commands over 64 KiB at column 0) is fixed and different.

## Fixtures

Harness logs of this run: `findings/out_yu_1.log` .. `out_yu_6.log`.
GitHub results: `findings/yu_ghlogs.py <run> out/<fx>/gh-yu.json` (the harness log parse fails on logs of
10+ MB), then `python findings/yu_cmp.py <fx>`.

| fixture | GitHub run | windows | linux | notes |
|---|---|---|---|---|
| yu-vol | 47879014362 | legacy (F1); long = GitHub hang | same | 16 MB out/err, 40 MB, no final newline, fail after volume: MATCH |
| yu-min-legacy | 47890448221 | F1 | F1 | |
| yu-bytes | 47885028668 | `vols` (#309), outs/envbig = GitHub limits | same; envbig: lci fails (E2BIG, see Notes) | odd/envwin/path MATCH |
| yu-stop | 47885038009 | MATCH | MATCH | stop-commands in volume, split, stderr, long |
| yu-min-ctl | 47891545065 | NUL in env (#123) | not run (same code) | |
| yu-min-envbig | 47891535500 | 20 x 100 KiB: GitHub cancelled (slow) | not run (no GitHub result to compare) | 5, 10 MATCH |
| yu-min-exprmem | 47891520556 | GitHub hung 10 min, no log | not run | no result; GitHub step list: run: with a 4 MiB value passed |
| yu-min-exprmem2 | 47971076032 | 5120/5376: GitHub fails (#134 comment); 4096/4864: GitHub `if:` hang | same; `env:` fails (exec limit) | |
| yu-min-cut | 47972328676 | F2 (ws, cutmask) | F2 | wsok, legok MATCH; `leg` step had a typo (`##[setput`), not a test |
| yu-min-cut2 | 47972839305 | F1 (leg, legmask), F2 (colon) | same | short MATCH |
| yu-lim | 47970153852, 47970153486 | mem 6/12/24 MiB: GitHub fails (#134 comment) | same | long 100/300, badutf, crlf, keys, envname, long scripts MATCH; GitHub long 300 ubuntu job cancelled after all steps passed (markers match) |

## Comment candidates

- **#309** (BOM at start of stdout): an accidental `FF FE` at the start of stdout (binary or invalid UTF-8 output) makes
  GitHub read the rest of the stream as UTF-16, so a later `::set-output` on that stream is lost on GitHub (`vols`:
  `bv.outputs.z` empty on both OSes, run 47885028668 job odd); lci runs it. Same root cause as #309.
- **#134** (GitHub size limits; new form, false green): GitHub fails a step whose expression reads a step output of 5 MiB or
  more: `The template is not valid ... The maximum allowed memory size was exceeded while evaluating the following
  expression: ...`. This happens in `run:` (even when the result is only `true`), in `env:` and in `if:` (the step is
  failed, not skipped); the job fails. A 4 MiB and a 4.75 MiB value read in `run:` pass. lci evaluates them all and passes.
  Problem 3 of #134 is about the size of the evaluated result (2,000,000 chars); this one is about the size of an input.
  Minimal fixture `yu-min-exprmem2` (matrix kib 4096/4864/5120/5376), run
  https://github.com/sankalphs/lci-difftest/actions/runs/47971076032: 5120 and 5376 legs `outcomes=failure failure failure`
  on both OSes; lci `success success success` on Windows, `success failure success` on WSL (the `env:` step fails with
  `argument list too long`, an exec limit, not this check). Also `yu-lim` mem 6/12/24 MiB (run 47970153852).
  ```yaml
      - id: p
        shell: python
        run: |
          import os
          open(os.environ['GITHUB_OUTPUT'], 'a').write('v=A' + 'b' * (5 * 1024 * 1024 - 2) + 'Z\n')
      - id: r
        run: echo "DIFF::run=${{ endsWith(steps.p.outputs.v, 'bZ') }}"
  ```
  Side results (GitHub, not compared): `env: V: ${{ steps.p.outputs.v }}` of 4 MiB fails on both OSes (log lost; likely
  #134 Problem 3); an `if:` that reads a 4 MiB value hangs the GitHub job until timeout. lci Linux fails the 4 MiB `env:`
  step too (`fork/exec ...: argument list too long`), lci Windows passes it.

## Notes

- `yu-bytes` envbig on Linux: after 30 x 100 KiB of GITHUB_ENV, lci fails every later step: `fork/exec /usr/bin/bash: argument list too long`
  (Linux exec limit: all args + env about 2 MiB; one string max 128 KiB). GitHub never got there (runner too slow, job cancelled), so no compare.
- `yu-min-ctl`: GitHub cuts an env value at NUL (`x\x7fy\x01z`); lci fails the step with `exec: environment variable
  contains NUL` (read in the lci log): #123.
- Not tested: GITHUB_STEP_SUMMARY over 1 MiB (brief: it hangs the GitHub job); annotation counts (#203 covers the
  caps); very long annotation messages (log display only); plain lines over 300 KiB (GitHub hangs at 600 KiB);
  WSL legs of `yu-min-ctl` (same NUL code) and `yu-min-envbig` (no GitHub result).

## Checked and matching

- `yu-lim`: plain lines of 100 and 300 KiB then a command; 4 MiB of invalid UTF-8 lines (no BOM) then a command; 4 MiB of
  CRLF lines, CRLF commands (no CR in the value), a 70 KiB CRLF line then a command; 10,000 step outputs; a 100 KiB
  output key; DEL/C0/ESC bytes in set-output values; GITHUB_ENV names of 5,000 and 40,000 chars; 1,000-line bash, pwsh,
  python and cmd scripts; a 50 KB bash line; a 9,000-char cmd line (cmd glues the next echo on both); a 3 MiB step
  output read in run:.

- 16 MiB stdout, 16 MiB stderr, mixed, 40 MiB, commands between and after the volume, last line without newline,
  failing exit after 8 MiB (`yu-vol`).
- 4 MiB of NUL lines, 4 MiB of control bytes then a command; NUL/control bytes in set-output values; NUL in add-mask;
  UTF-8 character split across two writes; 64 KiB cut in a 3-byte character (`yu-bytes` odd).
- 30 env values of 30,000 chars + 5,000 env vars (Windows env block, pwsh, cmd); 500 GITHUB_PATH entries (PATH over
  32,766 on Windows: bash/cmd fail on both) (`yu-bytes` envwin, path).
- `::stop-commands::` in 8 MiB output, token split over writes, on stderr, after a long line (`yu-stop`).
- 100 KiB of spaces then `::set-output` (whole and split over writes): command runs on both (`yu-vol` ws).

## Ruled out

- GitHub hangs or is very slow with big data: a plain line of 600 KiB (`yu-vol` long, job cancelled); GITHUB_ENV
  of 0.5 MiB (5 x 100 KiB: 74 s per step) and 2 MiB (20 x 100 KiB: step timed out); an `if:` that reads a 4 MiB step
  output (`yu-min-exprmem`, `yu-min-exprmem2` 4096/4864 legs: job hangs until timeout).
  These are runner speed problems, not behavior lci must copy.
