# LW: the test workflows of the official actions themselves

lci main e0abca6, Linux only (Ubuntu 24.04), 2026-12-24. Old baseline 5b2d0a9; "batch13" is the branch of an open pull request.

Source: the e2e workflows, READMEs, `docs/advanced-usage.md` and `action.yml` of actions/checkout, cache, upload-artifact, download-artifact, setup-node, setup-python, setup-go, setup-java, setup-dotnet and github-script. Each Linux e2e job that needs no private registry, GHES or write access is a step group in one of nine fixtures; big matrices are cut to the edges. The fixtures are made by `findings/lw_gen.py`, run and compared by `findings/lw_drv.py` (`local`, `gh`, `cmp`).

## Numbers

| fixture | tags | GitHub jobs | steps | `uses: actions/*` | markers | differences (`--isolate`) | GitHub run |
|---|---|---|---|---|---|---|---|
| lw-co | checkout v3 to v7 | 8 | 291 | 65 | 420 | 9 | https://github.com/sankalphs/lci-difftest/actions/runs/51594553204 |
| lw-cache | cache v3 to v6 | 13 | 201 | 56 | 86 | 3 (hosted) | https://github.com/sankalphs/lci-difftest/actions/runs/51593923924 |
| lw-art | upload v4 to v7, download v4 to v8 | 12 | 429 | 157 | 534 | 19 (#951, the skip-decompress gap, one path) | https://github.com/sankalphs/lci-difftest/actions/runs/51594545070 |
| lw-ghs | github-script v6 to v9 | 4 | 280 | 132 | 256 | 0 | https://github.com/sankalphs/lci-difftest/actions/runs/51593836681 |
| lw-node | setup-node v3 to v7 | 24 | 410 | 96 | 267 | 78 | https://github.com/sankalphs/lci-difftest/actions/runs/51593520308 |
| lw-python | setup-python v4 to v7 | 11 | 263 | 63 | 226 | 140 | https://github.com/sankalphs/lci-difftest/actions/runs/51594261776 |
| lw-go | setup-go v4 to v7 | 9 | 217 | 52 | 429 | 308 | https://github.com/sankalphs/lci-difftest/actions/runs/51594268834 |
| lw-java | setup-java v3 to v6 | 13 | 328 | 83 | 790 | 176 | https://github.com/sankalphs/lci-difftest/actions/runs/51595172068 |
| lw-dotnet | setup-dotnet v3 to v6 | 15 | 271 | 62 | 213 | 164 | https://github.com/sankalphs/lci-difftest/actions/runs/51594284869 |

A difference is one marker, output or step, not one problem. The large numbers of the setup actions are mostly paths and patch versions (3.12.3 against 3.12.16), the empty v7 outputs of setup-go, the line breaks of `settings.xml`/`toolchains.xml`, and the SDKs of the GitHub image. I read them by group, not one by one.

Modes: `--isolate` for all nine; default for all but lw-dotnet; `--hosted` for lw-co, lw-cache, lw-art and lw-ghs only (the others would write into the tool cache). Hosted gives the same differences as `--isolate` for lw-co and lw-art and none for lw-ghs. In default mode the extra differences come from the shared workspace (`mkdir` of a folder that another job made, `path:` of checkout is a gap): ADR 0079 and 0082.

## Problems

1. **lw1** (main only; also in batch13): setup-python v6 and later only warn in the post step when the cache folder does not exist; lci fails the job for every tag. Fixture `lw-min-pipcache`, https://github.com/sankalphs/lci-difftest/actions/runs/51596303002.
2. **lw2** (not main only; also in batch13): setup-python v7.1 `mirror` and `mirror-token` are ignored without a note. Fixture `lw-min-pymirror`, https://github.com/sankalphs/lci-difftest/actions/runs/51596318820.
3. **Comment for #1314** (main only; also in batch13): checkout@v3 applies `filter`, which v3 does not declare. Fixture `lw-min-v3filter`, https://github.com/sankalphs/lci-difftest/actions/runs/51598023831.

## Known, confirmed by a promise of the action

- #1433: a Go release candidate in the tool cache is taken for `1.25`. Found again here before I saw the issue. Two more forms: `go-version-file: go.mod` with `go 1.25`, and two setup-go steps in one job (GitHub green in both). Fixture `lw-min-gopre`, https://github.com/sankalphs/lci-difftest/actions/runs/51596564408. `stable`, `oldstable`, `1` and `xx` also ran 1.25rc3 after the rc in lw-go.
- #951: download-artifact v4 and v7 fail on an artifact made with `archive: false`; lci passes.
- #1320: checkout@v3 without `sparse-checkout` after a sparse checkout keeps the sparse tree.
- #901: setup-dotnet `cache: true` checks (lock file, NuGet folder). GitHub fails the post step here also with v6.
- #443: setup-java `verify-signature`. New detail: `verify-signature: true` with a wrong `verify-signature-public-key` fails on GitHub and passes in lci with no note.
- #1042: no deprecation warning for `save-always` of cache.
- setup-go v7 outputs `GOPATH`, `GOROOT`, `GOCACHE` ... are empty (ADR 0116, `findings/wx.md`).

## Low, not filed

- setup-node v7.2 `allow-alpha: true` with `27`: GitHub installs 27.0.0-alpha. lci warns "requested node 27, found 22" and reports the gap `failure:version-mismatch`, so nothing is hidden, but the input has no code.
- setup-java@v3: GitHub warns "setup-java v3 is deprecated ..."; lci has this warning for v4 only.
- `cache-matched-key` on a miss: lci gives an empty output, cache v3 to v6 give none; setup-node v7 is the other way round. Visible only in `toJSON(steps.x.outputs)`.
- checkout `lfs: true`: GitHub leaves `filter.lfs.*` in the local git config; lci does not (it notes that LFS files are not fetched). A later `git add` of an LFS file would then depend on the global config of the host. Not tested.
- setup-java writes the XML header of `settings.xml` and `toolchains.xml` on one line, GitHub on three. The content is the same.
- Error texts have other words in a few places (`input key is required` against `Input required and not supplied: key`).

## Inputs and outputs

H = has the effect of GitHub, C = value is checked, N = note, G = gap or warning with a gap, S = silent, D = different by design. The status comes from the runs above; "(code)" means that I only read the source.

| action | input | lci |
|---|---|---|
| checkout | repository, ref (another repository or commit), github-server-url | G |
| | path | H with `--isolate`, G in default mode |
| | clean, sparse-checkout, sparse-checkout-cone-mode, fetch-depth, fetch-tags, submodules, set-safe-directory, persist-credentials | H (persist-credentials: N without a token) |
| | filter | H for v4 and later, N; wrong for v3 (comment for #1314) |
| | lfs | N |
| | show-progress, token | H / used only for the credentials |
| | ssh-key, ssh-known-hosts, ssh-strict, ssh-user | S for the last three (code); not run: needs a real key |
| | allow-unsafe-pr-checkout | S (code); not run: needs `pull_request_target` from a fork |
| | outputs ref, commit | H |
| cache, restore, save | path, key, restore-keys, enableCrossOsArchive, fail-on-cache-miss, lookup-only | H |
| | upload-chunk-size | S, no visible effect |
| | save-always | S (#1042) |
| | outputs cache-hit, cache-primary-key, cache-matched-key | H |
| upload-artifact, merge | name, path, if-no-files-found, compression-level, overwrite, include-hidden-files, archive, pattern, separate-directories, delete-merged | H, C |
| | retention-days | C, N |
| | outputs artifact-id, artifact-url, artifact-digest | H |
| download-artifact | name, artifact-ids, path, pattern, merge-multiple, digest-mismatch | H, C |
| | github-token, repository, run-id | N without a token |
| | skip-decompress | C, G when true |
| | output download-path | H |
| setup-node | node-version, node-version-file, mirror, mirror-token | H; an unknown version is G |
| | aliases `lts/*`, `latest`, `node` | N, the local node is used |
| | architecture | G when it is another one |
| | check-latest, registry-url, cache | N |
| | always-auth, scope | S; covered by the note of registry-url |
| | cache-dependency-path, package-manager-cache | C / H |
| | allow-alpha | S, but the version is G |
| | outputs node-version, cache-hit | H |
| setup-python | python-version, python-version-file, update-environment, allow-prereleases, freethreaded, pip-version, pip-install | H; an unknown version is G |
| | architecture | G when it is another one |
| | cache, check-latest | N; the post step of `cache` is wrong for v6 and later (**lw1**) |
| | cache-dependency-path | C |
| | **mirror, mirror-token** | **S (lw2)** |
| | pypy, graalpy versions | N (only CPython) |
| | outputs python-version, python-path, cache-hit | H |
| setup-go | go-version, go-version-file, go-download-base-url, cache, cache-dependency-path | H, C; pre-release #1433 |
| | aliases `stable`, `oldstable` | N |
| | architecture | G when it is another one |
| | check-latest | N |
| | outputs go-version, cache-hit | H; the nine outputs of v7.1 are empty (ADR 0116) |
| setup-java | java-version, java-version-file, jdkFile, jdk-file, set-default | H, C |
| | distribution, java-package, cache, gpg-private-key | N (a bad distribution fails, as on GitHub) |
| | architecture | G when it is another one |
| | check-latest, cache-jdk, force-download | C |
| | server-id, server-username, server-password, `*-env-var`, gpg-passphrase, settings-path, overwrite-settings, mvn-toolchain-id, mvn-toolchain-vendor | H below `runner.temp`; else N (ADR 0171) |
| | mvn-server-credentials, mvn-server-repository-origins, mvn-repositories, mvn-plugin-repositories, mvn-mirrors, mvn-repositories-include-central, mvn-repositories-prioritize-central | H, C |
| | problem-matcher | H |
| | verify-signature, verify-signature-public-key | S (#443) |
| | cache-path, cache-read-only | S (code); covered by the note of cache |
| | outputs distribution, version, path, cache-hit | H (cache-hit is always false) |
| setup-dotnet | dotnet-version, dotnet-quality, dotnet-channel, global-json-file, architecture | H, C; an unknown version is G |
| | skip-lts-prepass, check-latest | #902 |
| | source-url, workloads, cache | N; #901, #902 |
| | owner, config-file | S; covered by the note of source-url |
| | output dotnet-version | H; cache-hit is empty (#901) |
| github-script | script, github-token, debug, user-agent, previews, result-encoding, retries, retry-exempt-status-codes, base-url | H: the real action runs (`remote_actions: true`), a token is needed |
| | output result | H |

## Not verified

- macOS and Windows legs, GHES, private registries, jobs that write to a repository, `actions/toolkit`'s own unit tests.
- checkout `ssh-*` and `allow-unsafe-pr-checkout` (see the table); real publishing with Maven or npm.
- lw-dotnet: ci.dot.net and aka.ms are refused here, so dotnet-install used its other sources and the newest patch versions differ. Its job `runtime` fails here because the host has no dotnet (GitHub has one in the image); its job `source` fails on GitHub because of my own check step. lw-dotnet has no default-mode run.
- `--hosted` for the setup actions.
- lw-java job `vers` is red here only because of `_JAVA_OPTIONS` of this machine: java prints one more line, and `verify-java.sh` reads the first one.
- lw-python: pypy and graalpy are not compared beyond the note.
- lw-go job `cache` is red only in default mode: a `go.work` that another job made lies in the shared workspace (ADR 0079).

## Filing (orchestrator)
- #1478-#1479 (lw1 #1478, lw2 #1479). Comment #1314. All blocks repeated on three builds.
