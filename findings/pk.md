# PK: real-world style codebases in many languages, lci main e0abca6

Linux only (Ubuntu 24.04 host). 17 codebases with green paths and planted failures; the target is the glue between jobs, tools and actions.
Default runs share one workspace between jobs (design), so the job comparison uses an extra `--isolate` leg where noted.

## 1. A runtime token that an action exports for later `run:` steps gets 401 "the token is not valid": sccache-action + cargo build is red, turbo cache misses every time, no gap

- Key pk2. OS: linux. Fixture `pk-min-rttoken`.
- Duplicate check: #161 and #520 (closed) added the services for the action step itself; no issue covers later steps.

On GitHub `ACTIONS_RUNTIME_TOKEN` works for the whole job. Actions export it with `ACTIONS_RESULTS_URL` so that later `run:` steps can use the cache service (`mozilla-actions/sccache-action`, `crazy-max/ghaction-github-runtime`), or start a server in one step that the next steps use (`rharkor/caching-for-turbo`). In lci the token stops working when the node action step ends.

Minimal workflow (fixture `pk-min-rttoken`; `./expose` is a local node24 action that appends `ACTIONS_RESULTS_URL` and `ACTIONS_RUNTIME_TOKEN` to `$GITHUB_ENV`):

```yaml
on: push
jobs:
  use:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./expose
      - env: { KEY: 'pk-${{ github.run_id }}', V: 'abab...ab' }   # 64 characters
        run: |
          curl -sS -o out.json -w '%{http_code}' -X POST -H "Authorization: Bearer $ACTIONS_RUNTIME_TOKEN" \
            -H 'Content-Type: application/json' -d "{\"key\":\"$KEY\",\"version\":\"$V\"}" \
            "${ACTIONS_RESULTS_URL%/}/twirp/github.actions.results.api.v1.CacheService/CreateCacheEntry"
```

**Expected (GitHub):** create 200, upload 201, finalize 200, lookup 200, and the content comes back: https://github.com/sankalphs/lci-difftest/actions/runs/51250754954

**Actual (lci):** each call gets 401 `{"code":"unauthenticated","msg":"the token is not valid"}`.

With real actions:

- `pk-rust-sccache` (`mozilla-actions/sccache-action@v0.0.9`, then `cargo build` with `RUSTC_WRAPPER=sccache` and `SCCACHE_GHA_ENABLED=true`): GitHub builds and the second job has a cache hit (https://github.com/sankalphs/lci-difftest/actions/runs/51250533128). lci fails the first `cargo build` with exit code 101: `sccache: error: Server startup failed: cache storage failed to read: ... "the token is not valid"`. This is a false red.
- `pk-ts-turbo` (`rharkor/caching-for-turbo@v2.2.1`, two jobs): GitHub shows `Cached: 4 cached, 4 total` in the second job (https://github.com/sankalphs/lci-difftest/actions/runs/51251231138). lci with `--isolate` shows `Cached: 0 cached, 4 total`; the log of the action has the 401. The jobs are green, so the loss is silent.

`result.json` has no gap and `parity.status` is `complete` in each case.

ADR 0132 states the rule ("the service accepts only the whole token of a running step"), but it does not name this effect. If the rule stays, a gap or a warning would help. If the token lives until the end of the job (after the post steps), these cases can work; sccache also needs protobuf requests (separate finding, `pk-min-sccachepb`).

**Likely cause:** `internal/shims/results.go:Done` deletes the token at the end of each action script; `twirp` and `cacheTwirp` (`results_cache.go`) then find no job for it.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pk-min-rttoken   # pushes fx/pk-min-rttoken, runs lci, compares
# or by hand
git clone -q -b fx/pk-min-rttoken https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pk-min-rttoken
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not a regression: 5b2d0a9 fails too (it has no such service for this step: the first call cannot connect).

## 2. Local cache service answers protobuf requests with 400 "malformed": sccache with SCCACHE_GHA_ENABLED cannot start, cargo build is red

- Key pk3. OS: linux. Fixture `pk-min-sccachepb`.
- Duplicate check: no open or closed issue has "protobuf" or "sccache".

The results service of GitHub accepts Twirp requests as JSON and as `application/protobuf`. `@actions/cache` sends JSON; the GitHub Actions backend of sccache (OpenDAL `ghac`) sends protobuf. lci reads each body as JSON.

Minimal workflow (fixture `pk-min-sccachepb`). `./build` is a local node24 action that runs `cargo build` two times with `RUSTC_WRAPPER=sccache` and `SCCACHE_GHA_ENABLED=true` inside its own step, so the runtime token is valid (this keeps it apart from the token finding, `pk-min-rttoken`):

```yaml
on: push
jobs:
  use:
    runs-on: ubuntu-latest
    env: { SCCACHE_GHA_VERSION: 'pk-${{ github.run_id }}', CARGO_INCREMENTAL: 0 }
    steps:
      - uses: actions/checkout@v4
      - uses: mozilla-actions/sccache-action@v0.0.9
        with: { version: v0.10.0, disable_annotations: true }
      - uses: ./build
```

**Expected (GitHub):** both builds exit 0, one write and one cache hit: https://github.com/sankalphs/lci-difftest/actions/runs/51250882877

**Actual (lci):** both builds exit 101:

```
sccache: error: Server startup failed: cache storage failed to read: Unexpected (permanent) at read =>
  {"code":"malformed","msg":"invalid character '\x12' looking for beginning of value"}
  uri: http://127.0.0.1:<port>/twirp/github.actions.results.api.v1.CacheService/GetCacheEntryDownloadURL
  response: status: 400
```

`result.json` has no gap for it.

**Likely cause:** `internal/shims/results_cache.go:cacheTwirp` uses `json.NewDecoder(r.body)` and never reads `Content-Type`; the reply is always JSON. `internal/shims/results.go:twirp` (ArtifactService) has the same code; that service was not tested with protobuf.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pk-min-sccachepb   # pushes fx/pk-min-sccachepb, runs lci, compares
# or by hand
git clone -q -b fx/pk-min-sccachepb https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pk-min-sccachepb
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not a regression: the build also exits 101 on 5b2d0a9.

## 3. (low) Signed cache download URL ignores `Range` / `x-ms-range` (200 with the whole file, GitHub 206 with the part) and answers HEAD with 404

- Key pk4. OS: linux. Fixture `pk-min-blobrange`.
- Duplicate check: no issue covers range or HEAD requests to the local service.

Minimal workflow (fixture `pk-min-blobrange`). `./act` is a local node24 action that saves the 11 bytes `hello world` through the cache service and then reads the signed download URL with `fetch`:

```yaml
on: push
jobs:
  use:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./act
```

| request to `signed_download_url` | GitHub | lci |
|---|---|---|
| GET, `range: bytes=6-` | 206, `content-range: bytes 6-10/11`, `world` | 200, no `content-range`, `hello world` |
| GET, `x-ms-range: bytes=0-3` | 206, `hell` | 200, `hello world` |
| HEAD | 200, `content-length: 11` | 404 |

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51251103841

**Actual (lci):** see the table. A client that asks for a part and does not check for status 206 gets wrong bytes with no error. No real action was seen to fail from this: the downloads of `@actions/cache` in the other fixtures work.

**Likely cause:** `internal/shims/results_cache.go:cacheDownload` always writes `200 OK` and the whole file, and never reads the range headers; the request routing has no HEAD for the signed URL.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pk-min-blobrange   # pushes fx/pk-min-blobrange, runs lci, compares
# or by hand
git clone -q -b fx/pk-min-blobrange https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pk-min-blobrange
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not a regression: on 5b2d0a9 this action fails earlier (no usable cache service).

## 4. (low) Default step name `Run <script>` shows github.job, job.status, github.workspace and github.action; GitHub leaves them empty in the name

- Key pk1. OS: linux. Fixture `pk-min-defname`.
- Duplicate check: #202, #204 and #413 (closed) cover raw text and explicit names only.

```yaml
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - run: echo "job=${{ github.job }} status=${{ job.status }}"
      - name: named ${{ github.job }}/${{ job.status }}
        run: echo "job=${{ github.job }} status=${{ job.status }}"
      - run: test "${{ github.job }}" = deploy
      - if: always()
        run: echo "after ${{ job.status }} ${{ github.job }} ${{ github.workspace != '' }} ${{ github.action }}"
```

| step | GitHub name | lci main name |
|---|---|---|
| 1 | `Run echo "job= status="` | `Run echo "job=build status=success"` |
| 2 | `named /` | `named /` |
| 3 | `Run test "" = deploy` | `Run test "build" = deploy` |
| 4 | `Run echo "after   false "` | `Run echo "after failure build true __run_4"` |

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51249961249

**Actual (lci):** see the table. Only the names differ: the scripts, conclusions and exit codes are equal. `failures[].step_name` has the same text, so a tool that joins lci failures to GitHub steps by name misses them.

An explicit `name:` is correct since #413 and #204; the default name of #202 did not get the same rule.

**Likely cause:** `internal/runner/step.go`, start of a step: the `name:` branch evaluates with `planner.ServerContext(&c)` and `JobStatusUnset`; the default-name branch calls `expr.InterpolateString(s.Run, &c)` with the run-time context.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pk-min-defname   # pushes fx/pk-min-defname, runs lci, compares
# or by hand
git clone -q -b fx/pk-min-defname https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pk-min-defname
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not marked as a regression: 5b2d0a9 differs in another way (it shows the raw `${{ }}` text in a default name).

## Fixtures

| area | fixture | GitHub run | result |
|---|---|---|---|
| C, make, sanitizers, gcov | pk-c-make | https://github.com/sankalphs/lci-difftest/actions/runs/51244652643 | match with --isolate, except env gaps (no clang ASan runtime, core limit, gcc patch level) |
| C++, CMake presets, clang-tidy | pk-cpp-cmake | https://github.com/sankalphs/lci-difftest/actions/runs/51244657885 | match |
| Bash (bats, shellcheck) and PHP | pk-bash-php | https://github.com/sankalphs/lci-difftest/actions/runs/51244919313 | match except TERM (ADR 0032); --isolate checked for conclusions only |
| TypeScript, npm workspaces | pk-ts-mono | https://github.com/sankalphs/lci-difftest/actions/runs/51244926578 / https://github.com/sankalphs/lci-difftest/actions/runs/51244926630 | match with --isolate, except names of called matrix legs (#886) and the clone folder name |
| TypeScript, turbo remote cache | pk-ts-turbo | https://github.com/sankalphs/lci-difftest/actions/runs/51251231138 | default: match; --isolate: DIFF, finding pk2 |
| Python, uv, mypy, coverage | pk-py-uv | https://github.com/sankalphs/lci-difftest/actions/runs/51244932146 | match with --isolate |
| Go, go.work, generate, race | pk-go-work | https://github.com/sankalphs/lci-difftest/actions/runs/51245342321 | match with --isolate, except toJSON key order (ADR 0117) |
| Rust workspace, clippy, xtask | pk-rust-ws | https://github.com/sankalphs/lci-difftest/actions/runs/51245621277 | match |
| Rust with sccache | pk-rust-sccache | https://github.com/sankalphs/lci-difftest/actions/runs/51250533128 | DIFF, findings pk2 and pk3 |
| Java, JPMS, jshell, no build tool | pk-java-plain | https://github.com/sankalphs/lci-difftest/actions/runs/51246347374 | match with --isolate |
| Lua, Tcl, SQL, awk, perl shells | pk-distro-langs2 | https://github.com/sankalphs/lci-difftest/actions/runs/51248417078 | match with --isolate |
| Git and release tools, protobuf code | pk-git-release | https://github.com/sankalphs/lci-difftest/actions/runs/51246815351 | match with --isolate, except the git identity of the harness |
| AssemblyScript, WebAssembly | pk-wasm-as | https://github.com/sankalphs/lci-difftest/actions/runs/51246821706 | match |
| Action mix (retry, bats, just, ccache, pages) | pk-actions-mix | https://github.com/sankalphs/lci-difftest/actions/runs/51246827862 | match with a dummy token; exit code -1 against 1 is #494 |
| Reusable workflows, dotenv, heredocs | pk-flow | https://github.com/sankalphs/lci-difftest/actions/runs/51248423829 | reported gap unsupported:reusable-workflow (ADR 0078), rest match except pk1 |
| same, static call matrix | pk-flow2 | https://github.com/sankalphs/lci-difftest/actions/runs/51250120338 | same reported gap; --isolate not run |
| Problem matchers: gcc, rustc, mypy, pytest, php, eslint, tsc, go | pk-matchers2 | https://github.com/sankalphs/lci-difftest/actions/runs/51251759043 | conclusions match; 4 annotations differ, see below |

## Seen, not filed

- pk-matchers2: GitHub has 3 more pytest annotations (`test_cmp`, `test_key`, `ERROR at setup of test_err`) and 1 more PHP annotation. The PHP one is an env difference (Xdebug on the image prints another text). The pytest ones come from a lookahead `(?!)` in the pattern of the fixture: Go cannot compile it, so the matcher never matches. This is a documented limit (ADR 0137, ADR 0176). Reduced in `pk-min-matcherempty` (https://github.com/sankalphs/lci-difftest/actions/runs/51252332827): patterns for empty lines without a lookahead match in lci as on GitHub.

## Not verified

- A docs-tools and marketplace-actions fixture (hugo, mdbook, markdownlint, mise, rust-cache, cargo-install, junit-report) was planned but not made: the permission check of the session refused the command that writes and runs it. There is no result for these actions.
- pk2 and pk3 were not tested with buildx `type=gha`. Protobuf was not tested against the artifact service.
- Windows and WSL.

## Branches to delete (remote deletes are refused here)

- Obsolete, no finding uses them: `fx/pk-distro-langs`, `fx/pk-matchers` (invalid YAML), `fx/pk-min-exporttoken` (bad `version` value, replaced by `pk-min-rttoken`).
- No tags were made.
