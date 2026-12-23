# PM: actions/cache, artifacts and the glue between jobs, lci main e0abca6

Linux only (Ubuntu 24.04 host). Read against ADR 0169, 0174, 0187, 0195; cache-mode (ADR 0173) is in `pe.md`. Tools: `findings/pm_fuzz/`
(random `path:` and `hashFiles` patterns, @actions/glob 0.6.1 in Node against lci: `run.py` for upload-artifact and hashFiles, `runc.py` for the
members of a cache entry), `findings/pm_write.py` (writes this file and `issues-pm.json`).


## 1. actions/cache save with `path: "**/node_modules"` never ends in a workspace whose packages link each other (pnpm, npm workspaces); `timeout-minutes`, SIGINT and SIGTERM do not stop lci

- Key pm1. OS: linux. Class: hang (false red). Fixture `pm-min-loop`.
- Duplicate check (`dd.py`, open and closed): node_modules+cache+link, symlink+loop, cache+hang: #763 (upload-artifact, closed) only.

Minimal workflow (fixture `pm-min-loop`):

```yaml
on: push
jobs:
  install:
    runs-on: ubuntu-latest
    timeout-minutes: 2
    steps:
      - name: three workspace packages that depend on each other, linked as pnpm links them
        run: |
          for p in a b c; do mkdir -p packages/$p/node_modules/dep; echo d > packages/$p/node_modules/dep/i.js; done
          for p in a b c; do for q in a b c; do [ $p = $q ] || ln -s ../../$q packages/$p/node_modules/$q; done; done
      - uses: actions/cache/save@v5
        with: {key: "pm-loop-${{ github.run_id }}", path: "**/node_modules"}
      - run: rm -rf packages/*/node_modules
      - id: r
        uses: actions/cache/restore@v5
        with: {key: "pm-loop-${{ github.run_id }}", path: "**/node_modules"}
      - run: |
          echo "DIFF::hit=${{ steps.r.outputs.cache-hit }}"
          echo "DIFF::files=$(find packages -type f | LC_ALL=C sort | tr '\n' ' ')"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51254052855 (`success`, the save takes about a second). `DIFF::hit=true`, `DIFF::files=packages/a/node_modules/dep/i.js packages/b/node_modules/dep/i.js packages/c/node_modules/dep/i.js`.

**Actual (lci):** the save step uses one CPU core and does not end. It runs past the job's `timeout-minutes: 2`: the same job in fixture `pm-cache2` was stopped by hand after about 10 minutes. SIGINT and then SIGTERM have no effect; only SIGKILL stops lci. With two packages (one link each way) the step passes at once; with three packages each level of the walk has two links to follow, up to the limit of 40 links in a path (about 2^40 paths).

`**/node_modules` is the usual cache path of a monorepo, and workspace packages that depend on each other in a cycle are common.

**Likely cause:** `internal/shims/cache.go` `globPaths`: `doublestar.Glob(os.DirFS(base), rest)` follows a link before `/node_modules` and has no loop check. `@actions/glob` keeps the real paths of the directories above (traversal chain) and skips a directory that is in it, as `walkFollow` in `artifact_shims.go` does for upload-artifact. The walk also takes no context, so the job timeout and the signals wait for it.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pm-min-loop   # pushes fx/pm-min-loop, runs lci, compares
                                                       # (the lci leg does not end: stop it with SIGKILL)
# or by hand
git clone -q -b fx/pm-min-loop https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pm-min-loop
lci run --json --os-policy strict --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 and 5b2d0a9 behave the same, so this is not a regression.


## 2. (Linux) upload-artifact: a named pipe in the uploaded folder blocks lci forever (`timeout-minutes` does not stop it) and a socket fails the step; GitHub skips both and uploads the rest

- Key pm2. OS: linux. Class: hang (false red). Fixture `pm-min-shimstop`.
- Duplicate check (`dd.py`, open and closed): fifo, pipe: #456 (summary file), #539 (checkout) only.

Minimal workflow (fixture `pm-min-shimstop`):

```yaml
on: push
jobs:
  logs:
    runs-on: ubuntu-latest
    timeout-minutes: 1
    steps:
      - run: mkdir -p out && echo log > out/run.log && mkfifo out/pipe   # a named pipe that a test server left
      - uses: actions/upload-artifact@v7
        with: {name: logs, path: out}
  verdict:
    needs: logs
    if: always()
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::logs=${{ needs.logs.result }}"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51253534453 (`success`). The upload warns `A non-blocking warning has occurred during artifact zip creation: ENTRYNOTSUPPORTED`, stores `run.log` without the pipe, and passes. `DIFF::logs=success`.

A Unix socket in the folder (fixture `pm-min-socket`, https://github.com/sankalphs/lci-difftest/actions/runs/51255868708) is skipped in the same way: `DIFF::upload=success`, `DIFF::files=run.log`.

**Actual (lci):** the upload step never ends (stopped after 100 s with `timeout-minutes: 1`). SIGINT and SIGTERM do not stop lci; only SIGKILL does. The run gives no result. With the socket the step fails: `open <workspace>/out/db.sock: no such device or address`, and nothing is uploaded. Data folders of a database or an agent hold such files.

**Likely cause:** `internal/shims/artifacts.go` `copyFile`: `os.Open` of a FIFO waits for a writer, and of a socket gives ENXIO. `collect` keeps every entry that is not a directory; it can leave out an entry whose stat is not a regular file (GitHub warns for each). `uploadArtifact` ignores its context (`_ context.Context`), so a timeout or a signal cannot end it. #456 is the same block for a FIFO in place of the step summary file.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pm-min-shimstop   # pushes fx/pm-min-shimstop, runs lci, compares
                                                       # (the lci leg does not end: stop it with SIGKILL)
# or by hand
git clone -q -b fx/pm-min-shimstop https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pm-min-shimstop
lci run --json --os-policy strict --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 and 5b2d0a9 behave the same, so this is not a regression.


## 3. actions/cache: a save that cannot read a file fails the step or the post step and the job; GitHub only warns "Failed to save" and passes

- Key pm3. OS: linux. Class: false red. Fixture `pm-min-savedenied`.
- Duplicate check (`dd.py`, open and closed): cache+save+permission, unreadable: #763, #273, #727 (other parts) only.

Minimal workflow (fixture `pm-min-savedenied`):

```yaml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: mkdir -p data && echo x > data/x && echo k > data/key && chmod 000 data/key
      - {id: s, uses: actions/cache/save@v5, with: {key: "pm-den-${{ github.run_id }}", path: data}}
      - run: echo "DIFF::save=${{ steps.s.outcome }}"
  post:
    runs-on: ubuntu-latest
    steps:
      - {uses: actions/cache@v5, with: {key: "pm-den2-${{ github.run_id }}", path: data}}
      - run: mkdir -p data && echo k > data/key && chmod 000 data/key
  verdict:
    needs: [test, post]
    if: always()
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::jobs=${{ needs.test.result }} ${{ needs.post.result }}"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51252407943: `DIFF::save=success`, `DIFF::jobs=success success`. Both saves log `##[warning]Failed to save: "/usr/bin/tar" failed with error: The process '/usr/bin/tar' failed with exit code 2`.

**Actual (lci):** `DIFF::jobs=failure failure`, exit 1:

```
test 2 Run actions/cache/save@v5 failure    save cache pm-den-...: open <workspace>/data/key: permission denied
post 3 Post Run actions/cache@v5 failure    save cache pm-den2-...: open <workspace>/data/key: permission denied
```

A file that the user cannot read in a cached folder comes from a container that ran as root, from `sudo`, or from a tool that writes keys with mode 000.

**Likely cause:** `internal/shims/cache.go` `cacheStep`: the `save` closure returns `fmt.Errorf("save cache %s: %w", ...)` for every error of `saveEntry`. The toolkit's `saveCache` catches every error that is not a validation error and logs a warning, and `saveImpl` of the action catches the rest: a save never fails a step. ADR 0102 keeps the failed restore as an error on purpose; no ADR says it for the save.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pm-min-savedenied   # pushes fx/pm-min-savedenied, runs lci, compares
                                                       # (needs a user other than root, else both pass)
# or by hand
git clone -q -b fx/pm-min-savedenied https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pm-min-savedenied
lci run --json --os-policy strict --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 and 5b2d0a9 behave the same, so this is not a regression. Run lci as a user other than root: root reads the file.


## 4. upload-artifact `archive: false` of a `.zip` file: download-artifact extracts it on GitHub (the folder has the content, not the zip); lci gives back `bundle.zip`

- Key pm4. OS: linux. Class: false green. Fixture `pm-min-rawzip`.
- Duplicate check (`dd.py`, open and closed): archive: false, raw+artifact: none.

Minimal workflow (fixture `pm-min-rawzip`):

```yaml
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - run: mkdir -p site && echo hi > site/index.html && python3 -m zipfile -c bundle.zip site
      - uses: actions/upload-artifact@v7
        with: {path: bundle.zip, archive: false}
  deploy:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v8
        with: {name: bundle.zip, path: in}
      - run: |
          echo "DIFF::files=$(cd in && find . -type f | sort | tr '\n' ' ')"
          unzip -q in/bundle.zip -d out
          echo "DIFF::deployed=yes"
  verdict:
    needs: deploy
    if: always()
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::deploy=${{ needs.deploy.result }}"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51252369079: `DIFF::files=./site/index.html`, then `unzip` fails with exit code 9 (no `in/bundle.zip`): `DIFF::deploy=failure`. The upload sends the file with the type `application/zip` (from its extension, in any case: `UP.ZIP` too), and every download-artifact version extracts a blob of that type. v4, v5, v7 and v8 do the same (fixture `pm-raw`, https://github.com/sankalphs/lci-difftest/actions/runs/51249266202). A `.whl`, `.tar.gz` or other file stays as it is with v8.

**Actual (lci):** `DIFF::files=./bundle.zip`, `DIFF::deployed=yes`, `DIFF::deploy=success`: a false green for a job that unzips the file again, and a false red for a job that uses the extracted files as GitHub gives them.

**Likely cause:** `internal/shims/artifact_shims.go` `uploadArtifact` / `downloadArtifact`: the store has no mark for a raw upload, and the download copies the stored file. The download must extract a raw artifact whose name ends in `.zip` (any case). `skip-decompress: true` of v8 is the way to keep it.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pm-min-rawzip   # pushes fx/pm-min-rawzip, runs lci, compares
# or by hand
git clone -q -b fx/pm-min-rawzip https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pm-min-rawzip
lci run --json --os-policy strict --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 and 5b2d0a9 behave the same, so this is not a regression.


## 5. download-artifact v4 to v7 of an artifact that upload-artifact v7 stored with `archive: false` fails on GitHub ("Artifact download failed after 5 retries"); lci passes

- Key pm5. OS: linux. Class: false green. Fixture `pm-min-rawold`.
- Duplicate check (`dd.py`, open and closed): archive: false, 5 retries: none.

Minimal workflow (fixture `pm-min-rawold`):

```yaml
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - run: echo '{"ok":true}' > report.json
      - uses: actions/upload-artifact@v7
        with: {path: report.json, archive: false}
  read:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - {id: v4, continue-on-error: true, uses: actions/download-artifact@v4, with: {name: report.json, path: v4}}
      - {id: v6, continue-on-error: true, uses: actions/download-artifact@v6, with: {name: report.json, path: v6}}
      - {id: v7, continue-on-error: true, uses: actions/download-artifact@v7, with: {name: report.json, path: v7}}
      - {id: v8, continue-on-error: true, uses: actions/download-artifact@v8, with: {name: report.json, path: v8}}
      - run: echo "DIFF::v4.v6.v7.v8=${{ steps.v4.outcome }} ${{ steps.v6.outcome }} ${{ steps.v7.outcome }} ${{ steps.v8.outcome }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51253540937: `v4.v6.v7.v8=failure failure failure success`. Only v8 can read a file that is not a zip; the older versions unzip it, retry 5 times and fail with `Unable to download artifact(s): Unable to download and extract artifact: Artifact download failed after 5 retries.` v5 fails too (fixture `pm-raw`, https://github.com/sankalphs/lci-difftest/actions/runs/51249266202).

**Actual (lci):** `success success success success`: a false green for the usual step of a workflow that moved only the upload to v7.

**Likely cause:** `internal/shims/artifact_shims.go` `downloadArtifact` does not know that the artifact is raw. With a mark in the store, a major below 8 must fail for a raw artifact that is not a zip (see also the issue about `archive: false` of a `.zip` file).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pm-min-rawold   # pushes fx/pm-min-rawold, runs lci, compares
# or by hand
git clone -q -b fx/pm-min-rawold https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pm-min-rawold
lci run --json --os-policy strict --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 and 5b2d0a9 behave the same, so this is not a regression.


## 6. upload-artifact `archive: false` with `overwrite: true` deletes the artifact named by `name:` (default `artifact`), not the one of the file: GitHub then fails with 409; lci replaces the file and passes

- Key pm6. OS: linux. Class: false green. Fixture `pm-min-rawow`.
- Duplicate check (`dd.py`, open and closed): overwrite+name, 409: none for raw uploads.

Minimal workflow (fixture `pm-min-rawow`):

```yaml
on: push
jobs:
  up:
    runs-on: ubuntu-latest
    steps:
      - run: echo keep > keep.txt; echo 1 > r.txt
      - {uses: actions/upload-artifact@v7, with: {path: keep.txt}}   # name: artifact
      - {uses: actions/upload-artifact@v7, with: {path: r.txt, archive: false}}
      - run: echo 2 > r.txt
      - {id: o, continue-on-error: true, uses: actions/upload-artifact@v7, with: {path: r.txt, archive: false, overwrite: true}}
      - {id: k, continue-on-error: true, uses: actions/download-artifact@v8, with: {name: artifact, path: k}}
      - {id: r, continue-on-error: true, uses: actions/download-artifact@v8, with: {name: r.txt, path: r}}
      - run: |
          echo "DIFF::second_upload=${{ steps.o.outcome }}"
          echo "DIFF::artifact_named_artifact=${{ steps.k.outcome }}"
          echo "DIFF::r.txt=$(cat r/r.txt)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51252382269:

```
DIFF::second_upload=failure               (409) Conflict: an artifact with this name already exists on the workflow run
DIFF::artifact_named_artifact=failure     Artifact not found for name: artifact
DIFF::r.txt=1
```

The action calls `deleteArtifactIfExists(inputs.artifactName)` with the `name` input before it uploads, and the raw upload then takes the file name. So the old `r.txt` stays, the new upload fails, and an unrelated artifact with the default name is gone.

**Actual (lci):** `second_upload=success`, `artifact_named_artifact=success`, `r.txt=2`: a false green for the upload and for the lost artifact.

**Likely cause:** `internal/shims/artifact_shims.go` `uploadArtifact` sets `name = filepath.Base(files[0])` for a raw upload and passes `overwrite` to `Artifacts.put` for that name. GitHub removes the artifact of the input name, then creates the file name without overwrite.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pm-min-rawow   # pushes fx/pm-min-rawow, runs lci, compares
# or by hand
git clone -q -b fx/pm-min-rawow https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pm-min-rawow
lci run --json --os-policy strict --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 and 5b2d0a9 behave the same, so this is not a regression.


## 7. (main only) upload-artifact `path: dist/**/` leaves out the files directly in `dist`; GitHub uploads all files

- Key pm7. OS: linux. Class: false red and lost files. Fixture `pm-min-dirstars`.
- Duplicate check (`dd.py`, open and closed): **/+root: #278 (hashFiles), #263 (the fix) only.

Minimal workflow (fixture `pm-min-dirstars`):

```yaml
on: push
jobs:
  up:
    runs-on: ubuntu-latest
    steps:
      - run: mkdir -p dist/js && echo '<html>' > dist/index.html && echo 1 > dist/js/app.js && mkdir -p flat && echo r > flat/report.xml
      - {uses: actions/upload-artifact@v7, with: {name: site, path: "dist/**/"}}
      - {uses: actions/upload-artifact@v7, with: {name: flat, path: "flat/**/", if-no-files-found: error}, id: f, continue-on-error: true}
      - {uses: actions/upload-artifact@v7, with: {name: nojs, path: "dist/**/\n!dist/js/"}}
      - run: 'echo "DIFF::flat=${{ steps.f.outcome }}"; echo "DIFF::hash=${{ hashFiles(''dist/**/'') == hashFiles(''dist'') }}"'
  down:
    needs: up
    runs-on: ubuntu-latest
    steps:
      - {uses: actions/download-artifact@v8, with: {path: in}}
      - run: echo "DIFF::files=$(cd in && find . -type f | LC_ALL=C sort | tr '\n' ' ')"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51252388057: `DIFF::files=./flat/report.xml ./nojs/index.html ./site/index.html ./site/js/app.js`, `DIFF::flat=success`.

**Actual (lci):** `DIFF::files=./js/app.js` and `DIFF::flat=failure`:

- `site` has only `js/app.js`: `index.html` is lost with no message.
- `flat/**/` finds no files, so `if-no-files-found: error` fails the step (false red) and the default uploads nothing with a warning.
- `dist/**/` with `!dist/js/` finds no files either (only one artifact is left, so the download puts it into `in/` itself).

`hashFiles('dist/**/')` and an actions/cache path `dist/**/` are right.

**Likely cause:** `internal/shims/artifact_shims.go` `(glob).matches`: for a pattern with a trailing separator (`dirOnly`, #263) the candidate is the parent directory of the file relative to the base, and a file directly in the base returns `false` at once. But `**` also matches the base itself (zero segments), so `dist/**/` selects `dist` and all files below it. #278 is the same gap in `hashFiles`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pm-min-dirstars   # pushes fx/pm-min-dirstars, runs lci, compares
# or by hand
git clone -q -b fx/pm-min-dirstars https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pm-min-dirstars
lci run --json --os-policy strict --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 has the bug too; 5b2d0a9 behaves as GitHub, so the regression came with the fix of #263 (e304744).


## 8. actions/cache and links: lci saves a broken link that GitHub leaves out, restores `dist/**` with a link to a folder outside it where GitHub misses, and writes through a link at the cached path itself where GitHub replaces it

- Key pm8. OS: linux. Class: false green (low). Fixture `pm-min-cachelinks`.
- Duplicate check (`dd.py`, open and closed): broken+symlink, actions/cache+symlink: #504, #380, #492 only.

Minimal workflow (fixture `pm-min-cachelinks`):

```yaml
on: push
env: {K: "pm-links-${{ github.run_id }}"}
jobs:
  save:
    runs-on: ubuntu-latest
    steps:
      - run: |
          mkdir -p dist other node_modules/p -- -d; echo 1 > dist/a.txt; echo o > other/o.txt; echo i > node_modules/p/i.js; echo d > -d/f
          ln -s ../other dist/lnk; ln -s nowhere broken
      - {uses: actions/cache/save@v5, with: {key: "${{ env.K }}-broken", path: "broken\ndist/a.txt"}}
      - {uses: actions/cache/save@v5, with: {key: "${{ env.K }}-out", path: "dist/**"}}
      - {uses: actions/cache/save@v5, with: {key: "${{ env.K }}-nm", path: node_modules}}
      - {uses: actions/cache/save@v5, with: {key: "${{ env.K }}-dash", path: "-d"}}
  restore:
    needs: save
    runs-on: ubuntu-latest
    steps:
      - run: mkdir -p shared/node_modules && echo mine > shared/node_modules/mine && ln -s shared/node_modules node_modules
      - {id: b, uses: actions/cache/restore@v5, with: {key: "${{ env.K }}-broken", path: "broken\ndist/a.txt"}}
      - {id: o, uses: actions/cache/restore@v5, with: {key: "${{ env.K }}-out", path: "dist/**"}}
      - {id: n, uses: actions/cache/restore@v5, with: {key: "${{ env.K }}-nm", path: node_modules}}
      - {id: d, uses: actions/cache/restore@v5, with: {key: "${{ env.K }}-dash", path: "-d"}}
      - run: |
          echo "DIFF::broken_link=$(test -L broken && echo restored || echo no)"
          echo "DIFF::link_outside_path=hit:${{ steps.o.outputs.cache-hit }}"
          echo "DIFF::root_link=$(test -L node_modules && echo link || echo dir) $(ls shared/node_modules | tr '\n' ' ')"
          echo "DIFF::dash=hit:${{ steps.d.outputs.cache-hit }}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51252395422:

```
DIFF::broken_link=no                 @actions/glob leaves out a broken link
DIFF::link_outside_path=hit:         "Failed to restore: ... tar failed with exit code 2", a miss
DIFF::root_link=dir mine             the link node_modules is replaced by a directory
DIFF::dash=hit:                      path "-d": tar reads it as an option, "Failed to save", nothing is stored
```

`dist/**` matches also the files behind `dist/lnk` (`dist/lnk/o.txt`). They are members of the tar after the link itself. In a job without the folder `other` tar cannot write them, so the restore fails and the step gives no `cache-hit`.

**Actual (lci):**

```
DIFF::broken_link=restored
DIFF::link_outside_path=hit:true
DIFF::root_link=link mine p
DIFF::dash=hit:true
```

The second case is a false green for a job that counts on the cache. In the third case the restored files go into the folder that the link points to (`shared/node_modules`), next to its own files.

**Likely cause:** `internal/shims/cache.go`: `globPaths` takes a literal path with `os.Lstat` and a glob match without a stat, so a broken link counts; `resolveCachePaths` drops the matches inside a selected directory, also behind a link. `internal/shims/cache_archive.go` `makeDir(dst, len(dst) > len(root))`: a link at the root is followed. ADR 0102 replaces a link only below a root "as GNU tar replaces it (without `--keep-directory-symlink`)"; tar does the same at the root.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pm-min-cachelinks   # pushes fx/pm-min-cachelinks, runs lci, compares
# or by hand
git clone -q -b fx/pm-min-cachelinks https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pm-min-cachelinks
lci run --json --os-policy strict --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 and 5b2d0a9 behave the same, so this is not a regression.


## 9. (low) @actions/glob rest: `hashFiles('go.mod/go.sum')` (a path below a file) fails on GitHub and is `''` in lci; escaped braces `\{x\}` and a class that starts with `]` match nothing in lci

- Key pm9. OS: linux. Class: false green (low). Fixture `pm-min-globrest`.
- Duplicate check (`dd.py`, open and closed): hashFiles+enotdir, escape+brace: #460 (upload) only.

Minimal workflow (fixture `pm-min-globrest`):

```yaml
on: push
jobs:
  hash:
    runs-on: ubuntu-latest
    steps:
      - run: mkdir -p h/a 'h/{x}' 'h/]'; echo 1 > h/a/1; echo 2 > 'h/{x}/2'; echo 3 > 'h/]/3'; echo m > h/go.mod
      - run: |
          echo "DIFF::brace=${{ hashFiles('*/\{x\}/2') != '' }}"
          echo "DIFF::class=${{ hashFiles('h/[]a]/3') != '' }}"
          echo "DIFF::posix=${{ hashFiles('h/[[:alpha:]]/1') != '' }}"
          echo "DIFF::star=${{ hashFiles('h/go.mod/**') != '' }}"
      - {uses: actions/upload-artifact@v7, with: {name: u, path: "h/[]a]/3\nh/[[:alpha:]]/1\n*/\\{x\\}/2"}}
      - {uses: actions/download-artifact@v8, with: {name: u, path: u}}
      - run: echo "DIFF::up=$(cd u && find . -type f | LC_ALL=C sort | tr '\n' ' ')"
  below:
    runs-on: ubuntu-latest
    steps:
      - run: echo m > go.mod
      - run: echo "DIFF::below=[${{ hashFiles('go.mod/go.sum') }}]"
  verdict:
    needs: [hash, below]
    if: always()
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::jobs=${{ needs.hash.result }} ${{ needs.below.result }}"'}]
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51252401326: `DIFF::jobs=success failure`.

- `below`: `The template is not valid. ... hashFiles('go.mod/go.sum') failed. Fail to hash files under directory ...` (`lstat` gives ENOTDIR, which is not "missing" for @actions/glob).
- `hash`: `DIFF::brace=true`, `DIFF::up=./h/]/3 ./h/{x}/2`.

**Actual (lci):** `DIFF::jobs=failure success`.

- `below` passes with `DIFF::below=[]`: a false green, and a key made from it is constant.
- `hash`: `DIFF::brace=false`, and the upload finds no files, so the download fails.

**Likely cause:**

- `internal/expr/hashfiles.go` (`errors.Is(err, fs.ErrNotExist)` around the search paths): ENOTDIR passes as "no files". The upload-artifact walk got the right rule with #460.
- `literalBraces.Replace` in `internal/expr/hashfiles.go` and `internal/shims/artifact_shims.go` (`matches`, `mayHold`) and `cache.go` escapes a brace that is escaped already: `\{{` becomes `\\{{`, a backslash and an open brace.
- doublestar reads `[]a]` as an empty class; Minimatch reads a leading `]` as a member.

Found with a local comparison of about 3,400 random patterns against @actions/glob 0.6.1 (`findings/pm_fuzz/`); nothing else differed for upload-artifact and hashFiles, except `dist/**/` (separate issue) and two patterns with an escaped letter (`\a`).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pm-min-globrest   # pushes fx/pm-min-globrest, runs lci, compares
# or by hand
git clone -q -b fx/pm-min-globrest https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pm-min-globrest
lci run --json --os-policy strict --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 and 5b2d0a9 behave the same, so this is not a regression.


## 10. (low) setup-bun v1 shim: `bun-version: 1`, `=1.2.5` and `LATEST` pass (GitHub: "Unexpected HTTP response: 400"), and `bun-1.2.5` is refused with `--strict` (GitHub installs it)

- Key pm10. OS: linux. Class: false green (low). Fixture `pm-min-bunv1`.
- Duplicate check (`dd.py`, open and closed): setup-bun+v1: #844, #601 only.

Rest of #844 and ADR 0187. Minimal workflow (fixture `pm-min-bunv1`):

```yaml
on: push
jobs:
  bun:
    runs-on: ubuntu-latest
    steps:
      - {id: a, continue-on-error: true, uses: oven-sh/setup-bun@v1, with: {bun-version: "1"}}
      - {id: b, continue-on-error: true, uses: oven-sh/setup-bun@v1, with: {bun-version: "=1.2.5"}}
      - {id: c, continue-on-error: true, uses: oven-sh/setup-bun@v1, with: {bun-version: LATEST}}
      - {id: d, continue-on-error: true, uses: oven-sh/setup-bun@v1, with: {bun-version: "==1.2.5"}}
      - {id: e, continue-on-error: true, uses: oven-sh/setup-bun@v1, with: {bun-version: bun-1.2.5}}
      - run: 'echo "DIFF::bun=${{ steps.a.outcome }} ${{ steps.b.outcome }} ${{ steps.c.outcome }} ${{ steps.d.outcome }} ${{ steps.e.outcome }}"'
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51254940426: `DIFF::bun=failure failure failure success success`. All forms, measured with fixture `pm-bun1` (https://github.com/sankalphs/lci-difftest/actions/runs/51254059388):

| `bun-version` | GitHub | lci `--strict` with bun 1.2.5 on PATH |
|---|---|---|
| `1`, `v1` | 400 | success |
| `=1.2.5`, `01.2.5`, `1.2.5+abc`, `LATEST` | 400 | success |
| `1.2.5-canary` | 400 | failure (another version) |
| `v1.2`, `bun-v1.2`, `1.2` | 1.2.0 | `v1.2`: success with 1.2.5; `bun-v1.2`: "cannot read the version request"; `1.2`: failure (wants 1.2.0) |
| `bun-1.2.5` | 1.2.5 | "cannot read the version request" |
| `==1.2.5`, `V1.2.5`, `v1.2.5`, `1.2.5` | 1.2.5 | success |

**Actual (lci):** `DIFF::bun=success success success success failure`. Measured with a stub `bun` on PATH that prints 1.2.5; the shim only compares the version of the tool that it finds.

**Likely cause:** `internal/shims/bunrange.go` `bunV1Request`: ADR 0187 says that a form which #844 did not test (`1`, `v1.4`, `==1.4.5`) keeps the old match. These are the measurements: one number and a leading `=` are refused, the names are case-sensitive, and the prefixes `bun-` and `v` (any case) also work before `X.Y`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pm-min-bunv1   # pushes fx/pm-min-bunv1, runs lci, compares
# or by hand
git clone -q -b fx/pm-min-bunv1 https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pm-min-bunv1
# with bun 1.2.5 (or a stub that prints it) on PATH; add --strict
lci run --json --os-policy strict --no-cache --isolate
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 138b83f2 gives the same row for the fixture; 5b2d0a9 passes all five. Not a regression against GitHub.


## Fixtures

| Fixture | What | Result | GitHub run |
|---|---|---|---|
| pm-raw | raw uploads (`archive: false`), 11 files, download v4, v5, v7, v8, overwrite | pm4, pm5, pm6 | https://github.com/sankalphs/lci-difftest/actions/runs/51249266202 |
| pm-cache1 | odd keys and paths, links, modes, `cache.tzst` in a cached folder | pm8; see notes | https://github.com/sankalphs/lci-difftest/actions/runs/51249273840 |
| pm-cache2 | `**` with links, `q/**/`, unreadable file, hashFiles forms | pm1, pm3, pm7, pm8, pm9 (the lci leg hangs, pm1) | https://github.com/sankalphs/lci-difftest/actions/runs/51250482460 |
| pm-comp | cache and artifacts inside a composite action, in a called workflow under a matrix, restore keys, lookup-only, swapped path lines | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/51252692260 |
| pm-py | coverage combine over a matrix, junit reports with `if: failure()`, hidden files, merge with `delete-merged` | see notes | https://github.com/sankalphs/lci-difftest/actions/runs/51252697936 |
| pm-node | build once, test in many jobs; exec bits, symlink and hidden files in dist; stale build cache; always() consumer; odd artifact name | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/51252703668 |
| pm-slot2 | artifact jobs that share the run workspace with sparse, nested and full checkouts | MATCH (`user.name` is the host config) | https://github.com/sankalphs/lci-difftest/actions/runs/51253546750 |
| pm-min-socket | a Unix socket in an uploaded folder | pm2 | https://github.com/sankalphs/lci-difftest/actions/runs/51255868708 |
| pm-token | download with `github-token`, `run-id`, `permissions: {}` | MATCH but an invalid token | https://github.com/sankalphs/lci-difftest/actions/runs/51254933034 |
| pm-bun1 | 17 forms of `bun-version` for setup-bun v1 | pm10 | https://github.com/sankalphs/lci-difftest/actions/runs/51254059388 |
| pm-min-loop | pm1 | confirmed | https://github.com/sankalphs/lci-difftest/actions/runs/51254052855 |
| pm-min-shimstop | pm2 | confirmed | https://github.com/sankalphs/lci-difftest/actions/runs/51253534453 |
| pm-min-savedenied | pm3 | confirmed | https://github.com/sankalphs/lci-difftest/actions/runs/51252407943 |
| pm-min-rawzip | pm4 | confirmed | https://github.com/sankalphs/lci-difftest/actions/runs/51252369079 |
| pm-min-rawold | pm5 | confirmed | https://github.com/sankalphs/lci-difftest/actions/runs/51253540937 |
| pm-min-rawow | pm6 | confirmed | https://github.com/sankalphs/lci-difftest/actions/runs/51252382269 |
| pm-min-dirstars | pm7 | confirmed | https://github.com/sankalphs/lci-difftest/actions/runs/51252388057 |
| pm-min-cachelinks | pm8 | confirmed | https://github.com/sankalphs/lci-difftest/actions/runs/51252395422 |
| pm-min-globrest | pm9 | confirmed | https://github.com/sankalphs/lci-difftest/actions/runs/51252401326 |
| pm-min-bunv1 | pm10 | confirmed | https://github.com/sankalphs/lci-difftest/actions/runs/51254940426 |


## Notes, matches, ruled out

- `pm-py`: GitHub fails the download after `merge` with `delete-merged: true` ("No artifacts found for ID"): its list still names an artifact that was just deleted.
  The `report` job lost a race with the merge job of the fixture. Both are GitHub timing, not lci.
- `pm-cache1`: `cache.tzst` in a cached folder is left out on GitHub (tar runs with `--exclude cache.tzst`); lci keeps it. Mode `1777` comes back as `755` on GitHub (umask)
  and `777` in lci as root. A named pipe in a cached folder is restored on GitHub and left out in lci. Not filed.
- `pm-token`: a wrong `github-token` with this run's `run-id` fails on GitHub; lci reads the local artifacts. Not filed.
- Links in a cached tree: `dist/**` also stores the files behind a link once more on GitHub; the result differs only as in pm8.
- Match: a key with a newline, quotes, `*`, emoji and a backslash; restore keys in another case; `lookup-only` with a restore key; path lines in another order (miss); blank
  lines and spaces in `path`; `cache-hit`, `cache-primary-key`, `cache-matched-key` on hit, prefix hit and miss; no save after a failed job; saves in reverse post order in a composite;
  the same key in two jobs and in two calls; download by `artifact-ids`, `pattern` with braces, `download-path`; modes 644 and links as files after a download; a stale build cache through
  restore keys; `coverage combine` over three isolated legs (ADR 0195); a skipped and an always() consumer.
- Match, local only: 1 to 7 parallel legs of artifact jobs with shared `concurrency` groups and `--isolate` do not deadlock on the run workspace.
- Runner: hosted runners still use an @actions/glob before 0.7 for hashFiles (`[[:alpha:]]` matches nothing); 0.7.0 (minimatch 10) will change that.
- Not verified: setup-uv forms of ADR 0187 (its download hosts are not reachable from this host), `run --failed` with artifacts and leg cache (PJ), `actions_cache: persist` across branches,
  setup-* `cache:` post steps (earlier rounds), Windows and macOS.
- Obsolete remote branches: none; `fx/pm-min-loop` and `fx/pm-min-rawold` have the final content.

## Filing (orchestrator)
- pm1-pm10 filed. pm3 was repeated as root without CAP_DAC_OVERRIDE, pm8 with `--isolate` (its third case does not show in the shared workspace).
