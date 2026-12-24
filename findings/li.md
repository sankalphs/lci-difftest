# li: commands that only look must only look

lci main e0abca6 and 5b2d0a9, Linux (Ubuntu 24.04), 2026-12-24. All test files were harmless markers.
**Security-relevant: li1, li3, li6** (code or tools chosen by the repository run in, or stay for, other places). li4 touches the guard.

## Findings (issues-li.json)

| key | short | measured on | versions |
|---|---|---|---|
| li1 | `lci doctor` imports `platform.py` of the repository | local command | both |
| li2 | root file `logging.py` etc. switches the clean venv off, false green | run 51537054697 | both; default, --isolate, --hosted |
| li3 | uv settings of the repository steer the Python download into the shared cache | run 51537077982 (functional part), local listener | both |
| li4 | `shells.bash` of `.lci.yml` replaces bash, no gap, guard ready | run 51537061327 | both; default, --hosted --require-parity |
| li5 | (low) `lci logs -ci.yml/...` hint fails | run 51537069873 | both |
| li6 | `mirror:` Node goes to the shared cache of all repositories | run 51538220897 | both; default, --isolate, --hosted |

Comment candidates: `li_c1107.md` (more places with raw control characters), `li_c1110.md` (doctor and `.nvmrc -> /dev/zero`).

## (a) Programs, files and hosts for each command (strace, snapshot before and after)

| command | programs | writes | network |
|---|---|---|---|
| list | git ls-files | none | none |
| plan | git (read), docker version | none | git ls-remote of the user's origin; with `remote_actions: true` github.com for the repositories in `uses:` (ADR 0093) |
| status | git (read), git status, gh api | `.git/index` stat refresh (git, see #1086) | GitHub through gh; none with --local |
| doctor | version probes of node, bun, uv, bash, git, java, python, go, gh, sh | telemetry counters of go in the home folder (go) | none seen |
| tools list, schema | none | none | none |
| cache info | git rev-parse | none | none |
| init | git | AGENTS.md, .claude/skills/lci/SKILL.md (documented) | none |
| init --triggers | git | none | none |

`lci hook status` does not exist (only install and uninstall).

### Marker repositories: what starts a program of the repository

| marker | arrives with | started by |
|---|---|---|
| `platform.py` in the root + setup-python | clone | doctor (li1) |
| `shells.bash` | clone | doctor (#1105), run (li4) |
| `core.fsmonitor` in .git/config | archive or shared folder only | list, plan, status, init --triggers; `git status` too: by design of git |
| clean filter in .git/config | archive or shared folder only | status, init --triggers; `git status` too: git |
| hooks in .git/hooks | archive or shared folder only | status (index refresh): git |
| core.sshCommand, credential.helper | archive or shared folder only | plan (ls-remote): git |
| diff.external, textconv, gpg.program, pager, editor | archive or shared folder only | none |
| uv.toml, go.work, .hotspotrc, go.mod with go 1.99 | clone | none in doctor (GOTOOLCHAIN=local) |

`remote_actions: true` in a committed `.lci.yml` is the switch of the repository, not of the user (design note, not filed; the host is always github.com).

## (b) Text x place (byte in the text -> terminal output)

| text | list/plan/trace | run | status | errors | --json |
|---|---|---|---|---|---|
| workflow, job, step names | raw (#1107) | raw for a failed step (#1107) | - | - | valid |
| runs-on, matrix values | raw (c1107) | - | - | - | valid |
| working-directory, environment name | - | raw (c1107) | - | raw | valid |
| step output | - | raw tail (c1107); `lci logs` raw as the raw log of GitHub | - | - | valid |
| branch with bidi control | raw (c1107) | - | raw (c1107) | - | valid |
| .lci.yml keys, version files | - | - | - | quoted | valid |

GitHub (run 51537084516) keeps ESC, OSC, C1, BS and bidi bytes in the raw log; CR becomes a new line; a step name is cut at the CR.

Fuzz: 500 repositories with random hostile names (2 seeds x 250), 11,000 commands, 14,633 hints, 938 `lci logs` hints run as printed.

| check | result |
|---|---|
| JSON valid, no exit 10 | 11,000 of 11,000 |
| write outside the state folder, changed index entry, ref, config or work tree file | 0 |
| marker command in a name executed | 0 |
| `lci logs` hint not runnable | 42, all from file names that begin with `-` (li5) |
| hint not valid for `bash -n` | 20, all one text with prose in brackets (#1371) |

12 "home changed" reports: caches of uv, pip and go, and other runs of this test at the same time.
All 256 byte values in output, outputs and summary: `run --json`, `run --events`, `logs --json`, `trace --json` stay valid UTF-8 and JSON.
A version file or a `secret_file` that is a link to a file outside: the content of a version file is shown in doctor (in quotes) and in the step log; errors of `.lci.yml` and `secret_file` do not show content, apart from the name of an unknown key.

## (c) Narrow choice

`--workflow ci.yml | ci | CI | path`, `--job ci.yml/test | ci/test | z.yml/dep`, `--failed`: only what was chosen ran, also when another workflow has the display name `ci.yml`. `--job test` takes `test` of every workflow (documented).

## (d) Keys of .lci.yml

| key | visible in the answer |
|---|---|
| skip_jobs, accept_skips, os_policy, toolchains (version gap) | yes |
| accept_skips `*` or a name without kind | refused |
| env | no (#1150) |
| vars, secret_file | inputs, documented |
| shells.bash | no (li4) |

## Not verified

- Windows and macOS. The download of a real Python from another server (only a listener and a stand-in).
- Lock race of `lci status` with `git add` (same cause as #1086, not measured for status).
- `lci hook install` with hostile names; `lci plan` against a host that does not answer.
- www.python.org and releases.astral.sh are refused by the proxy here (stdlib test packages: only a note in the log).

## Filing (orchestrator)
- #1424-#1429 (li1 #1424, li2 #1425, li3 #1426, li4 #1427, li5 #1428, li6 #1429). Comments #1107, #1110. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones. The lci repository is private, so the security-relevant ones (li1, li3, li6) are normal issues.
