#!/usr/bin/env python3
"""Writes findings/mq.md from issues-mq.json and the text below."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
I = json.load(open(H + '/issues-mq.json'))
o = ["""# MQ: partial runs, plan and list against the full run

lci main e0abca6 against GitHub `ubuntu-latest` (Linux only), also 5b2d0a9. 2026-12-24, 03:12 to @END@ UTC. Fixtures `fixtures/mq-*`, issue texts `findings/issues-mq.json`, comments `findings/mq_c1152.md`, `findings/mq_c1200.md`. Tools: `findings/mq_tool.py` (full run against each job alone, pairs, each workflow; plan, list, status), `findings/mq_gen.py` (generator of `mq-g01` to `mq-g40`), `findings/mq_sel.py` (choice of older fixtures).

## Options that choose a part, and what they promise

| Option | Promise (help, ADR) | Result |
|---|---|---|
| `--job <ids>` | `<id>` or `<workflow>/<id>`, comma list, `\\,` for a comma; needs are pulled in; exact case; overrides `skip_jobs` (ADR 0026) | right, but **mq1** (`<caller>/<job>` when the file has the name of the caller), **mq2** (`skip_jobs` on a caller), #1152 (nothing ran: green) |
| `--workflow <names>` | file, stem, path or exact `name:` | right (`./.github/...` is refused with a clear error); #1290 known |
| `--event`, `--inputs` | event of the run | partial and full run agree for push, pull_request, workflow_dispatch |
| `--failed` (ADR 0097) | failed, cancelled and blocked jobs, jobs below, needs; event and inputs of that run; `full: false` | **mq5** (loses `--isolate`/`--hosted`), **mq8** (called jobs below a kept leg run again); after Ctrl-C it runs what did not run, right |
| `--rerun <id>` (ADR 0108) | same run number, next attempt; a workflow that did not run is a new run | **mq4** (after `--job`), **mq5** |
| `--workflow-run <id>` (ADR 0112) | the workflows of that run are the upstream runs | **mq3** (a narrowed run counts as a complete one) |
| `skip_jobs`, `task_cache`, `reuse` in `.lci.yml` | see ADR 0021, 0103, 0072 | `skip_jobs`: mq2; the others right in the cases tried |
| `lci plan` | what `lci run` will do | **mq6** (run number always 1), **mq9** (local action made by an earlier step), else no difference |
| `lci list`, `trace`, `logs`, `status` | show the same jobs as the run | no difference; `logs <job>` after a partial run that left the job out gives `usage.unknown_leg` with a hint that cannot help (note only) |
| `lci doctor` | host checks only, reads no workflow | nothing to compare |
| not in this build | selection of one leg, `--matrix`, `--ref`, `explain` | not tested |

## Counts

@COUNTS@

"""]
for i in I:
    o.append(f"## {i['key']}: {i['title']}\n\n{i['body'].strip()}\n\n")
o.append("""## Comment candidates

- #1152 (`mq_c1152.md`): the same silent green for a job or file that has only `workflow_call`, also with `--require-parity`.
- #1200 (`mq_c1200.md`): the "ready" after a newer narrowed failure does not need the leg cache.

mq7 was found while the generated fixtures were compared with GitHub; it is not about partial runs.

## Notes, not filed

- After a run that is red only because of an invalid workflow file, `lci run --failed` says `usage.no_failed_jobs`. True by the words of ADR 0097, but the hint could name the file.
- `lci run --failed` after `lci run --job build` (failed) also runs `test` and `deploy`, which the user had left out. ADR 0097 says so ("every job below them").
- The leg cache key has no `strategy.job-total`: when a matrix changes its size with `github.run_number`, `shards (1)` is reused with the text `1 of 1`, GitHub prints `1 of 2`. Only seen in `mq-min-plannum`; no natural case found.
- `lci plan` cannot know the reason of a step that uses a broken remote action, or the shims of a matrix that is made at run time (`pc-load2`, `pi-val`). The run lists them. Not counted as a bug.
- A failed job that was renamed makes `--failed` stop with `usage.unknown_job`.

## What matched

- For every selection: status, reason, leg names, step names and results, markers (needs results, outputs, `strategy.*`, artifact lists), `ok`, exit code, `full: false`. The guard after a partial run was the guard of the full run before it.
- The only differences in markers came from files that another job left in the shared work tree (`mq-g22`, `mq-g31`, `ni-dyn2`). `--isolate` has no difference for `mq-g22` and `mq-g31`, and the shared default is documented.
- Plan against run: job set, order, leg names, step names, skip reasons, `if:` answers of 30 step conditions (by hand). Exceptions: mq6, mq9.
- Leg cache between partial and full runs, in both orders; dirty tree; `--isolate`; `--hosted`.
- Ruled out as known when compared with GitHub: #957 (indirect needs in `needs.*`), #962 (name of a skipped job), #886 (names of matrix legs in a called job), #1197, job concurrency with `--parallel 1` (a gap says so), a caller matrix over a called matrix (`unsupported:reusable-workflow`, ADR 0086), artifacts of a job that is not in `needs:` (`mk1` in `issues-mk.json`), order of matrix outputs.

## Not verified

- The two `workflow_run` workflows of `mq-min-upstream` on GitHub: they start only from the default branch. The conclusions of the upstream runs are measured.
- `lci post` and `lci push` were not run (forbidden); "ready" is what `lci status --local` prints.
- Windows and WSL.
""")
t = ''.join(o)
c = open(H + '/../out/mq-counts.txt').read() if os.path.exists(H + '/../out/mq-counts.txt') else '@COUNTS@'
end = os.environ.get('END', '@END@')
open(H + '/mq.md', 'w').write(t.replace('@COUNTS@', c.strip()).replace('@END@', end))
