# AF: Android, media, desktop and machine learning projects (Linux)

lci main 0816af9d against GitHub `ubuntu-latest` (now Ubuntu 26.04, ImageOS `ubuntu26`), 2026-12-24, Ubuntu 24.04, run as root, umask 022, private HOME, private `/tmp`. Every repro block of the issues and comments was run as written in a new clone with 0816af9d, e0abca6 and 5b2d0a9: all three give the same, so nothing is "(main only)". Linux only, no timing claims. Runs are below https://github.com/sankalphs/lci-difftest/actions/runs/.

## Findings (`issues-af.json`)

| key | title (short) | kind | fixture | GitHub run |
|---|---|---|---|---|
| af1 | `adb` of a job works on the connected phone or emulator of the user | data loss, false green | `af-min-phone` | 51631634580 |
| af2 | `ray stop` ends the Ray cluster of the user, `ray.init("auto")` joins it | data loss, false green | `af-min-ray` | 51632323251 |
| af3 | debug key and emulators in `~/.android` of the user are replaced | data loss, false green, false red | `af-min-androidhome3` | 51635867321 |
| af4 | open files and stack size of the login shell reach the steps (1024 and 8 MB, GitHub 65536 and 16 MB) | false red | `af-min-ulimit` | 51634505955 |
| af5 | default mode: `> local.properties`, `base64 -d > release.jks`, `cp .env.example .env` replace the ignored files of the user | data loss, false green | `af-min-localprops` | 51635319361 |
| af6 | `XDG_CONFIG_HOME` is not set, so the Android tools use another folder than on GitHub | false green, false red | `af-min-avd2`, `af-debugkey` | 51636233879, 51636241107 |
| af7 | packages and isolated workspace in `/tmp`, full when it is a tmpfs | false red | `af-min-tmpfull` | 51636615187 |
| af8 | setup-python takes a Debian/Ubuntu Python without `tkinter`, `dbm.gnu`, `lib2to3` | false red | `af-min-tk` | 51636771871 |

Comment candidates: `af_c1098.md` (Gradle user properties sign a release that has no secret; fixture `af-min-gradleprops`, 51635326903), `af_c1502.md` (fonts of the machine; fixture `af-min-font`, 51637065883).

Close to known classes: af5 could also be a comment on #1443 or #1274 (the trigger is new: a plain write from a secret or a template), af2 one on #1207 (the comment there has `pkill -f`), af3 one on #1164 or #1498.

## Tool x scenario

F = failure, S = success, - = not run. Wrong results are bold.

| tool | scenario | GitHub | lci default | `--isolate` | `--hosted` | goes to |
|---|---|---|---|---|---|---|
| adb | no emulator started, device of the user connected | F | **S, app removed** | **S, app removed** | **S, app removed** | af1 |
| adb | the same with a port of its own (`ANDROID_ADB_SERVER_PORT`) | F | - | F | - | af1 (fix) |
| Ray 2.49.2 | no `ray start`, cluster of the user runs | F | **S** | **S** | **S** | af2 |
| Ray | `ray start` without `ray stop`, cluster of the user runs | S | - | **F** | - | af2 |
| Ray | started in a job and never stopped, then a job without `ray start` | S, F | S, F | S, F | - | match (the end of the leg stops all) |
| avdmanager, debug key | second job without the setup | F | **S** | **S** | **S** | af3 |
| avdmanager | `create avd` in a second job or run | S | **F** | **F** | **F** | af3 |
| emulator | `-list-avds` after `avdmanager create avd` | F | **S** | **S** | **S** | af6 |
| avdmanager | write to `~/.config/.android/avd/...` | S | **F** | **F** | **F** | af6 |
| Android Gradle plugin | shared key copied to `~/.android` | F | not run | not run | not run | af6 (path checked by its class) |
| Gradle | signing password only in the home of the user | F | **S** | **S** | **S** | comment #1098 |
| any file writer | ignored `local.properties`, `.env`, `release.jks` | F, S | **S, files replaced** | F, S | - | af5 |
| Python, 1500 sockets | limit of 1024 open files in the shell | S | **F** | **F** | **F** | af4 |
| C, 11 MB on the stack | stack of 8 MB in the shell | S | **F** | **F** | **F** | af4 |
| pip, 400 MB of packages | `/tmp` is a tmpfs of 256 MB | S | **F** | **F** | S | af7 |
| build output of 300 MB | the same | S | S | **F** | S | af7 |
| tkinter under Xvfb | Python of Ubuntu | S | - | **F** | - | af8 |
| matplotlib | font Inter only on the machine | F | **S** | **S** | **S** | comment #1502 |

## What matched

- `af-sci` (51634290929, job `sci`, `--isolate`): numpy random numbers, BLAS threads equal to the number of cores, no thread, CUDA, Hugging Face or matplotlib variable set, random hash seed, scikit-learn score, numba `parallel=True, cache=True`, multiprocessing with spawn and a Manager, 64 MB of shared memory, onnxruntime (same providers), Dask LocalCluster; matplotlib picture, Pillow text and JPEG with the same sha256; pygame without a display (`offscreen`), with `xvfb-run` and with the dummy drivers; `pygame.mixer` without a sound card fails on both. The planted `TkAgg` job is red on both, for another reason (af8).
- `af-ctr` (51637059215): `/dev/shm` of 64 MB and the CPUs in a job container. Its limits are those of the docker daemon (files 20000 here, 65536 on GitHub, stack 8192 and 16384): the same as af4, not in the issue.
- LibreOffice by hand, no fixture: `soffice --headless --convert-to` while the user has LibreOffice open is done by that window, also with another TMPDIR, and gives the file. A headless LibreOffice of the user (`--accept=...`) ended after such a conversion. The runner image has no LibreOffice.
- `$ANDROID_HOME/platform-tools/adb` on a machine without `ANDROID_HOME`: exit 127, `/platform-tools/adb: No such file or directory`, no code and no fix (class #1172).

## Not verified

- Android Gradle plugin in lci: Maven Central answered 404 and 429 with a long `retry-after` on this machine, so no build could load the plugin. GitHub side only: `af-android` (51632609635) with a good build and mistakes in a unit test, a resource, `useAndroidX` and the signing (all red); its lint mistake was none, so lint is not compared. For the same reason no Kotlin Multiplatform, detekt, ktlint, Robolectric, and no check of a missing SDK licence.
- A real phone or emulator (af1 uses a program that speaks the adb protocol), `connectedCheck`, `installDebug`.
- Hugging Face, PyTorch and OpenML hosts are refused by the proxy; torch was not installed (size). No GPU: `nvidia-smi`, `CUDA_VISIBLE_DEVICES` and `/dev/dri` are not compared. Papermill, nbconvert and DVC were covered by LU; MLflow was not run.
- ffmpeg, ImageMagick and Graphviz are not on the runner image (class #1502), so their output was not compared. PyQt/PySide, GDK, cairo, pango and GStreamer were not run.
- One of the runs of the af2 repro (5b2d0a9) hung for more than 4 minutes in `use.py`, while other cases of this test ran beside it in the same private `/tmp`; it was stopped, the next run of the same block was normal. The reason is not known.
- af7: the block needs `lci` outside `/tmp` (it mounts over `/tmp`); here a copy of the binary was mounted at another path for the run, the block itself was unchanged. 7 GB for torch is taken from the sizes of the wheels.

## Fixtures and runs

| fixture | GitHub | use |
|---|---|---|
| `af-min-phone`, `af-min-ray`, `af-min-androidhome3`, `af-min-ulimit`, `af-min-localprops`, `af-min-avd2`, `af-debugkey`, `af-min-tmpfull`, `af-min-tk` | see above | af1 to af8 |
| `af-min-gradleprops`, `af-min-font` | 51635326903, 51637065883 | comments |
| `af-ray2` | 51631674877 (failure) | af2, third form |
| `af-sci`, `af-ctr`, `af-android` | 51634290929, 51637059215, 51632609635 | matches, not verified |
| `af-probe` | 51631051706 | variables, fonts and SDK of the image |

Drafts, not needed any more: branches `fx/af-ray`, `fx/af-min-killname`, `fx/af-min-androidhome`, `fx/af-min-androidhome2` (no local folder), and `af-min-adb` (51631386843, first form of `af-min-phone`) and `af-min-avd` (51635875301, first form of `af-min-avd2`), which still have a folder in `fixtures/`.

## Filing (orchestrator)
- #1515-#1522 (af1 #1515, af2 #1516, af3 #1517, af4 #1518, af5 #1519, af6 #1520, af7 #1521, af8 #1522). Comments #1098, #1502. All blocks repeated on 0816af9d, 5b2d0a9 and e0abca6.
