# NQ: retest of the issues closed 2026-11-21 to 2026-12-14 on lci main e0abca6 (Linux)

Host: Ubuntu 24.04, lci main e0abca6; differences also on 5b2d0a9. 601 closed issues (600 `completed`, #9 `not_planned`). Each fixture ran with its own HOME and TMPDIR and was compared with the published GitHub result. The host has no pwsh, runs as root, and its proxy refuses some download hosts. Issues without a fixture, and issues whose case needs a rerun or a push history, were tested by hand.

| result | number | issues |
|---|---|---|
| partly fixed | 7 | 37, 59, 71, 89, 104, 162, 536 |
| fixed, a case of a later comment is left | 61 | 36, 49, 55, 58, 60, 64, 65, 70, 78, 81, 94, 105, 121, 122, 129, 147, 158, 159, 182, 183, 184, 190, 196, 204, 205, 207, 209, 214, 215, 226, 239, 241, 243, 244, 271, 272, 291, 292, 298, 307, 319, 329, 356, 363, 372, 373, 380, 406, 414, 443, 500, 519, 537, 551, 574, 594, 606, 626, 629, 632, 639 |
| fixed | 463 | all others in the table |
| by design | 5 | 176, 320, 429, 486, 590 |
| not verifiable here | 11 | 45, 161, 218, 220, 222, 273, 290, 471, 499, 535, 642 |
| left out | 54 | build phases 2-11 of lci; the rows with platform Windows |

No regression against 5b2d0a9 was found in the fixtures of these issues, apart from the empty output `cache-matched-key` (notes). Nothing here says anything about Windows or WSL.

## New findings (`issues-nq.json`)

| key | fixture | GitHub run | title |
|---|---|---|---|
| nq1 | nq-min-comppostwith | https://github.com/sankalphs/lci-difftest/actions/runs/51419434368 | Post step inside a composite action: the `with:` of the composite step keeps the values of the main step (`status: ${{ job.status }}` is `success` in the post of a failed job) |

## Comment candidates

`nq_c<issue>.md`: 162 (false green, the most useful), 104, 71, 37, 59, 89, 536 (the last five are low). All seven issues are closed.

## Cases of later comments that still happen

These issues are fixed for their own text, but a case that a later comment adds still differs on e0abca6. The comments are on closed issues, so nobody may see them; the useful ones may need an open issue.

| # | what is left |
|---|---|
| 36 | **a case of a later comment still differs** (`vh-min-callout`, `pi-min-skipout`) |
| 49 | **a case of a later comment still differs** (`qy-trim`, `qy-min-needsunknown`) |
| 55 | fixed for the gap (ADR 0041); **`java-package:` is still only a note** (our comment of 2026-12-23) |
| 58 | fixed for the two names; the rest needs `pwsh`; **`GITHUB_RETENTION_DAYS`, `ACTIONS_ORCHESTRATION_ID` unset** (our comment) |
| 60 | **a case of a later comment still differs** (`rn-negz`) |
| 64 | **the post of a repository node action in a local composite has no `GITHUB_ACTION_PATH`** (our comment of 2026-12-14) |
| 65 | **a case of a later comment still differs** (`sb-min-ord2`, `xz-sites2`, `su-r-xz-sites2`) |
| 70 | **a case of a later comment still differs** (`sc-min-callin`, `sv-lit`, `sv-dflt`) |
| 78 | **a case of a later comment still differs** (`ss-mx`) |
| 81 | **a case of a later comment still differs** (`sc-expr2`, `sc-min-srvjson`) |
| 94 | `repository_visibility` is an identity field (ADR 0085); **values of a REMOTE called workflow are empty** (our comment) |
| 105 | **a case of a later comment still differs** (`qy-envkey2`) |
| 121 | fixed for v6; **v4 with `fetch-depth: 2` and tags: lci has none** (our comment) |
| 122 | **a case of a later comment still differs** (`ui-sum1`) |
| 129 | **a run-time `deployment` value that is not a boolean still runs** (our comment) |
| 147 | **a case of a later comment still differs** (`tl-sparse`, `sf-co-min-shared`, `sf-co-min-iso`) |
| 158 | **a case of a later comment still differs** (`qd-load`) |
| 159 | **a case of a later comment still differs** (`sy-onforms`) |
| 182 | **a case of a later comment still differs** (`yb-min-gjob`) |
| 183 | **a case of a later comment still differs** (`qv-min-calldef`) |
| 184 | **a case of a later comment still differs** (`sv-dflt`, `qv-min-callneg0`) |
| 190 | **a case of a later comment still differs** (`ue-drunodd`) |
| 196 | **a case of a later comment still differs** (`zv-min-calledwf`) |
| 204 | **long names are cut by bytes on GitHub, some empty step names** (our comments) |
| 205 | **a case of a later comment still differs** (`se-perm2`) |
| 207 | **`github.action_path` is `''`, not null** (`nq_c536.md`) |
| 209 | by design (ADR 0139, ADR 0144); **`XDG_CONFIG_HOME` and `~/.gnupg`** in our comments |
| 214 | **a case of a later comment still differs** (`qo-min-srvjson`) |
| 215 | **a case of a later comment still differs** (`xf-min-cancel-signal`) |
| 226 | **a case of a later comment still differs** (`qx-min-nullpat`) |
| 239 | **a case of a later comment still differs** (`sc-min-srvfold`, `rd-gen1`) |
| 241 | **a case of a later comment still differs** (`sb-echo2`) |
| 243 | **a case of a later comment still differs** (`wd-min-pathdir`, `rs-min-pathdir`) |
| 244 | **a case of a later comment still differs** (`ww-cmds2`) |
| 271 | fixed for one commit (branch tip, middle, new commit); **a tag on several new commits still lists only the last one** (our comment of 2026-12-15) |
| 272 | fixed for a direct read; **reads through an index, or in a called workflow, are still not named** (our comment) |
| 291 | **a case of a later comment still differs** (`qt-min-cgroup`) |
| 292 | **a case of a later comment still differs** (`sx-load`, `sx-load2`) |
| 298 | **a case of a later comment still differs** (`sc-expr2`, `sc-min-srverr`, `sc-expr1`) |
| 307 | fixed for the rows tested; **the hint of `trace --run` and `plan --workflow-run` is still that of `lci logs`** (our comment of 2026-12-14) |
| 319 | by design (documented gap); **a called job with the grant of the caller gets no warning** (our comment) |
| 329 | **a case of a later comment still differs** (`sm-probe1`) |
| 356 | **a case of a later comment still differs** (`ra-mfile`) |
| 363 | **a case of a later comment still differs** (`sf-min-archcase`, `rv-min-javaarch`) |
| 372 | fixed (gap `vars:`); **reads in a called workflow input default, `defaults.run.shell`** (our comment) |
| 373 | **a `runs-on` with no label at all still runs** (our comment) |
| 380 | **`GITHUB_WORKSPACE` stays the path through the link** (our comment) |
| 406 | **a case of a later comment still differs** (`su-min-neg0`, `su-g2`) |
| 414 | **after `actions/checkout` the values of its post step** (our comment) |
| 443 | fixed for the inputs of the issue; **`problem-matcher` / `verify-signature` left** (our comment of 2026-12-23) |
| 500 | **a `PWD` that the workflow sets is still dropped** (our comments; seen again in `nq-xenv`) |
| 519 | **the largest double prints `Infinity` on GitHub** (our comment; seen again in `nq-xcall`) |
| 537 | **a case of a later comment still differs** (`sq-min-actref`, `sq-mov1`, `sq-mov2`) |
| 551 | fixed for `env:` and `with:`; **`include` entries and call `with:`** (our comment) |
| 574 | **`continue-on-error` form, required secret with `inherit`** (our comments) |
| 594 | **a case of a later comment still differs** (`ss-mx`, `qo-min-srvjson`, `sc-min-bighex`) |
| 606 | **a case of a later comment still differs** (`sc-load4`, `sc-typed1`, `sc-min-hexfloat`) |
| 626 | **a case of a later comment still differs** (`qy-evnel`) |
| 629 | **a case of a later comment still differs** (`sp-min-envkeys`, `sp-env`) |
| 632 | fixed for a held file; **`GITHUB_PATH` replaced by a directory** (our comments on #243) |
| 639 | **a wrong type found at plan time stops the whole run** (our comment, #1044) |

## Neighbour pass

By class of fix and not one by one: 10 groups, about 73 fixes (fewer than the 80 that were asked). The column "fixes" is by issue title.

| neighbours | fixture | GitHub run | fixes | differences |
|---|---|---|---|---|
| Posts of node actions: 22 `post-if` forms, `pre`, `pre-if`, failing main and post, order in nested composites, local and remote | nq-xpost, nq-xrem | 51417659444, 51420586014 | 198, 199, 299, 385, 386, 387, 466, 640, 641 | only nq1 |
| Runner variables in step, job and composite `env:` and `GITHUB_ENV`; `NODE_OPTIONS`; `GITHUB_PATH` order, duplicates, CRLF, relative; shells, signals, exit codes | nq-xenv | 51417665430 | 58, 72, 88, 124, 165, 330, 431, 432, 500 | known (#58, #500) |
| 41 missing context properties, job outputs, status functions in 29 job `if:` forms | nq-xctx | 51417679143 | 94, 207, 311, 413, 463 | known (#207, ADR 0085) |
| 240 masked forms, 36 `hashFiles` patterns, 8 kinds of `continue-on-error`, step names | nq-xmisc | 51417683046 | 32, 84, 106, 174, 202, 204, 240, 274, 276, 277, 278, 280, 391 | step names (low, below) |
| `needs` graph with 8 results and 14 `if:` forms, two levels of calls, call input types and outputs | nq-xcall | sha ff137fee8f (9 runs) | 66, 110, 245, 246, 392, 393 | known (#519) |
| Composite scopes: inputs, env layers, outputs, status functions, shims inside, local and remote | nq-xcomp, nq-xrem | 51419487974, 51420585959 | 33, 63, 64, 217, 233, 249, 297, 300, 405 | known (#960) |
| 30 encodings and odd texts in `GITHUB_ENV`, `GITHUB_OUTPUT`, `GITHUB_STATE`; 29 `if:` forms; stop-commands and masks over composite steps; 19 `add-mask` forms | nq-xfcmd | 51420030836 | 97, 122, 123, 234, 236, 462, 620 | none |
| fail-fast cancel, job and step time limits with traps, composites, posts and dependents (26 jobs) | nq-xstop | 51420030268 | 83, 215, 216, 336, 533 | none |
| 94 forms of `branches` and `branches-ignore` patterns | nq-xf.b1 | sha fc64d9e16e (66 runs) | 47, 255, 256, 257, 258 | none |
| 74 `path:` forms of upload-artifact | nq-xglob | 51421226506 | 155, 263, 264, 265, 460 | known (#953) |

## Notes, not filed

- `name: ''` or a name expression that gives '' with `run:` or `uses:`: GitHub shows `run` / `Post run`.
- actions/cache restore on a miss sets an empty output `cache-matched-key` (main only; visible only in `toJSON(steps.<id>.outputs)`).
- A flag that takes any text takes `--json` as its value (`--job --json`): the error is then text, not JSON.
- `github.actor` is empty without a token (ADR 0085).

## Not verified

- #45, #161, #218, #220, #222, #273, #290, #471, #499, #535, #642: reason in the table.
- The comment cases of #69 and #191. The text of annotations (#99).
- nq1 with an action that lci shims (for example the post of actions/cache) inside the composite action.
- `pwsh` steps in all fixtures.

## Table

"comment" is the date of the last comments after the issue was closed. "earlier" names earlier sweeps whose notes name the issue, with their build; it does not say that the sweep ran the fixture. Issues without a sweep there were only in the PG sweep of all fixtures, or in none.

| # | title | fixture | platform | comment | earlier | result on e0abca6 |
|---|---|---|---|---|---|---|
| 2 | Phase 0: Research, architecture, ADRs, repo setup | - | - | 2026-11-21 | - | left out: build phase of lci |
| 3 | Phase 1: CLI skeleton and output contract | - | - | 2026-11-21 | - | left out: build phase of lci |
| 4 | Phase 2: Workflow model, plan and list | - | - | 2026-11-21 | - | left out: build phase of lci |
| 5 | Phase 3: Host executor | - | - | 2026-11-21 | - | left out: build phase of lci |
| 6 | Phase 4: Action shims and composite actions | - | - | 2026-11-21 | - | left out: build phase of lci |
| 7 | Phase 5: GitHub integration: post, push, status, hook, init | - | - | 2026-11-22 | - | left out: build phase of lci |
| 8 | Phase 6: Agent experience and E2E tests | - | - | 2026-11-22 | - | left out: build phase of lci |
| 9 | Phase 7: Remote execution over SSH | - | - | - | - | left out: build phase of lci |
| 10 | Phase 8: Local build, install and 0.1.0 tag | - | - | 2026-11-22 | - | left out: build phase of lci |
| 11 | Phase 9: Hardening and dogfood | - | - | 2026-11-22 | - | left out: build phase of lci |
| 32 | ::add-mask:: does not mask the URL-, JSON- or base64-encoded forms of a value | c-min-mask-encoded | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 33 | github.action of a local action is __run_N (not __self), and steps inside a composite get the inner  | c-min-action-composite-id, c-min-action-local | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 34 | strategy.max-parallel is 0 when max-parallel is not set (GitHub: number of legs) | c-min-max-parallel | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 35 | Job defaults.run is merged key by key with workflow defaults.run; GitHub ignores the workflow defaul | c-min-defaults-merge | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 36 | Outputs of a failed reusable-workflow call are lost, and the call job is reported skipped (skip:if-f | c-min-failed-outputs, vh-min-callout | Linux | 2026-12-09, 2026-12-23 | TP 4b225af1 | fixed; **a case of a later comment still differs** (`vh-min-callout`, `pi-min-skipout`) |
| 37 | Called job under a caller matrix is named 'call / inner (os)'; GitHub names it 'call (os) / inner' | c-min-failed-outputs, wa-min-stratwith | Linux | 2026-12-09 | TM 4b225af1, TP 4b225af1 | **partly fixed**: `nq_c37.md` |
| 38 | Matrix values that are objects or arrays appear as JSON in job names | c-min-matrix-object-name | Linux | - | TP 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 39 | A matrix job skipped because a needed job failed is reported per leg; GitHub reports one unexpanded  | c-min-skipped-matrix-name | Linux | - | TP 4b225af1, UH | fixed; fixture matches GitHub |
| 40 | setup-go@v5 go-version-file installs the toolchain line version; GitHub v5 installs the go line vers | a-min-gotoolchain-v5 | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 41 | setup-uv: cache-hit is false with enable-cache: false, and UV_CACHE_DIR is never set | a-min-uv-cache | Linux | - | TP 4b225af1, TQ 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 42 | setup-java output distribution is the input value; GitHub gives the distribution name (Temurin-Hotsp | b-min-java-dist | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 43 | setup-java@v4 accepts .sdkmanrc and asdf build suffixes in java-version-file; v4 on GitHub rejects t | b-min-java-v4-files | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 44 | Remote action cache entry with an empty .lci-fetched marker counts as intact, so a crash breaks the  | b-min-remote-cache | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 45 | corepack enable (or npm install -g) in a step writes into the shared lci tool cache; later runs and  | b-min-corepack-leak | Linux | - | TM 4b225af1, TN 4b225af1, TP 4b225af1 | not verified: the host `node` folder already has pnpm and yarn; a test of `corepack enable` would write into it |
| 46 | ! patterns in branches-ignore and paths-ignore are literal globs; GitHub applies them as re-includes | e-min-ignore-neg | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 47 | A branches filter with only ! patterns runs the workflow; GitHub never runs it | e-min-only-neg | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 48 | on: create workflows do not run for a push that creates the branch | e-min-create | Linux | - | TP 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 49 | One invalid workflow file stops the whole lci run; GitHub still runs the other workflows | e-min-invalid-other, qy-trim | Linux | 2026-12-15 | TO 4b225af1, TP 4b225af1, UB d3dfd14b | fixed; **a case of a later comment still differs** (`qy-trim`, `qy-min-needsunknown`) |
| 50 | setup-node/python/uv shims apply newer-major rules to older majors (devEngines, plain version files, | f-min-node-devengines, f-min-py-v5-files | Linux | 2026-12-09, 2026-12-09 | TO 4b225af1, TP 4b225af1 | fixed; the forms that GitHub refuses now give a warning and the gap `version-mismatch` (ADR 0041) |
| 51 | setup-node fails for a package.json that is valid JSON but not an object; setup-node reads it as a p | f-min-node-json-number | Linux | 2026-12-09 | TP 4b225af1, UB d3dfd14b, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 52 | Windows: $env:pythonLocation\python.exe does not exist after setup-python, and python3 is not found | f-min-py-location | Windows | - | TP 4b225af1, XC 5b2d0a9 | left out: Windows or WSL only |
| 53 | setup-go fails when go-version-file has no go line; setup-go warns and uses the go on PATH | f-min-go-no-go-line | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 54 | A second setup-python step changes the interpreter behind the first step's python-path output (one s | f-min-py-twice | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 55 | An unreadable setup-* version request (not-a-version, 3.12.x.1) passes with only a note, even with - | f-min-unreadable-version, yn-min-java | Linux | 2026-12-09, 2026-12-23 | TP 4b225af1, TS be10d2c9 | fixed for the gap (ADR 0041); **`java-package:` is still only a note** (our comment of 2026-12-23) |
| 56 | setup-java version output has no build part; GitHub gives e.g. 21.0.13+2 | f-min-java-version-build | Linux | - | TP 4b225af1 | fixed; the host JDK has one more number |
| 57 | setup-python cache: pip with no pip cache dir: GitHub fails the job in the post step; lci passes | f-min-py-pipcache-post | Linux | - | TP 4b225af1, TQ 4b225af1, XC 5b2d0a9 | fixed; the host Python has no pip cache here |
| 58 | GITHUB_HEAD_REF and GITHUB_BASE_REF are unset on push; GitHub sets them to empty (set -u scripts fai | d-min-headref-unset, sn-min-rtvars | Linux | 2026-12-14, 2026-12-23 | TP 4b225af1 | fixed for the two names; the rest needs `pwsh`; **`GITHUB_RETENTION_DAYS`, `ACTIONS_ORCHESTRATION_ID` unset** (our comment) |
| 59 | ${{ github.env }} / ${{ github.path }} in a step env: give the file paths; GitHub leaves them empty  | d-min-envctx, yz-min-ctxloc | Linux | 2026-12-09, 2026-12-14 | TP 4b225af1, UB d3dfd14b | **partly fixed**: `nq_c59.md` |
| 60 | Negative zero: fromJSON('-0') and YAML scalars -0 / -0.0 print -0; GitHub prints 0 | d-min-negzero, d-min-yaml-negzero, rn-negz | Linux | 2026-12-14 | TP 4b225af1, XC 5b2d0a9 | fixed; **a case of a later comment still differs** (`rn-negz`) |
| 61 | Run-step stdin is the null device; on Windows isatty(NUL) is true, so sys.stdin.isatty() differs fro | d-min-stdin | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 62 | node20 actions run on Node 20; GitHub runners now force them onto Node 24 | i-min-node20 | Linux | 2026-12-15 | TO 4b225af1, TP 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 63 | GITHUB_ACTION_PATH / github.action_path of a local action is cleaned; GitHub keeps the ./ segment as | i-min-action-path | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 64 | A node action called inside a composite action gets no GITHUB_ACTION_PATH; GitHub gives it the compo | i-min-node-in-composite-ap, so-js2 | Linux | 2026-12-09, 2026-12-14 | TP 4b225af1 | fixed; **the post of a repository node action in a local composite has no `GITHUB_ACTION_PATH`** (our comment of 2026-12-14) |
| 65 | Object filter X.* order: needs.* is random, inputs/env/matrix/step outputs are sorted; GitHub uses d | i-min-needs-star-order, sb-min-ord2 | Linux | 2026-12-14, 2026-12-15 | TP 4b225af1, XC 5b2d0a9 | fixed; **a case of a later comment still differs** (`sb-min-ord2`, `xz-sites2`, `su-r-xz-sites2`) |
| 66 | A reusable-workflow call skipped by its own if: false still lists the called workflow's jobs | i-min-skipped-call | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 67 | actions/checkout ref output is the SHA when ref: is a commit SHA; GitHub gives an empty ref | g-min-co-ref-sha-iso, g-min-co-ref-sha | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 68 | --hosted does not set ImageOS and ImageVersion | g-min-hosted-imageos | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 69 | Fresh checkout (--isolate/--hosted) git config differs from actions/checkout: local core.autocrlf=fa | g-min-co-config, rt-co2-iso | Linux | 2026-12-14 | TN 4b225af1, TP 4b225af1, XC 5b2d0a9 | fixed; the case of our comment was not tested again (time limit) |
| 70 | Reusable call with: a literal string expression into a number/boolean input passes; GitHub rejects t | i-min-call-strnum, i-min-call-strbool, sc-min-callin | Linux | 2026-12-14, 2026-12-14 | TP 4b225af1 | fixed; **a case of a later comment still differs** (`sc-min-callin`, `sv-lit`, `sv-dflt`) |
| 71 | A called job under a caller matrix gets the caller's strategy context (job-total, fail-fast) and mat | i-reuse-callmatrix2, se-callc | Linux | 2026-12-14, 2026-12-14 | TP 4b225af1 | **partly fixed**: `nq_c71.md` |
| 72 | Step exit codes: a signal gives -1 (GitHub 128+N), and Windows negative codes are unsigned (42949672 | h-min-signal-exit, h-min-win-negexit | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 73 | Linux: a background process that leaves the step's process group (setsid) outlives the job and the w | h-min-setsid-leak | Linux | - | TP 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 74 | Windows: background processes from start /b, start or Start-Process -NoNewWindow live until the leg  | h-min-startb | Windows | - | TP 4b225af1 | left out: Windows or WSL only |
| 75 | lci run --pr &lt;n> on the up-to-date head branch: every actions/checkout fails (workspace HEAD is not  | - | Linux | - | TP 4b225af1 | fixed; by hand with an event file (on the head branch, on the merge commit, `--isolate`) |
| 76 | --pr replay: github.event.after (and before) are empty for the synchronize payload | - | Linux | - | TP 4b225af1 | fixed; by hand with an event file: `before` and `after` are set |
| 77 | PR replay: actions/checkout with ref: ${{ github.head_ref }} silently keeps the merge-commit tree | - | Linux | - | TP 4b225af1 | fixed (gap `action:actions/checkout` and a notice) |
| 78 | Matrix include/exclude compare values exactly; GitHub ignores case and converts types ('alpha' = 'Al | j-min-mx-loose2, j-min-mx-loose-match, ss-mx | Linux | 2026-12-14 | TP 4b225af1 | fixed; **a case of a later comment still differs** (`ss-mx`) |
| 79 | exclude that removes every matrix combination skips the job; GitHub runs it once with an empty matri | j-min-mx-allexcluded | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 80 | Matrix job names: fromJSON include keys sorted (GitHub keeps JSON order); empty/null values add ', ' | j-min-mx-empty-name, j-min-mx-dyn-include-order | Linux | - | TP 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 81 | fromJSON rejects text GitHub's Newtonsoft reader accepts: NaN, Infinity, 1e400, comments, unquoted k | j-min-fromjson-lenient, sc-expr2 | Linux | 2026-12-23, 2026-12-23 | TP 4b225af1, XC 5b2d0a9 | fixed; **a case of a later comment still differs** (`sc-expr2`, `sc-min-srvjson`) |
| 82 | Expression number literals: .5, 5., 1e+3, 007, 0o17, +1 make the workflow invalid; -0x10 is accepted | j-min-lit-hexneg, j-min-num-literals | Linux | - | TP 4b225af1, TS be10d2c9, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 83 | Fractional job timeout-minutes is used as is; GitHub truncates to whole minutes (0.4 = no 24 s limit | j-min-job-timeout-frac | Linux | - | TP 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 84 | Non-boolean job continue-on-error fails only its own legs; GitHub fails the whole job before any leg | j-min-coe-nonbool | Linux | - | TP 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 85 | upload-artifact@v4 fails when another job of the run uploaded the same name; GitHub accepts it (409  | l-min-art-samename | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 86 | actions/cache matches keys and restore-key prefixes without case; GitHub's cache service is case-sen | l-min-cache-keycase-save, l-min-cache-keycase | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 87 | actions/cache enableCrossOsArchive is ignored: on Windows an entry saved with the other flag value s | l-min-cache-crossos | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 88 | Shell names with upper-case letters (PWSH, CMD, Bash) are lower-cased; GitHub skips the fix-ups on W | n-min-shellcase | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 89 | Empty working-directory expression falls back to defaults.run.working-directory; GitHub runs the ste | n-min-wd-empty | Linux | 2026-12-09 | TP 4b225af1 | **partly fixed**: `nq_c89.md` |
| 90 | Windows: working-directory '\' or '/' (rooted, no drive) runs in the workspace; GitHub does not | n-min-wd-root | Windows | - | TP 4b225af1 | left out: Windows or WSL only |
| 91 | Windows: custom shell template 'bash -c ". {0}"' gets a forward-slash script path; GitHub passes bac | n-min-wd-root | Windows | - | TP 4b225af1 | left out: Windows or WSL only |
| 92 | Expression index wildcard [*] makes the workflow invalid; GitHub accepts it as the .* filter | m-min-idxwild | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 93 | toJSON writes U+0085 (NEL) raw; GitHub escapes it as \^E (low) | m-min-tojson-esc | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 94 | job context lacks workflow_ref/workflow_sha/workflow_repository/workflow_file_path/check_run_id (job | m-min-jobctx, sq-calls2 | Linux | 2026-12-14 | TP 4b225af1 | fixed; `repository_visibility` is an identity field (ADR 0085); **values of a REMOTE called workflow are empty** (our comment) |
| 95 | matrix context is {} in a job without a matrix; GitHub gives null (matrix && x, !matrix, matrix == n | m-min-matrixnull | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 96 | Problem matchers (::add-matcher::) are ignored: no annotations from custom matchers or from setup-py | o-min-matcher | Linux | - | TP 4b225af1, UH | fixed; fixture matches GitHub |
| 97 | Refused ::stop-commands:: token (empty or pause-logging): GitHub drops the rest of the step's output | o-min-stop-empty | Linux | - | TP 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 98 | Annotation commands with an empty or blank message make empty annotations; GitHub makes none (low) | o-min-empty-annot | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 99 | Runner-made annotations missing: command errors, set-output/save-state deprecation, set-env disabled | o-min-cmd-annot, so-js2 | Linux | 2026-12-23, 2026-12-23 | TP 4b225af1, UO 4e2d132b | fixed; text of annotations was not compared in this pass |
| 100 | A job output that fails to evaluate drops only that output; GitHub drops all outputs of the job | p-min-outerr | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 101 | Job concurrency groups that differ only in case share one group in lci; on GitHub (job groups, one r | p-min-conc-wait, p-min-conc-case | Linux | - | TP 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 102 | Job timeout-minutes: 0 fails the job ('not a positive number of minutes'); GitHub runs the job | p-min-tmo0 | Linux | - | TP 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 103 | A second YAML document in a workflow file makes lci reject it; GitHub runs the first document | r-min-seconddoc | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 104 | Null/empty/.inf scalars: if: ~ and if: '' rejected (GitHub: success()), timeout-minutes: .inf reject | r-min-ifnull, r-min-tmoinf, ul-min-empty | Linux | 2026-12-14, 2026-12-15 | TP 4b225af1, TS be10d2c9 | **partly fixed**: `nq_c104.md` |
| 105 | Expressions in step shell:, needs:, env/with/matrix keys and step id: are not evaluated (rejected or | r-min-exprshell, r-min-exprneeds, qy-envkey2 | Linux | 2026-12-15 | TP 4b225af1 | fixed; **a case of a later comment still differs** (`qy-envkey2`) |
| 106 | continue-on-error: yes / on / ${{ 'yes' }} runs (step silently false); GitHub rejects the workflow f | r-min-coe | Linux | 2026-12-09 | TP 4b225af1, TS be10d2c9 | fixed; fixture matches GitHub |
| 107 | YAML tags: !!int/!!float on plain scalars ignored (!!int 017 = '017', GitHub 17); custom tags and co | r-min-tags | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 108 | run: "" (empty script) is skipped as unsupported:invalid-step; GitHub runs it as a passing step (low | r-min-emptyrun | Linux | 2026-12-23 | TP 4b225af1 | fixed; fixture matches GitHub |
| 109 | workflow_dispatch number inputs become numbers in lci (n=0 is falsy, 007 -> 7); GitHub keeps the tex | q-min-dispatch | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 110 | workflow_dispatch empty/missing inputs: '' counts as given (GitHub uses the default), no-default inp | q-min-dispatch | Linux | 2026-12-14 | TP 4b225af1 | fixed; fixture matches GitHub |
| 111 | workflow_dispatch booleans: lci accepts True/FALSE (GitHub 422); unquoted string input defaults yes/ | q-min-dispatch | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 112 | on.repository_dispatch.types: ~ (null) makes lci reject the workflow; GitHub accepts it | q-rd-null | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 113 | repository_dispatch cannot be run or replayed (--event and --event-file refuse it) | q-rd-null | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 114 | setup-java writes no Maven settings.xml / toolchains.xml (server-id, settings-path, ...) and gives n | s-min-maven-settings | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 115 | Linux: steps start with SIGPIPE at the default action; GitHub runs them with SIGPIPE ignored (yes \|  | s-min-sigpipe | Linux | - | TP 4b225af1, UB d3dfd14b, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 116 | setup-python allow-prereleases rewrite (~X.Y.0-0): drops the free-threaded 't' request, and uv never | t-min-py-ft-prerel | Linux | - | TP 4b225af1, UH | fixed; fixture matches GitHub |
| 117 | setup-go@v5 go-version output is the installed version; GitHub reports the toolchain a workspace go. | t-min-go-output-switch | Linux | 2026-12-09 | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 118 | Push payload commits[].timestamp / head_commit.timestamp use the author date; GitHub uses the commit | u-min-ts | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 119 | Push payload commits list: new branch lists only HEAD (GitHub: all new commits + compare/&lt;first>^... | u-min-ff, u-min-force | Linux | - | TP 4b225af1 | fixed; new branch by hand (3 commits, compare URL) |
| 120 | --isolate: checkout fetch-depth: 0 gives no origin/main (or other remote branches) when the clone ha | u-min-iso-d0 | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 121 | --isolate: checkout@v4/v5 fetch-tags: true fetches every tag (v6 rule); on GitHub v4/v5 only drop -- | u-min-iso-ftags, yh-min-depth | Linux | 2026-12-09, 2026-12-09 | TO 4b225af1, TP 4b225af1 | fixed for v6; **v4 with `fetch-depth: 2` and tags: lci has none** (our comment) |
| 122 | File commands (GITHUB_OUTPUT/ENV/STATE) decoding: lci accepts BOM-less UTF-16 and odd bytes, strips  | w-min-badutf8, w-min-utf16, ui-sum1 | Linux | 2026-12-09 | TP 4b225af1, XC 5b2d0a9 | fixed; **a case of a later comment still differs** (`ui-sum1`) |
| 123 | A NUL in an output or GITHUB_ENV value: lci cannot start the step (and every later step); GitHub cut | w-min-nul-env | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 124 | GITHUB_PATH entry added again when PATH (from GITHUB_ENV) already starts with it; GitHub does not (c | w-min-prepend | Linux | - | TP 4b225af1, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 125 | workflow_run workflows: filter matched against the run name (run-name) and case-sensitively; GitHub  | x-min-wr | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 126 | workflow_run replay of a local workflow_run run (chain) uses the checked-out branch as head_branch;  | x-min-wr | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 127 | workflow_run replay github.event lacks fields: pull_requests null (GitHub []), no display_title/head | x-min-wr | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 128 | Every workflow that calls case() is refused at load (Unknown Function Call case); GitHub runs it | y-min-case | Linux | - | TP 4b225af1, UB d3dfd14b, XC 5b2d0a9 | fixed; fixture matches GitHub |
| 129 | Workflow validation gaps: non-boolean cancel-in-progress, models: write, environment deployment expr | y-keys, rc-min-deploy | Linux | 2026-12-09, 2026-12-14 | TP 4b225af1 | fixed; **a run-time `deployment` value that is not a boolean still runs** (our comment) |
| 130 | Local JavaScript action step without id gets no GITHUB_ACTION env var; GitHub sets __self, __self_2 | y-min-ghaction | Linux | 2026-12-09 | TP 4b225af1 | fixed; fixture matches GitHub |
| 131 | secrets: inherit skips the called workflow required-secret check: lci passes, GitHub fails the calle | y-keys | Linux | - | TP 4b225af1 | fixed; GitHub fails the called job, lci skips it and fails the call (status of the run is the same) |
| 132 | No debug mode: runner.debug / RUNNER_DEBUG never set, ACTIONS_STEP_DEBUG / ACTIONS_RUNNER_DEBUG igno | y-runenv | Linux | - | TP 4b225af1 | fixed; needs `--debug`-like settings, not a difference of the plain run |
| 133 | Nested format()/toJSON() calls take exponential time: depth 22 = 36 s, depth 48 never ends and ignor | v-xfn48 | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 134 | GitHub size limits not enforced: expression length 21000 / depth 50, workflow file 500 KB, evaluated | v-xlen21k, v-xdep52 | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 135 | A matrix over 256 legs stops the whole run at load time; GitHub fails only that job and runs the oth | v-mxinc257, v-mxadd257 | Linux | - | TP 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 136 | Reusable workflow depth off by one: caller + 10 called levels refused; GitHub allows 10 | v-call11, v-call12 | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 137 | Job outputs over 1,048,576 bytes pass; GitHub fails the job and drops its outputs | v-min-total, v-min-sizes | Linux | - | TP 4b225af1 | fixed; GitHub lost this job (cancelled) |
| 138 | upload-artifact: a 256-char name fails (file name too long); GitHub accepts 1-256 chars | v-names | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 141 | setup-go pre-release forms reversed: 1.21.0-rc.2 / 1.18.0-beta.2 not downloaded; 1.22rc1 passes (Git | za-min-prerelease | Linux | - | TN 4b225af1, TP 4b225af1 | fixed (gap `version-mismatch`) |
| 142 | setup-node: rc versions (19.0.0-rc.2) never downloaded (no download/rc); with mirror:, no actions/no | za-min-prerelease | Linux | 2026-12-09 | TP 4b225af1 | fixed (gap `version-mismatch`) |
| 143 | Git bash without launcher: a Git root with ucrt64 and a mingw64\bin gets MSYSTEM=MINGW64 and the min | zb-min-mixedgit | Windows | - | TP 4b225af1 | left out: Windows or WSL only |
| 144 | Windows steps inherit the host console code page (437); GitHub steps run with 65001, so pwsh garbles | zb-min-codepage | Windows | - | TP 4b225af1, XC 5b2d0a9 | left out: Windows or WSL only |
| 145 | --isolate: a reused slot keeps git state of the last run (assume-unchanged, index version 4, bisect, | zc-min-slot-git | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 146 | --isolate: checkout ref: &lt;branch> fails when the clone has only origin/&lt;branch>, also at the tested  | zc-min-co-remote-branch | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 147 | --isolate: checkout filter: blob:none ignored (no remote.origin.promisor / partialclonefilter) (low) | zc-min-co-filter, tl-sparse | Linux | 2026-12-14, 2026-12-14 | TO 4b225af1, TP 4b225af1 | fixed; **a case of a later comment still differs** (`tl-sparse`, `sf-co-min-shared`, `sf-co-min-iso`) |
| 148 | Remote action cache copy differs from the repository: CRLF on Windows (host core.autocrlf), .lci-fet | zd-min-crlf | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 149 | uses: owner/repo@refs/tags/&lt;t> / refs/heads/&lt;b> / tags/ / heads/ skipped (remote actions and shims); | zd-min-refs | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 150 | Unresolvable action ref on an if: false step: no gap, green run; GitHub fails the job in Set up job | zd-min-notfound | Linux | 2026-12-14, 2026-12-23 | TP 4b225af1 | fixed; fixture matches GitHub |
| 151 | setup-node cache: root lockfile found by stat: other letter case passes on Windows, a directory name | ze-min-node-lockroot | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 152 | setup-python cache: poetry passes when poetry is not installed; GitHub fails the step (Unable to loc | ze-min-py-poetry | Linux | - | TP 4b225af1 | fixed; poetry is installed on this host |
| 153 | actions/upload-artifact/merge@v4 has no shim: skipped (unknown action), a later download of the merg | zh-min-art-merge | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 154 | upload-artifact inputs: invalid retention-days/compression-level/if-no-files-found uploads nothing ( | zh-min-art-badinput | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 155 | upload-artifact and actions/cache accept . and .. path segments; GitHub refuses them (Relative pathi | zh-min-art-dotdot | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 156 | actions/cache/restore: cache-primary-key empty when the step fails (fail-on-cache-miss, comma in res | zh-min-cache-primary | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 157 | on.schedule validation differs: valid cron forms refused (spaces, tabs, ?, */60, ",0"), 1e1/0x10/1.5 | zf-min-cronspace | Linux | 2026-12-23 | TP 4b225af1 | fixed; fixture matches GitHub |
| 158 | on: validation refuses files GitHub accepts: event name case (Pull_Request), unknown/wrong-case acti | zf-min-types, qd-load | Linux | 2026-12-15 | TP 4b225af1 | fixed; **a case of a later comment still differs** (`qd-load`) |
| 159 | on: push: [main] / push: main / workflow_dispatch: [] accepted (GitHub refuses); branches: [] matche | zf-min-pushshape, sy-onforms | Linux | 2026-12-14 | TP 4b225af1 | fixed; **a case of a later comment still differs** (`sy-onforms`) |
| 160 | The schedule event cannot be run or planned (--event schedule refused) | zf-min-cronspace | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 161 | Remote JavaScript actions get no cache service: setup-deno cache lost between jobs, Swatinem/rust-ca | zi-min-toolkit-cache, zj-min-rust-cache | Linux | 2026-12-09 | TP 4b225af1 | not verified: the download host is refused here |
| 162 | Workflow validation: empty values pass in lci (concurrency '' / {} / {group: ''}, shell '', step id  | zk-min-concurrency, zk-min-usesempty, un-defs1 | Linux | 2026-12-09, 2026-12-14 | TP 4b225af1, TS be10d2c9 | **partly fixed**: `nq_c162.md` |
| 163 | Empty runs-on label or group is checked only for a job that runs (if: false skips it), and a literal | zk-min-runsonempty | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 164 | strategy.max-parallel 0, -1 or 1.5 makes lci refuse the workflow (and with #49 the whole repository) | zk-min-maxpar | Linux | - | TP 4b225af1 | fixed; fixture matches GitHub |
| 165 | A shell that is not a built-in name and has no {0} (perl, bogus) makes lci refuse the workflow at lo | zk-min-shellbogus, zk-min-shellperl | Linux | - | TP 4b225af1, UB d3dfd14b | fixed; GitHub shows the job as cancelled, both red |
| 166 | services: {s: redis:7} (image shorthand) makes lci refuse the workflow: cannot unmarshal !!str into  | zk-min-svcimage | Linux | - | TQ 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 167 | (low) Wrong-typed step key (env: [A=1], name: {a: b}, timeout-minutes: '5'): lci error says "Unknown | zk-bad | Linux | 2026-12-09, 2026-12-09 | TQ 4b225af1 | fixed; the file set stops at an unknown `needs:` (#1044) |
| 168 | paths on a forced push: lci diffs the old tip against the new tip; GitHub diffs from the merge base  | zl-force, zl-force2, we-amend | Linux | 2026-12-08 | TQ 4b225af1 | fixed; forced push by hand (merge base) |
| 169 | A root file or directory named HEAD (on Windows also head/) empties github.event.head_commit and mak | zl-min-headfile | Linux | - | TQ 4b225af1 | fixed; fixture matches GitHub |
| 170 | New branch pushed at a commit another remote branch already has: lci runs every paths-filtered workf | zl-newsame, zl-newsame-base | Linux | - | TQ 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 171 | paths patterns GitHub refuses ([!ab], non-ASCII in [..], [z-a], [], [\]c], unterminated [, c??, trai | zl-min-cls, zl-min-esc | Linux | - | TQ 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 172 | (low) New branch with two lines of new commits: lci paths diff base depends on commit dates; GitHub  | zl-newml, zl-newml2 | Linux | 2026-12-09 | TQ 4b225af1 | fixed; fixture matches GitHub |
| 173 | Reusable workflow call: secrets: {token: ${{ secrets.X }}} gives the called workflow an empty secret | zp-min-call-secret-map | Linux | - | TQ 4b225af1, UB d3dfd14b | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 174 | Secret masks are not trimmed: a padded secret, an indented line of a multi-line secret, or ::add-mas | zp-min-mask-trim | Linux | - | TQ 4b225af1 | fixed; fixture matches GitHub |
| 175 | Secrets that a reusable-workflow call passes (literal or expression) are not masked in the called jo | zp-min-call-secret-mask | Linux | - | TQ 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 176 | (low) A job output that equals a secret the job does not read is dropped by lci; GitHub passes it (l | zp-min-unref-secret | Linux | - | TQ 4b225af1 | fixed by design: lci masks every secret in every job (ADR 0033, ADR 0034), the output is kept |
| 177 | --event-file with a real pull_request payload: opened is refused (merge_commit_sha null), synchroniz | - | Linux | - | TQ 4b225af1 | fixed; by hand: both payload forms are refused with the command to run |
| 178 | A job skipped as skip:needs-unsupported gets no gap: after the unsupported (container/services) job' | zr-min-needsgap | Linux | - | TQ 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 179 | container, services and docker:// on a windows-latest job: GitHub always fails the job; lci lists an | zr-min-ctrwin | Windows | - | TQ 4b225af1, UB d3dfd14b | left out: Windows or WSL only |
| 180 | (low) Container or service image from the matrix: lci marks the whole job unsupported; GitHub runs t | zr-min-ctrmatrix | Linux | - | TQ 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 181 | setup-uv@v5 with python-version does not create and activate .venv (no VIRTUAL_ENV, venv not on PATH | zn-min-uv-v5-venv | Linux | - | TQ 4b225af1 | fixed; the second job sees the `.venv` of the first (shared workspace); alone it fails as on GitHub |
| 182 | Reusable workflow call: with: values that read inputs.* are evaluated again on the called scope (x-$ | zq-min-call-with-twice, zq-min-call-gjob, yb-min-gjob | Linux | 2026-12-14 | TQ 4b225af1, UB d3dfd14b | fixed; **a case of a later comment still differs** (`yb-min-gjob`) |
| 183 | Reusable workflow call: a run-time with: value of the wrong type ('7' into number, 'true' or null in | zq-min-call-typed-runtime, qv-min-calldef | Linux | 2026-12-15 | TQ 4b225af1 | fixed; **a case of a later comment still differs** (`qv-min-calldef`) |
| 184 | Reusable workflow call: a string input keeps the type of a non-string value (toJSON(inputs.s) is 7,  | zq-min-call-typed-runtime, sv-dflt | Linux | 2026-12-15, 2026-12-23 | TQ 4b225af1 | fixed; **a case of a later comment still differs** (`sv-dflt`, `qv-min-callneg0`) |
| 185 | --event-file takes any payload with a pull_request object as a pull_request event: a real pull_reque | - | Linux | - | TQ 4b225af1 | fixed; the review payload no longer runs `pull_request` workflows |
| 186 | Events release, create, delete, issues, issue_comment, label, milestone, pull_request_review cannot  | - | Linux | - | TQ 4b225af1 | fixed; 7 events run by hand; `release` asks for a tag |
| 187 | Leg cache key lacks the push range: a cached pass is reused after origin/&lt;branch> moves or is delete | zu-cache | Linux | 2026-12-23 | TQ 4b225af1 | fixed; by hand: a moved or deleted remote ref gives a new run |
| 188 | Leg cache: toJSON(github) is not seen as a read of github.run_attempt (or run_number/run_id); --reru | zu-cache | Linux | - | TQ 4b225af1 | fixed; by hand with `--rerun last` |
| 189 | os_policy strict: a job skipped as skip:os-mismatch (macOS, arm, self-hosted) is not a gap, so lci p | zs-min-strict-nogap, zs-min-covered | Linux | - | TQ 4b225af1 | fixed; fixture matches GitHub |
| 190 | runs-on: {group: nosuchgroup} runs on the host as a full match with no gap; GitHub fails the job (Re | zs-min-group, ue-drunodd | Linux | 2026-12-09 | TQ 4b225af1 | fixed; **a case of a later comment still differs** (`ue-drunodd`) |
| 191 | task_cache: a job that reads the commit through toJSON(github) or the checkout commit output reuses  | zw-min-taskwip, si-task | Linux | 2026-12-14 | TQ 4b225af1 | fixed; the case of our comment (`job.workflow_sha` in the task cache) was not tested again |
| 192 | Remote action cache: files an action changes in its own directory stay for later jobs and later runs | zw-astate | Linux | - | TN 4b225af1, TQ 4b225af1 | fixed; fixture matches GitHub |
| 193 | (low) Leg cache: a line-ending change (core.autocrlf, .git/info/attributes) changes the checked-out  | - | Linux | - | TQ 4b225af1 | fixed; by hand: the line-ending change gives a new run |
| 194 | All workflows of one lci run share one github.run_id: concurrency groups with ${{ github.head_ref \|\| | zv-min-runid | Linux | - | TQ 4b225af1 | fixed; fixture matches GitHub |
| 195 | Same concurrency group at workflow and job level: GitHub fails the job (deadlock detected); lci runs | zv-min-deadlock | Linux | - | TQ 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 196 | Reusable workflows: concurrency of the uses: caller job and of the called workflow is ignored (no de | zv-min-deadlock, zv-min-calledwf | Linux | 2026-12-09 | TQ 4b225af1 | fixed; **a case of a later comment still differs** (`zv-min-calledwf`) |
| 197 | (low) With the default --parallel 1, job-level concurrency groups never wait or cancel and lci gives | zv-min-par1 | Linux | - | TQ 4b225af1 | fixed; `--parallel 1` gives a note (by design) |
| 198 | JavaScript action pre hook (and its post) does not run for a step skipped by a plan-time if: (if: fa | zy-min-pre-skip | Linux | - | TQ 4b225af1 | fixed; only the order of the rows |
| 199 | Post steps run in reverse main-step order; GitHub uses reverse registration order (a pre hook regist | zy-min-post-order | Linux | - | TQ 4b225af1, TR 4b225af1 | fixed; fixture matches GitHub |
| 200 | (low) Posts of node actions inside a composite are separate "Post Run &lt;inner action>" steps; GitHub  | zy-min-comp-post | Linux | 2026-12-09 | TQ 4b225af1, UH | fixed; fixture matches GitHub |
| 201 | Artifacts are shared by all workflows of one lci run: workflow B downloads workflow A's artifacts (b | zz-min-artifact2 | Linux | - | TQ 4b225af1 | fixed; fixture matches GitHub |
| 202 | Default step names "Run &lt;script>" keep the raw ${{ }} text (also in failures[].step_name and lci log | xa-min-stepname-fail | Linux | 2026-12-14 | TQ 4b225af1, UH | fixed; fixture matches GitHub |
| 203 | Annotation caps: no 50-per-job cap and no 4096-char message cut; lci run --json keeps 50 for the who | xa-min-annot | Linux | 2026-12-23 | TQ 4b225af1 | fixed; fixture matches GitHub |
| 204 | (low) Name edge cases: empty/failing step name expression (GitHub "run" + warning), trailing spaces, | xa-min-stepname, xa-min-longname, xa-names | Linux | 2026-12-14, 2026-12-15 | TQ 4b225af1 | fixed; **long names are cut by bytes on GitHub, some empty step names** (our comments) |
| 205 | Reusable workflow: a called job that asks for more permissions than the caller job grants runs green | xb-min-perm, se-perm2 | Linux | 2026-12-14 | TQ 4b225af1 | fixed; **a case of a later comment still differs** (`se-perm2`) |
| 206 | Remote reusable workflow that GitHub refuses at startup (missing file, YAML error, unknown ref, shor | xb-min-refheads | Linux | 2026-12-14 | TQ 4b225af1 | fixed; fixture matches GitHub |
| 207 | (low) toJSON(github.&lt;unknown key>) and toJSON(job.&lt;unknown key>) give "" (also github.job_workflow_s | xb-min-tojson-missing, sn-min-rtvars | Linux | 2026-12-14, 2026-12-15 | TQ 4b225af1 | fixed; **`github.action_path` is `''`, not null** (`nq_c536.md`) |
| 208 | Linux: a step that reads /dev/tty (e.g. a sudo password prompt from an action) stops with SIGTTIN an | zx-min-devtty | Linux | - | TQ 4b225af1, UH | fixed; fixture matches GitHub |
| 209 | Steps write the user's global git config (~/.gitconfig) and it stays: tj-actions/changed-files leave | zx-min-gitglobal, rz-min-xdgwrite | Linux | 2026-12-15, 2026-12-23 | TQ 4b225af1 | by design (ADR 0139, ADR 0144); **`XDG_CONFIG_HOME` and `~/.gnupg`** in our comments |
| 210 | WSL with the repository on /mnt (drvfs): a 100644 script run as ./x.sh passes with no warning (GitHu | xe-min-noexec | Windows | - | TQ 4b225af1 | left out: Windows or WSL only |
| 211 | (low) Windows lci and WSL lci on one repository (/mnt) do not share concurrency groups: flock and Lo | xe-min-crosslock | Windows | - | TQ 4b225af1 | left out: Windows or WSL only |
| 212 | Expressions: comparison operators are right-associative and share one precedence level (1 &lt; 2 &lt; 3 is | xd-min-cmpchain | Linux | - | TQ 4b225af1 | fixed; fixture matches GitHub |
| 213 | Expressions: an operand that contains the text hashFiles (even in a string) skips lci's GitHub-compa | xd-min-hfoperand | Linux | - | TQ 4b225af1 | fixed; fixture matches GitHub |
| 214 | (low) Expressions: (X.*.name)[1] indexes the whole array (GitHub: per item, []); 0x100000000 and for | xd-min-parenfilter, xd-min-rtparse, qo-min-srvjson | Linux | 2026-12-15 | TQ 4b225af1 | fixed; **a case of a later comment still differs** (`qo-min-srvjson`) |
| 215 | A timeout or cancel kills the step at once (SIGKILL / TerminateJobObject); GitHub sends SIGINT/SIGTE | xf-min-cancel-signal | Linux | 2026-12-14 | TQ 4b225af1 | fixed; **a case of a later comment still differs** (`xf-min-cancel-signal`) |
| 216 | A job timeout or fail-fast cancels a running if: always() step; GitHub lets it finish (cleanup steps | xf-min-always-running | Linux | - | TQ 4b225af1 | fixed; fixture matches GitHub |
| 217 | (low) job.status inside a composite action stays success after the job timeout; GitHub gives cancell | xf-min-comp-jobstatus | Linux | - | TQ 4b225af1 | fixed; fixture matches GitHub |
| 218 | lci push -- origin HEAD:refs/heads/&lt;other> plans for the current branch, not the pushed ref: workflo | - | Linux | - | TQ 4b225af1 | not verified: needs `lci push` |
| 219 | skip_jobs (skip:config) is not a gap: a failing job listed in .lci.yml gives a green lci status with | - | Linux | - | TQ 4b225af1 | fixed; by hand: `status` has `guard.incomplete` |
| 220 | A tracked file changed and restored during lci push is not detected (tree checked only at start and  | - | Linux | 2026-12-23 | TQ 4b225af1 | not verified: needs `lci push` |
| 221 | A deleted tracked file with the skip-worktree flag (no sparse checkout) counts as a clean tree: lci  | - | Linux | - | TQ 4b225af1 | fixed; by hand: `guard.dirty_tree` |
| 222 | lci push -- origin &lt;branch>:&lt;dst> checks &lt;branch> == HEAD before the run but pushes it by name after | - | Linux | - | TQ 4b225af1 | not verified: needs `lci push` |
| 223 | (low) accept_skips is read from a .lci.yml that git ignores (.git/info/exclude): a gap is accepted w | - | Linux | - | TQ 4b225af1 | fixed; by hand: an ignored `.lci.yml` does not count |
| 224 | (design question) lci status of a run with --event workflow_dispatch looks like a push run: green fo | - | Linux | - | TQ 4b225af1 | fixed; `status` names the event run apart |
| 225 | (low) In a shallow clone every isolated leg fails at checkout, so every lci push fails (fails closed | - | Linux | - | TQ 4b225af1 | fixed; by hand in a clone with depth 1 (only the run, not `lci push`) |
| 226 | Matrix include/exclude match object and array values as patterns on GitHub (key subset, case-insensi | xi-min-mx-partial, qx-min-nullpat | Linux | 2026-12-15 | TQ 4b225af1 | fixed; **a case of a later comment still differs** (`qx-min-nullpat`) |
| 227 | An expression in a matrix sequence that gives an array is spliced into the sequence on GitHub; lci k | xi-min-mx-splice | Linux | - | TQ 4b225af1 | fixed; fixture matches GitHub |
| 228 | Include / Exclude / INCLUDE (not lowercase) are plain matrix keys on GitHub; lci takes them as the i | xi-min-mx-keyword | Linux | - | TQ 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 229 | (low) A fromJSON matrix with two keys that differ only in case: GitHub keeps the first value, lci ke | xi-min-mx-dupkey, xi-min-mx-emptyfilter | Linux | - | TQ 4b225af1 | fixed; one file of the set stops the run (#1044); alone it is right |
| 230 | A whole env: given as one expression (env: ${{ matrix.cfg }}) sets nothing at step and job level wit | xh-min-envexpr, xh-min-envexpr-wf | Linux | - | TQ 4b225af1 | fixed; fixture matches GitHub |
| 231 | Windows: a PATHEXT value in env: or GITHUB_ENV stops lci from finding the step shell (python, powers | xh-min-pathext | Windows | - | TQ 4b225af1 | left out: Windows or WSL only |
| 232 | Job defaults.run with ${{ env.X }} is evaluated again for each step (step env:, GITHUB_ENV); GitHub  | xh-min-dfltenv | Linux | - | TQ 4b225af1 | fixed; fixture matches GitHub |
| 233 | (low) Composite outputs.*.value sees GITHUB_ENV writes made inside the composite; GitHub uses the en | xh-min-compout | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 234 | ::stop-commands:: state carries into the next steps in lci; on GitHub every step starts with command | xj-min-stop-steps | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 235 | A job output that evaluates to an object or array: GitHub fails the job, lci passes and gives the JS | xj-min-jobobj | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 236 | A lone carriage return ends a line on GitHub but not in lci: commands after a progress bar are lost, | xj-min-cr | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 237 | Output written by a child after the step process exits: GitHub reads it for about 5 s, lci for 2 s ( | xj-min-late, xj-min-late3 | Linux | 2026-12-09 | TR 4b225af1 | fixed; fixture matches GitHub |
| 238 | (low) Command properties key==value: GitHub reads name==x as x, lci as =x | xj-min-propeq | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 239 | (low) Unicode case folding: lci treats Kelvin sign, long s, capital sharp s, Angstrom sign as k, s,  | xj-min-fold, sc-min-srvfold | Linux | 2026-12-14, 2026-12-14 | TR 4b225af1 | fixed; **a case of a later comment still differs** (`sc-min-srvfold`, `rd-gen1`) |
| 240 | (low) Adjacent mask matches: GitHub writes one ***, lci writes one *** per match | xj-min-maskadj | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 241 | (low) ::echo:: with a value other than on/off fails the step on GitHub; lci ignores it | xj-min-echo2, sb-echo2 | Linux | 2026-12-13 | TR 4b225af1, UO 4e2d132b | fixed; **a case of a later comment still differs** (`sb-echo2`) |
| 242 | (low, design) ::set-output (or any held command) longer than 1 MiB is dropped in lci; GitHub sets it | xj-min-bigcmd | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 243 | (low) GITHUB_STEP_SUMMARY replaced by a directory: lci fails the step, GitHub ignores it | xj-min-sumdir, wd-min-pathdir | Linux | 2026-12-09, 2026-12-14 | TR 4b225af1 | fixed; **a case of a later comment still differs** (`wd-min-pathdir`, `rs-min-pathdir`) |
| 244 | (low) Annotation line numbers above int32: GitHub drops the line property, lci keeps it | xj-min-annline, ww-cmds2 | Linux | 2026-12-09 | TR 4b225af1 | fixed; **a case of a later comment still differs** (`ww-cmds2`) |
| 245 | Job status functions stop at a reusable-workflow call: a failed or skipped job above the call is not | xk-min-callanc | Linux | - | TR 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 246 | With --parallel 2 or more, a job whose needs were all skipped at plan time starts before its other a | xk-min-earlyskip | Linux | - | TR 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 247 | An empty-string key in step with:, action.yml inputs: or a composite step with: passes in lci; GitHu | xl-min-emptykey, xl-min-emptykey2 | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 248 | (low) inputs context keys are lower-cased in toJSON(inputs); GitHub keeps the case of the with: key  | xl-min-inputcase | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 249 | (low) A composite output declared without value: is set to ""; GitHub leaves the key out | xl-min-outnoval | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 250 | (low) An absolute runs.main is joined under the action directory and the step fails; GitHub runs the | xl-min-absmain | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 251 | (low) runs.using is case-insensitive in lci; GitHub on Linux fails using: Node24 (node path built wi | xl-min-usingcase | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 252 | Linux: lci removes the CR of every CRLF in a run script; GitHub keeps it, so bash/sh steps that fail | xn-min-cr | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 253 | Windows: shell: cmd always runs the host %ComSpec% and never looks up cmd on PATH (GITHUB_PATH); Git | xn-min-shellpath | Windows | - | TR 4b225af1 | left out: Windows or WSL only |
| 254 | (design question) Windows: shell: bash / sh always run Git for Windows bash/sh (ADR 0009); GitHub ru | xn-min-shellpath | Windows | - | TR 4b225af1 | left out: Windows or WSL only |
| 255 | Filter patterns: **/ needs a / boundary in lci; on GitHub it does not (**/b1.txt matches r/xb1.txt,  | - | Linux | - | TR 4b225af1 | fixed; all 7 cases by hand; 94 neighbour files in `nq-xf.b1` match |
| 256 | A null filter value (branches: ~, paths: ~, tags: ~, ...) is refused by lci; GitHub reads it as no f | - | Linux | - | TR 4b225af1 | fixed; 11 files by hand |
| 257 | Filter patterns: \d, \D, \w, \x31 are regex escapes on GitHub; lci reads them as literal letters and | - | Linux | - | TR 4b225af1 | fixed; 5 cases by hand; neighbours in `nq-xf.b1` match |
| 258 | (low) A plain YAML number as a filter pattern (paths: [1.10], [0x10], [1e3], [010]) is changed to it | - | Linux | - | TR 4b225af1 | fixed; 4 cases by hand |
| 259 | (low) A push of more than 1000 commits: lci runs every path-filtered workflow; GitHub still applies  | - | Linux | - | TR 4b225af1 | fixed; by hand with 1001 commits |
| 260 | workflow_dispatch input defaults and choice options: GitHub reads plain scalars with YAML 1.1 rules  | xp-min-dispdef | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 261 | (low) A called workflow under a dispatched caller: GitHub inputs also holds the caller dispatch inpu | xp-min-callin, xp-min-callname | Linux | - | TR 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 262 | Artifact shims treat an explicit empty input as absent: name: '', include-hidden-files: '', overwrit | xo-min-emptyin | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 263 | upload-artifact: a trailing / in a path: line is dropped, so dir/*/ also uploads the files of dir, a | xo-min-trailsep | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 264 | upload-artifact: a path with an unmatched [ (t/a[b.txt) finds no files; GitHub uploads the file | xo-min-bracket | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 265 | upload-artifact on Linux: a backslash in path: is literal; GitHub reads it as an escape (t/sp\ ace.t | xo-min-bsesc | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 266 | actions/cache paths: a trailing / is dropped (t/*/ keeps files), an unmatched [ fails the save step, | xo-cachepath | Linux | - | TR 4b225af1 | fixed; on a miss lci also sets an empty `cache-matched-key` (noted below) |
| 267 | (low) Artifact names: Windows fails names with control characters and makes case-only different name | xo-min-namewin | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 268 | (low) upload-artifact on Windows: a literal path with a character NTFS refuses (\|, &lt;) fails the step | xo-min-bracket | Windows | - | TR 4b225af1 | left out: Windows or WSL only |
| 269 | (low) download-artifact pattern: with a POSIX class next to - (xo-[[:digit:]]*) fails on GitHub ("In | xo-min-dlposix2, xo-min-dlposix28 | Linux | - | TR 4b225af1 | fixed; the names differ by the OS part |
| 270 | (low) download-artifact pattern: 'xo-dl-!(alpha)*' downloads xo-dl-alpha-…; GitHub leaves it out | xo-min-dlposix, xo-min-dlposix8 | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 271 | --tag replay payload: base_ref is always null (GitHub: the branch whose head is the tag), compare is | qq-base | Linux | 2026-12-09, 2026-12-15 | TM 4b225af1, TR 4b225af1 | fixed for one commit (branch tip, middle, new commit); **a tag on several new commits still lists only the last one** (our comment of 2026-12-15) |
| 272 | (enhancement) github.token is empty and result.missing_secrets does not name it: docker/metadata-act | ug-lint2 | Linux | 2026-12-09, 2026-12-15 | TR 4b225af1, UB d3dfd14b | fixed for a direct read; **reads through an index, or in a called workflow, are still not named** (our comment) |
| 273 | Linux: hashFiles over an unreadable directory passes in lci (the directory is skipped); GitHub fails | xs-min-perm | Linux | - | TR 4b225af1 | not verified: root can read every directory here |
| 274 | hashFiles: a link (symlink or junction) in the literal path of a pattern is not followed: hashFiles( | xs-min-linkpfx | Linux | 2026-12-07 | TR 4b225af1 | fixed; fixture matches GitHub |
| 275 | Windows: hashFiles('--follow-symbolic-links', ...) fails with "The system cannot find the path speci | xs-min-linkpfx | Windows | - | TR 4b225af1 | left out: Windows or WSL only |
| 276 | hashFiles fails with "bad pattern" for patterns GitHub accepts: [!], [^], [!]]x, and on Linux a trai | xs-min-badclass | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 277 | (low) hashFiles does not expand a leading ~: hashFiles('~/a.txt') hashes the workspace directory ~;  | xs-min-tilde | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 278 | (low) hashFiles **/ (and !**/) at the workspace root leaves out root-level files; GitHub includes th | xs-min-rootdir | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 279 | (low) hashFiles ? and [...] match one UTF-16 unit on GitHub; lci matches one code point (names with  | xs-min-astral | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 280 | (low) hashFiles pattern text edge cases: trim set (U+FEFF, U+0085), lone CR, NUL; disguised ./.. seg | xs-min-trim, xs-min-dots | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 281 | A null mapping key (env: {NULL: v}, ~, null; matrix key ~) is dropped by lci and the run passes; Git | xr-min-typedkeys2, xr-min-typedkeys | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 282 | Plain mapping keys are not typed: env/outputs/with:/action.yml input keys 0x1F, 1.50, TRUE, 0o10 kee | xr-min-typedkeys, xr-min-typedkeys2 | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 283 | An alias of a matrix scalar or of a mapping key keeps its source text: X: *n with &n 0x10 is 0x10 in | xr-min-aliascanon | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 284 | (low) Plain scalars -0x10, +0x10, 0X10, 0O17, -0o17, +0o17 are strings in lci; GitHub refuses the fi | xr-min-signedhex | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 285 | (low) A workflow file that is not valid UTF-8 is refused by lci; GitHub reads it as Windows-1252 and | xr-min-cp1252 | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 286 | (low) lci refuses every &lt;&lt; key; GitHub reads &lt;&lt; as a plain key in env and matrix and runs the file | xr-min-mergekey | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; key order (ADR 0117) |
| 287 | Windows: --isolate checkout with lfs: false (the default) smudges LFS pointer files to real content  | - | Windows | - | TR 4b225af1 | left out: Windows or WSL only |
| 288 | Linux: a workflow file that is a symlink runs in lci, and a dangling one is dropped silently; GitHub | - | Linux | - | TR 4b225af1 | fixed; link and dangling link by hand |
| 289 | (low) Windows: workflows under .github/Workflows/ (other case) run in lci; GitHub ignores them | - | Windows | - | TR 4b225af1 | left out: Windows or WSL only |
| 290 | setup-node cache: yarn/pnpm runs the package-manager probe in the workspace root, not in the cache-d | xt-min-node-pm-subdir | Linux | - | TR 4b225af1 | not verified: the yarn download host is refused here |
| 291 | A concurrency group that evaluates to null, an object, or 400+ characters: GitHub fails the run; lci | xv-min-concgroup, qt-min-cgroup | Linux | 2026-12-15 | TR 4b225af1, UB d3dfd14b | fixed; **a case of a later comment still differs** (`qt-min-cgroup`) |
| 292 | lci never evaluates run-name: a run-name that fails to evaluate (array/object result, function error | xv-min-runname, sx-load | Linux | 2026-12-14 | TR 4b225af1, UB d3dfd14b | fixed; **a case of a later comment still differs** (`sx-load`, `sx-load2`) |
| 293 | Literal expressions of the wrong value or type (timeout-minutes: ${{ '5' }}, cancel-timeout-minutes, | xv-min-litexpr | Linux | 2026-12-09 | TR 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 294 | A literal expression as the level of a newer permission scope (drives: ${{ 'read' }}) makes lci refu | xv-min-permexpr | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 295 | concurrency.queue (max, single, any case, literal expression) makes lci refuse the file; GitHub acce | xv-min-concqueue | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 296 | (low) An environment name over 255 characters: GitHub fails the job ("Unable to create environment") | xv-min-envlen | Linux | - | TR 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 297 | continue-on-error: ${{ steps.&lt;id>... }} on a step that uses a composite action reads the job steps;  | xw-min-compcoe | Linux | - | TR 4b225af1 | fixed; key order (ADR 0117) |
| 298 | A step or job if: that lci evaluates at plan time and that fails (fromJSON('x') == 1) stops the whol | xw-min-iferr, xw-min-iferrjob, sc-expr2 | Linux | 2026-12-14, 2026-12-14 | TR 4b225af1, UB d3dfd14b | fixed; **a case of a later comment still differs** (`sc-expr2`, `sc-min-srverr`, `sc-expr1`) |
| 299 | Post steps of node actions: with:/env: see a stale job.status when the last main step failed; inside | xw-min-comppost | Linux | - | TR 4b225af1 | fixed; fixture matches GitHub |
| 300 | (low) An if: that fails to evaluate inside a composite action fails only that inner step; GitHub sto | xw-min-comperr | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 301 | status, post and push in a bare repository exit 10 with internal.error ("a bug in lci"); init there  | - | Linux | - | TO 4b225af1 | fixed for `status`, `init`, `run` by hand; `post` and `push` not run |
| 302 | A step whose shell cannot be resolved (LCI_BASH missing, bash/pwsh not found) fails with failures[]. | - | Linux | - | TO 4b225af1 | fixed for `pwsh` (`env.tool_missing`); a missing `LCI_BASH` runs with another shell, see issues-nm.json nm2 |
| 303 | plan/run --pr, --workflow-run exit 3 or 5, but help --json lists only [0,2,10,130] / [0,1,2,4,10,130 | - | Linux | - | TO 4b225af1 | fixed; codes 3 and 5 are in the list |
| 304 | (low) A failed run --json is not "within 4096 bytes": result.jobs[].legs is never cut, and all other | - | Linux | - | TO 4b225af1 | fixed; 72 failed legs: 5 failures and `failures_omitted` |
| 305 | (low) A parse error is printed as text when --json is the value of the flag before it, or --json=&lt;no | - | Linux | - | TO 4b225af1 | fixed for the rows of the issue; for a flag that takes any text (`--job --json`, `--workflow --json`, `--rerun --json`, `--secret --json`) the error is still text (noted below) |
| 306 | (low) guard.incomplete error.details.gaps is a number from run --require-parity, a list of ids from  | - | Linux | - | TO 4b225af1 | fixed; list of ids |
| 307 | (low) Error hints that do not fit the flag that failed | - | Linux | 2026-12-14 | TO 4b225af1 | fixed for the rows tested; **the hint of `trace --run` and `plan --workflow-run` is still that of `lci logs`** (our comment of 2026-12-14) |
| 308 | stdout and stderr share one pipe: a partial line on one stream joins a workflow command on the other | xy-min-sharedpipe | Linux | - | TO 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 309 | A byte order mark at the start of a step's stdout/stderr is kept raw; GitHub drops a UTF-8 BOM and d | xy-min-streambom | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 310 | (low) Invalid UTF-8 in stdout workflow commands stays raw; GitHub replaces it with U+FFFD (set-outpu | xy-min-badutf8-cmd | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 311 | Object filters on steps/needs entries: steps.*.outputs.* and needs.*.outputs.* give objects, steps.&lt; | xz-min-ctxfilter, xz-min-flatten | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 312 | fromJSON accepts JSON nested deeper than 64 levels; GitHub fails with "The reader's MaxDepth of 64 h | xz-min-jsondepth | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 313 | (low) fromJSON with an exact duplicate key and a case-variant key: {"a":1,"A":2,"a":3} gives a=3 in  | xz-min-dupkeys | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 314 | (low) fromJSON integers above the 64-bit range: GitHub truncates toward zero when it makes a double; | xz-min-bigint | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 315 | Expressions that GitHub evaluates on the server (job if:, job name:, strategy.matrix, job continue-o | xz-min-servertojson | Linux | 2026-12-14 | TO 4b225af1 | fixed; fixture matches GitHub |
| 316 | (low) github.workflow / GITHUB_WORKFLOW keep blanks around the workflow name, and a non-string name  | ya-min-wfname | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 317 | Reusable call: a required: true input that also has a default: can be omitted in lci; GitHub refuses | yb-min-reqdef | Linux | 2026-12-09 | TO 4b225af1, UB d3dfd14b | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 318 | Malformed local uses: of a reusable workflow (./x.yml@ref, no ./, //, .YML, outside .github/workflow | yb-min-baduses | Linux | 2026-12-09 | TO 4b225af1, UB d3dfd14b | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 319 | permissions: id-token: write gives no ACTIONS_ID_TOKEN_REQUEST_URL/TOKEN and lci reports no gap; OID | yd-min-oidc, rq-min-oidccall | Linux | 2026-12-14, 2026-12-15 | TO 4b225af1 | by design (documented gap); **a called job with the grant of the caller gets no warning** (our comment) |
| 320 | (contract gap, ADR 0010) Shimmed actions ignore the ref: deprecated actions/cache@v1/@v2/@v3.3.2/@v4 | yc-min-oldref, sd-nodeold | Linux | 2026-12-09, 2026-12-13 | TO 4b225af1 | by design (gap `invalid-step`) |
| 321 | actions/cache: a main step that fails (fail-on-cache-miss) under continue-on-error registers no post | yc-min-post-coe | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 322 | actions/cache post step saves the path: of the main step; GitHub evaluates with: again for the post  | yc-min-post-path | Linux | 2026-12-15 | TO 4b225af1 | fixed; fixture matches GitHub |
| 323 | actions/cache/save with an empty key or path fails the step; GitHub only warns and passes | yc-min-save-empty | Linux | - | TO 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 324 | actions/cache path lines: # lines are comments and !! is a double negation in @actions/glob; lci sav | yc-min-pathlines | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 325 | (low) actions/cache restore on Linux does not keep directory modes: a 700 directory comes back 755 | yc-min-dirmode2, yc-min-dirmode | Linux | - | TO 4b225af1 | fixed; umask of root |
| 326 | (low) actions/cache: a key of at most 512 UTF-16 units but more than 512 UTF-8 bytes saves and resto | yc-min-keybytes | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 327 | actions/cache ~ with a job-level HOME: (a) Windows reads HOME (GitHub: USERPROFILE); (b) an entry sa | yc-min-home | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 328 | actions/cache restore fails when a regular file is where the entry has a directory; GitHub (tar) rep | yc-min-filedir | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 329 | Linux: a working-directory with .. after a symlinked directory is cleaned as text (lnk/.. = workspac | yf-min-symdotdot, sm-probe1 | Linux | 2026-12-09, 2026-12-14 | TO 4b225af1 | fixed; **a case of a later comment still differs** (`sm-probe1`) |
| 330 | A relative GITHUB_PATH entry (fk, node_modules/.bin) is used to find the step's shell (bash, python) | yf-min-relpath | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 331 | A custom shell given as a relative path (shell: ./tools/myshell {0}) runs in lci; GitHub fails the s | yf-min-relshell | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 332 | (low) Spaces and tabs around a literal working-directory (step or defaults.run) are kept in lci; Git | yf-min-wdspace | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 334 | Local node action: runs.main / runs.post that is not a file (a directory, or a name without .js) run | yg-min-maindir, yg-min-mainext | Linux | - | TO 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 335 | (low) Two input names that map to one INPUT_ variable (a b and a_b): lci picks the value in Go map o | yg-min-inputcoll | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 336 | Job cancel-timeout-minutes is ignored: after a job timeout, if: always() cleanup steps run with no l | ye-min-canceltm | Linux | - | TO 4b225af1 | fixed; GitHub lost the steps of the job |
| 337 | actions/checkout ref: passes for a short SHA and for git revision expressions (HEAD, @, &lt;sha>^{commi | yh-min-ref, yh-min-ref-iso | Linux | - | TO 4b225af1 | fixed; the refused forms are reported as gaps |
| 338 | Windows: actions/checkout ref: with the branch name in another letter case passes (case-insensitive  | yh-min-ref, yh-min-ref-iso | Windows | - | TO 4b225af1 | left out: Windows or WSL only |
| 339 | actions/checkout token: empty (unset secret) passes with no note or gap; GitHub fails "Input require | yh-min-ref, yh-min-ref-iso | Linux | - | TO 4b225af1 | fixed; reported as a gap |
| 340 | (low) actions/checkout github-server-url: is ignored; GitHub fetches from that server (and fails for | yh-min-ref, yh-min-ref-iso | Linux | - | TO 4b225af1 | fixed; reported as a gap |
| 341 | (low) --isolate: checkout fetch-depth is parsed with Go ParseFloat, not JavaScript Number(): 0x2/0b1 | yh-min-depth | Linux | 2026-12-09 | TO 4b225af1 | fixed; one row after a failed checkout (our comment) |
| 342 | (low) --isolate checkout of a merged pull request replay (closed, merged: true) detaches HEAD; GitHu | yi-min-merged, yi-min-merged-base | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 343 | (low) Closed, unmerged pull request replay: lci fetches the merge commit only from refs/pull/N/merge | yi-min-unmerged, yi-min-merged | Linux | 2026-12-09 | TO 4b225af1 | fixed; fixture matches GitHub |
| 344 | (low, design question) --pr &lt;n> on a merged or closed pull request replays synchronize and pairs ref | yi-min-merged, yi-min-merged-base | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 345 | Secret leak: a secret that holds " or \ is printed unmasked in lci error text (step log, result.json | yj-min-qerr | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 346 | Secret leak (Windows): a non-ASCII secret printed by pwsh or cmd is not masked when lci starts from  | yj-min-cp437 | Windows | - | TO 4b225af1, UB d3dfd14b | left out: Windows or WSL only |
| 347 | (low) A job with 1000 or more run: steps without id runs in lci; GitHub refuses the file ("Unable to | yk-min-steps | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 348 | GitHub refuses a workflow file with more than about 50,000 YAML nodes ("Maximum YAML nodes exceeded" | yk-min-nodes | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 349 | Local composite actions nested more than 10 deep fail in lci; GitHub runs them (80 levels tested) (f | yk-min-cdepth | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 350 | (low) A step timeout-minutes over 71582 (2^32-2 ms) runs in lci; GitHub fails the job (Parameter 'de | yk-min-timeout | Linux | - | TO 4b225af1 | fixed; both fail |
| 351 | setup-bun shim fails the step for a bun-version-file that setup-bun only warns about (missing file,  | yl-min-bun-vfile | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 352 | setup-bun shim accepts version requests that setup-bun v2 rejects (*, ==1.4.5, ~>1.4, # comment line | yl-min-bun-spec | Linux | - | TO 4b225af1, TS be10d2c9 | fixed; fixture matches GitHub |
| 353 | (low) setup-bun shim does not read no-cache as a YAML boolean: no-cache: maybe passes; GitHub fails | yl-min-bun-spec | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 354 | (low) setup-bun shim: bun-download-url output is always empty, and registry-url/scope are ignored wi | yl-min-bun-out | Linux | 2026-12-09 | TO 4b225af1, TS be10d2c9 | fixed; `registry-url` gives a notice (no `bunfig.toml`, documented) |
| 356 | ::add-matcher:: with a missing or invalid matcher file (bad JSON, bad regex, loop on one pattern, no | ym-min-badmatcher, ra-mfile | Linux | 2026-12-14 | TO 4b225af1 | fixed; **a case of a later comment still differs** (`ra-mfile`) |
| 357 | (low) Annotation file under the workspace: lci cleans the path (./, .., //, trailing /); GitHub only | ym-min-annpath | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 358 | A masked value inside annotation properties changes the annotation in lci: the line is dropped, file | ym-min-annmask | Linux | 2026-12-09, 2026-12-23 | TO 4b225af1 | fixed; fixture matches GitHub |
| 359 | (low) Annotations of a composite action: GitHub keeps 10 per level for the whole composite step; lci | ym-min-compcap | Linux | 2026-12-13 | TO 4b225af1 | fixed; fixture matches GitHub |
| 360 | (low, Windows) ACTIONS_ALLOW_UNSECURE_COMMANDS in another key case enables set-env on GitHub Windows | ym-min-unseccase, st-r-ww-cmds3 | Windows | 2026-12-14 | TO 4b225af1, UB d3dfd14b | left out: Windows or WSL only |
| 361 | setup-python and setup-go accept an explicit empty boolean input (check-latest: '', cache: ''); GitH | yn-min-emptybool | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 362 | (low) setup-uv activate-environment is not read as a YAML boolean: maybe and '' pass; GitHub fails t | yn-min-emptybool | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 363 | architecture aliases (amd64, x86_64) match the host in lci; setup-python/node/go fail on GitHub (fal | yn-min-arch, sf-min-archcase | Linux | 2026-12-14, 2026-12-14 | TO 4b225af1 | fixed; **a case of a later comment still differs** (`sf-min-archcase`, `rv-min-javaarch`) |
| 364 | (low) A byte order mark in pyproject.toml / package.json is stripped by lci; setup-python and setup- | yn-min-bom | Linux | - | TO 4b225af1 | fixed for pyproject; the package.json form gives the gap `version-mismatch` |
| 365 | setup-python .tool-versions is read by words, not with the action's regex: another interpreter is se | yn-min-py-tv | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 366 | setup-python ~=3.12 (input or requires-python) is read as PEP 440 in lci; the action reads it as nod | yn-min-py-tilde | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 367 | setup-go reads .go-version / .tool-versions more loosely than the action (comment lines, plugin name | yn-min-go-vfile | Linux | - | TO 4b225af1 | fixed (gap `version-mismatch`) |
| 368 | (low) setup-node version files: .tool-versions with a trailing comment passes, and package.json keys | yn-min-node-vfile | Linux | 2026-12-09 | TO 4b225af1, TS be10d2c9 | fixed (gap `version-mismatch`) |
| 369 | (Windows) psf/black shim on Windows runs python3 (the Microsoft Store stub) instead of python: the s | yn-min-black | Windows | - | TO 4b225af1 | left out: Windows or WSL only |
| 370 | (low) psf/black src: '' checks the workspace in lci; GitHub black fails (One of 'SRC' or 'code' is r | yn-min-black | Linux | - | TO 4b225af1 | fixed; the row that differs is `use_pyproject` (a notice) |
| 371 | (low) psf/black output-file input is ignored with no note (no file written) | yn-min-black | Linux | - | TO 4b225af1 | fixed; the row that differs is `use_pyproject` (a notice) |
| 372 | vars.X with no local value reads as "" with no report: a job or step gated on a repository variable  | yo-min-vars, qn-min-vargap | Linux | 2026-12-15 | TO 4b225af1 | fixed (gap `vars:`); **reads in a called workflow input default, `defaults.run.shell`** (our comment) |
| 373 | runs-on labels that no GitHub-hosted runner serves (retired ubuntu-20.04/windows-2019, hosted label  | yo-min-labels-lin, yo-min-labels-win, sx-ro | Linux | 2026-12-14 | TO 4b225af1 | fixed; **a `runs-on` with no label at all still runs** (our comment) |
| 374 | Workflow files, callees and local actions that git ignores are planned and run from disk: --isolate/ | yp-min-ignored | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 375 | uses: owner/repo.git[/path]@ref runs green in lci (also inside a remote composite); GitHub fails the | yr-min-dotgit | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 376 | A remote action ref that holds @ (uses: owner/repo/path@pkg@1.0): GitHub refuses the workflow file a | yr-min-pkgat, yr-min-pkgat2 | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 377 | Remote action files come from git checkout, not GitHub's archive: export-ignore / export-subst are n | yr-min-export, yr-min-lfs | Linux | - | TO 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 378 | (low) uses: forms that GitHub runs become gaps in lci: blanks around the value, owner/repo/@ref, own | yr-min-spaces, vy-fuzz2 | Linux | 2026-12-09, 2026-12-14 | TN 4b225af1, TO 4b225af1 | fixed; the forms with blanks of our comment by hand too |
| 379 | A remote action repository that is gone still runs green from lci's saved ref: the server's "not fou | zd-err | Linux | - | TO 4b225af1 | fixed (gap) |
| 380 | Run started from a path through a symlink or junction: every hashFiles() returns '' (ok: true, no wa | yq-min-linkroot, ri-symws | Linux | 2026-12-14 | TO 4b225af1 | fixed; **`GITHUB_WORKSPACE` stays the path through the link** (our comment) |
| 381 | (low) Linux: a local node action fails when the clone path holds a double quote; lci drops the quote | yq-paths | Linux | - | TO 4b225af1 | fixed; the rest needs `pwsh` |
| 382 | A repository git refuses (safe.directory "dubious ownership", e.g. a UNC path) runs green as a non-g | yq-min-owner | Linux | 2026-12-14 | TO 4b225af1 | fixed; fixture matches GitHub |
| 385 | (low) Posts of node actions in a composite nested 2+ levels deep: GitHub evaluates post-if and with: | ys-min-deeppost, ys-min-deeppost3, ys-rem1 | Linux | 2026-12-09 | TO 4b225af1 | fixed; only the order of the rows |
| 386 | Repository node action with pre inside a remote composite: pre runs, but its post does not run when  | ys-min-prepost, ys-rem1 | Linux | 2026-12-09 | TO 4b225af1 | fixed; only the order of the rows |
| 387 | (low) Posts in nested composite actions: lci runs them in reverse main-step order; GitHub runs a nes | ys-min-nestpost | Linux | - | TO 4b225af1, TR 4b225af1 | fixed; fixture matches GitHub |
| 388 | (low) Remote composite run: step: GITHUB_ACTION_REPOSITORY and GITHUB_ACTION_REF are unset in lci; G | ys-rem1 | Linux | - | TO 4b225af1 | fixed; only the order of the rows |
| 389 | --isolate: an uncommitted submodule change (moved, added or removed gitlink) is not applied; the leg | yv-min-subbump, yv-min-subback | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 390 | --isolate: an uncommitted .gitattributes change is applied only to files whose content also changed; | yv-min-attr | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 391 | Job `continue-on-error` that evaluates to null or '' (the "experimental" matrix pattern) runs as fal | yx-min-coenull | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 392 | A run-time job `if:` that fails to evaluate fails the job in lci; GitHub skips the job, so a `failur | yx-min-iferrrt | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 393 | Job `if: ${{ !success() }}` (or `success() != true`) is decided at plan time as false: the notify jo | yx-min-notsuccess | Linux | - | TO 4b225af1 | fixed; fixture matches GitHub |
| 404 | Composite action.yml with an if: that names an unknown value runs in lci; GitHub cannot load the act | yw-min-compif | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 405 | Composite step if: with whitespace around ${{ }} is trimmed in lci; GitHub reads it as a string temp | yw-min-compif | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 406 | Number literal -0 in an expression is +0 in lci; GitHub keeps negative zero ("-0", startsWith(-0, '- | yw-min-negzlit, su-min-neg0 | Linux | 2026-12-14 | TM 4b225af1 | fixed; **a case of a later comment still differs** (`su-min-neg0`, `su-g2`) |
| 408 | (low) Windows: lci starts step programs with an unquoted program path in the command line; GitHub (. | yy-min-cmdline | Windows | - | TM 4b225af1, UB d3dfd14b | left out: Windows or WSL only |
| 409 | A legacy ##[command] in a line over 64 KiB is lost when ##[name is cut at the 64 KiB point: set-outp | yu-min-legacy, yu-min-cut2 | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 410 | (low) A `::` command after 64 KiB of leading whitespace is lost when the 64 KiB flush falls inside ` | yu-min-cut, yu-min-cut2 | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 412 | Matrix reusable call: a called job `if:` on an input whose `with:` value reads `strategy.*` (job-ind | wa-min-stratwith, wa-min-stratwith2 | Linux | - | TM 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 413 | Job if:, continue-on-error, runs-on, name, strategy.matrix and step name: see github.job and github. | yz-min-srvjob | Linux | 2026-12-14 | TM 4b225af1, UB d3dfd14b | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 414 | (low) Job `outputs:` lose the last step's `github.action`, `github.env` and `github.path` | yz-min-ctxloc, sn-min-outact | Linux | 2026-12-14, 2026-12-15 | TM 4b225af1, UB d3dfd14b | fixed; **after `actions/checkout` the values of its post step** (our comment) |
| 416 | `--rerun` and `--failed` drop the workflow_dispatch inputs of the run: the rerun uses the defaults ( | wb-min-inputs | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 417 | `--failed` reruns every leg of a matrix job; GitHub "re-run failed jobs" reruns only the failed (or  | wb-min-legs | Linux | - | TM 4b225af1 | fixed; by hand with `--rerun last --failed` |
| 418 | `--failed` skips a failed job that has `continue-on-error: true`; GitHub reruns it | wb-min-coe | Linux | - | TM 4b225af1 | fixed; by hand with `--rerun last --failed` |
| 419 | `--failed` does not rerun the jobs below a failed job that ran (`if: always()`, `if: failure()`); Gi | wb-min-dep2 | Linux | - | TM 4b225af1 | fixed; by hand with `--rerun last --failed` |
| 420 | (low) `--job` / `--failed` of one workflow_dispatch workflow fails on a required input of another, u | wb-disp | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 421 | (low) `--tag` of a moved tag (force-pushed to another commit): `before` is 40 zeros and `created` is | wb-tag | Linux | - | TM 4b225af1 | fixed for `before` and `created`; by hand with a moved tag on a local remote |
| 422 | A workflow_dispatch on a tag cannot be replayed: --tag is refused with --event workflow_dispatch; on | wb-tag | Linux | - | TM 4b225af1 | fixed; by hand with `--tag` and `--inputs` |
| 423 | `--rerun` gives the rerun a new `github.run_id`; GitHub keeps the run id for every attempt | wb-runid | Linux | - | TM 4b225af1 | fixed; by hand with `--rerun last --failed` |
| 427 | runner.workspace (RUNNER_WORKSPACE, `$GITHUB_WORKSPACE/..`) is never emptied: files written there st | wc-min-rw | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 428 | Linux --isolate: a read-only directory left in the slot workspace makes the next run's checkout fail | wc-ro | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 429 | (low, design question) The OS temp dir is shared by all jobs, parallel legs and runs: fixed temp pat | wc-legs, wc-st-iso | Linux | 2026-12-09 | TM 4b225af1, UH | by design (documented) |
| 430 | `::add-path::` with empty data adds an empty PATH entry and passes; GitHub fails the step ("Value ca | wd-min-addpath-empty | Linux | - | TM 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 431 | (low) GITHUB_PATH / `::add-path::` duplicates: GitHub drops an earlier entry that is equal by cultur | wd-min-pathculture | Linux | - | TM 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 432 | (low) GITHUB_ENV blocked names use Unicode case folding (EqualFold): NODE_OPTIONſ (long s) is refuse | - | Linux | - | TM 4b225af1 | fixed; by hand |
| 433 | lci ignores commit-message skip markers: a push whose head commit has `[skip ci]` (and the other mar | we-sk-new1, we-sk | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 434 | Push payload `commits` lists every new commit (up to 2048); GitHub Actions lists only the last 20 | we-min-c21 | Linux | - | TM 4b225af1 | fixed; 21 commits by hand: the last 20 are listed |
| 435 | Force push to unrelated history (no merge base): GitHub runs no path-filtered workflow (also not `pa | we-min-orphan, we-min-orphan-old | Linux | - | TM 4b225af1 | fixed; orphan push by hand |
| 436 | (low) actions/cache: a runner.temp path line is cleaned (./, //, x/../x, \) before it becomes the ca | wg-min-tempform | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 437 | --isolate: actions/cache with a `${{ github.workspace }}/...` path never hits in a later job (each j | wg-min-isocache | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 438 | (low) Windows: a version file given as a rooted path without a drive (/sub/go.mod, \sub\go.mod) is r | wg-min-rootedver | Windows | - | TM 4b225af1 | left out: Windows or WSL only |
| 439 | (low) Windows --isolate: actions/checkout `path:` with the workspace in other letter case (`d:\...`, | wg-min-copathcase | Windows | - | TM 4b225af1 | left out: Windows or WSL only |
| 440 | (low) setup-node node-version-file is read as a plain path; setup-node always joins it to GITHUB_WOR | wg-min-nodeverfile | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 441 | (low) Windows: lci run from a cwd with a lower-case drive letter gives GITHUB_WORKSPACE / github.wor | wg-min-lcdrive, rf-paths | Windows | 2026-12-14 | TM 4b225af1 | left out: Windows or WSL only |
| 442 | setup-java@v5/v6 shim does not add `-ntp` to MAVEN_ARGS (show-download-progress) | wf-min-javaargs | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 443 | setup-java@v6: invalid boolean `show-download-progress` / `cache-jdk` passes; GitHub fails the step  | rv-min-badin | Linux | 2026-12-14, 2026-12-23 | TM 4b225af1 | fixed for the inputs of the issue; **`problem-matcher` / `verify-signature` left** (our comment of 2026-12-23) |
| 444 | setup-java shim: `cache-primary-key` output is empty; a later actions/cache step with that key fails | wf-min-javakey | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 445 | setup-java shim: a failed dependency-file check drops the outputs and env that GitHub sets before it | wf-min-javakey | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 446 | (low) A secret given with --secret NAME stays in the environment of every step (GitHub: only through | wh-min-envleak | Linux | - | TM 4b225af1 | fixed; run again with a dummy secret |
| 448 | `uses: .\path\to\action` (backslash prefix) runs as a local action; GitHub refuses the workflow file | wi-min-bsuses | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 449 | Linux: a backslash inside a local `uses: ./...` path is read as `/`; GitHub fails the step (false gr | wi-min-bsuses | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 450 | (low) --isolate: checkout `persist-credentials` with a value other than `false` (`nope`, `no`) write | wk-pc | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 451 | --isolate: the shallow checkout reads every object of the local repo (alternates); git diff &lt;before> | wk-min-before | Linux | - | TM 4b225af1 | fixed; by hand with `--isolate` |
| 452 | --isolate: checkout `sparse-checkout-cone-mode` with a value other than `false` (`nope`, `0`, `no`)  | wk-min-cone | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 453 | (low) --isolate: a non-cone sparse checkout after a cone one replaces `.git/info/sparse-checkout`; a | wk-min-cone | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 454 | (low) --isolate: after a sparse checkout, a later checkout without sparse-checkout leaves `extension | wk-min-cone | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 455 | (low) A job `defaults.run.shell` from a matrix value with leading whitespace (`' bash'`, `"\tbash"`, | wj-min-shellpad | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 456 | (low, Linux) A step that replaces `GITHUB_STEP_SUMMARY` with a FIFO blocks lci past the job timeout  | wj-min-sumfifo | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 457 | A required dispatch input with `default: ''` can be omitted in lci; GitHub refuses the dispatch (422 | wm-min-reqdef | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 458 | Artifact shims apply the newest v4 minor rules to every `v4.x.y` tag: `upload-artifact@v4.3.6` drops | wl-min-v4minor | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 459 | (Windows) upload-artifact: `path:` lines that differ only in letter case get a case-folded artifact  | wl-min-caselca | Windows | - | TM 4b225af1 | left out: Windows or WSL only |
| 460 | (Linux) upload-artifact: a `path:` line below a file (ENOTDIR) fails the step, also when another lin | wl-min-notdir | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 461 | (low) download-artifact: `path: ~name` (no slash) is a workspace directory `~name`; GitHub replaces  | wl-min-tilde | Linux | - | TM 4b225af1 | fixed; the home folder of the driver has another name |
| 462 | (low) GITHUB_STATE line with an empty name (`=x`, `=`) fails the step in lci; GitHub accepts it as s | wn-min-stateempty | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 463 | Job `if:` status functions with job-name arguments (`success('build')`, `failure('test')`) ignore th | wo-min-statargs | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 466 | A composite step's `continue-on-error: true` does not cover the post step of a node action inside it | wp-min-comppost | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 467 | A comparison whose operand holds another comparison skips the GitHub compare rules: (1 == 1) == '+1' | wq-min-gate, wq-min-nestcmp | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 468 | (low) Unicode case pairs newer than the runner tables match in lci (Go 1.27 = Unicode 17): ==, &lt;, co | wq-min-ucase | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 469 | (low) Object filters break object identity: contains(needs.*, needs.a), contains(steps.*, steps.s),  | wq-min-ident | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 470 | (low) A commit message that holds U+001E (record separator) is cut at the first U+001E in `github.ev | wq-min-rs | Linux | - | TM 4b225af1 | fixed; by hand |
| 471 | `--pr &lt;n>` right after a push to the head tests the merge commit of the PREVIOUS head (no `merge^2 = | - | Linux | - | TM 4b225af1 | not verified: needs a pull request with new pushes |
| 472 | `on.workflow_run: ~` (null) and `workflows: []` pass; GitHub refuses the file (false green push run) | wt-min-wrnull | Linux | - | TM 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 473 | `on.repository_dispatch.types: deploy` (one name, not a list) is refused; GitHub accepts it | wt-min-rdscalar | Linux | - | TM 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 474 | workflow_run replay of a local `--tag` run: `github.event.workflow_run.head_branch` is the checked-o | wt-min-wr | Linux | - | TM 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 475 | --isolate: a committed CRLF file under a `text`/`eol=lf` rule is copied as an "uncommitted change" a | wu-min-eolnorm-iso, wu-min-eolnorm | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 476 | --isolate stable slot: after a commit changes `.gitattributes`, files whose blob did not change keep | wu-min-slot | Linux | - | TM 4b225af1 | fixed; fixture matches GitHub |
| 477 | (low, Windows) --isolate: a path that fits on GitHub (under 260 chars) fails the checkout in the lci | wu-long2, wu-long | Windows | - | TM 4b225af1 | left out: Windows or WSL only |
| 478 | `ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS`: lci accepts only `true` (trimmed); GitHub accepts `1`,  | ww-min-stopflag | Linux | - | TM 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 479 | A `::set-env` of `ACTIONS_ALLOW_UNSECURE_COMMANDS` or `ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS` ta | ww-min-sameflag | Linux | - | TM 4b225af1 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 480 | With `ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS=true`, `::stop-commands::` with an empty token stops | ww-min-stopempty | Linux | - | TM 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 481 | (low) A stop token that is a command name (accepted with the flag) unregisters that command after th | ww-min-unreg | Linux | - | TN 4b225af1 | fixed; fixture matches GitHub |
| 482 | setup-go: versions with a `go` prefix pass in lci; GitHub v5/v6 fail every `go...` version, v7 fails | wx-min-gonative | Linux | - | TN 4b225af1 | fixed (gap `version-mismatch`) |
| 483 | setup-go reads the go line of go.mod more loosely than the action: `go 1.22rc1` on v5/v6, a tab or l | wx-min-v6rc | Linux | - | TN 4b225af1 | fixed; fixture matches GitHub |
| 484 | setup-go go-download-base-url / GO_DOWNLOAD_BASE_URL: lci uses the cached go; GitHub installs from t | wx-baseurl | Linux | - | TN 4b225af1 | fixed; fixture matches GitHub |
| 485 | (low) setup-node `cache:` error texts differ from the action: lower case, no final `.`, generic text | wv-node-cache2, wv-node-pnpm | Linux | - | TN 4b225af1 | fixed; npm variables of the host |
| 486 | setup-python `python-version` input: `!=3.12`, `>=3.11,&lt;3.13` (comma), `latest`, `stable` pass in lc | wy-min-pyspec | Linux | 2026-12-09 | TN 4b225af1, UB d3dfd14b | by design (warning and gap `version-mismatch`) |
| 487 | setup-python shim applies `pip-version` / `pip-install` to majors that do not have them (v5: both; v | wy-min-pipmajor | Linux | 2026-12-09 | TN 4b225af1 | fixed; fixture matches GitHub |
| 488 | setup-uv v10: `version-file: .tool-versions` with a `python` line does not set `UV_PYTHON` (and the  | wy-min-uvfile | Linux | - | TN 4b225af1 | fixed; the version is read; the host uv differs (gap `version-mismatch`) |
| 489 | setup-uv `version-file` with uv pinned as a dependency (pyproject `dependencies`, `requirements.txt` | wy-min-uvfile | Linux | - | TN 4b225af1 | fixed; the version is read; the host uv differs (gap `version-mismatch`) |
| 490 | (low) A skipped run: step without id does not take a `__run` name: later run steps get a lower GITHU | wz-min-runnum | Linux | - | TN 4b225af1 | fixed; fixture matches GitHub |
| 491 | (low) Repository action calls that differ only in case (Actions/GitHub-Script, actions/github-script | wz-min-runnum | Linux | - | TN 4b225af1 | fixed; fixture matches GitHub |
| 492 | actions/cache restore writes through hard links: a file outside the cache path gets the cached bytes | vc-min-cache-hardlink, vc-min-cargo-cachelink | Linux | - | TN 4b225af1 | fixed; root can write a read-only file |
| 493 | (low) actions/cache save drops hard links inside the cache path: restored names are separate files | vc-min-cache-savelink | Linux | - | TN 4b225af1 | fixed; fixture matches GitHub |
| 494 | (low) A failed step inside a composite action loses its exit code (failures[].exit_code -1, no "exit | vc-min-comp-exitcode | Linux | 2026-12-09 | TN 4b225af1, UB d3dfd14b, UH | fixed; fixture matches GitHub |
| 499 | (design question) Shared tool cache: setup-deno `deno-binary-name` finds a cached `deno` from an ear | vd-min-warmname, vw-min-tofucache | Linux | 2026-12-09 | TN 4b225af1 | not verified: the deno download host is refused here (ADR 0073) |
| 500 | (low) Linux: lci sets PWD for every step shell; GitHub gives python, pwsh and custom shells no PWD ( | vg-min-pwd, sm-misc | Linux | 2026-12-14, 2026-12-23 | TN 4b225af1, TS be10d2c9, UB d3dfd14b | fixed; **a `PWD` that the workflow sets is still dropped** (our comments; seen again in `nq-xenv`) |
| 501 | actions/cache restore fails when an empty directory is where the entry has a file; GitHub (tar) repl | vf-min-cache-emptydir | Linux | - | TN 4b225af1 | fixed; fixture matches GitHub |
| 502 | (low, Linux) actions/cache restore ignores the umask: group/other write bits come back; GitHub's tar | vf-min-cache-modes | Linux | - | TN 4b225af1 | fixed; umask of root |
| 503 | (low) actions/cache rounds mtimes to the nearest second; GitHub keeps sub-second mtimes, so `make` m | vf-min-cache-mtime | Linux | - | TN 4b225af1 | fixed; fixture matches GitHub |
| 504 | (low, Windows) actions/cache save leaves out a directory junction; GitHub's tar stores it as a link  | vf-min-win-names | Windows | - | TN 4b225af1 | left out: Windows or WSL only |
| 505 | (low, Windows) Names that end in a dot or a space: actions/cache save and upload-artifact fail; GitH | vf-min-win-names | Windows | - | TN 4b225af1 | left out: Windows or WSL only |
| 506 | A called workflow that declares a secret named `GITHUB_TOKEN` (any case) runs in lci; GitHub refuses | vh-min-ghtoken | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 507 | action.yml input `required: 'true'` (quoted), `required: maybe` or a mapping `description:` fails th | vj-min-inmeta, ul-empty | Linux | 2026-12-09 | TN 4b225af1, UB d3dfd14b | fixed; `required: ""` by hand too; the row `cif` belongs to #104 |
| 508 | (low) action.yml input `Default:` / `DEFAULT:` (key in another case) is ignored by lci; GitHub uses  | vj-min-inmeta | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 509 | (low) A literal-only expression in `runs.main` / `runs.post` (`main: "${{ 'index.js' }}"`): GitHub r | vj-min-mainexpr | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 510 | (low) Post of a local node action: GitHub reads action.yml again when the post runs; lci uses the me | vj-min-postreload | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 511 | (low) Local action classified at plan time: an earlier step that rewrites an unknown-`using` or dock | vj-min-planrecheck | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 512 | (low) GitHub masks `pwd=&lt;value>` and `password=&lt;value>` in step logs (any case) without a secret; lc | vj-min-pwdmask | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 513 | (low) action.yml with a YAML tag (`default: !!str 010`): GitHub's action reader refuses every tag an | vj-meta | Linux | - | TN 4b225af1 | fixed; fixture matches GitHub |
| 515 | GitHub masks credential patterns without a secret (URL `user:pass@`, `ghp_`/`gho_`/`ghs_`/`ghu_`/`gh | vl-min-rx | Linux | 2026-12-13 | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 516 | A workflow or action.yml with CR-only (or mixed CR/LF) line ends keeps the source text of typed scal | vk-min-creol | Linux | - | TN 4b225af1, UB d3dfd14b, UO 4e2d132b | fixed; fixture matches GitHub |
| 517 | `if: -.inf` (a YAML float, not an expression) makes lci refuse the workflow; GitHub reads the number | vk-min-neginf | Linux | - | TN 4b225af1, TS be10d2c9, UB d3dfd14b | fixed; fixture matches GitHub |
| 518 | A YAML anchor anywhere in a local action.yml runs in lci; GitHub cannot load the action ("Anchors ar | vk-min-actanchor | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 519 | A matrix number keeps its full double value in step expressions; on GitHub a step sees the number ro | vk-min-bignum2, vk-min-bignum, qk-min-mxmax | Linux | 2026-12-15 | TN 4b225af1, UB d3dfd14b | fixed; **the largest double prints `Infinity` on GitHub** (our comment; seen again in `nq-xcall`) |
| 520 | Remote JavaScript actions get no artifact service: `@actions/artifact` uploads fail with "Unable to  | vi-min-depupload2, vi-min-depupload | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; the CA of the proxy of this host |
| 522 | A comparison inside an index or a `.*` receiver is decided by act's rules: `fromJSON('[10,20]')['_'  | vo-min-idxcmp | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 523 | An index inside an index, or a `.*` receiver, that needs another lci rewrite is evaluated with plain | vo-min-nestidx | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 524 | A concurrency group that evaluates to `''` runs green in lci with no gap; GitHub fails the job (job  | vn-min-concval | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 525 | Workflow-level concurrency groups that differ only in case cancel each other in lci; on GitHub they  | vn-min-wfcase | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 526 | The receiver of an index is typed by plain act: `('_' &lt; 'a' && fromJSON('{"1":"o"}') \|\| fromJSON('[3 | vp-min-opkind2 | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 527 | A `format()` that GitHub never evaluates turns off lci's index rewrites around it: `fromJSON('[10,20 | vp-min-lazy2 | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 528 | `job` and `steps.&lt;id>` are still falsy where a rewrite reads them before `structTruthy`: `fromJSON(' | vp-min-struct2 | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 529 | (low) `structTruthy` does not wrap a context in parentheses with a property after it: `(steps).st && | vp-min-struct2 | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 530 | `githubWhole` copies the github context: `github['event'] == github.event` is false (GitHub true), a | vr-min-ghwhole | Linux | 2026-12-09 | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 531 | `job.*` outside a composite action is not flattened: `contains(job.*, 'success')` is false and `join | vr-min-jobstar | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 532 | `stepsCancelled` misses computed and filter reads: after a job timeout `steps[env.ID].outcome` is `s | vr-min-stepscancel | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 533 | A composite action that starts after the job timeout (`if: always()`) skips its inner steps and give | vr-min-compcancel | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 534 | A setup action that uses @actions/tool-cache (buildjet/setup-node) overwrites lci's node/&lt;v>/x64 ent | vm-nodefork2, vm-noderun | Linux | - | TN 4b225af1 | fixed; the tool cache of a new machine is empty |
| 535 | Parallel legs share one RUNNER_TOOL_CACHE: two legs that install the same tool on a cold cache delet | vm-race | Linux | - | TN 4b225af1 | not verified: the download host is refused here |
| 536 | (low) Composite outputs.*.value sees the action's own github.action_path; GitHub uses the caller's ( | vs-min-outctx, vs-min-outctx2 | Linux | 2026-12-09 | TN 4b225af1, UB d3dfd14b | **partly fixed**: `nq_c536.md` |
| 537 | Step if: and env: read github.action_repository/action_ref of the step itself (or ''); GitHub reads  | vs-min-envwith2, vs-min-envwith, sq-min-actref | Linux | 2026-12-14 | TN 4b225af1, UB d3dfd14b | fixed; **a case of a later comment still differs** (`sq-min-actref`, `sq-mov1`, `sq-mov2`) |
| 538 | --isolate: checkout `submodules:` fetches a `git@github.com:` submodule over SSH; actions/checkout r | vv-subssh, yv-sublib1 | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; one more git key |
| 539 | --isolate: job timeout-minutes does not stop the checkout shim's git: lci kills only the direct chil | vv-min-hang | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 540 | --isolate: a second actions/checkout fails on a stale .git/index.lock or .git/shallow.lock; actions/ | vv-min-lock | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 541 | (low) --isolate: checkout fails when preparing the existing clone fails (unmerged index, clean: fals | vv-min-lock | Linux | - | TN 4b225af1, UB d3dfd14b | fixed; fixture matches GitHub |
| 543 | `pull_request` with `types: []` or `types: ~`: GitHub runs the workflow for opened and synchronize ( | - | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; `types: []` and `types: ~` by hand |
| 544 | Branch whose upstream has another name (`git checkout -b feat origin/main`): push paths diff against | - | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; the steps of the body by hand |
| 546 | A mapping anchored in `strategy.matrix` and used by alias as `env:`/`with:`/`outputs:` keeps scalar  | vy-min-matrixmap | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 547 | An anchor followed by a comment, with the value on the next line (`X: &a # c` + `0x10`), keeps the s | vy-min-anchorcomment | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 548 | A raw LS, PS or NEL (U+2028, U+2029, U+0085) inside a quoted scalar shifts lci's line count: typed p | vy-min-unibreak | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 549 | Blanks around a step `id:` or a scalar `needs:` make lci refuse the file; GitHub trims them and runs | vy-min-trim | Linux | 2026-12-09 | TN 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 550 | A later YAML document with a syntax error or an unknown alias makes lci refuse the workflow; GitHub  | vy-min-laterdoc | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 551 | `&lt;&lt;` keys outside `env:`/matrix are refused (step `with:`, job `outputs:`, call `with:`, `workflow_c | vy-min-ltwf, vy-min-ltaction, sc-min-merge2 | Linux | 2026-12-14, 2026-12-23 | TN 4b225af1, UO 4e2d132b | fixed for `env:` and `with:`; **`include` entries and call `with:`** (our comment) |
| 552 | A local action.yml that is not valid UTF-8 fails the step in lci; GitHub's action reader replaces th | vy-min-actcp1252 | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 553 | (main only) A called workflow with a non-UTF-8 byte runs on main (Windows-1252); GitHub refuses the  | vy-min-calleecp1252 | Linux | - | TN 4b225af1, UB d3dfd14b, UO 4e2d132b | fixed; fixture matches GitHub |
| 554 | (main only) action.yml typed with workflow rules: composite env `-0x10` fails the step and `default: | vy-min-actsigned | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 555 | reuse: [npm-ci] skips npm ci when only an input of a dependency install script changed (env, a repo  | vz-hk, vz-hookdep | Linux | - | TN 4b225af1, TS be10d2c9, UO 4e2d132b | fixed; fixture matches GitHub |
| 556 | --isolate npm-ci-snapshot restores a dependency install script's output after a repo file it read ch | vz-hksnap, vz-par | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 557 | --isolate reuse: [npm-ci] restores only the root node_modules: a workspace's nested node_modules sta | vz-nest | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 558 | reuse: [npm-ci]: npm ci in a workspace folder installs only that workspace, but has the key of the r | vz-keys2, vz-keys | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 559 | reuse: [npm-ci]: a git-ignored package.json is not in the key: a changed root script or dependency i | vz-keys2 | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 560 | reuse: [npm-ci]: ${VAR} in .npmrc is read with the file text only: npm ci with another value of VAR  | vz-keys2 | Linux | - | TN 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 561 | (low) reuse: [npm-ci]: the shell is not in the key: `npm ci` with `shell: python` is reused and pass | vz-keys2 | Linux | - | TO 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 562 | (Windows, LCI_PYTHON_VENV=0) duplicate-legs: matrix values in setup-python pip-install/pip-version a | ua-min-dup-pip2, ua-min-dup-pip | Windows | - | TO 4b225af1, UO 4e2d132b | left out: Windows or WSL only |
| 563 | task_cache: `cd sub && bash ./check.sh` keys ./check.sh at the step's working directory, not under s | ua-min-tc-cd | Linux | - | TO 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 564 | (Windows) task_cache: host env vars read as cmd `%NAME:~0,3%` or the pwsh `env:NAME` drive (Get-Item | ua-min-tc-env | Windows | 2026-12-14 | TO 4b225af1, UO 4e2d132b | left out: Windows or WSL only |
| 565 | setup-python fast venv (ADR 0080): the template's .pth files do not run, so on Python 3.11 `import d | ua-min-venv | Linux | - | TO 4b225af1, UO 4e2d132b | fixed; packages of the host Python |
| 566 | (Windows) setup-python venv: a nested `python -m venv --system-site-packages` sees the host interpre | ua-min-venv | Windows | - | TO 4b225af1, UO 4e2d132b | left out: Windows or WSL only |
| 567 | (Windows) Composite action: a caller step env: name that differs only in case from a job/workflow/GI | uc-min-compcase, uc-min-compcase2 | Windows | - | TO 4b225af1, UO 4e2d132b | left out: Windows or WSL only |
| 568 | (Windows) Shell lookup: a GITHUB_PATH entry in double quotes or with a leading blank is used to find | uc-min-pathquote | Windows | 2026-12-14, 2026-12-15 | TO 4b225af1, UO 4e2d132b | left out: Windows or WSL only |
| 569 | A literal expression env key that repeats another key (UCK1 + "${{ 'UCK1' }}", any case): GitHub ref | uc-ckey | Linux | - | TO 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 570 | (main only) `::add-mask::` written to stderr often applies after the next stdout line: the secret le | ub-min-stderrmask | Linux | - | TO 4b225af1, UO 4e2d132b | fixed; the last step needs `pwsh` |
| 571 | Any failed `git ls-remote` (also a local git error) runs the saved old commit of a moved remote acti | ud-min-offline | Linux | - | TO 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 572 | Concurrent lci runs: an action that wrote into its own directory makes the other run delete and re-d | ud-min-mut | Linux | - | TO 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 573 | A whole `strategy:` given as one expression (`strategy: ${{ fromJSON(needs.gen.outputs.s) }}`) is re | ue-dwholestrat | Linux | - | TO 4b225af1, UO 4e2d132b | fixed; fixture matches GitHub |
| 574 | (low) A job whose run-time strategy value fails (fail-fast/max-parallel from needs) is a failure, bu | ue-min-stratleg, se-rts | Linux | 2026-12-14, 2026-12-15 | TO 4b225af1, UO 4e2d132b | fixed; **`continue-on-error` form, required secret with `inherit`** (our comments) |
| 575 | A reusable-workflow call job (`uses:`) whose `strategy.matrix` reads `needs` outputs fails in lci (` | ue-min-callmat | Linux | - | TO 4b225af1, UO 4e2d132b | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 576 | (low) An empty matrix key (`""`) runs in lci; GitHub refuses the file (static) or fails the job (run | ue-min-emptykeys, ue-min-emptykey | Linux | - | TO 4b225af1, UO 4e2d132b | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 578 | setup-go shim: a GOPATH/bin that cannot be created, or a failing `go env GOPATH`, passes (notice or  | ug-min-gopathbin | Linux | - | TS be10d2c9, UO 4e2d132b | fixed; fixture matches GitHub |
| 579 | (low) A multi-line `::add-mask::` value is masked as one `***` in the stored step summary: lci drops | ui-min-maskml | Linux | - | TS be10d2c9, UO 4e2d132b | fixed; fixture matches GitHub |
| 580 | setup-node: a `node-version-file` with no version (empty or blank `.nvmrc` / `.node-version`) fails  | uf-min-emptyvf | Linux | - | TS be10d2c9, UO 4e2d132b | fixed; fixture matches GitHub |
| 581 | setup-node: a `package.json` whose `volta`, `engines` or `devEngines` is not an object (a string) fa | uf-min-pkgfields | Linux | - | TS be10d2c9, UO 4e2d132b | fixed; fixture matches GitHub |
| 582 | (low) setup-node v6: `devEngines.runtime` with a `null` entry or a non-string `version` passes in lc | uf-min-devengines | Linux | - | TS be10d2c9, UO 4e2d132b | fixed (gap `version-mismatch`) |
| 583 | setup-node / setup-python: a failed `cache:` check drops the PATH change and outputs that the action | uf-min-cachefail | Linux | - | TS be10d2c9, UO 4e2d132b | fixed; Python version of the host |
| 584 | Shared workspace: checkout `submodules: true` passes for a gitlink with no `.gitmodules` entry or a  | uk-gl-none-iso, uk-gl-nomap-iso | Linux | - | TS be10d2c9, UO 4e2d132b | fixed; fixture matches GitHub |
| 585 | action.yml `""` or null values that GitHub refuses (runs.pre/post/pre-if/post-if, composite step id/ | ul-min-empty | Linux | - | TS be10d2c9 | fixed; the row `cif` belongs to #104 |
| 586 | (low) Composite step `shell: ""` or `shell: ~` and `branding: ""` fail the step in lci; GitHub runs  | ul-min-empty | Linux | - | TS be10d2c9 | fixed; the row `cif` belongs to #104 |
| 587 | (low) `runs.main` / `runs.post` with a trailing separator (`index.js/`, `index.js//`, Windows `index | ul-min-trail | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 588 | download-artifact shim reads `pattern`/`merge-multiple` on `@v4.0.0` and `artifact-ids` on `@v4.1.x` | um-min-dlv4 | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 589 | (low) upload-artifact shim sets `artifact-url` for `@v4.0.0` and `artifact-digest` for every tag bef | um-min-upout | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 590 | (low) Composite step `shell: ${{ inputs.sh }}` with a leading blank (`' bash'`, `' pwsh'`) runs in l | un-min-compshell | Linux | - | TS be10d2c9 | by design (ADR 0043) |
| 591 | (low) Job `defaults.run.shell` evaluated at plan time has no `github.job` (GitHub: the job id): `git | un-defs4, un-defs1 | Linux | - | TS be10d2c9 | fixed; the row `j9` belongs to #162 |
| 592 | (main only) Number literals GitHub refuses at load run in lci: `1e400`, `1e309` and octal above Int3 | up-min-lit | Linux | 2026-12-23 | TS be10d2c9 | fixed; fixture matches GitHub |
| 593 | (main only) `github['Event_Name']`: a bracket key of github with `_` in another case is null (event_ | up-min-ghidx | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 594 | Job `if:`/`name:`/`strategy.matrix` (server rules): hex literals and strings are unsigned and `-0.0` | up-min-srvnum, up-min-srvnum2, ss-mx | Linux | 2026-12-23, 2026-12-23 | TS be10d2c9 | fixed; **a case of a later comment still differs** (`ss-mx`, `qo-min-srvjson`, `sc-min-bighex`) |
| 595 | (main regression) reuse npm-ci / npm-ci-snapshot never applies after setup-node from the tool cache  | vz-hk, vz-hksnap | Linux | - | TN 4b225af1, TS be10d2c9 | fixed; fixture matches GitHub |
| 596 | checkout shim sets `ref`/`commit` outputs on tags before v4.2.0, and `--isolate` applies `sparse-che | uq-min-co | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 597 | setup-python shim reads `update-environment` on `@v4.0.0`, `check-latest` on `@v4.0.0`-`@v4.1.x` and | uq-min-py | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 598 | (low) setup-go shim on `@v3.x`: reads `go-version-file` and sets `go-version` on `@v3.0.0`, and cach | uq-min-go | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 599 | setup-java shim applies `set-default: false` on `@v5.0.0`-`@v5.4.x` (JAVA_HOME not set) and reads `j | uq-min-java | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 600 | setup-uv shim applies `tool-dir` on `@v3.0.0` and `python-version` on `@v4.0.0`, and sets `uv-path`/ | uq-min-uv | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 601 | (low) setup-bun shim on v1 tags sets `bun-path` and reads `bun-version-file` (both v2 only) | uq-min-bun | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 602 | psf/black shim sets none of the `is_formatted`/`change_count`/`same_count`/`failure_count` outputs o | uq-min-black | Linux | - | TS be10d2c9 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 603 | setup-node shim: `@v7` gives no `cache-primary-key` output (GitHub sets it with `cache:`), and `@v3. | uq-min-node | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 604 | UTF-16 workflow file (BOM, LE or BE): typed scalars keep source text (`0x10`, `True`, `1.50`) and a  | us-min-utf16b | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 605 | `timeout-minutes: 1_0` / `1_0.5`, `cancel-timeout-minutes: 1_0`, `max-parallel: 1_0` run green in lc | us-min-underscore | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 606 | (low) Plain hex floats `0x1p4`, `0x10p0`, `0x1.8p1` are numbers on GitHub (16, 16, 3); lci keeps the | us-min-hexfloat2, us-min-hexfloat, sc-load4 | Linux | 2026-12-14 | TS be10d2c9 | fixed; **a case of a later comment still differs** (`sc-load4`, `sc-typed1`, `sc-min-hexfloat`) |
| 607 | (low) A UTF-32 workflow file (BOM, LE or BE) is refused by lci ("control characters are not allowed" | us-min-utf32b, us-min-utf16b | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 608 | (low, Windows) Git bash without launcher: a HOME of 253 to 258 characters loses `HOME\bin` on PATH;  | uu-min-longhome2 | Windows | - | TS be10d2c9 | left out: Windows or WSL only |
| 609 | (low, Windows) Git bash without launcher, HOME unset: an empty HOMEPATH or USERPROFILE counts as uns | uu-min-homepath | Windows | - | TS be10d2c9 | left out: Windows or WSL only |
| 610 | toolchains: local: a node action's node is looked up on the step PATH: a `node` on GITHUB_PATH runs  | ux-min-nodepath | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 611 | `.lci.yml` `vars:` names keep their case: `toJSON(vars)` shows `uz_lower` (GitHub `UZ_LOWER`), and t | uz-min-varcase | Linux | - | TS be10d2c9 | fixed; the variables are not set in lci |
| 612 | Git revision forms in a remote action ref (`@branch~1`, `@branch^`, `@tag^{commit}`, `@&lt;sha>~1`, `@H | ta-min-rev, ta-min-wfctl | Linux | - | TS be10d2c9 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 613 | A directory named `action.yml` beside an `action.yaml` file: GitHub runs `action.yaml`; lci fails a  | ta-min-dir | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 614 | (low, Windows) A ref with a character NTFS refuses (`&lt;`, `>`, `\|`, `"`): GitHub's Windows runner fai | ta-min-ntfs | Windows | - | TS be10d2c9 | left out: Windows or WSL only |
| 615 | (low, main only) The job-output limit from #137 counts 2 bytes per UTF-16 unit of the values; GitHub | uy-jobout, uy-jobout2 | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 616 | setup-bun shim reads a multi-line `bun-version` as a list (the last line selects bun); setup-bun v2  | uv-min-bunmulti | Linux | - | TS be10d2c9 | fixed; fixture matches GitHub |
| 617 | psf/black shim: workflow commands in black's output are not run (`::add-mask::`, `::warning::`); the | uv-min-blackcmd | Linux | - | TS be10d2c9 | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 618 | (low, Windows) psf/black shim runs black without `PYTHONIOENCODING=utf-8`: non-ASCII file names beco | uv-min-blackenc, uv-min-blackenc2 | Windows | - | TS be10d2c9 | left out: Windows or WSL only |
| 620 | (low) `::stop-commands::` token is not unescaped: lci resumes on `::a%25b::` (GitHub only on `::a%b: | tb-min-stopesc | Linux | - | - | fixed; fixture matches GitHub |
| 621 | (Windows) --isolate: names ending in a dot or a space that a step leaves in the slot survive into th | tc-min-slotdot | Windows | - | - | left out: Windows or WSL only |
| 622 | (Windows) hashFiles() over names that end in a dot or a space, or a file named `nul`: the step fails | tc-min-hashsp, tc-min-hashnames | Windows | - | - | left out: Windows or WSL only |
| 623 | (Windows) --isolate: a reused slot keeps the read-only attribute and a case-only rename that a step  | tc-min-slotmode | Windows | - | - | left out: Windows or WSL only |
| 624 | (low, Linux) RUNNER_TEMP is mode 0700 in lci; GitHub's is 0755 | tc-min-rtmode | Linux | - | - | fixed; fixture matches GitHub |
| 625 | (low) Push payload commit messages keep trailing spaces and tabs; GitHub trims all trailing whitespa | td-min-trail | Linux | - | - | fixed; fixture matches GitHub |
| 626 | (low) `GITHUB_EVENT_PATH` file bytes differ: `&lt;`, `>`, `&` are written as `\u003c`, `\u003e`, `\u002 | td-min-esc2, qy-evnel | Linux | 2026-12-15 | - | fixed; **a case of a later comment still differs** (`qy-evnel`) |
| 627 | (low) Push payload keeps a commit message of any length; GitHub cuts `commits[].message` and `head_c | td-min-long2, td-min-long3 | Linux | - | - | fixed; fixture matches GitHub |
| 628 | Step `continue-on-error: ${{ steps.&lt;own id>.outputs.X }}` does not see the outputs the failing step  | te-min-selfcoe, te-min-selfcoe2 | Linux | - | - | fixed; only names of called jobs, key order or legs that GitHub does not list differ |
| 629 | Job `environment:` name expression that fails (fromJSON error, object, array) runs green in lci; Git | tf-min-envname, sp-min-envkeys | Linux | 2026-12-14 | - | fixed; **a case of a later comment still differs** (`sp-min-envkeys`, `sp-env`) |
| 630 | Job `environment.url` expression that fails (bad fromJSON, steps output, object) passes in lci; GitH | tf-min-envurl | Linux | - | - | fixed; fixture matches GitHub |
| 631 | (low, Windows) Drive-relative working-directory (`C:`, `D:`, `D:a`) is joined to the workspace and f | tg-min-drivewd | Windows | 2026-12-14 | - | left out: Windows or WSL only |
| 632 | A file command file still held by another process at step end (Windows: open for write; Linux: exclu | th-min-held, th-min-flock, rs-min-pathdir | Linux | 2026-12-14 | - | fixed for a held file; **`GITHUB_PATH` replaced by a directory** (our comments on #243) |
| 633 | --isolate: checkout `sparse-checkout` lines starting with `-` go after `--`; actions/checkout passes | tl-min-sparsedash | Linux | - | - | fixed; newer git on GitHub |
| 634 | A job id or step id that starts with `__` runs in lci; GitHub refuses the file ("IDs starting with ' | tk-min-dunder | Linux | - | - | fixed; fixture matches GitHub |
| 635 | A whitespace-only dispatch input value is a given value in lci; GitHub reads it as no value (default | ti-min-wsinput | Linux | 2026-12-14 | - | fixed; fixture matches GitHub |
| 636 | (main only, Windows) A second `uses:` of the same action in other letter case fails the job: "copy t | wz-min-runnum | Windows | - | - | left out: Windows or WSL only |
| 637 | (main only) setup-go v7: `go-version: 1.22rc1` (or go.mod `go 1.22rc1`) matches no version; GitHub v | wx-v7-native | Linux | - | - | fixed (gap `version-mismatch`) |
| 639 | (main only) A call refused at plan time (missing required input with a default, malformed local `use | yb-min-reqdef, yb-min-baduses, qv-min-callstop | Linux | 2026-12-15 | TP 4b225af1, TS be10d2c9 | fixed; **a wrong type found at plan time stops the whole run** (our comment, #1044) |
| 640 | (main only) Post of a node action with pre: in a remote composite 2+ levels deep gets with: from the | ys-min-deeppost | Linux | - | - | fixed; fixture matches GitHub |
| 641 | (main only) Post steps run out of order: the post of a local action inside a remote composite runs b | ys-life2 | Linux | - | - | fixed; only the place of the pre and post rows |
| 642 | (main only) Toolkit cache: a cache under the per-job RUNNER_TEMP is saved but not found in a later j | zi-min-toolkit-cache, zj-min-rust-cache | Linux | - | - | not verified: the download host is refused here |
| 644 | setup-node shim on v1/v2 tags: ignores the deprecated `version:` input, and applies `cache:` before  | sd-min-nodever, sd-min-nodein | Linux | - | - | fixed; fixture matches GitHub |
| 645 | setup-node shim reads `node-version-file` with the v4.0.2+ parser on every tag: v3.0-v3.4 and v4.0.0 | sd-min-nodefile | Linux | - | - | fixed (gap `version-mismatch`) |
| 646 | setup-python shim on v2-v4.5 tags: no `3.x` default on v2/v3; applies python-version-file, allow-pre | sd-min-pydef, sd-min-pyold | Linux | - | - | fixed; the host Python fits `3.x` |
| 647 | (low) setup-python: a pyproject.toml whose requires-python (or poetry python) is not a string passes | sd-min-pytoml | Linux | - | - | fixed; the host Python fits `3.x` |
| 648 | setup-java shim on v1/v2 tags: `@v1` without `distribution` fails (GitHub v1 installs Zulu); `cache: | sd-min-javaold | Linux | - | - | fixed (gap `version-mismatch`) |
| 649 | (low) setup-go shim on v3.0-v3.2: `architecture:` (an input from v3.3.0) gives a version-mismatch wa | sd-min-goarch | Linux | - | - | fixed; fixture matches GitHub |
| 650 | (main only) Built-in mask patterns match more than GitHub's: a token, JWT, `Bearer` or `pwd=` inside | sb-min-rxover | Linux | - | - | fixed; fixture matches GitHub |
| 664 | task_cache: a script named in `defaults.run.shell` (job or workflow level) is not a key file; a chan | si-task, si-task2 | Linux | - | - | fixed; GitHub cancelled the job, both red |
| 671 | (low, Windows) A custom shell program (`.cmd`) whose path is longer than 260 characters runs in lci; | sl-min-longshell | Windows | - | - | left out: Windows or WSL only |
| 672 | (low, Windows) A custom shell program written as `%ComSpec%` or as a rooted path without an extensio | sl-min-shellprog | Windows | - | - | left out: Windows or WSL only |
| 674 | Linux: each step is a process-group and session leader (GitHub: in the runner's group), so `exec set | sm-min-setsid | Linux | - | - | fixed; fixture matches GitHub |
| 733 | Leg cache: a needed job runs again (its ignored files changed), but the job that needs it keeps its  | re-min-needrun | Linux | - | - | fixed; the steps of the body by hand |
| 734 | Leg cache: `defaults.run.working-directory`/`shell` that read `github.run_attempt` are not keyed; `- | re-min-wdattempt | Linux | - | - | fixed; by hand with `--rerun last` |
| 771 | setup-java shim does not download a JDK: a java-version matrix runs on one host JDK (gap) and a host | - | Linux | - | - | fixed; 17 and 25 are downloaded |
| 777 | setup-java shim does not put JAVA_HOME/bin on PATH, and a java from GITHUB_PATH fails the step (GitH | - | Linux | - | - | fixed; `JAVA_HOME/bin` is first on PATH |
| 779 | action.yml input `deprecationMessage` that is a number, boolean, sequence or mapping runs in lci; Gi | qa-min-deprtype | Linux | - | - | fixed; fixture matches GitHub |

## Filing (orchestrator)
- nq1 has the cause of #1133: posted there as a comment, title of #1133 widened. issues-nq.json stays as the draft and is NOT filed. Comments on #162, #104, #71, #37, #59, #89, #536. All repeated on e0abca6 (nq1 and #162 also on 5b2d0a9).
- The 61 later-comment cases on closed issues have no open issue of their own yet: decision of the owner.
