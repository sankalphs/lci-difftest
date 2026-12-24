"""Writes findings/issues-lj.json and findings/lj_c<issue>.md; with an argument also one repro script per text into that folder."""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__))
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
V = '\nFound by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.\n'
def clone(fx, d='r'): return f'''git clone -q --single-branch -b fx/{fx} https://github.com/sankalphs/lci-difftest.git {d} && cd {d}
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}
'''
ISS, COM = [], {}

ISS.append(dict(key='lj1', fx='lj-min-session', label='bug',
title='(Linux) The desktop session of the user reaches the steps, also with --isolate and --hosted: on Wayland a correct `xvfb-run` test opens its window on the desktop and fails; a step reads the login keyring and prints the token (false red, false green)',
body='''Minimal workflow (fixture `lj-min-session`):

```yaml
name: lj-min-session
on: push
jobs:
  ui:                          # correct: Chrome opens its window on the display of xvfb-run
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: xvfb-run -a bash ui-test.sh       # starts Chrome, then counts the windows of the X display
  whoami:                      # correct: nobody is logged in on a runner
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: { python-version: '3.14' }
      - run: pip install -q keyring==25.7.0
      - run: test "$(python whoami.py | tee /dev/stderr)" = "not logged in"
  token:                       # planted bug: there is no keyring on a runner
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-python@v6
        with: { python-version: '3.14' }
      - run: pip install -q keyring==25.7.0
      - run: python -c 'import keyring; keyring.set_password("acme-ci", "ci", "x")'
```

`whoami.py` prints `logged in with <token>` when the keyring has the login `acme-cli` / `dev`, else `not logged in`. (The fixture has two more jobs, `plot` and `report`, for `DISPLAY`, which is known from #1098.)

**Expected (GitHub):** ''' + RUN + '''51542913562: `ui` and `whoami` pass, `token` fails (`No recommended backend was available`). lci from a plain shell gives the same in the default mode, with `--isolate` and with `--hosted`.

**Actual (lci, started in a desktop session; the same in all three modes):**

| job | GitHub | X11 session | Wayland session | variable |
|---|---|---|---|---|
| `ui` | success | success | **failure**: `windows on the display: 0` | @WLVAR@ |
| `whoami` | success | **failure** | **failure** | `DBUS_SESSION_BUS_ADDRESS` |
| `token` | failure | **success** | **success** | `DBUS_SESSION_BUS_ADDRESS` |

`warnings` and `gaps` are empty, and `lci doctor` says nothing.

1. **A correct workflow fails.** `xvfb-run` sets `DISPLAY`, but Chrome, Electron and others choose Wayland when the session has it. The window opens in the session of the user (the test compositor logs `chrome opened a window "the report - Google Chrome for Testing"`) and not on the virtual display. A test that takes a picture of the display, uses `xdotool` or needs the screen size of `xvfb-run -s` sees nothing, and windows jump up on the desktop while lci runs. In the larger fixtures the headed Playwright and Puppeteer steps and the Electron smoke tests, all with `xvfb-run -a`, also opened their windows on the compositor of the session.
2. **A secret of the user gets into the log.** `whoami` prints the token from the login keyring of the user. It is not a secret of the run, so nothing masks it: it is in the step log and in `result.failures[].tail`, which an agent reads. The same with a Go program (go-keyring) in `lj-native`.
3. **The run writes to the keyring of the user.** `token` stores the CI password in the login keyring, where it stays. The headed Chrome of `ui` stores its own key there too. Desktop notifications (Go beeep) and `xdg-open` style calls (Python `webbrowser`) also reach the desktop: a run opens tabs and shows notifications.

**Design:** ADR 0032 gives the host environment to the steps. #1098 asks for a warning about variables that a user exports for a reason, such as `DATABASE_URL`. These here are set by the login of the user in each terminal of a desktop, no job can want them, and `--hosted`, "closest to `ubuntu-latest`", passes them too. So lci could drop them, unless the workflow sets them.

What a hosted runner has (probe ''' + RUN + '''51538929139, ubuntu-latest): `DISPLAY`, `WAYLAND_DISPLAY`, `XAUTHORITY`, `DBUS_SESSION_BUS_ADDRESS`, `XDG_SESSION_TYPE`, `XDG_CURRENT_DESKTOP`, `SSH_AUTH_SOCK`, `BROWSER`, `GTK_MODULES` and `QT_QPA_PLATFORM` are not set. `XDG_RUNTIME_DIR=/run/user/1001` is set, and there is an empty session bus in it (`/run/user/1001/bus`), so programs that use a bus do work there. `XDG_CONFIG_HOME` is `~runner/.config`.

**Possible fix:** `internal/runner/step.go:processEnv` starts from `internal/executor/local.go:Environ()`, which changes only the temp variables and PSModulePath. Drop the list above there. A drop of `WAYLAND_DISPLAY` alone does not help: with `XDG_SESSION_TYPE=wayland` and without `WAYLAND_DISPLAY`, Chrome still found the compositor at `$XDG_RUNTIME_DIR/wayland-0`. Libraries find the bus of the user in the same folder (`$XDG_RUNTIME_DIR/bus`), so the leg needs a private `XDG_RUNTIME_DIR`. The smaller change is a warning that names the session variables.

**Repro.** The fixture has `desktop/session.sh`, which runs a command in a small desktop session (Xvfb, a session bus, a keyring in memory with one dummy login; with `wayland` also a compositor that prints the windows it gets). In a real desktop session leave it out.

```sh
''' + clone('lj-min-session') + '''lci run --json --no-cache --isolate; echo "exit $?"                                    # token fails, as on GitHub (and report)
bash desktop/session.sh wayland lci run --json --no-cache --isolate; echo "exit $?"     # ui and whoami fail, token passes
bash desktop/session.sh x11 lci run --json --no-cache --hosted --job token; echo "exit $?"      # exit 0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". Tested with the small session above, not with GNOME or KDE.
''' + V))

ISS.append(dict(key='lj2', fx='lj-min-bus', label='bug',
title='(Linux) A program that a step starts through the session bus (D-Bus activation) is not a child of lci: it lives after the job and after the run, and the next job tests the old version (false green), also with --isolate and --hosted',
body='''Minimal workflow (fixture `lj-min-bus`), the test of a small session service:

```yaml
name: lj-min-bus
on: push
jobs:
  v1:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: { python-version: '3.14' }
      - run: pip install -q jeepney==0.9.0
      - run: sh install.sh 1        # writes ~/.local/share/dbus-1/services/org.example.Clock.service
      - run: gdbus call --session --dest org.example.Clock --object-path / --method org.example.Clock.Version
  v2:                               # planted bug: version 2 of the service does not start
    needs: v1
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: { python-version: '3.14' }
      - run: pip install -q jeepney==0.9.0
      - run: sh install.sh 2
      - run: gdbus call --session --dest org.example.Clock --object-path / --method org.example.Clock.Version
```

**Expected (GitHub):** ''' + RUN + '''51541141454: `v1` passes. `v2` fails: the bus starts the program at the first call, and it stops (`Process org.example.Clock exited with status 1`). A hosted runner has a session bus of its user (`/run/user/1001/bus`), so this kind of test works there without extra steps.

**Actual (lci in a session with a bus, default mode, `--isolate` and `--hosted`):** `v2` passes, exit 0, and prints `('1',)`: the answer of the program that `v1` started. The process is still there after `lci run`, and it answers in the next run too. `warnings` and `gaps` are empty.

The two jobs stand for two commits: the developer breaks the service, runs lci again, and the end-to-end test talks to the service of the run before.

**Likely cause:** `internal/proctree/tracked_linux.go:KillTracked` finds the processes of a leg by `RUNNER_TRACKING_ID` in their environment. The bus daemon of the user starts the program, so it has the environment of the login session and no such variable, and it was never a descendant of the step. A child subreaper, as proposed for #1093 and #1208, does not find it either.

The same should hold for `systemctl --user start` and `systemd-run --user`, which work on GitHub too (''' + RUN + '''51539627620, job `unit`); this was not tested with lci, because the test machine has no systemd user manager.

**Possible fix:** a session bus for each leg: start `dbus-daemon --session` for the leg when the machine has it, set `DBUS_SESSION_BUS_ADDRESS`, and stop it with the leg. The programs that it starts then have the tracking variable, as it is in the environment of the daemon. This would also keep the login keyring of the user away from the steps (the new issue about the desktop session), and it gives a bus to runs without a session (ssh, cron, container): there `v1` fails today although it passes on GitHub. The smaller change is a warning when a leg used the bus of the user.

**Repro** (in a desktop session `dbus-run-session` is not needed)

```sh
export HOME=$(mktemp -d); export XDG_DATA_HOME=$HOME/.local/share      # keeps the test service out of your home folder
git config --global user.name me; git config --global user.email me@example.invalid
mkdir -p "$XDG_DATA_HOME/dbus-1/services"
''' + clone('lj-min-bus') + '''cat > ../t.sh <<'E'
lci run --json --no-cache $1; echo "exit $?"      # exit 0; GitHub: v2 fails
gdbus call --session --dest org.example.Clock --object-path / --method org.example.Clock.Version      # ('1',): still there after the run
E
dbus-run-session -- bash ../t.sh --isolate      # the same with --hosted, and without a flag
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".
''' + V))

COM[1098] = '''More evidence for the `DISPLAY` part, now also with `--hosted` (it was open in the text above), and in both directions. `DISPLAY` was set to an Xvfb of the user; GitHub has none. (For Electron, the browsers and arboard the other variables of an X11 session were set too.) The table is from `--isolate`; the Python fixture and the minimal fixture gave the same in the default mode and with `--hosted`.

| program | planted bug or correct step | GitHub | lci, plain shell | lci with `DISPLAY` |
|---|---|---|---|---|
| Java (`GraphicsEnvironment.isHeadless()`), Python Tk | the branch for "no display" crashes | failure | failure | **success** |
| Tk, Swing, `java.awt.Robot`, Swing clipboard, JavaFX, pygame, Pillow `ImageGrab`, Go xgb, Rust arboard | `xvfb-run` is forgotten | failure | failure | **success** |
| Electron, Playwright `headless: false`, Puppeteer `headless: false`, Vitest browser mode, `google-chrome` | `xvfb-run` is forgotten | failure | failure | **success** |
| Python `webbrowser.open()` returns true | no browser | failure | failure | **success** |
| matplotlib: a left `plt.show()` | correct (no effect without a display) | success | success | **failure**: the window waits for the user until the timeout |
| `matplotlib.get_backend() == "agg"`, `isHeadless()` is true | correct | success | success | **failure** |

Runs on GitHub: Python ''' + RUN + '''51538935943, Java ''' + RUN + '''51539612646, browsers ''' + RUN + '''51539263293, Electron ''' + RUN + '''51540327991, Go and Rust ''' + RUN + '''51539620957, minimal ''' + RUN + '''51542913562.

Seen from the user: in an X11 session the whole workflow of the browser fixture (`lj-web`) is green (exit 0) with four planted bugs. From an ssh shell on the same machine it is red. `warnings` and `gaps` are empty, and `lci doctor` does not name the display. Each such run also opens windows on the desktop, and `ImageGrab` takes a picture of the real screen, which a later upload step would store as an artifact.

```sh
''' + clone('lj-min-session') + '''lci run --json --no-cache --hosted --job report,plot; echo "exit $?"      # exit 1: report fails, plot passes, as on GitHub
Xvfb :61 & sleep 2
DISPLAY=:61 lci run --json --no-cache --hosted --job report,plot; echo "exit $?"      # report passes, plot fails after 30 s
kill %1
```

lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same. The other variables of a desktop session (Wayland, session bus) are in a separate issue, because no job can want them.
'''

COM[1097] = '''The same with X display numbers in place of ports: `Xvfb :99 &` with `DISPLAY: ':99'` in a job, a usual pattern in workflows (fixture `lj-min-display`; `win.py` opens a window and counts the windows of the display).

| state of the machine | `ui (4)` | `ui (8)` | `noserver` (planted: no Xvfb) |
|---|---|---|---|
| GitHub (''' + RUN + '''51541151309) | success | success | failure |
| lci, one leg after the other | success | success | failure |
| lci `--parallel 2`, default mode and `--isolate` | **failure**: two windows on its display | success on the display of the other leg, or **failure** when that leg ends first | failure |
| lci `--parallel 2 --hosted` (the legs run one after the other) | success | success | failure |
| an X server of the user on `:99` (Xvfb, VNC) | success, on the display of the user | success, on the display of the user | **success** |

The second `Xvfb` stops with `Server is already active for display 99`, but it is in the background, so the step goes on with the display of the other leg. `xvfb-run` without `-a` fails in parallel legs with `Xvfb failed to start` (fixture `lj-x`, ''' + RUN + '''51539635277); with `-a` it takes a free number. `warnings` is empty. A check for used ports could look at `/tmp/.X11-unix/X<n>` for a display number that the workflow names.

```sh
''' + clone('lj-min-display') + '''lci run --json --no-cache --isolate --parallel 2; echo "exit $?"      # ui (4) fails
Xvfb :99 & sleep 2
lci run --json --no-cache --isolate --job noserver; echo "exit $?"      # exit 0
kill %1
```

lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same.
'''

COM[1193] = '''Two more ways in which the home folder of the user decides the result of an end-to-end test.

**1. A single-instance lock.** Desktop programs keep a lock in their folder below `~/.config` (Electron `requestSingleInstanceLock()`), and a second start hands over to the open window and ends with exit code 0. Fixture `lj-min-instance`: a small Electron program with a matrix of two smoke tests; the page `help` has a planted bug.

| state | `smoke (start)` | `smoke (help)` |
|---|---|---|
| GitHub (''' + RUN + '''51542461438) | success | failure |
| lci, one leg after the other | success | failure |
| lci `--isolate --parallel 2`, when `start` opens first (5 of 8 runs) | success | **success** (tests nothing) |
| the user has the program open, `--isolate` and `--hosted` | success (tests nothing) | **success** (tests nothing) |

In the wrong cases the log has only `the app is open already: show its window`. The developer of a desktop program often has it open while lci runs, and the test then also touches their window and their data. `warnings` and `gaps` are empty.

**2. The login keyring.** Programs that keep the token in the Secret Service (`keyring`, go-keyring, libsecret) find it again after a run with a new HOME too, because it is not in a file but behind the session bus. See the new issue about the desktop session.

One correction to the text above: hosted runners do set `XDG_CONFIG_HOME` (to `~runner/.config`; ''' + RUN + '''51538929139). `XDG_DATA_HOME` and `XDG_CACHE_HOME` are not set. With a private `XDG_CONFIG_HOME` for the run and the program open, `smoke (help)` fails as on GitHub.

```sh
export HOME=$(mktemp -d)      # keep it out of your own home folder
git config --global user.name me; git config --global user.email me@example.invalid
''' + clone('lj-min-instance') + '''lci run --json --no-cache --isolate; echo "exit $?"      # exit 1: smoke (help) fails
lci run --json --no-cache --isolate --parallel 2; echo "exit $?"      # exit 0 when `start` opened first, else 1
npm install --no-audit --no-fund && node node_modules/electron/install.js
xvfb-run -a npx electron --no-sandbox . start & sleep 6      # the program of the user, open
lci run --json --no-cache --isolate; echo "exit $?"      # exit 0
kill $(cat /proc/$!/task/$!/children)
```

lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same.
'''

COM[1338] = '''One more source of the login, which a check of the credential helpers does not see: `GIT_ASKPASS`. The terminal of VS Code sets it (`git.terminalAuthentication`, on by default), and its program answers with the GitHub login of the editor. With fixture `ms-min-nopersist`, job `login` (fails on GitHub, ''' + RUN + '''51507678695), and a stand-in program that prints dummy values:

| exported by the terminal or the desktop | default, `--isolate`, `--hosted` |
|---|---|
| nothing | failure, as on GitHub |
| `GIT_ASKPASS=<program that answers>` | **success**, no gap, no warning |
| `SSH_ASKPASS=<program that opens a window>` (`ksshaskpass`, `gnome-ssh-askpass`; some desktops set it) | the step waits for the window until its timeout (6 hours by default); GitHub fails at once with `could not read Username` |

The last row was measured with `--isolate` only, with a program that waits, until lci was stopped after 40 seconds.

```sh
''' + clone('ms-min-nopersist') + '''printf '#!/bin/sh\\necho dummy\\n' > ../askpass && chmod +x ../askpass
lci run --json --no-cache --isolate --job login; echo "exit $?"      # exit 1
GIT_ASKPASS=$PWD/../askpass lci run --json --no-cache --isolate --job login; echo "exit $?"      # exit 0, also with --hosted
```

A hosted runner has neither variable. lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same. VS Code itself was not used.
'''
SUB = {'WLVAR': '`XDG_SESSION_TYPE=wayland`; the socket is found through `XDG_RUNTIME_DIR`'}
def sub(t): return re.sub(r'@(\w+)@', lambda m: SUB[m[1]], t)
for x in ISS:
    x['title'], x['body'] = sub(x['title']), sub(x['body'])
    assert len(x['title']) <= 256, (x['key'], len(x['title']))
json.dump(ISS, open(os.path.join(H, 'issues-lj.json'), 'w'), indent=1, ensure_ascii=False)
for n, t in COM.items(): open(os.path.join(H, f'lj_c{n}.md'), 'w').write(sub(t))
if len(sys.argv) > 1:
    for n, t in [(x['key'], x['body']) for x in ISS] + [(f'c{n}', sub(t)) for n, t in COM.items()]:
        open(os.path.join(sys.argv[1], n + '.sh'), 'w').write(''.join(re.findall(r'```sh\n(.*?)```', t, re.S)))
