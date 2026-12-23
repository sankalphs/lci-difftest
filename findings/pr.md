# PR: what the step log contains, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. Tool: `findings/pr_cmp.py <fixture> [-v] [-r]` downloads the
GitHub job logs, strips the timestamps, splits both logs at `@@<key>` lines and compares line by line (`-r`: without turning `::error::x` into
`##[error]x`). This file and `issues-pr.json` are written by `findings/pr_write.py`.

By design (ADRs), not reported: `::group::`, `::error::` ... stay in the log as raw commands (0033), `::debug::` lines stay (0032), a line over
64 KiB is cut into parts (0033), the order of stdout and stderr is not fixed (0033), no `Run ...` header, lci's own lines (`running with node ...`,
`step 1 (...) of ./act failed`, `##[group]Run` for inner steps), more masked forms than GitHub (Go-quoted `\u00e9`, #345), late masks in annotations.

## 1. Secret leak: a masked value with `%` (or a `pwd=` / token pattern after a line break) in `::error::`, `::warning::`, `::group::` or `::debug::` text is printed unmasked in the step log, `lci logs` and `failures[].tail`; GitHub masks the unescaped text

- Key pr1. OS: linux. Severity: high (secret leak).
- Duplicate check: none open. #32 (encoded forms of a mask) and #512/#515 (built-in patterns) are closed and are about plain text; #358 is about annotation properties; #620 is the `::stop-commands::` token only.

`@actions/core` escapes `%`, CR and LF in every command it prints (`%` -> `%25`, LF -> `%0A`). lci logs the raw command line and masks that text, so a value that the escape changes is not found. GitHub unescapes the command, then masks, then logs `##[error]...`.

Minimal workflow (fixture `pr-min-cmdmask`, dummy secrets):

```yaml
# .github/workflows/w.yml
on: push
jobs:
  toolkit:                          # core.setSecret + core.setFailed
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: ./act
  shell:
    runs-on: ubuntu-latest
    steps:
      - run: |
          s='pw%41/x=7'             # dummy secret; esc is what @actions/core sends
          esc=$(printf %s "$s" | sed 's/%/%25/g')
          echo "@@shell"
          echo "::add-mask::$esc"
          echo "plain $s"
          echo "::error::token $esc is not valid"
          echo "::warning::token $esc is old"
          echo "::group::login with $esc"
          echo "::endgroup::"
          exit 1
  builtin:                          # no secret registered: GitHub's own masks (ADR 0130)
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "@@builtin"
          echo "::error::Login failed%0Apassword=hunter2dummy"
          exit 1

// act/main.js (node24 action)
// the same text as @actions/core: setSecret(s), startGroup, setFailed(message)
const esc = s => s.replace(/%/g, '%25').replace(/\r/g, '%0D').replace(/\n/g, '%0A')
const s = 'n0de%2Fsec/ret=='   // dummy secret
console.log('@@toolkit')
console.log('::add-mask::' + esc(s))
console.log('plain ' + s)
console.log('::group::' + esc('login with ' + s)); console.log('::endgroup::')
console.log('::error::' + esc('Request failed: token ' + s + ' is not valid'))
process.exitCode = 1
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51265358856

```text
toolkit:  ##[group]login with ***
          ##[error]Request failed: token *** is not valid
shell:    ##[error]token *** is not valid
          ##[warning]token *** is old
          ##[group]login with ***
builtin:  ##[error]Login failed
          ***
```

**Actual (lci):** the same text in the log file, in `lci logs` and in `failures[].tail` of `run --json`:

```text
toolkit:  ::group::login with n0de%252Fsec/ret==
          ::error::Request failed: token n0de%252Fsec/ret== is not valid
shell:    ::error::token pw%2541/x=7 is not valid
          ::warning::token pw%2541/x=7 is old
          ::group::login with pw%2541/x=7
builtin:  ::error::Login failed%0Apassword=hunter2dummy
```

A plain `echo` of the same value is `***` on both sides, and `annotations[].message` is masked in lci. So `core.setSecret(s)` followed by `core.setFailed(error)`, `core.error`, `core.warning`, `core.startGroup` or `core.debug` leaks `s` (only `%25` for `%`) into the JSON that an agent reads.

Which values: a registered value with a `%` and one more character that a URI escape changes (`/`, `=`, `+`, `:`, a space, ...). With `%` alone the URI form of the mask (#32) finds it by chance. The legacy form leaks for `;`, `]` and `%` (`##[error]x ab%3Bcd%5Def/g`, job `m_semi` of `pr-mask1`, https://github.com/sankalphs/lci-difftest/actions/runs/51263489295). The built-in masks (ADR 0130) miss `password=`, `pwd=` and other patterns with a word-start rule after `%0A`, because the `A` of `%0A` is a word character: any multi-line `core.error` text with such a line. `::debug::` lines are not in the GitHub log at all (no step debug); lci logs them (ADR 0032), so they leak too.

**Likely cause:** `internal/runner/output.go`: `command` returns false for `error`, `warning`, `notice`, `group` and `debug`, and `flush` emits the raw line; `write` masks this raw text (`masker.maskSkip`). `failures.go:failures` masks the tail again, also in raw form. Mask the unescaped data (and escape it again, or log the `##[error]` form as the runner does).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pr-min-cmdmask   # pushes fx/pr-min-cmdmask, runs lci, compares
python3 findings/pr_cmp.py pr-min-cmdmask -v       # compares the step log text line by line
# or by hand
git clone -q -b fx/pr-min-cmdmask https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pr-min-cmdmask
lci run --json --os-policy strict --no-cache   # failures[].tail holds the values
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), `LCI_DOCKER=0`. 5b2d0a9 prints the registered values too, so this is not "(main only)".

## 2. (main only) Secret leak: `::add-mask::` on stderr, then a stdout line of 64 KiB or more: the first part of the line is masked too early and the secret is printed in 10 to 20 % of the cases (rest of #570)

- Key pr2. OS: linux. Severity: high (secret leak, timing).
- Duplicate check: #570 (closed) fixed this for lines below 64 KiB with a 200 ms wait. The wait does not cover the two paths below.

Minimal workflow (fixture `pr-min-longmask2`, dummy values):

```yaml
# .github/workflows/w.yml
on: push
jobs:
  long:                             # 200 masks on stderr, each before a 70 KB stdout line with the value
    runs-on: ubuntu-latest
    steps:
      - shell: python
        run: |
          import os, time
          os.write(1, b'@@long\n')
          for i in range(200):
              os.write(2, b'::add-mask::dummy-token-%d-x\n' % i)
              os.write(1, b'cfg%d token=dummy-token-%d-x ' % (i, i) + b'0' * 70000 + b'\n')
              time.sleep(0.05)
  short:                            # control: the same with a short line (#570)
    runs-on: ubuntu-latest
    steps:
      - shell: python
        run: |
          import os, time
          os.write(1, b'@@short\n')
          for i in range(200):
              os.write(2, b'::add-mask::dummy-token-%d-x\n' % i)
              os.write(1, b'cfg%d token=dummy-token-%d-x end\n' % (i, i))
              time.sleep(0.05)
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51266382836: 0 of 200 values are visible in job `long` and 0 of 200 in job `short`.

**Actual (lci main), log of job `long`, 3 runs:** 39, 18 and 21 of 200 values are visible (`cfg7 token=dummy-token-7-x 000...`). Job `short` (the case of #570): 0 of 200 in each run. A plain bash form with a 0.5 s pause (10 values, 3 runs) showed 2 of 30. Such a line is a minified JSON or a base64 dump that a tool prints right after it masked a value in it.

**Likely cause:** `internal/runner/output.go:feed`: a line over `maxLine` is cut by `cutLine`, which masks the part at once, and `writeLine` emits it with `raw` not set. `write` masks only `raw` lines after `crossStreamHold` (200 ms), so a mask of the other stream that lci reads some microseconds later does not reach the part. The part must wait unmasked (or be masked again in `write`).

The same happens to lci's own lines that quote a command: `issue` masks its text at once. `echo "::add-mask::$t" >&2; echo "::set-env name=T::$t"` logs `##[error]Unable to process command '::set-env name=T::<value>' successfully.` with the value in 173, 181 and 181 of 200 cases in lci main and in 0 of 200 in 5b2d0a9. GitHub has a small race there as well: 2 of 200 (fixture `pr-issuemask`, https://github.com/sankalphs/lci-difftest/actions/runs/51266918710).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pr-min-longmask2   # pushes fx/pr-min-longmask2, runs lci, compares
python3 findings/pr_cmp.py pr-min-longmask2 -v       # compares the step log text line by line
# or by hand
git clone -q -b fx/pr-min-longmask2 https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pr-min-longmask2
lci run --json --os-policy strict --no-cache
lci logs long --tail 0 | grep -c token=dummy   # GitHub: 0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), `LCI_DOCKER=0`. 5b2d0a9 shows 0 of 200 in each of 3 runs: both paths are main only (577c6d7, the fix of #570, and 705cc1e, one pipe per stream).

## 3. (main only) `failures[].tail` loses an error line: a progress bar on stderr (`\r`) overwrites the last tail line also when that line came from stdout

- Key pr3. OS: linux. Severity: medium.
- Duplicate check: none. #236 (closed) and ADR 0033 want a line after a lone `\r` to replace the line before it, "as a terminal shows it"; here it replaces a line of the other stream, which no terminal does.

Minimal workflow (fixture `pr-min-tailstream`):

```yaml
# .github/workflows/w.yml
on: push
jobs:
  dl:
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "@@dl"
          printf '40%%\r' >&2; sleep 0.5
          echo "FATAL: checksum of lib.tar.gz does not match"; sleep 0.5
          printf '100%%\r' >&2; sleep 0.5
          exit 1
```

**Expected:** the GitHub log has `40%`, `FATAL: checksum of lib.tar.gz does not match`, `100%`: https://github.com/sankalphs/lci-difftest/actions/runs/51265363697. The log file of lci has the three lines too. The tail in the JSON is what an agent reads first; ADR 0033 drops only the old states of the progress bar from it.

**Actual (lci main, 3 of 3 runs):** `"tail": ["@@dl", "40%", "100%"]`. The only line that tells why the step failed is gone, and the old progress state is kept.

This is the normal output of a download or build tool: progress with `\r` on stderr (curl, wget, pip, git, npm, docker), messages on stdout, or a parallel task that prints its error while another one draws its bar.

**Likely cause:** `internal/runner/output.go`: `overwrite` is kept per stream (`lineStream.overwrite`), but `write` replaces `o.tail[len(o.tail)-1]`, the last line of both streams. Replace only when the last tail line came from the same stream (`heldLine.stream`), else replace that stream's own last line or append.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pr-min-tailstream   # pushes fx/pr-min-tailstream, runs lci, compares
python3 findings/pr_cmp.py pr-min-tailstream -v       # compares the step log text line by line
# or by hand
git clone -q -b fx/pr-min-tailstream https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pr-min-tailstream
lci run --json --os-policy strict --no-cache   # result.failures[0].tail
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), `LCI_DOCKER=0`. 5b2d0a9 gives `["@@dl", "FATAL: checksum of lib.tar.gz does not match", "100%"]`, so this is main only (52276f1 and 705cc1e split the lines and the streams).

## 4. (main only) Composite action step: every state of a `\r` progress bar takes a line of `failures[].tail`, so 30 updates push the error out (a job step keeps only the last state)

- Key pr4. OS: linux. Severity: medium-low.
- Duplicate check: none. The rule is in ADR 0033; it is not applied to the inner steps of a composite action.

Minimal workflow (fixture `pr-min-tailcomp`):

```yaml
# .github/workflows/w.yml
on: push
jobs:
  comp:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: ./act
  step:                             # the same script as a job step
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: bash act/t.sh
# act/action.yml
name: t
runs:
  using: composite
  steps:
    - {shell: bash, run: bash act/t.sh}
# act/t.sh
echo "@@t"
echo "FATAL: test_login failed"
for i in $(seq 100); do printf 'upload report %d%%\r' "$i"; done
echo
exit 1
```

**Expected:** the two jobs run the same script, and their GitHub logs have the same lines, `FATAL: test_login failed` included: https://github.com/sankalphs/lci-difftest/actions/runs/51265369442. Job `step` in lci: `"tail": ["@@t", "FATAL: test_login failed", "upload report 100%"]` (ADR 0033: a progress bar keeps its last state).

**Actual (lci main), job `comp`:** 25 lines, `upload report 79%` ... `upload report 100%`, then `##[error]Process completed with exit code 1.`, `##[endgroup]` and `##[error]step 1 (...) of ./act failed with exit code 1`. `FATAL: test_login failed` is not in the JSON.

**Likely cause:** `internal/runner/action.go:lineWriter.Write` passes each line of an inner step to `maskedLine` of the job step's output and loses the `overwrite` flag of the line (`heldLine.overwrite`). The post steps of a composite action (`postExec`, `lr.group`) use the same writer.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pr-min-tailcomp   # pushes fx/pr-min-tailcomp, runs lci, compares
python3 findings/pr_cmp.py pr-min-tailcomp -v       # compares the step log text line by line
# or by hand
git clone -q -b fx/pr-min-tailcomp https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pr-min-tailcomp
lci run --json --os-policy strict --no-cache   # result.failures[].tail
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), `LCI_DOCKER=0`. 5b2d0a9 gives `##[group]Run bash act/t.sh`, `@@t`, `FATAL: test_login failed`, `upload report 100%`, ... for `comp`, so this is main only.

## 5. (low) `failures[].tail` fills up with `::debug::` lines, which GitHub does not show, and with blank lines: the error above them is not in the JSON

- Key pr5. OS: linux. Severity: low.
- Duplicate check: none. ADR 0004/0036 define the tail as the last 30 log lines and ADR 0032 keeps `::debug::` lines in the log; no ADR says that they should count in the tail.

Minimal workflow (fixture `pr-min-taildebug`):

```yaml
# .github/workflows/w.yml
on: push
jobs:
  debug:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: ./act
  blank:                            # blank lines at the end use up the 30 lines too
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "@@blank"
          echo "FATAL: test_login failed"
          for i in $(seq 35); do echo; done
          exit 1

// act/main.js (node24 action)
// @actions/core debug() always writes the line; the runner drops it without step debug
console.log('@@debug')
console.log('FATAL: no file matches dist/*.whl')
for (let i = 1; i <= 35; i++) console.log(`::debug::implicitDescendants search path ${i}`)
process.exitCode = 1
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51265852625. The log of the action step has one line of the action: `FATAL: no file matches dist/*.whl`. `core.debug()` always writes its line to stdout, and the runner drops it when step debug is off. `@actions/glob`, `@actions/cache` and `@actions/tool-cache` write many of them.

**Actual (lci):** job `debug`: the tail is 11 lines `::debug::implicitDescendants search path 25` ... `35`; the FATAL line is not there. Job `blank`: the tail is 30 empty strings. In both cases `error` is empty, so the JSON does not tell the cause and the agent must run `lci logs`.

Suggestion: leave `::debug::` / `##[debug]` lines out of the tail when step debug is off, and do not count blank lines (or lines with only ANSI codes) at the end of it. The log file can stay as it is.

**Likely cause:** `internal/runner/output.go:write` (every logged line goes to `o.tail`; `heldLine.noTail` is there already) and `internal/runner/failures.go:cutTail`.

Other text differences of the log that change no meaning, for the record (no separate issues): lci logs the raw command (`::error::a%0Ab`) where GitHub logs `##[error]a` and `b`; `::warning::` with a message of blanks only gives `##[warning]` on GitHub and no line in lci; GitHub drops the text before a `##[error]` in the middle of a line, lci keeps it; text after `::endgroup::` is dropped on GitHub.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pr-min-taildebug   # pushes fx/pr-min-taildebug, runs lci, compares
python3 findings/pr_cmp.py pr-min-taildebug -v       # compares the step log text line by line
# or by hand
git clone -q -b fx/pr-min-taildebug https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pr-min-taildebug
lci run --json --os-policy strict --no-cache   # result.failures[].tail
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), `LCI_DOCKER=0`. 5b2d0a9 behaves the same, so this is not "(main only)".

## Fixtures

| fixture | linux | run |
|---|---|---|
| pr-log1 | MATCH in 3 of 4 jobs (`jobtimeout`: other error text); job `text` hung on GitHub (see Notes) | https://github.com/sankalphs/lci-difftest/actions/runs/51263482099 |
| pr-log2 | MATCH except the 64 KiB cut and stream order | https://github.com/sankalphs/lci-difftest/actions/runs/51264859876 |
| pr-order | same amount of disorder on both sides | https://github.com/sankalphs/lci-difftest/actions/runs/51264865350 |
| pr-mask1 | pr1 | https://github.com/sankalphs/lci-difftest/actions/runs/51263489295 |
| pr-mask2 | pr1, else MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/51264994682 |
| pr-act | MATCH except known text (paths, node version, `##[start-action]` lines) | https://github.com/sankalphs/lci-difftest/actions/runs/51265294149 |
| pr-issuemask | pr2, second path | https://github.com/sankalphs/lci-difftest/actions/runs/51266918710 |
| pr-min-cmdmask | pr1 | https://github.com/sankalphs/lci-difftest/actions/runs/51265358856 |
| pr-min-longmask2 | pr2 | https://github.com/sankalphs/lci-difftest/actions/runs/51266382836 |
| pr-min-tailstream | pr3 | https://github.com/sankalphs/lci-difftest/actions/runs/51265363697 |
| pr-min-tailcomp | pr4 | https://github.com/sankalphs/lci-difftest/actions/runs/51265369442 |
| pr-min-taildebug | pr5 | https://github.com/sankalphs/lci-difftest/actions/runs/51265852625 |

`report.md` says MATCH for most of them: the harness does not compare log text. Obsolete branch: `fx/pr-min-longmask` (weaker form of pr2).

## Matched

- Text: partial last lines, a line written in parts, empty and blank lines, CR / CRLF / CR CR LF, tabs, all control characters with NUL, U+0085,
  U+2028, ANSI and OSC 8 codes, invalid UTF-8, BOM, UTF-16 with BOM on stdout, UTF-16 without BOM, emoji written byte by byte, 20,000 lines.
- Commands: unknown commands, leading blanks and tabs, commands in the middle of a line, `:: error::`, `::error`, `##[...]` forms,
  `::echo::on/off`, `::stop-commands::`, nested groups, refused commands.
- Masks: multi-line values, base64 at 3 offsets, JSON / URI / XML forms, a value split over writes and over 64 KiB, split over two lines (not
  masked on both), overlapping and one-character values, late masks, CRLF, NUL and invalid UTF-8 in the value, a 90,000 character value, step
  names, `working-directory` errors, `set -x` traces, built-in patterns, a post step, composite steps, background steps.
- A secret with `% / " \\ & = : ,` and blanks sent through 30 places (names, `with:` of the shims, cache keys, artifact names, file commands, bad
  expressions, job outputs, environment url): no leak in the run directory, `--events`, `lci trace` and `lci logs` (lci only, no GitHub run; the escaped form of pr1 was not one of the places).
- Ends of steps: exit codes, signals 9 and 15, command not found, syntax error, permission denied, missing shell and directory, step timeout and
  fail-fast cancel with a trap (`int`, `cleaned`), output of a background child up to 5 s, uncaught exception and `process.exit` after 3,000 lines.

## Notes

- A 1 MiB line of letters (`'A' * 1048576`) keeps the GitHub job busy for more than 20 minutes in that step (the same line of digits is
  fast), probably in the runner's mask patterns; lci needs a moment. Job `text` of `pr-log1` was still running at the end of this round (06:36 UTC, started 06:13); it was not cancelled.
- Two threads of `linux_host.py all` can fail with `could not lock config file .gitconfig` (`clean_env` writes it): rerun the `linux` leg.

## Not verified

- Real repository secrets on GitHub (all masks here come from `::add-mask::`; lci was also run with `--secret`).
- 5b2d0a9 has no built-in patterns, so the `builtin` job of pr1 has no old result to compare with.
- pr1 with the real `@actions/core` package (the action prints the same text), step debug on, container jobs, services and docker actions.
- The tail findings (pr3 to pr5) have no GitHub counterpart; the GitHub runs show only which lines the log has.

## Filing (orchestrator)
- pr1-pr5 filed after a second run (pr2: 15 of 200 values visible on main, 0 of 200 on 5b2d0a9). GitHub run 51263482099 (`pr-log1`) was very slow on a 1 MiB line of letters and ended by itself.
