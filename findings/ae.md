# AE: main 0816af9d next to e0abca6 in the default mode and with `--hosted`

Regression sweep over the stored fixtures (branches `fx/<name>`), one Linux host (Ubuntu 24.04), 2026-12-24, 17:04 to 19:00 UTC.
New build: main 0816af9d (batches 13 and 14). Older build: e0abca6 (main before them). 5b2d0a9 only by hand.

**Short answer:** two things are worse and were not reported. Both are low or rare:

1. `ae1` (`issues-ae.json`): the output of a reusable workflow call that is one expression with the value negative zero is `0`; GitHub and e0abca6 give `-0` (#914).
2. `ae_c1044.md` (comment for the open #1044): a `run-name:` that only GitHub's server refuses now stops the whole run with exit 2, also the good files; e0abca6 ran them (#919).

The third one, `mp-min-genbad`, is the known #1496. No regression was found that only `--hosted` or only a second run in the same clone has.

## Numbers

A fixture counts as different when no value of one item (exit code, job result, step, `DIFF::` line, gap, warning, annotation) of the
new build is a value of the older one, in 3 runs of each build.

| mode | fixtures run | of | the same | only new warnings | different | only path names or random values |
|---|---|---|---|---|---|---|
| default (`d`) | 1581 | 1702 | 1407 | 34 | 119 | 21 |
| 4 runs in one clone (`t`), default mode | 169 | 189 | 150 | 3 | 12 | 4 |
| `--hosted` (`h`) | 556 | 1480 | 504 | 17 | 32 | 3 |

- Equal to GitHub in every compared item: `d` 721 (e0abca6: 674), `t` 74 (72), `h` 278 (262).
- lci runs: 3858 (`d`), 1656 (`t`), 1320 (`h`); no run hit the driver's time limit.
- Selection: the names that the LK sweep ran, without `pt-min-ctrname` (it leaves its container behind), and 10 that LK did not
  reach. The safety filter of the earlier sweeps stays in force. Order: seeded (1502), fixtures up to 6 s first.
- `t`: 149 of a seeded sample of 150 (seed 1504; the missing one is `pt-min-ctrname`) and 20 of the 39 fixtures with known
  second-run effects. Two runs with `--no-cache`, then two plain ones with the leg cache.
- `h`: seeded (1503) and spread over 233 name prefixes, from 1480 candidates: up to 10 s, and only tool versions that the host already has.

## Worse: e0abca6 as GitHub, 0816af9d not

`ae_sweep.py worse <mode>` prints these, except the last row, which `show` has (`worse` pairs jobs without their matrix values).

| fixture | GitHub and e0abca6 | 0816af9d | verdict |
|---|---|---|---|
| `na-types` (`V_cl04`) | `-0` | `0` | **new, `ae1`**: 8a6c0a4d (#914). Same in the default mode, `--isolate`, `--hosted` |
| `pi-min-runname` | `ctrl.yml`, `text.yml` run | exit 2, no jobs | **comment for #1044**: b8a97ac1 (#919). Minimal: `ae-min-runnamestop` |
| `mp-min-genbad` | job fails | job passes, gap `unsupported:local-action-missing` | known #1496. In `t` only in run 1: from run 2 on the file is there |
| `ph-enc`, `ra-mfile`, `va-match`, `ph-min-badmatch` | matcher message without a position | the same text on another annotation row | text only, from #927 |
| `mw-manifest`, `wp-load`, `vs-min-noshell`, `qa-min-dockimg`, `i-comp-misc`, `xl-fuzz1` | `Failed to load` with another path form | `./a/...` form | text only, known from AA; the job result is better than before (#873, #874) |
| `pb-min-noid`, `pb-min-parbg` | no such step | extra step `Wait for parallel steps` | step list only, #872 |
| `ng-min-deep` | no such text | `Failed to save: lstat ...` | text only, #949; the exit code is better than before |
| `ra-mfile` (`code`) | none | 5 more exit code annotations | annotation only |
| `mq-g21`, `sv-if`, `i-reuse-graph`, `i-reuse-runtime-badnum`, `zc-re-i-reuse-graph`, `zq-call-types` | one skipped job `call / x` | one per leg, `call / x (a)` | known: `lp_c886.md`, #1421 |

`pf-min-callout` and `pi-min-negzero` are printed too, but only because the step title now holds another value; both are better.

Looked like a regression and is none: `na-min-hashcall` (marker `H`). The value is random in all three builds (6 runs each by hand; #1069).

## Better, by fix

| fix | fixtures |
|---|---|
| #886 names of called matrix jobs | `i-reuse-*`, `zc-re-i-reuse-*`, `mq-g*`, `qd-out2`, `qd-out3`, `qy-*`, `rc-ctx`, `na-r1`, `ni-call10`, `ni-cf2`, `sn-min-callmp`, `sv-*`, `vh-min-callout`, `vy-min-ltwf`, `wa-*`, `xa-names`, `xp-min-callin`, `xp-min-callname`, `yb-min-reqdef`, `yb-min-gjob`, `yz-call`, `zp-min-call-secret-mask`, `zq-*call-*`, `zv-min-deadlock`, `nx-min-callfailout`, `pg-min-calledleg` |
| #913, #915, #916, #918 server rules | `pi-json`, `pi-lazy`, `pi-min-eager`, `pi-min-srvjson`, `pi-min-withjson`, `pi-min-callout`, `pi-min-negzero`, `pg-min-srvcomment`, `qo-*`, `nk-min-trailcomma`, `mn-min-negzero`, `rn-negz`, `rn-vals` |
| #917 key order | `pi-min-order`, `pi-ord`, `pi-real1`, `na-min-keyorder`, `xd-fuzz1` |
| #920, #921 length limits | `pi-lim`, `pi-min-complen`, `pi-min-explen` |
| #1053, #1054 | `pf-min-varsgap`, `pf-sinks`, `pf-min-callout`, `nx-sec`, `se-sec` |
| #859 to #867 background steps | `pb-min-*` |
| #873, #874 action files | `mw-manifest`, `qa-min-dockimg`, `vs-min-noshell`, `wp-load`, `i-comp-misc`, `xl-fuzz1` |
| #887 `cache-mode` | `pe-cmcall`, `pe-min-cmcall` |
| #926 to #928 problem matchers | `ph-min-streams`, `ph-min-badmatch`, `ph-min-utf16match`, `ph-enc`, `ra-mfile`, `va-match` |
| #947, #948, #949, #951, #952 | `mj-min-hashname`, `mj-nonutf`; `pm-min-socket`; `ng-min-deep`; `pm-raw`, `pm-min-rawold`, `pm-min-rawow` |

The fix is taken from the subject of the change and the kind of difference; the builds between were not bisected for the better ones.

**Neutral.** New warnings: tags of origin that a single-branch clone does not have (#976, ADR 0217) and "the git repository changed" (#1074).
Path names of #1055: `ug-min-gopathbin`, `wd-min-pathdir`, `uf-nodefile`, `xd-load1`, `ym-min-annpath`, `ze-py`, `pl-min-bashcache`.
In `pi-json` the failed jobs `mt46`, `mt47`, `mt75` have another name than before, and the GitHub record has no job of that name for either build.
Lost output in both builds alike: `uw-min-nodethrow` (after a line of 300 KB, not in each run).

## Not verified

- Not reached: 121 of 1702 in the default mode (10 up to 6 s, 75 up to 20 s, 36 longer), so slow fixtures are under-represented; 924 of the
  1480 `--hosted` candidates; 20 of the 189 second-run fixtures. `ae_sweep.py run d <secs>` goes on with them.
- `--hosted` candidates needed tool versions that the host has, so the download of a missing version was not compared.
- Fixtures newer than `lc_index.json` (about 378) and those that the safety filter excludes were not run.
- Both builds ran on copies of ONE fresh clone, not on two downloads.
- The reader keeps 20 warnings of a run; a difference behind that is not seen. The displayed `run-name:` was not compared.
- Some hosts are refused by the network of this machine (python.org, astral.sh, playwright, gvt1). Steps that need them fail in both builds.
- The rule for job names in `ae1` was measured with two GitHub fixtures only. Windows and macOS were not run.


**Filing:** ae1 is no issue of its own. It belongs to #1313 and went there as a comment (`ae_c1313.md`); the text of the draft was in `issues-ae.json`.
