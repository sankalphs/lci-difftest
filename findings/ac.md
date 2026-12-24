# AC: firmware, native package managers and packaging (Linux)

lci main 0816af9d against GitHub `ubuntu-latest`, 2026-12-24, Ubuntu 24.04, run as root, umask 022, private HOME. Every repro block of the issues and comments was run as written in a new folder with 0816af9d, 5b2d0a9 and e0abca6: all three give the same, so nothing is "(main only)". Linux only, no timing claims. Runs are below https://github.com/sankalphs/lci-difftest/actions/runs/.

## Findings (`issues-ac.json`)

| key | title (short) | kind | fixture | GitHub run |
|---|---|---|---|---|
| ac1 | second run takes binaries of the first one from the caches of Conan, vcpkg, ccache and Zig | false green | `ac-min-bincache-a`, `-b` | 51618422183, 51618428382 |
| ac2 | `conan profile detect --force`, `conan config install`, `arduino-cli config init --overwrite`, `ccache --max-size` replace the settings of the user | data loss | `ac-min-devhome` | 51622035305 |
| ac3 | Pulumi: job without a login updates the stack of the user, the login changes, the second run fails | data loss, false green, false red | `ac-min-pulumi` | 51618965010 |
| ac4 | (enhancement) umask of the user reaches the steps, only `--hosted` sets 022 | false red, false green | `ac-min-umask` | 51620618965 |
| ac5 | (enhancement) default mode: `../*.deb` of `dpkg-buildpackage` stays next to the repository | false green, file of the user replaced | `ac-min-parent-a`, `-b` | 51623732159, 51623739850 |
| ac6 | (enhancement) a tool that only this machine has (`uvx`, `conan`, `meson`, `protoc`) and no step installs | false green | `ac-min-nottool` | 51628085198 |

Comment candidates: `ac_c1192.md` (seven tools, and CMake finds `~/.local` through PATH; belongs to #1273 in part), `ac_c1127.md` (`pkg-config python3`), `ac_c1190.md` (a gcc and clang matrix with Conan tests gcc twice, in the first run on a clean machine), `ac_c1191.md` (`conan editable add` leaves a path of a slot), `ac_c1470.md` (a restore of `~/.conan2` hides packages of the user).

## Tool x scenario

F = failure, S = success, - = not run. Wrong results are bold. "dev state" = the tool was used in the home folder or in the clone before.

| tool | mistake | GitHub | clean clone, empty home | dev state, default | dev state, `--isolate` | dev state, `--hosted` | goes to |
|---|---|---|---|---|---|---|---|
| Conan: package that needs a changed package | compile error | F | F | **S** (2nd run) | **S** (2nd run) | **S** (2nd run) | ac1 |
| vcpkg: overlay port with the source in the repository | wrong result | F | F | **S** (2nd run) | **S** (2nd run) | **S** (2nd run) | ac1 |
| ccache, Zig cc: new header that hides another | wrong result | F | F | **S** (2nd run) | **S** (2nd run) | **S** (2nd run) | ac1 |
| Meson with a ccache on the PATH of the user | the same | F | F | F | **S** (2nd run) | F (other path than the run before) | ac1 |
| Conan: package never uploaded, no profile | missing dependency | F | F | **S** | **S** | **S** | comment #1192 |
| Conan: matrix gcc, clang with `profile detect --exist-ok` | clang refuses the code | F | **S** (1st run) | **S** | **S** | **S** | comment #1190 |
| `uvx`, `conan`, `meson`, `protoc` on the PATH of the user | no install step | F | F (`uvx`: **S**, uv is always there) | - | **S** | **S** | ac6 |
| Conan: `editable add` in another job | missing dependency | F | **S** | - | **S** | - | comment #1191 |
| Conan: `profile detect --force`, `config install` | - | S | S | S, **settings lost** | S, **settings lost** | S, **settings lost** | ac2 |
| Conan: `~/.conan2` in actions/cache, persist | - | S | S | - | S, **packages of the user gone** | - | comment #1470 |
| CMake: library in `~/.local` | not installed | F | F | **S** | **S** | **S** | comment #1192 |
| CMake: preset in the ignored `CMakeUserPresets.json` | missing preset | F | F | **S** | F | F | known class (#1230, #1341) |
| Meson: dead wrap address, file in the ignored `packagecache` | dead address | F | F | **S** | F | F | known class (#1230) |
| Meson: `--native-file` in `~/.local/share/meson` | missing file | F | F | **S** | **S** | **S** | comment #1192 |
| PlatformIO, native platform: global library | not in `lib_deps` | F | F | **S** | **S** | **S** | comment #1192 |
| Arduino CLI: `config init --overwrite` | - | S | S | S, **settings lost** | S, **settings lost** | S, **settings lost** | ac2 |
| ESPHome `config`: good file, unknown option, missing `secrets.yaml` | two mistakes | S, F, F | same | - | same | - | match |
| Packer `validate`: no `packer init` | plugin not installed | F | F | **S** | **S** | **S** | comment #1192 |
| AWS CDK `synth`: context value | not in `cdk.json` | F | F | **S** | **S** | **S** | comment #1192 |
| Pulumi, own backend | no login | F | F | **S, stack changed** | **S, stack changed** | **S, stack changed** | ac3 |
| `dpkg-buildflags` | format string bug | F | F | **S** | **S** | **S** | comment #1192 |
| `dpkg-buildpackage` | version not raised | F | F | **S** (2nd run) | F | F | ac5 |
| `dpkg-deb`, umask 002 / 077 | - | S | S (022) | **F** | **F** | S | ac4 |

## What matched

- `ac-pack` (51619099064): sha256 of a `dpkg-deb` package (from tracked files and from files that the job makes), of `tar --sort=name --mtime --owner=0`, of `zip -X` and of `git archive`; modes, owners, symlinks and order in `dpkg-buildpackage`, `tar`, makeself; JNI with CMake, `jpackage --type app-image`, no workspace path in the binary with the `-ffile-prefix-map` of dpkg. Also in a reused slot (2nd run), with `--parallel 3`, `--hosted` twice, and `--actions-cache persist`.
- `ac-misc` (51621880094): CPack TGZ and DEB (modes, owners), rpath of the build folder and of the installed file, CMake with another generator on an old cache, `.pc` file with another prefix, nfpm deb and apk. The same modes as above.
- `ac-native` (51619828632): Zig to wasm32-wasi (same sha256) and run with `node:wasi`, Zig with glibc 2.17, an arm64 program without QEMU (126 on both sides), node-gyp, `pkg`, PyInstaller, Nuitka, Cython `--embed`, CMake `find_package(Python3)`, buf `lint` and `breaking`, protoc with and without its plugin (same generated file).
- `--isolate` and `--hosted` empty the folder next to the workspace (#427), also for `dpkg-buildpackage`.

Differences that come from this machine: the newer dpkg of GitHub adds `-Werror=implicit-function-declaration`; `jpackage --type deb` needs `fakeroot`, which is not here; the size of an rpm of nfpm (1657 and 1645 bytes, cause not checked, perhaps the host name in it); `pkg-config` prints a blank at the end of the line. A clone without `.gitignore`: `--isolate` after a run in the default mode copies the new `build/` folder with the paths of the clone (ADR 0121, #1229), so CMake stops.

## Seen, not reported

- Four legs with `--parallel 4` that use `~/.conan2` at the same time: 3 of 35 runs fail with "No such file or directory" or "Folder might be busy" (`ac-min-conanpar`); a run without `--parallel` after it is green. Named in the comment for #1190; the class is #1387.

## Not verified

- Hosts that the proxy refuses: `downloads.arduino.cc` (so no `arduino-cli compile`, `core` or `lib install`), the registry of PlatformIO (SCons came from PyPI; no `lib_deps`), Conan Center, WrapDB, `buf.build` (no `buf.lock` check), `quay.io` (no cibuildwheel, auditwheel), `ziglang.org`.
- openapi-generator: Maven Central answered 404 with `retry-after` on this machine; GitHub side only.
- AppImage: the fixture job failed on both sides before the FUSE step; on GitHub because appimagetool found no `desktop-file-validate`.
- QEMU: a machine with binfmt handlers for arm64 (Docker Desktop, `qemu-user-static`) should run the arm64 program that GitHub refuses; not tested, as it changes the kernel state of the machine.
- rpmbuild with `~/.rpmmacros`, FPM, nexe, Flatpak, Snap, desktop-file-validate, AppStream, debhelper, wasm-pack and cargo component (targets of the toolchain: #1432), Emscripten, wasi-sdk, west (tried in a draft: `west init` a second time in the default mode fails with "already initialized", as `.west` stays), CDKTF, Bicep, sccache settings of the user, packaging in job containers.
- `lci push` was not run; ac1 and ac4 name it only by ADR 0109.

## Side effects of the tests

- Pulumi takes the home folder from the user database and not from `HOME`: the first test run made a `.pulumi` folder in the real home folder of the test user. It was not there before, held only the test project, and was moved into the work folder of this child. Later runs used a mount namespace of their own (the repro block of ac3 does too).

## Fixtures and runs

| fixture | GitHub | use |
|---|---|---|
| `ac-min-bincache-a` / `-b` | 51618422183 (success) / 51618428382 (failure) | ac1 |
| `ac-min-mesonccache-a` / `-b` | 51626332239 (success) / 51626340953 (failure) | ac1 |
| `ac-min-devhome` | 51622035305 (success) | ac2 |
| `ac-min-pulumi` | 51618965010 (failure) | ac3 |
| `ac-min-umask` | 51620618965 (failure) | ac4 |
| `ac-min-parent-a` / `-b` | 51623732159 (success) / 51623739850 (failure) | ac5 |
| `ac-min-homedeps` | 51620082925 (failure) | comment #1192 |
| `ac-min-pkgconfpy` | 51620634295 (success) | comment #1127 |
| `ac-min-editable` | 51626350000 (failure) | comment #1191 |
| `ac-min-conanmatrix` | 51627591214 (failure) | comment #1190 |
| `ac-min-nottool` | 51628085198 (failure) | ac6 |
| `ac-min-conancache` | 51623211366 (success) | comment #1470 |
| `ac-min-ignored2` | 51624068152 (failure) | table |
| `ac-min-conanpar` | 51620626485 (success) | race, see above |
| `ac-pack`, `ac-misc`, `ac-native`, `ac-esphome` | 51619099064, 51621880094, 51619828632, 51626356471 | matches |
| `ac-min-conanhome`, `ac-min-ignored` | 51618965782, 51623724885 | obsolete drafts |

`ac-min-homedeps/dev.sh` writes to `$HOME`; run it with a private one.


## Filing (orchestrator)
- #1497-#1502 (ac1 #1497, ac2 #1498, ac3 #1499, ac4 #1500, ac5 #1501, ac6 #1502). Comments #1127, #1190, #1191, #1192, #1470. All blocks repeated on 0816af9d, 5b2d0a9 and e0abca6.
