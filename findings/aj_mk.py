"""Writes issues-aj.json and aj_c*.md; the workflows come from the fixtures. usage: python3 findings/aj_mk.py"""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); F = H + '/../fixtures/'; R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
def yml(f): return '```yaml\n' + open(f'{F}{f}/.github/workflows/ci.yml').read() + '```\n'
def src(f, p, lang='js'): return f'`{p}`:\n\n```{lang}\n' + open(f'{F}{f}/{p}').read() + '```\n'
def head(f, need): return f'''**Repro** ({need})

```sh
export HOME=$PWD/home XDG_CACHE_HOME=$PWD/home/.cache; mkdir -p home; git config --global user.name dev; git config --global user.email dev@example.invalid
git clone -q --no-tags --single-branch -b fx/{f} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{f}
show() {{ jq -c '[.ok, (.result.jobs[] | .id + "=" + .status), .result.warnings, .result.gaps]'; }}
'''
VER = '**Versions:** lci main 0816af9d, Linux (Ubuntu 24.04). The repro block gives the same with e0abca6 and 5b2d0a9, so this is not "(main only)".\n'
I = []
def issue(key, fx, label, title, body):
    assert len(title) <= 256, (key, len(title)); I.append({'key': key, 'fx': fx, 'label': label, 'title': title, 'body': body})

issue('aj1', 'aj-min-nss', 'bug',
 '(Linux) A job that trusts its test CA for Chrome (`certutil -d sql:$HOME/.pki/nssdb -A -t C,,`) leaves that CA in the browser of the user for good, also with --isolate and --hosted, without a word; a later job that forgets the step passes (false green)',
 'Minimal workflow (fixture `aj-min-nss`). `ci/ca.pem` and `ci/ca.key` are a test CA in the repository, `server.js` is an https server with a certificate of that CA:\n\n' + yml('aj-min-nss') + f'''
**Expected (GitHub):** {R}51647371547: `e2e` passes, `smoke` fails (Chrome shows its certificate error page). The machine is gone afterwards.

**Actual (lci run, `--isolate` and `--hosted`, new HOME):** both jobs pass, exit 0, `warnings` and `gaps` are empty.

1. **The browser of the user trusts the CA from then on.** Chrome and Chromium read `~/.pki/nssdb` of the user for each profile. After the run `certutil -L` lists `aj-test-ca  C,,`, and the Chrome of the user opens a page with a certificate of this CA with no warning (before the run it does not). The key of a test CA is no secret: it is in the repository, as here, or in an artifact. Whoever has it can make a certificate for any site that this browser accepts. Nothing in the output of lci tells the user, and no later run takes it away.
2. **False green:** `smoke` passes in the same run, and in every later run and in every other repository with the same CA.

The step is the documented way to give Chrome on Linux a CA without root, and end-to-end tests with https or a proxy need it. `mkcert -install` and the https options of dev servers write to the same store (not run).

**Design:** ADR 0087 lists "a file in `$HOME` stays for the next job" as a known gap. ADR 0144 then made a guard for files that "stayed for later runs and the user's own tools, with no note": `~/.gemrc`, `~/.m2/toolchains.xml`, `~/.rustup/settings.toml`, and later the global git config. This store belongs on that list more than those: here the rest of a run weakens the security of the user. #1190 (npm, Go, Gradle settings) and #1164 (logins) are the same class with other files and other damage; neither names certificates.

**Likely cause / fix:** `internal/runner/homefiles.go:homeFilePaths` has no entry for `.pki/nssdb`. The store is three small files (`cert9.db`, `key4.db`, `pkcs11.txt`), so the guard can keep and put them back, with its usual warning. If that is not wanted, a warning after the run that `~/.pki/nssdb/cert9.db` changed would tell the user at least.

''' + head('aj-min-nss', 'in a new folder; needs google-chrome, certutil and jq; the path of TMPDIR must be short, see #1211') + '''lci run --json --no-cache --isolate | show            # ok: true, e2e and smoke pass; GitHub: smoke fails
certutil -d sql:$HOME/.pki/nssdb -L | grep aj-         # aj-test-ca  C,,
node server.js & s=$!
page() { google-chrome --headless --disable-gpu --dump-dom https://localhost:8453/ 2> /dev/null | grep -c 'shop is open'; }
curl -sk --retry 9 --retry-connrefused --retry-delay 1 https://localhost:8453/ > /dev/null
page                                                   # 1: the browser of the user trusts the CA of the job
certutil -d sql:$HOME/.pki/nssdb -D -n aj-test-ca
page                                                   # 0: as before the run
kill $s
lci run --json --no-cache --hosted | show              # the same with --hosted
certutil -d sql:$HOME/.pki/nssdb -L | grep aj-
```

''' + VER)

issue('aj2', 'aj-min-sandbox', 'bug',
 '(Linux) ubuntu-latest forbids user namespaces to normal programs, most other machines do not: Puppeteer and Electron tests without `--no-sandbox` pass in lci, GitHub says "No usable sandbox!" (false green); the usual fix step is red in lci (false red)',
 'Minimal workflow (fixture `aj-min-sandbox`; `test.js` opens a page with Puppeteer and passes its arguments to `puppeteer.launch`):\n\n' + yml('aj-min-sandbox') + f'''
**Expected (GitHub):** {R}51647378161: `e2e` fails with `FATAL:...zygote_host_impl_linux.cc... No usable sandbox!`, `namespace` fails with `unshare: write failed /proc/self/uid_map: Operation not permitted`, `e2e-nosandbox` passes. The runner has `kernel.apparmor_restrict_unprivileged_userns = 1` ({R}51647363926). It is the best known first failure of a new Puppeteer or Electron workflow since ubuntu-24.04. Electron says it with other words (`The SUID sandbox helper binary was found, but is not configured correctly`, job `electron-sandbox` of {R}51648237809).

**Actual (lci, as a normal user on a machine without that setting; default mode, `--isolate` and `--hosted`):** all three jobs pass, exit 0, `warnings` and `gaps` are empty, parity is `complete`. `lci doctor` does not name it. The Electron job passes too (`--isolate` and `--hosted`).

**The other direction, false red.** The usual fix is one more step (fixture `aj-min-sysctl`, GitHub {R}51648407877, green):

''' + yml('aj-min-sysctl') + '''
In lci the first step fails, exit 1: `sysctl: cannot stat /proc/sys/kernel/apparmor_restrict_unprivileged_userns: No such file or directory`. The key exists only in the kernels of Ubuntu. So on such a machine lci passes the wrong workflow and fails the repaired one. On an Ubuntu desktop with passwordless sudo the step turns this protection off for the whole machine until the next boot (not run).

| workflow | GitHub | lci here |
|---|---|---|
| Puppeteer without `--no-sandbox` | failure | **success** |
| the same with the sysctl step before it | success | **failure** |

**Design:** the README says "This machine, not hosted runners", and lci cannot switch the kernel. But the README also says that `result.warnings` on a Windows host names what a Linux runner would fail on. This is the same for a Linux host, and it can be seen from one file. An Ubuntu desktop from 24.04 on has the setting too and behaves as GitHub, so two users of one repository get two results.

**Possible fix:** on Linux, when `/proc/sys/kernel/apparmor_restrict_unprivileged_userns` is missing or 0: a line in `lci doctor` (`internal/doctor/checks.go:DefaultChecks`), and a warning (next to `internal/cli/parity.go:parityWarnings`) for a job on `ubuntu-latest`, `ubuntu-24.04` or newer when a tracked `package.json` has `puppeteer` or `electron`, or a `run:` step has `unshare`. For the red step: a hint that this key does not exist here and that the step is not needed on this machine.

''' + head('aj-min-sandbox', 'in a new folder, on a machine without the setting; needs jq. root can always make a namespace, but Chrome refuses to start as root without `--no-sandbox`, so the two browser jobs run only for a normal user') + '''cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns      # no such file (or 0)
for m in --isolate --hosted ""; do lci run --json --no-cache $m --job namespace | show; done      # ok: true; GitHub: failure
[ "$(id -u)" = 0 ] || lci run --json --no-cache --isolate | show      # normal user: e2e passes too
cd .. && git clone -q --no-tags --single-branch -b fx/aj-min-sysctl https://github.com/sankalphs/lci-difftest.git s && cd s
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/aj-min-sysctl
mkdir ../bin; printf '#!/bin/sh\\nexec "$@"\\n' > ../bin/sudo; chmod +x ../bin/sudo      # stands for a passwordless sudo; the step cannot change this machine
PATH=$PWD/../bin:$PATH lci run --json --no-cache --isolate | jq -c '[.ok, .result.failures[0].tail[-1]]'      # false, cannot stat ...; GitHub: green
```

''' + VER)

issue('aj3', 'aj-min-cdp', 'bug',
 '(Linux) A job that starts Chrome with `--remote-debugging-port=9222` and connects a test to it drives the browser of the user when that port is taken: `browser.close()` ends it with all tabs, lci is green; also with --isolate and --hosted (data loss)',
 'Minimal workflow (fixture `aj-min-cdp`):\n\n' + yml('aj-min-cdp') + '\n' + src('aj-min-cdp', 'e2e.js') + f'''
**Expected (GitHub):** {R}51653199748: `e2e` passes, `beta` fails (exit 7, there is no `google-chrome-beta`). Nothing else listens on 9222.

**Actual (lci run, `--isolate` and `--hosted`), the user has a Chrome open that listens on 9222:** 9222 is the port of the documentation, of the debug settings of editors and of the tools that let an agent use the browser of the user.

| job | GitHub | lci, no such browser | lci, browser of the user on 9222 |
|---|---|---|---|
| `e2e` (correct) | success | success | success, and **the browser of the user is closed** |
| `beta` alone (`--job beta`) | failure | failure | **success**, and **the browser of the user is closed** |

The Chrome of the job only logs `bind() failed: Address already in use` and `Cannot start http server for devtools` and goes on, so no step fails. The readiness check reaches the browser of the user. The test then takes the first tab (`browser.pages()[0]`), loads its own page in it, so a half-written form is gone, and closes the browser at the end. `warnings` is empty.

**Differs from:** #1097 (a port in use, enhancement) is about the wrong result of a test against the server of the user. Here a correct, green workflow destroys the state of a program of the user, as in #1515 (adb), #1516 (Ray) and #1207 (tmux).

**Possible fix:** the check for used ports that #1097 asks for would see it: `--remote-debugging-port=9222` and `127.0.0.1:9222` stand in the `run:` scripts. lci should then warn before the first step, because after the step it is too late.

**Likely cause:** steps are host processes in the network of the machine (`internal/executor/local.go`); nothing looks at the ports that are in use before the run.

''' + head('aj-min-cdp', 'in a new folder; needs google-chrome and jq, and port 9222 free: the block opens its own browser there; the path of TMPDIR must be short, see #1211') + '''user() { google-chrome --headless --remote-debugging-port=9222 --user-data-dir=$(mktemp -d) 'data:text/html,<title>half-written ticket</title>' > /dev/null 2>&1 & me=$!; }
tab() { until curl -s http://127.0.0.1:9222/json/list | grep -o 'half-written ticket' | head -1 | grep .; do sleep 1; done; }
ended() { timeout 10 tail --pid=$me -f /dev/null && echo "the browser of the user is closed" || { echo "still open"; kill $me; }; }
lci run --json --no-cache --isolate | show            # e2e passes, beta fails: as GitHub
user; tab                                             # half-written ticket: a tab of the user
lci run --json --no-cache --isolate --job e2e | show; ended      # ok: true, closed
user; tab
lci run --json --no-cache --hosted --job beta | show; ended      # ok: true, closed; GitHub: beta fails
```

''' + VER)

issue('aj4', 'aj-min-pm2', 'bug',
 '`pm2` in a job works on the pm2 of the user, also with --isolate and --hosted: `pm2 delete all` removes their apps, `pm2 start` runs the code of the user instead of the commit (false green), and an app of the job stays after the run (data loss)',
 'Minimal workflow (fixture `aj-min-pm2`; `ecosystem.config.js` has one app, `shop`, with `server.js`):\n\n' + yml('aj-min-pm2') + f'''
**Expected (GitHub):** {R}51650453276: `health` passes, `e2e` fails (planted: the server of this commit answers `Total: 0`).

**Actual (lci, default mode, `--isolate` and `--hosted`).** The user has two apps in their pm2: `shop` from their own clone (it answers `Total: 42`) and `bot`, another project.

| | GitHub | lci, no pm2 of the user | lci, pm2 of the user |
|---|---|---|---|
| `health` | success | success | success |
| `e2e` | failure | failure | **success** |
| apps of the user after the run | - | - | **none**: `shop` and `bot` are stopped and gone from the list |

Exit 0, `warnings` and `gaps` are empty.

1. **Loss:** the clean-up step `pm2 delete all` (or `pm2 kill`) hits every app of the user. pm2 is also a tool for servers, so this can be a site or a bot that has to run. The log of the job shows `Applying action deleteProcessId on app [all](ids: [ 0, 1 ])`.
2. **False green:** `pm2 start ecosystem.config.js` finds an app with the name `shop` and restarts it (`Applying action restartProcessId on app [shop]`) with the script of the user, not with the one of the commit.
3. **Left behind:** when the daemon of the user runs and a job does not clean up (`health`), the app is a child of that daemon and not of lci. It lives on after the run, from the workspace of the leg, holds its port, and the next run tests it.

Without a daemon of the user all is right: the daemon of the job is a process of the leg and lci ends it.

**Design:** ADR 0087 gives the steps the real home folder, and pm2 finds its daemon through `~/.pm2`. Same kind of damage as #1207 (tmux), #1515 (adb) and #1516 (Ray), but here there is a clean switch.

**Likely cause / fix:** `internal/runner/step.go:processEnv`: a `PM2_HOME` for each leg (a folder in the temp folder of the leg) when the workflow sets none. Checked with `PM2_HOME=<new folder> lci run --isolate`: the apps of the user stay, and with their `shop` stopped (it holds the port, #1097) `e2e` fails as on GitHub.

''' + head('aj-min-pm2', 'in a new folder; needs jq and port 3987 free. HOME is private, so your own pm2 is safe') + '''lci run --json --no-cache --isolate | show            # no pm2 of the user: e2e fails, as on GitHub
cp -r ../r ../dev && (cd ../dev && npm install --no-audit --no-fund > /dev/null 2>&1; sed -i 's/items = \\[\\]/items = [40, 2]/' server.js; echo 'setInterval(() => 0, 1000)' > bot.js)
pm2() { (cd ../dev && node_modules/.bin/pm2 "$@"); }; apps() { pm2 jlist | jq -c '[.[].name]'; }
for m in --isolate --hosted; do
  pm2 start ecosystem.config.js > /dev/null; pm2 start bot.js --name bot > /dev/null; apps      # ["shop","bot"]
  lci run --json --no-cache $m | show                 # ok: true, e2e passes
  apps                                                # []
done
lci run --json --no-cache --isolate --job health | show; apps      # ["shop"]: the app of the job
curl -s http://127.0.0.1:3987/                        # Total: 0, after the run
pm2 kill > /dev/null
```

''' + VER)

issue('aj5', 'aj-min-localhost', 'enhancement',
 '(enhancement, Linux) `localhost` is `::1` first on ubuntu-latest and only 127.0.0.1 on many machines: a test that asks http://127.0.0.1:5173 of a Vite dev server passes in lci, GitHub fails with "connection refused" (false green), no sign in `lci doctor`',
 'Minimal workflow (fixture `aj-min-localhost`):\n\n' + yml('aj-min-localhost') + f'''
**Expected (GitHub):** {R}51651037856: both jobs fail, curl exit code 7. `/etc/hosts` of the runner has `::1 localhost`, Node gets `[::1, 127.0.0.1]` for `localhost` ({R}51650853368) and listens on the first address only. "Works here, connection refused in Actions" is a frequent report for Vite, Angular and other dev servers that listen on `localhost`.

**Actual (lci, default mode, `--isolate` and `--hosted`) on a machine where `localhost` is only 127.0.0.1:** both jobs pass, exit 0, `warnings` and `gaps` are empty. That is a machine or container without IPv6 (this one), or an `/etc/hosts` that has only `::1 ip6-localhost ip6-loopback` (as I remember it from the Ubuntu installer and WSL; not measured).

**Design:** "This machine, not hosted runners" (README). So the ask is a word, as for the time zone (#1141): one lookup of `localhost` tells it.

**Possible:** a line in `lci doctor` (`internal/doctor/checks.go:DefaultChecks`) when `localhost` does not give `::1` first, and the same line as a warning when a `run:` script or a tracked test config names `127.0.0.1:<port>`.

''' + head('aj-min-localhost', 'in a new folder; needs jq, on a machine whose `localhost` has no `::1`') + '''getent ahosts localhost | head -1                    # 127.0.0.1; ubuntu-latest: ::1
for m in --isolate --hosted ""; do lci run --json --no-cache $m | show; done      # ok: true; GitHub: both jobs fail
```

''' + VER)
json.dump(I, open(H + '/issues-aj.json', 'w'), indent=1, ensure_ascii=False)

def note(n, t): open(f'{H}/aj_c{n}.md', 'w').write(t)
VC = 'lci main 0816af9d, Linux (Ubuntu 24.04). e0abca6 and 5b2d0a9 behave the same.\n'
note(1060, 'Two more cases, without the docker CLI: Testcontainers starts its containers over the API (fixture `aj-min-tcreuse`; `db.js` has one `new GenericContainer(\'redis:7-alpine\')...withReuse().start()` that the tests and `npm run dev:db` share):\n\n' + yml('aj-min-tcreuse') + f'''
GitHub: {R}51651274815: `orders` and `once` pass, `report` fails (planted: nobody makes the order).

**1. `withReuse()`: the job works in the container of the user.** Testcontainers finds a container with the same definition by a hash label, on the whole machine. On GitHub there is never one.

| state | `report` | data of the user |
|---|---|---|
| GitHub | failure | - |
| lci, default mode, `--isolate`, `--hosted` | **success**: it finds the container of `orders` | - |
| the user has the dev database open (`npm run dev:db cart:me 3`) | **success** | **gone**: `orders` starts with `flushAll()`, after the run the only key is `order:1` |

The container stays after the run, so each later run finds the data of the run before.

**2. `TESTCONTAINERS_RYUK_DISABLED: 'true'`** in the workflow, a usual line because the runner is thrown away: each green run leaves its containers behind (`once`: 2 runs, 2 containers). Without the variable the container was gone some seconds after the test.

`warnings` and `gaps` are empty. For Node the variable `TESTCONTAINERS_REUSE_ENABLE=false` turns the reuse off (read in its code, not run), but then the containers of `withReuse()` no longer join the ones of the same job either. A look at the containers before and after the leg, as asked above, sees both cases.

**Repro** (in a new folder; needs jq and docker. The label `app=aj-shop` keeps it apart from your containers)

```sh
export HOME=$PWD/home XDG_CACHE_HOME=$PWD/home/.cache; mkdir -p home; git config --global user.name dev; git config --global user.email dev@example.invalid
git clone -q --no-tags --single-branch -b fx/aj-min-tcreuse https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/aj-min-tcreuse
show() {{ jq -c '[.ok, (.result.jobs[] | .id + "=" + .status), .result.warnings, .result.gaps]'; }}
cp -r ../r ../dev && (cd ../dev && npm install --no-audit --no-fund > /dev/null 2>&1; node db.js cart:me 3)      # keys: cart:me
lci run --json --no-cache --isolate | show      # ok: true, report passes
(cd ../dev && node db.js)                       # keys: order:1
docker ps --filter label=app=aj-once --format '{{{{.Image}}}}'      # one container of the run
docker rm -f -v $(docker ps -aq --filter label=app=aj-shop) $(docker ps -aq --filter label=app=aj-once) > /dev/null
```

''' + VC)
note(1097, f'''Two things make this worse than the first text says: dev servers that move to the next free port, and the leg cache. Fixture `aj-min-vite` (GitHub {R}51647384599, both jobs fail; planted: `index.html` of the commit shows `Total: 0`):

```yaml
waiton:
  steps:
    - uses: actions/checkout@v5
    - run: npm install --no-audit --no-fund
    - run: npm run dev &                                  # vite, port 5317 in vite.config.js
    - run: npx wait-on -t 30s http-get://localhost:5317/
    - run: npm run test:e2e
startserver:
  steps:
    - uses: actions/checkout@v5
    - run: npm install --no-audit --no-fund
    - run: npm run ci                                     # start-server-and-test dev http://localhost:5317 test:e2e
```

The user has `npm run dev` open, with a good working copy. Vite does not fail on the taken port: it prints `Port 5317 is in use, trying another one...` and serves the commit on 5318. So a message about `EADDRINUSE` in the output (the second idea above) would not see it, only the check of the ports before the run does.

| state | `waiton` | `startserver` |
|---|---|---|
| GitHub | failure | failure |
| lci, nothing on the port | failure | failure |
| lci with the dev server of the user, default mode, `--isolate`, `--hosted` | **success** | **success** |
| the next `lci run --isolate`, **after the user has stopped the server** | **success:cached** | **success:cached** |

After that `lci status --local` says `post ready` for a commit that no machine can pass: the leg cache keeps a pass that came from outside. A leg that had such a conflict should not be cached.

**Repro** (in a new folder; needs jq, port 5317 free)

```sh
export HOME=$PWD/home XDG_CACHE_HOME=$PWD/home/.cache; mkdir -p home; git config --global user.name dev; git config --global user.email dev@example.invalid
git clone -q --no-tags --single-branch -b fx/aj-min-vite https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/aj-min-vite
show() {{ jq -c '[.ok, (.result.jobs[] | .id + "=" + .status + " " + (.legs[0].reason // "")), .result.warnings]'; }}
lci run --json --no-cache --isolate | show            # both fail, as on GitHub
cp -r ../r ../dev && (cd ../dev && npm install --no-audit --no-fund > /dev/null 2>&1; sed -i 's/Total: 0/Total: 42/' index.html)
(cd ../dev && exec node node_modules/vite/bin/vite.js > /dev/null 2>&1) & s=$!      # the dev server of the user
curl -s --retry 9 --retry-connrefused --retry-delay 1 http://localhost:5317/ | grep Total
lci run --json --isolate | show                       # ok: true
kill $s; wait $s 2> /dev/null; curl -s http://localhost:5317/ || echo "the server of the user is gone"
lci run --json --isolate | show                       # ok: true, success:cached
lci status --local                                    # post ready
```

''' + VC)
note(1518, f'''The same for limits of the kernel, which `ulimit` does not show. The runner image raises them ({R}51647363926), most machines have the default. Fixture `aj-min-kernel`, GitHub {R}51649358692 (green):

''' + yml('aj-min-kernel') + '''
| `sysctl` | ubuntu-latest | here (default) | step | lci (default mode, `--isolate`, `--hosted`) |
|---|---|---|---|---|
| `fs.inotify.max_user_instances` | 1280 | 128 | `watch.py`: 200 watchers | **failure**: `watcher 12x: Too many open files` |
| `vm.max_map_count` | 1048576 | 65530 | `maps.py`: 100,000 memory maps | **failure**: `map 65...: Cannot allocate memory` |
| `fs.inotify.max_user_watches` | 655360 | 128399 | - | - |

Both are correct jobs (false red), and the first message is the one of `ulimit -n`, so the user raises the wrong limit. The usual victims: .NET tests (each `FileSystemWatcher` is an inotify instance), several dev servers with file watching, and Elasticsearch or OpenSearch as a service with the production checks on. The last one was run too (fixture `aj-min-esmap`, `elasticsearch:8.15.3`, GitHub """R"""51648414412 green): in lci the container ends with exit code 78 in its bootstrap checks and the job says only `service es is unhealthy`. On this machine two checks fail, the memory maps and also the open files of the docker daemon, so that run does not prove the first one alone.

lci cannot raise these without root. A line in `lci doctor` with the values of the runner next to the ones of this machine would do, and a hint when a step fails with `inotify` or `max_map_count` in its output.

**Repro** (in a new folder; needs jq, on a machine with the default values)

```sh
export HOME=$PWD/home XDG_CACHE_HOME=$PWD/home/.cache; mkdir -p home; git config --global user.name dev; git config --global user.email dev@example.invalid
git clone -q --no-tags --single-branch -b fx/aj-min-kernel https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/aj-min-kernel
sysctl fs.inotify.max_user_instances vm.max_map_count
for m in --isolate --hosted ""; do lci run --json --no-cache $m | jq -c '[.ok, (.result.failures[] | .job + ": " + .tail[-1])]'; done
```

'''.replace('"""R"""', R) + VC)
note(1502, f'''The same for libraries, where no `command not found` helps to find it. ubuntu-latest has very few development packages: `pkg-config --list-all` has 55 entries ({R}51650853368), with no X11, GTK, glib, cairo or WebKitGTK. A job that forgets its `apt-get install` step passes for each developer who has built the project before. Fixture `aj-min-syslib`:

''' + yml('aj-min-syslib') + f'''
GitHub ({R}51651281576): failure, `Package x11 was not found in the pkg-config search path`. lci on a machine with `libx11-dev`: **success** in the default mode, with `--isolate` and with `--hosted`, no warning, no gap.

For Tauri this is the first thing that goes wrong: `cargo check` stops on ubuntu-latest in `glib-sys` ({R}51652332350, job `tauri`), and everybody who develops a Tauri app has `libwebkit2gtk-4.1-dev`. On this machine, which has glib but not GTK, the same job stops one crate later, in `gdk-sys`. A job with `cc`, `cargo`, `cgo` or `node-gyp` that asks pkg-config for a name outside the list of the image could get the same warning as the commands above.

**Repro** (in a new folder; needs jq and libx11-dev)

```sh
export HOME=$PWD/home XDG_CACHE_HOME=$PWD/home/.cache; mkdir -p home; git config --global user.name dev; git config --global user.email dev@example.invalid
git clone -q --no-tags --single-branch -b fx/aj-min-syslib https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/aj-min-syslib
for m in --isolate --hosted ""; do lci run --json --no-cache $m | jq -c '[.ok, .result.warnings, .result.gaps]'; done      # true; GitHub: failure
```

''' + VC)
