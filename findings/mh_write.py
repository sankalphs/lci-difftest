#!/usr/bin/env python3
"""Writes findings/mh.md from issues-mh.json, the mh_c*.md files and the tables below."""
import json, pathlib
H = pathlib.Path(__file__).resolve().parent
O = H.parent / 'out'
iss = json.load(open(H / 'issues-mh.json'))
t = ['''# MH: pairs of features by covering arrays, lci main e0abca6

Linux only (Ubuntu 24.04 host, Docker). Every expected value is measured on GitHub. The machine was loaded, so there are no timing claims.

Tools (deterministic, seeds in the files): `findings/mh_gen.py` (array 1, seed 7), `findings/mh_gen2.py` (array 2, seed 11),
`findings/mh_gen3.py` (triples, seed 5), `findings/mh_rows_mh-*.json` (the rows), `findings/mh_modes.py` (lci runs per mode),
`findings/mh_cmp.py` (comparison, with the feature values that explain a difference), `findings/mh_trace.py` (coverage that left a marker),
`findings/mh_env.sh` (paths), `findings/mh_mkissues.py` and `findings/mh_write.py` (this text).

## Coverage

| Set | Features / values | Workflows | Pairs or triples covered | Pairs with a marker of both features on GitHub |
|---|---|---|---|---|
| array 1, `mh-a1..5` | 66 / 248 | 68 | 30193 of 30193 pairs (100 %) | 28693 (95.0 %) |
| array 2, `mh-b1..6` | 74 / 281 | 79 | 38828 of 38828 pairs (100 %) | 38802 (99.9 %) |
| triples of ten features, `mh-ct1..5` | 10 features | 75 | 12801 of 13751 triples (93.1 %), 9874 of them already in arrays 1 and 2 | not computed |

Pairs that GitHub or lci refuses by rule (invalid files, `unsupported:` gaps of an ADR) are not in these totals. Array 1 loses markers because a
blank in a container `working-directory` fails every such step on GitHub (mh1); array 2 has no such value.
The ten features of the triples: composite, called workflow, matrix, container, outputs, `if:`, `continue-on-error`, background steps, env, checkout.

## Compared

| Mode of lci | Fixtures | Jobs | Steps | Markers |
|---|---|---|---|---|
| default | mh-a1 | 60 | 668 | 809 |
| `--parallel 4` | mh-a2..5 | 185 | 2234 | 2607 |
| `--parallel 4` | mh-b1..6 | 628 | 8601 | 10386 |
| `--parallel 4` | mh-ct1..5 | 501 | 6204 | 7879 |
| `--isolate` | mh-b3 | 118 | 1449 | 1757 |
| `--isolate --parallel 3` | mh-b1..6, mh-ct1 | 696 | 9410 | 11410 |
| second run with the leg cache | mh-b1, mh-b4, mh-ct2 (91 jobs from the cache) | 341 | 4339 | 5409 |

Job results, step results and skipped steps, annotations with their text, markers and artifact contents were compared. After the known differences are
taken out, only the points below are left.
''']
for n, x in enumerate(iss, 1):
    t.append(f"## {n}. {x['title']}\n\n- Key {x['key']}. OS: linux.\n- Duplicate check: none found (`dd.py`, findings/issues-*.json).\n\n{x['body']}")
t.append('## Comment candidates\n')
for f, w in (('mh_c71.md', '#71 (closed): `matrix` is `{}` and `strategy.max-parallel` is 0 in a called job under a caller matrix'),
             ('mh_c741.md', '#741 (closed): a cancelled background step in a job container; adds to the comment about the step timeout'),
             ('mh_c998.md', '#998: second checkout with `clean: false` empties the workspace in a container without git'),
             ('mh_c1056.md', '#1056: the twice JSON-escaped form of a masked value in a job output')):
    t.append(f'- `findings/{f}`: {w}')
t.append('''
## Known differences that came up again (left out)

#886 (names of called matrix jobs), #930 (matcher annotations without git), #961 (text of "command not found" annotations), #998 and #1040 (container
without git: sparse-checkout, second checkout), #1006 (Dockerfile action in parallel legs), #1028 (`--isolate` container jobs in a used slot; the
`--isolate` runs here use `LCI_SLOTS=0`), #1140 (`NPM_CONFIG_PREFIX` of setup-node), skipped calls under a matrix shown as one row, and the
documented gaps (ADR 0040, 0086, 0117).

## What matched (no difference)

- Expressions, contexts, `if:` with status functions, `continue-on-error` (step, job, per leg), fail-fast and `max-parallel`, dynamic matrices,
  include/exclude, needs graphs, called and nested called workflows with secrets, inputs and outputs, concurrency.
- Env order (workflow, job, step, container, `GITHUB_ENV`, composite, called), `GITHUB_PATH`, heredoc outputs, masks, summaries, `hashFiles`.
- Composite, JavaScript and Docker actions with post steps, background steps with `wait`/`wait-all`/`cancel`, artifacts, caches, services,
  problem matchers, BOM and CRLF workflow files, YAML anchors, Unicode names.
- Container paths of `github.workspace` and `runner.temp` in `run:`, `env:`, `with:` of local JavaScript and composite actions (`mh-min-ctrwith`, `mh-ctr2`).
- Legs from the leg cache give the same results, outputs and artifacts as the first run.

## Not verified

- `--isolate` with parallel 1 only for mh-b3; mh-a and mh-ct2..5 were not run with `--isolate`; the leg cache only with mh-b1, mh-b4 and mh-ct2.
- mh-a2..5, mh-b and mh-ct ran with `--parallel 4`, not with parallel 1.
- 950 triples (6.9 %) have no job. One leg of `mh-ct3` w40 failed in "Initialize containers" on GitHub; it says nothing about lci and is not compared.
- The five container rows of mh-b1 with `--isolate --parallel 3` (#1028; that run used the shared slots). Windows and WSL.

## Rule slips

- Only the main job of the generated workflows and few jobs of the small fixtures have `timeout-minutes`; the other jobs have none.
- `mh-cm` was first published with an invalid file (`matrix` in a job `if:`) and then again under the same name.
- Short lci runs of small fixtures overlapped with a background lci run of the same child, against "one lci at a time".
- The work folder was for some minutes at 1.3 GB (limit 1 GB). Some commands ran longer than a minute. Two title lists were for some minutes in the scratchpad root.

## Fixtures and GitHub runs

| Fixture | Runs | Jobs | First run |
|---|---|---|---|''')
for d in sorted(O.glob('mh-*')):
    if (d / 'gh.json').exists():
        g = json.load(open(d / 'gh.json'))
        t.append(f"| {d.name} | {len(g['runs'])} | {len(g['jobs'])} | {g['runs'][0]['url']} |")
t.append('| mh-min-ctrtimeout | local only | | |')
(H / 'mh.md').write_text('\n'.join(t) + '\n')
