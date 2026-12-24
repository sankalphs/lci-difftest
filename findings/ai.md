# AI: the executable suite for #1494 to #1525 and for comments, and ten corrected older cases

53 new cases in `findings/repro/` (709 before, 762 now): 31 issues (#1494 to #1525; #1514 had its case) and 22 comments of the rounds aa to ag. How to use them: `findings/repro.md`. Linux only (Ubuntu 24.04, x64, docker, root). Builds: main 0816af9d, batch 13, e0abca6 and 5b2d0a9.

## 1. Numbers

| set | cases | still | fixed | unclear | not-run |
|---|---|---|---|---|---|
| 0816af9d run 1, issues | 31 | 30 | 0 | 0 | 1 |
| 0816af9d run 1, comments | 22 | 22 | 0 | 0 | 0 |
| 0816af9d run 2, all | 53 | 52 | 0 | 0 | 1 |
| 5b2d0a9, all | 53 | 39 | 6 | 7 | 1 |
| batch 13, 21 cases | 21 | 19 | 1 | 1 | 0 |
| e0abca6, 21 cases | 21 | 18 | 2 | 1 | 0 |
| stub `exit 0`, all | 53 | 0 | 0 | 52 | 1 |
| stub `exit 1`, all | 53 | 0 | 0 | 52 | 1 |

| class | cases | still in run 1 |
|---|---|---|
| false green | 27 | 27 |
| damage | 12 | 11 |
| false red | 8 | 8 |
| enhancement | 4 | 4 |
| wrong text | 2 | 2 |

- All 52 cases that ran say `still` on 0816af9d, in two runs of all cases (`--jobs 1`). That is the state after corrections and no first result: #1512, #1515, #1521, #1127-c1 and #1502-c1 said `unclear` or `not-run` at first, because the case was wrong. #553-c2 was changed again after both runs and then ran twice alone.
- Batch 13 and e0abca6 ran only the 21 cases without large tools; `-` in the table means not run.
- `fixed` side: each of the 52 cases said `fixed` at least once, with an older build (6) or with a variant on 0816af9d in which the reason is taken away (46). A variant proves that the case can say `fixed`; it does not prove that a repair in lci will look like that. The variants are not in the repository.
- Stub binaries (`exit 0`, `exit 1`, no output): only `unclear`, and `not-run` for #1516. The corrected older cases gave only `unclear` too.
- `unclear` on 5b2d0a9 has a reason in each case: it refuses the file (#867-c1, #1505, #553-c2, #1313-c1), it does not run the `on: create` file (#1513), the change of the step stays in the git config of the user (#1511), or it has the older form of #976 (#976-c4, also on batch 13 and e0abca6).

## 2. Not run

| case | reason |
|---|---|
| #1516 | `ray stop` ends every Ray cluster of the user, and lci has no way to hold it back: only in a container or VM |

Left out inside cases, because of size or because the cause is the same: vcpkg and zig of #1497; the second run (false red) of #1499; the emulator jobs of #1517 and #1520 (more than 300 MB); the jobs of #1510 except node and python; the signature part of #1079-c3 (needs `ssh-keygen`); `sops` and `minisign` of #1164-c1.

Comments without a case: #906-c1 and #1256-c1 have no repro block, #1445-c1 only reports a state (its regression is #1514). #1313-c1 has no repro block either; it has a case because the older case #1313 says `fixed` although the issue is open.

## 3. Cases that need care

- #1499 (Pulumi does not follow HOME): runs in a mount namespace; the home folder of the user is an overlay there, `~/.pulumi` is empty, and the script stops unless the login is the folder of the case. Needs root. After the runs the machine had no `~/.pulumi`.
- #1515 (adb): runs in a network namespace with an adb server of its own, `/dev/bus/usb` hidden and a small program as the phone. `ANDROID_ADB_SERVER_PORT` takes the fault away, so the case does not use it (it is the variant for `fixed`).
- #1521 mounts a tmpfs of 256 MB over `/tmp` in a mount namespace. #1505 needs the fixed port 38124 of its fixture. #1524 needs a short `--tmp`.
- #1512 uses `buildpack-deps:bookworm-scm` in place of `node:20-bookworm` (smaller, same result).

## 4. Doubts

- **#1099 has a silent form that its text does not describe.** On 5b2d0a9, which the text calls free of the restore error, in one test 3 of 12 legs passed with incomplete files (`files=1500 1485`, `1492` and `1494`, right: `1500 1500`) and no error at all: a false green. The title "(main only for the restore error)" stays right. It is one test; I did not look for the cause.
- #1127-c1: lci does set `PKG_CONFIG_PATH`, but to a folder that does not exist; the text says the same. No contradiction.
- #1514 (its case is older): `still` on 0816af9d, `fixed` on 5b2d0a9, batch 13 and e0abca6, as "(main only)" says.
- No run contradicted the text of an issue from #1494 to #1525.
- Cases that also accept a warning (#1501, #1502, #1519, #1523 and others) wait for words that I guessed.
- #1510 says `fixed` only with the text of GitHub ("The add-path command is disabled"). A fix with other words reads `still`.
- #1522 is `unclear` on a machine whose `python3.12` has tkinter.
- Hosts that the proxy of this machine refused during the runs: www.google.com, redirector.gvt1.com, www.python.org, releases.astral.sh, astral.sh, bun.sh, api.expo.dev, telemetry.vercel.com, googlechromelabs.github.io. I did not look which case asked for them; the runs of other rounds share the proxy.

## 5. Corrected older cases

| case | what was wrong | now | 0816af9d | batch 13 | 5b2d0a9 |
|---|---|---|---|---|---|
| #918 | needs two legs at once | `--isolate --parallel 2` | fixed, fixed | still | still |
| #919 | one bad file stops all files (#1044) | each file runs alone | fixed, fixed | still | unclear |
| #976 | the clone had no `refs/remotes/origin/*` (that is #976-c4) | it has them now | fixed, fixed | still | still |
| #976-c1 | ADR 0217 gives a warning for a local tag | the warning is enough | fixed, fixed | still | still |
| #976-c2 | the same | the same | fixed, fixed | still | still |
| #1080 | a second daemon read as `fixed` | the leg waits, one daemon log is a guard | still, still | still | fixed |
| #1099 | only 2 of 4 legs | all legs in three runs are counted | still, still | still | still |
| #1111 | expected a red run, but the step has `continue-on-error` | looks at the step now, with a pipe and with a link to `/dev/zero` | still, still (in part) | still | still |
| #1191 | limit 180 s | 500 s | still, still | still | still |
| #1212 | limit 180 s, and a guard that fails under load | 600 s, the guard is step 1 | still (one run of the final case) | still | still |

- #1099 said `fixed` in the full run of 0816af9d. **That was wrong**: the case looked only at legs 3 and 4, and the race hits other legs in each run.
- #1080 said `fixed` on a busy machine. The second leg started after 8 seconds, and with a slow first build it got a daemon of its own. It waits for the first build now, and the guard asks for exactly one daemon log.
- #1191 was `unclear` because its second run reached the limit of 180 s, not because of a guard. The case takes about 50 s here.
- #1212 was `unclear` for two reasons. The run takes 130 to 180 s, near the limit of 180 s; and the guard asked for the last step, which is skipped when the slow step reaches its own limit of a minute. With the higher limit alone the case was `unclear` again in one of two runs. The guard is step 1 now, and one run after that change says `still`.
- `fixed` side of the corrected cases that are still open: #1080 with 5b2d0a9; #1099 with `--parallel 1`; #1111 with a pipe in place of the link to `/dev/zero`; #1212 with 200 keys. For #1191 I did not show it.
- #919 is `unclear` on 5b2d0a9, because that build does not know the function `case` and refuses all files.
- #1111 takes 140 s now, because the link to `/dev/zero` still hangs; the pipe is right on 0816af9d.
- `repro.py`: only the range in the docstring; the verdict logic is as it was. `repro.md`: range, count, time, needs, ports, downloads.
- The other older cases were not run again.

## 6. All cases

| case | class | 0816af9d (run 1, run 2) | 5b2d0a9 | batch 13 | e0abca6 | how `fixed` was shown |
|---|---|---|---|---|---|---|
| #553-c2 | false green | still, still | unclear | still | still | variant: the called file is Windows-1252 |
| #867-c1 | false green | still, still | unclear | still | still | variant: no `always()` step, no `continue-on-error` |
| #873-c1 | false green | still, still | still | still | still | variant: an action file with another mistake |
| #920-c1 | false green | still, still | still | still | still | variant: the literal is in `format()` |
| #921-c1 | false green | still, still | still | still | still | variant: an action file with another mistake |
| #950-c1 | false green | still, still | still | still | still | variant: the downloads ask for a missing name; the folder holds a file |
| #951-c1 | false green | still, still | still | still | still | variant: the download asks for a missing name |
| #976-c4 | false green | still, still | unclear | unclear | unclear | variant: the branch of GitHub is fetched first |
| #1079-c3 | false green | still, still | still | - | - | variant: another alias, gpgsign off |
| #1085-c1 | damage | still, still | still | - | - | variant: --isolate |
| #1098-c7 | false green | still, still | still | - | - | variant: another property name |
| #1127-c1 | false green | still, still | still | - | - | variant: the .pc file has version 3.11 |
| #1164-c1 | damage | still, still | still | - | - | variant: another HOME for lci |
| #1190-c1 | false green | still, still | still | - | - | variant: a CONAN_HOME for each leg |
| #1191-c2 | damage | still, still | still | - | - | variant: CONAN_HOME in RUNNER_TEMP |
| #1192-c2 | false green | still, still | still | - | - | variant: another HOME for the second run |
| #1192-c3 | false green | still, still | still | - | - | variant: the folder of pre-commit is removed |
| #1273-c3 | false green | still, still | still | - | - | variant: LEIN_HOME set |
| #1313-c1 | wrong text | still, still | unclear | still | still | variant: the text '-0' in place of the number |
| #1358-c2 | false green | still, still | still | - | - | variant: the variables are not set |
| #1470-c2 | damage | still, still | still | - | - | variant: the second run does not restore |
| #1494 | false red | still, still | fixed | still | still | build 5b2d0a9 |
| #1495 | false red | still, still | fixed | still | still | build 5b2d0a9 |
| #1496 | false green | still, still | fixed | fixed | fixed | build 5b2d0a9, e0abca6, batch 13 |
| #1497 | false green | still, still | still | - | - | variant: CONAN_HOME and CCACHE_DIR are new folders in the second run |
| #1498 | damage | still, still | still | - | - | variant: another HOME for lci |
| #1499 | damage | still, still | still | - | - | variant: PULUMI_HOME is a new folder |
| #1500 | enhancement | still, still | still | - | - | variant: umask 022 |
| #1501 | enhancement | still, still | still | - | - | variant: --isolate |
| #1502 | enhancement | still, still | still | - | - | variant: the tools are not on PATH |
| #1502-c1 | enhancement | still, still | still | - | - | variant: a font name that nobody has |
| #1503 | false green | still, still | still | still | still | variant: the job ends with `exit 1` |
| #1504 | false green | still, still | fixed | still | still | build 5b2d0a9 |
| #1505 | false red | still, still | unclear | still | still | variant: the client does not name RUNNER_TOOL_CACHE |
| #1506 | false red | still, still | fixed | still | still | build 5b2d0a9 |
| #1507 | false green | still, still | fixed | still | fixed | build 5b2d0a9, e0abca6 |
| #1508 | false green | still, still | still | still | still | variant: the restore asks for another key |
| #1509 | wrong text | still, still | still | still | still | variant: the steps leave the file alone, the second one ends with `exit 1` |
| #1510 | false green | still, still | still | - | - | variant: a step that prints the text of GitHub and fails |
| #1511 | damage | still, still | unclear | still | still | variant: the step writes through the link |
| #1512 | false red | still, still | still | - | - | variant: headroom of 100 MiB |
| #1513 | false green | still, still | unclear | still | still | variant: `on: delete` |
| #1515 | damage | still, still | still | - | - | variant: ANDROID_ADB_SERVER_PORT in the workflow |
| #1516 | damage | not-run, not-run | not-run | - | - | not run |
| #1517 | damage | still, still | still | - | - | variant: another HOME for lci, and the job writes its keystore to another folder |
| #1518 | false red | still, still | still | - | - | variant: limits of 16000 files and 16 MB stack |
| #1519 | damage | still, still | still | - | - | variant: --isolate |
| #1520 | false green | still, still | still | - | - | variant: XDG_CONFIG_HOME set |
| #1521 | false red | still, still | still | - | - | variant: a tmpfs of 900 MB |
| #1522 | false red | still, still | still | - | - | variant: the Python of the system does not start (mount namespace), lci downloads one |
| #1523 | damage | still, still | still | - | - | variant: one leg at a time, and the run is not stopped |
| #1524 | false green | still, still | still | - | - | variant: no GPG_TTY |
| #1525 | false green | still, still | still | - | - | variant: no DIRENV_ variables |
