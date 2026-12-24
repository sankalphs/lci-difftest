"""Writes findings/issues-lw.json."""
import json, os
D = os.path.dirname(os.path.abspath(__file__))
A = []


def clone(fx):
    return f'''git clone -q --single-branch -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}
'''


A.append(dict(key='lw1', fx='lw-min-pipcache', label='bug',
  title="(main only) setup-python v6 and v7 with `cache: pip` or `cache: pipenv`: with no cache folder on disk GitHub only warns, lci fails the post step and the job (false red; the check of v5 is used for every tag)",
  body='''Minimal workflow (part of fixture `lw-min-pipcache`):

```yaml
on: push
jobs:
  pipenv:                             # GitHub: success, lci: failure
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v7     # the repository has a Pipfile.lock
      - uses: actions/setup-python@v7
        with: {python-version: '3.13', cache: pipenv}
      - run: python -c "print('no pipenv in this job')"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51596303002: green, with a warning in the post step:

```
##[warning]Cache folder path is retrieved for pipenv but doesn't exist on disk: ~runner/.local/share/virtualenvs. This likely indicates that there are no dependencies to cache. Consider removing the cache step if it is not needed.
```

**Actual (lci):** `Post Run actions/setup-python@v7` fails with `##[error]Cache folder path is retrieved for pipenv but doesn't exist on disk: ...`, and with it the job and the run.

| job | GitHub | lci main |
|---|---|---|
| `cache: pip`, `@v5` | failure | failure |
| `cache: pip`, `@v6.0.0` | success, warning | **failure** |
| `cache: pip`, `@v6` | success, warning | **failure** |
| `cache: pip`, `@v7` | success, warning | **failure** |
| `cache: pipenv`, `@v7` | success, warning | **failure** |

setup-python v5.6.0 has `throw new Error(...)` at this place in `src/cache-save.ts`; v6.0.0 and all later tags have `core.warning(...)` and `return`.

**When it happens:** a job that turns the cache on but installs nothing with pip or pipenv (a lint or docs job, a job whose install step is behind an `if:`), on a machine without the folder. For pipenv that is each machine that has never used pipenv. For pip it needs a home folder without `~/.cache/pip`: a new user, a container, a private `HOME`.

**Likely cause:** `internal/shims/setup.go:pythonCachePost` (from #57, whose fixtures had v5) gives `cachePost` the error for every tag; nothing looks at `actionMajor(c.Uses)`. For v6 and later the post step should warn and pass. The note of `cachePost` for a folder that exists ("GitHub fails the post step when no step writes the cache") is also wrong for these tags. setup-uv uses the same helper; I did not test it here.

**Repro** (`HOME` is a new folder, so there is no `~/.cache/pip`)

```sh
''' + clone('lw-min-pipcache') + '''mkdir ../home && export HOME="$(cd ../home && pwd)"
lci run --no-cache --isolate; echo "exit $?"     # exit 1: also pip (v6.0.0), (v6), (v7) and pipenv fail
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Main only: 5b2d0a9 has no such post step, so it is right for v6 and v7 (and passes v5, which was #57). The branch of the open pull request (batch 13) behaves as main.
'''))

A.append(dict(key='lw2', fx='lw-min-pymirror', label='bug',
  title="setup-python: `mirror` and `mirror-token` are ignored without a note: a bad URL, a mirror that refuses the token or lacks the version pass, and the Python comes from another server (false green; setup-node and setup-go use theirs)",
  body='''Minimal workflow (fixture `lw-min-pymirror`, which also has a job with a local mirror that logs its requests):

```yaml
on: push
jobs:
  invalid:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/setup-python@v7
        with: {python-version: 3.12.5, mirror: not a url}
      - run: python -V
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51596318820

- Job `invalid`: failure, `##[error]Invalid 'mirror' URL: "not a url"`.
- Job `server` (`mirror: http://127.0.0.1:<port>/py`, `mirror-token: Bearer dummy`, a server that answers `[]`): the action asks for `/py/versions-manifest.json` with the `Authorization` header and the step fails: `Failed to fetch the Python versions manifest`.

**Actual (lci):** both setup steps pass. lci downloads Python 3.12.5 with uv from its usual server, the mirror gets no request, and there is no note, no warning and no gap (parity `complete` for the step).

README of setup-python: "The `mirror` input lets you point `setup-python` at a different location for CPython distributions — a personal fork of `actions/python-versions`, an internal mirror, or any server that hosts a `versions-manifest.json` at its root ...".

**When it matters:** a company mirror or a fork of `python-versions` with its own builds. A typing error in the URL, an expired token or a version that the mirror does not have is green in lci and red on GitHub, and the job tests another build than the one that the workflow names. The setup-node shim uses `mirror` and `mirror-token` and the setup-go shim uses `go-download-base-url`, so nobody expects that setup-python does not.

**Likely cause:** `internal/shims/toolchain.go:downloadStore` has cases for `node` and `go` only, and `ignoredInputs["python"]` in `internal/shims/setup.go` has no row for `mirror`, so the input is not even named. A small step is a note or a gap, plus the check of the URL; as in the action, only when the version is not in the tool cache yet.

**Repro** (a new tool cache, so 3.12.5 has to be downloaded; the host Python is not 3.12.5)

```sh
''' + clone('lw-min-pymirror') + '''export LCI_TOOL_CACHE="$PWD/../tools"
lci run --no-cache --isolate; echo "exit $?"     # exit 1: only the check step of `server`
lci logs invalid --step 1 --tail 0               # "using the local python 3.12.5 ... (lci tool cache)"
```

GitHub fails job `invalid` and passes job `server` (its setup step has `continue-on-error`, and the last step checks that the mirror got a request); lci does the reverse.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). Not main only: 5b2d0a9 and the branch of the open pull request (batch 13) behave the same. The inputs are in setup-python since v7.1.0.
'''))
for a in A:
    assert len(a['title']) <= 256, (a['key'], len(a['title']))
json.dump(A, open(os.path.join(D, 'issues-lw.json'), 'w'), indent=1, ensure_ascii=False)
