# LX: lci run by a normal user with uid 1000

lci main e0abca6 against GitHub `ubuntu-latest`; findings also on 5b2d0a9 and the branch of the open pull request #1444 (8d724e65). Linux only, 2026-12-24. The user has uid and gid 1000, no groups (docker fixtures: the group of the docker socket), umask 022, no way to gain rights, a clean environment and an own HOME, TMPDIR and tool cache. No timing claims. Runs are below https://github.com/sankalphs/lci-difftest/actions/runs/.

## Findings (`issues-lx.json`)

| key | title (short) | kind | fixture | GitHub run |
|---|---|---|---|---|
| lx1 | setup-node takes the Node of the machine; when it belongs to root, `npm install -g` and `corepack enable` fail | false red | `lx-min-npmglobal` | 51605644095 |
| lx2 | job container with `options: --user 1001` cannot write to the workspace when the user has another uid | false red | `lx-min-ctr1001` | 51604491445 |
| lx3 | (enhancement) a container that runs as uid 1000 can write to the workspace of a user with uid 1000; the runner of GitHub is 1001 | false green | `lx-min-uid1000` | 51604238423 |
| lx4 | (enhancement) `sudo` with a password, `npm install -g`, `/usr/local/bin`, `/opt`: no gap, code or fix | false red | `lx-min-hostrights` | 51604254720 |
| lx5 | (low) unreadable workflow file: exit 10, "open an issue" | wrong error | any | - |

None is main only. Root hides lx1 (it changes the Node of the machine instead), lx3 (red as on GitHub) and lx4; lx2 is red for root too.

Comment candidate: `lx_c1451.md` (a read-only `~/.gitconfig` is not put back; no `sudo` needed; `lx-min-rogitconfig`, 51604246333).

Each repro block was run as written, in a new clone, as uid 1000 on the three builds. The `sudo` of lx4 was a small script with the two messages of the real one, because the test user cannot have a real `sudo` here.

Duplicate check: titles and texts of `issues-*.json`, `dd.py`, `refs.py`. Near: lx1 to #45 and #1140; lx2 and lx3 to #999, #1299 and #1399; lx4 to #1173; lx5 to #747 and #1395.

## Sweep of stored fixtures as uid 1000

"same as root" = the stored result of root has the same differences from GitHub. "differs" = other rows than root.

| set | mode | run | match GitHub | same as root | differs |
|---|---|---|---|---|---|
| host fixtures that ran as root before, random order | `--isolate` | 693 | 289 | 377 | 27 |
| docker fixtures | `--isolate` | 64 | 10 | 45 | 9 |
| host and docker fixtures, two runs in one clone | default | 199 (398 runs) | 129 | 252 | 17 |
| host and docker fixtures | `--hosted` | 301 | 106 | 157 (30 more have no root result) | 8 |

The 61 rows of "differs":

| reason | fixtures |
|---|---|
| lx3 | `pt-min-ctruid` |
| files of root from a job container, hidden by root (known: #991) | `mh-min-ctrnoclean`, `pt-min-ctrrootfiles`, `pw-min-ctrroot` |
| root differs from GitHub and the user is right: a read-only file can be written | `wx-rotemp` |
| two parallel jobs or the same second, other result in each run | `rz-min-cocrlf2` (ADR 0144), `nd-min-cachehome`, `nh-min-tarsum`, `sv-mx` |
| tools that this user does not have (cargo, docker in the host set) | `np-min-cargohome`, `nh-ffi`, `qa-min-dockimg`, `pu-min-image` |
| docker had no free network when root ran, or a container name was in use | `ml-min-ctrwdq`, `pw-min-ctrcachehome`, `pt-min-ctrname` |
| path lengths, run ids, order or number of the gaps, other shell variables of the test | the rest; read row by row only where a job, a step or a marker differs |

Fixtures that the filter for root had left out (they write outside of the workspace, install, or kill), now `--isolate` as uid 1000: 1061 chosen, 848 done, 22 of them stopped by the filter, 826 run. 402 have the conclusions, steps and markers of GitHub, 424 have a difference. Many of them belong to filed issues (371 of the 826), and there is no root result with the same tool for them. So the differences were only screened: compared with the stored result of the harness where one exists, and the first rows of each fixture searched for a permission error (the last few fixtures were not looked at). `b-pnpm` led to lx1; no other row names a permission error, except known ones. A cause that shows only in the log of a step can be missed. The other causes were not traced one by one. Seen: `pwsh`, `ssh-agent`, cargo and Perl are not on this machine, downloads refused by the network, tags that a clone of one branch does not have.

## What a normal user sees (new fixtures)

| topic | fixture | result |
|---|---|---|
| chown, chgrp, setcap, mknod, mount, chroot, unshare, su, nice, hostname, date, sysctl, kill of pid 1, limits, ports 80 and 21024, setuid bit, writes to /etc, /usr/bin, /var/log, /run, /dev/shm, files with mode 000 and 444, a folder with mode 555 and `git clean`, umask, USER, LOGNAME, HOME, SHELL (38 checks) | `lx-priv`, 51606890610 | all as on GitHub, default mode and `--hosted` (`/var/tmp` was read-only in the test setup) |
| rights in the folders of the setup actions | `lx-localtools`, 51606085512 | Go root and npm root can be written on GitHub, not in lci (lx1); Java `cacerts` cannot be written on both; Python is a venv and can be written on both |
| folders that a user can write without `sudo` | `lx-probe`, 51602040127 | GitHub: /usr/local/bin, /usr/local/lib/node_modules, /opt, /opt/hostedtoolcache, /usr/share (lx4) |
| pip, npm -g, corepack, gem without a setup action | `lx-global`, 51602048719 | green on GitHub, red in lci where the tool belongs to root (lx4) |
| who writes: uid 1000, 1001, root in containers | `lx-ctrids`, 51605293651 | lx2, lx3; files of root in the workspace cannot be read (0600) or deleted by later steps, as on GitHub |

By hand, no fixture:

- Repository of another user: readable only: `lci run` stops with exit 10 and "make .git/lci writable" (ADR 0058); group-writable with `safe.directory`: run, `--isolate`, `--hosted`, plan, status, rerun and a changed tree work. A repository on a read-only mount gives the same clear message in each mode; plan and doctor work.
- Unreadable files and folders with each command: known (#1397, #1398 family of `ld.md`), new only lx5. `lci watch` falls back to polling with a message.
- `chmod -R a-w` on a local composite action before its use: fine, nothing left behind.
- User without access to docker: gap `unsupported:container` without the cause (known, lt7).
- `pip install --user` after setup-python fails in the venv: ADR 0076 (`LCI_PYTHON_VENV=0`).
- HOME unset or not writable, a uid without an entry in the passwd file, umask 027 and 077: done in `ld.md`, not repeated.

## Seen, by design

- `rz-min-cocrlf2`: the control job has `w/crlf` in some runs, because a parallel job changes `~/.gitconfig` of the user; lci warns about it (ADR 0144).
- The part of `container.options: --user` for the shims (`checkout`, `upload-artifact`) is #999.

## Not tested

Real `sudo` (also a cached login), rootless docker, user namespaces of docker, macOS and Windows; the Playwright image itself (lx2 uses `node:22-alpine`); setup of Java, .NET, Zig, Nim, uv downloads and `pwsh` (hosts refused or not installed); cargo as this user.

## Tools

`lx_ns.sh` (own mount namespace: `/usr/local/bin` with mode 755, other world-writable system folders read-only), `lx_env.sh` (clean environment, uid 1000 or root), `lx_sweep.py` (`run`, `root`, `cmp`; reuses `lk_sweep.py` and `lc_sweep.py`).

## Filing (orchestrator)
- #1489-#1493 (lx1 #1489, lx2 #1490, lx3 #1491, lx4 #1492, lx5 #1493). Comment #1451. All blocks repeated as uid 1000 on 5b2d0a9, e0abca6 and 0816af9d. The Playwright docs (docs/src/ci.md) use --user 1001.
