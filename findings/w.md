# Findings: prefix w (Windows env, paths, file-command encodings)

lci version: Windows `lci 0.0.0-dev+1bd0c06`, WSL bfbcbe4 (same tree).
All findings show on both OS (the decoder and the env code are shared), except where noted.

## 1. Workflow command files: lci decodes UTF-16 text that the runner does not (no BOM, odd last byte) and removes every U+FEFF

- OS: both
- Fixture: `w-min-utf16` (first seen in `w-enc-bytes`, markers `v_o16`, `v_o16e`, `w_e16`, `v_o16bb_b`, `v_o16fv`, `outcomes`; also `w-enc-win` job `state`, marker `state_nobom16`, for GITHUB_STATE)
- Minimal workflow (one probe of four shown; the fixture has all four):

```yaml
jobs:
  utf16:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - id: nobom            # UTF-16LE without a BOM (python 'utf-16-le')
        continue-on-error: true
        shell: python
        run: |
          import os
          open(os.environ['GITHUB_OUTPUT'], 'ab').write('a=abc\n'.encode('utf-16-le'))
      - id: odd              # UTF-16 with a BOM and one extra last byte
        continue-on-error: true
        shell: python
        run: |
          import os
          open(os.environ['GITHUB_OUTPUT'], 'ab').write('a=abc\n'.encode('utf-16') + b'x')
      - id: twobom           # two writes, each with its own BOM
        continue-on-error: true
        shell: python
        run: |
          import os
          with open(os.environ['GITHUB_OUTPUT'], 'ab') as f:
              f.write('a=1\n'.encode('utf-16')); f.write('b=2\n'.encode('utf-16'))
      - id: feff             # U+FEFF inside a value
        continue-on-error: true
        shell: python
        run: |
          import os
          open(os.environ['GITHUB_OUTPUT'], 'ab').write('a=x\ufeffy\n'.encode('utf-16'))
```

- Steps: `python harness/difftest.py all w-min-utf16`
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47672415505, both OS):
  - `nobom`: step fails, `##[error]Unable to process file command 'output' successfully.` / `##[error]Invalid format '\0'`. The runner reads the file with `File.ReadAllText`, which finds an encoding only from a BOM, so BOM-less UTF-16 is UTF-8 text with NULs. Same for GITHUB_ENV (`'env'`, `w-enc-bytes`) and GITHUB_STATE (`##[error]Unable to process file command 'state' successfully.` / `Invalid format '\0'` in the `w-enc-win` `state` job, run 47672574701; there the post step sees no `STATE_s`, lci gives `abc`).
  - `odd`: step fails, `Invalid format '\uFFFD'` (the extra byte decodes to U+FFFD on a line of its own).
  - `twobom`: passes, but `steps.twobom.outputs.b` is empty: the second BOM stays as U+FEFF, so the name is `\uFEFFb`.
  - `feff`: passes, value `x\uFEFFy` (3 chars).
- Actual (lci, Windows and WSL): all four pass. `nobom` gives `abc`, `odd` gives `abc`, `twobom` gives `b=2`, `feff` gives `xy`. outcomes `success,success,success,success` against GitHub `failure,failure,success,success`.
- Impact: a tool that writes UTF-16LE without a BOM (python `utf-16-le`, `[Text.Encoding]::Unicode.GetBytes`, a native Windows tool) passes in lci and fails on GitHub. Planted job `w-enc-bytes` `consume` (a script writes `version=1.2.3` as UTF-16LE, the next step checks it): GitHub `failure` at the write step, lci `success` (run 47672019900).
- Likely cause: `internal/runner/envfile.go:126` (`looksUTF16LE` heuristic: lci's own, not in .NET), `:148` (`utf16Decode` drops an odd last byte instead of giving U+FFFD), `:157` (`strings.ReplaceAll(s, "\uFEFF", "")` removes every U+FEFF; .NET removes only the leading BOM). The comment at `:110-112` says this is what `File.ReadAllText` does; it is not for these three cases.
- Not affected (match): UTF-16LE/BE with a BOM, UTF-32 with a BOM, a UTF-8 BOM, two UTF-8 BOMs, BOM-less UTF-16LE with `€` (lci's heuristic does not match it, so it fails on both sides), Windows PowerShell 5.1 `>>` and `Out-File`/`Add-Content` with `Unicode`, `BigEndianUnicode`, `UTF32`. Evidence for the fix: real PS 5.1 `>>` twice gives `b=2` on GitHub (`w-enc-win` `v_two_b`), so PS 5.1 does not write a second BOM; the strip of every U+FEFF at `envfile.go:157` is not needed for it.
- Duplicate check: "UTF-16", "BOM", "env file encoding" in sankalphs/lci and Sathvikar01/lci. Related: Sathvikar01 #908 (closed, UTF-32 BOMs), #126 (CRLF in multiline values). No match.

## 2. Invalid UTF-8 bytes in GITHUB_OUTPUT / GITHUB_ENV stay raw; the runner turns them into U+FFFD

- OS: both for outputs used in a script; Linux only for GITHUB_ENV (on Windows the env block conversion makes U+FFFD in both)
- Fixture: `w-min-badutf8` (first seen in `w-enc-bytes`, markers `olat_inline`, `v_olat`, `w_lat`)
- Minimal workflow:

```yaml
    steps:
      - id: w
        shell: python
        run: |
          import os
          open(os.environ['GITHUB_OUTPUT'], 'ab').write(b'a=caf\xe9\n')
          open(os.environ['GITHUB_ENV'], 'ab').write(b'W_LAT=caf\xe9\n')
      - shell: bash
        run: echo "DIFF::out_bytes=$(printf '%s' '${{ steps.w.outputs.a }}' | od -An -tx1 | tr -s ' \n' ' ')"
      - shell: bash
        run: echo "DIFF::env_bytes=$(printf '%s' "$W_LAT" | od -An -tx1 | tr -s ' \n' ' ')"
```

- Steps: `python harness/difftest.py all w-min-badutf8`
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47672420609): `out_bytes= 63 61 66 ef bf bd` (U+FFFD), `env_bytes= 63 61 66 ef bf bd` on both OS.
- Actual (lci): `out_bytes= 63 61 66 e9` on Windows and Linux; `env_bytes= 63 61 66 e9` on Linux (Windows matches).
- Real Windows tool (`w-winenv2` `ps51set`, run 47673166527): PS 5.1 `Set-Content -Path $env:GITHUB_OUTPUT -Value "a=caf$([char]0xe9)" -Encoding Default` / `-Encoding OEM`, then the output inline in bash: GitHub `63 61 66 ef bf bd` for both; lci `63 61 66 e9` (Default, cp1252) and `63 61 66 82` (OEM, cp437). Read through `env:` on Windows both sides give U+FFFD (match).
- Impact: Latin-1 / ANSI / OEM-codepage text from a legacy tool (cmd `echo`, PS 5.1 `Add-Content` default ANSI, old `git log` output) reaches later steps as the original bytes in lci, but as U+FFFD on GitHub. A step that works in lci (for example a cmd script that reads the byte back in the same codepage) shows `�` on GitHub.
- Not affected: an expression compare. `steps.w.outputs.a == format('caf{0}', fromJSON('"�"'))` is `true` on GitHub and in lci on both OS (marker `eq_fffd`), probably because lci's case-insensitive compare converts the bad byte. So the raw byte matters where the value is written out: into a script by `${{ }}`, and into the env on Linux.
- Likely cause: `internal/runner/envfile.go:129` (`return string(b)`) and `:116` (`string(b[3:])`) keep invalid UTF-8. .NET decoding replaces invalid sequences with U+FFFD. Fix idea: replace invalid bytes with U+FFFD after decoding (whether .NET gives one U+FFFD per bad byte or per run is not verified here; the probe has one bad byte).
- Duplicate check: "invalid UTF-8", "U+FFFD", "latin-1" in both repos: no match (Sathvikar01 #468 is about a log line cut inside a rune).

## 3. A NUL in an output or GITHUB_ENV value: lci cannot start the step (and every later step for GITHUB_ENV); GitHub cuts the value at the NUL

- OS: both
- Fixture: `w-min-nul-env` (first seen in `w-enc-win`, `report` step: a PS 5.1 `>>` after a UTF-8 write gives a value with NULs)
- Minimal workflow:

```yaml
    steps:
      - id: w
        shell: python
        run: |
          import os
          open(os.environ['GITHUB_OUTPUT'], 'ab').write(b'a=x\x00y\n')
      - id: use
        continue-on-error: true
        shell: bash
        env:
          V: ${{ steps.w.outputs.a }}
        run: echo "DIFF::v_bytes=$(printf '%s' "$V" | od -An -tx1)"
      - shell: python
        run: |
          import os
          open(os.environ['GITHUB_ENV'], 'ab').write(b'W_NUL=x\x00y\n')
      - id: next
        continue-on-error: true
        shell: bash
        run: echo "DIFF::w_bytes=$(printf '%s' "$W_NUL" | od -An -tx1)"
      - shell: bash
        run: echo "DIFF::outcomes=${{ steps.use.outcome }},${{ steps.next.outcome }}"
```

- Steps: `python harness/difftest.py all w-min-nul-env`
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47672425907, both OS): every step passes; `v_bytes= 78`, `w_bytes= 78` (the OS env block ends the value at the NUL); job `success`.
- Actual (lci, Windows and WSL): `##[error]shell bash at C:\Program Files\Git\bin\bash.exe could not start: exec: environment variable contains NUL` for `use`, for `next`, and for the last step (no continue-on-error): job `failure`. The GITHUB_ENV value stays in the job env, so every later step of the job fails to start.
- How it happens in practice: a Windows PowerShell 5.1 step writes UTF-8 to GITHUB_OUTPUT and then uses `>>`. The `w-enc-win` `mix` step does this; it fails on both sides (`Invalid format`), but the outputs before the bad line are kept. A later step with `continue-on-error` / `if: always()` that reads `join(steps.mix.outputs.*, ',')` ran on GitHub (value `m1,`) and could not start in lci. That the removed value held a NUL is inferred from the lci error; the file bytes were not inspected.
- Likely cause: the step env from `internal/runner/step.go:708` (`e.list()`) goes to `cmd.Env` in `internal/executor/local.go:207`; Go's `os/exec` refuses a NUL in the env. Fix idea: cut each env value at its first NUL before the process starts (what the OS / .NET env block gives).
- Duplicate check: "contains NUL", "NUL environment", "NUL in:title" in both repos: no match (#61 is the stdin NUL device; Sathvikar01 #897 is a `NUL` artifact name).

## 4. A GITHUB_PATH entry is added again when the PATH from GITHUB_ENV already starts with it; GitHub does not add it twice

- OS: both
- Fixture: `w-min-prepend` (first seen in `w-path`, job `planted`, marker `wpz_count`)
- Minimal workflow:

```yaml
    steps:
      - shell: python
        run: |
          import os
          d = os.path.join(os.environ['RUNNER_TEMP'], 'wpz')
          os.makedirs(d, exist_ok=True)
          open(os.environ['GITHUB_PATH'], 'a').write(d + '\n')
          open(os.environ['GITHUB_ENV'], 'a').write('PATH=' + d + os.pathsep + os.environ['PATH'] + '\n')
      - shell: python
        run: |
          import os
          parts = os.environ['PATH'].split(os.pathsep)
          print('DIFF::wpz_count=%d' % sum(p.endswith('wpz') for p in parts))
```

- Steps: `python harness/difftest.py all w-min-prepend`
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47672431134): `wpz_count=1`.
- Actual (lci, Windows and WSL): `wpz_count=2`.
- Rule seen on GitHub (`w-winenv2` `envcase`, run 47673166527): the entries are not added when the PATH already starts with all of them, newest first, plus the separator (`wq2_count=1`: the saved PATH began with `wq2;wq1;wp1;...`, the full GITHUB_PATH list). On Windows the compare ignores case (`wcase_count=1` on GitHub for an upper-case copy, lci 2); on Linux it does not (`wcase_count=2` on both). This matches the runner's `PathUtil.PrependPath` (from memory of the actions/runner source, not checked here).
- Impact: low; lookup order does not change. Each later step gets one extra copy of the entry (it does not grow from step to step). A script that checks PATH for duplicates (the planted `w-path/scripts/check.js`) fails only in lci.
- Likely cause: `internal/runner/step.go:754` `withPaths` always prepends; it has no "already first" check. Note: `shellLookupEnv` (`:740`) uses the same function.
- When it does not show: if a pwsh step saves PATH, pwsh has put `$PSHOME` first, so the PATH does not start with the entries and both sides add them again (w-path `prepend` job matches).
- Duplicate check: "PrependPath", "GITHUB_PATH duplicate", "PATH GITHUB_ENV" in both repos: no match (#59 is `github.path` in `env:`).

## Ruled out (not reported)

- Case-only file names in the repo (checkout on Windows): the harness copies a fixture from NTFS and runs `git add -A`, so a commit cannot hold `A.txt` and `a.txt`. Not testable with this harness (as exec bits in h.md).
- GITHUB_STEP_SUMMARY encodings: GitHub does not show the summary in the job log or the API, so there is no value to compare. lci decodes it with the same `decodeText` (`step.go:606`), so finding 1 and 2 apply to the attached summary too (not verified on GitHub).
- Long paths (> 260 chars, relative part 318 chars): `hashFiles`, `working-directory`, bash/pwsh in the tree, upload/download-artifact, cache save all match on Windows (w-longpath). The Linux leg differs only because WSL has no `node` (environment gap, exit 127).
- `working-directory: ~` runs on GitHub (both OS) and in lci; `$HOME` and `%USERPROFILE%` text fail on both; `wbin/../wbin/.` works on both (w-path `forms`). With `~` the step runs in the workspace, not in HOME, on both sides (w-winenv2 `tilde_is_home=False`, `tilde_in_ws=True`; `tilde_base` differs only by the clone dir name).
- `env:` with both `Path` and `PATH` in one map: GitHub refuses the workflow (startup failure, run 47673031451, no jobs); lci refuses it with `'PATH' is already defined` (exit 2). Match.
- Capital `Path=` in GITHUB_ENV, then GITHUB_PATH, on Windows; PATH order after GITHUB_PATH writes from cmd, bash and pwsh steps; a relative GITHUB_PATH entry (bash finds it in the workspace, not in a subdirectory; pwsh finds it); a `%RUNNER_TEMP%\pctdir` entry (cmd does not expand it, exit 9009): all match (w-winenv2).
- Artifact `path:` with backslashes and a drive letter (`${{ runner.temp }}\wart\*.txt`, `sub\**\*.log`, `!sub\skip\**`) and cache save/restore with a backslash path on Windows: the same files, outcomes and `cache-hit` on both sides. `dl_files` differs only in host directory names in the upload root (the least common ancestor of a temp and a workspace path).
- PS 5.1 `Set-Content -Encoding` `String`, `UTF8`, `Ascii`, `Unicode`, `UTF7` (fails on both): values match through `env:`. `Default` / `OEM` inline bytes: finding 2.
- `hashFiles` with backslash patterns: covered by d-hash `h_backslash` (MATCH); not repeated.
- Runner path forms on Windows (`runner.temp`, `runner.tool_cache`, `github.workspace`, `github.env`, the env vars, `$HOME`): backslashes, no trailing separator, expression form equal to the env var, on both sides.
- POSIX `$(pwd)/bin` written to GITHUB_PATH from bash on Windows: bash finds the tool, pwsh does not, on both sides. A quoted GITHUB_PATH entry with a trailing backslash: bash finds it, pwsh does not, on both sides.
- Lower-case `path=` in GITHUB_ENV on Windows, then GITHUB_PATH: the same PATH order on both sides (`order2`), and `env.path` / `env.PATH` agree.
- Windows PowerShell 5.1 file commands (`>>` twice, non-ASCII, `Out-File -Encoding BigEndianUnicode/UTF32 -Append`, `Add-Content -Encoding Unicode`, heredoc with `>>`, GITHUB_ENV and GITHUB_PATH with `>>`), cmd forms (`echo a=1 >>` keeps the trailing space, `(echo b=2)>>`, heredoc with `^<^<`), pwsh `>>` non-ASCII: see the w-enc-win row.
- Linux `exit 127` in `w-longpath` `long`, `w-enc-win` `planted`, `w-path` `planted`: WSL has no `node` (environment gap).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| w-enc-bytes | 10 diffs (findings 1, 2) | 12 diffs (findings 1, 2) | 47672019900 |
| w-enc-win (run 1) | report step could not start (finding 3) + `state_nobom16` (finding 1) | node missing; `state_nobom16` (finding 1) | 47672026072 |
| w-enc-win (rerun, NUL env lines removed) | 1 diff (`state_nobom16`, finding 1); all PS 5.1 / cmd / pwsh markers MATCH | 2 diffs (node missing; `state_nobom16`, finding 1) | 47672574701 |
| w-path | 1 diff (finding 4, planted) | 1 diff (node missing) | 47672030713 |
| w-longpath | MATCH | 1 diff (node missing) | 47672037262 |
| w-min-utf16 | 4 diffs (finding 1) | 4 diffs (finding 1) | 47672415505 |
| w-min-badutf8 | 1 diff (finding 2) | 2 diffs (finding 2) | 47672420609 |
| w-min-nul-env | 5 diffs (finding 3) | 5 diffs (finding 3) | 47672425907 |
| w-min-prepend | 1 diff (finding 4) | 1 diff (finding 4) | 47672431134 |
| w-winenv2 (run 1, `Path`+`PATH` in `env:`) | MATCH (both refuse the workflow) | MATCH (both refuse) | 47673031451 |
| w-winenv2 | 5 diffs (finding 4: `wq2_count`, `wcase_count`; finding 2: `default_bytes`, `oem_bytes`; `dl_files` host paths) | 3 diffs (finding 4 `wq2_count`; `dl_files`, `tilde_base` host paths) | 47673166527 |

Harness notes: the host ran low on memory twice (`WinError 1455` in `gh`, git clone `malloc failed` in `win`); the failed parts of w-winenv2 were rerun alone.
