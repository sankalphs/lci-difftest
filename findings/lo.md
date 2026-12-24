# LO: what does one `lci run` change on the machine of the user (Linux)

Versions: lci main e0abca6; repros also on 5b2d0a9. Tools: `findings/lo_dev/` (image, driver `lo_run.py`, file list `snap.py`, checks of the user's next work `health.sh`, `table.py`, `watch.py`). Each case is a new container of `lo-dev` (user `dev`, passwordless sudo, realistic home, dummy secrets). Two runs per case.

**Runs:** 64 fixtures in the default mode (10 new `lo-*` with 52 jobs of real setup steps, 54 of LC's list), the 10 new ones also with `--isolate` and `--hosted`. 389 fixtures were on the list of LC; 335 were not run (time, and the disk limit ended the last batch).

## Findings

| Key | What | Cause | Version |
|---|---|---|---|
| lo1 | `--hosted` deletes the user's own clone in `~/work/<repo>`, with commits that are not pushed | lci itself | clone: main only; `~/work/_temp`: both |
| lo2 | Rust installed by a job: lci removes only `settings.toml`; `cargo` of the user is broken, second run red | lci itself (home guard) | main only |
| lo3 | (low) `sudo -E git config --global`: `~/.gitconfig` belongs to root, lci cannot put it back; mode 600: no word | step + home guard | both (old: no guard at all) |
| lo4 | (enhancement) one line after the run that names the changed places | missing word | both |

Comments: `lo_c1173.md` (packages, users, zone, system git config; second run red), `lo_c1207.md` (`pkill -f` ends the user's own server).

## Damage: class x cause x mode

Number of fixtures with a change in run 1 (64 default, 10 isolate, 10 hosted; a changed mtime alone does not count).

| Class | default | isolate | hosted | Cause | lci says | Put back |
|---|---|---|---|---|---|---|
| `.git/lci`, `/tmp/lci-*` | 63 | 10 | 10 | lci | nothing (documented) | stays by design |
| `~/work` + `.lci-hosted` | - | - | 10 | lci | nothing | no; see lo1 |
| `~/.cache/lci` (tool cache) | 9 | 1 | 1 | lci, shims; `lo-free` deletes it (step) | nothing | cache |
| repository files | 31 | 0 | 0 | steps, shims (`node_modules`) | "left ignored files" for ignored ones | no |
| repository `.git` (hooks, config, refs) | 7 | 0 | 0 | steps | nothing | no |
| caches of tools | 24 | 3 | 3 | steps, shims | nothing | no, harmless |
| `~`: tools (`~/.local`, `~/go/bin`, rust toolchain) | 13 | 3 | 3 | steps; setup-go makes `~/go/bin`, the rust shim adds components | nothing | no |
| `~`: logins (`.npmrc`, `.docker`, `.aws`, `.kube`) | 4 | 2 | 2 | steps | nothing | no (#1164) |
| `~/.ssh` | 2 | 1 | 1 | steps | nothing | no (#1164) |
| `~`: tool config, shell files, other | 3 / 1 / 6 | 1 / 1 / 2 | 1 / 1 / 2 | steps | nothing | no (#1189, #1190) |
| `~/.gitconfig`, rustup `settings.toml` | 4 (warned) | 2 | 2 | steps | `home:` warning after the run | **yes**, except lo2, lo3 |
| `/etc` (hosts, zone, users, limits, apt, git) | 3 | 3 | 3 | steps with sudo | nothing | no |
| `/usr/local`, `/opt`, `/usr`, `/var`, `/root` | 6 | 4 | 4 | steps with sudo | nothing | no |
| processes that stay or are ended | 3 | 1 | 1 | steps | nothing | no (#1207) |

`lci plan` had 0 warnings before the run in every case. Of the 64: 30 changed only the repository, lci's own files and `/tmp`; 11 also caches; **23 more than that, and no warning named one of the places that stayed changed**. A list of about 1700 names, sizes and times (`watch.py`) would see 19 of the 23.

## What breaks the next normal work of the user (default mode: 12 of 64)

| Work | Broken by | Fixture |
|---|---|---|
| the repository itself | **lci** (`--hosted`, lo1) | `lo-min-work` |
| `cargo`, `rustc` | **lci** (lo2) | `lo-min-rustup` |
| `git commit` identity | `/etc/gitconfig` for users without their own name; root-owned `~/.gitconfig` (lo3) | `lo-git`, `lo-min-sudogit` |
| ssh key, kube, aws, npm and docker logins | steps | `lo-ssh`, `lo-global`, `np-min-homelogin` |
| cargo and pip in every project | duplicate section from the second run on (#1189) | `nw-min-once` |
| `java`, `npm`, SDK folders, security upgrades | apt remove, "free disk space" | `lo-apt`, `lo-free` |
| `jq`, own `~/.local/bin/acme`, go env, gems, pip packages | overwritten | `lo-cli`, `lo-global` |
| time zone, crontab, hosts, users | steps with sudo | `lo-sys` |
| background server | `pkill -f` | `lo-procs` |

## Second run on the same machine, against GitHub

Jobs with the wrong conclusion only in run 2: default 17 of 255, isolate 4 of 52, hosted 7 of 52. These counts include results that earlier rounds know and jobs that need tools or hosts the container does not have; they are no error rate of lci.
- Outside of the repository (new here): `gpg --dearmor -o` on an existing file, `useradd` of an existing user (all three modes). Known: the five jobs of `nw-min-once` (#1189).
- In the repository, default mode: `mkdir`/`ln -s` of a name that is there (`ng-links`, `ng-min-cachelink`, `nf-min-slotuser`, `ph-file`): known limit "one working tree". `mu-min-goneworkspace` deletes the clone, known.
- `lo-cli`, a step leaves files of root in the workspace: `--isolate` fails in 2 of 6 jobs, `--hosted` in all 6 (1 already in run 1). Known class: #1394, #1031.

False green in run 1, planted: `forgot` (apt package of another job), `zoneafter`, `systemafter` (identity from `/etc/gitconfig`).

## Promises of lci against the file list

| Promise | Result |
|---|---|
| ADR 0144/0175: global git config, `~/.gemrc`, `toolchains.xml`, rustup default put back, with a warning | kept in 4 of 4 fixtures, also when `~/.gitconfig` is a link to a dotfiles folder; broken for a file of root (lo3) and for a new rustup (lo2). Not covered: a change of the mode only, an empty `~/.m2` that stays |
| ADR 0144: "the toolchains stay, as a cache" | true (1.80.0 stays) |
| ADR 0083: "A `$HOME/work` of the user is never emptied" | true without the marker, **broken** after a first `--hosted` run (lo1) |
| ADR 0082: `--isolate` does not touch the working tree | kept, 10 of 10 (only `.git/lci`) |
| `lci plan`, `list`, `status --local`, `help`, `schema`, `cache info`, `tools list`, `version` change nothing | kept (only mtime of `.git/index`); `doctor` makes go telemetry files and `/tmp/hsperfdata_*` through `go version` and `java` |
| README "Known limits" | has no sentence that steps change the machine (part of lo4) |

## What matched

`lo-nop`, `lo-shims` (go, node, python, uv, java, rust, cache), `lo-ssh`, `lo-procs`: all conclusions as on GitHub in both runs and all three modes. An lci run without steps that write leaves only `.git/lci` and a lock file.

## Not verified

- `lci push` with `hosted: true` (forbidden here); macOS; real systemd, swap and sysctl (stand-in or refused in the container).
- `lo-global` job `sudopip`: GitHub failure, lci success; a package of the runner image, environment.
- `lo-free` job `npmafter`: fails in lci because the earlier job deleted `npm` of the machine (comment for #1173).
- Only `lo-git`, `lo-global`, `lo-cli` (one run each) and the repros ran on 5b2d0a9.
- Root-owned files in `TMPDIR` or `RUNNER_TEMP` leave one `/tmp/lci-tmp-*` or `/tmp/lci-temp-<n>` per run, silent (seen in a by-hand test, near `ld_c1031.md`).
- The proxy refused www.python.org and releases.astral.sh: uv and some Python jobs are environment gaps.

## Table of the script

| class | default | isolate | hosted | examples |
|---|---|---|---|---|
| lci: run records in .git/lci | 63 | 10 | 10 | a-go-setup, a-rust-test, b-min-corepack-leak, b-node-npmrc |
| lci: slots and temp in /tmp | 63 | 10 | 10 | a-go-setup, a-rust-test, b-min-corepack-leak, b-node-npmrc |
| repo: files | 31 | 0 | 0 | a-go-setup, a-rust-test, lo-cli, lo-shims |
| home: caches | 24 | 3 | 3 | a-go-setup, a-rust-test, b-node-npmrc, f-py-files |
| home: installed tools | 13 | 3 | 3 | a-go-setup, lo-cli, lo-global, lo-shims |
| /usr, /var by apt | 5 | 4 | 4 | lo-apt, lo-free, lo-global, lo-sys |
| lci: cache folder | 9 | 1 | 1 | a-go-setup, f-py-files, lo-free, mr-vue |
| lci: ~/work of --hosted | 0 | 0 | 10 | lo-apt, lo-cli, lo-free, lo-git |
| home: other | 6 | 2 | 2 | lo-git, lo-shims, ng-links, ng-min-cachelink |
| /usr/local | 3 | 3 | 3 | lo-cli, lo-free, lo-global |
| home: logins | 4 | 2 | 2 | lo-global, lo-ssh, np-min-homelogin, nw-min-once |
| repo: .git | 7 | 0 | 0 | lo-cli, lo-git, mu-min-goneworkspace, nb-release |
| /etc: other | 2 | 2 | 2 | lo-apt, lo-sys |
| home: tool config | 3 | 1 | 1 | lo-global, nw-min-once, ny-lang-c |
| processes | 3 | 1 | 1 | lo-procs, ma-min-sshagent, ma-min-sudosrv |
| home: ssh | 2 | 1 | 1 | lo-ssh, np-min-homelogin |
| /etc: apt | 1 | 1 | 1 | lo-apt |
| home: shell files | 1 | 1 | 1 | lo-cli |
| /opt | 1 | 1 | 1 | lo-free |
| /etc: git | 1 | 1 | 1 | lo-git |
| home: git config | 1 | 1 | 1 | lo-git |
| root home | 1 | 1 | 1 | lo-global |
| /etc: hosts, zone, users | 1 | 1 | 1 | lo-sys |
| other | 1 | 1 | 1 | lo-sys |
| /tmp | 2 | 0 | 0 | ma-min-sshagent, nb-release |
| ports | 1 | 0 | 0 | ma-min-sudosrv |
runs {'default': 64, 'isolate': 10, 'hosted': 10} changed outside of the workspace {'default': 38, 'isolate': 9, 'hosted': 9} with a home: warning {'default': 4, 'isolate': 2, 'hosted': 2} check of the user different {'default': 12, 'isolate': 8, 'hosted': 8}

## Filing (orchestrator)
- #1449-#1452 (lo1 #1449, lo2 #1450, lo3 #1451, lo4 #1452). Comments #1173, #1207. All repro blocks of the issues and of #1207 repeated on e0abca6, 5b2d0a9 and batch/13.
