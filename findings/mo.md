# mo: pairs of inputs of the shimmed actions (Linux)

lci main e0abca6, old build 5b2d0a9. Generator: `findings/mo_gen.py <set>` (covering array: each pair of values of two inputs or of an input and the version at least once; at most one invalid value in a row). Minimal fixtures: `findings/mo_min.py`. Local runs: `findings/mo_local.py`; compare: `mo_cmp.py`, `mo_csu.py`, `mo_mcmp.py`. Rows: `findings/mo_rows/`.

## Coverage

| Set | Actions (versions) | Pairs | Calls | Jobs | GitHub run | lci modes |
| --- | --- | --- | --- | --- | --- | --- |
| mo-co2 | checkout (v3-v7) | 4371 | 125 | 13 | 51496491552 | isolate |
| mo-ca1 | cache, cache/restore, cache/save (v3, v4, v4.2.0, v5, v6) | 2579 | 451 | 30 | 51496729577 | isolate, default |
| mo-ar1 | upload-artifact, merge, download-artifact | 4663 | 714 | 41 | 51496947075, 51496947071 | isolate (default run not usable, see below) |
| mo-nd1 | setup-node v3-v7 | 3302 | 192 | 20 | 51498247048 | isolate, default, default twice |
| mo-py1 | setup-python v4.0.0, v4-v7 | 3136 | 232 | 26 | 51498253246 | isolate, default, default twice |
| mo-go1 | setup-go v3-v7 | 1780 | 178 | 20 | 51498259862 | isolate, default, default twice |
| mo-jv1 | setup-java | 4825 | 155 | 18 | 51498265824 | isolate |
| mo-uv1 | setup-uv v5.4.2, v6, v7, v10.4.2 | 5560 | 134 | 17 | 51498272050 | isolate |
| mo-dn1 | setup-dotnet v4-v6 | 1110 | 95 | 12 | 51498278364 | isolate |
| mo-bn1 | setup-bun v1, v2.0.1, v2 | 695 | 80 | 10 | 51498283361 | isolate |
| mo-kb1 | psf/black stable, 26.10.0, 25.12.0, 25.1.0, 24.3.0, 23.12.1 | 1901 | 129 | 17 | 51502641182 | isolate |
| total | | 33922 | 2485 | 224 | | |

The 13 `mo-min-*` fixtures behind the findings ran on GitHub, on main and on 5b2d0a9 with `--isolate --no-cache`; all but mo-min-typo and mo-min-pyfile also ran in default mode, twice, with the leg cache.

## Findings (findings/issues-mo.json)

- **mo1** `mo-min-typo`: A misspelled or unknown input of a shimmed action (`fetch_depth: 0` on checkout, `python-verison`, `restore-key` on cache) gives no warning at all in lci; GitHub adds the annotation "Unexpected input(s) ..."
- **mo2** `mo-min-cache3`: `actions/cache@v3`: a step with an error passes on GitHub (`fail-on-cache-miss: true` with a miss, no `key`, no `path`); lci fails it (false red)
- **mo3** `mo-min-dlrepo`: download-artifact with `github-token` and an empty `run-id` or `repository` (`run-id: ${{ inputs.run_id }}` on push) downloads from this run in lci; GitHub fails the step (false green)
- **mo4** `mo-min-spell`: Version words in another letter case pass in lci, GitHub fails: `node-version: LTS/*` or `Latest`, `go-version: Stable`, setup-uv `version: Latest` (false green)
- **mo5** `mo-min-uv`: setup-uv v7 and later: a space-separated `version: '>=0.9 <0.12'`, `resolution-strategy: Highest` and an empty `no-project` pass in lci; GitHub fails the step (false green)
- **mo6** `mo-min-cred`: --isolate: checkout with an empty `persist-credentials` (`${{ inputs.keep }}` on push) writes the token into the git config; actions/checkout keeps no credentials (false green)
- **mo7** `mo-min-sparse`: --isolate: checkout v3 and v4.0.0-v4.1.1 keep an earlier `sparse-checkout` in a second checkout without it; lci always checks out all files (false green)
- **mo8** `mo-min-pipfail`: setup-python v6 with a `pip-install` that fails: lci drops the outputs, `pythonLocation` and PATH; on GitHub they are already set, so later steps with `continue-on-error` or `if: always()` use another Python
- **mo9** `mo-min-gocache3`: setup-go v3 with `cache: true` and no `go.sum`: GitHub fails the step, lci only warns "Restore cache failed" (false green)
- **mo10** `mo-min-merge`: `actions/upload-artifact/merge` before v4.4.0 (`@v4.3.6`) drops hidden files in lci; the action keeps them (false red)
- **mo11** `mo-min-nodeabs`: setup-node v7.1.0 and later: `node-version-file: ${{ github.workspace }}/.nvmrc` works on GitHub, lci fails with "does not exist" (false red)
- **mo12** `mo-min-up`: (low) Artifact and cache shims check in another order than the action: `overwrite: true` with a failing upload keeps the old artifact, a bad name with no files fails, a blank cache key fails
- **mo13** `mo-min-pyfile`: setup-python v4 and v5.0-v5.4: `python-version-file: .tool-versions` (and `pyproject.toml` before v4.7.0) works in lci; these tags read the file as plain text and GitHub fails the step (false green)
- **mo14** `mo-min-pyfile`: (low) setup-bun v2.0.1-v2.1.0 with a range (`bun-version: 1.3.x`): GitHub fails with HTTP 400, lci passes; it has this rule for v1 only

Comment candidates: `mo_c99.md` (missing warnings of setup-node, setup-python, setup-dotnet), `mo_c41.md` (UV_PYTHON_INSTALL_DIR), `mo_c363.md` (architecture X64, still there; the same as sf_c363 and rv_c363).

## Small differences, not filed

- psf/black `black_args: ' '` (only blanks): the action runs black without arguments and fails ("One of 'SRC' or 'code' is required"), lci takes options and src (cases k2_4, k3_4, k5_0, k6_4, k8_3). The usage text says "python -m black" in lci. Not in a minimal fixture.
- psf/black, cache, setup-*: outputs that the action sets to an empty text are missing in `toJSON(steps.x.outputs)` (known for cache-matched-key).
- download-artifact with a repeated id in `artifact-ids`: GitHub warns "Could not find the following artifact IDs: ", lci does not.
- checkout, seen in the large set only, not reduced: `filter:` is applied at @v3, which does not know it (confirmed in mo-min-oldtags, run 51504366812: `partialclonefilter` none on GitHub, `blob:none` in lci; only the git config differs); a `ref:` that does not exist leaves an initialized repository on GitHub and nothing in lci; `REFS/heads/...` with `fetch-depth: 0`; the branch config of an earlier checkout stays.
- setup-uv `checksum` is not checked and `working-directory` / `activate-environment` are notes (ADR 0069: the tool is not downloaded).

## What matched

- Default mode against `--isolate` for setup-node, setup-python, setup-go: all 1344 + 1624 + 1246 markers equal, with only temporary paths and hashes replaced. The second run gave the same values; these legs were not taken from the leg cache (version-mismatch gaps), so this does not test the cache.
- Leg cache: the green minimal jobs without a gap (setup-node, setup-go, setup-python, setup-uv, checkout) were reused in the second run; the others ran again with the same markers.
- cache: default mode and `--isolate` differ only in files that earlier jobs left in HOME.
- psf/black: options, src, jupyter, version, summary, output-file and the exit codes, except the blank `black_args`.
- setup-dotnet: only #901, #902 and by-design notes, plus the warning in mo_c99.
- setup-java: java-package, distribution, cache and Maven files outside RUNNER_TEMP are documented notes; the list of versions is known.

## Not verified

- setup-dotnet with versions that must be installed, and Python versions that are not on the host: the proxy of this machine refuses ci.dot.net, aka.ms, www.python.org and releases.astral.sh (403).
- mo-ar1 cases without `name:` (all jobs share the name `artifact`) and list-all downloads (jobs run at the same time) are not comparable. "Artifact not found" directly after an upload on GitHub is its delay.
- mo-ar1 in default mode: the clean-up step of the fixture deletes `.git` of the clone and with it the logs of lci.
- Second run with the leg cache for the large sets of cache, artifacts, java, uv, dotnet, bun and black; default mode for checkout (it does not check out there by design), java, uv, dotnet, bun, black.
- The rust actions have no array: `rustup toolchain install` would change the rustup home of this machine (#894 to #899 cover them).
- The cause in the code is read, not tested with a fix.

## Notes

- mo-co1 is a broken draft (branch `fx/mo-co1` stays; use mo-co2). mo-min-oldtags names a tag that does not exist (setup-bun v2.0.0); mo-min-pyfile replaces it.
- GitHub's python is 3.14 and node, go, java, uv and bun have other patch versions there; the comparison drops these.

## Filing (orchestrator)
- #1314-#1327 (mo1 #1314, mo2 #1315, mo3 #1316, mo4 #1317, mo5 #1318, mo6 #1319, mo7 #1320, mo8 #1321, mo9 #1322, mo10 #1323, mo11 #1324, mo12 #1325, mo13 #1326, mo14 #1327). Comments #41, #99, #363. All minimal fixtures repeated on e0abca6 and 5b2d0a9 with --isolate.
