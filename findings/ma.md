# MA: the process of a step, leftovers, big and slow steps (Linux only)

lci main e0abca6 against GitHub, 2026-12-23. "Old" is 5b2d0a9. Issues: `findings/issues-ma.json`.
Checks that need a normal user, real sudo, ssh-agent or tmux ran in throwaway containers (`buildpack-deps:trixie-scm`);
sudo and tmux there are the binaries of the Ubuntu 24.04 host.

## ma1. (Linux) An `env` value or an input over 128 KiB: `actions/checkout`, `upload-artifact`, `cache` and `setup-*` fail on GitHub ("Argument list too long"), lci runs them and the job is green (false green)

Minimal workflow (fixture `ma-min-bigenv`):

```yaml
name: ma-min-bigenv
on: push
jobs:
  env:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: python3 -c "print('CHANGELOG=' + 'x' * 140000)" >> "$GITHUB_ENV"
      - uses: actions/upload-artifact@v5
        with: { name: notes, path: README.md }
  input:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - id: files
        run: |
          { echo 'list<<EOF'; for i in $(seq 1 3000); do echo "packages/some-package-name/src/components/file-$i.txt"; done; echo README.md; echo EOF; } >> "$GITHUB_OUTPUT"
      - uses: actions/upload-artifact@v5
        with: { name: changed, path: '${{ steps.files.outputs.list }}' }
  setup:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: python3 -c "print('CHANGELOG=' + 'x' * 140000)" >> "$GITHUB_ENV"
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: { python-version: '3.12' }
      - uses: actions/cache@v4
        with: { path: README.md, key: 'ma-bigenv-${{ github.run_id }}' }
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51451685710: all three jobs fail at the first action after the big value:

`An error occurred trying to start process '.../externals/node24/bin/node' with working directory '...'. Argument list too long`

Linux takes at most 131,072 bytes for one environment string. A changelog or a diff in `GITHUB_ENV` (`env`, `setup`) and a long file list in `path:` (`input`, 3000 names, `INPUT_PATH`) are over that.

**Actual (lci, shared and --isolate):** all three jobs pass, no warning, `parity` is `complete`.

lci agrees with GitHub for `run:` steps and for local node actions (they fail to start). Only the actions that lci does itself are different, so the job is green when no other step comes after the big value.

**Likely cause:** `internal/runner/shim.go`: a shim starts no process with the environment of the step, so the limit of `execve` is never met. A check before a shim would do: fail when one `NAME=value` string (the step environment with the `INPUT_*` variables) has 131,072 bytes or more with its end byte.

**Repro**

```sh
git clone -q -b fx/ma-min-bigenv https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ma-min-bigenv
lci run --json --no-cache      # ok: true
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 passes too, so this is not "(main only)".

## ma2. `NODE_OPTIONS` in the `env:` of a job or workflow (`--require ./test/setup.cjs`, `--import=tsx`, a typo): `actions/checkout` fails on GitHub, lci skips over it and the job is green (false green)

Minimal workflow (fixture `ma-min-nodeopts`):

```yaml
name: ma-min-nodeopts
on: push
jobs:
  preload:
    runs-on: ubuntu-latest
    env:
      NODE_OPTIONS: --require ./test/setup.cjs     # for the test step; it applies to every step of the job
    steps:
      - uses: actions/checkout@v5
      - run: node --test test/a.test.mjs
  loader:
    runs-on: ubuntu-latest
    env:
      NODE_OPTIONS: --import=tsx
    steps:
      - uses: actions/checkout@v5
      - run: echo "DIFF::loader=reached"
  flag:
    runs-on: ubuntu-latest
    env:
      NODE_OPTIONS: --max-old-space-sise=4096      # typo
    steps:
      - uses: actions/checkout@v5
      - run: echo "DIFF::flag=reached"
  stepenv:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: node --test test/a.test.mjs
        env:
          NODE_OPTIONS: --require ./test/setup.cjs
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51455232016: `preload`, `loader` and `flag` fail at `actions/checkout`; `stepenv` (the variable only at the test step) passes.

| job | error on GitHub |
|---|---|
| `preload` | `Error: Cannot find module './test/setup.cjs'` (the file comes only with the checkout) |
| `loader` | `Error [ERR_MODULE_NOT_FOUND]: Cannot find package 'tsx'` |
| `flag` | `node: --max-old-space-sise= is not allowed in NODE_OPTIONS` |

**Actual (lci, shared and --isolate):** all four jobs pass, no warning, `parity` is `complete`.

It is an easy mistake: the variable is meant for the test step, but every node action of the job reads it too.

**Likely cause:** `internal/runner/shim.go`: the shims start no Node, so nothing reads `NODE_OPTIONS`. When the workflow sets it for a step that lci replaces, lci could run `node -e 0` with that environment in the workspace of the step (empty before the first checkout), or at least give a warning for `--require`, `-r`, `--import` and `--loader`.

**Repro**

```sh
git clone -q -b fx/ma-min-nodeopts https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ma-min-nodeopts
lci run --json --no-cache      # ok: true
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 passes too, so this is not "(main only)".

## ma3. (Linux) `tmux` in a step uses the tmux server of the developer, also with --isolate: `tmux kill-server` in a workflow ends all their sessions, and a server started with `tmux new-session -d` does not get the `env:` of the job (false red)

Minimal workflow (fixture `ma-min-tmux`):

```yaml
name: ma-min-tmux
on: push
jobs:
  e2e:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    env: { API_MODE: test }
    steps:
      - uses: actions/checkout@v5
      - run: tmux new-session -d -s api 'python3 server.py'
      - run: |
          mode=$(curl -sf --retry 20 --retry-connrefused --retry-delay 1 http://127.0.0.1:8123/)
          echo "DIFF::mode=$mode"; [ "$mode" = test ]
      - if: always()
        run: tmux kill-server
```

`server.py`:

```python
import os
from http.server import BaseHTTPRequestHandler, HTTPServer


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(os.environ.get("API_MODE", "none").encode())


HTTPServer(("127.0.0.1", 8123), H).serve_forever()
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51455339669: green, `mode=test`. tmux is on the `ubuntu-latest` image.

**Actual (lci, shared and --isolate):**

| before the run | result | after the run |
|---|---|---|
| no tmux server of the user | green, `mode=test` | - |
| the user has a tmux session (`tmux new-session -d -s dev`) | **failure**, `mode=none` | `tmux ls`: **no server running**, the session `dev` and its programs are gone |

The step talks to the default socket (`/tmp/tmux-<uid>/default`). A server that is already there starts the command with its own environment, so `API_MODE` and other variables of the job are missing. The cleanup step then kills the server of the user, with every editor, shell and long job in it. When lci itself was started in tmux, that window is one of them (not tried).

**Likely cause:** `internal/runner/env.go` / `internal/executor/local.go` give each leg its own `RUNNER_TEMP` and `TMPDIR`, but tmux reads neither. A `TMUX_TMPDIR` for each leg, and no `TMUX` / `TMUX_PANE` from the host, would keep the two apart. Same kind of problem as #1059 (docker compose project of the developer).

**Repro** (this ends your tmux sessions: use a container or a second user)

```sh
git clone -q -b fx/ma-min-tmux https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ma-min-tmux
tmux new-session -d -s dev 'sleep 500'
lci run --json --no-cache      # ok: false
tmux ls                        # no server running
```

Seen in a Debian container as a normal user.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## ma4. (Linux) `eval "$(ssh-agent)"` in a step leaves one `ssh-agent` with the loaded private key behind after each run, also with --isolate, when lci runs as a normal user

Minimal workflow (fixture `ma-min-sshagent`):

```yaml
name: ma-min-sshagent
on: push
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - run: |
          eval "$(ssh-agent -s)"
          ssh-keygen -q -t ed25519 -N '' -f "$RUNNER_TEMP/key"     # the deploy key
          ssh-add -q "$RUNNER_TEMP/key"
          echo "SSH_AUTH_SOCK=$SSH_AUTH_SOCK" >> "$GITHUB_ENV"
      - run: echo "DIFF::keys=$(ssh-add -l | wc -l)"
  after:
    needs: deploy
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::agents=$(pgrep -c -x ssh-agent)" || true
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51451989923: `agents=0` in the second job; the machine of the first one is gone.

**Actual (lci as a normal user):** the second job prints `agents=1`, after a second run `agents=2`, and after `lci run` each agent is still a child of init:

```text
USER         PID    PPID     SID COMMAND
node          67       1      67 ssh-agent -s
node         145       1     145 ssh-agent -s
```

The deploy key stays in the memory of these processes until the next boot. No warning. `eval "$(ssh-agent -s)"` with `ssh-add` is the usual way to use a deploy key without an extra action.

**Likely cause:** `internal/proctree/tracked_linux.go:KillTracked` finds the processes that left the group by `RUNNER_TRACKING_ID` in `/proc/<pid>/environ`. ssh-agent protects its memory (it is not dumpable, and setgid on Debian and Ubuntu), so only root can read that file and the scan skips it. The kill itself would be allowed, as the uid is the same. #1093 has the same scan with another reason (a daemon that overwrites its environment); `PR_SET_CHILD_SUBREAPER` in lci or the step helper would find both.

**Repro**

```sh
git clone -q -b fx/ma-min-sshagent https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ma-min-sshagent
lci run --json --no-cache      # as a normal user, not root
ps -C ssh-agent -o pid,ppid,args; kill <the pid of the new one>
```

Seen in Debian containers (OpenSSH of the image) as a normal user. As root it was not tried.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 leaves it too, so this is not "(main only)".

## ma5. (Linux) A server started with `sudo ... &` lives on after the job and the run, without a message: the next job and the next run test the old server (false green)

Minimal workflow (fixture `ma-min-sudosrv`):

```yaml
name: ma-min-sudosrv
on: push
jobs:
  old:
    runs-on: ubuntu-latest
    steps:
      - run: |
          mkdir site && echo old > site/index.html
          sudo python3 -m http.server 80 --directory site > server.log 2>&1 &
          curl -sf --retry 20 --retry-connrefused --retry-delay 1 http://localhost/
  new:
    needs: old
    runs-on: ubuntu-latest
    steps:
      - run: |
          # the planted bug: this server does not start
          sudo python3 -m http.serverr 80 > server.log 2>&1 &
          curl -sf --retry 3 --retry-connrefused --retry-delay 1 http://localhost/
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51451998796: `new` fails with exit 7 (connection refused).

**Actual (lci as a normal user with passwordless sudo, shared and --isolate):** `new` passes, `curl` prints `old`. After `lci run` the server still runs as root:

```text
USER         PID    PPID     SID COMMAND
root          97       1      84 python3 -m http.server 80 --directory site
```

`sudo` itself is gone, its child is not. No warning. Every later run is green too, and the user needs `sudo kill` to end it. The usual reason for `sudo` here is a port below 1024 or a daemon (`sudo dockerd`, `sudo Xvfb :99 &`; these two were not tried).

**Likely cause:** `internal/executor/local.go:Close` sends only SIGKILL to the process group. The user may signal `sudo` (its real uid is the user; on GitHub `kill %1` of it works, https://github.com/sankalphs/lci-difftest/actions/runs/51452006349), and SIGKILL ends `sudo` before it can pass anything on; its child is root's, so the kill gives EPERM, which `Kill` does not report. sudo passes a SIGTERM on to its child: SIGTERM to the group, a short wait, then SIGKILL would end both. `KillTracked` cannot help: sudo removes `RUNNER_TRACKING_ID` from the environment. A warning with the pid of what is left would help in the other cases.

**Repro**

```sh
git clone -q -b fx/ma-min-sudosrv https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ma-min-sudosrv
lci run --json --no-cache      # as a normal user with passwordless sudo; ok: true
ps -eo user,pid,args | grep '[h]ttp.server'      # end it with sudo kill
```

Seen in a Debian container with the sudo of Ubuntu 24.04.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## ma6. (main only) (Linux) A file that a tool writes to the default temp folder is not in `/tmp`: `cat /tmp/report.json` fails (false red), and a check that nothing is left in `/tmp` always passes (false green)

Minimal workflow (fixture `ma-min-tmpliteral`):

```yaml
name: ma-min-tmpliteral
on: push
jobs:
  report:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: python3 bench.py                     # writes bench-report.json into the default temp folder
      - run: cat /tmp/bench-report.json
  leak:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: python3 convert.py
      - name: no temp folders left
        run: |
          left=$(ls -d /tmp/ma-convert-* 2>/dev/null || true)
          echo "DIFF::left=$(echo "$left" | grep -c .)"
          [ -z "$left" ]
```

`bench.py`:

```python
import json
import os
import tempfile

with open(os.path.join(tempfile.gettempdir(), "bench-report.json"), "w") as f:
    json.dump({"DIFF::report": "ok"}, f)
```

`convert.py`:

```python
import tempfile

d = tempfile.mkdtemp(prefix="ma-convert-")   # planted bug: the folder is never removed
print("converted")
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51451972768: `report` passes. `leak` fails (`left=1`): the planted bug.

**Actual (lci, shared and --isolate):** the other way round. `report` fails with `cat: /tmp/bench-report.json: No such file or directory`, `leak` passes with `left=0`.

GitHub sets no `TMPDIR`, so `/tmp` and `tempfile.gettempdir()` / `os.tmpdir()` / `mktemp` are one folder, and workflows use the literal path for what a tool wrote there (for example `path: /tmp/pytest-of-runner` in upload-artifact).

**Design:** ADR 0030 gives each leg its own `TMPDIR` (#429) and says that a literal `/tmp` stays shared. It does not say that the two are now different folders, and no gap or warning says so in the run.

**Likely cause:** `internal/executor/local.go:tempEnv`. Possible fixes: a private `/tmp` in a mount namespace where the kernel allows it, or a warning (hint) when a `run:` script or a `path:` names `/tmp/` and files of the leg are in the private folder at its end.

**Repro**

```sh
git clone -q -b fx/ma-min-tmpliteral https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ma-min-tmpliteral
env -u TMPDIR lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves as GitHub in both jobs (it sets no `TMPDIR`).

## ma7. (main only) (low, Linux) The longer temp folder of a leg breaks Unix sockets: `OSError: AF_UNIX path too long` in a test that passes on GitHub (false red)

Minimal workflow (fixture `ma-min-socklen`):

```yaml
name: ma-min-socklen
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: python3 -m unittest -v test_control.py
```

`test_control.py`:

```python
import os
import socket
import tempfile
import unittest


class ControlSocketTest(unittest.TestCase):
    def test_two_clients_share_one_control_socket(self):
        with tempfile.TemporaryDirectory(prefix=self.id() + "-") as d:
            path = os.path.join(d, "control.sock")
            print("DIFF::len=%d" % len(path))
            with socket.socket(socket.AF_UNIX) as s:
                s.bind(path)
                s.listen()
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51451702835: green, `len=99`.

**Actual (lci, shared and --isolate, `TMPDIR` of the user not set):** `OSError: AF_UNIX path too long`, `len=118`.

A Unix socket path has at most 107 bytes. `TMPDIR` is `/tmp/lci-tmp-<random number>` in place of `/tmp`, about 19 more. Test names in a temp path (pytest `tmp_path`, `TemporaryDirectory(prefix=...)`) with a socket in it often come close to the limit.

**Likely cause:** `internal/executor/local.go` makes the per-leg temp folder (ADR 0030, #429) with `os.MkdirTemp` and the prefix `lci-tmp-`. A short name (`/tmp/l0` with a lock, as the `RUNNER_TEMP` slots have) would leave 104 of the 107 bytes. The same `TMPDIR` has another effect in the issue on literal `/tmp` paths.

**Repro**

```sh
git clone -q -b fx/ma-min-socklen https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ma-min-socklen
env -u TMPDIR lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 passes (`len=99`).

## ma8. `fromJSON()` of an object with thousands of keys takes quadratic time (12,000 keys: 49 s for one read, GitHub under 1 s), and `timeout-minutes` and Ctrl-C do not stop it

Minimal workflow (fixture `ma-min-bigjson`):

```yaml
name: ma-min-bigjson
on: push
jobs:
  coverage:
    runs-on: ubuntu-latest
    timeout-minutes: 2
    steps:
      - id: cov
        run: |      # one entry for each source file, as in coverage-summary.json
          python3 -c "import json; print('json=' + json.dumps({'src/file%d.ts' % i: {'pct': i % 101} for i in range(12000)}))" >> "$GITHUB_OUTPUT"
      - id: read
        timeout-minutes: 1
        run: echo "DIFF::pct=${{ fromJSON(steps.cov.outputs.json)['src/file100.ts'].pct }}"
      - if: always()
        run: echo "DIFF::read=${{ steps.read.outcome }}"
      - if: fromJSON(steps.cov.outputs.json)['src/file100.ts'].pct < 101
        run: echo "DIFF::gate=ok"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51455246362: green, each of these steps takes less than a second.

**Actual (lci):** the step `read` takes 49 s, the `if:` after it more than a minute, and the job ends as `cancelled` at its time limit (146 s in all, `timeout-minutes: 2`).

Time of one step with `${{ fromJSON(...).key }}`:

| keys | 1000 | 2000 | 4000 | 8000 |
|---|---|---|---|---|
| lci | 0.2 s | 0.8 s | 3.0 s | 10 s |

`toJSON(fromJSON(...))` and `fromJSON(...).*` take as long. An array of 8000 objects takes 0.1 s, so only the number of keys in one object counts. A map with one entry for each source file or package is a common step output. With 20,000 keys and `timeout-minutes: 1` for the job, lci still ran after 100 s and did not end within 25 s after SIGTERM; it needed SIGKILL.

**Likely cause:** `internal/expr/rewrite.go:readJSON` looks for each key with `slices.IndexFunc` in all keys before it, once for the exact key and once with `fold(q.key) == fold(p.key)`, which folds both again for each pair. A map from the key and from the folded key to the index does the same in linear time. The evaluation has no context, so a timeout or signal waits for its end.

**Repro**

```sh
git clone -q -b fx/ma-min-bigjson https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ma-min-bigjson
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 is slow too (the step fails at its `timeout-minutes: 1`), so this is not "(main only)".

## ma9. (main only) (low) A step with many outputs takes quadratic time: 20,000 `::set-output` lines run 87 s and hit `timeout-minutes: 1` (5b2d0a9: 9 s, GitHub: 6 s)

Minimal workflow (fixture `ma-min-manyout`):

```yaml
name: ma-min-manyout
on: push
jobs:
  setoutput:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - id: a
        timeout-minutes: 1
        run: |
          python3 -c "print('\n'.join('::set-output name=k%d::v%d' % (i, i) for i in range(20000)))"
      - run: echo "DIFF::last=${{ steps.a.outputs.k19999 }}"
  file:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - id: a
        run: |
          python3 -c "print('\n'.join('k%d=v%d' % (i, i) for i in range(20000)))" >> "$GITHUB_OUTPUT"
      - run: echo "DIFF::flast=${{ steps.a.outputs.k19999 }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51451971649: both jobs are green, 6 s and 2 s.

**Actual (lci):**

| outputs of one step | main e0abca6 | 5b2d0a9 |
|---|---|---|
| `::set-output`, 5,000 | 4.1 s | 0.4 s |
| `::set-output`, 10,000 | 20 s | 1.7 s |
| `::set-output`, 20,000 | 87 s, **failure** at the 1 minute limit | 8.6 s |
| `GITHUB_OUTPUT`, 10,000 | 6.8 s | 0.7 s |
| `GITHUB_OUTPUT`, 20,000 | 39 s | 3.4 s |

**Likely cause:** `internal/runner/output.go:setOutput` compares each new name with every name before it. `ordinal.Equal` (new since 5b2d0a9, which has `strings.EqualFold`) makes two new folded strings for each compare. An index by `ordinal.Fold(name)` for each step makes it linear; an ASCII path without allocation in `ordinal.Equal` helps all its users.

**Repro**

```sh
git clone -q -b fx/ma-min-manyout https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ma-min-manyout
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 passes.

## ma10. (low, Linux) `nohup lci run` gives the ignored SIGHUP to the steps: a bash `trap ... HUP` never runs and `kill -HUP` does not end a process (false red)

Minimal workflow (fixture `ma-min-nohup`):

```yaml
name: ma-min-nohup
on: push
jobs:
  reload:
    runs-on: ubuntu-latest
    steps:
      - run: |
          cat > server.sh <<'S'
          trap 'echo reloaded >> state.txt' HUP
          for i in 1 2 3 4 5 6; do sleep 0.5; done
          S
          bash server.sh & sleep 1; kill -HUP $!; wait $! || true
          echo "DIFF::state=$(cat state.txt)"
          grep -q reloaded state.txt
      - if: always()
        shell: python3 {0}
        run: |
          import signal
          print('DIFF::hup=%s' % (signal.getsignal(signal.SIGHUP) == signal.SIG_IGN))
      - if: always()
        run: |
          rc=0; sh -c 'kill -HUP $$; echo "DIFF::survived=yes"' || rc=$?
          echo "DIFF::rc=$rc"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51451693778: green, `state=reloaded`, `hup=False`, `rc=129`.

**Actual (`nohup lci run`):** `reload` fails: `state=` (empty), `hup=True`, `survived=yes`, `rc=0`. Without `nohup` the same clone is green.

A signal that is ignored when bash starts cannot be trapped, and children inherit it. `nohup lci run --json > out.json &` is a usual way to start a long run in the background. SIGINT and SIGQUIT are right: when a script starts `lci run &`, lci sets them back for the steps.

**Likely cause:** `internal/executor/spawn_unix.go:spawnMain` keeps "the dispositions that the helper got as ignored". The runner starts a step with only SIGPIPE ignored. The helper can take SIGHUP with `signal.Notify` also when it is ignored: Go then gives its child the default action.

**Repro**

```sh
git clone -q -b fx/ma-min-nohup https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ma-min-nohup
lci run --json --no-cache            # ok: true
nohup lci run --json --no-cache      # ok: false
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## ma11. (low) The outputs of all jobs of a run are limited to 52,428,800 bytes on GitHub ("Job outputs would exceed run limit"); lci has no such limit and passes (false green)

Minimal workflow (fixture `ma-runout`; 60 such jobs, `j0` to `j59`, and a job `last` that needs them):

```yaml
name: ma-runout
on: push
jobs:
  j0:
    runs-on: ubuntu-latest
    outputs: { v: '${{ steps.a.outputs.v }}' }
    steps:
      - { id: a, run: 'echo "v=$(head -c 500000 /dev/zero | tr "\0" a)" >> "$GITHUB_OUTPUT"' }
  # j1 to j59: the same
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51451980491: each job is under the limit of one job (1,048,576 bytes; 500,000 characters count as 1,000,000 bytes). 52 jobs pass. The 8 jobs that end last fail with

`Job outputs would exceed run limit of 52,428,800 bytes`

**Actual (lci):** all 61 jobs pass.

**Likely cause:** `internal/runner/leg.go` checks only the limit of one job (#137). The count of that check, added up over the jobs of one workflow run, gives the limit of the run. Which jobs fail depends on their order, so the count goes up when a job ends.

**Repro**

```sh
git clone -q -b fx/ma-runout https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ma-runout
lci run --json --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 passes too, so this is not "(main only)".

## Facts measured on GitHub (ubuntu-latest)

| fact | GitHub | lci |
|---|---|---|
| run, composite, node main and post, background step: SigBlk, umask, nice, oom_score_adj, no_new_privs | 0, 0022, 0, 500, 0 | same |
| the same steps: SigIgn | SIGPIPE only (node children: none) | same; under `nohup` also SIGHUP (ma10) |
| the same steps: stdin, stdout, stderr | three blocking pipes, stdin at its end | same |
| the same steps: controlling terminal, group or session leader | none, no, no | same |
| docker:// step: signals, stdin, umask, leader | none ignored, /dev/null, 0022, leader of session and group | same |
| extra descriptors in host steps | 142 and 145 (from the runner) | none |
| ulimit -n / -u / -s / -c / -l | 65536 / 58121 / 16384 / unlimited / 8192 | of the host |
| TMPDIR, TERM, LANG | unset, dumb, C.UTF-8 | per leg; TERM and LANG of the host |
| core_pattern, cgroup | systemd-coredump, `/system.slice/hosted-compute-agent.service` | of the host |
| RUNNER_TRACKING_ID and CI below `sudo` | removed | removed by sudo too |
| `sudo sleep &`: real uid of sudo | runner, so `kill %1` works | - |
| tmux, screen, ssh-agent, gpg-agent, Xvfb / redis-server | on the image / not there | of the host |
| one environment string of 140,000 bytes | node actions do not start | shims run (ma1) |
| outputs of all jobs in a run | 52,428,800 bytes | no limit (ma11) |
| 20,000 `::set-output` / GITHUB_OUTPUT lines in a step | 6 s / 2 s | 87 s / 39 s (ma9) |
| one stdout line of 3,000,000 bytes in a job container | the step does not end (over 15 minutes; YU saw this for 600 KiB) | passes |
| one stdout line of 300,000 bytes from a node action | passes | passes |
| a job that needs 52 jobs with 1 MB of outputs each | still in progress when this was written | passes |

## Big data in lci by hand (no GitHub run)

1,000,000 lines with two matchers 8 s (old 1 s); one line of 50 MB 0.3 s; `password=` and `Bearer ` with 8 MB 0.1 s; 100,000 warnings 2 s;
1,000,000 `\r` updates 1 s; 10,000 variables in GITHUB_ENV 0.3 s per later step; 5,000 masks and 20,000 lines 3 s (old 0.7 s). Peak memory of lci below 190 MB.

## Fixtures

| fixture | GitHub run | lci |
|---|---|---|
| ma-min-bigenv | https://github.com/sankalphs/lci-difftest/actions/runs/51451685710 | ma1 |
| ma-min-nodeopts | https://github.com/sankalphs/lci-difftest/actions/runs/51455232016 | ma2 |
| ma-min-tmux | https://github.com/sankalphs/lci-difftest/actions/runs/51455339669 | ma3; container only |
| ma-min-sshagent | https://github.com/sankalphs/lci-difftest/actions/runs/51451989923 | ma4; container only |
| ma-min-sudosrv | https://github.com/sankalphs/lci-difftest/actions/runs/51451998796 | ma5; container only, never on a host |
| ma-min-tmpliteral | https://github.com/sankalphs/lci-difftest/actions/runs/51451972768 | ma6 |
| ma-min-socklen | https://github.com/sankalphs/lci-difftest/actions/runs/51451702835 | ma7; compare with TMPDIR not set |
| ma-min-bigjson | https://github.com/sankalphs/lci-difftest/actions/runs/51455246362 | ma8 |
| ma-min-manyout | https://github.com/sankalphs/lci-difftest/actions/runs/51451971649 | ma9; by hand |
| ma-min-nohup | https://github.com/sankalphs/lci-difftest/actions/runs/51451693778 | MATCH; ma10 under `nohup` |
| ma-runout | https://github.com/sankalphs/lci-difftest/actions/runs/51451980491 | ma11; by hand; do not publish again (60 jobs, `last` hangs) |
| ma-probe | https://github.com/sankalphs/lci-difftest/actions/runs/51451981691 | host and docker:// jobs match; do not publish again (job `ctr` hangs GitHub) |
| ma-probe2 | https://github.com/sankalphs/lci-difftest/actions/runs/51452006349 | GitHub only (sudo) |
| ma-probe3 | https://github.com/sankalphs/lci-difftest/actions/runs/51455239587 | job container: match, except stdin (/dev/null, GitHub a pipe: #1005) and umask 0000 (Docker daemon of the test host); 64 MB memory limit gives 137, a listener lives to the next step, closed stdout fails, SIGPIPE 141 on both |

## Not verified

- ma3: lci started inside tmux. ma4 as root. ma5 with other sudo versions, `sudo -u`, or daemons that leave the group.
- `/proc/self/cgroup`, capabilities and supplementary groups were not compared.
- A step or matrix output near 1 MB as `matrix:`; step summaries over 1 MiB (known to abort on both).

## Filing (orchestrator)
- ma1 #1205, ma2 #1206, ma3 #1207, ma4 #1208, ma5 #1209, ma6 #1210, ma7 #1211, ma8 #1212, ma9 #1213, ma10 #1214, ma11 #1215.
- All were repeated on e0abca6; ma1, ma2, ma4, ma5, ma6, ma7, ma9, ma10 also on 5b2d0a9. ma4 and ma5 ran as a normal user in throwaway containers. ma10: call `nohup lci run` directly, a `timeout` between them resets SIGHUP and hides it. The key counts of ma8 other than 12,000 were not repeated.
- GitHub runs 51451981691 (ma-probe) and 51451980491 (ma-runout) hang in one job until GitHub's 6 hour limit; do not publish them again.
