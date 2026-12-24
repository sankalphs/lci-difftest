"""Writes findings/mp.md from issues-mp.json."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
T = [
 ('mp-jsnew', '51499077548', 'JavaScript action, @actions/core 3, ESM bundle, node24: inputs, outputs, setFailed, exit codes, unflushed output, env', 'match (host env, key order of toJSON: ADR 0032, 0117)'),
 ('mp-jsold', '51499084678', 'the same with @actions/core 1.10.1, CJS, `using: node16`', 'match, as above'),
 ('mp-mods', '51502310039', '30 bundle layouts: CJS in a `type: module` package, chunks, worker, assets, committed node_modules, `main` without extension, as folder, absolute, TypeScript, with space, BOM, CRLF; SIGKILL, exit 300, top-level await that never ends', 'match in both modes'),
 ('mp-post2', '51499674601', 'state, post order, post-if (also from a matrix), action moved, renamed, orphan branch, in job and composite', 'mp1, mp2; else match with --isolate'),
 ('mp-comp', '51499466384', 'composite: inputs, action_path, shells, nested actions, failing steps', 'comment on #1048; composite step without shell (ADR 0043)'),
 ('mp-comp2', '51499682179', 'composite: contexts, defaults, outputs of failed steps, working-directory', 'match; `github.action_status` in outputs is known (#988)'),
 ('mp-meta3', '51499953638', 'about 100 forms of action.yml: node12 to node26, links, yml and yaml, odd names and values, huge input, generated and changed files', 'mp3; `.//` is known (#1112)'),
 ('mp-tk', '51500420003', 'toolkit cache, artifact, glob, exec, io, tool-cache, new and old major', 'match; shared tool cache (ADR 0144)'),
 ('mp-docker', '51500626011', 'Dockerfile actions: args, entrypoint, post, env, .dockerignore, user, multi-stage, broken builds, in a composite', 'mp1 (job `gone`); known: #1006 (a second build removes the first image), warning text for a Dockerfile without action.yml (#99)'),
 ('mp-gh', '51501468914', '@actions/github 2 majors: context, `github.token` as default, read-only API, matcher, job summary', 'no token and no `sender` in lci, as this host has no login; problem matcher and summary match'),
 ('mp-template', '51501482025 and 51501481888', 'like actions/typescript-action: check-dist with a stale dist, unit tests on node 22 and 24, failing-input test, matrix', 'match with --isolate. Default mode: the check-dist job rebuilds the tracked dist and `Test (20)` then passes (README, one work tree); the run is red all the same'),
 ('mp-misc2', '51502082402', 'odd input names and YAML values, INPUT_ from env, signals at a step timeout, posts of a failing composite, checkout in `path:`, second checkout', 'match, except one race, see below'),
 ('mp-dev', '51502858091', 'overridden GITHUB_ variables, unit test with `env -i`, moving v1 tags, upgrade test with `ref:`, docs check', 'no new difference (`checkout` with `ref:` is a gap, GITHUB_ACTOR is empty, `paths` on a branch without a base)'),
 ('mp-dirty', '(local only)', '12 uncommitted edits of an action (dist, chmod, link, rename, binary, CRLF) with --isolate, against the same edits committed', 'equal'),
 ('mp-min-comppost', '51499960337', 'minimal', 'mp1'), ('mp-min-postcond', '51499968167', 'minimal', 'mp2'), ('mp-min-genbad', '51500725999', 'minimal', 'mp3'),
 ('mp-min-selfref', '51500737351 good, 51500995204 broken, 51501157235 good', 'minimal, three pushes', 'mp4'), ('mp-min-ignoreddist', '51500731890', 'minimal', 'mp5'),
 ('mp-min-paths', '51502316048', '`.//a//b`, `a/`, `a/../b`, `../x` in job and composite', 'comment on #1048; `.//` known (#1112)'),
 ('mp-min-toolcache', '51502321363', 'setup action that installs into RUNNER_TOOL_CACHE', 'known design (ADR 0144), see below')]
o = ['# MP: repositories that develop actions and test them with `uses: ./`', '',
     'lci main e0abca6 against GitHub `ubuntu-latest`, Linux only, also 5b2d0a9. 2026-12-24, 03:12 to 03:55 UTC. Fixtures `fixtures/mp-*`, issue texts `findings/issues-mp.json`, comment `findings/mp_c1048.md`, generators `findings/mp_gen/`, driver `findings/mp_tool.py`.', '']
for i in json.load(open(R + '/issues-mp.json')):
    o += [f"## {i['key']}: {i['title']}", '', f"Fixture `{i['fx']}`.", '', i['body'], '']
o += ['## All fixtures', '', '| Fixture | GitHub run | Content | Result |', '|---|---|---|---|']
o += [f'| {a} | {" ".join(U + w if w.isdigit() else w for w in b.split())} | {c} | {d} |' for a, b, c, d in T]
o += ['', '''## Other modes

- Second run with the leg cache, default and `--isolate`: an edit of only action.yml, only `dist/index.js`, the dist of a nested action, a file that the action reads, its mode bits, an ignored file, each first uncommitted; then a commit. Every edit gave a new run, no old pass was used. Without an edit the leg was cached.
- Task cache: read in the source only. A job with a local action never uses it (`taskcache.go:taskOff`).
- The wide fixtures ran with `--isolate`; mp-mods, mp-template, mp-gh, mp-comp2, mp-post2, mp-meta3, mp-jsnew and mp-dev also in default mode. Default mode adds only effects of the one work tree. mp-jsold, mp-tk, mp-docker and mp-misc2 did not run in default mode.

## Looked at, not reported

- Tool cache: an action whose install path is broken stays green from the second run on, as `RUNNER_TOOL_CACHE` is kept (default, `--isolate`, `--hosted`; on GitHub not run with the broken install). ADR 0144 lists this as a known difference.
- Composite step with `timeout-minutes`: GitHub ran a very short inner `if: always()` step after the limit (mp-misc2, job `t3`, one run), lci started it and stopped it at once. Older findings (pe, mb) saw no such run on GitHub, so this looks like a race with the signal. Not repeated.
- `process.exit(0)` after 3000 lines: GitHub lost the last rows in one run of mp-jsnew, lci had all. Race in the action.
- An `action.yml` left by a default mode run changes the next run in the same clone. This first gave a wrong "main only" for mp3; fresh clones of both versions show the same result.

## Not verified

- mp1: the docker form only with `--isolate`. mp4: only a branch, not a tag that the push moves. The likely causes come from reading the source, no fix was tried.
- `--hosted` only for mp4, mp5 and the tool cache.
- `pull_request` events, Windows, macOS; real ncc and rollup bundles (all bundles are from esbuild, chunks by hand).

## Rule slips and leftovers

- `lci run --hosted` with mp-min-toolcache wrote `/opt/hostedtoolcache/mp-mytool` (5 small entries, 03:41 UTC), outside my folder. Not removed, as writes to /opt are forbidden. To remove: the folder `mp-mytool` there, nothing else uses it.
- My folder was over 1 GB twice (1.2 GB and 1.5 GB) for some minutes.
- A few waits of up to 80 s in the foreground shell.
- Obsolete branches on GitHub: `fx/mp-post`, `fx/mp-meta`, `fx/mp-meta2`, `fx/mp-misc`. `fx/mp-comp` and `fx/mp-min-genbad` must stay (the second is checked out by `mp-dev`).
''']
open(R + '/mp.md', 'w').write('\n'.join(o))
