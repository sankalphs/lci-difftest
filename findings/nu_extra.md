Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. Issue 1 and issue 2 are false greens. None of the six is "(main only)".

Tools: `findings/nu_gen.py <fixture> <seed> [files] [twins]` (generator; `twins` adds to each workflow up to four copies of jobs with one mutation each), `findings/nu_oracle.py` (validity with `@actions/workflow-parser`), `findings/nu_check.sh` (load check), `findings/nu_cmp.py <fixture> [-v]` (ordered comparison, known differences taken out), `findings/nu_modes.py <fixture> [iso] [cache] [failed]`, `findings/nu_twins.py` (mutation twins), `findings/nu_meta.py <fixture> <t1|t2|t3>` (metamorphic check, lci against lci), `findings/nu_reduce.py` (automatic reducer), `findings/nu_old.sh` (run with 5b2d0a9), `findings/nu_write.py` (writes this file and `issues-nu.json`). Source `findings/nu_env.sh` first.

<!--END-->

## Generated files

| Fixture | Seed | Files | Jobs | Steps | `DIFF::` values | GitHub runs |
| --- | --- | --- | --- | --- | --- | --- |
| nu-f1 | 11 | 16 | 189 | 1268 | 1373 | 51430628493 to 51430629078 |
| nu-f2 | 22 | 16 | 224 | 1356 | 859 | 51432188386 to 51432188743 |
| nu-f3 | 33 | 16 | 235 | 1335 | 868 | 51432198528 to 51432198959 |
| nu-f4 | 44, twins | 13 | 271 | 2526 | 2859 | 51435561589 to 51435561774 |
| total | | 61 | 919 | 6485 | 5959 | |

In nu-f2 and nu-f3 a quoting error of the generator (`needs` printed with an unescaped `"` in `sed`) failed the first step of most jobs, on both sides, so these two files test mostly the failure paths. It is fixed in nu-f4. The generator changed after nu-f1 to nu-f3 were published: their seeds do not give the same files today.

Minimal fixtures, checked on GitHub: nu-min-nestedresult, nu-min-callconc, nu-min-callconcmx, nu-min-callseq, nu-min-callmp, nu-min-callff, nu-min-ctrsteps, nu-min-cancelann. nu-min-nestedresult was pushed twice (first form did not show the difference: its run is not used).

## What matched

- Everything in the table that is not in issues 1 to 6 or in the list of known differences: outputs up and values down through three levels of calls, `secrets: inherit` and mapped dummy secrets, three levels of composite actions with posts and equal step ids, heredoc, large and Unicode values, several background writers, `case()`, anchors, `strategy` from outputs, `job.workflow_*`, job time limits (alone and in a call), fail-fast and concurrency cancels of plain jobs with their steps, posts and `needs`, artifacts and caches between jobs, containers and a redis service.
- Mutations: 48 twins in nu-f4 (a copy of a job with one changed operator, function, id, key, `needs` or step order). 22 change a value on GitHub and in lci in the same way, 24 change nothing on both sides, 2 differ only by the known `steps` entries of wait steps.
- Modes (lci against its own harness run, values compared): nu-f1 `--isolate --parallel 3` 1376, default mode with the cache twice 1376 each, `--failed` 1376; nu-f4 `--isolate --parallel 3` 2858, default mode with the cache twice 2858 and 2843, `--failed` 2843. All differences are the race of a skipped background step (pn4), run-made cache keys, and `cx` jobs whose cancel came later because all slots were busy or, with `--failed`, did not come because the passed job `cy` is not run again; and one job that lost its fixed service port to its twin (pu12, known). The second run of a red fixture has no cached job (all jobs ran again with equal values); a full hit was seen with nu-min-callconc (13 of 13 cached, 0 s).
- Metamorphic check on nu-f4, lci against lci, no GitHub run (a change that keeps the meaning must keep every value): `if: github.event_name == 'push'` on every job and step without `if:` (2858 values), `if: success()` in the same places (2858), each workflow called by a new one-job workflow behind a true `if:` (2823). The differences are issue 1, which each of the three shows (in the third, whole jobs after the call are lost), the pn4 race, and `github.workflow_ref == job.workflow_ref`, which is false inside a call.

## Known differences seen again (no new comment)

#862 and #863 (names and ids of wait, cancel and parallel steps in `steps`), pn4 (skipped background step and cancel), pk1 (`job.status` empty in a default step name), #960 (indirect needs in a job `if:`; one mutation hit it, `w10.yml` job `j5m` of nu-f4), `Post Run <composite>` rows.

Very low, not filed: on a cache miss lci sets the output `cache-matched-key` of `actions/cache` to an empty text and GitHub does not set it (visible only in `toJSON(steps)`). A called job of a matrix call that the plan skips is one row with the raw expression in lci and one skipped row for each leg on GitHub.

## Not verified

- `snapshot:` (GitHub refuses it for this account), `queue: max` with more than two waiting jobs, Windows.
- nu-f2 and nu-f3 in the modes `--isolate`, cache and `--failed` (stopped after the quoting error was found; nu-f1 and nu-f4 ran instead).
- The automatic reducer (`nu_reduce.py`) was used for issue 1 only; the others were reduced by hand.
- The deployment environment `nu-env` was made by jobs with `environment:`. The API path is refused here, so it could not be listed or deleted.

## Notes for the next run

`nu_cmp.py`, `nu_twins.py`, `nu_modes.py` and `nu_meta.py` read the work folder of the last harness run; that folder is removed, so run `python3 harness/linux_host.py linux <fixture>` first. `out/nu-*` has the GitHub logs, `linux.json` and the text of each comparison.
