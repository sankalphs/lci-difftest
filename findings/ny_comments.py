V = '\n\nlci main e0abca6, Linux (Ubuntu 24.04).'
C['1122'] = """`bazel test` gives the same false green. Bazel keeps the result of a test in `~/.cache/bazel/_bazel_<user>/<hash of the workspace path>`, with a key of the declared inputs only. With `--isolate` a job leg has the same workspace path in each run, so the next commit finds that result.

Fixtures `ny-min-bazeltest-a` and `-b`: an `sh_test` reads `prices.csv` beside its script (through `readlink -f "$0"`), and `data = [...]` of the BUILD file does not name the file. `b` changes only `prices.csv` to a wrong price.

- GitHub: `a` green (""" + R + """51451130793), `b` red (""" + R + """51451138556).
- lci, `a`, then `b` with `lci run --isolate`: both green. The log of `b` has `//:price_test (cached) PASSED` and `Executed 0 out of 1 test`. No warning, no gap, parity `complete`.

A forgotten `data` entry is exactly the mistake that a fresh machine finds.

With a new home folder and no earlier run, lci is red on `b` too, so the cache in the home folder is the cause. `--output_user_root` in the temp folder of the leg should separate the runs, at the price of a full build each time (not tested).""" + V + """ Bazel 7.4.1. `--hosted` gives the same, and so does 5b2d0a9 with `--isolate`."""
C['1188'] = """Two more tools do this, both with `--isolate`.

| Tool | Job | Commit with the change | GitHub | lci after a good run | Where the old content comes from |
|---|---|---|---|---|---|
| Dhall 1.42.2 | `dhall type --file services.dhall`; the file imports `./sizes.dhall sha256:...` | `sizes.dhall` changes, the hash is not updated | failure, integrity check (""" + R + """51449491751) | **success** | `~/.cache/dhall/<hash>`: a frozen import with a known hash is not read from its file |
| Ivy 2.5.2 with Ant | `ivy:publish` of a library to a folder of the project, then `ivy:retrieve` in the app and its test | bug in the library, same revision 1.0 | failure (""" + R + """51448368612) | **success** | `~/.ivy2/cache/<org>/<module>` |

The good commits are green on GitHub (""" + R + """51449472767 and """ + R + """51448361949).

For Dhall there is a second effect: the later steps and jobs work with the old values. In my test the matrix of the `deploy` job came from the old `sizes.dhall`, so `replicas` was 1 where the file says 2.

Fixtures `ny-lang-a`, `ny-lang-c` (workflow `dhall.yml`) and `ny-jvm-a`, `ny-jvm-b` (workflow `ant.yml`). Both are wrong with `--isolate` and `--isolate --parallel 3`. No warning, no gap.

Not affected (same kind of test): a Maven `1.0-SNAPSHOT` that the job deploys to a `file://` repository of the project and the app takes from there (`ny-min-snapshot-a`, `-b`: red in both, GitHub """ + R + """51452539047).

`XDG_CACHE_HOME` for Dhall and `-Divy.cache.dir` for Ivy in the temp folder of the leg would separate them (not tested).""" + V + ' 5b2d0a9 gives the same two wrong results with `--isolate`. With a new home folder both are red, so the home folder is the only cause.'
C['1191'] = """CMake has a registry like this, and it finds a library that another job built. `export(PACKAGE x)` in a project with `cmake_minimum_required` below 3.15 writes the path of the build folder to `~/.cmake/packages/x/`, and `find_package(x)` looks there.

Fixture `ny-min-cmakereg`: job `lib-and-app` builds the library and then the app; job `app-only` (`needs: lib-and-app`) builds only the app.

- GitHub (""" + R + """51452091463): `app-only` fails, there is no `nyaddConfig.cmake`.
- lci with `--isolate`: `app-only` passes, also in the first run. It links the library in the slot of the other job. No warning, no gap.

The entry stays after the run: `~/.cmake/packages/nyadd/` names a folder below `lci-slots`, so a later build of the user takes the library from there too: `cmake -S app -B build` in another folder found it in the slot (checked with the same private home).

`CMAKE_EXPORT_NO_PACKAGE_REGISTRY` and `CMAKE_FIND_USE_PACKAGE_REGISTRY` are variables of the project and not of the environment, so a home folder of its own is the clean way for a leg.""" + V + ' 5b2d0a9 behaves the same.'
C['1081'] = """`sccache` does the same without a home folder: its server listens on the fixed port 4226 of the machine, and a client takes the server that is there, with the cache folder and the counters of whoever started it.

Fixture `ny-min-sccache` (matrix `debug` and `release`, `SCCACHE_DIR: ${{ github.workspace }}/.sccache`; compile, wait for the tests, compile again; then one compilation and one hit are expected). GitHub: both legs green, """ + R + """51452804224.

| lci | debug | release | |
|---|---|---|---|
| `--isolate` | success | success | |
| `--isolate --parallel 2` (2 of 2) | **failure** | success | 2 misses instead of 1; the objects go to `.sccache` in the slot of the other leg, the own `.sccache` is not there, so an `actions/cache` step would save nothing |
| `--isolate`, the developer has a server running (1 run) | **failure** | **failure** | the server writes to `~/.cache/sccache` of the developer |

A developer who builds with `RUSTC_WRAPPER=sccache` always has such a server for ten minutes after a build. `sccache --stop-server` at the end of a job stops the server of the developer or of the other leg.

`SCCACHE_SERVER_PORT` (or `SCCACHE_SERVER_UDS`) with a value of its own for each leg would fix it (not tested).""" + V + ' sccache 0.9.1. 5b2d0a9 was not run.'
