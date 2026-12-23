"""NT: writes findings/issues-nt.json and findings/nt.md"""
import json, os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/'
U = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
def wf(fx): return '```yaml\n' + open(R + f'fixtures/{fx}/.github/workflows/ci.yml').read().replace('name: ci\n', '', 1).rstrip() + '\n```'
def repro(fx, flags='--os-policy strict --no-cache', harness=True):
    h = f'# in a checkout of sankalphs/lci-difftest\npython3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares\n' if harness else ''
    return f'''**Repro**

```sh
{h}# by hand
git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}
lci run --json {flags}
```'''
V = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). '
F = [
('nt1', 'nt-min-oldglibc', "Job container with an image in which the runner's Node.js cannot start (`ubuntu:18.04`, `centos:7`, `amazonlinux:2`, `debian:9`, `i386/*`, busybox): `actions/checkout` and the other shimmed actions fail on GitHub, lci passes (false green)",
f'''Minimal workflow (fixture `nt-min-oldglibc`):

{wf('nt-min-oldglibc')}

**Expected (GitHub, {U}51427362279):** `actions/checkout@v5` fails in `ubuntu:18.04`, `centos:7` and `debian:9`. `ubuntu:20.04` passes. The runner starts its own Node.js 24 in the container, and that needs glibc 2.28 and a new libstdc++:

```
/__e/node24/bin/node: /lib/x86_64-linux-gnu/libc.so.6: version `GLIBC_2.28' not found (required by /__e/node24/bin/node)
```

**Actual (lci):** all four legs are `success`, `gaps` is empty and `parity` is `complete`, also with `--isolate` and with `--hosted`.

More images, run {U}51429173807 (`nt-contimg`). GitHub fails in all of them, lci passes in all of them:

| image | step | GitHub error |
|---|---|---|
| `amazonlinux:2` | checkout, and `upload-artifact@v4` in another job | `GLIBC_2.27` and `GLIBC_2.28` not found |
| `i386/debian:12-slim` | checkout | `exec /__e/node24/bin/node: no such file or directory` |
| `i386/alpine:3.20` | checkout | `exec /__e/node24_alpine/bin/node: no such file or directory` |
| `busybox:1.37` | checkout | `libdl.so.2: cannot open shared object file` |

`debian:12-slim` passes on both sides.

**Impact:** old and 32-bit images are the usual way to build or test for an old glibc or for i386. Every job of this kind that uses an action is red on GitHub. No package of the collection of child NO (458 packages with workflows, 5 of them with a fixed `container:` image in a job) has such an image today, so the frequency there is 0.

**Likely cause:** the shims run in the lci process on the host (ADR 0081, "Shims run on the host and write to the mounted paths"), so nothing starts Node.js in the container. A local node action in `ubuntu:18.04` does fail in lci, so only the shims have this gap. A check once per job container, before the first shim of a node action (start the x64 node of the tool cache in the container, or read the glibc version and the ELF class of the image), could fail the step or give a gap.

{repro('nt-min-oldglibc')}

{V}5b2d0a9 passes too, so this is not "(main only)".''',
 'dd.py `glibc`, `alpine`, `container+checkout`; findings/pt.md and issues-pt.json: #995 (setup-python and setup-uv in a container), #999 (user of the container), #1039 (cache in Alpine and busybox images) are other causes.'),
('nt2', 'nt-min-slimdocker', '`runs-on: ubuntu-slim` has no docker daemon on GitHub: `container:`, `services:`, `docker://` steps and docker actions always fail there; lci runs them and passes (false green)',
f'''Minimal workflow (fixture `nt-min-slimdocker`):

{wf('nt-min-slimdocker')}

`act/action.yml` has `runs: {{using: docker, image: Dockerfile}}`, and the Dockerfile is `FROM alpine:3.20`.

**Expected (GitHub, {U}51428598996):** all four jobs fail. `ubuntu-slim` is itself a container. It has the docker CLI and no daemon:

- `container` and `service`: `Exit code 1 returned from process: file name '/usr/bin/docker', arguments 'version ...'`, then `Value cannot be null. (Parameter 'network')`. No step runs.
- `step`: `Docker pull failed with exit code 1` before the first step.
- `action`: `failed to connect to the docker API at unix:///var/run/docker.sock`, then `Docker build failed with exit code 1`.

A `docker run` in a `run:` step fails in the same way ({U}51427152253, `nt-slim`), and the same `container:` job passes on `ubuntu-latest` there.

**Actual (lci):** all four jobs are `success`, `gaps` is empty and `parity` is `complete`, also with `--strict`, `--isolate` and `--hosted`. The plan has no note.

**Impact:** `ubuntu-slim` is the cheap label for small jobs, and moving a job with a linter image or a database service to it breaks the job on GitHub only. In the collection of child NO 4 of 458 packages use `ubuntu-slim`, none of them with docker.

**Likely cause:** `internal/planner/os.go` knows `ubuntu-slim` only as a served Linux label. ADR 0081 already has the rule for the same case on other runners: "A `docker://` step on a leg whose runs-on names Windows or macOS does not run: GitHub fails it there", with a gap. `ubuntu-slim` needs the same rule for the four forms. #989 (15 minute limit of the label) is another missing property of it.

{repro('nt-min-slimdocker')}

{V}5b2d0a9 passes too, so this is not "(main only)".''',
 'dd.py and issues-*.json for `ubuntu-slim`: only #989 (time limit). #179 (closed) is the Windows form.'),
('nt3', 'nt-min-retired', 'A matrix leg with a retired image (`os: [ubuntu-20.04, ubuntu-22.04]`) is `skip:os-covered` with no gap: `parity: complete`, although the plan says "no runner serves it" and the run never gets green on GitHub (false green)',
f'''Minimal workflow (fixture `nt-min-retired`):

{wf('nt-min-retired')}

**Expected (GitHub, {U}51427345628):** `test (ubuntu-20.04)` never gets a runner. After 5 minutes it was still `queued` with an empty `runner_name`, while `test (ubuntu-22.04)` started after 6 seconds. (The last step of the fixture then ends the run. Without it the job waits until the limit of GitHub, 24 hours.)

**Actual (lci, default `--os-policy host`):** exit 0.

```
success ci.yml/test (2 legs: 1 success, 1 skipped)
"parity": {{"status": "complete", "gaps": 0, "unaccepted": 0}}
```

`--strict` gives the same. But `lci plan` knows the problem:

```
skip (skip:os-covered) leg test (ubuntu-20.04) on ubuntu-20.04 (ubuntu-20.04 is a retired GitHub-hosted image; no runner serves it)
```

The same holds for a matrix from a job output (`fromJSON(needs.x.outputs.list)`) and for a caller matrix that gives the label to a called workflow. A job with only the retired label, and every leg with `--os-policy strict`, do get the gap `runs-on:ubuntu-20.04`.

This is not the design question of #189 (a leg on another OS that a host leg covers). That leg can pass on GitHub. This one can not, and lci has this knowledge.

**Impact:** in the collection of child NO, 1 of 458 packages has `ubuntu-20.04` next to a served Ubuntu label in one matrix (CherryPy: 9 of 46 legs). 8 packages have a served Ubuntu label next to any retired label (`macos-11`, `macos-12`, `macos-13`, `windows-2019`, `ubuntu-20.04`). Where such a job starts, the run cannot end green on GitHub.

**Likely cause:** `internal/planner/os.go:applyOSPolicy` gives each leg that does not match `skip:os-covered` when another leg of the group matches. `internal/runner/gaps.go:gaps` has a case for `skip:os-mismatch` and for substituted legs, none for a covered leg with a `noRunner` text (`noHostedRunner`, from #373). A gap `runs-on:<label>` for such a leg would fix it.

{repro('nt-min-retired', '--no-cache', False)}

{V}5b2d0a9 has no list of retired images: it runs both legs and says `complete` too, so this is not "(main only)".''',
 'dd.py `retired`, `ubuntu-20.04`, `os-covered`: #373 (closed; the fix added the note and the mismatch, this is what it left open), #189 (closed; covered legs of another OS, design).'),
('nt4', 'nt-min-archlabel', 'Labels that name another CPU (`ubuntu-24.04-ppc64le`, `ubuntu-24.04-s390x`, `ubuntu-24.04-riscv`) run on the x64 host as a full match: no note, no gap, `parity: complete` (false green)',
f'''Minimal workflow (fixture `nt-min-archlabel`):

{wf('nt-min-archlabel')}

**Expected (GitHub, {U}51427352497):** only `ubuntu-24.04` starts. The three other legs stay `queued` with no runner until fail-fast cancels them. In a repository with the runner app of the CPU vendor they run on that CPU, never on x64.

**Actual (lci on x64):** all four legs are `success`, exit 0, `gaps` is empty, `parity` is `complete`, also with `--strict` and `--require-parity`. Each leg prints `x86_64`. The plan has no `note` and no `label_arch`. For comparison, `ubuntu-24.04-arm` gives the note `arm64 runner on an amd64 host` and the gap `runs-on:ubuntu-24.04-arm`.

**Impact:** 2 of 458 packages in the collection of child NO use such labels for their wheels: chardet (`ubuntu-24.04-riscv`, 6 legs) and coverage (`ubuntu-24.04-ppc64le-p10`, 5 legs). lci builds and tests x64 there and counts it as the other CPU.

**Likely cause:** `internal/planner/os.go:LabelArch` knows only `x64`, `arm64`, `arm`, `-arm`, `-arm64` and macOS names. ADR 0008 says that arch is part of the match, and a label with an OS prefix and an arch word (`ppc64le`, `s390x`, `riscv`, `riscv64`) names one as clearly as `-arm`. `UnknownLabels` would catch the label, but it looks only at a `runs-on` with `self-hosted`.

{repro('nt-min-archlabel')}

{V}5b2d0a9 passes too, so this is not "(main only)".''',
 'dd.py `riscv`, `ppc64le`, `s390x`, `LabelArch`: none. #725 (closed) is the `xcode-27` label.'),
('nt5', 'nt-min-java4', 'setup-java: a `java-version` that is no SemVer or has no build (`21.0.13.1`, `21.0.13.1+2`, `021`, `1.21`, `21.0.13+2-LTS`, `lts`) passes with no gap; setup-java fails the step (false green)',
f'''Minimal workflow (fixture `nt-min-java4`):

{wf('nt-min-java4')}

`.java-version` holds `21.0.13.1`, `.tool-versions` holds `java temurin-21.0.13.1+2`.

**Expected (GitHub, {U}51430242520):** the step fails for `21.0.13.1` (`@v5` and `@v4`) and `21.0.13.1+2`: `The string '21.0.13.1' is not valid SemVer notation for a Java version.` `21.0.13` and both version files pass.

**Actual (lci):** all jobs are `success`, with no mismatch, no gap and `parity: complete`. 5b2d0a9 also passes.

`21.0.13.1` is the text that `java -version` prints for the current Temurin 21, so it is an easy value to copy. lci itself gives `21.0.13.1+2` as the `version` output of setup-java, and that value is refused when it is used as `java-version`.

Other values that fail on GitHub with `@v4` and `@v5` and pass in lci without a mismatch ({U}51431732491, `nt-javaforms`):

| `java-version` | GitHub | lci |
|---|---|---|
| `021`, `21.0.013` | not valid SemVer | pass, no note |
| `1.21` | `No matching version found for SemVer '1.21'` | pass, no note |
| `21.0.13+2-LTS`, `21.0.13+2.0.LTS` | `No matching version found` | pass, no note |
| `lts`, `LTS` | not valid SemVer | pass, note `cannot check the alias lts` |

`21.0.13_2`, `21.0.13-2`, `jdk-21`, `temurin-21`, `21,17` and `[21,22)` also fail on GitHub. lci reports a version mismatch for them, as ADR 0041 says.

**Likely cause:** `internal/shims/version.go:MatchVersion`. The `java` branch refuses only a request with `_`. The `go` branch refuses four components and leading zeros with `fourPartsRE` and `nodeSyntaxRE` (#482), and node and python have such checks too. `1.21` becomes `21` through `javaOldR`, which is right only for `1.8`. setup-java has no alias but `latest` (#907).

{repro('nt-min-java4')}

{V}5b2d0a9 passes too, so this is not "(main only)".''',
 'dd.py `java+component`, `java-version+SemVer`: none. #907 (`latest`), #1166 (distributions), #56 (version output) are other forms.'),
('nt6', 'nt-min-javaalpine', 'setup-java in an Alpine job container installs the glibc build of Temurin: `java: not found`, exit code 127; setup-java downloads the `alpine-linux` build (false red)',
f'''Minimal workflow (fixture `nt-min-javaalpine`):

{wf('nt-min-javaalpine')}

**Expected (GitHub, {U}51429779878):** both legs pass. In Alpine the action downloads `OpenJDK21U-jdk_x64_alpine-linux_hotspot_21.0.13.1_2.tar.gz` (it looks for `/etc/alpine-release`).

**Actual (lci):** the setup step is `success`, then `java -version` fails in the Alpine leg:

```
/__w/_temp/....sh: line 5: java: not found
##[error]Process completed with exit code 127.
```

The file is there, and its loader (`/lib64/ld-linux-x86-64.so.2`) is not. The Debian leg passes.

**Impact:** each Maven or Gradle job in an Alpine container. No package of the collection of child NO has one.

**Likely cause:** `internal/toolcache/java.go:javaOS` returns `linux` for every Linux host. The shim does not look at the image of the job container. setup-java asks the Adoptium API for `os=alpine-linux`, and lci needs a second entry in its tool cache for it (`x64-musl` for example). #1135 is the same kind for setup-node on a musl host, but there GitHub has no musl build either.

{repro('nt-min-javaalpine')}

{V}5b2d0a9 does not download Java and fails in both legs, so "(main only)" does not apply.''',
 'dd.py `alpine+java`: none. #995 (setup-python, setup-uv in a container), #1135 (setup-node on an Alpine host).'),
('nt7', 'nt-min-contrust', '(low) dtolnay/rust-toolchain and setup-rust-toolchain in a job container without rustup fail with "rustup is not installed", also when the host has it; the actions install rustup (false red)',
f'''Minimal workflow (fixture `nt-min-contrust`):

{wf('nt-min-contrust')}

**Expected (GitHub, {U}51431402157):** the action installs rustup in the container (`Install rustup if needed`) and `rustc` works. `actions-rust-lang/setup-rust-toolchain@v1` passes too ({U}51430607809, job `rust2` of `nt-contsetup2`).

**Actual (lci):** the first step fails with `env.tool_missing`: `dtolnay/rust-toolchain: rustup is not installed or not on PATH, and no rustc runs`. The fix is `install rustup from https://rustup.rs, then check it with: lci doctor`. rustup is installed on this host and `lci doctor` cannot see the container, so the fix does not help.

ADR 0191 has a reason for the host: "lci does not install rustup: that changes the user's PATH". In a job container this reason does not hold, since the container is removed after the job.

**Likely cause:** `internal/shims/rust.go` looks for `rustup` in the container and has no case for a missing one there. It could run the rustup installer in the container as the action does, or use the host rustup with a `CARGO_HOME` and `RUSTUP_HOME` below the tool cache mount. At least the fix text should name the image.

Not measured: whether an install in the container works here. Containers have no internet access in the test environment. The failure comes before any download.

{repro('nt-min-contrust')}

{V}5b2d0a9 has no shim for the action: it skips it with a gap, and the next step fails.''',
 'dd.py `rustup+container`: none. #772 (closed) added the shims.'),
('nt8', 'nt-min-covart', "(low) A job that downloads the artifact of a `skip:os-covered` leg fails in lci with \"Artifact not found\", and the result says `parity: complete` and does not name the skipped leg (false red)",
f'''Minimal workflow (fixture `nt-min-covart`):

{wf('nt-min-covart')}

**Expected (GitHub, {U}51428839895):** all four jobs pass.

**Actual (lci on x64, default `--os-policy host`):** `build (ubuntu-24.04-arm)` is `skip:os-covered`, as ADR 0008 says. Then `merge` fails with `Unable to download artifact(s): Artifact not found for name: bin-ubuntu-24.04-arm`, and `all` fails because one directory is missing. Exit 1, `gaps` is empty and `parity` is `complete`. The error, its hint and the text summary do not say that lci skipped the leg that makes this artifact. An agent that reads the result looks for a bug in the workflow, and `lci push` refuses a failed run.

The skip is design. The finding is that lci fails a later job because of its own skip and reports it as a full test. With `--os-policy strict` the same jobs fail, but there the gap `runs-on:ubuntu-24.04-arm` tells the cause.

**Impact:** 12 of 458 packages in the collection of child NO have a job that downloads artifacts from an image matrix. They download all, use a pattern, or name the Ubuntu leg. None names the leg of another image, so the effect there is a job with fewer files.

**Likely cause:** `internal/runner/gaps.go:gaps` has no entry for a covered leg (the open question of #189). The download-artifact shim could add "leg build (ubuntu-24.04-arm) was not run (skip:os-covered)" to its error when a job in `needs` has such a leg.

{repro('nt-min-covart', '--no-cache')}

{V}5b2d0a9 gives the same, so this is not "(main only)".''',
 'dd.py `artifact+matrix`, `covered`: #189 (closed; the covered leg itself is green), #684 (closed; `--failed`).'),
]
FOOT = 'Found by differential testing (lci on Linux against GitHub-hosted runners); the fixture is the branch `fx/%s` of sankalphs/lci-difftest.'
json.dump([dict(key=k, fx=fx, title=t, body=b + '\n\n' + FOOT % fx, label='bug') for k, fx, t, b, _ in F], open(R + 'findings/issues-nt.json', 'w'), indent=1)
o = ['# NT: the runner label and the image behind it, lci main e0abca6', '', 'Linux only (Ubuntu 24.04 x64 host, 4 CPUs, root, behind a proxy). Script: `findings/nt_tools/mk.py`. Comment: `nt_c1167.md`.', '',
 'Frequencies use the 458 packages with workflows that child NO collected (`legs.jsonl` and the workflow files).', '']
for k, fx, t, b, d in F:
    o += [f'## {k[2:]}. {t}', '', f'- Key {k}. Fixture `{fx}`. OS: linux.', f'- Duplicate check: {d}', '', b, '']
W = {'nt-min-oldglibc': 'nt1', 'nt-contimg': 'nt1', 'nt-slim': 'nt2, with a `docker run` step and a control job', 'nt-min-slimdocker': 'nt2', 'nt-min-retired': 'nt3 (default policy, by hand)', 'nt-min-archlabel': 'nt4', 'nt-min-java4': 'nt5', 'nt-javaver': 'nt5', 'nt-javaforms': 'nt5; 14 of the 28 forms are the same on both sides, 7 are a mismatch that lci reports', 'nt-min-javaalpine': 'nt6', 'nt-min-contrust': 'nt7', 'nt-min-covart': 'nt8 (default policy, by hand). An earlier version of the branch had run 51428614079',
 'nt-contsetup': 'nt6; setup-java, setup-go, setup-node and setup-bun in Debian and Ubuntu images and setup-go, setup-node in Alpine: same result as GitHub (setup-bun fails on both in all three images)', 'nt-contsetup2': 'nt7; the lci run was stopped (dotnet-install waits for a network that containers do not have here), so dotnet, black and uv are not compared',
 'nt-min-pypatch': '#1167 (comment)', 'nt-pyrange': '#1167 (comment): only `>=3.8 <3.10` on 26.04 differs. `3.x` is 3.15.3 on GitHub and the host Python 3.13 in lci (ADR 0073, host tool first)', 'nt-oldtags': '`setup-python@v1` with 3.10: #1167 (comment). `dotnet --version` 11 on GitHub is the preinstalled SDK (host tools). setup-node v1 to v3, setup-go v2 to v4, setup-python v1 to v5, setup-dotnet v1 to v4.0.0 set up without an error on both. setup-java v1 to v4 pass too, but the Java markers do not compare: this host sets JAVA_TOOL_OPTIONS',
 'nt-imgcache': 'MATCH: a cache saved on ubuntu-slim, latest (26.04) or 22.04 is a hit on slim, latest and 24.04', 'nt-matrix': 'MATCH, except one leg that finds a directory of another leg in the shared work tree (design, ADR 0109), and its dependent job'}
o += ['## Fixture runs', '', '| fixture | GitHub run | jobs | result |', '|---|---|---|---|']
for f in sorted(os.listdir(R + 'fixtures')):
    p = R + f'out/{f}/gh.json'
    if f.startswith('nt-') and os.path.exists(p):
        g = json.load(open(p)); o.append(f"| {f} | {U}{g['runs'][0]['id']} | {len(g['jobs'])} | {W.get(f, '?')} |")
o += ['',
 '## What matched', '',
 '- Labels: number and `format` labels (`ubuntu-${{ matrix.v }}` with 22.04, 24.04, 26.04), upper case, arrays, `labels:` objects, labels from `needs` outputs, from called-workflow inputs and from a caller matrix, object matrices with include and exclude, job names, `continue-on-error` for one image, `needs.<job>.result`.',
 '- Gaps (read in lci only): retired and arm labels as the only label of a job, also when a job output or an input gives them at run time, are a gap under `host` and `strict`. A job that a plain `if:` skips has no gap.',
 '- One cache used by jobs on different images: always a hit, as on GitHub.', '',
 '## Notes, not reported as findings', '',
 '- `--os-policy strict`: an arm job whose `if:` reads `needs` and is false is `skip:os-mismatch` with a gap. GitHub skips it, so nothing is untested. With `host` lci evaluates the `if:`. lci only, too careful and not a wrong pass.',
 '- A program built on `ubuntu-latest` (glibc of 26.04) and run in a job on `ubuntu-22.04` runs in lci, since both jobs use the host. Design (README, "This machine, not hosted runners"). Not run on GitHub.',
 '- A wrong label without `self-hosted` (`ubuntu-lates`) is a full match. ADR 0008: other labels count as the host.',
 '- `ImageOS` names the host and not the label. ADR 0138. Image variables are the area of child NR.', '',
 '## Not verified', '',
 '- PyPy and GraalPy per image (#1166 covers them; the download host is refused here), setup-ruby and setup-zig (no shim, left out by the rules).',
 '- setup-dotnet in containers: no network in containers here.',
 '- arm64 runners on GitHub: only the two legs of `nt-min-covart` ran. The arm rows of the Python table come from the manifest, not from runs.',
 '- Retired labels for 24 hours: the runs were ended after 5 minutes.', '']
open(R + 'findings/nt.md', 'w').write('\n'.join(o))
