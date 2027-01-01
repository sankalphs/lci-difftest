# suite-100: GitHub Actions, the Go lci and the Blood lci

100 tests (`fixtures/suite-100`), 2027-01-01. Go lci: main `324fdd8`. Blood lci: `410194df`, Blood 0.0.23, release build. Local machine: Linux x86-64, 4 CPUs, 15 GiB. GitHub: `ubuntu-latest`, branch `fx/suite-100`, 3 rounds.

A match needs equal jobs, job conclusions, step names and conclusions, exit codes and printed values. `harness/suite100_report.py` lists what is not counted.

| | GitHub | Go lci | Blood lci |
|---|---:|---:|---:|
| Equal to GitHub, `--isolate --parallel 4` (2 runs) | 3 rounds equal | 98, 98 of 100 | 98, 98 of 100 |
| Equal to GitHub, `--hosted` (1 run) | the reference | 97 of 100 | 97 of 100 |
| Whole suite, push or start to last job (s) | 93.1 / 98.6 / 98.1 | 77.237 / 77.111 | 78.762 / 78.344 |
| Whole suite, `--hosted`, one leg at a time (s) | no such mode; time of all jobs added up: 772 / 779 / 768 | 189.13 | 197.033 |
| CPU of that `--hosted` run (s) | not given by GitHub | 15.61 | 41.18, fixed: 18.44 |
| 95 fast tests, 4 at a time, median of 5 (s) | 68.1 / 54.6 / 67.1 (97 tests) | 8.587 | 8.438 |
| 95 fast tests, 1 at a time, median of 2 (s) | no such mode | 18.7125 | 21.9445 |
| 95 fast tests again, from the leg cache, median of 3 (s) | no such cache: each push runs all | 5.101 | 5.371 |
| `list`, median of 30 (s) | no such command | 0.104 | 0.06 |
| `plan`, median of 30 (s) | no such command | 0.339 | 0.3005 |
| CPU, fast tests, 4 at a time (s) | not given by GitHub | 11.44 | 10.58 |
| CPU, fast tests, 1 at a time (s) | not given by GitHub | 9.0 | 10.925 |
| Peak memory of lci, 4 at a time (MiB) | not given by GitHub | 29.2 | 21.5 |
| One test alone, median (s) | 19.0 / 17.0 / 19.0 | 0.425 | 0.4245 |
| Wait for a runner, median / longest (s) | 9.0/46.0 ; 8.0/33.0 ; 8.0/59.0 | 0 | 0 |
| Minutes, each job rounded up | 149 / 149 / 149 | 0 | 0 |

CPU does not count the docker daemon. Of the 100 tests, 3 wait on purpose, 2 are invalid files: the 95 are the rest. One of them (094) must not start.

## Differences

- **090, both:** after a step time limit GitHub shows the name of the next step with `${{ job.status }}` = `failure`, lci with an empty text. The value inside the step is right.
- **079, both:** `git config user.name` gives the name of the machine; a GitHub runner has none. lci warns about it (documented).
- **028, both, only `--hosted`:** legs take turns there by design (ADR 0083), so a fail-fast matrix has a race. The slow leg is cancelled before its step starts, or, when it goes first, it ends green: seen once with Blood in a whole run and once with Go alone. GitHub cancels it.
- **Blood, `--hosted`, fixed after this run:** each leg that waited for its turn ran a shell loop that started `mkdir`, `cat` and `sleep` ten times a second. lci now waits itself, with a file lock. The same suite then took 18.4 s of CPU and 194 s (before: 41.2 s and 197 s), with the same 97 matches. Its peak memory was 30 MiB in that one run (before: 22 MiB); in the small checks it was the same as before. The next run after a killed one also failed jobs with the old lock (5 of 6 legs of a check) and passes now.
- Annotations differ in 7 tests, in the same tests for both. Examples: no annotation for a missing action or working directory; other texts for a cache miss.

## Why lci is not 50 times faster here

| Measure | GitHub | Go lci | Blood lci | Ratio |
|---|---:|---:|---:|---:|
| Whole suite (s) | 93-99 | 77 | 78-79 | 1.2 |
| Without the 3 tests that wait 60 s and more (s) | 55-68 | 8.6 | 8.4 | 6-8 |
| Also without 093, 098 and 100, which wait 3-5 s (s) | 55-68 | 5.0 | 5.1 | 11-14 |
| One test alone, median (s) | 17-19 | 0.42 | 0.42 | 37 (30 of 97 tests: 50 and more) |
| Machine time of those 92 tests against the time of lci (s) | 553-559 | 5.0 | 5.1 | 110 |

- **Waits of the workflow.** Two tests wait for a time limit of one minute, then for the grace period of the runner: 72.5 s on each side. No runner can shorten a wait. They set the time of the whole suite.
- **GitHub uses many machines.** Each of its jobs has a machine, so the suite takes about as long as its slowest jobs and their queue. lci has the 4 CPUs of one machine.
- **Calls over the network.** For a branch without an upstream both programs ask the remote for its branches (`git ls-remote --heads`). lci-difftest has about 4,700. One small test takes 0.42 s (Go) and 0.37 s (Blood), and 0.20 s and 0.19 s with a remote that refuses at once.
- **The Go lci got slower.** Isolated, `--parallel 4`, no cache, wall time:

| | 2026-12-12 | 2026-12-18 | 2026-12-23 | Go now | Blood now |
|---|---:|---:|---:|---:|---:|
| 1 step (s) | 0.049 | 0.060 | 0.068 | 0.067 | 0.096 |
| 200 echo steps (s) | 0.55 | 1.89 | 1.93 | 1.13 | 0.88 |
| 60 legs (s) | 0.17 | 0.30 | 0.30 | 0.53 | 0.30 |

  By CPU time, the largest steps are the merge of sankalphs/lci#781 (200 steps: 0.64 to 1.99 s; 60 legs: 0.40 to 0.74 s) and of #1285 (60 legs: 0.76 to 1.05 s). Later commits took back a part of the first. For 200 steps the Go lci makes 194,000 system calls now and made 98,000 on 2026-12-12. Which change inside these merges costs the time was not looked for.
- **`--parallel` above 4 gives little** on 4 CPUs: 8.2 s (Go) and 8.0 s (Blood) at 8. In the shared working tree, 4 gives two more wrong results than 1 (020 and 078).

## Limits

- One local machine, and the times on GitHub hold its queue. The tests are small: in long jobs the overhead of lci matters less.
- Linux only. The tools were in the caches of lci before the timed runs; the first runs (215 s Go, 290 s Blood, `--hosted`) also downloaded tools, and the time includes the random order of the waiting tests.
- `--hosted` was timed once for each program. `NODE_OPTIONS` of the sandbox was removed after the first run, because lci passes it to the steps.
- The expected result of test 099 was wrong at first (the image has no bash, so the job fails) and was corrected after round 1.

## All tests

| Test | Group | GitHub | GitHub (s) | Go (s) | Blood (s) | Both lci against GitHub |
|---|---|---|---:|---:|---:|---|
| t001-errexit | shell | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582422) | 18.0 | 0.394 | 0.434 | ok |
| t002-pipefail | shell | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582229) | 22.0 | 0.425 | 0.379 | ok |
| t003-sh-is-dash | shell | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583248) | 8.0 | 0.553 | 0.405 | ok |
| t004-python-shell | shell | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582356) | 18.0 | 0.417 | 0.419 | ok |
| t005-custom-shell | shell | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110581930) | 10.0 | 0.38 | 0.399 | ok |
| t006-exit-codes | shell | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110581989) | 11.0 | 0.399 | 0.423 | ok |
| t007-signal-exit | shell | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582225) | 18.0 | 0.385 | 0.4 | ok |
| t008-working-directory | shell | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582253) | 18.0 | 0.375 | 0.432 | ok |
| t009-stdin-and-tty | shell | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110581960) | 24.0 | 0.403 | 0.351 | ok |
| t010-multiline-output | shell | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583211) | 11.0 | 0.414 | 0.388 | ok |
| t011-coercion | expressions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582375) | 13.0 | 0.417 | 0.383 | ok |
| t012-contains-family | expressions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110581990) | 26.0 | 0.418 | 0.414 | ok |
| t013-format-join | expressions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582376) | 32.0 | 0.405 | 0.36 | ok |
| t014-tojson-pretty | expressions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582302) | 13.0 | 0.404 | 0.415 | ok |
| t015-numbers | expressions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582285) | 6.0 | 0.363 | 0.39 | ok |
| t016-object-filter | expressions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582325) | 14.0 | 0.377 | 0.429 | ok |
| t017-short-circuit | expressions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582146) | 14.0 | 0.405 | 0.355 | ok |
| t018-case-function | expressions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583784) | 16.0 | 0.403 | 0.369 | ok |
| t019-index-access | expressions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582411) | 6.0 | 0.405 | 0.382 | ok |
| t020-hashfiles | expressions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583293) | 12.0 | 0.429 | 0.481 | ok |
| t021-quotes-in-literals | expressions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582337) | 6.0 | 0.413 | 0.345 | ok |
| t022-if-forms | expressions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582385) | 20.0 | 0.448 | 0.428 | ok |
| t023-matrix-include-exclude | matrix | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582262) | 12.0 | 0.438 | 0.496 | ok |
| t024-matrix-include-only | matrix | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582238) | 22.0 | 0.386 | 0.408 | ok |
| t025-matrix-dynamic | matrix | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583796) | 32.0 | 0.441 | 0.408 | ok |
| t026-matrix-empty | matrix | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582348) | 29.0 | 0.371 | 0.361 | ok |
| t027-matrix-no-failfast | matrix | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582410) | 31.0 | 0.451 | 0.429 | ok |
| t028-matrix-failfast | matrix | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582361) | 44.0 | 12.364 | 12.39 | ok; `--hosted`: cancelled before its step starts |
| t029-matrix-objects | matrix | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582231) | 21.0 | 0.497 | 0.454 | ok |
| t030-matrix-experimental | matrix | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583080) | 35.0 | 0.441 | 0.514 | ok |
| t031-matrix-serial | matrix | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583864) | 51.0 | 0.475 | 0.439 | ok |
| t032-outputs-chain | needs | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582362) | 36.0 | 0.392 | 0.431 | ok |
| t033-needs-failure | needs | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110583807) | 29.0 | 0.39 | 0.4 | ok |
| t034-needs-skipped | needs | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583494) | 21.0 | 0.401 | 0.435 | ok |
| t035-needs-transitive-failure | needs | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110581941) | 26.0 | 0.412 | 0.4 | ok |
| t036-needs-tojson | needs | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582239) | 17.0 | 0.414 | 0.41 | ok |
| t037-job-continue-on-error | needs | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582286) | 31.0 | 0.356 | 0.399 | ok |
| t038-matrix-outputs | needs | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583873) | 31.0 | 0.394 | 0.381 | ok |
| t039-diamond | needs | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583162) | 32.0 | 0.389 | 0.435 | ok |
| t040-job-if-context | needs | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583772) | 14.0 | 0.432 | 0.394 | ok |
| t041-output-masked | needs | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582316) | 20.0 | 0.372 | 0.4 | ok |
| t042-env-precedence | commands | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583757) | 13.0 | 0.394 | 0.389 | ok |
| t043-env-bad-delimiter | commands | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110581932) | 20.0 | 0.356 | 0.357 | ok |
| t044-env-blocked | commands | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582211) | 6.0 | 0.501 | 0.371 | ok |
| t045-path-order | commands | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582243) | 7.0 | 0.394 | 0.377 | ok |
| t046-stop-commands | commands | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582272) | 9.0 | 0.374 | 0.373 | ok |
| t047-annotations | commands | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583620) | 21.0 | 0.399 | 0.34 | ok |
| t048-masking | commands | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582295) | 16.0 | 0.364 | 0.361 | ok |
| t049-set-env-disabled | commands | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582236) | 16.0 | 0.371 | 0.356 | ok |
| t050-summary-too-big | commands | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582205) | 22.0 | 0.42 | 0.403 | ok |
| t051-output-case | commands | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583761) | 11.0 | 0.352 | 0.394 | ok |
| t052-env-odd-values | commands | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110581936) | 6.0 | 0.369 | 0.358 | ok |
| t053-composite-inputs | actions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582288) | 22.0 | 0.432 | 0.532 | ok |
| t054-composite-nested-failure | actions | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582479) | 21.0 | 0.491 | 0.515 | ok |
| t055-composite-scoping | actions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582294) | 17.0 | 0.402 | 0.479 | ok |
| t056-js-post-order | actions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582300) | 20.0 | 0.487 | 0.603 | ok |
| t057-js-inputs | actions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582322) | 8.0 | 0.408 | 0.505 | ok |
| t058-js-state-fail | actions | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582234) | 13.0 | 0.471 | 0.542 | ok |
| t059-js-exit-code | actions | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110583737) | 12.0 | 0.473 | 0.58 | ok |
| t060-problem-matcher | actions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582473) | 20.0 | 0.365 | 0.514 | ok |
| t061-action-identity | actions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583690) | 17.0 | 0.442 | 0.52 | ok |
| t062-action-missing | actions | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582314) | 15.0 | 0.49 | 0.52 | ok |
| t063-composite-env-leak | actions | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582335) | 15.0 | 0.459 | 0.501 | ok |
| t064-docker-action | containers | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582055) | 16.0 | 0.988 | 1.069 | ok |
| t065-call-inputs | reusable | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583856) | 29.0 | 0.377 | 0.35 | ok |
| t066-call-nested | reusable | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583816) | 28.0 | 0.378 | 0.384 | ok |
| t067-call-secrets | reusable | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110581992) | 11.0 | 0.406 | 0.346 | ok |
| t068-call-matrix | reusable | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583313) | 26.0 | 0.537 | 0.383 | ok |
| t069-call-failing | reusable | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582254) | 28.0 | 0.444 | 0.416 | ok |
| t070-call-env-isolated | reusable | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582358) | 10.0 | 0.442 | 0.395 | ok |
| t071-call-inner-matrix | reusable | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582257) | 25.0 | 0.528 | 0.43 | ok |
| t072-call-skipped | reusable | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583866) | 12.0 | 0.423 | 0.346 | ok |
| t073-artifact-roundtrip | storage | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582267) | 29.0 | 0.43 | 0.4 | ok |
| t074-artifact-merge | storage | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583469) | 34.0 | 0.458 | 0.47 | ok |
| t075-artifact-none-found | storage | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110583717) | 8.0 | 0.425 | 0.361 | ok |
| t076-artifact-duplicate | storage | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110583172) | 18.0 | 0.472 | 0.448 | ok |
| t077-cache-restore-keys | storage | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582250) | 27.0 | 0.523 | 0.496 | ok |
| t078-cache-split | storage | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582022) | 9.0 | 0.465 | 0.426 | ok |
| t079-checkout-shape | storage | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582248) | 16.0 | 0.449 | 0.529 | differs: git user of the machine |
| t080-checkout-sparse | storage | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583830) | 12.0 | 0.666 | 0.603 | ok |
| t081-node-pass | toolchains | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583915) | 12.0 | 0.531 | 0.751 | ok |
| t082-node-fail | toolchains | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110583733) | 15.0 | 0.579 | 0.657 | ok |
| t083-python-pass | toolchains | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582063) | 13.0 | 0.519 | 0.936 | ok |
| t084-pytest-fail | toolchains | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582318) | 26.0 | 1.452 | 1.969 | ok |
| t085-go-pass | toolchains | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582198) | 37.0 | 0.682 | 0.774 | ok |
| t086-go-compile-fail | toolchains | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582377) | 33.0 | 0.664 | 0.748 | ok |
| t087-java-pass | toolchains | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583749) | 21.0 | 1.092 | 1.134 | ok |
| t088-npm-ci-lock-mismatch | toolchains | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582309) | 18.0 | 0.948 | 1.144 | ok |
| t089-rust-fail | toolchains | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582430) | 26.0 | 0.833 | 0.963 | ok |
| t090-step-timeout | control | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582312) | 89.0 | 72.931 | 72.973 | differs: only the step name |
| t091-job-timeout | control | [cancelled](https://github.com/sankalphs/lci-difftest/actions/runs/53110583773) | 87.0 | 73.096 | 73.061 | ok |
| t092-status-functions | control | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110583147) | 7.0 | 0.548 | 0.504 | ok |
| t093-concurrency-jobs | control | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583720) | 24.0 | 3.435 | 3.426 | ok |
| t094-branch-filter-main | control | not started |  | 0.41 | 0.383 | ok |
| t095-branch-filter-glob | control | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110583140) | 13.0 | 0.375 | 0.421 | ok |
| t096-invalid-needs | control | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110579857) | 0.0 |  |  | ok |
| t097-invalid-expression | control | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110580681) | 0.0 |  |  | ok |
| t098-background-steps | control | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110582406) | 25.0 | 3.45 | 3.454 | ok |
| t099-job-container | containers | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/53110583286) | 16.0 | 1.31 | 1.242 | ok |
| t100-service-container | containers | [success](https://github.com/sankalphs/lci-difftest/actions/runs/53110582196) | 16.0 | 5.126 | 5.058 | ok |
