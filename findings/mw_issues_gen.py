#!/usr/bin/env python3
"""Writes findings/issues-mw.json from the texts below."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
FOOT = '\n\nFound by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.'
I = []
def issue(key, fx, title, body): assert len(title) <= 256, (key, len(title)); I.append({'key': key, 'fx': fx, 'title': title, 'body': body.strip('\n') + FOOT, 'label': 'bug'})

issue('mw1', 'mw-min-failedinvalid1', '(main only) `lci run --failed` after the repair of an invalid workflow file does not run its jobs: `ok: true`, exit 0 while they fail; when only that file was red it says "has no failed, cancelled or blocked job"', f'''
Two states of one repository (fixtures `mw-min-failedinvalid1`, then `mw-min-failedinvalid2`):

```yaml
# deploy.yml                               # test.yml
on: push                                   on: push
jobs:                                      jobs:
  deploy:                                    test:
    runs-on: ubuntu-latest                     runs-on: ubuntu-latest
    steps:                                     steps:
      - run: echo ${{{{ gihub.sha }}}}             - run: exit 4
# state 2, after the repair of the typo and of the test:
      - run: test -n "$DEPLOY_ENV"             - run: echo ok
```

**Expected (GitHub):** state 1: `deploy.yml` fails as an invalid file and `test` fails ({RUN}51513057899 and {RUN}51513059436). State 2: `test` passes, and the repaired `deploy.yml` now runs and fails ({RUN}51513063770 and {RUN}51513063785).

**Actual (lci):** the first `lci run` is right: exit 1, `result.failures` has `.github/workflows/deploy.yml` (`config.workflow_invalid`) and `test.yml/test`. After the repair of both:

```
$ lci run --failed --json     exit 0, ok: true
  deploy.yml/deploy  skipped  skip:not-selected
  test.yml/test      success
$ lci run --json              exit 1
  deploy.yml/deploy  failure  (step 1, exit code 1)
```

If `deploy.yml` was the only failure of the last run, `lci run --failed` stops with exit 2, `usage.no_failed_jobs`: "the last run ... has no failed, cancelled or blocked job", although that run had `ok: false` and one entry in `failures`. The same happens when a workflow is invalid because the local file that it calls is missing, and the repair adds that file.

So the loop of ADR 0097 (`lci run --json`, fix, `lci run --failed --json`) reports green for the file that the agent just repaired, before one job of it ran. The result is partial (`full: false`), so no green status can be posted; the full run at the end of the loop finds it.

**Design:** ADR 0097 selects "the jobs of the last run ... that failed, were cancelled, or were skipped". It was written before ADR 0135, which made an invalid file a failure of the run. ADR 0135 speaks about `run --failed` only for a file that is still invalid. Expected: `--failed` also selects all jobs of each file in `invalid_workflows` of the last run.

`lci trace` has the same gap: for a run whose only failure is the invalid file it prints "failed" with every job green, and `lci trace --json` does not name the file.

**Likely cause:** `internal/cli/cmd_run.go` builds the job list with `rerunJobs(res, rec.JobNeeds)`, which reads only `res.Jobs`; `res.InvalidWorkflows` is not used.

**Repro**

```sh
git clone -q -b fx/mw-min-failedinvalid1 https://github.com/sankalphs/lci-difftest.git r && cd r
git fetch -q origin fx/mw-min-failedinvalid2
lci run; echo "exit $?"                      # exit 1: deploy.yml is invalid, test fails
lci trace | grep -c deploy                   # 0
git checkout -q FETCH_HEAD -- . && git -c user.name=a -c user.email=a@example.invalid commit -qm repair
lci run --failed; echo "exit $?"             # exit 0, deploy.yml/deploy skipped (skip:not-selected)
lci run; echo "exit $?"                      # exit 1, deploy fails
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), default mode and `--isolate`. 5b2d0a9 refuses the first run (exit 2) and stores none, so its `lci run --failed` says `usage.no_run`: no false green.
''')

issue('mw2', 'mw-min-allerrs', 'A workflow or action.yml with several mistakes: lci reports only one of them, not the first; GitHub lists all of them with line and column, so a repair needs one lci run for each mistake', f'''
Minimal files (fixture `mw-min-allerrs`):

```yaml
# three/action.yml, used by job `three`       # .github/workflows/file.yml
name: three                                   on: push
runs:                                         jobs:
  using: composite                              build:
  steps:                                          runs-on: ubuntu-latest
    - run: echo ${{{{ gihub.sha }}}}  # line 5       timeout-minutes: 5
      shell: bash                                 steps:
    - run: echo ${{{{ foo() }}}}      # line 7         - run: echo ${{{{ gihub.sha }}}}   # line 7
      shell: bash                                   - run: echo ${{{{ foo() }}}}       # line 8
    - run: echo three                               - run: echo three
      shell: bash                                     shel: bash                 # line 10
      shel: bash               # line 11            - run: |                     # line 11
                                                        echo "main: ${{{{ github.ref == "refs/heads/main" }}}}"
```

**Expected (GitHub):** {RUN}51511423746/job/159193511931 has one error annotation for each mistake:

```
three/action.yml (Line: 5, Col: 12): Unrecognized named-value: 'gihub'. Located at position 1 within expression: gihub.sha
three/action.yml (Line: 7, Col: 12): Unrecognized function: 'foo'. Located at position 1 within expression: foo()
three/action.yml (Line: 11, Col: 7): Unexpected value 'shel'
```

The workflow file fails as a whole ({RUN}51511421513). The API gives no text for an invalid workflow file, so the evidence for the list is the action.

**Actual (lci):** one error for each file, and not the first one:

```
$ lci run --json    (failures[].error)
three/action.yml:7: Unrecognized function: 'foo' (column 12)
Invalid workflow file: .github/workflows/file.yml:11: Failed to parse: got unexpected character '"' while lexing expression, ...
$ lci plan --json   (error.details.errors: one entry, line 11)
```

The hint says "lci plan --json lists every invalid file". It does, but with one line each. An agent that repairs line 11 of `file.yml` gets line 8 in the next run, then line 7, then line 10: four runs for one file, not in the order of the file. Nothing says that there can be more errors.

The one that is left can also be the wrong one. For a composite step with `run:`, `shell:` and `uses:` (fixture `mw-manifest`, job `runuses`), GitHub says `(Line: 7, Col: 7): Unexpected value 'uses'` ({RUN}51516572092), lci says `a/runuses/action.yml:6: Unknown Property shell`. An agent that follows it removes the good line.

**Likely cause:** `internal/act/schema/schema.go` collects all errors (`errors.Join`). `actError` in `internal/workflow/load.go` then keeps one: an expression error before the others, and of these "the message with the largest line and column". `Parse` returns one `*FileError`. Possible fix: keep one message for each different line, in file order, in `error.details.errors`, and name the first one in the message.

**Repro**

```sh
git clone -q -b fx/mw-min-allerrs https://github.com/sankalphs/lci-difftest.git r && cd r
lci run                                                  # one error for file.yml, one for three/action.yml
f=.github/workflows/file.yml
lci plan 2>&1 | head -1                                  # line 11
sed -i "s#\\"refs/heads/main\\"#'refs/heads/main'#" $f
lci plan 2>&1 | head -1                                  # line 8
sed -i 's/foo()/github.sha/' $f
lci plan 2>&1 | head -1                                  # line 7
sed -i 's/gihub/github/' $f
lci plan 2>&1 | head -1                                  # line 10
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), default mode and `--isolate`. 5b2d0a9 also gives one error for each file, so this is not "(main only)".
''')

issue('mw3', 'mw-min-exprtext', '(low) A syntax error in `${{{{ }}}}` does not name the expression or the wrong symbol: "parser did not reach end of input ... 1 remaining token(s) in the input: "IDENT""; GitHub prints the symbol, its position and the expression'.replace('{{{{', '{{').replace('}}}}', '}}'), f'''
Minimal action (fixture `mw-min-exprtext`; one job and one action for each row below):

```yaml
name: a
runs:
  using: composite
  steps:
    - shell: bash
      run: |                                   # line 6
        echo "commit ${{{{ github.sha }}}}"
        echo "branch ${{{{ github.ref_name }}}}"
        echo "value ${{{{ env.MY VAR }}}}"         # line 9: the mistake
        echo "actor ${{{{ github.actor }}}}"
```

**Expected (GitHub)** ({RUN}51515660733) and **actual (lci)**; both name line 6, column 12, the start of the script:

| Expression | GitHub | lci |
|---|---|---|
| `env.MY VAR` | `Unexpected symbol: 'VAR'. Located at position 8 within expression: env.MY VAR` | `Failed to parse: parser did not reach end of input after parsing the expression. 1 remaining token(s) in the input: "IDENT"` |
| `... && github.actor = 'me'` | `Unexpected symbol: '='. Located at position 49 within expression: github.ref == 'refs/heads/main' && github.actor = 'me'` | `Failed to parse: got unexpected character ' ' while lexing == operator, expecting '='` |
| `contains(github.ref, 'main'` | `Unexpected end of expression: ''main''. Located at position 22 within expression: contains(github.ref, 'main'` | `Failed to parse: unexpected end of input while parsing arguments of function call. expecting ",", ")"` |
| `github.ref == 'main' ? 1 : 2` | `Unexpected symbol: '?'. Located at position 22 within expression: github.ref == 'main' ? 1 : 2` | `Failed to parse: got unexpected character '?' while lexing expression, expecting 'a'..'z', 'A'..'Z', '_', ...` |
| `github.ref == "refs/heads/main"` | `Unexpected symbol: '"refs/heads/main"'. Located at position 15 within expression: github.ref == "refs/heads/main"` | `Failed to parse: got unexpected character '"' while lexing expression, expecting ... do you mean string literals? only single quotes are available for string delimiter` |

In a script of 40 lines with ten expressions, lci says only that one of them is wrong. The type of the token (`"IDENT"`) is a word of the parser, not of the file. Workflow files give the same text (`lci plan` for the same script in a `run:` step). An unknown context or function (`gihub.sha`, `foo()`) is named in lci; for an unknown function in an action, the annotation even has the end "Located at position 1 within expression: foo()". A syntax error has nothing of this.

**Likely cause:** `internal/act/schema/schema.go`, `Failed to parse: %s` with `parseErr.Message` of actionlint. `parseErr` has an offset, and the expression is known there, so ". Located at position N within expression: ..." can be added.

**Repro**

```sh
git clone -q -b fx/mw-min-exprtext https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --no-cache > /dev/null 2>&1; echo "exit $?"        # exit 1
for j in blank single paren ternary dquote; do lci logs ci.yml/$j --step 2; done
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), default mode and `--isolate`. The text of 5b2d0a9 is not better ("Failed to match container-runs: ... Unknown Property steps", line 1), so this is not "(main only)".
''')
issue('mw4', 'mw-min-failedrename1', '(low) `lci run --failed` after the repair renamed, moved or removed the failed job stops with `usage.unknown_job` ("no job ... in the selected workflows", hint: pass a job id): no failed job runs again, also not the other ones', f"""
Two states of one repository (fixtures `mw-min-failedrename1`, then `mw-min-failedrename2`):

```yaml
# lint.yml                                 # test.yml
on: push                                   on: push
jobs:                                      jobs:
  lint:            # state 2: style          test:
    runs-on: ubuntu-latest                     runs-on: ubuntu-latest
    steps:                                     steps:
      - run: exit 3                              - run: exit 4      # state 2: echo ok
```

**Expected:** the failed jobs that still exist run again; the answer says that `lint.yml/lint` is gone, or the workflow of the missing job runs whole. GitHub has no counterpart, because "re-run failed jobs" uses the workflow file of the old commit. The push of state 2 runs both files: {RUN}51517965349 (`style` fails) and {RUN}51517965360 (`test` passes); state 1: {RUN}51517960593 and {RUN}51517960599.

**Actual (lci):**

```
$ lci run --failed --json     exit 2
usage.unknown_job: no job "lint.yml/lint" in the selected workflows
hint: lci list --json (pass a job id or <workflow-file>/<job-id>, listed in error.details.known)
```

`test` does not run, although it exists and failed. The user passed no job id, and `--failed` cannot be used with `--job`, so the hint does not help. The way out, `lci run --json`, is not named. The same happens when the workflow file was renamed, when the failed job was removed, and when a job of a called workflow (`ci.yml/call/x`) got another id.

**Likely cause:** `internal/cli/cmd_run.go` gives the keys of `rerunJobs` to the job selection of `--job`, which refuses an unknown key. Possible fix: leave out keys that the plan does not have, with a warning, and refuse only when none is left (hint: `lci run --json`).

**Repro**

```sh
git clone -q -b fx/mw-min-failedrename1 https://github.com/sankalphs/lci-difftest.git r && cd r
git fetch -q origin fx/mw-min-failedrename2
lci run; echo "exit $?"                      # exit 1: lint and test fail
git checkout -q FETCH_HEAD -- . && git -c user.name=a -c user.email=a@example.invalid commit -qm repair
lci run --failed; echo "exit $?"             # exit 2, usage.unknown_job
lci run; echo "exit $?"                      # exit 1: style fails, test passes
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), default mode and `--isolate`. 5b2d0a9 behaves the same, so this is not "(main only)".
""")

issue('mw5', 'mw-act1', '(low) Error texts of the cache, setup-* and upload-artifact shims that still differ from the action: `Key Validation Error`, `Input required and not supplied: key`, `Exiting as fail-on-cache-miss is set`, missing version files', f"""
#765 (artifacts) and #485 (setup-node `cache:`) made some error texts equal to those of the action. The fixture `mw-act1` has 71 jobs with one planted mistake each in the `with:` of a shimmed action. The outcome is the same for all rows below; only the error annotation and the `##[error]` line differ.

**Expected (GitHub)** ({RUN}51511379770) and **actual (lci)**:

| Job of `act.yml` | GitHub | lci |
|---|---|---|
| `cache-nokey`, `cache-emptykey` | `Input required and not supplied: key` | `input key is required` |
| `cache-nopath`, `cache-emptypath`, `up-nopath` | `Input required and not supplied: path` | `input path is required` |
| `cache-comma`, `cache-restkey` | `Key Validation Error: a,b cannot contain commas.` | `key validation error: a,b cannot contain commas` |
| `cache-many` | `Key Validation Error: Keys are limited to a maximum of 10.` | `key validation error: keys are limited to a maximum of 10` |
| `cache-miss`, `cr-miss` | `Failed to restore cache entry. Exiting as fail-on-cache-miss is set. Input key: mw-none` | `failed to restore cache entry: no cache for key mw-none or the restore keys` |
| `node-cache-bad`, `py-cache-bad` | `Caching for 'npmm' is not supported` | `caching for 'npmm' is not supported` |
| `node-file-missing` | `The specified node version file at: <workspace>/nope.nvmrc does not exist` | `node-version-file: the version file nope.nvmrc cannot be read: open <workspace>/nope.nvmrc: no such file or directory` |
| `py-file-missing` | `The specified python version file at: .python-version doesn't exist.` | `python-version-file: the version file .python-version cannot be read: open ...` |
| `java-file-missing` | `ENOENT: no such file or directory, open '.java-version'` | `java-version-file: the version file .java-version cannot be read: open ...` |
| `uv-file` | `Could not determine uv version from file: <workspace>/nope.toml` | `version-file: the version file nope.toml cannot be read: open ...` |
| `py-pipver` | `Invalid pip-version "abc". Please specify a version in the format major[.minor][.patch].` | `invalid pip-version "abc": use the format major[.minor][.patch]` |
| `py-install` | `Failed to install pip packages from "-r nope.txt". Please verify that ...` | `failed to install pip packages from "-r nope.txt" (exit 1: ERROR: Could not open requirements file: ...)` |
| `up-comp` | `Invalid compression-level. Valid values are 0-9` | `compression-level "12" is invalid; valid values are 0-9` |
| `bun-badver` | `Error: Invalid argument not valid semver ('abc' received)` | `requested bun "abc" (bun-version): Invalid argument not valid semver ('abc' received)` |

Each lci text names the right cause, and some say more than the action. It matters when someone searches for the text of the GitHub log, or compares the two reports. Possible fix: print the text of the action first, and the details of lci after it.

**Likely cause:** the `fmt.Errorf` texts in `internal/shims/` (cache, `setup.go`, `versionfile.go`, `artifact_shims.go`).

**Repro**

```sh
git clone -q -b fx/mw-act1 https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --json --no-cache --job cache-nokey,cache-comma,cache-miss,node-file-missing,py-pipver | grep -o '"error":"[^"][^"]*"'
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), default mode and `--isolate`. 5b2d0a9 has the same texts (`bun-badver`: no error), so this is not "(main only)".
""")

issue('mw6', 'mw-min-gofile', '(low) setup-go with an empty `.go-version` file: lci fails with ".go-version has no go version"; setup-go gets an empty version and uses the Go of the image (false red, rest of #53)', f"""
Minimal workflow (fixture `mw-min-gofile`; `.go-version` is an empty file):

```yaml
on: push
jobs:
  empty:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-go@v6
        with: {{go-version-file: .go-version, cache: false}}
      - run: go version
```

**Expected (GitHub):** {RUN}51515408151/job/159206435058: `success`, `go version` prints the version of the image.

**Actual (lci):** the setup-go step fails: `.go-version has no go version`; exit 1.

#53 (closed) is the same case for a `go.mod` without a `go` line. That one and a `.tool-versions` without a golang line pass now (jobs `gomod` and `tools` of the fixture: green on both sides). Only the empty plain file is left.

**Likely cause:** `internal/shims/versionfile.go` returns the error "has no %s version" for a plain file; `setup.go` has the note "has no ... version; using the tool on PATH" for the other formats.

**Repro**

```sh
git clone -q -b fx/mw-min-gofile https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --no-cache; echo "exit $?"           # exit 1, only ci.yml/empty fails
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), default mode and `--isolate`. 5b2d0a9 fails all three jobs, so this is not "(main only)".
""")
issue('mw7', 'mw-min-summary', '(enhancement) A failed step that writes its report only to `$GITHUB_STEP_SUMMARY`: the answer has `tail: []`, `lci logs` shows only the exit code, and no command names the stored `1-summary.md`; GitHub shows the summary on the page of the run', f"""
Minimal workflow (fixture `mw-min-summary`):

```yaml
name: mw-min-summary
on: push
jobs:
  links:
    runs-on: ubuntu-latest
    steps:
      - name: Check links
        run: |
          {{
            echo "## Broken links"
            echo "| File | Link |"
            echo "|---|---|"
            echo "| README.md:12 | https://example.invalid/setup |"
          }} >> "$GITHUB_STEP_SUMMARY"
          exit 2
```

Link checkers, coverage gates, linters and security scans can print the table of problems only there.

**Expected (GitHub):** {RUN}51519886514 fails with exit code 2. GitHub shows job summaries on the page of the run. (I read this run through the API, which does not return the summary; I did not open the page.)

**Actual (lci):** the outcome is right and the summary is stored, but no answer says so:

```
$ lci run
failed ci.yml/links step 1 (Check links)
  lci logs ci.yml/links --step 1 --run ... --tail 0
$ lci logs ci.yml/links --step 1
##[error]Process completed with exit code 2.
```

`failures[]` has `tail: []` and `error: ""`; `lci logs --json` and `lci trace --json` do not name the summary. The table is in `.git/lci/runs/<run>/ci.yml/links/0/1-summary.md` (ADR 0036). Only `result.json` has its name, so the reader must know the layout of the state directory.

**Idea:** when a failed step has a summary, add its path to the entry in `failures[]`, and let `lci logs --step N` print a last line with the path (or the summary itself when the step has no other output).

**Repro**

```sh
git clone -q -b fx/mw-min-summary https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --no-cache                                       # no word about the summary
lci logs ci.yml/links --step 1                           # only the exit code
lci logs ci.yml/links --step 1 --json | grep -c summary  # 0
find .git/lci/runs -name '*-summary.md' -exec cat {{}} +   # the table
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), default mode and `--isolate`. 5b2d0a9 behaves the same (`lci logs`: "the log of step 1 (Check links) is empty"), so this is not "(main only)".
""")
if __name__ == '__main__':
    json.dump(I, open(H + '/issues-mw.json', 'w'), indent=1, ensure_ascii=False); print([(x['key'], len(x['title'])) for x in I])
