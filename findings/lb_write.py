"""Writes findings/issues-lb.json and the comment. Usage: lb_write.py <folder with the repro scripts, findings/lb_repro>"""
import json, os, sys
F = os.path.dirname(os.path.abspath(__file__))
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'


def rep(name):
    return '```sh\n' + open(os.path.join(sys.argv[1], name + '.sh')).read().replace(' $M', '').replace('$S', 'KILL' if name == 'orphan' else 'INT').rstrip() + '\n```'


def wf(fx):
    return '```yaml\n' + open(os.path.join(F, '..', 'fixtures', fx, '.github/workflows/ci.yml')).read().rstrip() + '\n```'


END = '\n\nFound by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.\n'
CUT = ('The power cut was simulated: the state is on an ext4 image on a loop device, and N seconds after the end of lci the file system is shut down '
       'with the ioctl `EXT4_IOC_SHUTDOWN` (no flush of the log), unmounted and mounted again. ext4 writes the names of new files every 5 s and their data '
       'up to 30 s later, so a file that was only renamed into place can come back with 0 bytes.')
I = []


def issue(fx, title, body):
    assert len(title) <= 256, (len(title), title)
    I.append({'key': f'lb{len(I) + 1}', 'fx': fx, 'title': title, 'body': body + END, 'label': 'bug'})


issue('lb-min-emptytool', 'A power cut or VM crash in the seconds after a tool download leaves a zero-byte `node` in the tool cache that lci takes as complete: `node test.js` passes without running, `lci status` says ready, in every repository (false green)', f'''Minimal workflow (fixture `lb-min-emptytool`; `test.js` is `require('node:assert').equal(1 + 1, 3);`):

{wf('lb-min-emptytool')}

**Expected (GitHub):** {RUN}51523870939: `test` fails with the assertion error.

**Actual (lci), when `node/20.18.1/x64/bin/node` in the tool cache is an empty executable:** `actions/setup-node: using the local node 20.18.1`, then `node test.js` succeeds: bash runs an empty executable file as an empty script, exit 0. The run exits 0, `lci status --local` prints `passed locally` and `post ready`. No later run repairs or names it, `lci tools list` shows the version as installed, and the tool cache serves all repositories of the user.

**How the file gets empty.** {CUT} State of the cache after the first run that downloads node, and the next runs of a red commit:

| power cut after the end of lci | tool cache | next runs |
|---|---|---|
| 12 s | all 4325 files are empty, also `.lci-complete` | **success, `post ready`** |
| 7 s | `node` cut at 54,525,952 of 98,426,952 bytes, 1666 files empty | `Segmentation fault`, exit 139, in every run |
| 2 s | `node` cut | `cannot execute binary file: Exec format error`, exit 126, in every run |

(One try each; which files are cut differs from try to try.) In each case setup-node reports success, so nothing points to the tool cache, and the two red states stay until the user removes the tool.

| mode, planted empty `node` | result |
|---|---|
| default | false green |
| `--isolate` | false green |
| `--hosted` | right (it uses `/opt/hostedtoolcache`) |

With an empty `go` e0abca6 fails in setup-go with `exec format error`, in every run; 5b2d0a9 reports success for `go vet` and `go build`.

**Likely cause:** `internal/toolcache/install.go:Install` writes the files, the marker `.lci-complete` and the rename without `fsync`, and `internal/toolcache/toolcache.go:complete` accepts an empty marker and looks only at the kind and the exec bit of the program, not at its size. #44 was the same for remote actions and is fixed there with a checksum of the paths and sizes in the marker; the same check here would find all three states. A `syncfs` before the marker would prevent them.

**Repro** (plants the state; downloads node into a cache of its own)

{rep('tool')}

The same with `--isolate` on the second run.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), ext4. 5b2d0a9 has the false green too.''')

issue('lb-min-orphan', '(Linux) SIGKILL or SIGHUP of lci while a step runs: the step goes on in the shared tree or the kept slot and writes its files into the next run, which passes a red commit with the output of the old one (false green, also --isolate)', f'''Minimal workflow (fixture `lb-min-orphan`; `price.txt` is `0`, `secs.txt` is `1`):

{wf('lb-min-orphan')}

**Expected (GitHub):** {RUN}51523242886: `test` fails, `DIFF::price=0`. There no other run can write into the workspace.

**Actual (lci):** the developer runs a good commit (price 100) whose build takes a little longer. lci is stopped during the build step, and the next run tests the red commit:

| end of the first run | mode | second run |
|---|---|---|
| SIGKILL (time limit of an agent, out of memory) | default | **success, `DIFF::price=100`, `post ready`** |
| SIGKILL | `--isolate` | **success, `DIFF::price=100`, `post ready`** |
| SIGHUP (closed terminal, lost ssh) | default | **success** |
| SIGHUP | `--isolate` | **success** |
| SIGTERM | both | failure, as on GitHub |

The build step of the dead run is still alive (its parent is init), and with `--isolate` the second run gets the same slot, because the lock of the slot is free as soon as lci is dead. No warning. In a real project the step is a compiler or bundler that writes `dist/` a few seconds after the next build did.

#1094 is about background servers and their ports, #1385 about the step that goes on after a Ctrl-C under nox or tox. This is the effect on the *next* run: files, not ports, from a normal foreground step.

**Likely cause:** `internal/executor/spawn_unix.go`: the step runs in a session of its own and its helper does not notice the death of lci (#1385 names `PR_SET_PDEATHSIG` or a pipe). `internal/executor/slot.go` and `tempslot.go` take over a slot whose lock is free without a look for processes of the run before. If the step helper held the lock of the slot open too, the next run would take another slot while an old step still writes; that does not help the shared tree.

**Repro**

{rep('orphan')}

The same with `kill -HUP`, and with `--isolate` on both runs.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has it too (SIGKILL in the default mode and with --isolate, SIGHUP in the default mode).''')

issue('lb-min-cachecut', '`actions_cache: persist`: after a power cut in the seconds after a cache save, every later run fails with "restore cache <key>: EOF"; actions/cache warns and goes on, and the message does not name `lci cache clean --actions`', f'''Minimal workflow (fixture `lb-min-cachecut`, `.lci.yml` has `actions_cache: persist`):

{wf('lb-min-cachecut')}

**Expected:** green, as on GitHub ({RUN}51523876580). GitHub has no such crash; what counts is that actions/cache makes a warning of an archive that it cannot read ("Failed to restore", then a cache miss), and the job goes on.

**Actual (lci), when the archive in `actions-cache/entries/` is damaged:** the step fails in this run and in every later one, also with `--no-cache`, for each commit with this key:

```
restore cache lb-min-cachecut-ce8a62bd...: EOF
```

An archive that is empty, full of zeros, cut in half or has garbage at its start gives the same failure (4 of 4 forms, two runs each). Modes checked with the empty one: default, `--isolate`, `--hosted`. The key exists, so no run saves it again. Neither the error nor the hint says that `lci cache clean --actions` is the way out.

**How the file gets damaged.** {CUT} After a power cut 12 s (default mode) and 6 s (`--isolate`) after a run that saved a cache, the archive had 0 bytes and `index.json` named it (one try each).

**Likely cause:** `internal/shims/cache_store.go` writes `entries/entry-*.tgz` and then names it in the index, without `fsync`. `hasArchive` only looks whether the file exists; the index knows its size (`bytes`) but does not compare it. An entry whose size differs could be dropped as a miss, as one whose file is gone is now, and then saved again.

**Repro** (plants the state)

{rep('cache')}

The same with `--isolate`.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), ext4. 5b2d0a9 is the same.''')

issue('lb-min-orphan', '(low) After a power cut soon after a run, `result.json` is empty: `lci logs`, `lci trace`, `lci run --failed` and `lci run --rerun last` exit 10 with "unexpected end of JSON input" and ask to open an issue', f'''**Expected:** ADR 0058: "All state writes are a temp file plus a rename, so no reader sees half a file". A run without a usable result is skipped, as one that was killed is, or the message says to start `lci run` again.

**Actual (lci):**

```
error: read result.json of run 20261224T061505Z-cb07: state: <repo>/.git/lci/runs/20261224T061505Z-cb07/result.json: unexpected end of JSON input [internal.error]
hint: open an issue at https://github.com/sankalphs/lci/issues with the output of: lci version --json
```

`lci status --local` still shows the result of the run. An agent that works with `lci run --failed --json` or `lci logs` gets the internal error each time until somebody starts a full `lci run`, and nothing says so. `result.json` with zeros, garbage or cut in half gives the same for `logs` and `trace`.

**How the file gets empty.** {CUT} With a cut 6, 8 and 12 s after the end of lci `result.json` was empty in 3 of 3 tries; with 1 and 4 s the run is not there at all, which is right.

**Likely cause:** `internal/state/state.go:WriteFile` renames without `fsync`, and `LatestRun` takes the newest run directory that has a `result.json`, whatever is in it. Skipping a file that is not valid JSON there would be enough.

**Repro** (plants the state; fixture `lb-min-orphan`, GitHub: {RUN}51523242886)

{rep('result')}

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), ext4. 5b2d0a9 is the same.''')

issue('', '(low) `lci hook install --chain` that fails to write its hook (full disk) leaves the pre-push hook of the user switched off: it stays renamed to `pre-push.lci-chained`, which git does not run, and the message does not say so', f'''**Expected:** a command that fails changes nothing: the pre-push hook of the user still runs at the next `git push`.

**Actual (lci):** exit 10, `write .../.git/hooks/pre-push: ... no space left on device`. The hook of the user is now `.git/hooks/pre-push.lci-chained` and there is no `pre-push`. Every later `git push` goes out without the check of the user, without a message. A second `lci hook install --chain` with free space repairs it (checked), but nothing tells the user to run it, and one who gives up on lci because of the error loses the hook.

A kill between the two steps has the same result (from the source, not run).

**Likely cause:** `internal/hook/hook.go:Install`: `os.Rename(pre-push, pre-push.lci-chained)` comes before `state.WriteFile(pre-push)`, and an error of the second does not undo the first. Writing the new hook to its temp file first, or renaming back on error, is enough.

**Repro** (no root needed; a 16 KB tmpfs stands for the full disk)

{rep('hook')}

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 is the same.''')

issue('lb-min-homefull', '(low, main only) A step replaces `~/.gitconfig` and the disk is full at the end of the run: lci empties the file and then cannot write it back, so the end of the git config of the user is lost for good', f'''Minimal workflow (fixture `lb-min-homefull`; `ci.gitconfig` has only a `[user]` section):

{wf('lb-min-homefull')}

**Expected:** GitHub: {RUN}51523883878, green (there is room). On a user's machine a full disk may fail the step, but the user's own file must survive, or a copy of it.

**Actual (lci), home folder on a small full disk, `~/.gitconfig` of 4611 bytes:** `lci could not put it back: write ~/.gitconfig: no space left on device`. The file now has 4096 bytes; the last lines are gone, one is cut in the middle. The old content was only in the memory of lci, so nobody can get it back. The same on tmpfs and on ext4 (one try each).

A config of less than one block (4096 bytes) was restored each time, because the emptied block is free again for it (also 8 of 8 with a second process that writes to the same disk all the time). The guard also covers `~/.m2/toolchains.xml`, `~/.gemrc` and rustup's `settings.toml`; not tried.

**Likely cause:** `internal/runner/homefiles.go:restoreHome` writes with `os.WriteFile` in place (empty the file, then write). A temp file beside it and a rename would keep the file of the step, and a copy in the state directory, written before the first step, would keep the one of the user; that copy also solves the SIGKILL case of #1076.

**Repro** (no root needed; the home folder is a tmpfs of 32 MB)

{rep('homefull')}

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has no such restore: the config of the step stays there.''')

json.dump(I, open(os.path.join(F, 'issues-lb.json'), 'w'), indent=1, ensure_ascii=False)
open(os.path.join(F, 'lb_c1086.md'), 'w').write(f'''The same missing `GIT_OPTIONAL_LOCKS=0` has a lasting effect: Ctrl-C (or SIGTERM) while lci runs `git status` leaves a stale `.git/index.lock` in the repository of the user. lci ends its own git commands with SIGKILL (`internal/toolexec`, `internal/proctree/proctree_unix.go:Kill`), so git cannot remove its lock. ADR 0123 describes this for a query that outlives the command ("a killed `git status` left `.git/index.lock`, so the next `git commit` failed"); the way through Ctrl-C is still open.

Measured in a repository with 8000 small files:

| end of `lci run` | `.git/index.lock` left |
|---|---|
| SIGINT while the lock is there | 8 of 8 |
| SIGTERM while the lock is there | 8 of 8 |
| SIGKILL of lci alone, or of its process group | 0 of 8 each (git ends its work) |
| SIGINT at a random moment in the first 0.4 s of the run | 4 of 60 |

After that `git add`, `git commit` and `git switch` fail with "Unable to create '.git/index.lock': File exists. Another git process seems to be running in this repository", until the user removes the file by hand. The next `lci run` is green and does not name it.

```sh
''' + open(os.path.join(sys.argv[1], 'lock.sh')).read().replace('$S', 'INT').rstrip() + '''
```

With `GIT_OPTIONAL_LOCKS=0` for the `git status` calls of lci there is no lock to leave. SIGTERM before SIGKILL would help the other git commands too: git removes its lock files on SIGTERM.

lci main e0abca6, Linux (Ubuntu 24.04); 5b2d0a9 is the same (SIGINT 8 of 8, SIGTERM 8 of 8).
''')
for i in I:
    print(i['key'], len(i['title']), i['title'])
