# LD: lci run by a normal user (not root)

lci main e0abca6 against GitHub `ubuntu-latest`, also 5b2d0a9. Linux only. 2026-12-24. The user has uid and gid 61999, no groups, no `sudo` and a clean environment. Issue texts: `issues-ld.json`; comments: `ld_c1031.md`, `ld_c1299.md`, `ld_c1355.md`; runner: `ld_run.py`.

## Findings

| key | title | fixture |
|---|---|---|
| ld1 | (Linux) `--hosted`: a file of root in the workspace or in RUNNER_TEMP (`docker run -v "$PWD:/src"`, `sudo`) stops the next job and every later run with "prepare workspace: permission denied"; from RUNNER_TEMP also in all other repositories (false red) | `ld-min-hostedroot` |
| ld2 | (Linux) After one `sudo lci run` in a repository, `status`, `logs`, `trace` and `run --failed` of the normal user exit 10 with "open an issue" (`result.json` belongs to root, mode 0600); `lci doctor` says ok, and the hint of `lci run` does not repair it | `ld-min-sudorun` |
| ld3 | (Linux) `sudo lci run --isolate` or `--hosted` with uncommitted changes writes git objects of root into the repository: the user can then not commit the same files ("insufficient permission for adding an object to repository database") | `ld-min-sudorun` |
| ld4 | (main only) (Linux) Default mode: a git-ignored folder that the user cannot read (`./pgdata` of a database container, mode 0700) fails each `hashFiles('**/...')`: "hashFiles: open pgdata: permission denied" (false red) | `ld-min-hashdir` |
| ld5 | (Linux) `--isolate`, `--hosted`: one untracked file that the user cannot read (a 0600 file of root from a container) fails the checkout of each job: "git add -A: exit status 128"; an unreadable folder is skipped (false red) | `ld-min-sudorun` |
| ld6 | (Linux) umask 027 or 077 of the user: each step of a job container that does not run as root fails with "can't open /__w/_temp/<id>.sh: Permission denied", because the step scripts get mode 0640 or 0600 (false red) | `ld-min-ctruser` |
| ld7 | (main only) (Linux) --isolate: a second `actions/checkout` in a job deletes read-only folders (a Go module cache in the workspace); on GitHub it fails with "File was unable to be removed Error: EACCES" (false green) | `ld-min-recheckout` |
| ld8 | (low, Linux) actions/cache restore over read-only folders (a Go module cache that is there already) works in lci with `cache-hit: true`; on GitHub tar fails, the step only warns and `cache-hit` is empty (false green) | `ld-min-restorero` |
| ld9 | (low, Linux) `--isolate` on a machine with a noexec `/tmp` (hardening rule): each `./script` of the repository fails with exit 126 "Permission denied"; no message names the mount, `lci doctor` says ok (false red) | `ld-min-sudorun` |

All repro blocks were run as written from `issues-ld.json`, each in a new clone, on e0abca6 and 5b2d0a9. Exceptions: a line with `sudo` (ld2, ld3) was run by a process of root with git's `safe.directory` set, because the user has no `sudo`.

## GitHub runs

| fixture | run |
|---|---|
| ld-files | https://github.com/sankalphs/lci-difftest/actions/runs/51525304023 |
| ld-slots | https://github.com/sankalphs/lci-difftest/actions/runs/51525278350 |
| ld-tools | https://github.com/sankalphs/lci-difftest/actions/runs/51525086352 |
| ld-docker | https://github.com/sankalphs/lci-difftest/actions/runs/51526183708 |
| ld-env | https://github.com/sankalphs/lci-difftest/actions/runs/51530225781 |
| ld-min-sudorun | https://github.com/sankalphs/lci-difftest/actions/runs/51524831159 |
| ld-min-recheckout | https://github.com/sankalphs/lci-difftest/actions/runs/51525284387 |
| ld-min-restorero | https://github.com/sankalphs/lci-difftest/actions/runs/51525606434 |
| ld-min-gitro | https://github.com/sankalphs/lci-difftest/actions/runs/51525297565 |
| ld-min-hostedroot | https://github.com/sankalphs/lci-difftest/actions/runs/51526390106 |
| ld-min-hostedtemp | https://github.com/sankalphs/lci-difftest/actions/runs/51526570811 |
| ld-min-ctruser | https://github.com/sankalphs/lci-difftest/actions/runs/51526808337 |
| ld-min-hashdir | https://github.com/sankalphs/lci-difftest/actions/runs/51526814800 |

## Fixture x user

Number of differences from GitHub, run 1/run 2 in the same clone; `=` is no difference, `-` is not run. Most numbers are known differences of the fixture (it was made for an issue).

| fixture | user default | user isolate | user hosted | root default | root isolate | root hosted |
|---|---|---|---|---|---|---|
| ld-env | 10 | 9 | 9 | 14 | 13 | 13 |
| ld-files | 79/28 | 17/17 | 4/4 | 38/38 | 36/36 | 36/36 |
| ld-min-gitro | 3/2 | =/= | =/= | 1/1 | 1/1 | 1/1 |
| ld-min-recheckout | 2/1 | 2/2 | =/= | 2/2 | 2/2 | 2/2 |
| ld-min-restorero | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| ld-slots | 65/17 | 1/5 | - | 33/36 | 2/2 | - |
| ma-min-nodeopts | 5/5 | 5/5 | 5/5 | - | - | - |
| ma-min-nohup | =/= | =/= | =/= | - | - | - |
| ma-min-socklen | 2/2 | 2/2 | 2/2 | - | - | - |
| ma-min-tmpliteral | 3/3 | 3/3 | 3/3 | - | - | - |
| mc-min-dirtytree | =/= | =/= | =/= | - | - | - |
| mc-min-gendiff | =/= | =/= | =/= | - | - | - |
| mc-min-localmain | 1/1 | 1/1 | 1/1 | - | - | - |
| mc-min-pushedrange | =/= | =/= | =/= | - | - | - |
| me-min-genfile | =/= | =/= | =/= | - | - | - |
| me-min-gotestjobs | 2/2 | 2/2 | 2/2 | - | - | - |
| me-min-nmjobs | =/= | =/= | =/= | - | - | - |
| mi-min-headfiles | =/= | =/= | =/= | - | - | - |
| mi-min-homeparent | =/= | =/= | =/= | - | - | - |
| mk-hidden | =/= | =/= | =/= | - | - | - |
| mk-machine | 3/3 | 3/3 | 3/3 | - | - | - |
| mk-merge | 7/7 | 7/7 | 7/7 | - | - | - |
| mk-min-mergefiles | 4/4 | 4/4 | 4/4 | - | - | - |
| mk-min-order | 2/2 | 2/2 | 2/2 | - | - | - |
| mk-min-root | =/= | =/= | =/= | 5/5 | 5/5 | 5/5 |
| mk-min-samename | 6/6 | 6/6 | 6/6 | - | - | - |
| mk-names | 3/5 | 5/5 | 5/5 | - | - | - |
| mk-order | 9 | - | - | - | - | - |
| mk-overwrite | 1/1 | 1/1 | 1/1 | - | - | - |
| mk-probe | 9/9 | 9/9 | 9/9 | - | - | - |
| mk-retry | 1 | - | - | - | - | - |
| mo-min-cache3 | 23/23 | 23/23 | 23/23 | - | - | - |
| mo-min-cred | 3/3 | 3/3 | 3/3 | - | - | - |
| mo-min-dlrepo | 6/6 | 6/6 | 6/6 | - | - | - |
| mo-min-merge | 4/4 | 4/4 | 4/4 | 4 | 4 | - |
| mo-min-sparse | 7/7 | 2/2 | 2/2 | - | - | - |
| mo-min-up | 4/4 | - | - | 4 | 4 | - |
| ms-min-filemode | 1/1 | 1/1 | 1/1 | 1 | 1 | - |
| ms-min-ignoredfile | =/= | =/= | =/= | - | - | - |
| ms-min-nopersist | 1/1 | 1/1 | 1/1 | - | - | - |
| ms-min-term | =/= | =/= | =/= | - | - | - |
| ms-min-warnfalse | =/= | =/= | =/= | - | - | - |
| mu-call | 7/8 | 6/6 | 6/6 | 7/8 | 6/6 | 6/6 |
| mu-min-crlfkept | 3/4 | 2/3 | =/= | 3 | 2 | - |
| mu-min-deepen | 3/3 | 2/4 | =/= | 3 | 2 | - |
| mu-min-epoch | 2/2 | 2/2 | =/= | 2 | 2 | - |
| mu-min-goneworkspace | 5/6 | 3/3 | 3/3 | 5/6 | 3/3 | 3/3 |
| mu-min-lockeddir | 1/1 | 1/3 | =/= | 3/3 | 3/3 | 3/3 |
| mu-min-outpath | 1/2 | 1/1 | =/= | 1/2 | 1/1 | =/= |
| mu-min-outroot | =/1 | 1/1 | =/= | =/1 | 1/1 | =/= |
| mu-paths | 6/10 | 8/8 | 5/5 | 6/10 | 8/8 | 5/5 |
| nh-min-cachepath | 2/2 | 4/4 | =/= | 2 | 4 | - |
| nh-min-makeci | =/= | =/= | =/= | - | - | - |
| nh-min-tarsum | 1/1 | 1/1 | 1/1 | 1 | 1 | - |
| nw-min-appstate-a | =/= | =/= | =/= | - | - | - |
| ny-min-gitfiles-a | =/= | =/= | =/= | - | - | - |
| ny-min-gitstate-a | 1/1 | 1/1 | 1/1 | - | - | - |
| ny-min-snapshot-a | 1/1 | 1/1 | 1/1 | - | - | - |

- `ld-files` and `ld-min-gitro`, user default: `chmod -R a-w .git` makes `.git/lci` read-only, so lci loses the result of the run (exit 10 with a hint, ADR 0058 and 0182). `ld-files` here is v1 with that case; v2 has it in `ld-min-gitro`.
- `ld-slots`, user default: `chmod 000 .` in the shared work tree has the same effect.
- `ny-min-gitstate-a`, `ny-min-snapshot-a`: cargo and mvn are missing for the user (gap of this machine).
- `ms-min-filemode` ran with `LCI_DOCKER=0`. `mk-retry` was stopped after one run (about four minutes for each run), `mk-order` had one run.

Second set: 181 `*-min-*` fixtures whose stored root result differs from GitHub, one run by the user in the default mode. 168 have the same differences as root, 4 match GitHub now, 9 differ from root for reasons of the setup: no uvx or dotnet (`me-min-uvlocal`, `ns-min-nugetlocal`), a race in the fixture (`nd-min-cachehome`), no dummy token given (`pe-min-subcred`), `LCI_DOCKER=0` (`pu-min-actpath`, `-args`, `-image`, `-matcher`, `-rebuild`). So the open issues of these fixtures hold for a normal user too. This set used the root result in `out/` of earlier children, not a new root run.

## Issues that depend on root

| issue | normal user | root |
|---|---|---|
| #1299 | same as GitHub in all modes | differs in all modes |
| #949 | cache save fails the step | hidden: root reads the file |
| #1355 | `--hosted` is right, `--isolate` fails from run 2 on | the test step itself fails in all modes |
| #1031, job `docker` | run 2 fails | hidden |
| ld1, ld4, ld5, ld7 with `--hosted` | as in the issue | hidden: green |

In `ld-files` root differs from GitHub, and the user is right, for: `hashFiles` of an unreadable file or folder, upload of unreadable files, download over a read-only file or folder, env files with mode 000 or 200, a working directory without x, an unreadable `action.yml` or `main.js`, port 81, writable `/etc`. With `--hosted` the user has 4 differences in this fixture, root has 36.

## Seen, not filed

- `actions/download-artifact` stops at the first file that it cannot write; on GitHub the other files are still written (`ld-files`, job download). Low.
- After `sudo lci run --hosted` with the HOME of the user, the next `--hosted` run fails on the lock file `lci-hosted-<hash>.lock` in the temp folder. Same family as #1096.
- An umask of 002 or 077 changes the modes of files in the default mode and with `--isolate`; ADR 0083 sets 022 only for `--hosted`.
- `--isolate` with a `container:` job fails from run 2 on: #1028. A gunicorn daemon stays after the run: #1093.
- `ld-env`: limits (`ulimit -n`, `-s`, `-c`), `XDG_RUNTIME_DIR`, `XDG_CONFIG_HOME` and `ping` are those of the machine.

## Matched

- A tool cache that root filled works for the user; a version that is not in it gives a clear notice.
- HOME that cannot be written, does not exist or is unset: green in all modes. TMPDIR that cannot be written: clear error.
- Modes of cache and artifacts, setgid and sticky folders, copy, move and delete in a read-only tree (`ld-env`, job store): as on GitHub.
- A job container killed with SIGKILL leaves files of root and the container; the next two runs pass (default and `--hosted`). These files had mode 666; files that only root can write were not tested. SIGINT leaves none.

## Not verified

- Real `sudo` (the user has no entry in the passwd file), macOS, rename of the hosted folder as a fix for ld1, `lci push`.
- setup-uv downloads (host refused by the network), cargo, mvn, dotnet, bun as the user (folders of root), ping (not installed), user namespaces in a step, cargo vendor, a repository on a read-only mount.

## Filing (orchestrator)
- #1394-#1402 (ld1 #1394, ld2 #1395, ld3 #1396, ld4 #1397, ld5 #1398, ld6 #1399, ld7 #1400, ld8 #1401, ld9 #1402). Comments #1031, #1299, #1355. All repro blocks repeated on e0abca6 and 5b2d0a9 as uid 61999 from fresh clones; sudo was played by a process of root.
