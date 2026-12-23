# NM: what lci says about a run (schema, truth of the report, state commands, docs), lci main e0abca6

Linux only (Ubuntu 24.04 host). Builds: e0abca6 (main), 5b2d0a9 (old). Issue texts: `findings/issues-nm.json`.

| Key | Fixture | GitHub run | Finding | Main only |
|---|---|---|---|---|
| nm1 | `nm-min-lcienv` | https://github.com/sankalphs/lci-difftest/actions/runs/51411574826 | `.lci.yml` `env:` is not a gap: red on GitHub, `ok: true`, parity `complete`, `post   ready` | no |
| nm2 | `nm-min-bashcfg` | https://github.com/sankalphs/lci-difftest/actions/runs/51409946366 | missing `shells.bash` / `LCI_BASH`: default-shell steps run with `sh`, tests skipped, green | no |
| nm3 | `nm-min-nojob` | https://github.com/sankalphs/lci-difftest/actions/runs/51408169183 | a run that ran nothing is green with no reason, or with the filters of another file as the reason | no |
| nm4 | `nm-min-annschema` | https://github.com/sankalphs/lci-difftest/actions/runs/51408160214 | annotations with `step: 0` or a negative `line` break `lci schema` | new since 5b2d0a9 (it did not report them) |
| nm5 | `nm-min-depthwarn` | https://github.com/sankalphs/lci-difftest/actions/runs/51409937746 | (low) false "reads git history" warning for `fetch-depth: 2` and for `if: false` steps | no |

Duplicate check: `dd.py` (snapshot to #858) and all findings/issues-*.json: no match for the five. nm1 is a design question in part: `env` in `.lci.yml` is
documented (ADR 0021, 0032); the missing gap is not.

## Seen again, already filed (no new comment)
- #372 (closed; `findings/qn_c372.md`): `vars.X` in `strategy` (matrix, include, max-parallel, fail-fast), `defaults.run.shell`, `vars[format(...)]` and `toJSON(vars)` still give no `vars:` gap.
- #1044: an unknown `needs`, a needs cycle, an empty matrix vector or a `runs-on` error in one file stops the whole run (exit 2). Also when the unknown `needs` is in a called workflow (`job c/i needs "c/zz"`).
- #1042 (upload-artifact warning not in annotations), #859 (`parallel:` step panics: exit 2, empty stdout).

## Nits (not filed)
- A cancelled step that ran is counted in `summary.steps_skipped`, not `steps_run`; `trace` counts it as executed.
- `summary.jobs_failed` counts a cancelled job (`cancelled:concurrency`) and the call job of a failed called job, so "3 of 7 jobs failed" can be 2 real failures; `failures` is then shorter or empty with `ok: false`.
- The warning for an unsupported job says `gh workflow run ci.yml` also when the workflow has no `workflow_dispatch` (`parity.next` checks this, ADR 0107).
- A workflow file name that starts with `-` gives a hint that does not work: `lci logs -dash.yml/a ...` is `usage.unknown_flag`.
- `LCI_STATE_DIR` in a folder that cannot be written: `internal.error`, exit 10 ("a bug in lci"), as #747 for `init`.
- A control character in a workflow is reported at line 0 ("fix ... line 0"). `parallel: null` in `.lci.yml` is "parallel is 0".
- `lci schema <unknown> --json` is `usage.unknown_command` with the hint `lci help logs --json`; so is `lci bogus`.
- `lci watch --max-runs n`: when the last run was narrowed to other workflows, the envelope is `ok: true`, exit 0, while a workflow that failed earlier in the session was not run again. Documented (`full: false`); `status --local` then says "narrowed with --job or --workflow", which the user did not use.
- 4096-byte budget (ADR 0056, #304): with 3 or more failures a mid-size run loses all annotations and tails; `failures_omitted` and `annotations_omitted` say so.
- `lci run --failed` right after a green `lci run --job b` says that the last run has no failed job, although the last full run failed (documented: "the last run").

## What matched
- Schema: about 110 hand-made cases and 340 random workflows (jobs, needs, matrix, `if:`, continue-on-error, composite actions; `--parallel` 1 and 3), checked with jsonschema draft 2020-12, only nm4. One envelope per call, valid UTF-8 (invalid bytes, NUL, ANSI, 300 KB line), nothing else on stdout, exit codes as in the table: wrong flags and values, unknown jobs and workflows, no/invalid/empty/dangling/fifo workflow files, no commit, no git, bare repository, linked worktree, detached HEAD, dirty tree, SIGINT and SIGTERM (130), containers, services, called workflows, cached, `--failed`, `--rerun`, `--isolate`, `--hosted`, `--events`, `watch`, `hook`, `init`, `tools list|install`, `cache info`.
- Random workflows: events, `result.json`, `failures`, `plan`, `trace` and the text summary agree (jobs, legs, step names, skips, exit codes, order of `needs`). `trace` starts and durations are within 5 ms of the events.
- Failure hints and `trace` commands run as written, also with spaces, quotes, `$(x)`, commas and non-ASCII in file names. All `.lci.yml` keys with 9 wrong types: `config.invalid` with the line. Docs codes and flags match `lci help --json`. README and getting-started (Go example) and `lci init` run as written.
- A closed or full stdout: the run ends, its files stay, exit 1 or 10 with a message on stderr. `cache info` sizes match the disk.

## Not verified
- `lci cache clean` (also `--dry-run`), `lci tools remove`, `lci uninstall`: a permission check refused the command that held them (private HOME); not tried in another way. So the scopes of a clean, the next run after it and the files of a running lci are untested.
- `push`, `post`, `status` with a remote, `run --pr`, `--workflow-run` of a GitHub run: not run (rules of the sweep, no token). Unreadable workflow files (host user is root). macOS and Windows.

## GitHub branches
Only `fx/nm-min-*` of the five fixtures.

## Filing (orchestrator)
- nm1-nm5 are #1150-#1154. All repeated on e0abca6 and 5b2d0a9. nm4: the schema document is in `result` of the `lci schema` output (repro corrected).
- Not tested: `lci cache clean`, `lci tools remove`, `lci uninstall` (refused by the permission check).
