import json
R='https://github.com/sankalphs/lci-difftest/actions/runs/'
def B(fx,wf,exp,act,cause,ver,extra=''):
    return f"""Found with pairwise tests of the inputs of shimmed actions. Minimal workflow (from fixture `{fx}`):

```yaml
{wf.strip()}
```

**Expected (GitHub):** {exp}

**Actual (lci):** {act}

**Likely cause:** {cause}

{extra + chr(10) + chr(10) if extra else ''}**Repro** (Linux only):

```sh
git clone -q --single-branch --no-tags -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}
lci run --json --os-policy strict --isolate --no-cache
```

GitHub side: `python3 harness/linux_host.py gh {fx}`; compare the `DIFF::` lines.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). {ver}
"""
S='5b2d0a9 behaves the same.'
I=[]
def add(fx,title,*a,**k): I.append({'key':f'mo{len(I)+1}','fx':fx,'title':title,'body':B(fx,*a,**k),'label':'bug'})

add('mo-min-typo',"A misspelled or unknown input of a shimmed action (`fetch_depth: 0` on checkout, `python-verison`, `restore-key` on cache) gives no warning at all in lci; GitHub adds the annotation \"Unexpected input(s) ...\"",
"""steps:
  - uses: actions/checkout@v5
    with: {fetch_depth: 0}                 # meant: fetch-depth
  - uses: actions/setup-node@v6
    with: {node_version: '22'}             # meant: node-version
  - uses: actions/setup-python@v6
    with: {python-verison: '3.13'}
  - uses: actions/cache@v4
    with: {path: data, key: k, restore-key: k-}
  - uses: actions/upload-artifact@v4
    with: {name: typo, path: data, retention: 1}""",
f"{R}51503914312 (job `t`): each of the seven actions (checkout, setup-node, setup-python, setup-go, cache, upload-artifact, setup-uv) gives a warning annotation, for example `Unexpected input(s) 'fetch_depth', valid inputs are ['repository', 'ref', 'token', ...]`. The step then runs with the default.",
"the seven steps pass and nothing is said: no warning in the log, nothing in `annotations`, no gap. So lci hides a typo that changes what the job tests (a shallow clone, the default Node or Python, no restore key). The same typo on a local action (job `local`, `./act` with `nope: x`) does give the warning.",
"`internal/shims`: the shims read only the inputs that they know. The text exists for inputs that came in a later tag (`inputSince`, `unexpectedInputs`), and `internal/runner` has the check for local actions, but no shim has the full list of declared inputs of its action.",S,
extra="The larger sets show the same: 331 warnings of this kind on GitHub and 26 in lci for the artifact actions (`mo-ar1`).")

add('mo-min-cache3',"`actions/cache@v3`: a step with an error passes on GitHub (`fail-on-cache-miss: true` with a miss, no `key`, no `path`); lci fails it (false red)",
"""steps:
  - uses: actions/cache/restore@v3
    with: {path: data, key: no-such-key, fail-on-cache-miss: true}
  - uses: actions/cache@v3
    with: {path: data, key: '${{ inputs.key }}'}      # empty on push""",
f"{R}51500086678 (job `v3`): both steps have an `##[error]` annotation (`Failed to restore cache entry. Exiting as fail-on-cache-miss is set. ...`, `Input required and not supplied: key`), but their outcome is `success` and the job goes on. `@v4` (job `v4`) fails the same steps.",
"the steps fail with `@v3` as with `@v4`, so the job is red.",
"`internal/shims/cache.go` has no version rule for it. In v3.4.x and v3.5.0 (`@v3` now) `restoreImpl` calls `core.setFailed`, and then `run()` in `src/restoreImpl.ts` ends with `process.exit(0)`, which drops the exit code. v4.0.2 added `process.exit(1)` for errors. (v3.3.2 to v4.0.1 have the same code, but GitHub refuses those tags now.)",S,
extra="Because the job really is green on GitHub, a useful behavior is `success` plus the error annotation and perhaps a note: users with `@v3` think that `fail-on-cache-miss` guards the job, and it does not. In the large set (`mo-ca1`, "+R+"51496729577) the same holds for a key with a comma, a key over 512 characters and more than 10 keys.")

add('mo-min-dlrepo',"download-artifact with `github-token` and an empty `run-id` or `repository` (`run-id: ${{ inputs.run_id }}` on push) downloads from this run in lci; GitHub fails the step (false green)",
"""on: push
steps:
  - uses: actions/upload-artifact@v4
    with: {name: dl, path: data}
  - uses: actions/download-artifact@v8          # @v4 is the same
    with: {name: dl, github-token: '${{ github.token }}', run-id: '${{ inputs.run_id }}'}
  - uses: actions/download-artifact@v8
    with: {name: dl, github-token: '${{ github.token }}', repository: '${{ inputs.repository }}'}""",
f"{R}51500098981 (jobs `d4`, `d8`): the first fails with `Unable to download artifact(s): Not Found`, the second with `Unable to download artifact(s): Invalid repository: ''. Must be in format owner/repo`. An explicit empty value replaces the default (`github.run_id`, `github.repository`).",
"both steps pass and the files of the current run are there. A workflow that takes the run id from `workflow_dispatch` or `workflow_run` and also runs on push is green in lci and red on GitHub.",
"`internal/shims/artifact_shims.go`: the owner/repo check runs only for `repo != \"\"`, and `thisRun` takes an empty `run-id` as this run. The code must tell \"not given\" from \"given and empty\" (`c.Inputs[...]`).",S,
extra="Without `github-token` the empty values are ignored on both sides (control `notoken`). Related: #262 (explicit empty values of other artifact inputs).")

add('mo-min-spell',"Version words in another letter case pass in lci, GitHub fails: `node-version: LTS/*` or `Latest`, `go-version: Stable`, setup-uv `version: Latest` (false green)",
"""steps:
  - uses: actions/setup-node@v6
    with: {node-version: 'LTS/*'}
  - uses: actions/setup-go@v6
    with: {go-version: Stable}
  - uses: astral-sh/setup-uv@v7
    with: {version: Latest}
  - uses: oven-sh/setup-bun@v1
    with: {bun-version: Latest}""",
f"{R}51500135415 (jobs `node`, `go`, `bunuv`): `Unable to find Node version 'LTS/*' for platform linux and architecture x64.` (also `LTS/Jod` and `Latest`), `Unable to find Go version 'Stable' for platform linux and architecture x64.`, `No version found for Latest` (setup-uv v5 and v7), `Unexpected HTTP response: 400` (setup-bun v1). The lower-case words pass.",
"all these steps pass, with no warning and no gap. setup-bun `@v2` with `Latest` fails on both sides on main (5b2d0a9 passes it).",
"`internal/shims/version.go` lower-cases the request (`low := strings.ToLower(spec)`) before it compares it with the aliases, and `toolchain.go` does the same for the Go aliases. The actions compare the text as it is.",S,
extra="The jobs `node`, `python`, `go` and `java` of the fixture also have `architecture: ${{ runner.arch }}` (= `X64`), which fails on GitHub and passes in lci. That part is the older observation for #363 (`NormArch` lower-cases).")

add('mo-min-uv',"setup-uv v7 and later: a space-separated `version: '>=0.9 <0.12'`, `resolution-strategy: Highest` and an empty `no-project` pass in lci; GitHub fails the step (false green)",
"""steps:
  - uses: astral-sh/setup-uv@v7            # v10.4.2 is the same, v6 passes
    with: {version: '>=0.9 <0.12'}
  - uses: astral-sh/setup-uv@v7
    with: {resolution-strategy: Highest}
  - uses: astral-sh/setup-uv@v10.4.2
    with: {no-project: '${{ inputs.no_project }}'}     # empty on push""",
f"{R}51500147282 (jobs `v7`, `v10`): `No version found for >=0.9 <0.12`; `Invalid resolution-strategy: Highest. Must be 'highest' or 'lowest'.`; `Input does not meet YAML 1.2 \"Core Schema\" specification: no-project`. The comma form `>=0.9,<0.12` passes, and so do all of them with `@v6`; `no-project` with `@v7` passes too.",
"all three pass with no warning (jobs `v7`, `v10`).",
"`internal/shims/setup.go`: `uvRequestError` checks only explicit versions (#843), and the range check seems to read a space as "and" (PEP 440 needs a comma); `resolution-strategy` (checked from v7.1.0) and `no-project` are not read.",S)

add('mo-min-cred',"--isolate: checkout with an empty `persist-credentials` (`${{ inputs.keep }}` on push) writes the token into the git config; actions/checkout keeps no credentials (false green)",
"""on: push
steps:
  - uses: actions/checkout@v5
    with: {persist-credentials: '${{ inputs.keep }}'}     # empty on push
  - run: git config --show-origin --get-regexp 'extraheader|includeif'""",
f"{R}51500092638 (jobs `v4`, `v5`, `v7`): marker `cred.empty=no`. The action reads the input as `(core.getInput(...) || 'false').toUpperCase() === 'TRUE'`, so an explicit empty value is `false`, not the default `true`. A later `git push` or `git fetch` of a private repository has no credentials.",
"`cred.empty=yes`: the extraheader (v7: the `includeIf` entry) is there, as with `true`. The controls `true` and `false` match.",
"`internal/shims/fresh.go`: `checkoutTrue(c.Input(\"persist-credentials\"))` takes the default for an empty value. Closed #450 fixed only values that are not empty.",S,
extra="lci needs a token for this: add `--secret-file` with a dummy `GITHUB_TOKEN=...` line to the command below.")

add('mo-min-sparse',"--isolate: checkout v3 and v4.0.0-v4.1.1 keep an earlier `sparse-checkout` in a second checkout without it; lci always checks out all files (false green)",
"""steps:
  - uses: actions/checkout@v3          # v4.1.0 is the same
    with: {sparse-checkout: sub}
  - uses: actions/checkout@v3
  - run: ls -d */""",
f"{R}51500129960: jobs `v3` and `v410` still have only `sub/` after the second checkout (`second=sub/`); jobs `v412`, `v4`, `v7` have `more/ other/ sub/`.",
"`second=more/ other/ sub/` for every tag. A job that needs the other folders is green in lci and fails on GitHub with `@v3`.",
"`internal/shims/fresh.go`, the clone preparation runs `git sparse-checkout disable` when the step has no `sparse-checkout` (#454). `disableSparseCheckout` came in v4.1.2; no v3 tag has it. The rule needs the version (ADR 0159, as #596).",S)

add('mo-min-pipfail',"setup-python v6 with a `pip-install` that fails: lci drops the outputs, `pythonLocation` and PATH; on GitHub they are already set, so later steps with `continue-on-error` or `if: always()` use another Python",
"""steps:
  - id: py
    uses: actions/setup-python@v6
    continue-on-error: true
    with: {python-version: '3.13', pip-install: '-r missing.txt'}
  - run: |
      echo "${{ steps.py.outputs.python-version }} ${pythonLocation:+set}\"""",
f"{R}51500123296 (job `v6`): the step fails (`Failed to install pip packages from \"-r missing.txt\". ...`), but `out=3.13` and `loc=set`: the action exports the Python before it installs the packages.",
"the step fails too, but `out=` and `loc=` are empty: the next steps run the `python` of the machine.",
"`internal/shims/setup.go` (~1632 and ~1658) returns an error for a failed `pip-version` or `pip-install`, which drops the result. #583 fixed the same for the cache check (`res.Fail` with the outputs kept).",
"5b2d0a9 behaves the same.",
extra="A `pip-version` that pip cannot install does the same (large set `mo-py1`, "+R+"51498253246). `@v7` has no `pip-install` input and matches.")

add('mo-min-gocache3',"setup-go v3 with `cache: true` and no `go.sum`: GitHub fails the step, lci only warns \"Restore cache failed\" (false green)",
"""steps:
  - uses: actions/setup-go@v3
    with: {go-version: '1.25', cache: true}     # no checkout or no go.sum""",
f"{R}51500104854 (job `v3`): `Dependencies file is not found in ... Supported file pattern: go.sum`, outcome `failure`. `@v4` and `@v6` give the warning `Restore cache failed: ...` and pass.",
"the step passes with that warning for every tag.",
"`internal/shims/setup.go` (~1113) turns the error into a warning at every tag. The try/catch around the cache restore came in setup-go v4.0.0.",S)

add('mo-min-merge',"`actions/upload-artifact/merge` before v4.4.0 (`@v4.3.6`) drops hidden files in lci; the action keeps them (false red)",
"""jobs:
  up:
    steps:                       # the part has a.txt, .hidden and .dot/f.txt
      - uses: actions/upload-artifact@v4
        with: {name: x-part, path: data, include-hidden-files: true}
  merge:
    needs: up
    steps:
      - uses: actions/upload-artifact/merge@v4.3.6
        with: {name: all, pattern: x-*}
      - uses: actions/download-artifact@v4
        with: {name: all, path: out}
      - run: find out -type f""",
f"{R}51500110226 (job `mv436`): `./.dot/f.txt ./.hidden ./a.txt`. `include-hidden-files` came in v4.4.0; jobs `mv440` and `mv4` have only `./a.txt`.",
"only `./a.txt` for every tag. An `include-hidden-files: y` that v4.3.6 does not know (GitHub: only a warning) also fails the step in lci (large set `mo-ar1`).",
"`internal/shims/artifact_merge.go` reads `include-hidden-files` with no version check. #458 fixed this for upload-artifact only.",
"(main only): 5b2d0a9 has no shim for merge and skips the step.",
extra="Smaller: `merge@v4.0.0` does not exist (`Can't find 'action.yml' ... for action 'actions/upload-artifact/merge@v4.0.0'`, the job fails on GitHub, job `mv400`); lci runs it.")

add('mo-min-nodeabs',"setup-node v7.1.0 and later: `node-version-file: ${{ github.workspace }}/.nvmrc` works on GitHub, lci fails with \"does not exist\" (false red)",
"""steps:
  - uses: actions/checkout@v5
  - uses: actions/setup-node@v7
    with: {node-version-file: '${{ github.workspace }}/.nvmrc'}""",
f"{R}51500116136: jobs `nv710` and `nv7` pass; `nv6` and `nv700` fail (`The specified node version file at: <workspace>/<workspace>/.nvmrc does not exist`).",
"the step fails for all four tags.",
"`internal/shims/setup.go` always joins the path to the workspace, as closed #440 asked for. `src/main.ts` of v7.1.0 changed `path.join` to `path.resolve`, which takes an absolute path as it is.",
"(main only): 5b2d0a9 took every absolute path and is right for v7.1.0 and later (wrong for older tags, #440).")

add('mo-min-up',"(low) Artifact and cache shims check in another order than the action: `overwrite: true` with a failing upload keeps the old artifact, a bad name with no files fails, a blank cache key fails",
"""steps:
  - uses: actions/upload-artifact@v7          # @v4 is the same
    with: {name: ow, path: data}
  - uses: actions/upload-artifact@v7
    continue-on-error: true
    with: {name: ow, path: data, overwrite: true, retention-days: -1}
  - uses: actions/download-artifact@v5        # GitHub: Artifact not found for name: ow
    with: {name: ow}
  - uses: actions/upload-artifact@v7          # GitHub: passes with the "No files were found" warning
    with: {name: a/b, path: nofile}
  - uses: actions/cache/restore@v4            # fixture mo-min-cache3; GitHub: passes with a 400 warning
    with: {path: data, key: '  '}""",
f"{R}51500140743 (jobs `u4`, `u7`): the action deletes the old artifact first (`Artifact 'ow7' (ID: ...) deleted`), then CreateArtifact fails, so the download fails. The name is checked only when there are files. {R}51500086678 (job `v4`, `blank=success`): a key of blanks passes the required check, and the cache service answers 400, which is a warning.",
"the download passes with the old files (false green); the upload with `a/b` and no files fails; the restore fails with `input key is required` (false red).",
"`internal/shims/artifact_shims.go` (the limits and the name are checked before the search and before the old artifact is removed); `internal/shims/cache.go` (~814) trims the key before the required check.",
"5b2d0a9 behaves the same for the name and the key; there `retention-days: -1` passes.")
add('mo-min-pyfile',"setup-python v4 and v5.0-v5.4: `python-version-file: .tool-versions` (and `pyproject.toml` before v4.7.0) works in lci; these tags read the file as plain text and GitHub fails the step (false green)",
"""steps:
  - uses: actions/checkout@v5
  - uses: actions/setup-python@v4            # also v4.7.0, v5.4.0
    with: {python-version-file: .tool-versions}      # "python 3.13"
  - uses: actions/setup-python@v4.6.1
    with: {python-version-file: pyproject.toml}      # requires-python = ">=3.13\"""",
f"{R}51504572126: `The version 'python 3.13' with architecture 'x64' was not found` in jobs `pv461`, `pv470`, `pv4`, `pv540` (marker `tool`); `The version '[project] ...' was not found` in job `pv461` (marker `proj`). `.tool-versions` works from v5.5.0 on, `pyproject.toml` from v4.7.0 on.",
"both files are parsed at every tag; the steps pass with no warning and no gap.",
"`internal/shims/versionfile.go` has these two cases without a version check. ADR 0086 has the rule for a plain file and a `Pipfile` of v5 and earlier only.",S,
extra="In the same run a `.python-version` with two lines (`3.13`, `3.12`) fails on GitHub before v6; lci gives a version-mismatch warning and a gap there, which is its design.")
add('mo-min-pyfile',"(low) setup-bun v2.0.1-v2.1.0 with a range (`bun-version: 1.3.x`): GitHub fails with HTTP 400, lci passes; it has this rule for v1 only",
"""steps:
  - uses: oven-sh/setup-bun@v2.0.2          # also v2.0.1, v2.1.0
    with: {bun-version: 1.3.x}""",
f"{R}51504572126 (job `bun`): `Unexpected HTTP response: 400` for v2.0.1, v2.0.2 and v2.1.0; `@v2` resolves the range and passes.",
"all steps pass. With a local bun outside the range (1.4.5 here) there is the usual version-mismatch warning; the error that GitHub gives for every range is missing.",
"`internal/shims/setup.go`: `bunV1Request` (#844) runs only for `major == 1`. These v2 tags also put the text into the URL https://bun.sh/download/<version>/.",S)
json.dump(I,open('findings/issues-mo.json','w'),indent=1,ensure_ascii=False)
print(len(I)); 
for i in I: print(i['key'],len(i['title']),i['title'])
