# XY: locale, text encoding and output capture (lci 5b2d0a9 vs GitHub Actions)

lci version: Windows `lci 0.0.0-dev+5b2d0a9 (5b2d0a9df5d2..., windows/amd64)`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2 (linux/amd64)`.
The harness was started without `PYTHONIOENCODING` / `PYTHONUTF8`.

## 1. stdout and stderr share one pipe: a line fragment on one stream joins a workflow command on the other, so the command is lost (set-output, add-mask leaks the secret, ::error:: annotation)

OS: both.

The GitHub runner reads stdout and stderr as two streams, and splits each one into lines separately. lci gives the step one pipe for both
streams (`cmd.Stdout, cmd.Stderr = p.Output, p.Output`). When a program writes a fragment without a newline on one stream (a progress
text, a `printf`, a `print(..., end='')`), and then a complete workflow command on the other stream, lci logs one line such as
`progress...::set-output name=v::frag`. The command does not start at the beginning of that line, so lci does not run it:

- `::set-output`: the output is empty (GitHub sets it). Other held commands (`::save-state`, `::stop-commands`) use the same path (not tested).
- `::add-mask::`: the value is not masked, and the whole line `note: ::add-mask::sekrit42` goes into the lci log. GitHub masks the value
  and does not log the command. This leaks a value that the step wanted to hide.
- `::error::` / `::warning::`: no annotation in lci (GitHub has one).

Minimal workflow (`fixtures/xy-min-sharedpipe/.github/workflows/pipe.yml`):

```yaml
name: xy-min-sharedpipe
on: push
jobs:
  pipe:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      - id: a
        name: stdout fragment, then set-output on stderr
        run: |
          printf 'progress...'
          echo '::set-output name=v::frag' >&2
          echo done
      - name: stderr fragment, then add-mask on stdout
        run: |
          printf 'note: ' >&2
          echo '::add-mask::sekrit42'
          echo >&2
          echo "DIFF::seen=sekrit42"
      - name: stdout fragment, then error annotation on stderr
        run: |
          printf 'x'
          echo '::error::frag annotation' >&2
          echo
      - run: echo "DIFF::v=${{ steps.a.outputs.v }}"
```

Steps to reproduce:

```
git clone -b fx/xy-min-sharedpipe https://github.com/sankalphs/lci-difftest.git p && cd p
git update-ref -d refs/remotes/origin/fx/xy-min-sharedpipe
lci run --json --os-policy strict --no-cache
lci logs   # or read .git/lci/runs/<id>/pipe.yml/pipe/1/2.log
```

Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47776035482, both OS):
`DIFF::v=frag`, `DIFF::seen=***`, an error annotation `frag annotation`. The log has `progress...done` and `note: ` as their own lines.

Actual (lci, Windows and WSL): `DIFF::v=` (empty), `DIFF::seen=sekrit42`, no annotation. Step logs (raw bytes, the same on Windows and WSL):
`progress...::set-output name=v::frag\ndone\n`, `note: ::add-mask::sekrit42\n\nDIFF::seen=sekrit42\n`, `x::error::frag annotation\n\n`.
Also in the fuzz fixture `xy-stream` (cases `frag_out_err`, `frag_err_out`, `frag_mask`, `frag_error`; run 47775656434).

Note: complete lines on the two streams stay correct in lci. Only a fragment that is not yet ended by a newline joins the other
stream. The GitHub order of lines across the two streams is not stable, so only the lost command is a finding, not the order.

Likely cause: `internal/executor/local.go:211` gives one writer to stdout and stderr, so `os/exec` uses one pipe, and
`stepOutput.Write` (`internal/runner/output.go:232`) splits that one byte stream into lines. A fix needs two `stepOutput` line
buffers (one per stream) that share the masker, outputs and annotations. `internal/executor/docker.go:643` does the same for
container steps.

Duplicate check: `gh issue list --state all --search` "stderr", "stdout stderr", "stdout and stderr", "same line", "partial line",
"interleav", "merged", "combined output" on sankalphs/lci and Sathvikar01/lci: no match (Sathvikar01 #560 is about >64 KiB commands). No ADR (0030, 0031, 0033) says the streams are joined on purpose.

## 2. A byte order mark at the start of a step's stdout or stderr: GitHub drops it (UTF-8) or decodes the stream with it (UTF-16/UTF-32); lci keeps the bytes, so the first command is lost

OS: both.

The runner reads each output stream with a .NET `StreamReader` that detects a byte order mark at the start of the stream. A UTF-8
BOM is removed. A UTF-16 LE/BE or UTF-32 LE BOM switches the decoder, so the rest of that stream is read as UTF-16/UTF-32 text.
lci reads raw bytes and removes no BOM. A command on the first line after the BOM is not run (the line starts with U+FEFF or with
NUL bytes), and the BOM stays in the lci log. A realistic trigger is `cat` / `type` of a UTF-8 file with a BOM (made by Windows
tools) whose first line is a workflow command, or a program that writes a UTF-8 or UTF-16 preamble to stdout.

Minimal workflow (`fixtures/xy-min-streambom/.github/workflows/bom.yml`; `out-bom.txt` is `EF BB BF` + `::set-output name=v::file\n`):

```yaml
name: xy-min-streambom
on: push
jobs:
  bom:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - id: u8
        run: printf '\xef\xbb\xbf::set-output name=v::bom8\n'
      - id: u8err
        run: printf '\xef\xbb\xbf::set-output name=v::bom8err\n' >&2
      - id: file
        run: cat out-bom.txt
      - id: u16
        run: python -c "import os; os.write(1, b'\xff\xfe' + '::set-output name=v::u16\n'.encode('utf-16-le'))"
      # The fixture also has a Windows-only `ps5` control step (see "Controls" below).
      - run: |
          echo "DIFF::u8=${{ steps.u8.outputs.v }}"
          echo "DIFF::u8err=${{ steps.u8err.outputs.v }}"
          echo "DIFF::file=${{ steps.file.outputs.v }}"
          echo "DIFF::u16=${{ steps.u16.outputs.v }}"
```

Steps to reproduce: as in finding 1, with branch `fx/xy-min-streambom`.

Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47776042282, both OS): `u8=bom8`, `u8err=bom8err`,
`file=file`, `u16=u16`. In the fuzz run (47775656434) also UTF-16 BE (`FE FF`) and UTF-32 LE (`FF FE 00 00`) BOMs set the output,
and after `EF BB BF hello` the GitHub log line is `hello` (no BOM).

Actual (lci, Windows and WSL): all four outputs empty. The step logs keep the raw bytes (the same on Windows and WSL): `\xef\xbb\xbf::set-output name=v::bom8\n`,
and for UTF-16 `\xff\xfe:\x00:\x00s\x00e\x00...` (NUL bytes in the log).

Controls that match: a UTF-8 BOM in the middle of the stream (after a first line) is kept and not trimmed on both sides
(`bom8_mid`). Windows PowerShell 5.1 with `[Console]::OutputEncoding = [Text.Encoding]::UTF8` writes no BOM to the redirected
stdout: `ps5` matches.

Likely cause: `internal/runner/output.go:232` (`stepOutput.Write`) has no start-of-stream state, and `splitCommand`
(`output.go:538`) trims only `unicode.IsSpace`, which does not include U+FEFF. lci already strips BOMs in file commands
(`decodeText`, ADR 0033) but not in the stdout/stderr streams.

Duplicate check: "BOM", "byte order mark", "UTF-16 stdout", "encoding" on sankalphs/lci and Sathvikar01/lci: only #122 (file commands
GITHUB_OUTPUT/ENV/STATE, not stdout) and #285/Sathvikar01 #908/#378 (workflow and command files). No match for the output stream.
Related: #122.

## 3. Invalid UTF-8 in stdout workflow commands stays raw in lci; GitHub decodes the stream and gets U+FFFD (set-output values, add-mask matching, log text)

OS: both.

The runner decodes step output as UTF-8 before it parses workflow commands, so every invalid byte sequence becomes U+FFFD (EF BF BD).
lci parses raw bytes. So:

- `::set-output name=v::caf\xe9` (a cp1252 / Latin-1 byte): GitHub `caf` + U+FFFD (`636166efbfbd`), lci `caf\xe9` (`636166e9`).
- A cut sequence `x\xe2\x82`: GitHub one U+FFFD (`78efbfbd`); lci raw `78e282`. When the value then goes through `env:` on Windows,
  Go's UTF-16 conversion makes two U+FFFD (`78efbfbdefbfbd`), so even the env value differs.
- `::add-mask::\xfe\xfd` and a later line `q\xfc\xfbq`: on GitHub both decode to the same U+FFFD text, so the line is masked (`q***q`);
  lci compares raw bytes and logs `q\xfc\xfbq` (not masked).
- Plain log lines keep the raw bytes in the lci log (seen on both hosts). That the GitHub log has U+FFFD there is inferred from the
  output values: the only such line in the fixtures was masked.

Minimal workflow (`fixtures/xy-min-badutf8-cmd/.github/workflows/bad.yml`):

```yaml
name: xy-min-badutf8-cmd
on: push
jobs:
  bad:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      - id: a
        run: printf '::set-output name=v::caf\xe9\n'
      - id: b
        run: printf '::set-output name=v::x\xe2\x82\n'
      - run: |
          printf '::add-mask::\xfe\xfd\n'
          printf 'DIFF::seen=q\xfc\xfbq\n'
      - run: |
          h() { printf '%s' "$1" | od -An -tx1 | tr -d ' \n'; }
          echo "DIFF::a=$(h '${{ steps.a.outputs.v }}')"
          echo "DIFF::b=$(h '${{ steps.b.outputs.v }}')"
```

Steps to reproduce: as in finding 1, with branch `fx/xy-min-badutf8-cmd`.

Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47776048892, both OS): `a=636166efbfbd`, `b=78efbfbd`,
`seen=q***q`.

Actual (lci, Windows and WSL): `a=636166e9`, `b=78e282`, `seen=q\xfc\xfbq` (raw bytes in the step log on both hosts).

Likely cause: `internal/runner/output.go:281` (`stepOutput.flush`) passes `string(o.buf)` to `command` and the masker with no
UTF-8 decoding. A fix needs the .NET rule: one U+FFFD per maximal invalid subsequence. No Go built-in does that:
`strings.ToValidUTF8` makes one U+FFFD per run of invalid bytes, and a per-byte conversion (as in the Windows env value above)
makes one per byte. This is the stdout path;
#122 is the same rule for the file commands (`decodeText`, `internal/runner/step.go`).

Duplicate check: "invalid UTF-8", "U+FFFD", "set-output UTF-8" on sankalphs/lci and Sathvikar01/lci: only #122 (file commands)
and Sathvikar01 #468 (64 KiB cut splits a rune). Related to #122; a separate site. The orchestrator may prefer a comment on #122.

## Ruled out (not reported)

- Windows console code page 437 in steps (GitHub 65001): `chcp` in cmd and Git bash, `[Console]::OutputEncoding/InputEncoding` in
  pwsh and Windows PowerShell, `GetConsoleOutputCP` in Python, and pwsh decoding native UTF-8 output as cp437
  (`pwsh.native_hex` `636166ce98` vs `636166efbfbd`): #144.
- Host time zone (IST, GitHub UTC: `date +%Z%z`, Python `localtime`, Node `getTimezoneOffset`, `[TimeZoneInfo]::Local`) and host
  culture (`en-IN`, GitHub `en-US`: `Get-Culture`, Node `Intl` locale): host environment (ADR 0032, the host environment is the
  lowest layer). A test that formats local dates can pass on GitHub and fail locally; lci could set `TZ=UTC` as an enhancement,
  but that is a design question, not a wrong value.
- Linux `TERM` (GitHub `dumb`, lci the host `xterm-256color`): host environment, ADR 0032 (as in xn.md). All other env probes match:
  `LANG`, `LC_ALL`, `LC_CTYPE`, `LANGUAGE`, `COLUMNS`, `LINES`, `NO_COLOR`, `FORCE_COLOR`, `CLICOLOR`, `CI`, `GITHUB_ACTIONS`, `TZ`,
  `PYTHONIOENCODING`, `PYTHONUTF8`, Python stdout/stderr encoding, preferred encoding, `GetACP`/`GetOEMCP`, `$OutputEncoding`.
- isatty: stdout and stderr are not terminals on both sides (bash `-t 1`/`-t 2`, Python `os.isatty`, Node `isTTY`,
  `[Console]::IsOutputRedirected`), so `--color=auto` tools behave the same. stdin is #61.
- Valid unusual UTF-8 in set-output (combining mark, ZWJ emoji, Hebrew, U+2028, U+0085, U+00A0): match. Leading U+00A0, U+3000,
  U+0085, VT/FF before `::` are trimmed on both sides; U+001F, U+200B and ESC (`\e[0m::...`) are not trimmed on both sides; ESC in
  a value is kept on both sides.
- `ws_feff_mid` (`x\n` then `U+FEFF::set-output`): GitHub Windows set the output, GitHub Linux did not. This is likely a runner quirk:
  .NET `StreamReader` keeps BOM detection on when its first read returns exactly 2 bytes, so a BOM at the start of the second read
  is also removed. It depends on pipe timing; not an lci bug.
- Logs: ANSI escape sequences are kept on both sides; a mid-stream BOM is kept on both sides. 100,000 lines printed quickly:
  100,000 `line N` lines in the lci Windows step log and in the GitHub ubuntu-latest job log (different OS legs); `many.end`
  matches on all four legs. Lines over 64 KiB are cut by lci (ADR 0033, Sathvikar01 #468/#560) and a ~1 MB line hangs the
  GitHub job (h.md): not retested.
- `xy-stream` `planted (windows-latest)`: GitHub cancelled it (fail-fast after the Linux leg failed); lci with `--os-policy strict`
  runs only the Windows leg. Harness artifact.
- `::group::` markers: not retested. Nested groups and a stray `::endgroup::` are covered by xj.md, 3,000 groups by v.md. GitHub
  does not expose rendered groups in the API.
- Valid emoji, combining marks and RTL text through `GITHUB_OUTPUT` / `GITHUB_ENV`: not rerun here (only stdout `::set-output`
  and step `env:`). Covered by d-unicode (d.md), w.md and xh.md (Unicode and emoji values with python/bash/pwsh/cmd readers).
- Not tested: `cmd /c echo` of non-ASCII (it would be #144); `GITHUB_STEP_SUMMARY` (not comparable, w.md); pytest
  `--color=auto`, `ls --color=auto`, git and chalk colour were not run. The same behaviour is inferred from isatty false on both
  sides and the env probes; Linux `TERM` is the only colour-related env diff.
- `bad8_name` (`::set-output name=n\xff::v1`): `toJSON(steps.x.outputs)` matches (Go and .NET both print U+FFFD in JSON).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| xy-env | 17 diffs: #144 code page (9), host time zone/culture (8) | 1 diff: host `TERM` (ADR 0032) | https://github.com/sankalphs/lci-difftest/actions/runs/47775649838 |
| xy-stream (27 cases) | 23 diffs: findings 1, 2, 3; `ws_feff_mid` runner quirk; planted fail-fast artifact | 22 diffs: findings 1, 2, 3 | https://github.com/sankalphs/lci-difftest/actions/runs/47775656434 |
| xy-min-sharedpipe | 2 diffs + 1 annotation (finding 1) | 2 diffs + 1 annotation (finding 1) | https://github.com/sankalphs/lci-difftest/actions/runs/47776035482 |
| xy-min-streambom | 4 diffs (finding 2); `ps5` matches | 4 diffs (finding 2) | https://github.com/sankalphs/lci-difftest/actions/runs/47776042282 |
| xy-min-badutf8-cmd | 3 diffs (finding 3) | 3 diffs (finding 3) | https://github.com/sankalphs/lci-difftest/actions/runs/47776048892 |

Harness note: the first Windows leg of xy-env failed in `git clone` (`malloc failed`, 1 GB `http.postBuffer`); it was rerun alone
with `difftest.py win xy-env`.

Status: done.
