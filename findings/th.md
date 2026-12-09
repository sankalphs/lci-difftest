# TH: file-command parser and file lifecycle (GITHUB_OUTPUT, GITHUB_ENV, GITHUB_STATE, GITHUB_PATH)

lci 5b2d0a9 (Windows host + WSL Ubuntu-26.04) against GitHub Actions. Status: done. 4 fixtures, 1 new bug (finding 1).

Reference: actions/runner `src/Runner.Worker/FileCommandManager.cs` (main, read 2026-12-09).
`parseEnvFile` (`internal/runner/envfile.go`, 5b2d0a9) is a line-for-line port of `EnvFileKeyValuePairs`
(`=` vs `<<` order, empty-line skip, Windows-only CRLF, value end before the last newline). So this wave tests the
file reading and the file lifecycle, and only the parser forms that no earlier wave lists.

## 1. A file command file still held by another process at step end (Windows: open for write; Linux: exclusive flock) is applied in lci; GitHub cannot read it and fails the step

- OS: both. Windows: any handle with write access (python `open(..., "a")`, .NET `FileShare.Read` writer). Linux:
  only a holder with an exclusive `flock` (`flock -x`, or a .NET/pwsh `FileShare.None` handle); a plain open handle
  matches. lci `0.0.0-dev+5b2d0a9` (Windows host and WSL). Severity: low (false green; it needs a background process
  that keeps GITHUB_ENV / GITHUB_OUTPUT / GITHUB_PATH open or locked past the step end).
- Minimal workflow (`fixtures/th-min-held`, branch fx/th-min-held; shortened: the branch also has a step `ps` (pwsh
  `Start-Process` writer) whose child never started on any side (`ps_ready=False`, quoting); it passes everywhere):

```yaml
jobs:
  held:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      # a background python keeps GITHUB_ENV open for append after the step ends
      - id: py
        continue-on-error: true
        shell: bash
        run: |
          py=python3; [ "$RUNNER_OS" = Windows ] && py=python
          "$py" -c 'import os,sys,time; f=open(os.environ["GITHUB_ENV"],"a"); f.write("TH_PY=1\n"); f.flush(); open(sys.argv[1],"w").close(); time.sleep(20)' "$RUNNER_TEMP/r_py" </dev/null >/dev/null 2>&1 &
          for i in $(seq 1 50); do [ -e "$RUNNER_TEMP/r_py" ] && break; sleep 0.2; done
      - if: always()
        shell: bash
        run: |
          echo "DIFF::outcomes=${{ steps.py.outcome }}-${{ steps.ps.outcome }}"
          echo "DIFF::th_py=${TH_PY:-unset}"
```

- Reproduce: `git clone -b fx/th-min-held https://github.com/sankalphs/lci-difftest && cd lci-difftest &&
  lci run --json --no-cache` on Windows (or `python findings/th_tool.py all th-min-held`).
- Expected (GitHub windows-latest, https://github.com/sankalphs/lci-difftest/actions/runs/48279733500 job
  148218784890): the `py` step fails, `outcomes=failure-success`, `th_py=unset`. Log:
  `##[error]Unable to process file command 'env' successfully.` +
  `##[error]The process cannot access the file 'D:\a\_temp\_runner_file_commands\set_env_<guid>' because it is being used by another process.`
  The ubuntu-latest leg passes with `th_py=1` (no lock is taken on Linux).
- Actual (lci, Windows): the step passes, `outcomes=success-success`, `th_py=1`: lci reads the file and applies the line.
  WSL matches GitHub Linux.
- Same for GITHUB_OUTPUT and GITHUB_PATH (`fixtures/th-fc1` `hold.yml`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48279392293 job 148217572079): GitHub
  `outcomes=success-success-failure-failure-failure` (control writer that closes first: success; control background
  reader: success; held GITHUB_ENV, GITHUB_OUTPUT, GITHUB_PATH: failure, each with "Unable to process file command
  'env'/'output'/'path'" + "being used by another process"), `held_env=unset`, `held_out=''`, `held_path=no`. lci:
  `success-success-success-success-success`, `held_env=1`, `held_out=1`, `held_path=yes`.
- Cause: the runner reads GITHUB_ENV/OUTPUT/STATE with `File.ReadAllText` and GITHUB_PATH with `File.ReadAllLines`
  (`src/Runner.Worker/FileCommandManager.cs` `EnvFileKeyValuePairs.GetEnumerator`, `AddPathFileCommand`). They
  open with `FileShare.Read`, so the open fails while another handle has write access (python `open(..., "a")`
  shares read+write). `ProcessFiles` catches the exception and sets `CommandResult = Failed`. lci reads with
  `os.ReadFile` (`internal/executor/local.go` `localWorkspace.ReadFile`, called from `internal/runner/step.go`
  `readFileCommands`), which shares read+write(+delete) on Windows and succeeds.
- Linux variant (`fixtures/th-min-flock`, run https://github.com/sankalphs/lci-difftest/actions/runs/48280234806 job
  148220537968):

```yaml
      - id: lk
        if: runner.os == 'Linux'
        continue-on-error: true
        shell: bash
        run: |
          bash -c 'exec 9>>"$GITHUB_ENV"; echo "TH_FL=1" >&9; flock -x 9; touch "$RUNNER_TEMP/r_fl"; sleep 20' </dev/null >/dev/null 2>&1 &
          for i in $(seq 1 50); do [ -e "$RUNNER_TEMP/r_fl" ] && break; sleep 0.2; done
```

  Reproduce (WSL/Linux): `git clone -b fx/th-min-flock https://github.com/sankalphs/lci-difftest && cd lci-difftest &&
  lci run --json --no-cache`.
  GitHub ubuntu-latest: step `failure`, `th_fl=unset`, log "Unable to process file command 'env' successfully." +
  "The process cannot access the file '/home/runner/work/_temp/_runner_file_commands/set_env_<guid>' because it is
  being used by another process." (.NET on Unix takes `flock(LOCK_SH|LOCK_NB)` for `FileShare.Read`). lci (WSL):
  `success`, `th_fl=1`. Control `flock -s` (shared): success and applied on both. Also `th-fc2` `excl` (pwsh
  `[IO.File]::Open(..., 'Append', 'Write', 'None')` in a `Start-Process` child, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48279986822 job 148219682621): GitHub Linux `failure`,
  `excl_before=unset` (the whole file is lost, also lines the step wrote itself); lci `success`, `excl_before=1`,
  `excl=1`.
- Windows `FileShare.Read` writer (`th-fc2` `shr`, the .NET default share of a writing FileStream, job
  148219683039): GitHub `failure`, `shr=unset`; lci `success`, `shr=1`.
- Not a process-lifetime effect: the holder is alive when lci reads. Windows `th-fc2` `excl` (`FileShare.None`) fails
  the step in lci too (sharing violation); `th-fc1` `life` gives `s3_late_flag=yes` in lci on both OSes (a bash `&`
  child lives past the step end). So only the open mode / lock differs.
- Same root, lower impact: a held GITHUB_STEP_SUMMARY (`th-fc2` `sum`, Windows): GitHub keeps the step `success`,
  drops the summary and logs `##[error]Failed to create step summary using 'GITHUB_STEP_SUMMARY': The process cannot
  access the file ...`; lci also passes. By code, lci reads the summary with `os.ReadFile` and keeps it (the harness
  JSON does not hold the summary, so the kept content was not checked).
- Fix idea: on Windows, read the file command files with `CreateFile(GENERIC_READ, FILE_SHARE_READ)`, and on
  ERROR_SHARING_VIOLATION fail the step with the runner's text ("Unable to process file command '<name>'
  successfully." + "The process cannot access the file ... because it is being used by another process."). On Linux,
  take `flock(LOCK_SH|LOCK_NB)` on the opened file and fail the same way on EWOULDBLOCK.
- Main 4e2d132b: same (`localWorkspace.ReadFile` is still `os.ReadFile`; `readFileCommands` unchanged in this part).
- Not in ADR 0033 (5b2d0a9 text: it names decoding and "a bad file fails the step", nothing about open handles).
- Duplicate check: `gh issue list --search` "being used by another process", "sharing violation", "file command open",
  "held open", "ReadAllText" on sankalphs/lci and Sathvikar01/lci: no match (#122 is decoding; #74 is about
  `start /b` process lifetime, and a bash `&` / plain `Start-Process` child lives past the step on both sides).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| th-fc1 (hd, life, hold, unit) | finding 1 (`hold`); rest MATCH | MATCH | 48279392301 (hd), 48279392152 (life), 48279392293 (hold), 48279392323 (unit) |
| th-min-held | finding 1 | MATCH | 48279733500 |
| th-fc2 (scope: exclusive, FileShare.Read writer, held summary) | finding 1 (`shr`); `excl` matches | finding 1 Linux variant (`excl`) | 48279986822 |
| th-min-flock | MATCH (Linux-only steps skipped) | finding 1 (Linux) | 48280234806 |

## Comment candidates

None.

## Notes

- Prior coverage (not repeated): XJ, XH, WD, WN, VQ (`findings/xj.md`, `xh.md`, `wd.md`, `wn.md`, `vq.md`).
- Driver: `python findings/th_tool.py all <fixture>` (copy of `tf_tool.py`: one lci run at a time, private
  LCI_STATE_DIR/LCI_ACTIONS_DIR under %TEMP%/th-* and /tmp/th-*, memory check).
- Planted bugs (`th-fc1` `unit`): `app/version.txt` is `1.2.3` + CRLF (`-text`), so the output keeps the CR on Linux
  (`ver_len=6`) and not on Windows (`ver_len=5`); `mean` uses `//` (test fails on both). lci matched.
- `th-min-held` job `ps` (pwsh `Start-Process` writer) did not start on any side (my `-ArgumentList` quoting);
  `th-fc2` repeats it with `-EncodedCommand`.
- Runner side note: the current runner (`ExecutionContext.cs`) has background steps (`isBackground`, deferred
  outputs/env/PATH flushed at `wait`/`wait-all`). Not a parser topic; not tested.
- WSL ran normally for all fixtures.
- Coverage map of the task bullets:
  - Heredoc forms: delimiter with spaces, delimiter inside a value line, missing end, empty value, blank-lines value,
    two heredocs, `name=value<<EOF`, `name<<` empty delimiter, trailing line without newline: TH `hd` + XH/VQ/WN.
    CRLF from pwsh `Add-Content`/`Out-File` and cmd `echo`, UTF-8 BOM, UTF-16 (pwsh 5 `>>`): WN `winwr`/`pwshwr`
    (matching), decoding gaps = #122.
  - Simple form (`=` in value, odd/unicode/empty names, no `=`, blank lines, `NAME =value`, `foo`/`FOO` case,
    reserved names GITHUB_WORKSPACE/CI/NODE_OPTIONS/PATH): XH, WD, UX, VQ, WN (#432 blocked-name case fold).
  - GITHUB_PATH: relative (#330), spaces/`;`/`:` (VQ `ptools`), empty line, duplicates (#124, #431), order and
    composite (inner and after) and JS post (XH line 15 and 240), node `uses:` lookup (#610), quoted/blank-led (#568).
  - Replaced file: `rm`, truncate, `mv`, read-only (VQ), `chmod 000`, symlinks (WD); background writer and held
    handles: TH (finding 1).
  - Not tested: GITHUB_STATE held by a node action (same `readFileCommands` path as finding 1).

## Checked and matching

GitHub values from both legs; lci gave the same on Windows and WSL.

- Heredoc forms (`th-fc1` `hd.yml`, values compared as hex): delimiter with inner spaces (`END OF TEXT`), with a
  leading blank (` EOF`: the line `EOF` stays in the value), a tab delimiter, delimiters `<<`, `=`, `<E`; a value of
  only blank lines (`n<<E` + 3 blank lines = `\n\n`); delimiter text inside value lines (`Ea`, `aE`, `E E`) and a
  `n2=x` line inside the value (no `n2` output), a `m=1` line after the end; end delimiter at end of file without a
  newline (closes); `n=<<E` (plain value `<<E`); heredoc then `n=b` (last wins); NFC delimiter with an NFD value line
  (ordinal compare, value kept). GITHUB_ENV: inner-space delimiter and a blank-lines value (`\n`).
- Failing heredocs: a value line without newline at end of file (GitHub "EOF marker missing new line") and an end
  line `E ` (unclosed): step `failure` on both; the `pre=` line before applies on both.
- File lifecycle (`th-fc1` `life.yml`): GitHub does NOT delete the files of earlier steps (each step's
  `FileCommandManager` is a new instance, so `oldSuffix` is empty): in step 2 the step-1 files exist and the folder
  holds 2 files of each prefix, as in lci. A background process that writes to the step-1 GITHUB_ENV, GITHUB_OUTPUT
  and GITHUB_PATH 8 s after the step ends: nothing applies (env unset, output empty, PATH without the entry), on both.
  New GITHUB_ENV is empty at step start (size 0).
- Held files, controls (`th-fc1` `hold.yml`, `th-fc2`): a writer that closes before the step ends, and a background
  reader that holds GITHUB_ENV open read-only: success and applied on both OSes. Windows: a `FileShare.None`
  handle on GITHUB_ENV fails the step on both (`excl`; lines written before the step are lost on both).
- Linux: a background python that holds GITHUB_ENV/OUTPUT/PATH open for append (no lock): read and applied on both.

## Ruled out

- Nothing else differed.
