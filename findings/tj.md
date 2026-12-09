# TJ: local JavaScript actions (runtime, exit paths, ESM, post forms) and the real @actions/core 3.0.1

lci 5b2d0a9 on both hosts (Windows and WSL Ubuntu-26.04). Driver: `python findings/tj_tool.py all <fixture>`
(one lci run at a time, private `LCI_STATE_DIR`/`LCI_ACTIONS_DIR`/`DIFFTEST_WORK` under %TEMP%/tj-* and /tmp/tj-*,
memory check). `--parallel 1`. Toolkit: `@actions/core` 3.0.1 from VU's esbuild bundle
(`fixtures/tj-core/.github/actions/tk/tk.cjs`, 0.6 MB). Nothing was downloaded.

No new bugs. Every difference is a known issue, host environment or harness noise (see Ruled out).
YG, WI, VU and XL already covered most of this area; TJ ran the cases they did not list.

## Fixtures

| fixture | GitHub run | windows | linux |
|---|---|---|---|
| tj-rt | https://github.com/sankalphs/lci-difftest/actions/runs/48280191261 | env key spelling (host env), RUNNER_ENVIRONMENT (design), path marker (my fixture) | `ex.big-stderr-exit.tail` lost (#308), RUNNER_ENVIRONMENT (design), path marker |
| tj-core | https://github.com/sankalphs/lci-difftest/actions/runs/48280201404 | `next.keys` order (#65) | `next.keys` order (#65) |
| tj-core2 | https://github.com/sankalphs/lci-difftest/actions/runs/48280892768 | random heredoc delimiter in a value (noise) | `io.same_pipe` (#308), same noise |

Logs: `findings/out_tj_1.log` (round 1), `out_tj_2.log` (Windows rerun with registry-spelled env names),
`out_tj_3.log` (round 2), `out_tj_4.log` (tj-core local legs again, for the annotation compare). Helper:
`findings/tj_mixenv.py`.

## Comment candidates

None. #308 and #65 were closed after build 5b2d0a9 (2026-12-08T22:12Z and 2026-12-09T07:43Z), so no comment.

## Notes

- Main 4e2d132b gives a node action its own stderr pipe (`internal/runner/action.go:784` `Stderr: out.Stderr()`,
  `internal/executor/local.go:298`), so the #308 cases below should be gone on main. Not rerun on main.
- On GitHub Linux, a node action that writes 1 MiB to stdout and then calls `process.exit(0)` loses the rest of
  stdout (`ex.big-exit.tail` missing). lci on Linux loses it too. On Windows both keep it.
- Node actions on WSL ran with lci's node 24 from the shared tool cache (the WSL legs took 1.4-2.5 s, so probably no
  download; not checked).

## Checked and matching

All on both OSes unless noted.

tj-rt (`probe` node24 action, also used as a root action `uses: ./` and in a job with `defaults.run.working-directory`):
- stdout/stderr fstat kind (Linux `fifo`, Windows `other`), `_type` `pipe`, `isTTY` false, `columns` undefined; node major 24, `process.release.name`, `execPath` base name,
  node's directory not on PATH (`execdir_on_path=false`); `argv` length, `argv[0]` = `execPath`, `argv[1]` = `__filename`, `execArgv` empty,
  `require.main === module`.
- cwd = `GITHUB_WORKSPACE` (exact string), also under job `defaults.run.working-directory: sub`;
  `__dirname` relative to the workspace (`.github/actions/probe` for `uses: ./` with `main:` in a subdirectory);
  `os.tmpdir()` is not `RUNNER_TEMP`; Linux `umask` 22.
- `GITHUB_ACTION` (step id), `RUNNER_OS`, `RUNNER_ARCH`, `GITHUB_ACTIONS`, `CI`; set/unset of `GITHUB_ACTION_PATH`
  (unset), `RUNNER_DEBUG`, `NODE_OPTIONS`, `RUNNER_TEMP`, `RUNNER_TOOL_CACHE`, the file-command variables,
  `GITHUB_EVENT_PATH`. No case-duplicate env names; a child given `{...process.env}` sees PATH.
- Exit paths (outcome from a later step): `process.exitCode = 2`, `process.exit(2)`, unhandled rejection, throw,
  throw in a timer, `exitCode = 3` then a rejection, `exitCode = 4` set in an `exit` handler: failure.
  Partial last line then `process.exit(0)`: success, marker kept. 1 MiB on stdout or stderr then `process.exit(0)`:
  success. A planted `exit(2)` job fails on both and its `if: always()` step runs.
- ES module `main: ex.mjs`: unsettled top-level await (exit code 13, `exit` handler sees 13), failed dynamic
  `import()`, top-level rejection, `exitCode = 2`: failure; `createRequire` works; `import.meta.url` is the file.
- Post forms: `main.mjs`/`post.mjs`, `post: sub/post.js`, `main: ./m.js` + `post: ./post.js`, one file for main and
  post (phase from `STATE_PHASE`): every post runs and reads its main's state.

tj-core (`@actions/core` 3.0.1 from `main.mjs`/`post.mjs`):
- `getInput` trim / `trimWhitespace: false`, required and missing (error text), undeclared, mixed-case name with a
  space; `getMultilineInput` with blank and indented lines, with and without trim; `getBooleanInput` `True`, `TRUE`,
  `yes` (error), ` true `, `False`, `""` (error).
- `setOutput` object, number, multi-line, null, undefined, false, and expression reads (`fromJSON(...).b[1]`,
  `> 42`, `== false`, `toJSON`); `exportVariable` object, number, multi-line (and in-process); `addPath`
  (next step and in-process); `setSecret` single and multi-line, masked in the step, the next step and the post.
- `saveState` object, multi-line, number; `getState` in the post, missing state `""`; the post sees the exported
  variable and the added path.
- `summary` heading, table with colspan, ordered list, code block, details, link, separator, break, quote, image,
  raw, then a second write, `write({overwrite: true})`, `isEmptyBuffer`, `clear()` (file length and SHA-256 match).
- `notice`/`warning(Error)`/`error` with `title`, `file`, `startLine`, `endLine`, `startColumn`, `endColumn`, a
  message with `%`, `,` and a line break, a title with `:` and `,`, a file name with a space: the annotations match
  (`o_annot_cmp.py` functions on lci's result.json from the private state dir). The only extra one on GitHub is the
  runner's `Node.js 20 is deprecated ... actions/checkout@v4` warning (#99).
- `isDebug()` false, `toPlatformPath`/`toWin32Path`/`toPosixPath`, `getIDToken()` error text.
- `setFailed` then a normal return: failure; `setFailed` then `process.exitCode = 0`: success.

tj-core2:
- `exportVariable` names `TJ A`, `tj_lower` (Linux keeps case; Windows also finds `TJ_LOWER`), `TJ-DASH`, `TJ.DOT`;
  outputs `a b`, `A-UP` (read as `a-up`), `x.y`; `addPath('relbin')` (first PATH entry `relbin`); `addPath('')`
  (no empty PATH entry).
- Names that break the file-command format: `setOutput('a=b')` (step fails, output `a` holds the heredoc header on
  both), `exportVariable('L<<T')`, `saveState('s=t')`, `setOutput('n\nm')`: step fails on both.
- Unicode on stdout and stderr; `setCommandEcho(true)` around `setOutput`.

## Ruled out

- Windows `key.PATH`/`COMSPEC`/`SYSTEMROOT`/`WINDIR`/`PROGRAMFILES`/`PROGRAMDATA`: GitHub `Path`, `ComSpec`, ...,
  lci upper case; `key.HOME` set in lci. Host environment: the harness starts lci from Git Bash, which upper-cases these
  names and sets HOME (as XH noted for GITHUB_ENV). A rerun with registry-spelled names and no HOME
  (`findings/tj_mixenv.py`, `out/tj-rt/windows-mixed.json`) gives `Path`, `ComSpec`, `SystemRoot`, `windir`,
  `ProgramFiles`, `ProgramData` and no HOME, as on GitHub.
- Linux `ex.big-stderr-exit.tail` (1 MiB on stderr, then one stdout line, then `process.exit(0)`: GitHub keeps the
  stdout line, lci loses it) and `io.same_pipe` (`true` in lci): stdout and stderr share one pipe, #308 (closed after
  the build; main gives node actions their own stderr).
- `next.keys` (`join(steps.o.outputs.*, '|')`): lci sorts the keys, GitHub keeps write order: #65.
- `RUNNER_ENVIRONMENT=self-hosted`: design (`github-hosted` only under `--hosted`, see vt.md).
- `wd.run_base`: the clone directory name (a path value in my fixture).
- `o.s1`: the value holds a random `ghadelimiter_<uuid>`; the behavior matches.
- `failing exit codes GitHub=[] lci=[...]`: GitHub logs no exit code for node actions (harness noise, see yg.md).
- Not run: node20/node16/node12 runtime (#62, closed after the build), unknown `runs.using` values (XL; the 5b2d0a9
  accept list in `internal/workflow/action.go` is exact), local `runs.pre` (YG), step timeout signals (#215).
