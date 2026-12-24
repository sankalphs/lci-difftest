# ms: the classic mistakes "but it works on my machine"

lci main e0abca6 (and 5b2d0a9 for the issues), Linux (Ubuntu 24.04), against GitHub `ubuntu-latest`, 2026-12-24.
Question for each mistake: does lci find it before the push?

Data: `findings/ms_catalogue.json` (404 entries with id, group, text, workflow fragment, files, state of the developer's clone, result on GitHub and in the 3 modes, verdict, GitHub URL). Generator and runners: `findings/ms_gen/`.
Fixtures: `ms-cat-inv` (136 mistakes, one file each), `ms-cat-main` (196), `ms-cat-state` (36, with the state of a developer's machine), `ms-cat-ctr` (23, containers), `ms-cat-gh` (13, only on GitHub because they need sudo, apt or a write to system folders), and eleven `ms-min-*` (`ms-min-otherbranch` is an earlier form of `ms-min-warnmissing`).

## Issues (findings/issues-ms.json)

@ISSUES@
Comment candidate: `findings/ms_c976.md` (a tag that was never pushed; the default depth with `fetch-tags: true` too).

## Counts per group

@COUNTS@
- caught: GitHub fails or refuses the file, and lci does the same in the default mode.
- same: GitHub is green too, or starts nothing, and lci gives the same result. Nobody finds the mistake.
- said: lci is green, but a gap or a warning names the reason.
- design: an ADR or the README gives the difference (most: shared work tree, caught with `--isolate`).
- known: an open or closed issue has it. new: an issue of this list. environment: caused by this test machine, not judged.

## Mistakes that GitHub reports (@N@ entries that ran in lci), per mode

@MODES@
`lci push` isolates by default, so the row `isolate` is the one for the push guard. What stays green there is mostly the machine of the developer: home folder, exported variables, logins, tools, local images, local tags, and files that are not committed yet.

`--hosted` finds only two more than `--isolate`: an unavailable Python version (syp04) and a `container:` image that exists only here (st29).

## False alarms (GitHub green, lci red)

- rel12, `type: bool` of a dispatch input: known #1156.
- env07, a hard `/home/runner/work/...` path: design (ADR 0083), lci has the paths of this machine.
- rel07, rel08: lci runs a workflow whose `paths:` do not match, only for a new branch from a root commit: design (ADR 0077).
- Six false warnings on green jobs: ms8.

## 5b2d0a9

The catalogue was also run with 5b2d0a9 in the default mode (all but `syntax.yml` of ms-cat-main, which 5b2d0a9 refuses because of `shell: bsh`). No entry is right in 5b2d0a9 and wrong in main. Main now agrees with GitHub in about 14 entries where 5b2d0a9 did not (for example syn05, syn13, syn28, syn53, reu13, reu15, reu16, rcp12, job20, rel01, rel02, rel13, rel14, rel18, exq11, per04, rcp16).

## Not verified

- Nothing about Windows, WSL or macOS.
- `ms-cat-gh` was not run in lci.
- git13 and st11 use a small text in place of an LFS pointer (GitHub refuses a push with an unknown LFS object), so real LFS files are not tested.
- per01 (`git push` with `contents: read`): the proxy of this machine gives git a login, so lci passes here; not an lci result. ms2 uses a dummy credential helper and `git credential fill` in its place.
- Env06 and ctr12 differ because lci ran as root here (#1299).
- Warning annotations of green jobs on GitHub were not compared.

## Table

@TABLE@
