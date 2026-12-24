#!/usr/bin/env python3
"""ME: writes findings/me.md; ME_ROOT must hold the results of me_walk.py."""
import json, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
rep = subprocess.run([sys.executable, H + '/me_walk.py', 'report'], capture_output=True, text=True, check=True).stdout
iss = json.load(open(H + '/issues-me.json'))
rows = [('genfile', '51467520179', 'test=failure, tool=success', '`--isolate`, commit 2: test=success, tool=failure; `LCI_SLOTS=0` right', 'same', 'me1'),
 ('downcache', '51467729758', 'npm, go, cargo = failure', 'after daily work `--isolate`, `--hosted`: all success', 'same', 'me2'),
 ('nmpatch', '51468477088', 'patched=success, unpatched=failure', '`reuse: [npm-ci]`, commit 2: both the opposite', 'same', 'me3'),
 ('nmtracked', '51468485138', 'failure', 'shared, `reuse: [npm-ci]`: run 1 failure, run 2 success', 'same', 'me3'),
 ('nmjobs', '51469717067', 'build=success, test=failure', '`--isolate`, `reuse: [npm-ci]`, first run: test=success', 'right', 'me4 (main only)'),
 ('homeenv', '51470447240', 'build=success, test=failure', '`--isolate`, first run: test=success', 'right', 'me5 (main only)'),
 ('gotestjobs', '51470879574', 'test=success, coverage=failure', '`--isolate`, first run: coverage=success', 'right', 'me5 (main only)'),
 ('npmsub', '51471656032', 'failure', '`reuse: [npm-ci]`, commit 2: success (shared, `--isolate`)', 'same', 'me6'),
 ('renamed', '51469605274', 'rust=success, python=failure', 'shared, commit 2: both the opposite', 'same', 'comment #1230'),
 ('npxno', '51468490935', 'failure', '`--isolate`, `--hosted` with a used HOME: success', 'same', 'comment #1192'),
 ('uvlocal', '51468497511', 'prints 2', 'shared, commit 2: prints 1', 'same', 'comment #1128'),
 ('cargotime', '51471454342', 'both jobs success', 'success', 'same', 'match')]
t = '\n'.join(f'| `me-min-{a}` | {R}{b} | {c} | {d} | {e} | {f} |' for a, b, c, d, e, f in rows)
notes = open(H + '/me_notes.txt').read() if os.path.exists(H + '/me_notes.txt') else ''
open(H + '/me.md', 'w').write('''# ME: a developer walks through a real history (Linux)

lci main e0abca6, compared with 5b2d0a9 and with real GitHub Actions; Ubuntu 24.04.

## Findings

''' + '\n'.join(f"- **{i['key']}** {i['title']}" for i in iss) + '''

Comment candidates: `me_c1230.md`, `me_c1192.md`, `me_c1128.md`. Issue texts: `issues-me.json` (made by `me_mkissues.py`).

## Fixtures

The harness runs one commit in a new clone, so it says MATCH for most of them; the difference needs the state of an earlier commit or job, which `repro.sh` in the fixture makes.

| fixture | GitHub run | GitHub | lci e0abca6 | 5b2d0a9 | goes to |
|---|---|---|---|---|---|
''' + t + '''

## Walks

`me_walk.py` makes a git history from the released archives of a package, adds a CI workflow for the language, and walks: next, previous, jump, revert, merge, and planted edits. Each step runs in `shared` (default), `isolate`, `reuse` and `reuse-iso` (`--isolate` with `reuse:`), and in a new clone with a new HOME and `--isolate --no-cache` (the clean run). **The clean run stands for GitHub; the walk steps themselves did not run on GitHub.**

Columns: "a red job is green" = the clean run has a red job that is green in the mode; "bad edits" = planted edits that make a job red in the clean run; "edit missed (a job)" / "(run green)" = one such job is green / no job shows the edit; "false red" = green in the clean run, red in the mode.

''' + rep + '\n' + notes)
