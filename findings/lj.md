# LJ: programs that meet a desktop session (Linux only)

lci main e0abca6 against GitHub, 2026-12-24. "Old" is 5b2d0a9. Issues: `issues-lj.json` (lj1, lj2), comments: `lj_c<issue>.md`. Both are made by `lj_mk.py`.

**Main result:** from a plain shell lci gives the GitHub result for all 56 compared steps. In a desktop session 27 of 56 differ: 22 of the 33 failing steps pass, and 5 correct ones fail. lci gives no warning and no gap for it, and `lci doctor` does not name the display or the bus. `--isolate` and `--hosted` do not change this. Old and new lci behave the same.

## Findings

| key | title (short) | GitHub run | fixture | old |
|---|---|---|---|---|
| lj1 | Session variables reach the steps: a correct `xvfb-run` test opens its window on the Wayland desktop and fails; the login keyring is read (token in the log) and written | https://github.com/sankalphs/lci-difftest/actions/runs/51542913562 | lj-min-session | same |
| lj2 | A program started by the session bus is not a child of lci: it lives after the run, and the next job tests the old version (false green) | https://github.com/sankalphs/lci-difftest/actions/runs/51541141454 | lj-min-bus | same |

Comment candidates (the issue covers the root cause already):

| issue | content | GitHub run | fixture |
|---|---|---|---|
| #1098 | `DISPLAY`: table by library, both directions, also `--hosted` | https://github.com/sankalphs/lci-difftest/actions/runs/51542913562 | lj-min-session |
| #1097 | X display number `:99` in place of a port: parallel legs, or an X server of the user | https://github.com/sankalphs/lci-difftest/actions/runs/51541151309 | lj-min-display |
| #1193 | single-instance lock below `~/.config`; correction: GitHub sets `XDG_CONFIG_HOME` | https://github.com/sankalphs/lci-difftest/actions/runs/51542461438 | lj-min-instance |
| #1338 | `GIT_ASKPASS` of an editor terminal gives the login; an `SSH_ASKPASS` window blocks the step | https://github.com/sankalphs/lci-difftest/actions/runs/51507678695 | ms-min-nopersist |

## Codebase x step x session (`--isolate`, e0abca6)

Session "X11": `DISPLAY` alone for lj-py, lj-java and lj-native; `DISPLAY`, `XDG_*` and the bus, without `WAYLAND_DISPLAY`, for lj-electron and lj-web. "Full": X11, Wayland compositor, session bus, keyring, notifications, `BROWSER`. Bold = differs from GitHub, "-" = not run.

| codebase | step | GitHub | lci, plain shell | lci, X11 | lci, full |
|---|---|---|---|---|---|
| lj-py | core | pass | pass | pass | pass |
| lj-py | TkDisplay | FAIL | FAIL | **pass** | **pass** |
| lj-py | TkFallback | FAIL | FAIL | **pass** | **pass** |
| lj-py | PlotShow | pass | pass | **FAIL** | **FAIL** |
| lj-py | PlotBackend | pass | pass | **FAIL** | **FAIL** |
| lj-py | PlotInteractive | FAIL | FAIL | FAIL | FAIL |
| lj-py | QtPlatform | FAIL | FAIL | FAIL | FAIL |
| lj-py | QtClipboard | FAIL | FAIL | FAIL | FAIL |
| lj-py | GameDisplay | FAIL | FAIL | **pass** | **pass** |
| lj-py | GameSound | FAIL | FAIL | FAIL | FAIL |
| lj-py | KeyringMissing | FAIL | FAIL | FAIL | **pass** |
| lj-py | NotLoggedIn | pass | pass | pass | **FAIL** |
| lj-py | Browser | FAIL | FAIL | **pass** | **pass** |
| lj-py | Screenshot | FAIL | FAIL | **pass** | **pass** |
| lj-py | Notify | FAIL | FAIL | FAIL | **pass** |
| lj-java | core | pass | pass | pass | pass |
| lj-java | window with xvfb-run (correct) | pass | pass | pass | pass |
| lj-java | window | FAIL | FAIL | **pass** | **pass** |
| lj-java | headlessBranch | FAIL | FAIL | **pass** | **pass** |
| lj-java | isHeadless | pass | pass | **FAIL** | **FAIL** |
| lj-java | robot | FAIL | FAIL | **pass** | **pass** |
| lj-java | clipboard | FAIL | FAIL | **pass** | **pass** |
| lj-java | javafx | FAIL | FAIL | **pass** | **pass** |
| lj-native | Run go test -count=1 -run 'TestTitle' ./... | pass | pass | pass | pass |
| lj-native | TestX11 with xvfb-run (correct) | pass | pass | pass | pass |
| lj-native | TestKeyring | FAIL | FAIL | FAIL | **pass** |
| lj-native | TestLoggedOut (correct) | pass | pass | pass | **FAIL** |
| lj-native | TestNotify | FAIL | FAIL | FAIL | **pass** |
| lj-native | TestX11 | FAIL | FAIL | **pass** | **pass** |
| lj-native | Run cargo test -q --test core | pass | pass | - | pass |
| lj-native | clipboard with xvfb-run (correct) | pass | pass | - | pass |
| lj-native | window with xvfb-run (correct) | FAIL | FAIL | - | FAIL |
| lj-native | clipboard | FAIL | FAIL | - | **pass** |
| lj-native | window | FAIL | FAIL | - | FAIL |
| lj-electron | Run npm test | pass | pass | pass | pass |
| lj-electron | smoke with xvfb-run (correct) | pass | pass | pass | pass |
| lj-electron | smoke without xvfb-run | FAIL | FAIL | **pass** | **pass** |
| lj-electron | clipboard with xvfb-run (correct) | pass | pass | pass | pass |
| lj-electron | needs a keyring | FAIL | FAIL | FAIL | FAIL |
| lj-electron | needs notifications | FAIL | FAIL | FAIL | FAIL |
| lj-electron | opens a browser | pass | pass | pass | pass |
| lj-electron | single instance, broken page | FAIL | FAIL | FAIL | FAIL |
| lj-electron | sandbox | FAIL | FAIL | FAIL | FAIL |
| lj-web | playwright headless | pass | pass | pass | pass |
| lj-web | playwright headed, xvfb-run (correct) | pass | pass | pass | pass |
| lj-web | playwright headed | FAIL | FAIL | **pass** | **pass** |
| lj-web | puppeteer headless | pass | pass | pass | pass |
| lj-web | puppeteer headed, xvfb-run (correct) | pass | pass | pass | pass |
| lj-web | puppeteer headed | FAIL | FAIL | **pass** | **pass** |
| lj-web | vitest headless | pass | pass | pass | pass |
| lj-web | vitest headed | FAIL | FAIL | **pass** | **pass** |
| lj-web | google-chrome opens the report | FAIL | FAIL | **pass** | **pass** |
| lj-dev | jest with jsdom | pass | pass | - | pass |
| lj-dev | dev server with open (correct) | pass | pass | - | pass |
| lj-dev | open the report | FAIL | FAIL | - | FAIL |
| lj-dev | clipboard | FAIL | FAIL | - | **pass** |

GitHub runs: lj-py https://github.com/sankalphs/lci-difftest/actions/runs/51538935943, lj-java https://github.com/sankalphs/lci-difftest/actions/runs/51539612646, lj-native https://github.com/sankalphs/lci-difftest/actions/runs/51539620957, lj-electron https://github.com/sankalphs/lci-difftest/actions/runs/51540327991, lj-web https://github.com/sankalphs/lci-difftest/actions/runs/51539263293, lj-dev https://github.com/sankalphs/lci-difftest/actions/runs/51542961878, lj-bus https://github.com/sankalphs/lci-difftest/actions/runs/51539627620, lj-x https://github.com/sankalphs/lci-difftest/actions/runs/51539635277, lj-probe https://github.com/sankalphs/lci-difftest/actions/runs/51538929139.

Modes: lj-py was run in all three modes (plain and full: the same results in each), the other rows only with `--isolate`. The minimal fixtures were run in all three modes on both versions, except lj-min-instance (`--isolate` and `--hosted` with the open program; on the old version `--parallel 2` only with `--isolate`).

## By variable

| variable | effect |
|---|---|
| `DISPLAY` | 16 false greens and 3 false reds of the table (lj-electron and lj-web with the whole X11 session) |
| `DBUS_SESSION_BUS_ADDRESS` | keyring and notifications work (false green), "not logged in" fails (false red), CI password stored in the keyring of the user |
| `XDG_SESSION_TYPE=wayland` with `XDG_RUNTIME_DIR` | Chrome and Electron use the desktop and not the display of `xvfb-run`. `WAYLAND_DISPLAY` alone, without `XDG_SESSION_TYPE`, changed nothing for Chrome |
| `XDG_RUNTIME_DIR` alone | as on GitHub for lj-py |
| `BROWSER` | the tab opens on the desktop (`vite --open`, `webbrowser`) |
| `GIT_ASKPASS`, `SSH_ASKPASS` | login of the user; or a window that waits |
| fonts | not compared: "This machine" is a documented limit |

## Matches

- One leg after the other with a fixed `Xvfb :99 &`: as on GitHub. lci stops background GUI programs (Xvfb, Electron) at the end of the leg.
- `--parallel 2 --hosted` runs the legs one after the other, so the display number is not shared.
- `xvfb-run -a` in parallel legs; headless Chrome while the user has Chrome open; jest with jsdom; the Chromium sandbox failure; missing Qt libraries and missing audio fail on both sides.
- In lj-web and lj-electron the correct `xvfb-run` steps pass in the Wayland session too, as they do not look at the X display; their windows still open on the desktop.

## Not verified

- A real GNOME or KDE session, a real login keyring, VS Code itself: a small stand-in was used (Xvfb, dbus-daemon, a Secret Service and a compositor that only log).
- Playwright browser downloads and Cypress (their hosts are refused here; Playwright ran with the installed Chrome). .NET Avalonia (SDK host refused).
- Not built for lack of time: Storybook, Expo and React Native, Tauri, OpenGL, ffmpeg.
- `systemctl --user` and `systemd-run --user` in lci: no systemd user manager here. On GitHub `systemd-run --user` works (lj-bus, job `unit`).
- lci run by a normal user: all runs were as root.
- winit: the `window` steps of lj-native fail on both sides because a library is missing, so they test nothing.

## Notes

- PID 1 of the test container collects dead processes only every 2 seconds. This made a second `Xvfb :99` fail in sequential legs. It is not an lci bug; the runs used a subreaper that collects at once.
- Slips: some fixtures were published more than once (lj-min-session four times; lj-electron and lj-dev twice). The first lj-dev version had a YAML error, so its GitHub run has no jobs. The runs named above are the last ones.
- One run (lj-electron, full session) used the shared `RUSTUP_HOME` of the machine. Its `settings.toml` changed during the run, and lci put the older content back at the end (ADR 0144). This can have undone a change by another child; later runs used a private `RUSTUP_HOME`.

## Filing (orchestrator)
- #1434-#1435 (lj1 #1434, lj2 #1435). Comments #1097, #1098, #1193, #1338. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones in a short folder. A first try below a TMPDIR of 62 characters failed for Chrome on main (#1211 has it as a comment). #1097: a sleep was added before the second Xvfb.
