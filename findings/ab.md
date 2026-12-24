# AB: the executable suite for #1388 to #1493 and for comments

143 new cases in `findings/repro/` (565 before, 708 now): 104 issues (#1388 to #1493 without the pull requests #1444 and #1484) and 39 comments of the rounds lm to lx. How to use them: `findings/repro.md`. Linux only (Ubuntu 24.04, x64, docker). Builds: main 0816af9d (batches 13 and 14 merged) and 5b2d0a9.

## 1. Numbers

| set | cases | still | fixed | unclear | not-run |
|---|---|---|---|---|---|
| 0816af9d, issues | 104 | 100 | 0 | 0 | 4 |
| 0816af9d, comments | 39 | 35 | 0 | 0 | 4 |
| 5b2d0a9, all | 143 | 108 | 11 | 16 | 8 |

0816af9d by class:

| class | cases | still | fixed | unclear | not-run |
|---|---|---|---|---|---|
| damage | 26 | 23 | 0 | 0 | 3 |
| false green | 50 | 47 | 0 | 0 | 3 |
| false red | 42 | 41 | 0 | 0 | 1 |
| wrong text | 15 | 15 | 0 | 0 | 0 |
| enhancement | 10 | 9 | 0 | 0 | 1 |

- **All 135 cases that ran say `still` on 0816af9d. That is the state after my corrections, not a first result**: #1410, #1412, #1416, #1417, #1438, #1460, #1463 and #1478 said `fixed` or `unclear` at first, because the case looked at the wrong place or missed something on the machine, and #1448 had a check that could not see the difference. I changed these cases. One text no longer describes main completely (#1445, section 3).
- Same verdicts in three full runs of all new cases, one after the other: `--jobs 1`, `--jobs 2`, `--jobs 1` (during the first one I gave #1392 one more guard and #1479 one more way to say `fixed`; so the last two runs are the ones with the final files). A second lci of other rounds worked on the machine during all of them.
- 13 cases ran as uid 1000 (the rows of #1394, #1395, #1397 to #1401, #1489 to #1493 and #1451-c1), the others as root. #1460, #1463 and #1074-c3 ran with a short temp path, because gpg-agent refuses long socket paths.
- `fixed` side: 131 of the 135 cases reached `fixed` at least once, with 5b2d0a9 or with a variant on 0816af9d in which the reason is taken away (last column of the table). A variant proves that the case can say `fixed`; it does not prove that a repair in lci will look like that. The variants are not in the repository.
- Stub binaries that do nothing (`exit 0`, `exit 1`, no output): only `unclear` and `not-run`, except #1392, which said `fixed` with `exit 1`; it has one more guard now and says `unclear` with both. #1122-c4, #1480, #1481 and #1482 were left out of the stub runs because they install large packages, and the 11 cases that need a normal user were `not-run` there.

## 2. Not run

| case | reason |
|---|---|
| #1122-c3 | Pants downloads about 700 MB; 1122-c4 shows the same cause with DVC |
| #1173-c1 | changes the machine with sudo (packages, users, time zone): only in a container or VM that you can throw away |
| #1207-c1 | the step ends every process with a given name (pkill -f), also those of others: only in a container or VM that you can throw away |
| #1431 | needs 1.2 GB of .NET SDKs; the state is in <tool cache>/dotnet/<arch>: run the repro of the issue by hand |
| #1436-c1 | PIT and JMH keep their files in /tmp of the machine with a fixed name; 1436 shows the same cause without writing there |
| #1437 | needs two .NET SDKs (more than 1 GB); run the repro of the issue by hand |
| #1451 | runs sudo in a step; 1451-c1 shows the same cause without sudo |
| #1452 | changes the machine (packages, a user, the time zone): only in a container or VM that you can throw away |

## 3. Doubts about texts

- **#1445 is different on 0816af9d, and part of it is worse.** The text says that in a shallow clone the checkout passes and later steps fail, and that the slot stays broken after `git fetch --unshallow`. On 0816af9d the slot is good again after `--unshallow`, but the checkout itself fails now: `checkout: git checkout -q --force -B main refs/remotes/origin/main: exit status 128: fatal: 'refs/remotes/origin/main' is not a commit and a branch 'main' cannot be created from it`. A minimal case shows it: a repository with three commits, `git clone --depth 1`, a job with `actions/checkout@v4` and `fetch-depth: 0` and one `run: echo ok`. With `--isolate` it is green on 5b2d0a9, e0abca6 and batch 13 (8d724e65) and red on 0816af9d, also with `--hosted`, with `LCI_SLOTS=0`, with a second run and with a new local commit. The default mode and `fetch-depth: 1` are green. So batch 14 or its merge brought a **false red for each shallow clone**, and also jobs that never look at the history fail now. This deserves a comment on #1445. I did not look for the line in the source.
- #1449: on 5b2d0a9 only the temp folder in `~/work` is lost, the clone of the user stays (`still`, in part). The issue is right for main.
- #1448: on 5b2d0a9 `missing_secrets` is empty in the first run too, so that build can neither show the fault nor its absence (`unclear`).
- #1080-c1 (Bazel): green on 5b2d0a9, as the table of the comment says; the case is marked main only.
- #1101-c1 depends on the advisories of the day for pip 24.
- For all other cases the first build showed what the text claims. The 5b2d0a9 column agrees with the "Versions" lines that I compared (#1399, #1408, #1413, #1414, #1420, #1421, #1433, #1485).

`unclear` on 5b2d0a9 means that the old version has a third behaviour: #862-c2, #948-c1, #1399, #1405, #1408, #1411, #1413, #1414, #1420, #1421, #1433, #1442, #1448, #1467, #1485, #1488. #948-c1 hangs there at the named pipe (that is #948 itself) until the time limit.

## 4. Cases without a proof of the `fixed` side

- #1453 and #1477 (enhancements): the case waits for a message that no build prints; its words are a guess.
- #1492 (enhancement): the case waits for a `code` or a `fix` in the failure. A variant with a missing tool did not give one either.
- #1467: the replies of the local results service cannot be changed from outside, and 5b2d0a9 has no such service.

## 5. Changes to the suite

- `repro.py`: the range in the docstring; `AWS_*` is taken out of the environment; `LANG=C.UTF-8` and umask 022 for each case. The verdict logic is as it was. No existing case file was changed. **The 565 older cases were not run again with the new `repro.py`.**
- `repro.md`: range, count, needs, ports, slow cases.
- Comments of the rounds la to ll with a repro of their own and without a case: #961-c2, #977-c1, #1022-c1, #1031-c1, #1042-c1, #1043-c1, #1050-c1, #1063-c1, #1086-c1, #1097-c2, #1098-c5, #1098-c6, #1107-c1, #1110-c2, #1131-c1, #1160-c1, #1161-c1, #1169-c1, #1189-c1, #1189-c2, #1193-c1, #1211-c1, #1230-c3, #1230-c4, #1252-c2, #1266-c1, #1287-c1, #1288-c1, #1299-c1, #1338-c1, #1355-c1.

## 6. All cases

"in part": some checks of the case are right already. Last column: what made the case say `fixed`; a build, or the change of the input on 0816af9d.

| case | class | 0816af9d | 5b2d0a9 | `fixed` shown by |
|---|---|---|---|---|
| #220-c2 | false green | still | still | --isolate |
| #862-c2 | false green | still, main only | unclear | step without `name:` |
| #886-c1 | wrong text | still | still | no matrix |
| #927-c1 | false green | still | still | patterns that .NET accepts |
| #947-c1 | false red | still | still | the linked folder is not removed |
| #948-c1 | false red | still | unclear | a second, plain file in the folder |
| #976-c3 | false red | still | still | local branch deleted |
| #1002-c1 | false red | still | still | --hosted |
| #1016-c1 | false red | still | still | one run after the other |
| #1047-c1 | false green | still, main only | fixed | 5b2d0a9 |
| #1073-c2 | damage | still | still | hook of the new version |
| #1074-c3 | damage | still | still | --isolate |
| #1074-c4 | damage | still | still | --isolate |
| #1080-c1 | false red | still, main only | fixed | 5b2d0a9; without --parallel |
| #1083-c1 | false green | still | still | `isolate: true` in .lci.yml |
| #1101-c1 | false red | still | still | a step installs pip 26.3.1 |
| #1116-c1 | false green | still | still | no edit during the run |
| #1121-c1 | false green | still | still | first run with the new version |
| #1122-c3 | false green | not-run | not-run | - |
| #1122-c4 | false green | still | still | no global cache folder |
| #1147-c3 | wrong text | still | still | --isolate |
| #1147-c4 | false green | still | still | --isolate |
| #1148-c1 | false green | still | still | --no-cache |
| #1173-c1 | damage | not-run | not-run | - |
| #1174-c1 | false green | still | still | --isolate |
| #1207-c1 | damage | not-run | not-run | - |
| #1230-c5 | false green | still | still | --isolate |
| #1230-c6 | false green | still | still | --isolate |
| #1252-c3 | wrong text | still | still | the step prints a line |
| #1267-c1 | false green | still | still | --no-cache |
| #1273-c1 | false green | still | still | files removed |
| #1273-c2 | false green | still | still | folder removed |
| #1314-c1 | false green | still, main only | fixed | 5b2d0a9 |
| #1338-c2 | false green | still | still | file removed |
| #1388 | false green | still | still | no truncated file |
| #1389 | false green | still | still | commit reset only after the step has ended |
| #1390 | false red | still | still | no truncated file |
| #1391 | wrong text | still | still | no truncated file |
| #1392 | damage | still | still | without --chain |
| #1393 | damage | still, main only | still | the step does not fill the disk |
| #1394 | false red | still | still | container runs with the uid of the user |
| #1395 | wrong text | still | still | file is readable |
| #1396 | damage | still | still | default mode |
| #1397 | false red | still, main only | fixed | 5b2d0a9 |
| #1398 | false red | still | still | file is readable |
| #1399 | false red | still | unclear | umask 022 |
| #1400 | false green | still, main only | fixed | 5b2d0a9 |
| #1401 | false green | still | still | no read-only folder before the restore |
| #1402 | false red | still | still | mount without noexec |
| #1403 | false green | still | still | --no-cache |
| #1404 | false green | still | still | --no-cache |
| #1405 | false red | still, main only | unclear | no login page |
| #1406 | wrong text | still | still | lci plan |
| #1407 | false red | still, main only | fixed | 5b2d0a9 |
| #1408 | false red | still | unclear | NO_PROXY set |
| #1409 | wrong text | still | still | network answers |
| #1410 | wrong text | still | still | network answers |
| #1411 | false red | still, main only | unclear | with a network |
| #1412 | wrong text | still | still | GitHub API answers 503 |
| #1413 | false green | still | unclear | 10 files |
| #1414 | false green | still | unclear | file has an old time |
| #1415 | false green | still, main only | fixed | 5b2d0a9 |
| #1416 | false green | still | still | --no-cache |
| #1417 | enhancement | still | still | no older Node in the tool cache |
| #1418 | false red | still | still | files keep their time |
| #1419 | wrong text | still | still | log read with cat |
| #1420 | damage | still | unclear | one concurrency group |
| #1421 | wrong text | still | unclear | no matrix |
| #1422 | false red | still, main only | fixed | 5b2d0a9 |
| #1423 | false red | still | still | no stale folder |
| #1424 | damage | still | still | no platform.py |
| #1425 | false green | still | still | no logging.py |
| #1426 | false red | still | still | no pyproject.toml |
| #1427 | false green | still | still | no .lci.yml |
| #1428 | wrong text | still | still | file name without the dash |
| #1429 | false red | still | still | a step removes the Node of the mirror |
| #1430 | false green | still | still | --no-cache |
| #1431 | false green | not-run, main only | not-run | - |
| #1432 | false green | still, main only | still | no job installs the target or the component |
| #1433 | false red | still | unclear | a step removes the release candidate |
| #1434 | false green | still | still | no session bus address |
| #1435 | false green | still | still | a step ends the started program |
| #1436 | false red | still | still | java.io.tmpdir set |
| #1436-c1 | false green | not-run | not-run | - |
| #1437 | false red | not-run | not-run | - |
| #1438 | false red | still | still | the same TMPDIR |
| #1439 | enhancement | still | still | --isolate |
| #1439-c1 | damage | still | still | --isolate |
| #1440 | false red | still | still | --isolate |
| #1440-c1 | false red | still | still | logs of lci removed |
| #1441 | enhancement | still | still | --isolate |
| #1442 | false red | still, main only | unclear | no .venv |
| #1443 | damage | still | still | --isolate |
| #1445 | false red | still (in part) | still (in part) | full clone |
| #1446 | false green | still | still | --no-cache |
| #1447 | false green | still | still | --no-cache |
| #1448 | wrong text | still, main only | unclear | --no-cache |
| #1449 | damage | still | still (in part) | default mode |
| #1450 | false red | still, main only | fixed | 5b2d0a9 |
| #1451 | damage | not-run | not-run | - |
| #1451-c1 | damage | still | still | file is writable |
| #1452 | enhancement | not-run | not-run | - |
| #1453 | enhancement | still | still | **none** |
| #1454 | damage | still | still | --isolate |
| #1455 | false green | still | still | actions cache `run` |
| #1456 | enhancement | still | still | no edit during the run |
| #1457 | damage | still | still | renamed after the run |
| #1458 | damage | still | still | --isolate |
| #1459 | false red | still | still | --isolate |
| #1460 | damage | still | still | another HOME |
| #1461 | false green | still | still | if: true |
| #1462 | false green | still | still | --no-cache |
| #1463 | enhancement | still | still | a step imports the key |
| #1464 | false red | still | still | literal addresses |
| #1465 | false green | still | still | a token of the usual length |
| #1466 | false red | still | still | the workflow sorts the keys back |
| #1467 | wrong text | still, main only | unclear | **none** |
| #1468 | false green | still | still | NX_SKIP_NX_CACHE |
| #1469 | false green | still | still | global Turborepo config moved away |
| #1470 | damage | still | still | actions cache not persistent |
| #1470-c1 | damage | still | still | 3 KB in place of 30 MB |
| #1471 | damage | still | still | no credentials |
| #1472 | false green | still | still | no ci folder |
| #1473 | damage | still | still | `docker ps -aq` lists two containers only |
| #1474 | damage | still | still | without the job network |
| #1475 | false red | still | still | service with another name |
| #1476 | false red | still | still | the registry has the image from the start |
| #1477 | enhancement | still | still | **none** |
| #1478 | false red | still, main only | fixed | 5b2d0a9 |
| #1479 | false green | still | still | the first job fails by itself, the server gets a request from curl |
| #1480 | damage | still | still | AIRFLOW_HOME set |
| #1481 | damage | still | still | DBT_PROFILES_DIR set |
| #1482 | false green | still | still | IPYTHONDIR and JUPYTER_CONFIG_DIR set |
| #1483 | false red | still | still | MPLCONFIGDIR set |
| #1485 | false red | still | unclear | second run without the persistent cache |
| #1486 | false green | still | still | new tool cache |
| #1487 | false red | still | fixed | one version of lci |
| #1488 | false green | still, main only | unclear | step without `name:` |
| #1489 | false red | still | still | Node folder that belongs to the user |
| #1490 | false red | still | still | container uid is the uid of the user |
| #1491 | enhancement | still | still | container uid is not 1000 |
| #1492 | enhancement | still | still | **none** |
| #1493 | wrong text | still | still | file is readable |

## Filing (orchestrator)
- #1514-#1514 (ab1 #1514). Comment #1445. The suite: 143 new cases, reviewed.

## 7. Full run with the new `repro.py` on 0816af9d (added by the orchestrator)

708 cases, `--jobs 2`, on a busy machine: 590 `still`, 64 `fixed`, 50 `not-run`, 4 `unclear`. All older cases keep the verdict of the run before, except:

- #894, #895, #898: `still` now (they were tied to one Rust version).
- #1080 and #1099 say `fixed`, which is wrong: #1080 needs the first job to end within 8 seconds, #1099 looks at two of four legs and another one failed. Child AI corrects the cases.
- #1191 was `unclear` once and `still` on the repeat; #1212 reaches its time limit on a busy machine.
- #1121, #1121-c1 and #1485 to #1487 are about an upgrade and need `--old-lci`.
