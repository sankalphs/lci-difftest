
With `fail-fast` the leg that fails first can differ (lci runs the legs of one work tree one after the other); such rows count as equal.

## Static pass (all 865 files, push, pull_request, schedule, workflow_dispatch)

- 1,294 jobs: legs, job names, `runs-on` and decided job `if:` are equal to my own expander (`expand.mjs`); one difference (the order of an include leg) was a fault of the expander, GitHub agrees with lci (`no-min-load`).
- 22,938 steps: names and 2,717 decided step `if:` values are equal, except the blanks of no4 (the expander trims names).
- @actions/workflow-parser refuses 7 files. GitHub accepts six of them and lci too (null filters in 4 projects, `merge_group` with extra keys in 2: `no-min-load`). lci refuses only the file of no3.
- 5b2d0a9 against e0abca6: only known improvements (null filters #256, names, shims, notes, containers).

## Notes, no issue written

- `lci plan --event workflow_dispatch` without `--workflow` ends with exit 2 when one workflow has a required input: 30 of 458 projects. The message says what to do.
- 8 projects use removed versions of the cache and artifact actions (`unsupported:invalid-step`, #320); 7 use checkout `path:`; 51 have jobs that call a workflow of another repository. lci reports each of them as a gap or as unsupported.
- `::debug::` lines are in the step log of lci and not in GitHub's (#984).

## Ruled out

- The red jobs that are marked "environment" in the table: the log of each was read. The cause is a host that the proxy refuses (docs.python.org, www.python.org, documentation sites), no IPv6, or the CA variable of this host.
- The Rust fixtures ran with a private `RUSTUP_HOME`; `rustup default` and `rustup update` in steps change the toolchains of the user (#209, ADR 0144), so this was not tested again.

## Not verified

- Packagist projects, Ruby projects as real runs (of the 21 gems only 2 jobs use allowed actions alone, and neither tests the gem on a plain runner), and Rust jobs with nightly or beta.
- 27 projects ran; a planted bug was compared for 8 of them (10 edits), not for each one. Projects that are red on GitHub without an edit got none.
- The versions in no1 come from two GitHub fixtures, not from the manifest file. Tags of setup-python other than v6 were seen once (v4, `no-p-reqmock`).
- no5 for Windows, and why poetry gives the right result (the job fails with the same import error as on GitHub; the cause was not looked at).
- jobs that were left out of the fixtures: publish and deploy jobs, macOS and Windows legs, jobs with marketplace actions, sudo and apt steps.
