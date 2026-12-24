# LC: the stored corpus against main

lci main e0abca6 on one Linux host (Ubuntu 24.04), 2026-12-24. Each fixture with a branch `fx/<fixture>` was cloned
again and run with `lci run --json --isolate --os-policy strict --no-cache --parallel 2`. The result is compared with
the stored GitHub run of the branch head: job conclusions, step conclusions, exit codes, `DIFF::` markers, annotations.

## Numbers

- Fixtures with a branch or a folder: 3948 (`lc_index.json`: run ids, tools, reason when it is left out).
- Runnable here by the filter: 1718. Compared: **1658**. Skipped in the sweep: 12. Not reached: **48**.
- Compared: 9970 Linux jobs of GitHub with 57892 steps, 54927 markers and 1591 exit codes.
- No difference: 702. New: 2 (lc1, lc2). Unexplained and still open: 0.
- Left out by the filter: third-party action 503, other tools 272, size or time 195, `PATH` changes 176, no branch 154,
  own `.lci.yml` 115, `eval` of env 106, network 102, git config 76, processes 72, large 68, secrets 64, docker 56,
  removes files 55, image 55, global install 52, no workflow 35, no push run 29, lci arguments 21, pip without
  setup-python 10, no Linux job 9, system 5.
- Skipped in the sweep: `mk-names` (filter: system: ipcmk), `nl-min-nvmuse` (filter: system: nvm), `nx-gen3` (too many jobs for the time limit), `sv-lim` (too many jobs for the time limit), `sx-load` (too many jobs for the time limit), `t-py-matrix` (filter: network: Nc), `v-mx256` (too many jobs for the time limit), `wu-link` (filter: link out of the tree), `wu-link-iso` (filter: link out of the tree), `xi-fuzz1` (too many jobs for the time limit), `xz-sites1` (filter: lci_args: --os-policy all), `yk-big` (too many jobs for the time limit).

## Classes

One class for each fixture, the most important difference decides. All members: `lc_classes.json`.

| Class | Fixtures | Note | Examples |
|---|---|---|---|
| agree | 702 | nothing differs |  |
| open issue names the fixture | 257 | the difference is the one that the issue describes, or rows that belong to its companion issue | `ma-min-nodeopts`, `ma-min-socklen`, `mc-min-svcname`, `md-min-boxrunnum`, `mf-min-calledfile` |
| annotations only | 130 | mostly #961, #1042, #1314 | `a-py-env`, `b-node-cachepath`, `d-artifacts`, `d-expr2`, `d-hash` |
| read by the child of the fixture (same rows in out/<fx>/linux.json) | 80 |  | `md-min-boxart`, `mg-g`, `mj-artpat2`, `mj-call`, `mj-min-artext` |
| rest of a closed issue | 72 |  | `n-min-wd-empty`, `qd-min-mcout2`, `qk-min-mxmax`, `qk-num`, `qn-min-vargap` |
| design or gap named in an ADR | 67 |  | `a-go-test`, `a-min-goroot`, `c-expr`, `i-reuse-callmatrix2`, `l-art-layout-iso` |
| lci stops the whole run for a file that GitHub refuses too (#1044 for the good files beside it) | 65 |  | `e-invalid`, `i-min-call-boolnum`, `i-min-call-numbool`, `i-min-call-strbool`, `i-min-call-strnum` |
| host, tool version or blocked network | 61 |  | `a-min-uv-cache`, `a-py-uv`, `b-node-engines`, `f-go-spec`, `f-min-py-pipcache-post` |
| method (second attempt on GitHub, forced push, deleted tags, single-branch clone, login) | 56 |  | `e-event`, `e-events`, `e-ifref`, `e-min-create`, `e-paths` |
| row that GitHub does not list (failed job without a leg) | 45 |  | `i-reuse-runtime-badnum`, `j-min-coe-nonbool`, `j-mx-empty`, `mq-g24`, `qv-min-joinsep` |
| exit code of a step without a process | 43 |  | `c-composite`, `i-comp-js`, `i-comp-misc`, `i-js-post`, `o-min-cmd-annot` |
| known, open issue | 31 |  | `i-reuse-callmatrix`, `mn-srv10`, `mq-g02`, `mq-g28`, `no-min-dispsec` |
| names #886 | 25 |  | `i-reuse-graph`, `i-reuse-types`, `mq-g30`, `mu-call`, `ni-cf2` |
| time or chance | 22 |  | `md-min-loglines`, `mj-artpat`, `mq-g05`, `mq-g07`, `mq-g18` |
| new (lc1, lc2) | 2 | issues-lc.json | `mq-g21`, `vp-gen1b` |

"Read by the child of the fixture" was matched by program: the same rows are in `out/<fixture>/linux.json`, which the
child of that fixture made with e0abca6 and explained in its notes. These were not judged again.

The classes rest on the notes of the earlier children (nq, nk, pg and the child of the fixture) wherever they name the
rows. "Unexplained: 0" means that the main difference of each fixture has an explanation, not that each row was reduced.

## New

- lc1 (low), `lc-min-callskiplegs`, found in `mq-g21`: a matrix job of a called workflow that its `if:` skips at run
  time has one row for each leg; GitHub has one. The same in 5b2d0a9.
- lc2 (main only, low), `lc-min-idxcmp`, found in `vp-gen1b`: an index with a comparison, `steps[a > b && 'x' || 'y']`,
  is false as a condition.
- Comment candidates: `lc_c961.md` (`lc-min-errannot`), `lc_c1042.md` (`lc-min-shimwarn`), `lc_c1043.md`
  (`lc-min-callunder`, `lc-min-callplain`), `lc_c1169.md` (`lc-min-filterkeys`).
- `lc-min-nulexpr` is a duplicate of #964. `lc-idx1` and `lc-min-stepsidx` are the wider forms of lc2.

Modes: lc1 has the same result in the default mode, with `--isolate`, with `--hosted` and in 5b2d0a9. lc2 is wrong in
the default mode, with `--isolate` and with `--hosted` in main; 5b2d0a9 is right in the default mode and with `--isolate`.

## Fixtures of open issues that agree

92 fixtures of open issues have no difference in this run (list: `open_agree` in `lc_classes.json`). The titles were read, and
the data of some of them; no fixture was run again in the special way of its issue. By the titles all need something
that a plain run does not have: another mode or option, a second run, a host state, a user who is not root, or a race.
`pk-min-defname` (#938) and `no-min-stepname` (#1170) differ only in step names, which this driver does not compare: both issues are still right.
So no open issue is shown to be fixed.

## Known, but without an issue

- `vf-min-cache-restorefail` (https://github.com/sankalphs/lci-difftest/actions/runs/48081453206): a restore of
  actions/cache that tar cannot extract is a warning and a miss on GitHub; the step fails in lci (false red). ADR 0102
  names the difference as older than the ADR, `vf.md` finding 2 has the details. No open or closed issue has it.

## Side effects of one bad file

In 65 fixtures lci stops the whole run for a file that GitHub refuses too (#1044 and the issues of the same kind).
The 55 that were compared before 07:30 UTC ran again without the refused files (`lc_sweep.py good`), where other files
are left: these match, apart from known differences (#1287, #1263, #961).

## What this comparison does not see

- Step names, log text, gaps, notes, warnings, the order of jobs, Windows and macOS legs.
- Fixtures left out by the filter (more than half of the corpus).
- lci in the default mode and with `--hosted` for the whole corpus, and 5b2d0a9 for the whole corpus.
- Tool versions of the host differ from the image (setup-* gap `version-mismatch`), so tool results are weak evidence.
- Docker network: when the host has no free address pool left, jobs with a container fail with
  `all predefined address pools have been fully subnetted`. Two results were made again after that. `pt-min-ctrname`
  leaves its container after each run (#1014): remove it.
- This host has no `LANG`, the runner has `C.UTF-8`.
  `wx-rotemp` and `ri-pctpath` differ for that reason (#1141); `wx-rotemp` agrees with `LANG=C.UTF-8`. Set it next time.
- The host user is root: rows about files that cannot be written are weak evidence.

## Driver

`findings/lc_sweep.py`, with a work folder in `LC_WORK` and an old binary in `LCI_OLD`:

- `index` writes `lc_index.json`; `order` prints the order; `run <seconds> [fixture...]` goes on where it stopped.
- `diff [fixture...]` compares the stored results again, offline.
- `one <isolate|shared|hosted|old|oldshared> <fixture>...` runs one mode.
- `good <fixture>...` runs without the files that GitHub refuses.

## Next

Not reached: `c-min-mask-encoded`, `mc-min-originself`, `mf-dup`, `mk-min-keepcache`, `mk-min-workers`, `mk-rerun2`, `mq-g25`, `na-min-hashindex`, `nd-min-sqlite`, `pi-min-eager`, `pi-min-negzero`, `pj-min-failname`, `pv-min-deepen`, `px-min-exprkey`, `qe-cache1`, `qg-js3`, `qo-min-calloutsec`, `qz-min-cidlen`, `ra-min-mlegacy`, `rb-min-repobad`, `rb-min-repocase`, `rc-anchors`, `rd-gen3`, `rn-vals`, `rq-min-wfperm`, `s-cmake`, `sb-anncap`, `sd-pyold`, `se-sec`, `sv-min-us`, `u-min-iso-ftags`, `ue-difmat`, `uk-ign-iso`, `uq-go`, `v-call50`, `v-mxadd257`, `v-size70k`, `wq-min-ucase`, `wu-long`, `xd-min-rtparse`, `xe-fs`, `xp-min-boolsp`, `xp-min-tmo`, `yb-min-notcall`, `yk-nodes`, `yx-min-iferrrt`, `ze-min-py-poetry`, `zl-min-headfile`. The same list is `left` in `lc_classes.json`.

## Filing (orchestrator)
- #1421-#1423 (lc1 #1421, lc2 #1422, lc3 #1423). Comments #961, #1042, #1043, #1169. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones. lc3 is the open question about vf-min-cache-restorefail; it was added by the orchestrator.
