# mv: "`lci status --local` says ready" against "the push is green on GitHub"

lci main e0abca6, checked also with 5b2d0a9, Ubuntu 24.04. The answer was read only with `lci status --local`; `lci post`, `lci push` and `lci cache clean` were never run, so everything about them is from the code.

## Facts that the decision uses

Order of the checks: tree now, record found, SHA moved, tree in the record, run failed, no jobs, partial run, strict, incomplete.

| fact | read from | refusal |
|---|---|---|
| HEAD SHA | git | `no_result`, `sha_mismatch` |
| tree clean now | `git status --porcelain --untracked-files=normal --ignore-submodules=none` + the assume-unchanged/skip-worktree check | `dirty_tree` |
| newest full record of this commit and this workflow root; without one the newest record of any scope | `last/<sha>[.<root>][.full].json` | `no_result`, `partial_run` |
| SHA at start and end, clean at start and end, same tree | record | `sha_mismatch`, `dirty_tree` |
| `ok` (an invalid workflow file makes it false) | record | `run_failed` |
| at least one job passed | record | `no_jobs` |
| full: no `--job`, `--workflow`, `--failed` | record | `partial_run` |
| gap ids against the `accept_skips` of now | record + `.lci.yml` | `incomplete` |
| `.lci.yml` tracked by git, only for `accept_skips` | git | `incomplete` |
| counts of skipped actions, unsupported jobs, substituted legs, version mismatches, reuse, skipped gaps | record | `strict` (only `post`/`push --strict`) |
| skip marker (`[skip ci]`) in the message of HEAD | git | only the hint text of `no_jobs` |

## Facts that it does not use

| fact | effect | state |
|---|---|---|
| event of the run | a `--event pull_request` run is ready for a commit whose push is red; the text names the event | decision, #224, ADR 0134 |
| event of an `--event-file` run | the same, and the text does **not** name it | **mv6** |
| branch, tag, refs of the run | ready after a merge, a switch or a push of other refs | #1119 |
| where `git push` goes (`@{push}`) | `branches:`/`paths:` workflows not run | **mv2** |
| which root the record is of, in the text | ready from a nested root that GitHub never runs | **mv3** |
| jobs and steps with `if:` false because of an accepted gap | ready, not named | **mv1** |
| missing secrets, also `GITHUB_TOKEN` | ready, parity complete | **mv5** |
| line endings, empty folders, file mode in the work tree | ready in shared mode | **mv4** |
| `env:`/`vars:` of `.lci.yml`, also when git does not track the file | ready | #1150, comment |
| that the commit is already pushed (empty push range) | `paths:` workflows not run, ready | #1228, comment |
| lci version | ready with a pass of an older lci | #1118 |
| `skip:os-covered` legs | not a gap, not counted | ADR 0008 |
| accepted gaps of the kinds `vars`, `token`, `concurrency` | not counted in the text | see "Notes" |
| warnings, cached or reused legs, attempt, isolate/hosted, age, clock, interrupted newer run, newer narrowed failure | none on the decision | documented (ADR 0058, 0036) or no difference seen |

## Findings (bodies with repro in `issues-mv.json`)

| key | what | fixture | GitHub run | 5b2d0a9 |
|---|---|---|---|---|
| mv1 | `if:` false because of a skipped action or `skip_jobs` job: no gap, ready | mv-min-gatedjob | 51508234317 red (`test`, `e2e`, `steps`) | same |
| mv2 | push destination of git ignored: `branches:`/`paths:` workflows skipped, ready | mv-min-pushdest | 51508534322 red, 51508534236 green | same |
| mv3 | run in a nested root makes the commit ready | mv-min-nestedroot | 51508240232 red | same |
| mv4 | (enhancement) clean by `git status`, not equal to the checkout | mv-min-cleantree | 51508228775 red | same |
| mv5 | (enhancement) step gated on `secrets.GITHUB_TOKEN`: no gap, ready | mv-min-secretgate | 51508246118 red | same |
| mv6 | (low) `--event-file` run: the text does not name the event | mv-min-eventfile | 51508772930 red | no such events |
| mv7 | (low) `dirty_tree` hint shows nothing for hidden changes | mv-min-dirtyhint | 51508765301 green | same |
| mv8 | (low) "failed: 0 of 1 job failed" for an invalid file | mv-min-invaliddesc | 51509070950 red, 51509072901 green | stops at the file |

Comments: `mv_c1074.md` (a job that commits: never ready, the hint adds a commit each time; mv-min-commitloop, 51509077484 green), `mv_c1150.md` (`vars:`/`env:` of an untracked `.lci.yml`; mv-min-ignoredvars, 51509082534 red), `mv_c1228.md` (already pushed commit: `paths:` workflows are dropped; mv-min-pushedpaths, 51511087456 red).

Only the push to one branch was measured on GitHub for mv2; the fork case (`remote.pushDefault`) is local only. All mv repro blocks ran as written in new clones with e0abca6 in the default mode and with 5b2d0a9 in the default mode; mv1, mv2, mv3, mv5, mv6, mv8, mv_c1150 and mv_c1228 also with `--isolate` added to each `lci run` (mv4, mv7 and mv_c1074 are about the default mode).

## Stateful random test (`mv_gen.py`)

- Pool: 22 trees (6 planted bugs, alone and in pairs, and the good tree), fixtures `mv-p00` to `mv-p21`. The result of each of the 66 workflow runs on GitHub equals the model. The brief asked for about 30 states.
- Sequences: 210 (seeds 1-150 and 1001-1060), 2,176 operations, 1,177 finished `lci run` calls (operations and follow-ups) and 131 runs ended by a signal, 2,386 answers of `lci status --local` checked: 656 ready, 1,730 refused. 348 refusals were followed with the command of the hint.
- Clean checkout: at the end of the 60 sequences 1001-1060, `lci run --no-cache` in a clean copy with the same refs. 60 of 60 agree with the model (28 green, 32 red).
- Differences: 11 lines. 3 (2 sequences) ready after an `--event pull_request` run while the push is red (#224, the text names the event). 2 (seed 1047) ready after a run at a commit that is already pushed: the `paths:` workflow is left out (#1228, `mv_c1228.md`). 6 (seeds 19, 68, 103, 120, 145, 1013) are a wrong expectation of the test: the red job rewrites `gen.txt` in the shared tree, so `dirty_tree` comes before `run_failed`.
- No refusal stayed after a green full run of the same state.
- The oracle in the sequences is the model, not a GitHub run of each commit.
- Not covered by the operations: a changed clock (only `TZ`), a valid `--event-file` (the operation gives only a usage error). `--event-file` and the clock were looked at by hand or in the code: a run id is made later than the newest one (`internal/state`).

## Checked, no difference found or by design

- commit with author date 1990 and committer date 2037, GPG-signed commit, `log.showSignature`: ready.
- `[skip ci]`: `guard.no_jobs`, and the hint names the marker. Repository with only `pull_request` workflows: `no_jobs` with the `--event pull_request` hint.
- two remotes without an upstream, new branch whose name matches the filter, tag filter with `--tag` (the text names the tag), no remote, detached HEAD, shallow clone (file:// with `--depth 1`; the `paths:` range of the next pushes was right), worktree (shares the records), second clone (no record: `no_result`).
- `runs-on: windows-latest` only, `os_policy: strict`: `no_jobs` and "1 job or leg not run". Unsupported remote call: gap, but `if:` on its result is mv1.
- change under assume-unchanged, `showUntrackedFiles=no`, submodule `ignore = dirty`: rightly refused (the text is mv7).
- SIGINT/SIGTERM/SIGKILL, two runs at once, edits and commits during a run: no wrong ready.
- these were compared with the documented GitHub rules, not with a push: skip marker, tag, shallow clone, signed commit.

## Notes, not filed

- After `vars:X`, `token:` or `concurrency:` gaps are accepted, the status text does not count them ("passed locally on linux: 1 job"), and by the code `--strict` does not either. ADR 0090 lists only skips, substitutions, mismatches and reuse for `--strict`.
- `core.fileMode=false` with a 100644 script is ready too; that is `ms6` in issues-ms.json and `nr_c210.md`. The job `mode` of mv-min-cleantree shows it.

## Filing (orchestrator)
- #1345-#1352 (mv1 #1345, mv2 #1346, mv3 #1347, mv4 #1348, mv5 #1349, mv6 #1350, mv7 #1351, mv8 #1352). Comments #1074, #1150, #1228. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones.
