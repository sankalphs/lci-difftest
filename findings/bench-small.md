# 200 small steps and 60 small jobs: GitHub and lci

Fixtures `bench-steps200` (one job, 200 steps of `echo hi`) and `bench-jobs60` (60 matrix jobs of one `true` step).
GitHub: `harness/bench_small.py`, from the push to the end of the last job; median (lowest-highest) of 7 and 3 rounds.
lci: the same pushed commits, no cache, `--isolate --parallel 4`, 4 CPUs, median of 7 runs.

| Case | Runner | Wall (s) | GitHub / lci |
|---|---|---:|---:|
| bench-steps200 | GitHub | 60.0 (22.6-93.5) | |
| bench-steps200 | 12 Dec | 0.54 | 111 (42-173) |
| bench-steps200 | go | 1.31 | 46 (17-71) |
| bench-steps200 | blood | 1.16 | 52 (19-81) |
| bench-jobs60 | GitHub | 28.5 (27.9-31.7) | |
| bench-jobs60 | 12 Dec | 0.15 | 190 (186-211) |
| bench-jobs60 | go | 0.81 | 35 (34-39) |
| bench-jobs60 | blood | 0.58 | 49 (48-55) |

- `12 Dec` is the Go lci of 2026-12-12; `go` and `blood` are the builds of 2027-01-01.
- The times of `go` and `blood` include `git ls-remote --heads` to GitHub, because the branch is not pushed from the clone. Without a remote: 1.13 and 0.88 s for 200 steps, 0.53 and 0.30 s for 60 jobs.
- GitHub ran at most 31-35 of the 60 jobs at once.
- The time of the 200 steps on GitHub changes much from round to round. The cause was not looked for.
