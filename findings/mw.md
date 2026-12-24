# MW: same red, same reason, lci main e0abca6

Linux only (Ubuntu 24.04 host; ubuntu-latest on GitHub was Ubuntu 26.04). Question: when a job is red on both sides, does lci name the same cause, and does the repair that follows from it turn both green? Issue texts: `findings/issues-mw.json` (made by `findings/mw_issues_gen.py`).

## Findings

| Key | Fixture | Title |
|---|---|---|
| mw1 | `mw-min-failedinvalid1` | (main only) `lci run --failed` after the repair of an invalid workflow file does not run its jobs: `ok: true`, exit 0 while they fail; when only that file was red it says "has no failed, cancelled or blocked job" |
| mw2 | `mw-min-allerrs` | A workflow or action.yml with several mistakes: lci reports only one of them, not the first; GitHub lists all of them with line and column, so a repair needs one lci run for each mistake |
| mw3 | `mw-min-exprtext` | (low) A syntax error in `${{ }}` does not name the expression or the wrong symbol: "parser did not reach end of input ... 1 remaining token(s) in the input: "IDENT""; GitHub prints the symbol, its position and the expression |
| mw4 | `mw-min-failedrename1` | (low) `lci run --failed` after the repair renamed, moved or removed the failed job stops with `usage.unknown_job` ("no job ... in the selected workflows", hint: pass a job id): no failed job runs again, also not the other ones |
| mw5 | `mw-act1` | (low) Error texts of the cache, setup-* and upload-artifact shims that still differ from the action: `Key Validation Error`, `Input required and not supplied: key`, `Exiting as fail-on-cache-miss is set`, missing version files |
| mw6 | `mw-min-gofile` | (low) setup-go with an empty `.go-version` file: lci fails with ".go-version has no go version"; setup-go gets an empty version and uses the Go of the image (false red, rest of #53) |
| mw7 | `mw-min-summary` | (enhancement) A failed step that writes its report only to `$GITHUB_STEP_SUMMARY`: the answer has `tail: []`, `lci logs` shows only the exit code, and no command names the stored `1-summary.md`; GitHub shows the summary on the page of the run |

Comment candidates: `mw_c961.md` (more failures without an annotation), `mw_c1048.md` (a composite `uses:` with a bad format is green), `mw_c1359.md` (setup-node `cache: pnpm` is green with a pnpm of the host).

Only mw1 is "(main only)".

## Numbers

`mw_stats.py` over 179 stored runs of lci (fixtures of all prefixes, default mode or `--isolate`; a job counts once for each mode): 2150 jobs with a GitHub result.

| | jobs |
|---|---|
| red on both sides | 780 |
| of these: same failed steps | 728 (52 differ) |
| exit code in the GitHub log | 473 |
| of these: same exit code | 449 (24 differ) |
| same number of error annotations | 611 (169 differ) |
| other conclusion (not in the 780) | 242 |

The corpus holds many fixtures that were made for a filed bug, so these are not rates for normal workflows. I did not read each of the 242, 169, 52 and 24. I sorted them by fixture and read samples. What I read was a filed issue, a file that an earlier job left in the shared tree (default mode of `ms-cat-main`), the proxy of this host, or a stop by my own limit of 170 s.

## Fixtures

| Fixture | Jobs | GitHub run | Result |
|---|---|---|---|
| `mw-act1` | 71 | https://github.com/sankalphs/lci-difftest/actions/runs/51511379770 | shims called with mistakes; 64 red on both. The shims name the right cause; texts differ (mw5) |
| `mw-exit` | 49 | https://github.com/sankalphs/lci-difftest/actions/runs/51515766726 | exit codes, signals, shells, traps; 44 red on both, all exit codes and annotations equal |
| `mw-fix1` | 69 | https://github.com/sankalphs/lci-difftest/actions/runs/51511929927 (art), 51511930067 (env), 51511929969 (expr), 51511929960 (git), 51511929988 (jobs), 51511929977 (perm), 51511929949 (reu), 51511930027 (shell), 51511929966 (syntax) | repairs of `ms-cat-main`; 40 green, 29 red by a hidden second mistake; `--isolate` equal for all 69 |
| `mw-fix2` | 69 | https://github.com/sankalphs/lci-difftest/actions/runs/51512952104 (art), 51512952230 (env), 51512952163 (expr), 51512952157 (git), 51512952189 (jobs), 51512952176 (perm), 51512952158 (reu), 51512952238 (shell), 51512952253 (syntax) | second repair; 3 red on both; `--isolate` equal for all 69 |
| `mw-manifest` | 28 | https://github.com/sankalphs/lci-difftest/actions/runs/51516572092 | broken `action.yml`; conclusions equal but `neither` and `badref` (#1048) |
| `mw-min-allerrs` | 3 | https://github.com/sankalphs/lci-difftest/actions/runs/51511423746, https://github.com/sankalphs/lci-difftest/actions/runs/51511421513 | mw2 |
| `mw-min-exprtext` | 6 | https://github.com/sankalphs/lci-difftest/actions/runs/51515660733 | mw3 |
| `mw-min-failedinvalid1`, `2` | 2, 2 | https://github.com/sankalphs/lci-difftest/actions/runs/51513059436, 51513057899; https://github.com/sankalphs/lci-difftest/actions/runs/51513063785, 51513063770 | mw1 |
| `mw-min-failedrename1`, `2` | 2, 2 | https://github.com/sankalphs/lci-difftest/actions/runs/51517960593, 51517960599; https://github.com/sankalphs/lci-difftest/actions/runs/51517965349, 51517965360 | mw4 |
| `mw-min-gofile` | 3 | https://github.com/sankalphs/lci-difftest/actions/runs/51515408151 | mw6 |
| `mw-min-summary` | 1 | https://github.com/sankalphs/lci-difftest/actions/runs/51519886514 | mw7 |
| `mw-min-compuses` | 10 | https://github.com/sankalphs/lci-difftest/actions/runs/51516784434 | comment on #1048 |
| `mw-min-pnpmcache` | 1 | https://github.com/sankalphs/lci-difftest/actions/runs/51514845006 | comment on #1359 |

## What matched

- `ms-cat-inv`, 111 refused workflow files: each lci message has the right file and line. The text of GitHub is not in the API, so it is not compared.
- Repair loop (`mw_loop.py`): `ms-cat-main` to `mw-fix1` to `mw-fix2`, 69 jobs each, with `--isolate`: run, second run with the cache, and a fresh clone agree with GitHub. The hidden second mistakes show as on GitHub. No old error, cached leg, annotation or log came back. `--failed` was right from `mw-fix1` to `mw-fix2`; from `ms-cat-main` to `mw-fix1` it stopped because job ids were gone (mw4).
- Small loops (`mw_seq.py`): a matrix leg changed, removed or added in front, a changed script that breaks a leg that was green, a new name, `if: false`, a repaired job name expression: all right.
- Each printed `lci logs` command for a failed step of `mw-fix1`, `mw-act1`, `ms-cat-main`, `ms-cat-ctr` and `mw-exit` works; 2 of 239 have no log (`rcp05`, `rcp11`: a local action that does not exist; the cause is in `error`).
- `continue-on-error`, a gate step, a gate job with `needs`, a failing post step, CR, CRLF, colours, no last newline: the excerpt names the right step.

## Known, not filed again

- A long line or a cause in the middle of long output is lost from the excerpt: #1252. `image: alpine:3.20` in an action: #1019. A line over 64 KiB is split: ADR 0033.
- When all workflow files are invalid (exit 2), no run is stored, so `logs`, `trace` and `--failed` show the older run. Near ADR 0182 and #746; not filed.
- With default mode a repair can look different because an earlier job left files in the shared tree (`git09`, `git11`, `art01a`): design; lci prints the `--isolate` hint.

## Not verified

- `ms-cat-gh` (9 red jobs) was not run: it uses `sudo`, apt and writes to system folders.
- GitHub's text for an invalid workflow file (mw2, mw3): the evidence is the text for the same mistakes in a local `action.yml`.
- mw7: the page of the run was not opened; the API does not return the summary.
- `rcp15`, `syp12` and `shl38` stayed red on both sides in `mw-fix2`; I did not repair them a third time.
- Eight runs of the sweep were stopped by my time limit, so they have only a part of their jobs or none: `mb-callres`, `pm-cache2`, `mb-min-mxresult`, `pb-sem2`, `pb-sem4`, `mp-misc2`, `nx-res`, `mk-retry`.
- Hosts refused by the proxy: cloud.nx.app, ci.dot.net, aka.ms, www.python.org, releases.astral.sh.

## Tools

`mw_run.py`, `mw_gh.py`, `mw_cmp.py` (one fixture: run, fetch, compare), `mw_inv.py` (refused files), `mw_sweep.py`, `mw_pick.py`, `mw_stats.py` (many fixtures), `mw_loop.py`, `mw_seq.py`, `mw_try.py` (repair loops), `mw_hints.py` (printed commands), `mw_act_gen.py`, `mw_fix_gen.py`, `mw_issues_gen.py` (generators). They read `MW`, `DT_HOME`, `DIFFTEST_WORK` and `TMPDIR`.

## Filing (orchestrator)
- #1377-#1383 (mw1 #1377, mw2 #1378, mw3 #1379, mw4 #1380, mw5 #1381, mw6 #1382, mw7 #1383). Comments #961, #1048, #1359. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones.
