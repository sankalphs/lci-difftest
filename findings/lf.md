# LF: executable suite of the open issues #859 to #1387

`findings/repro.py` with one case file for each issue in `findings/repro/` (how to use it: `findings/repro.md`). 565 cases: 528 issues (without #1285) and 37 cases for comments with a repro of their own. Linux only (Ubuntu 24.04, x64, docker 29). Builds: lci main e0abca6 and 5b2d0a9.

## 1. Numbers

| set | cases | still | fixed | unclear | not-run |
|---|---|---|---|---|---|
| e0abca6, issues | 528 | 509 | 0 | 0 | 19 |
| e0abca6, comments | 37 | 37 | 0 | 0 | 0 |
| 5b2d0a9, main only | 74 | 7 | 54 | 10 | 3 |
| 5b2d0a9, the others | 491 | 378 | 4 | 93 | 16 |

On e0abca6 by class (issues and comments):

| class | cases | still | fixed | unclear | not-run |
|---|---|---|---|---|---|
| damage | 40 | 36 | 0 | 0 | 4 |
| false green | 251 | 245 | 0 | 0 | 6 |
| false red | 194 | 191 | 0 | 0 | 3 |
| wrong text | 47 | 47 | 0 | 0 | 0 |
| enhancement | 14 | 14 | 0 | 0 | 0 |
| docs | 8 | 2 | 0 | 0 | 6 |
| unrated | 11 | 11 | 0 | 0 | 0 |

- On e0abca6 all 546 cases that ran end with the described behaviour. **That is the state after my corrections, not a first result.** In earlier runs 15 cases said `fixed` and 31 more said `unclear` at least once. I looked at them, changed the case, the runner or the user that runs it, and ran them again until they said `still`; for none of them did I conclude that the issue is wrong. So 0 `fixed` on e0abca6 does not test the suite independently.
  - once `fixed`: #959, #1029, #1058, #1063, #1076, #1094, #1096, #1182, #1230-c1, #1242, #1314, #1319, #1348, #1352, #1386.
  - once `unclear`: #859, #870, #904, #910, #943, #945, #949, #949-c2, #956, #991, #1017, #1031, #1065, #1102, #1110, #1123, #1138, #1153, #1190, #1192, #1204, #1208, #1211, #1241, #1251, #1273, #1346, #1354, #1355, #1357, #1361.
- 396 of the cases have exactly one run on e0abca6 that says `still`; a rare race in them would not show.
- The numbers are merged from several runs: a case that I corrected ran again, and its last run counts. There was no single run of the final files from start to end.
- 8 cases need a normal user (#949 and its comment 2, #991, #1031, #1058, #1065, #1208, #1355). They ran as uid 1000 in a `node:20-bookworm` container, all others as root on the host.
- Stub binaries that do nothing: exit 0 with empty output gives 539 unclear, 26 not-run; exit 1 with empty output gives 539 unclear, 26 not-run. No `still` and no `fixed`. (In the first run #1073-c1 said `fixed`; it has a guard now and ran again.) The stub runs had a limit of 60 s for each case. The 7 cases among the not-run that need a normal user were not run with the stubs, only judged offline with an empty answer.
- The time-dependent cases #944, #959, #1063, #1076, #1094, #1225, #1239 and #1298 said `still` in at least three runs of their final version, #1386 in four and #870 in four of five (once `unclear`).
- #1063, #1076 and #1094 depend on SIGHUP. Under `nohup`, lci inherits an ignored SIGHUP and the case says `fixed`, which is false. `repro.py` resets the signal now and says `still` also under `nohup`. Who runs the text by hand under `nohup` sees no difference to GitHub.

## 2. Cases on e0abca6 that are not `still`

| issue | verdict | reason |
|---|---|---|
| #989 | not-run | the job runs for 17 minutes |
| #990 | not-run | writes to /tmp of the machine |
| #1055 | not-run | the workflow calls sudo |
| #1135 | not-run | needs a musl machine with internet access |
| #1136 | not-run | needs a Debian or Ubuntu machine without python3-venv |
| #1173 | not-run | the workflow uses sudo to remove folders of the system and all unused docker images: only in a machine that you can throw away |
| #1188 | not-run | `dotnet pack` needs ci.dot.net, which the network settings of this session refuse (HTTP 403) |
| #1207 | not-run | the workflow calls `tmux kill-server`, which ends all tmux sessions of the user |
| #1209 | not-run | the workflow starts a server with sudo |
| #1210 | not-run | reads and writes fixed names in /tmp of the machine |
| #1245 | not-run | needs Python 3.14 in the tool cache without its test package (from an older lci with access to python.org), and waits for a dead proxy |
| #1264 | not-run | a documentation text |
| #1297 | not-run | leaves a System V segment and a file in /dev/shm on the machine |
| #1301 | not-run | needs a temp folder on another file system (the text mounts a tmpfs as root) |
| #1367 | not-run | a text of the documentation is wrong; no lci binary shows it, read the file that the issue names |
| #1368 | not-run | a text of the documentation is wrong; no lci binary shows it, read the file that the issue names |
| #1369 | not-run | a text of the documentation is wrong; no lci binary shows it, read the file that the issue names |
| #1370 | not-run | a text of the documentation is wrong; no lci binary shows it, read the file that the issue names |
| #1372 | not-run | a text of the documentation is wrong; no lci binary shows it, read the file that the issue names |

All of them are not run; none is `fixed` or `unclear`.

## 3. 5b2d0a9 against the "(main only)" marks

**Main only: 54 of 71 cases that ran are `fixed`.** The other 17:

- #894, #896, #898, #899, #900, #902, #903, #904, #905: 5b2d0a9 has no rust or .NET shim and skips the step, as the texts say; they are compared there with `remote_actions: true`. With that line in `.lci.yml` they are `fixed` (one run each; #894 was wrong in a run with the shared RUSTUP_HOME of the machine and right in one with a private one, I did not look for the cause; #899 in all values that the text names), except one job of #896.
  In #896 the job `headref` (`@refs/heads/stable`) is skipped with a gap, as the text says.
- #1070, #1117, #1159, #1222, #1283, #1377, #964, #1068: the texts say what 5b2d0a9 does instead (only a part is main only, another leg name, or the whole run is refused), and that is what the run shows.

**Not main only: 378 are `still`, 4 are `fixed`, 93 are `unclear`.**

- `fixed`, and the text says so: #967, #1033, #1153, #1356 (one part of the issue is new on main; the case tests that part). In #1153 the title has no "(main only)", but the text says that the output of 5b2d0a9 is valid.
- `unclear` because 5b2d0a9 refuses the file (background steps, `case()`, `cache-mode`) and stops the run at the first invalid file: #859, #860, #862, #863, #864, #865, #866, #867, #868, #869, #870, #871, #872, #887, #913, #917, #919, #925, #959, #968, #969, #970, #971, #972, #973, #974, #975, #985, #987, #993, #1045, #1046, #1051, #1052, #1082, #1156, #1158, #1160, #1161, #1204, #1223, #1247, #1287, #1313, #1352.
- `unclear` because 5b2d0a9 has a third behaviour (no annotations in `result.json`, no matchers, no shim, other names of called legs): #876, #878, #901, #906, #911, #914, #916, #918, #926, #929, #930, #935, #937, #941, #946, #956, #961, #999, #1017, #1039, #1050, #1066, #1069, #1122, #1143, #1170, #1182, #1185, #1186, #1194, #1195, #1197, #1199, #1212, #1216, #1220, #1221, #1224, #1257, #1260, #1282, #1293, #1308, #1323, #1334, #1335, #1350, #1373.

I compared these with the **Versions** line of each text; most texts name the other behaviour of 5b2d0a9 themselves. An `unclear` neither supports nor contradicts that 5b2d0a9 has the issue. One real contradiction:

| issue | text | seen on 5b2d0a9 |
|---|---|---|
| #1050 | "5b2d0a9 gives the same result" | not for `embedded.yml`: its job passes on 5b2d0a9 and fails on main. The other three files are the same. |

`findings/la_rootcauses.json` has `main_only: false` for #1037 and #1038; their titles and the run say main only. The case files have it right.

## 4. Texts

I found no repro that is wrong on e0abca6 when it is followed as written, in a terminal and with the tools that it names. Small points:

| issue | point | correction |
|---|---|---|
| #1050 | see above | "**Versions:** ... 5b2d0a9 gives the same result for `env.yml`, `concurrency.yml` and `runson.yml`; the job of `embedded.yml` passes there." (`lf_c1050.md`) |
| #1386 | `kill -TSTP` stops lci only when its process group has a parent in the same session. From a script without a terminal (`setsid`, a CI job) the kernel drops the signal and the run is green. | `kill -STOP $!` works everywhere (4 of 4 runs `still`; with `-TSTP` from the runner 2 of 2 green). From an interactive shell the text is right. |
| #1030 | `git commit --amend --no-edit --date=now` within the same second as the first amend gives the same commit id, so nothing is pruned and the second run is green. Seen with 5b2d0a9, whose first run takes under a second. | `git commit -q --amend -m again` |
| #1319 | the command line has no `--secret-file`; the sentence above it asks for one | none needed, but who copies only the block sees no difference |
| #956 | the block needs a bun 1.2.5 on PATH and `--strict`, both only in a comment line; with another bun the row is different | none needed |
| 425 of 481 texts with a clone line | no `--single-branch`: the clone takes over 4,000 branches | add it when a text is edited for another reason |

## 5. How far a verdict can be trusted

- The values for `fixed` come from the GitHub run that the issue cites (stored result, markers and conclusions), or from the text where GitHub shows nothing (warnings, hints, `lci status`).
- 27 issues can also be closed by a gap or a warning. Their cases have a check with `enough: true` that looks for a word in new gaps and warnings. The word is my guess, so such a fix can still read `still`: look at the text before you trust it.
- `still ... only in part` after a fix can mean that one value of the fixture belongs to another issue. I removed the ones that I found (#886, #899, #903, #943, #963, #965, #1241).
- Two drafts tested the wrong thing and were `still` for a wrong reason until I read them (#908 without `--failed`, #1140 without nvm), #1182 used `--os-policy strict`, where the gap exists already. I read title and checks of all generated cases once; a second mistake of this kind is possible.
- A failed download is not a proof: with one of the usual network, docker or disk errors in a failed step the verdict is `unclear`, never `fixed`.

## 6. Not verified

- Whether the suite cleans up all docker objects in every case: #1014 and #1303 left named volumes until the last hour, which I saw only at the end. Both have a clean-up now.

- The 18 marked cases and #1188 of section 2. #1188 needs `ci.dot.net`, which the network settings of this session refuse.
- `aka.ms` and `ci.dot.net` are refused, so the job `quality` of #903 is left out.
- Comments with a possible repro that have no case: #933 (1), #966 (4), #1006 (1), #1038 (1), #1060 (1), #1079 (2), #1099 (1), #1110 (1), #1122 (2), #1144 (2), #1147 (1), #1188 (1), #1199 (1), #1252 (1), #1264 (1), #1287 (1), #1288 (1), #1358 (1). Only a part: #1098 comment 4 (`breakpoint`), #1137 comment 1 (`uv`), #1141 comment 1 (bash, ruby).
- #945 tests one of its rows (the whole fixture takes more than the limit of 180 s), #1250 only the four workflow files, #1033, #967 and #1356 only one of two forms.
- No Windows, macOS or WSL result.

## 7. One run of all files from start to end (orchestrator)

e0abca6, 2026-12-24 09:27 to about 10:20 UTC, as root, `--jobs 2`, no `--rustup-home`, two to four other children busy on the machine: 530 `still`, 2 `fixed`, 6 `unclear`, 27 `not-run`.

- The 27: the 19 of section 2 and the 8 that need a normal user.
- `fixed`: #870 and #1080. Both said `still` when they ran again at once; they depend on chance or time. `unclear`: #1212 (the limit of 180 s) also said `still` then. So one `fixed` for a case with a race is no proof: run it three times.
- `unclear`: #936, #1125, #1189, #1230-c1 and #1266. The private rustup folder was empty, so `cargo` had no toolchain. `repro.py` now links the default toolchain of the user into it; all five say `still`.
- #1158 had said `unclear` before that run because a word was missing in its check; corrected.
