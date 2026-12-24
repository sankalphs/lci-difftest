# AJ: front-end tools, desktop apps and service emulators

lci main 0816af9d on one Linux host (Ubuntu 24.04), 2026-12-24; each repro block also with e0abca6 and 5b2d0a9. Linux only, no timing claims.
`aj_drv.py` runs a fixture in a new clone per mode and compares it with GitHub, `aj_repro.py` runs the repro blocks as written, `aj_mk.py`
writes the issue and comment texts. `RUN<id>` = https://github.com/sankalphs/lci-difftest/actions/runs/<id>
All runs were made in a private mount namespace with the scratch folder at a short path, because Chrome needs a short TMPDIR (#1211).

## Issues (`issues-aj.json`)

| key | short | fixture | GitHub |
|---|---|---|---|
| aj1 | A test CA that a job trusts for Chrome (`certutil`, `~/.pki/nssdb`) stays trusted in the browser of the user; a job without the step passes | aj-min-nss | RUN51647371547 (`smoke` red) |
| aj2 | User namespaces: Puppeteer and Electron without `--no-sandbox` pass (false green), the sysctl step that repairs it is red (false red) | aj-min-sandbox, aj-min-sysctl | RUN51647378161 (2 of 3 red), RUN51648407877 (green) |
| aj3 | A test that connects to port 9222 drives and closes the browser of the user (data loss, false green) | aj-min-cdp | RUN51653199748 (`beta` red) |
| aj4 | `pm2` works on the pm2 of the user: apps deleted, their code tested, app of the job left (data loss, false green) | aj-min-pm2 | RUN51650453276 (`e2e` red) |
| aj5 | (enhancement) `localhost` is `::1` first on GitHub: a dev server on `localhost` and a test on 127.0.0.1 (false green) | aj-min-localhost | RUN51651037856 (red) |

Comments: `aj_c1060.md` (Testcontainers `withReuse()` and without Ryuk), `aj_c1097.md` (Vite moves to the next port; the false pass stays in the leg cache),
`aj_c1502.md` (development libraries, Tauri), `aj_c1518.md` (inotify and memory map limits of the kernel). None is "(main only)".

## Table: tool x scenario

"=" is equal to GitHub (conclusion, failed step, exit code, markers).

| tool | scenario | verdict | run |
|---|---|---|---|
| Storybook 10.4 (html-vite) | static build, index of stories; planted: missing import | = `--isolate` | RUN51648237809 |
| Lighthouse CI 0.15.1 | `autorun` on a static folder, assertions, reports; planted: image without alt | = `--isolate` | RUN51648237809 |
| Electron 33, electron-builder 25 | `--dir` target, packaged app under `xvfb-run`, `app.exit(3)` | = `--isolate` | RUN51648237809 |
| Electron 33 | without `--no-sandbox` | red on both when lci runs as root (other message); normal user: false green, **aj2** | RUN51648237809 |
| Puppeteer 26 | own Chrome from `~/.cache/puppeteer`, with and without `--no-sandbox` | without: **aj2** | RUN51647378161 |
| Puppeteer (core) | `connect` to a Chrome on 9222 | **aj3** when the user has one, else = | RUN51653199748 |
| Chrome 159 | https with a test CA in the NSS store | **aj1** | RUN51647371547 |
| WebdriverIO 9.20 | headless Chrome | not comparable: GitHub stops with `write EINVAL` in the runner of wdio on Node 24 before the planted test, here the driver download is refused | RUN51648237809 |
| Vite 6 with wait-on, start-server-and-test | clean machine | = | RUN51647384599 |
| | dev server of the user on the port | false green, c1097 | RUN51647384599 |
| | server on `localhost`, test on 127.0.0.1 | **aj5** | RUN51651037856 |
| pm2 7.1 | clean home, two runs | =, nothing left | RUN51650453276 |
| | pm2 of the user | **aj4** | RUN51650453276 |
| Expo 54 | `expo export` (web, `EXPO_OFFLINE`), `EXPO_PUBLIC_` variable, `prebuild` for Android; planted: missing import | = default mode and `--isolate` | RUN51652332350 |
| Capacitor 7 | `cap add`, `sync`, `copy` without `www` (exit 0 on both) | = default mode and `--isolate` | RUN51652332350 |
| Angular CLI 20.3 | `ng new`, default style; planted: wrong file name | = default mode and `--isolate`; a `~/.angular-config.json` with other schematic defaults changed nothing | RUN51652332350 |
| Tauri 2 | `cargo check` without WebKitGTK | = (exit 101); GitHub stops in `glib-sys`, this machine has glib and stops in `gdk-sys` | RUN51652332350 |
| | library of the user present | false green, c1502 | RUN51651281576 |
| Testcontainers 12.2 (Node) | normal, with Ryuk | =, the container is gone some seconds later | - |
| | `withReuse()`, Ryuk off | false green, data loss, left containers, c1060 | RUN51651274815 |
| Elasticsearch 8.15 as a service | production checks on | red here, c1518 (two limits of this machine) | RUN51648414412 |
| sysctl values | 17 keys, runner against this machine | c1518, aj2 | RUN51647363926 |

## Matched
- No process of these tools was left after a run, except the app in the pm2 daemon of the user (aj4).
- headless Chrome takes a new profile, so `google-chrome --headless` in a job does not read the profile of the user (only the NSS store).
- `bwrap` works on ubuntu-latest (it has its own AppArmor profile), rootless podman too; only `unshare` and downloaded browsers are stopped (RUN51647363926).

## Not verified
- Cypress (component, e2e, videos, `cypress-io/github-action`): the proxy refuses download.cypress.io, so lci cannot run it here. Not tried another way.
- Storybook test runner (needs the browsers of Playwright, host refused). WebdriverIO beyond its start.
- `mkcert -install`, `sudo update-ca-certificates` (aj1 would then hold for the whole system): not run.
- aj2 on a machine with the Ubuntu setting (it should behave as GitHub), WSL, Debian and Fedora. An `/etc/hosts` of a normal Ubuntu installation (aj5): this container has no IPv6 at all.
- LocalStack, OpenSearch, MinIO: not run (size, or refused already in LT). Kafka, RabbitMQ, MongoDB, Azurite, DynamoDB, WireMock, Mailpit: done by LT, left out.
- Logins of deploy tools (Vercel, Netlify, Wrangler, Firebase, EAS) of the user in a job without a token: class #1144 and #1499; not run, because it would reach a real service.
- `expo prebuild --clean` in the default mode with an ignored `android/` of the user (class #1443, #1519).
- wdio, Expo and the rest of aj-front and aj-mobile with `--hosted`.

## Differences that are no finding
- Chrome as root in lci: refuses to start without `--no-sandbox` (#1299); the browser tests of aj2 ran as uid 1000.
- With the long TMPDIR of the scratch folder Chrome failed in lci and not by hand: #1211.

## Notes for a repeat
- `aj-min-nss` has a fallback `sudo apt-get install libnss3-tools`; it is not reached where `certutil` exists. `aj-min-sysctl` has `sudo`: run it only with the stand-in of the repro block.
- The blocks need the ports 9222, 3987, 5317, 5319, 5320 and 8453 free, and aj1 and aj3 a TMPDIR of at most about 40 characters.
- aj2: as root only the job `namespace` and the sysctl step show the difference; as uid 1000 all three jobs pass. The block ran as both on the three builds.

## Rule slips
- The scratch folder was at 3.2 GB for a few minutes (limit 3 GB): slots with Electron and the npm cache. Cleaned, later runs stayed below 2.4 GB, images included.
- Some `rm` calls used the path of the scratch folder inside the private mount namespace, not the literal one.
- A few HEAD requests tested which download hosts answer (Cypress, Playwright, Expo, Chrome for Testing). No other route was tried for the refused ones.

## Branches
fx/aj-min-nss, -sandbox, -sysctl, -cdp, -pm2, -localhost, -tcreuse, -vite, -syslib, -kernel, -esmap (issues and comments), fx/aj-front, fx/aj-mobile (table), fx/aj-probe, fx/aj-probe2 (values of the runner). None is obsolete. No tags.

## Leftovers
- `/tmp/.X105-lock` and `/tmp/.X11-unix/X105` (19:06 UTC, the process is gone) can be from an `xvfb-run` of this round or of another one; left in place. Same for some npm logs in the npm folder of the machine.

## Filing (orchestrator)
- #1533-#1537 (aj1 #1533, aj2 #1534, aj3 #1535, aj4 #1536, aj5 #1537). Comments #1060, #1097, #1502, #1518. All blocks repeated on 0816af9d, e0abca6 and 5b2d0a9, aj2 also as uid 1000 (main).
