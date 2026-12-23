#!/usr/bin/env python3
"""Writes findings/pr.md and findings/issues-pr.json."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'


def wf(fx, *files):
    out = ''
    for f in files or ('.github/workflows/w.yml',):
        out += '# ' + f + '\n' + open(os.path.join(ROOT, 'fixtures', fx, f)).read()
    return '```yaml\n' + out + '```\n'


def repro(fx, extra):
    return f'''**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares
python3 findings/pr_cmp.py {fx} -v       # compares the step log text line by line
# or by hand
git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}
{extra}
```
'''


V = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), `LCI_DOCKER=0`. '
F = [
 dict(key='pr1', fx='pr-min-cmdmask', sev='high (secret leak)',
  title='Secret leak: a masked value with `%` (or a `pwd=` / token pattern after a line break) in `::error::`, `::warning::`, `::group::` or `::debug::` text is printed unmasked in the step log, `lci logs` and `failures[].tail`; GitHub masks the unescaped text',
  dup='none open. #32 (encoded forms of a mask) and #512/#515 (built-in patterns) are closed and are about plain text; #358 is about annotation properties; #620 is the `::stop-commands::` token only.',
  body=lambda: '`@actions/core` escapes `%`, CR and LF in every command it prints (`%` -> `%25`, LF -> `%0A`). lci logs the raw command line and masks that text, so a value that the escape changes is not found. GitHub unescapes the command, then masks, then logs `##[error]...`.\n\nMinimal workflow (fixture `pr-min-cmdmask`, dummy secrets):\n\n' + wf('pr-min-cmdmask', '.github/workflows/w.yml', 'act/main.js').replace('# act/main.js', '\n// act/main.js (node24 action)') + f'''
**Expected (GitHub):** {RUN}51265358856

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

Which values: a registered value with a `%` and one more character that a URI escape changes (`/`, `=`, `+`, `:`, a space, ...). With `%` alone the URI form of the mask (#32) finds it by chance. The legacy form leaks for `;`, `]` and `%` (`##[error]x ab%3Bcd%5Def/g`, job `m_semi` of `pr-mask1`, {RUN}51263489295). The built-in masks (ADR 0130) miss `password=`, `pwd=` and other patterns with a word-start rule after `%0A`, because the `A` of `%0A` is a word character: any multi-line `core.error` text with such a line. `::debug::` lines are not in the GitHub log at all (no step debug); lci logs them (ADR 0032), so they leak too.

**Likely cause:** `internal/runner/output.go`: `command` returns false for `error`, `warning`, `notice`, `group` and `debug`, and `flush` emits the raw line; `write` masks this raw text (`masker.maskSkip`). `failures.go:failures` masks the tail again, also in raw form. Mask the unescaped data (and escape it again, or log the `##[error]` form as the runner does).

''' + repro('pr-min-cmdmask', 'lci run --json --os-policy strict --no-cache   # failures[].tail holds the values') + '\n' + V + '5b2d0a9 prints the registered values too, so this is not "(main only)".\n'),
 dict(key='pr2', fx='pr-min-longmask2', sev='high (secret leak, timing)',
  title='(main only) Secret leak: `::add-mask::` on stderr, then a stdout line of 64 KiB or more: the first part of the line is masked too early and the secret is printed in 10 to 20 % of the cases (rest of #570)',
  dup='#570 (closed) fixed this for lines below 64 KiB with a 200 ms wait. The wait does not cover the two paths below.',
  body=lambda: 'Minimal workflow (fixture `pr-min-longmask2`, dummy values):\n\n' + wf('pr-min-longmask2') + f'''
**Expected (GitHub):** {RUN}51266382836: 0 of 200 values are visible in job `long` and 0 of 200 in job `short`.

**Actual (lci main), log of job `long`, 3 runs:** 39, 18 and 21 of 200 values are visible (`cfg7 token=dummy-token-7-x 000...`). Job `short` (the case of #570): 0 of 200 in each run. A plain bash form with a 0.5 s pause (10 values, 3 runs) showed 2 of 30. Such a line is a minified JSON or a base64 dump that a tool prints right after it masked a value in it.

**Likely cause:** `internal/runner/output.go:feed`: a line over `maxLine` is cut by `cutLine`, which masks the part at once, and `writeLine` emits it with `raw` not set. `write` masks only `raw` lines after `crossStreamHold` (200 ms), so a mask of the other stream that lci reads some microseconds later does not reach the part. The part must wait unmasked (or be masked again in `write`).

The same happens to lci's own lines that quote a command: `issue` masks its text at once. `echo "::add-mask::$t" >&2; echo "::set-env name=T::$t"` logs `##[error]Unable to process command '::set-env name=T::<value>' successfully.` with the value in 173, 181 and 181 of 200 cases in lci main and in 0 of 200 in 5b2d0a9. GitHub has a small race there as well: 2 of 200 (fixture `pr-issuemask`, {RUN}51266918710).

''' + repro('pr-min-longmask2', 'lci run --json --os-policy strict --no-cache\nlci logs long --tail 0 | grep -c token=dummy   # GitHub: 0') + '\n' + V + '5b2d0a9 shows 0 of 200 in each of 3 runs: both paths are main only (577c6d7, the fix of #570, and 705cc1e, one pipe per stream).\n'),
 dict(key='pr3', fx='pr-min-tailstream', sev='medium',
  title='(main only) `failures[].tail` loses an error line: a progress bar on stderr (`\\r`) overwrites the last tail line also when that line came from stdout',
  dup='none. #236 (closed) and ADR 0033 want a line after a lone `\\r` to replace the line before it, "as a terminal shows it"; here it replaces a line of the other stream, which no terminal does.',
  body=lambda: 'Minimal workflow (fixture `pr-min-tailstream`):\n\n' + wf('pr-min-tailstream') + f'''
**Expected:** the GitHub log has `40%`, `FATAL: checksum of lib.tar.gz does not match`, `100%`: {RUN}51265363697. The log file of lci has the three lines too. The tail in the JSON is what an agent reads first; ADR 0033 drops only the old states of the progress bar from it.

**Actual (lci main, 3 of 3 runs):** `"tail": ["@@dl", "40%", "100%"]`. The only line that tells why the step failed is gone, and the old progress state is kept.

This is the normal output of a download or build tool: progress with `\\r` on stderr (curl, wget, pip, git, npm, docker), messages on stdout, or a parallel task that prints its error while another one draws its bar.

**Likely cause:** `internal/runner/output.go`: `overwrite` is kept per stream (`lineStream.overwrite`), but `write` replaces `o.tail[len(o.tail)-1]`, the last line of both streams. Replace only when the last tail line came from the same stream (`heldLine.stream`), else replace that stream's own last line or append.

''' + repro('pr-min-tailstream', 'lci run --json --os-policy strict --no-cache   # result.failures[0].tail') + '\n' + V + '5b2d0a9 gives `["@@dl", "FATAL: checksum of lib.tar.gz does not match", "100%"]`, so this is main only (52276f1 and 705cc1e split the lines and the streams).\n'),
 dict(key='pr4', fx='pr-min-tailcomp', sev='medium-low',
  title='(main only) Composite action step: every state of a `\\r` progress bar takes a line of `failures[].tail`, so 30 updates push the error out (a job step keeps only the last state)',
  dup='none. The rule is in ADR 0033; it is not applied to the inner steps of a composite action.',
  body=lambda: 'Minimal workflow (fixture `pr-min-tailcomp`):\n\n' + wf('pr-min-tailcomp', '.github/workflows/w.yml', 'act/action.yml', 'act/t.sh') + f'''
**Expected:** the two jobs run the same script, and their GitHub logs have the same lines, `FATAL: test_login failed` included: {RUN}51265369442. Job `step` in lci: `"tail": ["@@t", "FATAL: test_login failed", "upload report 100%"]` (ADR 0033: a progress bar keeps its last state).

**Actual (lci main), job `comp`:** 25 lines, `upload report 79%` ... `upload report 100%`, then `##[error]Process completed with exit code 1.`, `##[endgroup]` and `##[error]step 1 (...) of ./act failed with exit code 1`. `FATAL: test_login failed` is not in the JSON.

**Likely cause:** `internal/runner/action.go:lineWriter.Write` passes each line of an inner step to `maskedLine` of the job step's output and loses the `overwrite` flag of the line (`heldLine.overwrite`). The post steps of a composite action (`postExec`, `lr.group`) use the same writer.

''' + repro('pr-min-tailcomp', 'lci run --json --os-policy strict --no-cache   # result.failures[].tail') + '\n' + V + '5b2d0a9 gives `##[group]Run bash act/t.sh`, `@@t`, `FATAL: test_login failed`, `upload report 100%`, ... for `comp`, so this is main only.\n'),
 dict(key='pr5', fx='pr-min-taildebug', sev='low',
  title='(low) `failures[].tail` fills up with `::debug::` lines, which GitHub does not show, and with blank lines: the error above them is not in the JSON',
  dup='none. ADR 0004/0036 define the tail as the last 30 log lines and ADR 0032 keeps `::debug::` lines in the log; no ADR says that they should count in the tail.',
  body=lambda: 'Minimal workflow (fixture `pr-min-taildebug`):\n\n' + wf('pr-min-taildebug', '.github/workflows/w.yml', 'act/main.js').replace('# act/main.js', '\n// act/main.js (node24 action)') + f'''
**Expected (GitHub):** {RUN}51265852625. The log of the action step has one line of the action: `FATAL: no file matches dist/*.whl`. `core.debug()` always writes its line to stdout, and the runner drops it when step debug is off. `@actions/glob`, `@actions/cache` and `@actions/tool-cache` write many of them.

**Actual (lci):** job `debug`: the tail is 11 lines `::debug::implicitDescendants search path 25` ... `35`; the FATAL line is not there. Job `blank`: the tail is 30 empty strings. In both cases `error` is empty, so the JSON does not tell the cause and the agent must run `lci logs`.

Suggestion: leave `::debug::` / `##[debug]` lines out of the tail when step debug is off, and do not count blank lines (or lines with only ANSI codes) at the end of it. The log file can stay as it is.

**Likely cause:** `internal/runner/output.go:write` (every logged line goes to `o.tail`; `heldLine.noTail` is there already) and `internal/runner/failures.go:cutTail`.

Other text differences of the log that change no meaning, for the record (no separate issues): lci logs the raw command (`::error::a%0Ab`) where GitHub logs `##[error]a` and `b`; `::warning::` with a message of blanks only gives `##[warning]` on GitHub and no line in lci; GitHub drops the text before a `##[error]` in the middle of a line, lci keeps it; text after `::endgroup::` is dropped on GitHub.

''' + repro('pr-min-taildebug', 'lci run --json --os-policy strict --no-cache   # result.failures[].tail') + '\n' + V + '5b2d0a9 behaves the same, so this is not "(main only)".\n'),
]

iss = [dict(key=f['key'], fx=f['fx'], title=f['title'], body=f['body'](), label='bug') for f in F]
json.dump(iss, open(os.path.join(ROOT, 'findings', 'issues-pr.json'), 'w'), indent=1, ensure_ascii=False)
md = '''# PR: what the step log contains, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. Tool: `findings/pr_cmp.py <fixture> [-v] [-r]` downloads the
GitHub job logs, strips the timestamps, splits both logs at `@@<key>` lines and compares line by line (`-r`: without turning `::error::x` into
`##[error]x`). This file and `issues-pr.json` are written by `findings/pr_write.py`.

By design (ADRs), not reported: `::group::`, `::error::` ... stay in the log as raw commands (0033), `::debug::` lines stay (0032), a line over
64 KiB is cut into parts (0033), the order of stdout and stderr is not fixed (0033), no `Run ...` header, lci's own lines (`running with node ...`,
`step 1 (...) of ./act failed`, `##[group]Run` for inner steps), more masked forms than GitHub (Go-quoted `\\u00e9`, #345), late masks in annotations.

'''
for n, f in enumerate(F, 1):
    md += f"## {n}. {f['title']}\n\n- Key {f['key']}. OS: linux. Severity: {f['sev']}.\n- Duplicate check: {f['dup']}\n\n{f['body']()}\n"
md += f'''## Fixtures

| fixture | linux | run |
|---|---|---|
| pr-log1 | MATCH in 3 of 4 jobs (`jobtimeout`: other error text); job `text` hung on GitHub (see Notes) | {RUN}51263482099 |
| pr-log2 | MATCH except the 64 KiB cut and stream order | {RUN}51264859876 |
| pr-order | same amount of disorder on both sides | {RUN}51264865350 |
| pr-mask1 | pr1 | {RUN}51263489295 |
| pr-mask2 | pr1, else MATCH | {RUN}51264994682 |
| pr-act | MATCH except known text (paths, node version, `##[start-action]` lines) | {RUN}51265294149 |
| pr-issuemask | pr2, second path | {RUN}51266918710 |
| pr-min-cmdmask | pr1 | {RUN}51265358856 |
| pr-min-longmask2 | pr2 | {RUN}51266382836 |
| pr-min-tailstream | pr3 | {RUN}51265363697 |
| pr-min-tailcomp | pr4 | {RUN}51265369442 |
| pr-min-taildebug | pr5 | {RUN}51265852625 |

`report.md` says MATCH for most of them: the harness does not compare log text. Obsolete branch: `fx/pr-min-longmask` (weaker form of pr2).

## Matched

- Text: partial last lines, a line written in parts, empty and blank lines, CR / CRLF / CR CR LF, tabs, all control characters with NUL, U+0085,
  U+2028, ANSI and OSC 8 codes, invalid UTF-8, BOM, UTF-16 with BOM on stdout, UTF-16 without BOM, emoji written byte by byte, 20,000 lines.
- Commands: unknown commands, leading blanks and tabs, commands in the middle of a line, `:: error::`, `::error`, `##[...]` forms,
  `::echo::on/off`, `::stop-commands::`, nested groups, refused commands.
- Masks: multi-line values, base64 at 3 offsets, JSON / URI / XML forms, a value split over writes and over 64 KiB, split over two lines (not
  masked on both), overlapping and one-character values, late masks, CRLF, NUL and invalid UTF-8 in the value, a 90,000 character value, step
  names, `working-directory` errors, `set -x` traces, built-in patterns, a post step, composite steps, background steps.
- A secret with `% / " \\\\ & = : ,` and blanks sent through 30 places (names, `with:` of the shims, cache keys, artifact names, file commands, bad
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
'''
open(os.path.join(ROOT, 'findings', 'pr.md'), 'w').write(md)
