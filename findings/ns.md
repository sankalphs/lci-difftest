# NS: codebases in languages that no other child has tried, lci main e0abca6

Linux only (host Ubuntu 24.04). A = good commit, B = planted bug, C = change of a file that the build tool finds in an unusual way. Tools: `findings/ns_gen.py` (makes the fixtures), `findings/ns_run.py` (runs A, B, C in the modes and compares conclusions, steps, step names, exit codes, `DIFF::` lines, annotations and artifact names with GitHub).

## 1. A package that a job builds and then installs to test it (`dotnet pack` with a local feed, `yarn add ../pkg.tgz`, `zef install .`) is the one of an earlier leg or commit when the version is the same, also with `--isolate` and `--hosted` (false green)

- Key ns1. OS: linux. Fixtures `ns-min-nugetlocal`, `ns-min-packsmoke`.
- Duplicate check: no hit in the tracker (`dd.py`) or in the issues files for nuget, yarn, zef, "same version" and local feeds. Related: #1128 (uv, shared mode only), #1122 (Go test cache). ADR 0087 has the shared home as a known gap in general, so the maintainer may see this as documented; the false green and its three tools are not named there.

Minimal workflow (fixture `ns-min-nugetlocal`, a library with version 1.0.0 and an app that takes it from the folder `packages`):

```yaml
name: ns-min-nugetlocal
on: push
jobs:
  package:
    runs-on: ubuntu-24.04
    strategy:
      fail-fast: false
      matrix: {configuration: [Debug, Release]}
    steps:
      - uses: actions/checkout@v5
      - run: dotnet pack lib -c ${{ matrix.configuration }} -o packages -v q -nologo
      - name: test the package                 # app/nuget.config has only ../packages as source of Ns.Slug
        run: dotnet run --project app
```

The Release build has a bug (`#if DEBUG` keeps the `Trim()`).

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51430974961: `package (Debug)` is green, `package (Release)` fails with exit code 1 (`DIFF::slug=-hello-world-`).

**Actual (lci):** both legs are green, exit 0, with `lci run`, `--isolate` and `--hosted`. The second leg packs its own `Ns.Slug.1.0.0.nupkg`, but its app gets the package of the first leg. With `--isolate --parallel 2` both legs failed in my run: the good Debug leg got the package of the Release leg (false red). Which leg wins should depend on the one that restores first. `warnings` and `gaps` are empty.

It is the same for two commits. With only the Debug leg: commit A is good, commit B removes the `Trim()` and keeps version 1.0.0. lci is green for B in the default mode, with `--isolate` and with `--hosted`, although the job runs in full (no leg cache). By the result of the Release leg above, GitHub is red for this content; the two-commit form itself was not pushed.

**Cause:** the package manager takes a package with the same name and version as already installed. On GitHub each job has an empty home, so this never happens. In lci the home is the one of the user, for all legs and runs (zef as root, as in my test, installs in the system folder of Raku; as another user it should be `~/.raku`, not tested). Three package managers do it (measured):

| Tool | Command of the test | Where the old package comes from | GitHub |
|---|---|---|---|
| NuGet | `dotnet run` / `dotnet restore` with a local feed | `~/.nuget/packages/<id>/<version>` | run above |
| yarn 1.22 | `yarn add ../pkg-1.0.0.tgz` | `~/.cache/yarn` | https://github.com/sankalphs/lci-difftest/actions/runs/51431174594 (`yarn (production)` red) |
| zef (Raku) | `zef install .` | the installed module ("All candidates are currently installed") | same run (`raku (fast)` red) |

The last two are fixture `ns-min-packsmoke`; lci is green for all four legs in the default mode, with `--isolate` and with `--hosted`. `npm install ../pkg-1.0.0.tgz` is not affected (checked by hand with npm 10.9).

"Pack, then install the package and test it" is the usual last check of a library, and the version changes only at a release. So after the first run this check tests the old package until the version changes or the folder is removed. The package also stays in the home of the user.

ADR 0087 lists "a file in `$HOME` stays for the next job" as a known gap. This is a false green that comes from it, also with `--isolate`, and no message names it. #1128 is the same kind of problem for uv, only in the shared mode; #1122 is the one for the Go test cache.

**Possible fix:** with `--isolate` and `--hosted`, a `NUGET_PACKAGES` folder for each leg gives the result of GitHub (tested with a job `env:`: Debug green, Release red). The download cache of NuGet (`~/.local/share/NuGet/http-cache`) could stay shared, so packages from nuget.org are not downloaded again (not tested). `YARN_CACHE_FOLDER` can do the same for yarn 1 (not tested). A smaller step: a warning when a job installs a package that it built itself.

**Repro**

```sh
git clone -q -b fx/ns-min-nugetlocal https://github.com/sankalphs/lci-difftest.git r && cd r
export HOME=$(mktemp -d)                 # keep the package out of your own home
git config --global user.name t && git config --global user.email t@example.invalid
lci run --json --isolate --no-cache      # exit 0; GitHub: package (Release) is red
grep -rh DIFF:: .git/lci/runs            # two times hello-world
```

It needs a .NET 8 SDK. Linux only was tested.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), .NET SDK 8.0.134, yarn 1.22.22, zef of Raku 2022.12. 5b2d0a9 behaves the same with `--isolate` (both fixtures), so this is not "(main only)".

## Fixtures and what was compared

Modes: H = harness, I = `--isolate`, P = `--isolate --parallel 3`, IC = P with a kept actions/cache and A, B, C, A, D = default mode with the leg cache and A, B, B `--failed`, C, A, AC = default mode A, C.

`runs-on` is `ubuntu-latest` in ns-native (now the image ubuntu-26.04) and `ubuntu-24.04` in the other groups, so that the tool versions are those of the host.

| Language | Run A | Run B | Run C |
|---|---|---|---|
| Ada (gprbuild, debug/release, JUnit, gnat matcher) | https://github.com/sankalphs/lci-difftest/actions/runs/51426690414 | https://github.com/sankalphs/lci-difftest/actions/runs/51426698624 | https://github.com/sankalphs/lci-difftest/actions/runs/51426707379 |
| NASM + make (incbin, artifact modes) | https://github.com/sankalphs/lci-difftest/actions/runs/51426690458 | https://github.com/sankalphs/lci-difftest/actions/runs/51426698609 | https://github.com/sankalphs/lci-difftest/actions/runs/51426707306 |
| gawk + make (AWKPATH, golden, lint) | https://github.com/sankalphs/lci-difftest/actions/runs/51426690313 | https://github.com/sankalphs/lci-difftest/actions/runs/51426698849 | https://github.com/sankalphs/lci-difftest/actions/runs/51426707277 |
| COBOL (copybook by COBCPY, golden file) | https://github.com/sankalphs/lci-difftest/actions/runs/51426690473 | https://github.com/sankalphs/lci-difftest/actions/runs/51426698702 | https://github.com/sankalphs/lci-difftest/actions/runs/51426707351 |
| D (dub test, coverage, string imports) | https://github.com/sankalphs/lci-difftest/actions/runs/51426690432 | https://github.com/sankalphs/lci-difftest/actions/runs/51426698869 | https://github.com/sankalphs/lci-difftest/actions/runs/51426707243 |
| Forth (GFORTHPATH) | https://github.com/sankalphs/lci-difftest/actions/runs/51426690425 | https://github.com/sankalphs/lci-difftest/actions/runs/51426698662 | https://github.com/sankalphs/lci-difftest/actions/runs/51426707750 |
| Objective-C (2 legs, -Werror) | https://github.com/sankalphs/lci-difftest/actions/runs/51426690388 | https://github.com/sankalphs/lci-difftest/actions/runs/51426698564 | https://github.com/sankalphs/lci-difftest/actions/runs/51426707349 |
| V 0.4.9 (toolchain in actions/cache, fmt/vet/test) | https://github.com/sankalphs/lci-difftest/actions/runs/51426690441 | https://github.com/sankalphs/lci-difftest/actions/runs/51426698611 | https://github.com/sankalphs/lci-difftest/actions/runs/51426707522 |
| F# + VB (.NET 8, pack, fsi, fsx shell) | https://github.com/sankalphs/lci-difftest/actions/runs/51428885171 | https://github.com/sankalphs/lci-difftest/actions/runs/51428894906 | https://github.com/sankalphs/lci-difftest/actions/runs/51428908506 |
| Haskell (cabal, multi-line matcher, artifact, 4 legs) | https://github.com/sankalphs/lci-difftest/actions/runs/51428885404 | https://github.com/sankalphs/lci-difftest/actions/runs/51428894987 | https://github.com/sankalphs/lci-difftest/actions/runs/51428908509 |
| Raku (prove6, inline shell) | https://github.com/sankalphs/lci-difftest/actions/runs/51428885311 | https://github.com/sankalphs/lci-difftest/actions/runs/51428894850 | https://github.com/sankalphs/lci-difftest/actions/runs/51428908654 |
| Vala (gresource, gettext, vapi) | https://github.com/sankalphs/lci-difftest/actions/runs/51428885336 | https://github.com/sankalphs/lci-difftest/actions/runs/51428894835 | https://github.com/sankalphs/lci-difftest/actions/runs/51428908572 |
| Coq (coq_makefile, cache, extraction) | https://github.com/sankalphs/lci-difftest/actions/runs/51429682723 | https://github.com/sankalphs/lci-difftest/actions/runs/51429693135 | https://github.com/sankalphs/lci-difftest/actions/runs/51429700530 |
| Gherkin (behave, cucumber-js) | https://github.com/sankalphs/lci-difftest/actions/runs/51429684131 | https://github.com/sankalphs/lci-difftest/actions/runs/51429693721 | https://github.com/sankalphs/lci-difftest/actions/runs/51429700624 |
| GraphQL schema (node, npm ci) | https://github.com/sankalphs/lci-difftest/actions/runs/51429682716 | https://github.com/sankalphs/lci-difftest/actions/runs/51429693112 | https://github.com/sankalphs/lci-difftest/actions/runs/51429700434 |
| Jsonnet + CUE + Rego (dynamic matrix) | https://github.com/sankalphs/lci-difftest/actions/runs/51429682671 | https://github.com/sankalphs/lci-difftest/actions/runs/51429693092 | https://github.com/sankalphs/lci-difftest/actions/runs/51429700424 |
| bats + shellspec (bash, dash) | https://github.com/sankalphs/lci-difftest/actions/runs/51429682506 | https://github.com/sankalphs/lci-difftest/actions/runs/51429693477 | https://github.com/sankalphs/lci-difftest/actions/runs/51429700418 |
| Standard ML (Poly/ML) | https://github.com/sankalphs/lci-difftest/actions/runs/51429682677 | https://github.com/sankalphs/lci-difftest/actions/runs/51429693225 | https://github.com/sankalphs/lci-difftest/actions/runs/51429700673 |
| SystemVerilog (verilator lint, sim, coverage) | https://github.com/sankalphs/lci-difftest/actions/runs/51429682659 | https://github.com/sankalphs/lci-difftest/actions/runs/51429693308 | https://github.com/sankalphs/lci-difftest/actions/runs/51429700724 |
| VHDL (ghdl, 4 legs) | https://github.com/sankalphs/lci-difftest/actions/runs/51429682629 | https://github.com/sankalphs/lci-difftest/actions/runs/51429697417 | https://github.com/sankalphs/lci-difftest/actions/runs/51429700835 |
| XSLT + Relax NG + DTD catalog | https://github.com/sankalphs/lci-difftest/actions/runs/51429682712 | https://github.com/sankalphs/lci-difftest/actions/runs/51429693613 | https://github.com/sankalphs/lci-difftest/actions/runs/51429700410 |
| 12 languages as `shell:` of a step (sha256sum, od, make, gawk, jsonnet, bats, xsltproc, m4, coqtop, raku, gforth, poly; `ns-langshell`) | https://github.com/sankalphs/lci-difftest/actions/runs/51430213341 | | |

Results:

- **ns-logic**: I, P and IC have no difference for A, B, C. H: one difference, the coverage marker of verilator, because I had removed a helper program of verilator in my own tool folder; the later modes match.
- **ns-managed**: H, I, P and IC have no difference in the last runs. An earlier P run of C had one: a race of two `valac` processes in the Makefile of the fixture under `make -j3`.
- **ns-langshell**: H matches; the lines of sha256sum and od are the same as in the GitHub log.
- **ns-native**: H and I differ only by the environment or the fixture: Ada lint is red on GitHub (`gcc` of ubuntu-26.04 cannot start gnat1), nasm prints two more warnings on GitHub (probably another nasm version), DWARF size and hash of one object, the leg that fail-fast cancels, and the order of one file under `make -j4`. In H the V setup job also failed in lci with exit 50; I had started A, B and C at the same time in one home.
- **ns-native P and IC**: the V matrix legs fail with `restore cache ...: file exists`. This is #1099, with no new facts.
- **D and AC**: all remaining differences come from ignored build output in the shared work tree (known class, #966, #1122, #1128). False greens of C or wrong values were seen for Coq (`.vo`), Raku (`.precomp`), Vala (header without a make rule), NASM (`incbin` without a make rule), gawk (`.done` files) and an old `.nupkg` in the output folder. For Raku A then C I checked that `--isolate` is right; the other ones are right in mode I.
- MSBuild node reuse with `--isolate --parallel 2`: no problem (each leg has its own TMPDIR, no process stays).
- V keeps compiled C objects in `~/.vmodules/.cache` and takes an old one after a header change outside lci too, but a lci fixture for it matched the expected result with `--isolate`; not published. It was stale in the default mode (known class).

Not verified:

- Contents of artifact zips on GitHub (the download host is refused here); only names and the `DIFF::files` lines of the download jobs were compared.
- Scala 3: not possible here (repo.scala-sbt.org is refused, Maven Central answers 429). Agda, Lean, Octave, Smalltalk, Solidity, Dhall, Starlark, Clojure: not tried.
- `--failed` for ns-managed was compared in one full run only; its differences were the jobs that `--failed` does not select and warnings that an incremental build does not print again.
- ns1: the form with two commits was not pushed to GitHub; Windows was not tested.

## Filing (orchestrator)
- ns1 is #1188. NuGet repeated on e0abca6 (default, --isolate, --hosted) and 5b2d0a9 (--isolate), the two-commit form with a control, yarn and Raku with --isolate on e0abca6.
- `ns_gen.py` reads its sources from a folder of the test machine that is not kept; the generated fixtures are complete.
