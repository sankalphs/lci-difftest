#!/usr/bin/env python3
"""Writes findings/issues-nd.json, findings/nd_c966.md, findings/nd_c909.md and findings/nd.md."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
def fx(n, f='.github/workflows/ci.yml'): return open(os.path.join(H, '..', 'fixtures', n, f)).read().rstrip()
def repro(n, args='', pre=''):
    return f'''**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all {n}   # pushes fx/{n}, runs lci, compares
# or by hand
git clone -q -b fx/{n} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{n}
{pre}lci run --json --os-policy strict --no-cache{args}
```'''
SAME = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".'
I = []
def issue(key, f, title, body, dup): I.append(dict(key=key, fx=f, title=title, body=body.strip() + '\n', label='bug', dup=dup))

issue('nd1', 'nd-min-cachehome', '(main only) `--parallel`: legs that restore the same actions/cache path below HOME at the same time fail with "file exists"; GitHub is green', f'''
Minimal workflow (fixture `nd-min-cachehome`, run with `--isolate --parallel 4`):

```yaml
{fx('nd-min-cachehome')}
```

**Expected (GitHub):** {RUN}51381632913 (`success`): all four legs print `files=1500 1500`.

**Actual (lci):** 2 to 4 of the 4 legs fail in the restore step, other legs in each run:

```
restore cache nd-min-<run id>: open ~/.nd-min/lib/372.txt: file exists
```

Red in 4 of 4 runs. The path is below HOME, which all legs share, also with `--isolate`. Tool folders and package caches (`~/.cache/...`, `~/.npm`, `~/.nd-tools`) in a matrix have this shape. In a Terraform project (`nd-tf`, a composite action that caches the tool folder, `--isolate --parallel 3 --actions-cache persist`) the same race also gave `Text file busy` (exit 126) when one leg ran the binary that another leg was replacing, and `save cache ...: EOF` in the post step.

**Likely cause:** `internal/shims/cache_archive.go:605` (`writeRestored`): it removes what is at the path and then opens it with `O_CREATE|O_EXCL` (line 624). When another leg makes the file between the two calls, the open fails and the restore fails. This came with 108c6bdd (the fix of #492). A temporary file in the same directory that is renamed over the target keeps #492 fixed, has no such window, and does not touch a binary that is running.

The documented limit on parallel legs is about writes to one work tree; HOME is shared by `--isolate` too. The default `--parallel` is 1, so only parallel runs are hit.

{repro('nd-min-cachehome', ' --isolate --parallel 4')}

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), 4 of 4 runs red. 5b2d0a9: 3 of 3 runs green, so this is (main only).
''', 'none found (dd.py "parallel+restore", "busy"; grep "file exists", "Text file busy", "writeRestored" in issues-*.json). #492 is the fix that brought it in.')

issue('nd2', 'nd-min-sqlite', "setup-python: the `sqlite3` module of lci's cached CPython has other SQLite build options (32766 variables, no `DELETE ... LIMIT`, no `soundex`): SQL that passes on GitHub fails", f'''
Minimal workflow (fixture `nd-min-sqlite`; the version in the name of the last step is wrong, GitHub passes it too):

```yaml
{fx('nd-min-sqlite')}
```

**Expected (GitHub):** {RUN}51382760003 (`success`): `maxvar=1`, `rows=20000`, `left=5`, `soundex=R163` with 3.10, 3.12 and 3.14.

**Actual (lci):** with a python from lci's tool cache (3.10 and 3.14 on this host) three steps fail with exit code 1:

```
sqlite3.OperationalError: too many SQL variables
sqlite3.OperationalError: near "order": syntax error
sqlite3.OperationalError: no such function: soundex
```

Bulk inserts (an ORM or pandas `to_sql(method="multi")`) and migrations that are green on GitHub are red here.

`3.12` was the python of the host here (Ubuntu's own package, linked to the system SQLite), so these three steps pass. Only its last step fails, as SQLite 3.45 has no `json_pretty`: that is a version difference of the host, not this issue.

**Likely cause:** `internal/toolcache/python.go:181` (`uv python install`) installs python-build-standalone, which has its own SQLite. GitHub's build uses the `libsqlite3` of the image, with the options of Debian and Ubuntu (`MAX_VARIABLE_NUMBER=250000`, `ENABLE_UPDATE_DELETE_LIMIT`, `SOUNDEX`, and also `ENABLE_COLUMN_METADATA`, `ENABLE_SESSION`, `ENABLE_PREUPDATE_HOOK`, `ENABLE_UNLOCK_NOTIFY`, `SECURE_DELETE`). It is the same class as #756 (no `test` package in that build). If the build cannot be changed, a note in the setup-python log would show the reason.

Another difference of the same build, seen in `nd-pysql` ({RUN}51382751106): no `_gdbm`, so `dbm.open` writes another format (`dbm.whichdb`: `dbm.gnu` on GitHub, `dbm.ndbm` here).

{repro('nd-min-sqlite')}

{SAME}
''', 'none found (dd.py "sqlite"; grep in issues-*.json). #756 is the same class, closed for the `test` package only.')

issue('nd3', 'nd-min-pipgroup', "setup-python: the job gets the pip bundled with that Python (23.0.1 for 3.10, 24.0 for 3.12), GitHub has the current pip: `pip install --group` fails in lci", f'''
Minimal workflow (fixture `nd-min-pipgroup`; `pyproject.toml` has `[dependency-groups]` with `test = ["pytest==8.3.3"]`):

```yaml
{fx('nd-min-pipgroup')}
```

**Expected (GitHub):** {RUN}51383262897 (`success`): pip is 26.3.1 with 3.10, 3.12 and 3.14.

**Actual (lci):** pip is 23.0.1 with 3.10, 24.0 with 3.12 and 26.1.2 with 3.14. The first two legs are red:

```
no such option: --group
##[error]Process completed with exit code 2.
```

`--group` needs pip 25.1.

**Likely cause:** `internal/shims/pyvenv.py:29`: the template venv is made with `venv.EnvBuilder(with_pip=True)`, so its pip is the wheel that `ensurepip` of that Python brings. ADR 0080 compares the result with a full venv, not with the python of the hosted runner. The template is made once per interpreter, so an upgrade of pip there (with the bundled one as fallback when there is no network) would cost one download per interpreter.

Workaround: `python -m pip install -U pip` as a step.

{repro('nd-min-pipgroup')}

{SAME}
''', 'none found (dd.py "pip+version", "ensurepip", "dependency groups"; grep in issues-*.json). findings/wy.md notes another pip version only as a side effect of `pip-version`.')

issue('nd4', 'nd-min-poetrysys', "setup-python venv: `poetry install` with `virtualenvs.create false` and `uv pip install --system` write into lci's shared tool-cache python, and the job cannot import the packages", f'''
Minimal workflow (fixture `nd-min-poetrysys`):

```yaml
{fx('nd-min-poetrysys')}
```

**Expected (GitHub):** {RUN}51384524813. `test` is green: `import=ok`, pytest passes. `uv-plain` is red with exit code 2: `error: No virtual environment found; run `uv venv` to create an environment, or pass `--system` to install into a non-virtual environment`.

**Actual (lci):** both are the other way round.

1. `test` fails (false red). `poetry install` exits 0, then `ModuleNotFoundError: No module named 'iniconfig'`. Poetry installed into the base python of the job venv.
2. The packages stay in the python of the tool cache (`~/.cache/lci/toolcache/python/cpython-3.14.6-.../site-packages`), for all later jobs, runs and repositories. ADR 0076 says "`pip install` no longer changes the host or the tool cache"; for these tools it still does. The first run of this fixture printed `Downgrading iniconfig (2.3.1 -> 2.0.0)`: it found a package that another repository had installed. `uv pip sync --system` removes such packages again.
3. `uv-plain` passes (false green): uv takes the python on PATH as a virtual environment.

`uv pip install --system` and `UV_SYSTEM_PYTHON=1`, the usual ways to use uv without a venv in CI, act like poetry in 1 and 2 (`nd-min-uvsystem`, {RUN}51383925033: on GitHub the python that `--system` finds is the python of the job, in lci it is not). When setup-python picks a python of the host, they aim at that one. Ubuntu's refuses (`The interpreter at /usr is externally managed`); a host python without that marker would probably be changed (not tried).

**Likely cause:** `internal/shims/setup.go:1755` (`pythonVenv`): the job gets a venv, and these tools leave a venv for its base prefix by design. A copy of the tool-cache python per job (or a clone with hard links that are not written through) would act as on GitHub. A smaller step is to make the tool-cache python externally managed (an `EXTERNALLY-MANAGED` file), so that the shared python is not changed and the step fails with a reason.

Workaround: `LCI_PYTHON_VENV=0` in the step env makes the import work, but the packages still stay in the tool cache: a later job that does not install them then passes.

{repro('nd-min-poetrysys', '', "# the installed packages stay in lci's python cache; use another HOME to keep yours clean" + chr(10))}

{SAME}
''', 'none found (dd.py "poetry", "uv pip", "virtualenvs", "--system"; grep in issues-*.json). #181 is about setup-uv with `python-version`; #566 is about nested venvs on Windows.')

issue('nd5', 'nd-min-userbin', "(low) `~/.local/bin`, `~/.cargo/bin` and `~/.dotnet/tools` are on PATH on GitHub; lci uses only the PATH of the host, so a tool installed there is \"command not found\"", f'''
Minimal workflow (fixture `nd-min-userbin`):

```yaml
{fx('nd-min-userbin')}
```

**Expected (GitHub):** {RUN}51383794900 (`success`): `tool=ran`; the three folders are on PATH before anything is installed.

**Actual (lci):** exit code 127, `nd-lint: command not found`, when the shell that started lci does not have the folder on PATH. With `--hosted` it is the same.

Install scripts that write to `~/.local/bin` or `~/.cargo/bin` work in the next step on GitHub without a `GITHUB_PATH` line. On a developer machine it depends on the login shell: Ubuntu's `~/.profile` adds `~/.local/bin` only when the folder was there at login.

The README says that lci runs on "this machine, not hosted runners", so this may be by design. The three folders at the end of PATH would not hide a tool of the host; a note after a 127 would help too.

**Likely cause:** the step PATH is the PATH of the lci process (ADR 0032, process environment). No code adds the folders of the image.

{repro('nd-min-userbin')}

Note: the harness sets another HOME, so a `~/.local/bin` of your real HOME on PATH does not count there. By hand, first check that `$HOME/.local/bin` is not on PATH. The fixture removes the one file that it makes.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".
''', 'none found (dd.py "user+bin", "local/bin"; grep in issues-*.json).')

json.dump([{k: i[k] for k in ('key', 'fx', 'title', 'body', 'label')} for i in I], open(H + '/issues-nd.json', 'w'), indent=1, ensure_ascii=False)
SRC = 'Found by differential testing (lci main e0abca6 on Linux, Ubuntu 24.04, against GitHub-hosted runners); fixtures are in `fixtures/` of sankalphs/lci-difftest.\n'
c966 = f'''The false green also happens with no `actions/cache` in the job, so a limit such as "new times only when the job restores a cache" would not cover it.

Fixture `nd-min-slotedit`: a "generated files are up to date" check (`make`, then `git diff --exit-code -- gen`). The commit edits the committed generated file `gen/users.sql` by hand; its source `schema/` is unchanged.

- GitHub: red, {RUN}51381647173. The checkout gives all files about the same new time, `make` builds the file again and the diff fails.
- lci `--isolate`: the reused slot writes only the changed file, so the generated file is newer than its source, `make` says it is up to date and the diff is empty. Exit 0.

Order: commit the good state, `lci run --isolate --no-cache` (0), commit the hand edit, run again (0, false green), run again (0), run with `LCI_SLOTS=0` (1, as GitHub). Repeated twice with the same result. 5b2d0a9 gives the same 0, 0, 0, 1. The first run of a new slot is right; only a reused slot is wrong.

The same happened in `nd-sys` ({RUN}51381273507) with its `make` step after a second commit.

{SRC}'''
c909 = f'''More forms in which a `run:` step names files that are not key files of `task_cache`, so a changed file reuses the old pass (false green). Fixture `nd-min-tcforms`, GitHub red in all jobs: {RUN}51381660889.

| Step | lci after the file changed |
|---|---|
| `cat f/sql/{{001,002}}.sql` (brace) | old pass |
| `cat f/sql/*.sql` (glob) | old pass |
| `for n in 001 002; do bash f/$n.sh; done` (shell variable) | old pass |
| `make -s -C f/mk check` (directory argument, `f/mk/Makefile`) | old pass |
| `bash f/plain.sh` (control) | runs, red |

Order: commit the good files, `lci run` (0), commit the bad files, `lci run`: only the control job is red. `lci run --no-cache`: all five are red. The `inputs:` of the five jobs is `src/**`, so declaring `f/**` avoids it; this is about the files that lci finds in the step text by itself.

Forms that are found: `--var-file=x`, `< x`, `".read x"`, `python -c "open('x')"`, a here-document, comma lists, `@x`, `$(<x)`, `a:x`, `../`, `cd d && ./x`, `./x`, `;`, `#`, names with a space, `+` or non-ASCII letters.

{SRC}'''
open(H + '/nd_c966.md', 'w').write(c966); open(H + '/nd_c909.md', 'w').write(c909)
T = json.load(open(H + '/nd_table.json')) if os.path.exists(H + '/nd_table.json') else []
o = ['# ND: infrastructure, data and code-generation projects, lci main e0abca6', '',
 'Linux only (Ubuntu 24.04 host, steps as root). Every expected value is measured on GitHub. Tools: `findings/nd_run.py` (one clone per mode; commit A twice, harmless commit B, commit C that must turn red, C again with `--no-cache`),',
 '`findings/nd_ann.py` (annotations), `findings/nd_write.py` (writes this file, `issues-nd.json`, `nd_c<N>.md`). Modes: S shared, I `--isolate`, R shared with result reuse and kept caches, P `--isolate --parallel 3` with result reuse and kept caches.', '']
for n, i in enumerate(I, 1): o += [f'## {n}. {i["title"]}', '', f'- Key {i["key"]}. OS: linux.', f'- Duplicate check: {i["dup"]}', '', i['body']]
o += ['## Comments for open issues', '', '- #966: `nd_c966.md` (false green without a cache in the job).', '- #909: `nd_c909.md` (more word forms).', '']
o += ['## Fixture runs', '', '| fixture | GitHub run | linux |', '|---|---|---|'] + [f'| {a} | {RUN}{b} | {c} |' for a, b, c in T]
g = H + '/nd_green.txt'
if os.path.exists(g): o += ['', '## Break after a green run', '', open(g).read().rstrip()]
o += ['', open(H + '/nd_notes.txt').read().rstrip()] if os.path.exists(H + '/nd_notes.txt') else []
open(H + '/nd.md', 'w').write('\n'.join(o) + '\n')
