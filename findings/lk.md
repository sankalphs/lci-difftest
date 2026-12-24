# LK: the stored corpus in the default mode (twice in one clone) and with `--hosted`

lci main e0abca6 on one Linux host (Ubuntu 24.04), 2026-12-24. Goes on from `lc.md` (`--isolate`). Each fixture with a
branch `fx/<fixture>` was cloned (single branch) and run with `lci run --json --os-policy strict --no-cache` twice in the
same clone (`s1`, `s2`), and with `--hosted` in a second copy. Compared with the stored GitHub run, with the result of
`--isolate` (LC, for the rest made here) and with each other: job and step conclusions, exit codes, `DIFF::` markers,
annotations. Before and after each default run: HEAD, refs, index, config, stash, hooks, tracked, new and ignored files.

## Numbers

- Compared: **1693** fixtures. With `--isolate`: 1693, with `--hosted`: 1501 (left out for 192, mostly because a setup step
  asks for a tool version that `/opt/hostedtoolcache` does not have: lci would install it there).
- Fixtures without any difference from GitHub: default mode first run 711, second run 692, `--isolate` 727,
  `--hosted` 682 (of the 1501).
- With a difference that depends on the mode: **167**. All other differences are the same in each mode, and
  `lc.md` has them. No conclusion, exit code or marker was wrong only with `--hosted` (only paths in annotation texts).
- The 48 fixtures that LC did not reach with `--isolate`: 26 agree, 19 have a difference of a known issue or a note of an
  earlier child (#1069, #1100, #913, #1313, #908, #1050, #886, #962, #574 and others), 3 were too slow (below).
- Unexplained and still open: 0. New: 5 (below).
- Skipped by the filter: none.

## Classes of the differences that depend on the mode

A fixture can be in more than one class. Most fixtures were made for one special point, and many for the reused slots of
`--isolate`, so the numbers show how the classes compare, not how often a real workflow meets them. Members:
`lk_classes.json`. FG = a job is green in the default mode and red on GitHub, FR = the other way round, values = only
steps, markers or annotations differ. The kind is the worst one of the fixture (for B only what the second run adds).

| Class | FG | FR | values | known by | what lci says |
|---|---|---|---|---|---|
| A: files of another job of the same run (one work tree) | 9 | 15 | 10 | ADR 0030, 0091, README | red run: line about left files; green run: nothing for ignored files (**lk1**), a general line for others, first run only |
| B: files of an earlier run | 2 | 25 | 19 | ADR 0030; #1230 | as A; from the second run on nothing (comment for #1230); `.venv` of setup-uv v5: **lk4** |
| N: `find`, `grep`, `hashFiles` see `.git/lci` | 0 | 1 | 2 | ADR 0036 | nothing (**lk2**) |
| E: job without checkout sees the repository | 2 | 0 | 7 | #1340 | nothing |
| D-sparse: `sparse-checkout` not applied | 2 | 0 | 7 | ADR 0040 | only a note in `result.shimmed[].notes` (**lk3**) |
| D-note: `filter`, `fetch-tags`, `fetch-depth` not applied | 0 | 0 | 5 | ADR 0040 | note; does not change a job conclusion here |
| D-gap: checkout with `ref:`, `path:` or submodules that the default mode cannot do | 2 | 6 | 15 | ADR 0040 | gap `unsupported:checkout-*`, status refused |
| C: history, branches, tags, shape of the clone | 1 | 5 | 14 | ADR 0040, 0082; #1232, #977, #1034, #1343 | warning for the plain git commands; nothing for `origin/<branch>`, tags, `branch.*` settings and `--unshallow` (comment for #977) |
| F: a step changes, moves or deletes the repository, or a second checkout does not restore it | 1 | 7 | 5 | ADR 0040 ("changes nothing"); #1074, #1231, #1034 | nothing, or the general line on a clean tree (**lk5**) |
| HOME: file in the home folder of an earlier job (also with `--isolate`; `--hosted` is right) | 1 | 0 | 0 | #1192 and the issues of that kind | nothing |
| W: name of the workspace folder (`--hosted` is right) | 0 | 0 | 7 | ADR 0082 | nothing; only values differ |
| T: text of an annotation, random ids | 0 | 0 | 17 | - | not judged as a difference |
| M: method, chance or this host (forced or skipped pushes, second attempts, parallel jobs, address pools, `pt-min-ctrname` leaves its container) | 3 | 2 | 12 | #1014, #1294 | - |

## Which silent false green of the default mode comes first

Judged by hand: the false green fixtures were run again as a user does it (`lci run --json` with leg cache, twice, then
`lci status --local`). "Silent" = no line in `warnings` and no gap that names the cause.

| Rank | Cause | Fixtures with a job that is wrongly green | silent |
|---|---|---|---|
| 1 | a job uses files that another job of the run left (A) | 9: `mt-min-dangling`, `mu-min-outpath`, `mr-turbo`, `mu-min-bumpmake`, `nh-min-tarsum`, `po-min-slotperl`, `po-min-slotnested`, `pv-min-filter`, `mp-min-genbad` | the first two always, status "ready"; the next six in the second run (in the first: "the run changed the working tree", no word about the job); `mp-min-genbad` has a gap |
| 2 | no checkout step (E, #1340) | 2 (4 jobs): `ms-min-nocheckout`, `qy-envx`; 7 more read files that are not there on GitHub | always; status "ready" for `ms-min-nocheckout` |
| 2 | `sparse-checkout` not applied (D-sparse) | 2: `wk-min-cone`, `tl-min-sparsedash`; 7 more see other files | always (a note in the JSON only) |
| 2 | files of an earlier run (B, #1230) | 2: `nf-min-tmpdep`, `vj-min-postreload`; and `lk-min-rerungreen` | always in the run that is wrong; status refuses only when the files are not ignored |
| 5 | history and refs (C) | 1: `mc-min-originself` (#1232) | always |
| 5 | hook or setting that a second checkout would run or restore (F) | 1: `rz-min-cocrlf2` | a warning, but about `~/.gitconfig` |
| 5 | home folder (HOME) | 1: `ny-min-cmakereg` | always, also with `--isolate` |

With a word: `ref:`, `path:` and submodules (D-gap; 2 false greens, both with a gap, and `lci status` refuses).
So one warning for "this job uses a path that another job or run made" (lk1, #1230) covers ranks 1 and part of 2, and
two checks of the workflow text cover the rest (#1340, lk3).

More severe than any false green is lk5: the default mode can delete unfinished work of the user.

## New

| Key | Fixture | GitHub | |
|---|---|---|---|
| lk5 | `lk-min-lostwork` | https://github.com/sankalphs/lci-difftest/actions/runs/51549423082 | `git clean -ffdx` or the gh-pages steps delete uncommitted edits, new files and `.env` of the user; exit 0, no word. Seen in `mp-min-comppost`, `mo-min-oldtags` (also `.git` gone), `mo-bn1`, `mp-post2` |
| lk4 | `lk-min-uvvenv` | https://github.com/sankalphs/lci-difftest/actions/runs/51546886961 | (main only) setup-uv v5 with `python-version` fails when `.venv` is there: second run, matrix, or the user's own `.venv` |
| lk2 | `lk-min-grepself` | https://github.com/sankalphs/lci-difftest/actions/runs/51543926442 | `find`, `grep -r` and `hashFiles('**')` see `.git/lci` |
| lk1 | `lk-min-ignoredleak` | https://github.com/sankalphs/lci-difftest/actions/runs/51541686448 | (enhancement) no word in a green run when a job uses an ignored file of another job |
| lk3 | `lk-min-sparseneed` | https://github.com/sankalphs/lci-difftest/actions/runs/51544557813 | (enhancement) `sparse-checkout` only as a note in the JSON |

Comment for #1230: `lk_c1230.md`, fixture `lk-min-rerungreen`, https://github.com/sankalphs/lci-difftest/actions/runs/51541694957:
a red run turns green when it is called again without a change.
Comment for #977: `lk_c977.md`, fixture `lk-min-unshallow`, https://github.com/sankalphs/lci-difftest/actions/runs/51553863642:
`git fetch --unshallow` is red in each default run (`pp-min-unshallow`); the issue has it in one sentence only.

lk1, lk2, lk3, lk5: the same in 5b2d0a9. lk4: 5b2d0a9 is right (it makes no venv, #181).
All repro blocks were run as written in new clones on e0abca6 and 5b2d0a9.

## What a default run leaves in the repository

310 of 1693 fixtures changed the repository of the user in the first run. By kind (a fixture can have more than one):
untracked 203, ignored 106, tracked 29, refs 11, config 9, index 7, head 4, stash 3, exclude 3, hooks 2, shallow 2. ("untracked", "ignored": new files; "tracked": changed or deleted files.) Refs, HEAD, index, config, stash and hooks are the effects of
#1074, `shallow` is #1231/#1034. Tracked files deleted: `mp-min-comppost`, `mo-min-oldtags`, `mo-bn1`, `mp-post2`, and one
file each in `md-slot`, `yv-dirty2`, `ze-node`, `ze-min-node-lockroot`.

## Open issues whose fixture agrees (step 4)

92 fixtures of `open_agree` in `lc_classes.json`; 80 are named in the text of an open issue, 12 in a comment. Titles and
repro texts were read. 91 were in the sweep (`md-min-needsall` was not reached). 84 have no difference that depends on
the mode either, because the issue needs something else than a plain run. Seven have one, for another reason than the
issue: `mt-min-dangling` (A), `ne-min-watchloop` and `nf-min-tmpdep` (B), `pt-min-ctrrootfiles` and `pv-min-shallowmark`
(F); or for the reason of the issue: `mk-min-raceout` (#1294), `pp-min-unshallow` (#977).

- Repro run by hand here, plain and without a special way, **still right on e0abca6**: #1252, #1287, #1053, #982, #983,
  #1152, #1344, #1289, #938, #1170, #1365, #981, #1290.
- Need a special way that their text names (tag, `--parallel`, another user, a second command such as `status`, `doctor`,
  `watch`, `hook`, `--failed`, uncommitted edits, a changed host): not run again.
- #1242 not run: 152 s, over the time limit of this task.
- No issue is shown to be fixed.

## Not verified

- Not reached: 13: `a-go-test`, `md-min-needsall`, `mk-min-keepcache`, `mk-min-workers`, `mk-rerun2`, `mo-go1`, `np-pylist`, `nx-gen1`, `nx-gen2`, `nx-min-callmxout`, `nx-min-legbarrier`, `rt-co2-iso`, `yk-steps`.
- The clones of the sweep have `origin/<branch>` deleted and no upstream (as LC did), so class C is in part the driver's.
- The sweep ran with `--no-cache` and `--parallel 1` in the default mode; LC used `--parallel 2` with `--isolate`. Only the
  false green fixtures were repeated with the leg cache.
- `s2` is always the second run of the same commit. A second run after a commit or an edit was tested only for the new fixtures.
- Rows that are the same in all modes were not judged again (LC). Classes were given by reading the rows, not by reducing each one.
- lk5: `git reset --hard`, `git checkout -- .`, `git stash` and `rm -rf` on the workspace were not tried one by one. lk1 to lk5: only Linux.
- That a cache key with `hashFiles('**')` never hits with `actions_cache: persist` (lk2) follows from the changing hash; not tested.
- 5b2d0a9 only for the new fixtures, not for the corpus.
- `nl-min-tmplhook` commits in a step and gets no warning at all, `mv-min-commitloop` gets the general one: not followed (#1074).

## Rule slips, own mistakes and leftovers

- The driver was stopped and started again several times. Early on one lci process of its own went on in the same folder and spoiled
  `nd-min-sqlite`; that fixture, `pv-min-deepen` and `s-cmake` were run again and the driver now looks for such processes.
- `su-s1` and other Rust fixtures wrote to the `settings.toml` of rustup in the home folder of the host (lci put it back each
  time). From 08:35 UTC on the driver gives each run its own `RUSTUP_HOME` with a link to the toolchains, which is removed before the folder is deleted.
- One empty network `github_network_fe6c8096ce11` was removed: it was made at 08:32:54, during `pt-min-ctrname` of this
  sweep. The owner was judged by the time only.
- `/opt/hostedtoolcache/python/cpython-3.14.6` was made again at 08:52:10. No `--hosted` run of this sweep was at work at
  that second and none uses setup-python, so this is another child; not proven.
- The second copy for `--hosted` is a file copy of the fresh clone, not a second download.
- Empty network `github_network_6fd0e34e5870` (made at 08:35:12) is probably from two service container fixtures that were stopped with the
  driver at that minute (`pu-min-nohealth`, `pu-min-twoports`). It has no mark of its owner, so it was left.
- Older containers `lci-cc151df5d60c-job`, `lci-3a898c902e54-job` and `lci-f965aada400f-*` belong to others and were not touched.
- Left: branches `fx/lk-min-*` with their folders and `out/lk-*`. No processes or temp files. Images that the container fixtures pulled stay in docker (other children use the same ones).

## Driver

`lk_sweep.py` (needs `LC_WORK`, `LCI_OLD`, uses `lc_sweep.py` and `lc_index.json`): `run <seconds> [fixture...]` goes on
where `modes/` in the work folder stops, `one <s|hosted|isolate> <fixture>`, `cmp [fixture...]` compares offline and writes `cmp.json`.
The stored results (`modes/`, `res/`, `gh/`) are in the `dt/lk` folder of the scratchpad.

## Next

- Run the 13 fixtures that were not reached: `lk_sweep.py run <seconds>` goes on by itself.
- The same with `s2` after a commit that removes the step which makes a file (the finding of #1230 on the whole corpus).
- The default mode with uncommitted changes in the clone: which steps destroy or commit them (lk5, #1074).

## Filing (orchestrator)
- #1439-#1443 (lk1 #1439, lk2 #1440, lk3 #1441, lk4 #1442, lk5 #1443). Comments #1230, #977. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones.
