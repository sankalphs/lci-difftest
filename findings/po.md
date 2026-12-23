# PO: Ruby, Perl, OCaml, Maven, Gradle

lci main e0abca6, Linux (Ubuntu 24.04), all fixtures with `--isolate`.

## po1: --isolate: a reused slot keeps old file times, so `make` takes a file restored by actions/cache as up to date; GitHub builds it again (false red and false green)

Minimal workflow (fixture `po-min-slotmtime`; `Makefile`: `app.txt: src/app.in` with `sed 's/@MODE@/$(MODE)/' $< > $@`, so MODE is not a prerequisite):

```yaml
name: min-slotmtime
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: make MODE=debug
      - uses: actions/cache/save@v4
        with: { path: app.txt, key: 'app-${{ github.run_id }}' }
      - uses: actions/upload-artifact@v4
        with: { name: debug, path: app.txt }
  test:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/cache/restore@v4
        with: { path: app.txt, key: 'app-${{ github.run_id }}', fail-on-cache-miss: true }
      # the checkout is newer than the restored file, so make builds it again
      - run: make MODE=release
      - run: |
          echo "DIFF::app=$(cat app.txt)"
          echo "DIFF::newer=$([ src/app.in -nt app.txt ] && echo checkout || echo cache)"
          grep -q release app.txt
      - uses: actions/upload-artifact@v4
        with: { name: release, path: app.txt }
  report:
    needs: test
    if: always()
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
      - run: echo "DIFF::files=$(find . -name app.txt | sort | paste -sd,)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51263109547. The checkout of job `test` writes all files new, so `src/app.in` is newer than the restored `app.txt`, `make MODE=release` builds it again: `DIFF::app=mode=release`, green.

**Actual (lci, `--isolate`):** the checkout step says `reused the workspace of the last run of this leg; only changed files are written`, and `src/app.in` keeps the modification time of an earlier checkout. The restored file is newer: `make: 'app.txt' is up to date.`, `DIFF::app=mode=debug`, exit 1.

**The other direction is a false green** (fixture `po-min-slotperl`, a normal `perl Makefile.PL && make` module that restores `Makefile`, `blib` and `pm_to_blib` from actions/cache). GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51263116036, `make test` fails with exit code 2, because `Makefile.PL` is newer than the restored `Makefile` ("Your Makefile has been rebuilt"). lci: `make test` passes, the run is green.

**When it happens**

- Jobs that share the run workspace (ADR 0195, a run with upload-artifact and download-artifact): already in the first run, because job `test` reuses the clone of job `build`. Both fixtures do this.
- Other isolated jobs (ADR 0122 slot per leg): the first run is right, the second and later runs of the same commit are wrong. Without the artifact steps the same workflow gave exit 0, then 1, then 1.
- `LCI_SLOTS=0`: right in each run (2 of 2 for both fixtures). With slots: wrong in 3 of 3.

**Likely cause:** `internal/shims/fresh.go` (`Checkout` path with `reused`, and `scrubClone`): `git checkout --force` in the reused clone writes only the files that differ. ADR 0122 keeps the old times on purpose, for the Go test cache; it does not mention tools that compare file times with a restored cache (make, MakeMaker, and others that work in that way). A possible limit: give the tracked files a new time when the job has an actions/cache restore step.

#503 (rounded times of cache members) is a different cause with a similar symptom.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all po-min-slotmtime po-min-slotperl   # pushes the fx/ branches, runs lci, compares
# or by hand
git clone -q -b fx/po-min-slotmtime https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/po-min-slotmtime
lci run --json --isolate --no-cache               # each run gives the wrong result
LCI_SLOTS=0 lci run --json --isolate --no-cache   # same result as GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 has the bug from the second run on (exit 0, 1, 1 and 1, 0, 0); that main is wrong in the first run is new with the run workspace of ADR 0195.

## po2: --isolate: a nested git repository (staged with `git add -A`, or `git init` in a tracked folder) survives the checkout of a reused slot and is seen by the next job or run

Minimal workflow (fixture `po-min-slotnested`):

```yaml
name: min-slotnested
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: |
          git init -q dep
          echo data > dep/v.txt
          git -C dep add v.txt
          git -C dep -c user.name=x -c user.email=x@example.invalid commit -qm x
      - name: no uncommitted changes to tracked files
        run: |
          git add -A
          git diff --cached --name-only
      - uses: actions/upload-artifact@v4
        with: { name: a, path: a.txt }
  test:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: |
          echo "DIFF::status=[$(git status --porcelain)]"
          echo "DIFF::hash=[${{ hashFiles('**/v.txt') }}]"
      - name: needs dep, but the job does not make it
        run: cat dep/v.txt
      - uses: actions/upload-artifact@v4
        with: { name: b, path: a.txt }
  report:
    needs: test
    if: always()
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
      - run: echo "DIFF::test=${{ needs.test.result }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51263676806. Job `test` has a new checkout: `DIFF::status=[]`, `DIFF::hash=[]`, `cat dep/v.txt` fails, exit 1.

**Actual (lci, `--isolate`):** `dep/` of job `build` is still there after the checkout of job `test`: `DIFF::status=[?? dep/]`, `hashFiles('**/v.txt')` gives a hash, `cat dep/v.txt` passes. The run is green: a false green for a job that needs a folder it does not make.

**Second form, false red** (fixture `po-min-slotdotgit`): job `build` runs `git init -q sample`, where `sample` is a folder with tracked files. GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/51264119027, `DIFF::dotgit=no`, green. lci: `sample/.git` stays, `DIFF::dotgit=yes`, and `git -C sample rev-parse --show-toplevel` in job `test` is not the workspace: exit 1.

**When it happens:** in jobs that share the run workspace (ADR 0195) in the first run; in the slot of one leg (ADR 0122) from the second run on. A job `checkout`, `test ! -e sample/.git`, `git init -q sample` gives exit 0 in a new slot and exit 1 in each later run. 3 of 3 runs wrong with slots, 2 of 2 right with `LCI_SLOTS=0`.

**Likely cause:** `internal/shims/fresh.go:scrubClone`. It runs `git clean -ffdxq` while the index is still that of the last run, and `git checkout --force` after it.

- Form 1: `git add -A` put `dep` in the index as a gitlink, so the clean takes it as tracked. The later checkout removes the entry but cannot remove the folder (`warning: unable to rmdir 'dep': Directory not empty`). Checked with git alone: a second `git clean -ffdx` after the checkout removes it.
- Form 2: `git clean` never removes a `.git` in a folder that has tracked files, so a second clean does not help there. `slotLeftovers` could refuse the slot when it finds a `.git` below the root.

Same family as #145 (git state that a reused slot keeps); that one is closed, and these two forms are not covered by its fix.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all po-min-slotnested po-min-slotdotgit   # pushes the fx/ branches, runs lci, compares
# or by hand
git clone -q -b fx/po-min-slotnested https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/po-min-slotnested
lci run --json --isolate --no-cache               # each run gives the wrong result
LCI_SLOTS=0 lci run --json --isolate --no-cache   # same result as GitHub
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Between jobs of one run: main only (5b2d0a9 has no run workspace and agrees with GitHub in 3 of 3 runs of both fixtures). From run to run of the same leg: 5b2d0a9 has it too.

## Fixtures and runs

| Fixture | GitHub run | Result |
|---|---|---|
| po-rb-gem2 | https://github.com/sankalphs/lci-difftest/actions/runs/51261373063 | MATCH |
| po-rb-rspec | https://github.com/sankalphs/lci-difftest/actions/runs/51259910255 | MATCH |
| po-pl-dist2 | https://github.com/sankalphs/lci-difftest/actions/runs/51261378851 | MATCH (perl version text only) |
| po-ml-dune | https://github.com/sankalphs/lci-difftest/actions/runs/51259927512 | MATCH |
| po-mvn-multi2 | https://github.com/sankalphs/lci-difftest/actions/runs/51261366103 | MATCH |
| po-gradle-kt | https://github.com/sankalphs/lci-difftest/actions/runs/51261234868 | only Gradle version differences and host state (see below) |
| po-poly | https://github.com/sankalphs/lci-difftest/actions/runs/51261755146 | MATCH |
| po-app-serve | https://github.com/sankalphs/lci-difftest/actions/runs/51261762399 | MATCH |
| po-lang-match2 | https://github.com/sankalphs/lci-difftest/actions/runs/51262330320 | MATCH (OCaml version text only) |
| po-java-tc | https://github.com/sankalphs/lci-difftest/actions/runs/51262335612 | MATCH (`j.path` is an error of the marker regex: it reads 17.0.21.1 as 21) |
| po-min-slotmtime | https://github.com/sankalphs/lci-difftest/actions/runs/51263109547 | po1 |
| po-min-slotperl | https://github.com/sankalphs/lci-difftest/actions/runs/51263116036 | po1 |
| po-min-slotnested | https://github.com/sankalphs/lci-difftest/actions/runs/51263676806 | po2 |
| po-min-slotdotgit | https://github.com/sankalphs/lci-difftest/actions/runs/51264119027 | po2 |

First drafts, results as the final ones: po-rb-gem 51259557683, po-pl-dist 51259919359, po-mvn-multi 51260499215, po-lang-match 51261747561 (both sides refuse the file). First draft without a finding: po-min-slotgitlink 51263510532 (MATCH, because job `test` had no artifact step and so had its own slot).

## Not findings

- po-gradle-kt: the Gradle version differs (8.14.3 here). A second lci run took `check` from the build cache in the real Gradle home (host state, ADR 0087).
- Without `--isolate`, files of earlier jobs stay in the workspace (ADR 0040, ADR 0121).

## Not tested

- `cache: maven` of old setup-java tags (seen in v4.8.0) hashes only `**/pom.xml`; lci also takes `.mvn` files for all tags. Read in the source only, no GitHub run.
- R and Julia: not on both sides.

## Filing (orchestrator)
- po1, po2 filed after a second run with and without slots on both builds.
