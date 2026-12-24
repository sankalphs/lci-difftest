# repro.py: which open issues still happen in an lci binary

One case for each open issue of sankalphs/lci from #859 to #1525 (without #1285 and the pull requests #1444 and #1484), and some cases for comments that have
a repro of their own (`949-c2` is comment 2 of #949). A case runs the commands of the issue with your binary and compares exit
codes, job results, `DIFF::` lines, warnings and texts with two values: what the issue describes and what GitHub did.

```sh
git clone --single-branch https://github.com/sankalphs/lci-difftest.git && cd lci-difftest
python3 findings/repro.py --lci /path/to/lci                        # all 762 cases, about 80 minutes with --jobs 2
python3 findings/repro.py --lci lci --only 1288,1300-1310           # before and after a fix
python3 findings/repro.py --lci lci --group leg-cache-key           # one root cause (findings/la.md)
python3 findings/repro.py --lci lci --class damage --json out.json
python3 findings/repro.py --list --group docker-owner               # names only
```

| Verdict | Meaning |
|---|---|
| `still` | the wrong behaviour of the issue is there; with `only in part` below the line, some of its checks are right already |
| `fixed` | the behaviour of GitHub, or what the issue asks for (a gap or a warning, when that is enough) |
| `unclear` | neither: a missing network host, another version of a tool, or a third behaviour (an old lci that refuses the file). The lines below say what was seen |
| `not-run` | the case may not run on a developer machine (sudo, 17 minutes, a documentation text), or a tool is missing |

The exit code is 0 when the suite ran, whatever the verdicts are. `fixed` is a hint and no proof: read the issue before you close it.
The other way round, a fix by a warning with other words than the case expects still reads `still`.

## What it needs

Linux, Python 3.9 or later, git, bash, and access to github.com and the package registries. The cases clone their fixture branch
(`fx/<name>`) of this repository; `--url <folder>` takes them from a local clone that has these branches. Some cases need docker,
npm, go, java, cargo and others; without the tool a case is `not-run`. Cases with `needs: user` need a normal user and those with `needs: root` need
root, so no single run covers all. `--old-lci <binary>` gives the few cases about an upgrade an older lci (5b2d0a9).

- `--tmp` should be short: gpg-agent puts its socket below the private HOME, and a path of more than about 100 characters fails
  (#1460, #1463, #1524, #1074-c3 are `unclear` then).
- #1394, #1395, #1397, #1398, #1400, #1401, #1451-c1, #1489 and #1491 to #1493 are about a normal user; #1394 and #1491 need that user in the group `docker` too.
- Some cases make a mount or network namespace of their own (`unshare`), which needs root on many systems. `openssl`, `Xvfb`, `dbus-run-session`,
  `gdbus`, `uv`, `rustup`, `python3.12`, `java`, `gcc`, `clang`, `cmake`, `dpkg-deb`, `dpkg-buildpackage`, `keytool`, `script`, `pinentry-curses` and `xvfb-run`
  are used by single cases.
- #1405, #1410, #1409, #1418, #1080-c1, #1122-c4, #1480 to #1482, #1505, #1523, #1192-c2 and #1098-c7 take 30 to 110 seconds each, #1111 and #1212 take 130 to 180, and #1101-c1 depends on the advisories of the day.
- #1499 (Pulumi) needs root: it does not follow `HOME`, so the case makes a mount namespace in which the real home folder is an overlay and `~/.pulumi` is empty.
  #1515 (adb) runs in a network namespace with a small program as the phone; the adb server, phones and emulators of the user are out of reach. #1521 mounts a small
  tmpfs over `/tmp` in a mount namespace.
- Larger downloads: #1520 (Android command line tools, 160 MB), #1499 (Pulumi, 80 MB), #1512 (image `buildpack-deps:bookworm-scm`, 150 MB).

## What it changes on the machine

Each case has its own folder below one temp folder (`--tmp`), with a private HOME, TMPDIR, RUSTUP_HOME and git config. Tokens, `GIT_*`, `LCI_*`
and the variables of AI agents are taken out of the environment. The tool cache is private too and is emptied above 300 MB.
All of it is deleted after the case (`--keep` keeps it), and processes that a case left behind are ended by their pid.

Outside of the temp folder:

- docker: the images that the workflows use (alpine, buildpack-deps, nginx, postgres, redis, ...) and the ones that lci builds for docker actions (`lci-action-<hash>`)
  stay. Containers, networks and volumes of a case are removed.
- `--rustup-home <folder>` uses that folder: the rust cases may install toolchains there and change its default toolchain. Without it each one
  gets an own folder with a link to the default toolchain of the user, and downloads what else it asks for.
- Ports: some workflows listen on fixed local ports (6379, 8912, 15055, 15056, 18490, 18744, 38124 and 55439 among them). Use `--jobs 1` when a case is `unclear` because of a port.

Nothing is pushed, except to bare repositories in the case folder, and no status is posted.

## Case files

`findings/repro/<issue>.json`:

| Field | Meaning |
|---|---|
| `class`, `group`, `main_only` | from findings/la_rootcauses.json; `main_only`: older versions such as 5b2d0a9 do not have it |
| `github` | the runs on GitHub that show the right values |
| `fixture`, `commit` | the branch `fx/<fixture>` and the commit that is checked out; without it the case starts in an empty folder |
| `pushed` | true: the clone keeps its upstream. Else the branch looks as before its push |
| `run` | shell commands, one after the other, in the clone. `$TOP` is the case folder, `$FIXTURES` the URL of this repository, `lci` your binary |
| `guard` | facts that must hold in any case; if not, the case is `unclear` |
| `check` | facts with the value `still` and the value `fixed` |
| `enough` (in a check) | a gap or warning that closes the issue although the result stays; the word in it is a guess |
| `one_fix_is_enough` | the issue is solved when one check is `fixed` (the right result, or a warning) |
| `needs`, `after`, `limit`, `dir`, `not_run`, `note` | tools, clean-up commands, seconds, folder name of the clone, reason, remark |

A check without `step` reads the last command. Facts: `exit`, `ok`, `error.code`, `error.hint`, `json result.jobs.0.key`, `job <file>/<name>` (its result),
the same with ` step 2`, ` steps`, ` codes`, ` reason`, ` error`, ` cached`, ` names`, ` marker K` (its line `DIFF::K=...`) or ` log <regex>`;
`gap`, `warning`, `notice` (a gap or a warning), `failure`, `annotation`, `answer`, `log`, `text` with a regex give true or false, `annotations <regex>` a number,
`marker K` reads a line `DIFF::K=...` of the command itself. A value is a literal, `{"any": [...]}` or `{"re": "..."}`.
`refused` stands for a job of a file that lci does not accept, `not run` for a job of a good file when another file stopped the run, `absent` for a job that is not in the result, `<no value>` for no answer.

## Batch 13 (8d724e65), full run on 2026-12-24

491 `still`, 46 `fixed`, 2 `unclear`, 26 `not-run`. Of the 35 issues that the pull request names, 31 say `fixed`; #927 in part, #1074 warns only, #1055 not run, #1073-c1 is a hook written by hand. `fixed` for #908-c1, #1063, #1094, #1095 and #1313 means that the case of the file is gone, not the issue (findings/lp.md): the case of #1094 uses SIGHUP, and SIGKILL still leaves the server; the case of #1095 looks at the path `/tmp`, which only moved.

## #1388 to #1493 and comments, added on 2026-12-24

143 cases more: 104 issues and 39 comments, 708 in all. State on main 0816af9d, the `fixed` side of each case and the doubts: findings/ab.md.

## #1494 to #1525 and comments, added on 2026-12-24

53 cases more: 31 issues (#1514 had its case) and 22 comments, 762 in all. #1516 (`ray stop` ends every Ray cluster of the user) never runs by itself. Ten older cases were corrected
(918, 919, 976, 976-c1, 976-c2, 1080, 1099, 1111, 1191, 1212): numbers of older runs above this section are not comparable for them. State on main 0816af9d, the `fixed` side of each case, the corrections and the doubts: findings/ai.md.
