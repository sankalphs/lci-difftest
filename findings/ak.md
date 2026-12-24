# AK: can a program trust the failure report?

Main 0816af9d; e0abca6 and 5b2d0a9 only for the repro blocks. Linux (Ubuntu 24.04), 2026-12-24. Corpus: 103 small jobs with one planted bug and one real tool each (`ak_gen.py`; fixtures `ak-comp`, `ak-test`, `ak-lint`, `ak-pkg`, `ak-shell`, `ak-ctx`, `ak-out`), and `ak-setup` (failures before the first step). Drivers: `ak_run.py`, `ak_solo.py` (each job alone), `ak_score.py`, `ak_nav.py`.

## 1. Scores

Complete = file, line and message (as far as the tool prints them) are in `error`, `tail` or `annotations` of the default answer. GitHub = annotations of the check run plus the last 30 lines of the job log.

| set | complete | part | misleading | nothing |
|---|---|---|---|---|
| job alone in a repository, JSON (89) | 71 | 3 | 0 | 15 |
| the same 89 with `--job <job>` in the workflow of 13 to 19 jobs | 43 | 7 | 0 | 39 |
| all 103 with `--job` | 56 | 7 | 0 | 40 |
| job alone, text output (89) | 69 | 3 | 0 | 17 |
| GitHub, the same 89 | 76 | 4 | 0 | 9 |

(`pipefail` is left out of the rows with 89: my job was green on both sides, because the default shell has no pipefail; the run alone has `shell: bash`. 13 jobs were not run alone; all of them are complete with `--job`.)

- Job, step and exit code were right in all rows. No answer was scored misleading. The misleading answers of this round come from `fix` (ak1), from the hint of `lci logs` (#1371) and from `skip:if-false` (#574).
- 28 of the 71 jobs that are complete alone lose file, line or message with `--job` in their workflow. The reason is the limit of 4096 bytes (comment for #1252).
- lci alone is complete and the last 30 lines of GitHub are not: `progress`, `jsthrow`. The other way round: `pytestv`, `mvntest`, `npmcilock`, `cont`, `longline`, `jsonline`, `footer`.

## 2. Table

`alone` and `--job` are the JSON answer, `text` is the output without `--json` (alone). `-`: not run alone.

| group | case | tool | alone | `--job` | text | GitHub | missing | why |
|---|---|---|---|---|---|---|---|---|
| comp | gcc | gcc | - | complete | - | complete |  |  |
| comp | makej | make -k -j4 (gcc) | part | part | complete | part | message,file | other targets go on after the error |
| comp | gccld | gcc linker | - | complete | - | complete |  |  |
| comp | cmake | cmake + g++ (template error) | part | part | part | part | message,line | only the stack of the template error |
| comp | gobuild | gobuild | - | complete | - | complete |  |  |
| comp | rustc | cargo build | complete | part | complete | complete |  |  |
| comp | tsc | tsc | - | complete | - | complete |  |  |
| comp | tscpretty | tsc --pretty (colours) | complete | complete | complete | complete |  |  |
| comp | javac | javac | - | complete | - | complete |  |  |
| comp | gradlecompile | gradlecompile | complete | nothing | complete | complete |  |  |
| comp | mvncompile | mvncompile | complete | nothing | complete | complete |  |  |
| comp | phplint | php -l | - | complete | - | complete |  |  |
| comp | pysyntax | python compileall | complete | complete | complete | complete |  |  |
| test | pytest | pytest | - | complete | - | complete |  |  |
| test | pytestv | pytest -v --cov | part | part | part | complete | line | coverage table last |
| test | xdist | pytest -n 4 (parallel workers) | complete | complete | complete | complete |  |  |
| test | unittest | unittest | - | complete | - | complete |  |  |
| test | jest | jest | complete | complete | complete | complete |  |  |
| test | jestcov | jest --coverage | nothing | nothing | nothing | part | message,file,line | coverage table last |
| test | vitest | vitest | complete | complete | complete | complete |  |  |
| test | nodetest | node --test | nothing | nothing | nothing | nothing | message,file,line | TAP summary after the failure |
| test | gotest | gotest | complete | nothing | complete | complete |  |  |
| test | gotestv | go test -v | complete | nothing | complete | complete |  |  |
| test | gopanic | go test (panic) | complete | nothing | complete | complete |  |  |
| test | cargotest | cargo test | complete | nothing | complete | complete |  |  |
| test | mvntest | mvn test (JUnit 5) | nothing | nothing | nothing | complete | message,file,line | help footer of Maven |
| test | gradletest | gradle test (JUnit 5) | nothing | nothing | nothing | part | message,file,line | Gradle prints no message by default; GitHub has the same |
| test | rspec | rspec | complete | nothing | complete | complete |  |  |
| test | minitest | minitest | complete | complete | complete | complete |  |  |
| test | prove | perl prove -v | complete | nothing | complete | complete |  |  |
| lint | eslint | eslint | - | complete | - | complete |  |  |
| lint | eslintwarn | eslint (1 error, 32 warnings) | complete | nothing | part | complete |  |  |
| lint | ruff | ruff | - | complete | - | complete |  |  |
| lint | ruffgh | ruff --output-format=github | complete | complete | complete | complete |  |  |
| lint | rufffmt | ruff format --check | complete | complete | complete | complete |  |  |
| lint | mypy | mypy | - | complete | - | complete |  |  |
| lint | shellcheck | shellcheck | complete | part | complete | complete |  |  |
| lint | clippy | clippy | complete | part | complete | complete |  |  |
| lint | rustfmt | cargo fmt --check | complete | complete | complete | complete |  |  |
| lint | govet | govet | - | complete | - | complete |  |  |
| lint | gofmt | test -z "$(gofmt -l .)" | nothing | nothing | nothing | nothing | message,file | `test -z "$(gofmt -l .)"` prints nothing; GitHub too |
| lint | prettier | prettier | complete | complete | complete | complete |  |  |
| lint | blackdiff | black --check --diff | complete | complete | complete | complete |  |  |
| lint | yamljson | python json.load | complete | complete | complete | complete |  |  |
| pkg | npmcilock | npm ci (lock not in sync) | nothing | nothing | nothing | complete | message,file | usage text of npm last |
| pkg | npmintegrity | npm ci (wrong checksum) | complete | nothing | complete | complete |  |  |
| pkg | npmversion | npm install (no such version) | complete | nothing | complete | complete |  |  |
| pkg | npmpeer | npm install (peer conflict) | complete | nothing | complete | complete |  |  |
| pkg | npmscript | npm test (script throws) | complete | nothing | complete | complete |  |  |
| pkg | pipconflict | pip (conflict) | complete | nothing | complete | complete |  |  |
| pkg | pipversion | pip (no such version) | complete | complete | complete | complete |  |  |
| pkg | piphash | pip --require-hashes | complete | nothing | complete | complete |  |  |
| pkg | cargoversion | cargo (no such version) | complete | complete | complete | complete |  |  |
| pkg | cargolocked | cargo --locked | complete | complete | complete | complete |  |  |
| pkg | gosum | go (wrong go.sum) | complete | part | complete | complete |  |  |
| pkg | gomissing | go (module not in go.mod) | complete | complete | complete | complete |  |  |
| pkg | pyimport | python (missing module) | complete | complete | complete | complete |  |  |
| shell | typo | bash: command not found | complete | complete | complete | complete |  |  |
| shell | setu | bash: set -u | complete | complete | complete | complete |  |  |
| shell | pipefail | bash: pipefail | complete | nothing | complete | green |  | `shell: bash` alone only; with the default shell green on both sides |
| shell | perm | bash: permission denied | complete | complete | complete | complete |  |  |
| shell | nofile | missing file | complete | complete | complete | complete |  |  |
| shell | syntax | bash: syntax error | complete | complete | complete | complete |  |  |
| shell | func | bash: function returns 7 | complete | complete | complete | complete |  |  |
| shell | testcmd | bash: silent test | nothing | nothing | nothing | nothing | message | `test` prints nothing; GitHub too |
| shell | signal | killed by SIGKILL | complete | complete | complete | complete |  |  |
| shell | segv | segfault | complete | complete | complete | complete |  |  |
| shell | pyexc | python traceback | complete | complete | complete | complete |  |  |
| shell | netrefused | curl: connection refused | complete | complete | complete | complete |  |  |
| shell | steptimeout | step timeout | - | complete | - | complete |  |  |
| shell | jobtimeout | job timeout | complete | complete | complete | complete |  |  |
| shell | oom | out of memory in a container | complete | complete | complete | complete |  |  |
| shell | diskfull | disk full (tmpfs) | complete | complete | complete | complete |  |  |
| shell | dockerbuild | docker build | complete | complete | complete | complete |  |  |
| shell | dockercopy | docker build (COPY missing) | complete | complete | complete | complete |  |  |
| shell | subshellset | make recipe | complete | complete | complete | complete |  |  |
| ctx | jsthrow | JavaScript action throws | complete | nothing | complete | nothing |  |  |
| ctx | jsfailed | JavaScript action setFailed | complete | complete | complete | complete |  |  |
| ctx | composite | composite action | complete | nothing | complete | complete |  |  |
| ctx | compnested | nested composite action | complete | nothing | complete | complete |  |  |
| ctx | matrix | 1 of 12 matrix legs | complete | complete | complete | complete |  |  |
| ctx | iffailure | if: failure() step after it | complete | complete | complete | complete |  |  |
| ctx | cont | continue-on-error + gate step | nothing | nothing | nothing | complete | message,file,line | the failed step has continue-on-error, a later gate step fails |
| ctx | post | post step fails | complete | nothing | complete | complete |  |  |
| ctx | two | two steps fail | complete | complete | complete | complete |  |  |
| ctx | service | service never healthy | complete | complete | complete | complete |  |  |
| ctx | dockeract | docker action | complete | complete | complete | complete |  |  |
| ctx | chars | names with special characters | complete | nothing | complete | complete |  |  |
| ctx | badexpr | expression error in run: | complete | complete | complete | complete |  |  |
| ctx | called | called workflow (matrix inside) | complete | nothing | complete | complete |  |  |
| out | first100k | error first, 100,000 lines after | nothing | nothing | nothing | nothing | message,file,line | the cause is the first of 100000 lines |
| out | nonewline | no newline at the end | complete | complete | complete | complete |  |  |
| out | binary | binary output after the error | complete | nothing | complete | complete |  |  |
| out | colours | coloured output | complete | complete | complete | complete |  |  |
| out | progress | progress bar with CR | complete | complete | complete | nothing |  |  |
| out | utf16 | UTF-16 output | nothing | nothing | nothing | nothing | message,file,line | UTF-16 text; GitHub too |
| out | longline | error at the end of a long line | nothing | nothing | nothing | complete | message,file,line | cause after byte 200 of the line |
| out | jsonline | JSON log line of 1 KB | nothing | nothing | nothing | complete | message,file,line | cause after byte 200 of the line |
| out | groups | ::group:: blocks | nothing | nothing | nothing | nothing | message,file,line | long groups after the cause |
| out | annot | ::error command, then a summary | complete | nothing | nothing | complete |  | text output shows no annotations (ak4) |
| out | matcher | problem matcher, then a summary | complete | nothing | nothing | complete |  | text output shows no annotations (ak4) |
| out | parallel | parallel workers | nothing | nothing | nothing | nothing | message,file,line | other workers print after the failure |
| out | footer | error, then a help footer | nothing | nothing | nothing | complete | message,file,line | 12 lines of help text last |

## 3. Advice followed to the letter

| advice | result |
|---|---|
| `env.tool_missing`, python / java / npm on Linux | the next run is red with the same error (ak1) |
| `env.tool_missing`, uv / bun | makes lci green, GitHub red (ak1); shown with a stand-in, the install scripts were not reachable |
| `env.tool_missing`, go (`sudo snap install go --classic`) | not run |
| `shell: pwsh` without pwsh | `fix` is a sentence with a link, no command; not run |
| `lci logs ... --run ... --tail 0` in `hint` | right step and full log in every case, also for matrix legs, called workflows and names with special characters |
| `hint` of `setup.*` (container, services, outputs, with, matrix, runs-on) | names the right field; `error` has the cause |
| `requested node 99 ... (--strict)` and the same for python, go, java | the message has the cause; `code` and `fix` are empty |
| `lci logs <job>` by hand after a narrowed run | dead end (comment for #1371) |

## 4. From the answer to a repeat

- `run --failed` ran exactly the red legs (one matrix leg, a called job, jobs with special characters); the green legs came from the cache.
- `run --job`, `plan --job`, `trace --job` take the job names of the answer. `run --job` repeats all legs of a matrix.
- `trace --status failure` hides red legs: two causes (ak5, #574).
- `status --local --json` points to the last run and to the last full run.

## 5. Findings

| key | | fixture | GitHub |
|---|---|---|---|
| ak1 | `fix` of `env.tool_missing` does not repair the run | `ak-min-fix` | https://github.com/sankalphs/lci-difftest/actions/runs/51652060441 |
| ak2 | composite action: tail of the wrong inner step | `ak-min-compstep` | https://github.com/sankalphs/lci-difftest/actions/runs/51652312259 |
| ak3 | ANSI codes in the JSON answer | `ak-min-colour` | https://github.com/sankalphs/lci-difftest/actions/runs/51653607690, https://github.com/sankalphs/lci-difftest/actions/runs/51653607801 |
| ak4 (low) | text output without annotations | `ak-min-textann` | https://github.com/sankalphs/lci-difftest/actions/runs/51653565451 |
| ak5 (low) | `trace --json` drops red legs, `omitted` does not tell | `ak-min-tracecut` | https://github.com/sankalphs/lci-difftest/actions/runs/51653848357 |

All five are the same on the three builds. Comments: `ak_c1252.md`, `ak_c574.md` (closed issue; main only for `timeout-minutes`), `ak_c1371.md`.

Earlier findings on 0816af9d, with `repro.py`: #961, #982 to #984, #1247 to #1252, #1328, #1329, #1332, #1362, #1366, #1371 and #1377 to #1383 all say `still`.

## 6. Not verified

- The install scripts of uv and bun (the proxy answers 403), snap, macOS and Windows.
- `env.shell_start_failed`; no job of the corpus gave it.
- `cargo fmt` prints colour codes on this machine and not on GitHub; I did not look for the reason and do not use it in ak3.
- `ak-min-many` has no GitHub run in the texts; it is only a second example for ak5.

## Filing (orchestrator)
- #1528-#1532 (ak1 #1528, ak2 #1529, ak3 #1530, ak4 #1531, ak5 #1532). Comments #574, #1252, #1371. All blocks repeated on 0816af9d, e0abca6 and 5b2d0a9. Correction in the comment on #1252: whether the annotation is in the answer depends on the length of the path of the repository, on all builds.
