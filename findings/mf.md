# MF: does lci point at the right error? lci main e0abca6

Linux only (Ubuntu 24.04 host, root). lci ran with a private HOME, TMPDIR and tool cache. Each finding was also run with 5b2d0a9; none is main only. Issue texts: `issues-mf.json`. Comment candidate: `mf_c1044.md`.

## Findings

- **mf1** (bug, fixture `mf-min-calledfile`): A job of a called workflow that fails before its first step: `error` and `hint` name the caller file (`fix jobs.call/env.env.CFG in ci.yml`) with a line of the called file
- **mf2** (bug, fixture `mf-min-svcstderr`): An unhealthy service shows no cause: `service db is unhealthy: ` with nothing after the colon, because lci drops the stderr of the container (postgres without a password)
- **mf3** (bug, fixture `mf-min-toolhint`): False `env.tool_missing`: `node is not installed`, `fix: nvm install --lts` for a tool that the machine has (missing in a container or after a PATH change), and the wrong tool is named after an optional probe (`bun --version || ...`)
- **mf4** (bug, fixture `mf-min-yamlline`): (low) YAML errors point at the wrong line: a wrong indentation names the first line of the block (line 6 for an error on line 21), an unknown alias names line 0, a quote or tab error the line before; also in action.yml
- **mf5** (bug, fixture `mf-min-rerunhint`): After a failed `lci run --event <x>` the hint says `fix the cause, then run: lci run --json`: without `--event` this runs no job and is green (`ok: true`, exit 0)
- **mf6** (enhancement, fixture `mf-min-budget11`): (enhancement) The answer of a failed run often leaves out the line with the cause: `tail: []` without a sign when the workflow has about 11 jobs, 5 places filled by one matrix, and a tail that holds only the footer of the tool

Duplicate check: titles and bodies of findings/issues-*.json, and a search of the issues of sankalphs/lci for words of mf2, mf3, mf5 and mf6. None found; related issues are named in the texts.

## Score: where is the line with the cause?

One planted error per job, one job per run. "text tail" is the tail that the text output prints, "--json" is `failures[].error` plus `tail`. "annotations": `-` when the tool makes none (also on GitHub). "part" means the place or the reason, not both. "log" is the log of the failing step. The score uses regular expressions for place and reason; the rows with NO or not valid were read by hand, most rows with yes were not. The `--json` column depends on the number of jobs in the workflow (mf6, part 1): the 15 jobs of mf-infra and the 13 of mf-native lose tail lines for this reason.

| job | text tail | --json | annotations | log | lines in log | step |
|---|---|---|---|---|---|---|
| mf-js/jest (by hand with `npm test`) | yes | not scored | - | yes | - | 4 |
| mf-js/vitest | yes, in the `::error` line cut at 200 bytes | yes, the same | yes | yes | 40 | 4 |
| mf-js/mocha | yes | yes | - | yes | 31 | 4 |
| mf-js/nodetest | NO | NO | - | yes | 155 | 3 |
| mf-js/tsc | yes | yes | yes (file and line; checked with ph_ann.py) | yes | 2 | 4 |
| mf-js/eslint | yes | yes | part | yes | 8 | 4 |
| mf-js/prettier | yes | yes | - | yes | 4 | 4 |
| mf-js/badver | yes | yes | - | yes | 6 | 3 |
| mf-js/script | yes | yes | - | yes | 21 | 3 |
| mf-js/peer | yes | part | - | yes | 22 | 3 |
| mf-py/pytest | yes | yes | - | yes | 22 | 4 |
| mf-py/noise | part | part | - | yes | 103 | 4 |
| mf-py/unittest | yes | yes | - | yes | 16 | 3 |
| mf-py/mypy | yes | yes | - | yes | 3 | 4 |
| mf-py/ruff | yes | yes | - | yes | 17 | 4 |
| mf-py/collect | yes | yes | - | yes | 20 | 4 |
| mf-py/pipver | yes | yes | - | yes | 7 | 3 |
| mf-py/pipbuild | yes | yes | - | yes | 41 | 3 |
| mf-infra/silent | no output exists, also not on GitHub; exit code and step are right | | | | | 2 |
| mf-infra/pipefail | no message exists, also not on GitHub; exit code and step are right | | | | | 1 |
| mf-infra/segv | yes | yes | - | yes | 2 | 1 |
| mf-infra/oom | yes | yes | - | yes | 5 | 1 |
| mf-infra/killed | yes | yes | - | yes | 3 | 1 |
| mf-infra/perm | yes | yes | - | yes | 2 | 2 |
| mf-infra/nofile | yes | yes | - | yes | 2 | 1 |
| mf-infra/badwd | yes | yes | - | yes | 1 | 2 |
| mf-infra/secret | yes | yes | - | part | 2 | 1 |
| mf-infra/badexpr | yes | yes | - | yes | 1 | 3 |
| mf-infra/steptimeout | yes | yes | yes | yes | 2 | 1 |
| mf-infra/comp | yes | part | - | yes | 12 | 2 |
| mf-infra/nodefail | yes | NO | - | yes | 17 | 2 |
| mf-infra/dockerbuild | yes | NO | - | yes | 39 | 2 |
| mf-infra/service | LOST (mf2) | LOST | no (GitHub: 2) | LOST | 0 | 0 |
| mf-native/gotest | yes | yes | - | yes | 7 | 3 |
| mf-native/gobuild | yes | yes | part | yes | 3 | 3 |
| mf-native/govet | yes | yes | part | yes | 3 | 3 |
| mf-native/gopanic | part | NO | - | yes | 22 | 3 |
| mf-native/gomod | part | part | - | part | 3 | 3 |
| mf-native/cargotest | yes | yes | - | yes | 24 | 2 |
| mf-native/cargobuild | yes | NO | - | yes | 24 | 2 |
| mf-native/clippy | yes | part | - | yes | 28 | 2 |
| mf-native/cratever | yes | yes | - | yes | 6 | 2 |
| mf-native/make | yes | yes | - | yes | 13 | 2 |
| mf-native/cmake | yes | yes | - | yes | 19 | 2 |
| mf-native/cmakecfg | yes | part | - | yes | 19 | 2 |
| mf-native/link | yes | yes | - | yes | 4 | 2 |
| mf-misc/minitest | yes | yes | - | yes | 15 | 2 |
| mf-misc/rspec | yes | yes | - | yes | 28 | 2 |
| mf-misc/phpunit | yes (GitHub stops earlier, in `composer install`: security advisory) | yes | - | yes | 18 | 3 |
| mf-misc/phplint | yes | yes | - | yes | 3 | 2 |
| mf-misc/bats | yes | yes | - | yes | 5 | 2 |
| mf-misc/shellcheck | yes | yes | - | yes | 11 | 2 |
| mf-misc/hadolint | yes | yes | - | yes | 6 | 2 |
| mf-misc/actionlint | yes | yes | - | yes | 5 | 2 |
| mf-misc/tofu | not valid: the image cannot be pulled here (proxy 403) | | | | | |
| mf-misc/dotnet | yes | yes | - | yes | 12 | 2 |
| mf-jvm/mvntest | NO | NO | - | yes | 70 | 3 |
| mf-jvm/mvncompile | yes | yes | yes | yes | 37 | 3 |
| mf-jvm/gradletest | not valid: Gradle does not find junit-jupiter here; GitHub shows `CartTest.java:7` near the end | | | | | |
| mf-jvm/gradlecompile | yes | yes | yes | yes | 30 | 3 |
| mf-jvm/javac | yes | yes | part | yes | 7 | 3 |

In all rows the failing job, leg and step and the exit code are right.

## What matched

- Conclusions of all jobs and steps in mf-place, mf-js, mf-py, mf-native, mf-jvm, mf-hint, mf-text, mf-ctx (exit codes of inner composite steps are only in the log). Two failures at once, a failing post step, `if: always()` noise, `continue-on-error`, nested composite, matrix legs, called jobs: the right step is named.
- Annotations equal GitHub in mf-js, mf-py, mf-native, mf-jvm, mf-text (command errors, matcher, `%0A`, `::error` with title), mf-ctx except the text of setup-node.
- `::stop-commands::`, `::group::`, a masked value on the error line, unicode and long lines cut at 200 bytes, a late line of a background process, a script stopped by a signal, `shell: python`, `shell: sh`, an unclosed `if`: the tail is right.
- Every `lci logs` hint and `lci trace` command of mf-place works when copied (spaces, quotes and slashes in names, `--isolate`). `status`, `logs`, `trace` and `run --failed` agree with the run.
- Line numbers of the workflow are right after anchors, CRLF, a BOM, block and folded scalars, duplicate keys, wrong types, unknown keys and bad expressions (mf-line, mf-yamlpos). Wrong cases: mf4.

## Seen, not filed

- Known: step-0 failures without an annotation (#961), `The operation was canceled.` and the fail-fast annotation, unsupported `ref:` of checkout as a gap.
- mf-setup: a version that does not exist (`node-version: '99'`, Python 3.99, Go 1.99, Java 99) fails on GitHub; lci uses the local tool, passes and reports the gap `version-mismatch`. This is the documented gap, so it is not filed. The texts of a missing `node-version-file` and of `fail-on-cache-miss` differ from GitHub but name the cause.
- A failed run of a single job that writes to `build/` gets the warning `jobs left ignored files ... a later job can fail only locally`, although no later job exists. Correct, but noise next to the real cause.
- A job with a failed output: GitHub has two annotations (`Fail to evaluate job outputs` and the template error), lci has none. Probably part of #961; not checked further.
- mf-infra `steptimeout` with `timeout-minutes: 0.05`: lci runs without a limit. Not compared with GitHub.

## Not verified

- The text and line that GitHub shows for a refused workflow file: it is not in the API, and the web page is refused by the proxy (403). For mf4 the GitHub lines come from the action.yml cases.
- GitHub's text for the called jobs `strategy`, `timeout` and `planned` in mf1.
- The uncalled `workflow_call` file in mf_c1044.md was run only in lci.
- tofu and the Gradle test in lci (environment). `dotnet test` was not written (only `dotnet build`); npm, pip and cargo install errors, docker build and a failed node action are covered.
- Windows and WSL.

## Rule slips

- Fixtures without `timeout-minutes` on (some of) their jobs were published: mf-hint, mf-infra, mf-line, mf-place, mf-js, mf-py, mf-text, mf-ctx, mf-setup, mf-min-toolhint, mf-min-svcstderr, mf-min-yamlline, mf-min-needline, mf-min-budget, mf-min-budget11, mf-min-calledfile. All runs ended.
- mf-min-toolhint job `path-lost` and mf-hint write only to `GITHUB_ENV` of the run; nothing on the host changed.

## Fixtures

Local only: mf-stop (same as #1044) and mf-yamlpos (24 broken files, lci and PyYAML lines compared).

| Fixture | GitHub jobs | GitHub run |
|---|---|---|
| mf-ctx | 12 | https://github.com/sankalphs/lci-difftest/actions/runs/51471918827 |
| mf-dup | 7 | https://github.com/sankalphs/lci-difftest/actions/runs/51472606691 |
| mf-hint | 12 | https://github.com/sankalphs/lci-difftest/actions/runs/51470003410 |
| mf-infra | 16 | https://github.com/sankalphs/lci-difftest/actions/runs/51470010678 |
| mf-js | 10 | https://github.com/sankalphs/lci-difftest/actions/runs/51470676167 |
| mf-jvm | 5 | https://github.com/sankalphs/lci-difftest/actions/runs/51471062753 |
| mf-line | 2 | https://github.com/sankalphs/lci-difftest/actions/runs/51470044249 and 14 more |
| mf-min-budget | 15 | https://github.com/sankalphs/lci-difftest/actions/runs/51471631395 |
| mf-min-budget11 | 11 | https://github.com/sankalphs/lci-difftest/actions/runs/51471898364 |
| mf-min-calledfile | 3 | https://github.com/sankalphs/lci-difftest/actions/runs/51471604272 |
| mf-min-needline | 1 | https://github.com/sankalphs/lci-difftest/actions/runs/51471904372 and 1 more |
| mf-min-probehint | 1 | https://github.com/sankalphs/lci-difftest/actions/runs/51472214878 |
| mf-min-rerunhint | 1 | https://github.com/sankalphs/lci-difftest/actions/runs/51472223396 |
| mf-min-svcstderr | 2 | https://github.com/sankalphs/lci-difftest/actions/runs/51471617859 |
| mf-min-toolhint | 4 | https://github.com/sankalphs/lci-difftest/actions/runs/51471611299 |
| mf-min-yamlline | 5 | https://github.com/sankalphs/lci-difftest/actions/runs/51471631805 and 4 more |
| mf-misc | 10 | https://github.com/sankalphs/lci-difftest/actions/runs/51470878035 |
| mf-native | 13 | https://github.com/sankalphs/lci-difftest/actions/runs/51470867739 |
| mf-place | 20 | https://github.com/sankalphs/lci-difftest/actions/runs/51470025096 |
| mf-py | 8 | https://github.com/sankalphs/lci-difftest/actions/runs/51470685714 |
| mf-setup | 12 | https://github.com/sankalphs/lci-difftest/actions/runs/51471911318 |
| mf-text | 10 | https://github.com/sankalphs/lci-difftest/actions/runs/51471638369 |

## Filing (orchestrator)
- mf1-mf6 are #1247-#1252; comment on #1044. Repeated on e0abca6 and 5b2d0a9. Not repeated: the job counts other than 11 and the tool table of mf6, the uncalled file of the comment.
