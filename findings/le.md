# LE: lci with a bad or missing network

Linux only (Ubuntu 24.04). lci main e0abca6, compared with 5b2d0a9 and GitHub. Tools: `le_proxy.py` (proxy with faults), `le_run.py` (one command with a
private HOME, TMPDIR and tool cache, without network or behind the proxy), `le_matrix.py` (one repository x hosts x faults), `le_badnet.py` (the small
copy that is in the fixtures as `net/badnet.py`). "none" is `unshare -rn`.

## Where lci uses the network (from the source)

| place | host | limit | retry | when it fails |
|---|---|---|---|---|
| setup-node, node actions, setup-go, setup-java (`toolcache/release.go:get`) | nodejs.org, go.dev, dl.google.com, api.adoptium.net | 30 min for the whole request, TLS handshake 10 s | none | host tool, gap `version-mismatch`, notice in the step log with URL and error |
| setup-python (`uv python install`) | releases.astral.sh, github.com, release-assets.githubusercontent.com; www.python.org for the test packages | of uv | 4 tries of uv | host python, gap, notice |
| setup-dotnet (`toolcache/dotnet.go`) | builds.dotnet.microsoft.com and the hosts of dotnet-install.sh | 30 min; of the script | of the script | host dotnet, else red; script kept 24 h without a check (le3) |
| rust shims (`shims/rust.go:rustupStep`) | static.rust-lang.org | of rustup | of rustup | red, also when the toolchain is there (le9) |
| remote actions and workflows, refs of shims (`remote/remote.go`) | github.com | 2 min for each git command | none (ADR 0099) | saved commit when `unreachableSigns` match, else skipped (le4, le5, le7) |
| new branch, push range, `--tag` (`git/git.go`, `cli/replay.go`) | origin | 15 s | none | warning (#1244) |
| `run --pr`, `status`, `doctor` (`gh`) | api.github.com | 60 s | none | error with a login hint (le10) |
| `--hosted --secret GITHUB_TOKEN` (`runner/identity.go`) | api.github.com | 15 s | none | `github.actor` empty, warning with the cause |
| images (`executor/docker.go`) | registry, by the daemon | of docker | of docker | local copy by default; red with image and host |

## Place x fault

"host tool" = the job goes on with the tool of the machine, with a gap and a notice that names URL and error (ADR 0073). The last column is a later run on a good
network with the same state.

| place | faults that were run | result | good again |
|---|---|---|---|
| node 20 | none, silent, 403, 503, cut at 5 MB | host tool; silent after 10 s | right |
| node 20 | delay of 20 s | right, 47 s | - |
| node 20 | silent after 5 MB | host tool after 1800.6 s (le8) | nothing kept |
| node, `mirror:` on a local server | 404, 429, 500, login page, wrong checksum, short body, empty and missing SHASUMS256.txt, corrupt archive | host tool, right cause in each; no retry for 429 | nothing kept |
| node 24 and 24.x, in the cache | none | right, cached version | right |
| go 1.22 | none, down, 403, 503, 503 only once, cut, login page | host tool | right (1.22.12) |
| java 17 | none, 403, login page | host tool | not run |
| python 3.9 | none, down, 403, cut at 2 and 3 MB | host tool after 8 to 16 s | right (3.9), after the cut at 3 MB |
| node, go, no host tool | 503 | red `env.tool_missing`, names the cause and URL | - |
| dotnet 8.0.x, no host tool | login page | red | **red for 24 h (le3)** |
| dotnet 8.0.x, Ctrl-C at the end of the install (2 runs) | - | exit 130 | right, `dotnet build` works |
| rust 1.90.0 and stable, installed | none, down, 403 | **red (le9)** | right |
| remote action, first use | none, down, 403, 407, 503, refuse, cut at 3, 6, 9, 20 and 60 KB, login page | skipped, gap, **no cause shown (le4)** | right |
| remote action, saved | none, down | saved commit, warning | right |
| remote action, saved | 403, 407, 502, 503, 504, refuse, cut, login page, unknown proxy name | **skipped, red (le5)** | right |
| remote action in a local composite | none | skipped, gap | **stored pass (le1)** |
| ref of a shim | none | green, unverified | **stored pass (le2)** |
| refs of shims and remote actions | silent | **2 min each (le7)** | right |
| reusable workflow of another repository | none, 503 | gap and warning; saved: none works, 503 does not | right |
| submodules, `--isolate` | none, 503 | red; names the submodule and `Could not resolve host: github.com` | right |
| image of a container or service | registry not reachable | red, names image and registry | not run |
| `status`, `run --pr`, `doctor` | none, down, 403, 503, silent, rate limit, login page | **le10** | right |
| `--hosted --secret GITHUB_TOKEN` | none, rate limit | actor empty, warning with the cause | not run |
| toolkit upload to lci's own server | proxy variable without `NO_PROXY` | **red, content goes to the proxy (le6)** | right |
| `run:` steps with npm, pip, curl, go | none | red, as the step says; lci gives no hint that the machine has no network; parity `complete` | - |
| a local server on 127.0.0.1 in a step | none, loopback up | right | - |

What matched: no wrong version was taken from the cache, no half-extracted tool was used, and `--strict` makes a "host tool" row red. `lts/*` and `latest` use the
host tool with the note "cannot check the alias", with and without a network (documented, no gap).

## Fixtures

| fixture | issues | GitHub | lci main | 5b2d0a9 |
|---|---|---|---|---|
| le-min-nested | le1 | 51526385307 red | green from the cache | the same |
| le-min-unverified | le2 | 51526378550 red | green from the cache | the same |
| le-min-dotnetpage | le3, le10 | 51526417311 green | red after the login page | gap (no shim) |
| le-min-unavailable | le4, le5 | 51526393730 green | red offline and with a proxy that answers 5xx | the same |
| le-min-tkproxy | le6 | 51529573307 green | red with a proxy variable | red also without a proxy |
| le-min-silentgit | le7 | 51527765059 green | 6 min 15 s for `lci plan` | 6 min 0 s |
| le-min-stall | le8 | 51526425472 green | no end before 30 min | the same up to 3 min |
| le-min-rustoffline | le9 | 51526400669 green | red offline | gap (no shim) |
| le-lib | library for the first tests | 51525675704 green | - | - |

## Not verified

- `run --pr` when the API answers and `git fetch` does not: read in the code only (errors of the fetch are ignored, then "merge commit ... is not in this repository").
- The hosts www.python.org, releases.astral.sh, ci.dot.net and aka.ms are refused by the proxy of this session: test packages of Python, the first mirror of uv and the first links of dotnet-install were not tested.
- `doctor` offline with a valid account (only a dummy token was used). A kill in the middle of the copy of a .NET SDK (the lock and the script leave no marker as the python one has).
- le8 for go and java: from the source. 5b2d0a9 without `timeout-minutes`. How long setup-node itself waits on GitHub.
- le3 with `--hosted`: that mode uses `/opt/hostedtoolcache` and not LCI_TOOL_CACHE. With the bad script in LCI_TOOL_CACHE it passed (it found a .NET SDK 8 there); a login page during a `--hosted` run was not tried.
- IPv6 on loopback and `host.docker.internal`: this machine has no IPv6 address family for steps, and its containers have no network.
- 2 KB/s, and a failure of the DNS alone (as opposed to no network).


## le1: Leg cache: a run without network skips a remote action inside a local composite action, and stores the pass; with the network back, `lci run` answers from the cache and the action never runs (false green)

Minimal workflow (fixture `le-min-nested`, `.lci.yml` has `remote_actions: true`):

```yaml
name: le-min-nested
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v5
      - uses: ./check
      - run: echo "DIFF::after=ran"
```

`check/action.yml` is a local composite action. Its only step is `actions/github-script@v8`, which fails when the versions in `package.json` and `VERSION` differ. They differ here (planted bug).

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51526385307: `Run ./check` fails with "package.json has 1.0.0, VERSION has 1.1.0". `lci run --no-cache` with a network says the same.

**Actual (lci):**

| run | job | exit | gap |
|---|---|---|---|
| 1. no network | success, github-script skipped | 0 | `skip:remote-action-unavailable` |
| 2. network is back | **success (`success:cached`)** | **0** | the same gap, from the cache |
| 3. network is back, `--no-cache` | failure | 1 | none |

The same with `--isolate` and `--hosted`. Run 1 is a gap, as ADR 0093 says. But run 2 has all that it needs to test the step, and does not. One start of lci without network is enough, and each later run repeats the old answer until a file changes. The gap in run 2 also says "unavailable" for an action that is available.

A job step with the same remote action is not affected (its commit is in the key).

**Likely cause:** `internal/runner/action.go:remoteAction` sets `lr.res.noCache` for a nested action with a tag or branch ref, because the key holds only the commits of job steps. It does so only after a fetch that worked. When the action is skipped as unavailable, nothing marks the leg as unfit for the cache.

**Repro** (`unshare -rn` starts lci without a network)

```sh
git clone -q --single-branch -b fx/le-min-nested https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/le-min-nested
unshare -rn lci run --json; echo "exit $?"      # 0, gap skip:remote-action-unavailable
lci run --json; echo "exit $?"                  # 0, success:cached
lci run --json --no-cache; echo "exit $?"       # 1, as on GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)". Related: #681 (a nested ref that does not exist).

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.


## le2: Leg cache: with `remote_actions: true`, a run without network cannot check the ref of a shimmed action (`actions/checkout@v99`) and stores the pass; later runs with a network answer from the cache (false green, no gap, also with --strict --require-parity)

Minimal workflow (fixture `le-min-unverified`, `.lci.yml` has `remote_actions: true`):

```yaml
name: le-min-unverified
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v99        # planted bug: no such version
      - run: echo "DIFF::ran=yes"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51526378550: "Unable to resolve action `actions/checkout@v99`, unable to find version `v99`". `lci run --no-cache` with a network says the same (ADR 0116).

**Actual (lci):**

| run | job | exit |
|---|---|---|
| 1. no network | success | 0 |
| 2. network is back | **success (`success:cached`)** | **0** |
| 3. network is back, `--no-cache` | failure, "Unable to resolve action" | 1 |

All three runs report parity `complete`, with no gap and no warning. After run 2, `lci status --json` has `guard: null` and "passed locally on linux: 1 job", so nothing stops a green commit status for a commit that GitHub refuses (seen in the output of `status`; not posted). The same with `--isolate` and `--hosted`, and runs 1 and 2 also pass with `--strict --require-parity`.

ADR 0116 decides that a ref without an answer is "unverified, not invalid", so run 1 is as designed. Two things are not covered there:

- The unverified pass goes into the leg cache and is used when the server can answer.
- Only `lci plan --json` has the note `ref not verified`. The result of `lci run` does not say that a check of this run was left out.

**Likely cause:** the leg key (`internal/cli/cache.go:cacheInputs`) has the commits of remote actions, but nothing about the refs of shim steps, and an unverified ref (`internal/planner/steps.go`, `RefCheck`) does not keep the leg out of the cache.

**Repro** (`unshare -rn` starts lci without a network)

```sh
git clone -q --single-branch -b fx/le-min-unverified https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/le-min-unverified
unshare -rn lci run --json; echo "exit $?"      # 0
lci run --json; echo "exit $?"                  # 0, success:cached
lci run --json --no-cache; echo "exit $?"       # 1, as on GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 also stores the pass of run 1 and uses it in run 2; its run 3 has the gap `unsupported:invalid-step`. So this is not "(main only)". Related: #738 (the setting `remote_actions` itself is not in the key).

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.


## le3: (main only) setup-dotnet: a login or block page that answers with status 200 is saved as `dotnet-install.sh`, run by bash, and used again for 24 hours: each run stays red after the network is good again

Minimal workflow (fixture `le-min-dotnetpage`), on a machine without `dotnet`:

```yaml
name: le-min-dotnetpage
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-dotnet@v5
        with: {dotnet-version: 8.0.x}
      - run: echo "DIFF::dotnet=$(dotnet --version | cut -d. -f1)"
```

**Expected:** on GitHub the job is green: https://github.com/sankalphs/lci-difftest/actions/runs/51526417311. After one run in a hotel or company network that answers each request with its own page, the next run with a good network is green too.

**Actual (lci):**

| run | network | setup-dotnet |
|---|---|---|
| 1 | `builds.dotnet.microsoft.com` gives a sign-in page (HTTP 200) | failure: `dotnet-install exited with 2` |
| 2 | good | **failure: `dotnet-install exited with 2`**, nothing is downloaded |
| 3 | good, `--isolate` | **failure**, the same |
| 4 | good, the saved file is 24 hours old | success |

- lci saves the HTML page as `<tool cache>/dotnet/dotnet-install.sh` and starts it with bash. The exit code 2 is the syntax error of bash in the page.
- The message names neither the network nor the file, and its `fix` is to install the .NET SDK. The way out, deleting that one file, is not shown.
- The tool cache is global, so each repository with setup-dotnet on this machine is red for a day.

node, go and java are safe in the same test: the page does not parse or has the wrong checksum, and nothing is kept.

**Likely cause:** `internal/toolcache/dotnet.go:DotnetInstallScript` keeps each body with status 200 and tests only the age of the file (`dotnetScriptAge`). A check of the first line (`#!`) before the rename, and no reuse of a script that failed, would be enough.

**Repro** (`net/badnet.py <fault> <host> <command>` runs a command behind a small local proxy that spoils one host and passes all others. `page` makes a test CA that only this command trusts; it needs `openssl`.)

```sh
git clone -q --single-branch -b fx/le-min-dotnetpage https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/le-min-dotnetpage
export LCI_TOOL_CACHE="$PWD/../tools"           # a new tool cache, so the own one stays clean
python3 net/badnet.py page builds.dotnet.microsoft.com lci run --json --no-cache; echo "exit $?"     # 1
head -c 60 "$LCI_TOOL_CACHE/dotnet/dotnet-install.sh"                                                # <!DOCTYPE html>
lci run --json --no-cache; echo "exit $?"                                                            # 1, good network
rm "$LCI_TOOL_CACHE/dotnet/dotnet-install.sh"
lci run --json --no-cache; echo "exit $?"                                                            # 0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), no host dotnet. 5b2d0a9 has no setup-dotnet shim (the step is a gap there). Not checked with `--hosted`: it has a tool cache of its own (`/opt/hostedtoolcache`), so a file saved by a run without it does no harm there.

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.


## le4: `lci run` does not say why a remote action or workflow is unavailable: with a network problem the job is red in a later step (and `if: failure()` steps run), and no text, JSON or log of the run names the host or the error

Minimal workflow (fixture `le-min-unavailable`, `.lci.yml` has `remote_actions: true`):

```yaml
name: le-min-unavailable
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - id: hello
        uses: actions/hello-world-javascript-action@v1
        with: {who-to-greet: net}
      - name: use the output
        run: |
          echo "DIFF::time=${T:+set}"
          test -n "$T"
        env: {T: '${{ steps.hello.outputs.time }}'}
      - if: failure()
        run: echo "DIFF::failure=ran"
```

**Expected:** GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51526393730, green. Without a network, lci cannot run this. ADR 0093 says that a failed fetch skips the step and that the "`note` has the error", so the user should see that `github.com` was not reached.

**Actual (lci):** `lci run --no-cache` without a network, first run on the machine:

```
failure le-min-unavailable.yml/test

failed le-min-unavailable.yml/test step 2 (use the output)
  DIFF::time=
  lci logs le-min-unavailable.yml/test --step 2 --run ... --tail 0

0/1 jobs passed, 1 failed, 0 skipped; 2 steps run, 0 shimmed, 1 action skipped
parity incomplete: 1 gap not tested as GitHub does and not in accept_skips (result.gaps)
error: 1 of 1 jobs failed [run.job_failed]
```

- The failure names step 2, which is correct code. The text does not name the skipped action.
- `lci run --json` has `skip:remote-action-unavailable`, without the note. No file in the log folder of the run has the error either.
- `lci plan --json` has the note: `cannot resolve the ref: git ls-remote ... Could not resolve host: github.com`.
- The text is the same for a proxy that answers 403, 407 or 503, for a cut connection and for a sign-in page. An agent that reads the JSON will look for a bug in step 2.
- The `if: failure()` step runs. In a real workflow this can be a notification.
- For a reusable workflow of another repository (`unsupported:remote-workflow-unavailable`) there is a warning, but it says only to test with hosted CI. It does not say that the server was not reached.

A note in `result.skipped` and `result.gaps`, and one warning line such as "remote: actions/...@v1: github.com could not be reached (...); the step was skipped", would solve it. The case with a saved commit already has such a line.

**Likely cause:** `internal/planner/steps.go:remoteAction` puts the error only in the `note` of the plan step; the runner takes the reason to the result and drops the note.

**Repro** (`unshare -rn` starts lci without a network; the empty XDG_CACHE_HOME stands for the first run on a machine)

```sh
git clone -q --single-branch -b fx/le-min-unavailable https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/le-min-unavailable
export XDG_CACHE_HOME="$PWD/../cache"
unshare -rn lci run --no-cache                                              # the text above
unshare -rn lci run --json --no-cache | grep -c 'github.com'                # 0
unshare -rn lci plan --json | grep -o 'Could not resolve host[^"]*'         # Could not resolve host: github.com
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.


## le5: Remote actions: behind a proxy that answers 502, 503 or 504, or when the TLS connection is cut, lci does not use the saved commit as it does offline: the action is skipped and the job is red, although ADR 0093 counts HTTP 5xx and a cut connection

Minimal workflow (fixture `le-min-unavailable`, `.lci.yml` has `remote_actions: true`):

```yaml
name: le-min-unavailable
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - id: hello
        uses: actions/hello-world-javascript-action@v1
        with: {who-to-greet: net}
      - name: use the output
        run: |
          echo "DIFF::time=${T:+set}"
          test -n "$T"
        env: {T: '${{ steps.hello.outputs.time }}'}
      - if: failure()
        run: echo "DIFF::failure=ran"
```

**Expected:** GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51526393730, green. ADR 0093 (#571): when the server cannot be reached, the saved commit is used. "Only a failure to reach the server counts: git says that the host name does not resolve, or that the connection is refused, cut or timed out, or that the server answered HTTP 5xx".

**Actual (lci):** after one good run, so commit and files are saved:

| network to github.com | message of git | lci |
|---|---|---|
| none | `Could not resolve host` | saved commit, warning, green |
| proxy is not running | `Failed to connect to` | saved commit, warning, green |
| proxy answers 502, 503 or 504 | `CONNECT tunnel failed, response 503` | **action skipped, job red** |
| connection cut in the TLS handshake | `OpenSSL SSL_connect: SSL_ERROR_SYSCALL` | **action skipped, job red** |
| connection cut later | `OpenSSL SSL_read: SSL_ERROR_SYSCALL, errno 0` | **action skipped, job red** |
| name of the proxy unknown (VPN is off) | `Could not resolve proxy` | **action skipped, job red** |

The same with `--isolate` and `--hosted` (checked with 502 and 504). A company proxy with an outage, a VPN that is off and a bad mobile connection are the usual ways to lose the network at work, and they do worse than a cable that is pulled out. Without the error in the output of `lci run`, the red looks like a bug of the workflow.

A proxy that answers 403 or 407 is a setting, so the failed fetch there is as the ADR says. The last row can be read both ways.

**Likely cause:** `unreachableSigns` in `internal/remote/remote.go` has `the requested url returned error: 5` for a 5xx of the server, but not `connect tunnel failed, response 5` for a 5xx of the proxy, and no `ssl_error_syscall` or `unexpected eof` for a cut TLS connection.

**Repro** (`net/badnet.py <fault> <host> <command>` runs a command behind a small local proxy that spoils one host and passes all others.)

```sh
git clone -q --single-branch -b fx/le-min-unavailable https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/le-min-unavailable
lci run --no-cache; echo "exit $?"                                                # 0, saves the commit
unshare -rn lci run --no-cache; echo "exit $?"                                    # 0, warning: saved commit
python3 net/badnet.py status:503 github.com lci run --no-cache; echo "exit $?"    # 1
python3 net/badnet.py status:503 github.com lci plan --json | grep -o 'CONNECT tunnel failed[^"]*'
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 behaves the same (checked with 503), so this is not "(main only)".

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.


## le6: Behind a company proxy (`HTTPS_PROXY` set, no `NO_PROXY`), an action that uses `@actions/cache` or `@actions/artifact` sends its upload for lci's own server on 127.0.0.1 to the proxy: the job is red, and the proxy gets the content

Minimal workflow (fixture `le-min-tkproxy`):

```yaml
name: le-min-tkproxy
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 4
    steps:
      - uses: actions/checkout@v5
      - run: npm install --prefix act --no-audit --no-fund --silent @actions/cache@4.1.0
      - run: mkdir -p data && echo hello > data/a.txt
      - uses: ./act
```

`act/index.js` is a local action that saves and restores one folder with `@actions/cache` 4.1.0 and fails when the restore has no hit.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51529573307: `DIFF::saved=true`, `DIFF::hit=true`.

**Actual (lci):**

| environment of lci | job |
|---|---|
| no proxy variable, or `NO_PROXY=127.0.0.1` | success, `saved=true`, `hit=true` |
| `HTTPS_PROXY=http://proxy:port`, no `NO_PROXY` | **failure**, `Failed to save`, `saved=false`, `hit=false` |

The same with `--isolate` and `--hosted`, and with `uploadArtifact` of `@actions/artifact` 4.0.0. The proxy itself works: git, npm and the downloads of lci go through it.

- The user has set the proxy that the company asks for. `127.0.0.1` is an address of lci, which they do not know, so nothing tells them to add it to `NO_PROXY`. The error text of the action is empty or that of the proxy.
- The request with the cache archive or the artifact and the signed URL goes to the proxy in plain HTTP. Data that should stay on the machine leaves it.

**Likely cause:** the first calls of the toolkit leave out loopback addresses by themselves, but the upload uses the Azure SDK, which follows the proxy variables and knows only `NO_PROXY`. lci gives the action `ACTIONS_RESULTS_URL=http://127.0.0.1:<port>/` (`internal/shims/results.go`, `Register`) and does not change the proxy variables. A runner on GitHub has no proxy, and its results service is a public host. lci could add `127.0.0.1` to `NO_PROXY` and `no_proxy` of the steps that get this URL when a proxy variable is set.

**Repro** (`net/badnet.py <fault> <host> <command>` runs a command behind a small local proxy that spoils one host and passes all others. Here it spoils no real host, so it is only a proxy.)

```sh
git clone -q --single-branch -b fx/le-min-tkproxy https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/le-min-tkproxy
lci run --json --no-cache; echo "exit $?"           # 0 (when no proxy is set)
env -u NO_PROXY -u no_proxy python3 net/badnet.py status:502 none.invalid lci run --json --no-cache; echo "exit $?"                          # 1
env -u NO_PROXY -u no_proxy python3 net/badnet.py status:502 none.invalid env NO_PROXY=127.0.0.1 lci run --json --no-cache; echo "exit $?"   # 0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has no such service: the action fails there also without a proxy.

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.


## le7: `remote_actions: true` with a network that does not answer: `lci plan` and `lci run` wait 2 minutes for each shimmed action, one after the other and without a message (5 shims and 4 remote actions: 12 minutes for a job of 0.5 s)

Minimal workflow (fixture `le-min-silentgit`, `.lci.yml` has `remote_actions: true`):

```yaml
name: le-min-silentgit
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 1
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-node@v5
      - uses: actions/cache@v4
        with: {path: x, key: x}
      - run: echo "DIFF::ran=yes"
```

**Expected:** GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51527765059, green. When `github.com` does not answer (VPN down, a firewall that drops packets, bad Wi-Fi), lci finds this out once, says so and goes on with what it has. ADR 0116 lets each of these steps run unverified.

**Actual (lci):** the server accepts the connection and then stays silent:

| workflow | command | time |
|---|---|---|
| fixture, 3 shimmed actions | `lci plan --json` | 6 min 15 s |
| 5 shimmed and 4 remote actions, all saved by an earlier run | `lci run --json --no-cache` | 12 min 0 s |
| the same without a network at all | `lci run --no-cache` | 0.9 s |

- Nothing is printed in this time, and the time limit of the job does not count (the job has not started).
- The log of the proxy shows the order: one `git ls-remote` for each shimmed action at minute 0, 2, 4, 6 and 8, then the 4 remote actions at once at minute 10.
- Each answer is thrown away when it comes: the refs are unverified or the saved commits are used, and the run is green.

**Likely cause:** `Fetcher.resolve` in `internal/remote/remote.go` uses the general limit of a git command (`CommandTimeout`, 2 minutes, `internal/git/git.go`), and the planner calls `CheckRef` step by step (`internal/planner/steps.go`). A server that ran into the limit is asked again for the next action. The other questions to a remote (`upstreamTimeout`, `GoneBranches`) have 15 seconds. One shorter limit, and no second question to a host that did not answer, would keep the wait below half a minute.

**Repro** (`net/badnet.py <fault> <host> <command>` runs a command behind a small local proxy that spoils one host and passes all others. `stall:0`: the server is silent from the first byte.)

```sh
git clone -q --single-branch -b fx/le-min-silentgit https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/le-min-silentgit
time python3 net/badnet.py stall:0 github.com lci plan --json      # about 6 minutes, then "ref not verified" notes
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), one measurement for each row. 5b2d0a9 takes 6 min 0 s for the same `lci plan`, so this is not "(main only)". Related: #1244 (15 s for a new branch).

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.


## le8: setup-node, setup-go, setup-java: a download that stops half-way (the server sends no more data) holds the job for 30 minutes without a message; lci then goes on with the host tool

Minimal workflow (fixture `le-min-stall`), on a machine with another Node version:

```yaml
name: le-min-stall
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-node@v5
        with: {node-version: 20}
      - run: echo "DIFF::node=$(node -p 'process.versions.node.split(".")[0]')"
```

**Expected:** GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51526425472, green with Node 20. When the connection dies during a download (train, sleep of the laptop, change of Wi-Fi), lci gives up after a short time without data and takes the path of a failed download (ADR 0073).

**Actual (lci):** `nodejs.org` sends the first 5 MB of the archive and then nothing, with the connection still open:

| workflow | result |
|---|---|
| no `timeout-minutes` | after **1800.6 s**: `context deadline exceeded`, then the job goes on with the host Node 22 (gap `failure:version-mismatch`) |
| `timeout-minutes: 3` | red after 180 s: "the job timed out after 3 minutes (timeout-minutes)" in the step `actions/setup-node@v5`, with no word about a download |

Nothing tells the user in the 30 minutes that a download runs or that it stands still. A server that is silent from the start is handled well: `TLS handshake timeout` after 10 s, with the host in the message.

**Likely cause:** `internal/toolcache/release.go:get` has only `Timeout: 30 * time.Minute` for the whole request. It is right for a slow connection, but there is no limit for the time without data. A reader that cancels after, say, 30 s without a byte would leave slow downloads alone. go and java use the same function (from the source; measured with node only).

**Repro** (`net/badnet.py <fault> <host> <command>` runs a command behind a small local proxy that spoils one host and passes all others.)

```sh
git clone -q --single-branch -b fx/le-min-stall https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/le-min-stall
export LCI_TOOL_CACHE="$PWD/../tools"           # a new tool cache, so Node 20 has to be downloaded
time python3 net/badnet.py stall:5000000 nodejs.org lci run --json --no-cache     # ends at the 3 minutes of the job
```

Without the `timeout-minutes` line it takes 30 minutes.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same (checked with `timeout-minutes: 3`), so this is not "(main only)".

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.


## le9: (main only) dtolnay/rust-toolchain and setup-rust-toolchain: without a network the step fails although the toolchain is installed; setup-node uses the installed version offline (false red)

Minimal workflow (fixture `le-min-rustoffline`), on a machine where `rustup toolchain list` has 1.90.0:

```yaml
name: le-min-rustoffline
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: dtolnay/rust-toolchain@1.90.0
      - run: echo "DIFF::rust=$(rustc --version | cut -d' ' -f2)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51526400669: `DIFF::rust=1.90.0`. The machine has this release already, and `rustup run 1.90.0 rustc --version` works without a network. A fixed release does not change, so lci can run the job offline, as it does with a Node version that it has (ADR 0073).

**Actual (lci):** without a network, or behind a proxy that refuses `static.rust-lang.org`:

```
dtolnay/rust-toolchain: rustup toolchain install 1.90.0 --profile minimal --no-self-update --force-non-host exited with 1
```

The step and the job fail; the same with `--isolate` and `--hosted`, with `@stable`, with `components:`, and with `actions-rust-lang/setup-rust-toolchain@v1`. Parity is `complete`, so this counts as a true failure of the workflow. The message does not say that the network is the cause (the log of the step has the lines of rustup).

So nobody can run a Rust workflow in a train, although nothing has to be downloaded.

**Likely cause:** `internal/shims/rust.go:rustupStep`. The shim runs the same `rustup toolchain install` as the action, and that command asks the server also for a release that is complete. ADR 0191 says for .NET what happens when an install fails (keep the host SDK with a warning), but nothing for Rust. When the command fails and the toolchain with its components and targets is there, the shim could go on, with a note for `stable`, `beta` and `nightly`, which may be old.

**Repro** (`unshare -rn` starts lci without a network)

```sh
git clone -q --single-branch -b fx/le-min-rustoffline https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/le-min-rustoffline
rustup toolchain list | grep 1.90.0       # must be there; else: rustup toolchain install 1.90.0 --profile minimal
lci run --json --no-cache; echo "exit $?"               # 0
unshare -rn lci run --json --no-cache; echo "exit $?"   # 1
unshare -rn rustup run 1.90.0 rustc --version           # rustc 1.90.0
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), rustup 1.28.2. 5b2d0a9 has no Rust shim: the action is a gap and the job is green on the default toolchain.

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.


## le10: (low) `lci status` behind a login page (HTTP 200) says that GitHub does not have the commit (`pushed: false`, exit 0), and for each network error of `gh` the hint is `gh auth status`

Any repository; fixture `le-min-dotnetpage` has the helper for the network. Its HEAD is on GitHub.

**Expected:** an answer that is not from the GitHub API is an error, and a network error names the network.

**Actual (lci)**, `lci status --json` with a token set:

| api.github.com | answer |
|---|---|
| good | `"pushed": true` |
| sign-in page of a hotel or company network, status 200 | **`"ok": true`, `"pushed": false`, `"state": "pending"`**, exit 0. As text: `remote sankalphs/lci-difftest does not have HEAD` |
| proxy answers 503 or 403, or silent | `gh.api_failed`: `gh failed`, hint `gh auth status; then rerun the same command` |
| rate limit (HTTP 403 with `X-RateLimit-Remaining: 0`) | the message of GitHub, the same hint |

In row 2 the user or an agent will push again or look for a lost commit. In rows 3 and 4 the login is good, so the hint leads the wrong way.

**Likely cause:** `internal/gh/statuses.go:CommitExists` compares the body with the SHA and takes each other body for "does not exist". GitHub answers 422 for an unknown commit, which has its own branch, so a 200 with another body can be an error. `internal/gh/api.go:parseAPIError` knows only `error connecting to` as a network error; `gh` writes other texts for a proxy or a timeout.

**Repro** (`net/badnet.py <fault> <host> <command>` runs a command behind a small local proxy that spoils one host and passes all others. `page` makes a test CA that only this command trusts; it needs `openssl`.)

```sh
git clone -q --single-branch -b fx/le-min-dotnetpage https://github.com/sankalphs/lci-difftest.git r && cd r
export GH_TOKEN=dummy
python3 net/badnet.py page api.github.com lci status --json; echo "exit $?"          # pushed false, exit 0
python3 net/badnet.py status:503 api.github.com lci status --json; echo "exit $?"    # gh failed, hint gh auth status
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), gh 2.89.0. 5b2d0a9 gives the same `pushed: false` and the same hint.

Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.

## Filing (orchestrator)
- #1403-#1412 (le1 #1403, le2 #1404, le3 #1405, le4 #1406, le5 #1407, le6 #1408, le7 #1409, le8 #1410, le9 #1411, le10 #1412). All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones. Correction: le5 is main only (5b2d0a9 uses the saved commit after each failed git ls-remote), checked with 502, 503, 504 and 403. le6: a logging proxy got the whole cache archive.
