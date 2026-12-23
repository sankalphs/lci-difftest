# NW: what a job leaves in the home folder and what the next job or run finds there (Linux only)

lci main e0abca6 against GitHub-hosted runners, 2026-12-23. ADRs read: 0076, 0082, 0087, 0088, 0109, 0122, 0138, 0139, 0144, 0175 (0087: "a file in `$HOME` stays for the next job" is a known gap; 0144: only `~/.gemrc`, `~/.m2/toolchains.xml`, the rustup settings and the global git config are put back). Not repeated: #45, #209, #1060 (docker images, compose), #1122, #1128, #1144, #1164, #1171, #1188.

Tools: `findings/nw_gen.py` (fixtures), `findings/nw_run.py` (several commits in one clone, private HOME, new-file list, control run with a new HOME), `findings/nw_gh.py`, `findings/nw_write.py` (issues). `nw_run.py` refuses fixtures with `npm -g`, `yarn link`, `sudo`, `apt-get`, and stops when a known file of the real home changes.

## Findings (texts in findings/issues-nw.json)

| Key | Fixture | Short |
|---|---|---|
| nw1 | nw-min-once | Setup steps that append to a config file or clone into `~` fail from the second run on (false red); cargo and pip of the user fail everywhere |
| nw2 | nw-min-userconfig | Settings that one job writes for the user apply to later jobs and runs (false green) |
| nw3 | nw-min-localrepo-a, -b | `mvn install` / `publishToMavenLocal` results stay in `~/.m2`: forgotten version bump and missing install pass, also with a new HOME |
| nw4 | nw-min-toolhome | A tool installed by one job is there for the next: missing install step passes |
| nw5 | nw-min-appstate-a, -b | The program under test finds its own files of an earlier run |

Comments: `nw_c1188.md` (pipx, pipx run, pip --user, pnpm dlx, ansible-galaxy), `nw_c1122.md` (Gradle build cache).

lci says nothing in any of these cases: `gaps` and `warnings` are empty, parity is `complete`.

## Table per tool

"Read later" = a later job, run or commit reads it. I = `--isolate`, H = `--hosted`, S = default. Wrong results are bold.

| Tool | Usual command | Written to | Read later | Result against GitHub | Modes run |
|---|---|---|---|---|---|
| Maven | `mvn install` | `~/.m2/repository` (Java home, not `$HOME`) | yes | **false green** (nw3) | S I H |
| Gradle | `publishToMavenLocal` | `~/.m2/repository` | yes | **false green** (nw3) | S I H |
| Gradle | `org.gradle.caching=true`, `gradle build` | `~/.gradle/caches/build-cache-1` | yes | **false green**, `:test FROM-CACHE` (comment #1122) | I H (local copy, see below) |
| Gradle | `>> ~/.gradle/gradle.properties` | the file | yes | **false green** (nw2) | S I H |
| cargo | `>> ~/.cargo/config.toml` | the file | yes | **false red** from run 2, cargo of the user fails (nw1) | S I H |
| cargo | `cargo install --path` | `~/.cargo/bin` | yes | missing install **false green** (nw4); the same version is built again, correct | S I H |
| Go | `go env -w GOFLAGS=-mod=mod` | `~/.config/go/env` | yes | **false green** (nw2) | S I H |
| Go | `go install ./tool` | `~/go/bin` | yes | **false green** (nw4) | S I H |
| npm | `npm config set legacy-peer-deps true` | `~/.npmrc` | yes | **false green** (nw2) | S I H |
| npm | `npx ./x.tgz`, `npm install ./x.tgz` | `~/.npm/_npx`, `_cacache` | yes | correct | S I H |
| npm | `npm install -g` with the Node of the machine | prefix of that Node | yes | documented (ADR 0138), not a finding; see rule slips | - |
| pnpm | `pnpm dlx ./x.tgz` | `~/.cache/pnpm/dlx` | yes | **false green** (comment #1188) | S I H |
| pnpm | `pnpm add ./x.tgz` | `~/.local/share/pnpm` | yes | correct | S I H |
| bun | `bun add ./x.tgz` | `~/.bun/install/cache` | yes | correct | S I H |
| yarn 1 | `yarn link` | `~/.config/yarn/link` (as root: `/usr/local/share/.config`) | yes | second job without the link passed in I and H; GitHub red (run 51439659450). Removed from the fixture, because as root it writes in a system folder | I H |
| pip | `>> ~/.config/pip/pip.conf` | the file | yes | **false red** from run 2, pip of the user fails (nw1) | S I H |
| pip | `pip install --user x.whl`, system Python | `~/.local/lib/python3.x` | yes | **false green**: missing install (nw4), same version (comment #1188) | S I H |
| pip, tox | sdist of the project | `~/.cache/pip/wheels` | no | correct (built again each time) | S I H |
| pipx | `pipx install .`, `pipx run --spec` | `~/.local/share/pipx`, `~/.cache/pipx` | yes | **false green** (comment #1188) | S I H |
| uv | `uv tool install .` | `~/.local/share/uv` | yes | correct | S I H |
| uv | `uv venv ~/.venvs/ci` | that folder | yes | **false red** from run 2 (nw1) | S I H |
| ansible | `ansible-galaxy collection install x.tar.gz` | `~/.ansible/collections` | yes | **false green** (comment #1188) | S I H |
| conan | `conan create`, `conan install` | `~/.conan2` | yes | **false green** (nw4) | S I H |
| Ruby | `gem install --user-install x.gem` | `~/.local/share/gem` | yes | missing install **false green** (nw4); same version correct | S I H |
| Ruby | `bundle config set --global without test` | `~/.bundle/config` | yes | **false red** (nw2) | S I H |
| Composer | `composer global require` | `~/.config/composer` | yes | **false green** (nw4) | S I H |
| Composer | `artifact` repository | `~/.cache/composer` | no | correct with I and H; with S the old `vendor` of the work tree is used (known: one work tree) | S I H |
| AWS SDK | `>> ~/.aws/credentials` | the file | yes | **false red** from run 2 (nw1) | by hand |
| git | `git clone <url> ~/tool` | that folder | yes | **false red** from run 2 (nw1) | S I H |
| shell | `>> ~/.bash_profile`, `bash -l` | the file | yes | **false green** (nw2); a new `~/.bash_profile` hides `~/.profile` (by hand) | S I H |
| script | copy to `~/.local/bin` | the folder | yes | **false green** (nw4) | S I H |
| own program | config in `~/.config` | the folder | yes | **false green** (nw5) | S I H |
| Playwright | `npx playwright install` | `~/.cache/ms-playwright` | - | GitHub: missing install is red (nw-min-toolhome); lci not measured, the download host is refused here | - |

5b2d0a9 (`--isolate`) gives the same wrong results for nw1 to nw5 and for the five tools of the #1188 comment, so nothing here is "(main only)".

The repro scripts of nw1 to nw5 were run as written, each with a new HOME.

## Not verified

- Windows and macOS. `--parallel` for these fixtures.
- Playwright and Cypress in lci. Not tried: sbt and coursier, conda and mamba, pre-commit, nox, Terraform plugin cache, Helm, ccache and sccache, corepack, Go workspace file and replaced modules, cargo git dependencies, Maven SNAPSHOT versions and settings.xml. Docker is in #1060; gh, aws, gcloud, kubectl and ssh logins are in #1164.
- cargo in the shared mode was not judged: the runner script keeps old file times, so cargo did not build again (an effect of the script).
- The possible fixes named in the issues, where they say "not tested".
- nw-min-gradlecache in lci with JUnit from Maven Central: it answered 429 or "not found" to this machine in each try. Measured with a copy that takes JUnit 4 from the Gradle installation; the rest is the same. 5b2d0a9 not run there.

## GitHub branches

Final: fx/nw-min-once, fx/nw-min-userconfig, fx/nw-min-localrepo-a, -b, fx/nw-min-toolhome, fx/nw-min-appstate-a, -b, fx/nw-min-gradlecache-a, -b, fx/nw-samever-a, -b. No other branches were made. `nw-min-toolhome` writes to `~/.cargo/bin`, `~/go/bin` and more: only with a private HOME.

## Rule slips

1. **`npm -g` on the machine.** Earlier versions of nw-samever and nw-min-toolhome had `npm install -g pnpm@10.12.1` and `npm install -g yarn@1.22.22`. setup-node of lci main uses the Node of the machine, so they wrote into the global folder of that Node. pnpm there is now 10.12.1; **the version before is not known**. yarn is 1.22.22 (NS had noted the same version). Not repaired, because that needs another global install. The published branches no longer have these steps.
2. **Real `~/.m2` and `~/.gradle`.** The first Maven and Gradle run used a private HOME, but Java ignores `HOME`. It made `~/.m2/repository/example/nw` in the real home (28 small files) and changed lock, journal and cache files below the real `~/.gradle`. Later runs set `-Duser.home` and `GRADLE_USER_HOME`.
3. `yarn link` as root made the link `/usr/local/share/.config/yarn/link/nwlib` (and the folder `.config`); its target is removed.
4. The real `~/.bun/install/cache` has two entries of the test package `nwslug` (`BUN_INSTALL` was set in my shell), and `pip install` by hand wrote some files in the real `~/.cache/pip`.

Points 1 to 4 are outside dt/nw, so nothing there was deleted or put back.

## Filing (orchestrator)
- nw1-nw5 are #1189-#1193, comments on #1188 and #1122. Repeated on e0abca6 with `--isolate` (nw3 also `--hosted`, nw5 also on 5b2d0a9), each with a private HOME and `-Duser.home`.
- The first forms of two fixtures ran `npm install -g` and changed pnpm and yarn of the test machine. The published forms do not.
