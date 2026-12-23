#!/usr/bin/env python3
"""Writes findings/nh.md, issues-nh.json and nh_c<N>.md from the texts below (NH: native extensions and packaging)."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
VER = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".'
V1 = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not "(main only)": 5b2d0a9 gives the same for the cgo form. The `server` form could not be compared there, because the background server does not answer in the next step.'


def clone(fx, body):
    return ('**Repro**\n\n```sh\ngit clone -q -b fx/%s https://github.com/sankalphs/lci-difftest.git r && cd r\n'
            'git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/%s\n%s\n```\n\n' % (fx, fx, body))


def wf(fx):
    return '```yaml\n' + open(os.path.join(H, '..', 'fixtures', fx, '.github/workflows/ci.yml')).read().rstrip() + '\n```\n\n'


F = []


def add(key, fx, title, body):
    F.append({'key': key, 'fx': fx, 'title': title, 'body': body + (V1 if key == 'nh1' else VER), 'label': 'bug'})


add('nh1', 'nh-min-gotestcache',
    '`go test` prints `ok (cached)` for a commit that breaks the code: jobs without a restored Go cache use the Go test cache of the user, also with `--isolate`, `--hosted` and `--no-cache` (false green)',
    'Minimal workflow (fixture `nh-min-gotestcache`; the Go test calls the server and the script):\n\n' + wf('nh-min-gotestcache') +
    'Commit A is good. Commit C changes `server.py` (`total=6`) and `sum.sh` (`-`), so the code under test is broken for both tests.\n\n'
    '**Expected (GitHub):** A ' + RUN + '51401107840 (green), C ' + RUN + '51401130640: `server` (no setup-go) fails with exit code 1.\n\n'
    '**Not a difference:** job `script` uses setup-go, which restores `~/.cache/go-build` by default. In the run of C above GitHub also prints `(cached)` and passes. In an earlier push of the same commit the cache was not saved yet, and `script` failed: ' + RUN + '51398095927. So this issue is about jobs that do not restore a Go cache: no setup-go, `cache: false`, or a first run for the key.\n\n'
    '**Actual (lci):** run A, then C: exit 0, both jobs `ok example.com/api/e2e (cached)`. The tests of C did not run, and nothing in `warnings` or `gaps` says so. '
    'The same with `--isolate --no-cache`, `--isolate=false --no-cache`, `--isolate --parallel 3` and `--hosted --no-cache`. `lci push` isolates by default (ADR 0109), so it would post a green status (not run).\n\n'
    '**Cause:** Go reuses a test result when the test binary, its flags and the files and variables that the test itself opened are the same. It does not see what a subprocess, a server or a linked C library does. '
    'On GitHub a job without setup-go starts without this cache; here `~/.cache/go-build` of the user is used in each run (ADR 0122 counts on it: isolated Go legs on Linux "use the Go build and test caches").\n\n'
    '**Second form, cgo** (fixture `nh-min-cgolib`: `make -C native libfast.a`, then `go test ./...` with `#cgo LDFLAGS: -L${SRCDIR}/../native -lfast`). C changes `a + b` to `a - b` in the C file. '
    'GitHub: A ' + RUN + '51401142554 green, C ' + RUN + '51401159338: `test` (static library) and `shared` (`.so`) fail; `setupcache` passes from the setup-go cache, as above. lci: `test` and `shared` green in all modes.\n\n'
    'Other tests of this kind: a Go test that runs `docker`, `psql`, `python3` or a built binary, and end-to-end tests against a service of the job.\n\n'
    '**Likely fix:** in lci, `go test -count=1` and a new `GOCACHE` both give the result of GitHub (both checked). lci could keep the build cache and drop only the test results: `go clean -testcache` writes one time stamp (`testexpire.txt`) into the cache, '
    'but it does that for the user too; a `GOCACHE` of the leg that is filled from the one of the user would not. '
    'Place: `internal/runner/step.go:processEnv` (nothing there sets `GOCACHE`). At least a warning when a `go test` step prints `(cached)` in a job that restored no Go cache.\n\n' +
    clone('nh-min-gotestcache', 'git checkout -q HEAD~1 && lci run --json --isolate --no-cache    # A: exit 0\n'
          'git checkout -q - && lci run --json --isolate --no-cache         # C: exit 0, "(cached)"; GitHub: red\n'
          'GOCACHE=$(mktemp -d) lci run --json --isolate --no-cache         # C: exit 1'))

add('nh2', 'nh-min-gyp',
    '`reuse: [npm-ci]`: `npm ci` is skipped in a package with a `binding.gyp`, so the native addon is not built again: a broken C++ change passes, and with `--isolate` each new commit fails with "Cannot find module" (false green and false red)',
    'Minimal workflow (fixture `nh-min-gyp`, `.lci.yml` has `reuse: [npm-ci]`; `package.json` has no install script, `binding.gyp` is next to it):\n\n' + wf('nh-min-gyp') +
    'npm runs `node-gyp rebuild` in `npm ci` for a root package that has a `binding.gyp` and no `install` or `preinstall` script. So this package has an install script that `package.json` does not show.\n\n'
    '**Expected (GitHub):** commit A ' + RUN + '51396134367 green. Commit C changes `a + b` to `a - b` in `src/addon.c`: ' + RUN + '51396150315, `npm test` fails with exit code 1.\n\n'
    '**Actual (lci):**\n\n'
    '- Shared mode, A then C: exit 0. The log of step `npm ci` says `npm ci did not run; node_modules in . is the result of an npm ci with the same inputs`; the test loads `build/Release/addon.node` of commit A. `--no-cache` gives exit 1, as GitHub.\n'
    '- `--isolate`, A, then a commit without any change: exit 1, `Cannot find module \'./build/Release/addon.node\'`. The slot removed `build/`, and `npm ci`, which makes it, did not run. Each later commit fails too.\n'
    '- `--isolate` with `reuse: [npm-ci-snapshot]` (by hand, a project of the same form): the first run passes, the second fails in the same way.\n\n'
    '**Likely cause** (from reading the source): `internal/runner/reuse.go:lifecycleScript` looks only at `scripts` in `package.json`. ADR 0071 says that the step always runs when a manifest has an install script, because it can read any file. '
    'A `binding.gyp` next to a tracked `package.json` without `install`/`preinstall` (and without `"gypfile": false`) is such a script. Not checked: a workspace member with a `binding.gyp`.\n\n' +
    clone('nh-min-gyp', 'git checkout -q HEAD~1 && lci run --json --isolate=false    # A: exit 0\n'
          'git checkout -q - && lci run --json --isolate=false         # C: exit 0; GitHub: red\n'
          'git clean -fdxq && git checkout -q HEAD~1 && lci run --json --isolate    # A: exit 0\n'
          'git commit -q --allow-empty -m x && lci run --json --isolate            # exit 1; GitHub: green'))

add('nh3', 'nh-min-cachepath',
    '--isolate: jobs that pass a build folder or a `.venv` with actions/cache have different workspace paths: the job works in the workspace of the other job (false green), or CMake fails and files are installed in the wrong folder (false red)',
    'Minimal workflow (fixture `nh-min-cachepath`):\n\n' + wf('nh-min-cachepath') +
    '**Expected (GitHub):** ' + RUN + '51397918920. All jobs have the same workspace path. `test` fails with `No module named \'calc._fast\'` (planted: the compiled module is in `src/`, which the cache does not hold). `package` and `rebuild` pass.\n\n'
    '**Actual (lci run --isolate), all three wrong:**\n\n'
    '| job | GitHub | lci |\n|---|---|---|\n'
    '| `test` | failure | **success**, `DIFF::calc=../../../<slot of job install>/w/<repo>/src/calc/__init__.py` |\n'
    '| `package` | success | **failure**: `cmake --install` wrote `prefix/` into the slot of job `build` |\n'
    '| `rebuild` | success | **failure**: `The current CMakeCache.txt directory ... is different than the directory ... where CMakeCache.txt was created` |\n\n'
    'The slot of the first job is still there, so the absolute paths in the restored files (the editable install of pip, the shebangs of `.venv/bin`, `CMakeCache.txt`, an rpath) lead to it. The second job then tests the files of the first job, not its own checkout, and also writes into that folder. '
    'Same result in each of 4 runs (2 with the default, 2 with `--parallel 3`). `--hosted` gives the results of GitHub (2 runs). In shared mode only `test` is wrong (it passes).\n\n'
    '**Second form, no cache at all** (fixture `nh-min-reprosum`): two jobs build the same library, and the second compares the checksum with a job output of the first. `__FILE__` and the debug data hold the path. '
    'GitHub: ' + RUN + '51396208204 green; lci `--isolate`: exit 1 in each run.\n\n'
    '**Design:** ADR 0195 gives one path to the jobs that use artifacts, and lists "paths in other data that goes from job to job (for example `actions/cache`)" as not covered. It does not say that the job then reads and writes the workspace of another job. '
    '`lci push` isolates by default (ADR 0109), and a job that builds plus jobs that restore `build/`, `.venv` or `node_modules` is a common layout.\n\n'
    '**Likely cause** (from reading the source): `internal/runner/leg.go:sharesPath` counts only artifact steps.\n\n'
    '**Likely fix:** the rule of ADR 0195 also for jobs with `actions/cache`, `cache/save` or `cache/restore` whose `path:` is in the workspace, when two jobs of the run have the same path; or a warning that names both jobs. '
    'And empty the slot of a leg when the leg ends (move it to `prev` then), so that a path to it fails and does not work by chance.\n\n' +
    clone('nh-min-cachepath', 'lci run --json --no-cache --isolate    # test passes, package and rebuild fail\nlci run --json --no-cache --hosted     # as GitHub'))

add('nh4', 'nh-min-cargoenv',
    'lci started by cargo (`cargo xtask ci`, `cargo run`) gives `RUSTUP_TOOLCHAIN` of the user to the steps: the toolchain of dtolnay/rust-toolchain, `rust-toolchain.toml` and an MSRV matrix are ignored, all legs test stable (false green)',
    'Minimal workflow (fixture `nh-min-cargoenv`; `src/lib.rs` uses `u32::is_multiple_of`, which Rust 1.83 does not have as a stable function):\n\n' + wf('nh-min-cargoenv') +
    '`xtask/src/main.rs` runs `lci run --json --no-cache --isolate`; `.cargo/config.toml` has the usual alias `xtask`.\n\n'
    '**Expected (GitHub):** ' + RUN + '51396188159: `msrv (1.83.0)` and `pinned` fail with exit code 101, `msrv (stable)` passes. lci started from the shell gives the same.\n\n'
    '**Actual, lci started with `cargo xtask`:** exit 0. All jobs pass; `DIFF::rustc` is the stable version of the user in the 1.83.0 leg, and `pinned` too. `warnings` and `gaps` are empty. `--hosted` gives the same.\n\n'
    'The rustup proxy `cargo` sets `RUSTUP_TOOLCHAIN` for its children, and that variable wins over every other choice. The log of the rust shim says `RUSTUP_TOOLCHAIN is stable-... in the job env, so it selects the toolchain, not 1.83.0, as on GitHub`; it is not in the job env, it comes from the program that started lci. '
    'cargo also sets `CARGO`, `CARGO_MANIFEST_DIR`, `CARGO_PKG_*` and an `LD_LIBRARY_PATH` with `target/debug` of the user, so a step that forgets the path of its own shared library could find an old one there (not tested).\n\n'
    'This is #1092 (lci started by npm) with another program and another effect. An exported `RUSTUP_TOOLCHAIN` in a shell profile should do the same (not tested).\n\n'
    '**Likely cause:** `internal/runner/step.go:processEnv` starts from the whole environment of the lci process, and `internal/shims/rust.go:rustSelect` takes a `RUSTUP_TOOLCHAIN` from there as one of the workflow. '
    'lci could drop `RUSTUP_TOOLCHAIN`, `RUST_RECURSION_COUNT`, `CARGO`, `CARGO_MANIFEST_*` and `CARGO_PKG_*` of its own environment when `CARGO` and `CARGO_MANIFEST_DIR` are set, and the entries that cargo put into `LD_LIBRARY_PATH`; and the shim should look only at the env of the workflow.\n\n' +
    clone('nh-min-cargoenv', 'lci run --json --no-cache --isolate    # exit 1, as on GitHub (needs the toolchain 1.83.0: rustup downloads it)\ncargo xtask                            # exit 0'))

add('nh5', 'nh-min-makeci',
    'lci started by make (`make ci`) gives make\'s own variables to the steps: `echo "version=$(make version)" >> $GITHUB_OUTPUT` fails with "Invalid format" (false red), and `make ci WERROR=0` changes each make of the workflow (false green)',
    'Minimal workflow (fixture `nh-min-makeci`; the `Makefile` has the targets `version`, `app` and `ci: ; lci run --json --no-cache --isolate`):\n\n' + wf('nh-min-makeci') +
    '**Expected (GitHub):** ' + RUN + '51396181237: `version` passes with `DIFF::version=1.2.3`, `warnings` fails with exit code 2 (`-Werror`), `DIFF::make=0`. lci started from the shell gives the same.\n\n'
    '**Actual, lci started with make:**\n\n'
    '| command | `version` | `warnings` | `DIFF::make` |\n|---|---|---|---|\n'
    '| `lci run ...` | success | failure | 0 |\n'
    '| `make ci` | **failure** | failure | 3 |\n'
    '| `make ci WERROR=0` | **failure** | **success** | 4 |\n\n'
    '1. `MAKELEVEL=1` makes each `make` of a step a sub-make, which prints `make[1]: Entering directory ...` on stdout. So `$(make version)` has three lines, and the step fails with `Unable to process file command \'output\' successfully. Invalid format \'1.2.3\'`. Any `$(make ...)` in a workflow breaks in this way.\n'
    '2. `MAKEFLAGS` and `MAKEOVERRIDES` hand the options and variables of the outer command line to the make of the steps: `WERROR=0`, `CFLAGS=...`, `-k`, `-i`, `-B`.\n\n'
    '`--hosted` gives the same. A `Makefile` target that runs the CI checks is a usual way to call a tool like lci. Same kind as #1092 (npm); the general rule on the host environment is ADR 0032.\n\n'
    '**Likely cause:** `internal/runner/step.go:processEnv` starts from the environment of the lci process. lci could drop `MAKEFLAGS`, `MFLAGS`, `MAKELEVEL`, `MAKEOVERRIDES` and `MAKE_TERMOUT`/`MAKE_TERMERR` from it: no user sets these by hand for CI, and a runner never has them.\n\n' +
    clone('nh-min-makeci', 'lci run --json --no-cache --isolate    # only "warnings" fails, as on GitHub\nmake ci                                # "version" fails too\nmake ci WERROR=0                       # "warnings" passes'))

add('nh6', 'nh-min-pyconfig',
    'setup-python: `python3-config` is the one of the host, not of the selected Python: extensions are built with the headers and the suffix of another version (false red)',
    'Minimal workflow (fixture `nh-min-pyconfig`):\n\n' + wf('nh-min-pyconfig') +
    '**Expected (GitHub):** ' + RUN + '51396198508: all legs pass; `DIFF::includes` is `python3.11`, `python3.12` and `python3.13`, and the suffix fits.\n\n'
    '**Actual (lci, this host has Python 3.13 as `python3`):** in the legs 3.11 and 3.12 `DIFF::includes=python3.13` and `DIFF::suffix=.cpython-313-x86_64-linux-gnu.so`. The module is built for 3.13, and the import fails: `No module named \'ext\'`, exit 1. Only the leg with the version of the host passes. '
    '\n\n'
        '**Likely cause:** `internal/shims/setup.go` puts the `bin` of a venv on PATH (ADR 0076), and `python -m venv` makes no `python3-config`. On GitHub `python3-config` and `python3.X-config` are in the same `bin` folder as `python`. '
    'ADR 0086 names the missing libpython of the venv as a known difference, not this. lci could link `python3-config`, `python-config` and `python3.X-config` of the base Python into the `bin` of the venv when they exist, and else warn. '
    'Not tested: a Python that lci downloads itself (python-build-standalone).\n\n' +
    clone('nh-min-pyconfig', 'lci run --json --no-cache --isolate    # needs python3.11 and python3.12 with headers next to another python3'))

add('nh7', 'nh-min-uvstale',
    'Shared mode: `uv sync` and `uv run` install the old build of the project after a change of its C source: uv finds the wheel of the last commit in `~/.cache/uv`; on GitHub uv always builds it (false green)',
    'Minimal workflow (fixture `nh-min-uvstale`, a setuptools project with one C extension):\n\n' + wf('nh-min-uvstale') +
    '**Expected (GitHub):** commit A ' + RUN + '51401763683 green. Commit C changes `a + b` to `a - b` in `_core.c`: ' + RUN + '51401776157, both jobs fail with exit code 1. setup-uv restored its cache in both runs, and the log still has `Building fastsum`.\n\n'
    '**Actual (lci run --isolate=false --no-cache), A then C:** exit 0. The step prints `Installed 1 package` without `Building fastsum`, and the test runs the C code of commit A. The workflow removes `.venv` first, so this is not the `.venv` of the shared work tree.\n\n'
    'uv takes a built local project as current while `pyproject.toml`, `setup.py` and `setup.cfg` keep their time and `src` is not made new; it does not look at C, Rust or Cython files (unless `[tool.uv] cache-keys` names them). On GitHub each checkout writes these files new, so uv always builds. '
    'With `--isolate` the result is right (each run of C, also with `--parallel 3`). The likely reason is that the checkout shim sets the mode of each file (`internal/shims/fresh.go:gitModes`), which changes the ctime also in a reused slot; then isolated runs are right only by a side effect.\n\n'
    '**Likely fix:** `setup-uv` on a GitHub-hosted runner sets `UV_CACHE_DIR` to a folder in `_temp`. The shim could do that with a cache folder of its own for the leg, or lci could warn when a uv step does not build a project whose `ext-modules`, `maturin` or `scikit-build` sources changed since the last run.\n\n' +
    clone('nh-min-uvstale', 'git checkout -q HEAD~1 && lci run --json --isolate=false --no-cache    # A: exit 0\n'
          'git checkout -q - && lci run --json --isolate=false --no-cache         # C: exit 0; GitHub: red\n'
          'lci run --json --isolate --no-cache                                    # exit 1'))

C966 = '''Another effect of the old file times: a reproducible-build check that must fail passes, already in the first run and without a cache.

Fixture `nh-min-tarsum`: job `pack` makes `src.tar.gz` with `tar --sort=name --owner=0 --group=0` (planted bug: no `--mtime`) and uploads it with its `SHA256SUMS`. Job `reproducible` (`needs: pack`) makes the archive again and runs `sha256sum -c`.

- GitHub: red, %s51396217151. Each checkout writes the files with a new time, so the two archives differ.
- lci `--isolate`: exit 0 in the first and in the second run. The two jobs use artifacts, so they share the run workspace (ADR 0195), and job `reproducible` gets the clone of job `pack` with its file times.

Shared mode gives the same for the known reason (one work tree). 5b2d0a9 passes it too.

A second case, with a cache (fixture `nh-ffi`, commit C): a C header changes that the `build.rs` of a crate does not name, and `core/target` comes from `actions/cache` with `restore-keys`.

- GitHub, with the cache restored from the prefix key: `rust / t` is red, %s51401330711. The new checkout gives `sum.c` a new time, so cargo runs `build.rs` again.
- lci with `--actions-cache persist` (`--isolate --parallel 3`, and `--isolate=false`): `rust / t` is green, and so are the jobs `python` and `go`, which GitHub skips. With `--no-cache` it is red, as on GitHub.

Found by differential testing (lci main e0abca6 on Linux, Ubuntu 24.04, against GitHub-hosted runners); fixtures are in `fixtures/` of sankalphs/lci-difftest.
''' % (RUN, RUN)

json.dump(F, open(os.path.join(H, 'issues-nh.json'), 'w'), indent=1, ensure_ascii=False)
open(os.path.join(H, 'nh_c966.md'), 'w').write(C966)

DUP = {'nh1': 'dd.py "cgo", "gocache"; grep "(cached)", "testcache"', 'nh2': 'dd.py "binding.gyp"; #595, #555 and #556 are other cases of the npm ci reuse',
       'nh3': 'dd.py "CMakeCache", "reproducib"; #703 (closed) is the artifact form, ADR 0195 lists the cache form as not covered', 'nh4': '#1092 is the npm form; #772 (closed) asked for the shim',
       'nh5': 'dd.py "makeflags"; #1092 is the npm form', 'nh6': 'dd.py "python3-config"; ADR 0086 has only the libpython part', 'nh7': 'dd.py "uv+cache+stale"'}
PROJ = [('nh-pyext', 'setuptools C extension: sdist without a header, wheels for 2 Pythons x 2 flags, merge job', '51397710107', '51397727245', '51397736854', 'I, P match; S, R: old wheels in the shared `dist/`'),
        ('nh-pyrust', 'maturin, meson-python, scikit-build-core; import in a container', '51397745369', '51397757198', '51397763993', 'I, P match; S, R: wheel list only'),
        ('nh-node', 'N-API addon and wasm in npm workspaces, npm pack, consumer job', '51397773912', '51397788210', '51397793734', 'I, P match; S, R: `consume` passes from `node_modules` of the shared tree'),
        ('nh-ffi', 'Rust cdylib with build.rs, used by ctypes and cgo; reusable workflow and composite action', '51401306589', '51401323189', '51401330711', 'S, I match; R, P: stage C `rust / t` green (nh_c966.md)'),
        ('nh-gemjni', 'Ruby gem with a C extension; JNI library', '51397832850', '51397845116', '51397853451', 'I, P match; S, R stage C: upload finds the old `.gem`'),
        ('nh-deb', 'shared library with soname, `.deb`, gcc matcher, multi-stage Dockerfile', '51397861405', '51397873969', '51397881502', 'I, P match; S, R: the second build is not a new build, `install` passes'),
        ('nh-cmake', 'CMake with presets, asan, build tree and `.venv` in actions/cache', '51397890353', '51397905597', '51397911223', 'S matches; I, P: nh3')]
o = ['# NH: native extensions and packaging in mixed-language projects, lci main e0abca6\n',
     'Linux only (Ubuntu 24.04 host, steps as root). Tools: `findings/nh_run.py` (stages: commit A twice, B rename or harmless, C must turn red, Cx = C with `--no-cache`), `findings/nd_ann.py` (annotations), `findings/nh_write.py` (writes this file). '
     'Modes: S shared, I `--isolate`, R shared with result reuse and kept caches, P `--isolate --parallel 3` with result reuse and kept caches, H `--hosted`.\n']
for i, f in enumerate(F, 1):
    o += ['## %d. %s\n' % (i, f['title']), '- Key %s. OS: linux.\n- Duplicate check: none found (%s).\n' % (f['key'], DUP[f['key']]), f['body'] + '\n']
o += ['## Comment\n', '- `nh_c966.md`: a reproducible-build check and a cargo `build.rs` pass because of old file times (fixtures `nh-min-tarsum`, `nh-ffi`).\n',
      '## Projects\n', '| fixture | content | GitHub A | B | C | lci |\n|---|---|---|---|---|---|']
o += ['| %s | %s | %s | %s | %s | %s |' % (n, d, RUN + a, RUN + b, RUN + c, l) for n, d, a, b, c, l in PROJ]
o += ['''
Annotations of commit A in mode I: `nd_ann.py` prints no difference for the seven projects. Annotations of B and C and of the other modes were not compared. The S and R differences are the known effect of one shared work tree.

## Corrected on the way

- The first pushes of `nh-min-cgolib`, `nh-min-gotestcache`, `nh-ffi` and `nh-min-uvstale` came a few seconds apart, so on GitHub commit C had no cache of commit A. They were published again when the caches were there. With a warm setup-go cache GitHub has the same false green as lci (`script`, `setupcache`), so nh1 is only about jobs without a restored Go cache.
- `nh-min-gotestcache` uses the fixed port 18437. Two modes at the same time disturbed each other (mode P failed in all stages). The results above are from runs one after the other.

## Checked, not a finding

- A Maven module in `~/.m2` from an earlier job (known HOME gap, ADR 0087 and 0144); the umask of the host outside `--hosted`; lci started by `uv run` (sets `VIRTUAL_ENV`, three jobs gave the same result); a tag that was not pushed is visible in `git describe` (not run on GitHub).

## Not tested

- .NET P/Invoke, python-build-standalone, meson/ccache/patchelf/lintian of the host: not installed, or the download is refused here.
- `LD_LIBRARY_PATH` from cargo (nh4), a workspace member with `binding.gyp` (nh2), `LCI_SLOTS=0` for nh3, `lci push`. The snapshot line of nh2 was seen by hand only.
''']
open(os.path.join(H, 'nh.md'), 'w').write('\n'.join(o))
