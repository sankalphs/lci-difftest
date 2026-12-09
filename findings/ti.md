# Findings ti: workflow_dispatch inputs and tag push replay (GitHub vs lci)

lci versions: Windows `lci 0.0.0-dev+5b2d0a9 (5b2d0a9df5d2..., windows/amd64)`, WSL Ubuntu-26.04 `lci` 5b2d0a9 (linux/amd64).
Driver: `findings/ti_tool.py` (Windows then WSL, one lci run at a time, private `LCI_STATE_DIR`/`LCI_ACTIONS_DIR`
under %TEMP% and /tmp, `--parallel 1`, http.postBuffer 1 MiB, free commit memory checked before each run).
Dispatch cases: `python findings/ti_tool.py disp ti-disp findings/ti_cases_<x>.json` (q_dispatch case format).
Tag pushes: `python findings/ti_tool.py tag ti-tag <tag> [annot:<msg>] [commit:<msg>]`.

## 1. A whitespace-only dispatch input value is a given value in lci; GitHub reads it as no value (default, null, or 422 for a required input)

- OS: both (Windows and WSL legs give the same result). lci 5b2d0a9. Main 4e2d132b still has it:
  `internal/planner/inputs.go` (`DispatchInputs`) treats only `v == ""` as no value (#110 fix); `"   "` stays a value.
- GitHub evidence (REST dispatch, `POST .../actions/workflows/<file>/dispatches`, values as JSON strings):
  - Required string `rs` with `"   "`, `"\t\r\n"` or `" "` (NBSP): HTTP 422 `Required input 'rs' not provided`.
    Required boolean `rb: " "`: 422 `Required input 'rb' not provided`. Required choice `rc: " "`: 422 `Required input 'rc' not provided`.
    `"​"` (zero-width space, not .NET white space) is a value: run https://github.com/sankalphs/lci-difftest/actions/runs/48280402651 (matches lci).
  - Optional inputs, run https://github.com/sankalphs/lci-difftest/actions/runs/48280338814 (`s: "   "`, `sd: "   "` with default `abc`,
    `nt: "\t"` with default `nt`, `my-in: " \n "` with default `kebab`): `inputs.s` = `null`, `inputs.sd` = `"abc"`, `inputs.nt` = `"nt"`,
    `inputs.my-in` = `"kebab"`; the payload `inputs` has no `s` key. The given blanks are dropped.
  - Boolean `b: "  "`, `bd: " "` (default true): run 48280338769 is green with `inputs.b` = `false`, `inputs.bd` = `true`.
    Choice `c: "  "`, `cd: " "` (default green): run 48280338398, `inputs.c` = `null`, `inputs.cd` = `"green"`.
    Number `n: "  "`, `nd: " "` (default 5): run 48280338689, `inputs.n` = `null`, `inputs.nd` = `"5"`.
  - Defaults too: `wd: {type: string, default: '   '}` with no value, run https://github.com/sankalphs/lci-difftest/actions/runs/48283878085:
    `inputs.wd` = `null`, no `wd` key in the payload. `wd: {type: string, required: true, default: ' '}` with no value: HTTP 422
    `Required input 'wd' not provided` (as #457 for `default: ''`).
- Actual (lci `--event workflow_dispatch --inputs @f`, same values):
  - Blank defaults: `inputs.wd` = `"   "` (payload `"wd": "   "`); the required input with `default: ' '` runs green (false green).
    Main 4e2d132b: `in.Default == ""` checks only the empty default (inputs.go, required check and `dispatchDefault`).
  - Required `rs: "   "` / `"\t\r\n"` / `" "`: the run starts and is green with `inputs.rs` = the blanks (false green: GitHub refuses the dispatch).
  - Optional strings keep the blanks: `inputs.sd` = `"   "` (GitHub `"abc"`), `inputs.nt` = `"\t"`, `inputs.my-in` = `" \n "`, `inputs.s` = `"   "`.
  - Boolean/choice/number blanks: exit 2 `usage.flag_value` `input b is boolean: "  " is not true or false` (also `c is choice`,
    `n is number`, required `rb`/`rc`): lci refuses a dispatch that GitHub runs with the defaults (false red).
- Minimal fixture `fixtures/ti-min-wsinput` (branch fx/ti-min-wsinput), two files:

  ```yaml
  # .github/workflows/ti-min-wsd.yml (ti-min-wsr.yml is the same with `r: {type: string, required: true}`)
  name: ti-min-wsd
  run-name: q ${{ inputs.case }}
  on:
    push:
    workflow_dispatch:
      inputs:
        case: {type: string, default: x}
        d: {type: string, default: abc}
  jobs:
    show:
      if: github.event_name == 'workflow_dispatch'
      strategy:
        fail-fast: false
        matrix:
          os: [ubuntu-latest, windows-latest]
      runs-on: ${{ matrix.os }}
      steps:
        - shell: bash
          env:
            V: ${{ toJSON(inputs.d) }}
          run: echo "DIFF::d=$V"
  ```

  - `d: "   "`: GitHub https://github.com/sankalphs/lci-difftest/actions/runs/48285020278 prints `DIFF::d="abc"` (both OS);
    lci (Windows and WSL) prints `DIFF::d="   "`.
  - `r: "   "`: GitHub HTTP 422 `Required input 'r' not provided`; lci runs both legs green.
  - Repro: `lci run --event workflow_dispatch --workflow ti-min-wsr.yml --inputs '{"r":"   "}'` (green);
    `echo '{"ref":"fx/ti-min-wsinput","inputs":{"r":"   "}}' | gh api -X POST repos/<o>/<r>/actions/workflows/ti-min-wsr.yml/dispatches --input -` (422).
- Expected: a value or default that has only blanks is no value: the default applies, else null; a required input is refused
  ("not provided"). Measured blanks: space, tab, CR LF, NBSP (U+00A0). U+200B is a value.
- Likely cause: main 4e2d132b `internal/planner/inputs.go:42` (`ok && v == ""`), `:46` (`in.Default == ""` for required) and
  `:104` (`dispatchDefault`, `in.Default == ""`) compare with `""` only. `internal/cli/cmd_plan.go:146` trims only the whole
  `--inputs` text. 5b2d0a9 has no empty-value check at all (that part is #110).
- Severity: medium (false green for a required input; wrong value for string inputs with a default; false red for typed inputs).
- Duplicate check: #110 (closed 2026-12-08) covers only `''`; its fix keeps blanks as values. #457 is `default: ''`. Searches
  "whitespace", "blank input", "trim input", "spaces input", "not provided", "dispatch whitespace" on sankalphs/lci and
  Sathvikar01/lci: no match (nearest: #332, #549 trim other fields).

## Fixtures

| fixture / case | windows | linux |
|---|---|---|
| ti-disp--def | #110 (no-default `null` vs `""`, payload keys), #109 (`nd` typed) | same |
| ti-disp--g1 (`n: 1e3`, hyphen/upper names, no-type inputs) | #109 (`1e3` -> `1000`, also in `github.event.inputs`), #110 (`e`) | same |
| ti-disp--g2 (`s: "  pad  "`, `n: " 7 "`) | #109 (`" 7 "` -> `7`), #110; `"  pad  "` kept on both | same |
| ti-disp--n0x (`n: 0x10`) | #109 (lci refuses, GitHub runs) | same |
| ti-disp--cblank (`c: " blue"`) | MATCH (both refuse) | MATCH |
| ti-disp--bupper (`b: TRUE`) | #111 (GitHub 422, lci runs) | same |
| ti-disp--req-all | #110 (`re` environment no default: `""` vs `null`) | same |
| ti-disp--req-norb / req-norc | MATCH (both refuse a missing required boolean / choice) | MATCH |
| ti-disp--req-ws, ws-req-tab, ws-req-nbsp | finding 1 (GitHub 422, lci green) | same |
| ti-disp--ws-req-zwsp | #110 (`re`) only; U+200B is a value on both | same |
| ti-disp--ws-opt, ws-bool, ws-choice, ws-num, ws-req-bool, ws-req-choice | finding 1 | same |
| ti-disp--none (`inputs: {}`) | #110 (`github.event.inputs` `{}` vs `null`) | same |
| ti-disp--wsdef (`default: '   '`), wsreq (`required: true, default: ' '`) | finding 1 | same |
| ti-min-wsinput--min-d, min-r (minimal) | finding 1 | same |
| ti-tag--tag-fxtag-ti-v1 (lightweight, head of fx/ti-tag) | #271 (`event.base_ref` null), #58 (`GITHUB_BASE_REF`/`HEAD_REF` unset); selection MATCH (10 workflows) | same |
| ti-tag--tag-fxtag-ti-v2 (annotated) | #58 only (`base_ref` null on both); selection MATCH | same |
| ti-tag--tag-fxtag-ti-rel/v3 (name with `/`) | #271, #58; selection MATCH (7: `*` does not match `/`) | same |
| ti-tag--tag-fxtag-ti-ign1 | #271, #58; selection MATCH (7) | same |
| ti-tag--tag-fxtag-ti-x-rc1 (planted rc failure) | #271, #58; selection MATCH (7), planted exit 4 on both | same |
| ti-tag--tag-fxtag-ti-sk (tagged commit message `[skip ci]`) | #433: GitHub starts no run, lci runs 8 workflows | same |
| ti-tag--tag-fxtag-ti-skm (annotated tag message `[skip ci]`, plain commit) | #58 only; GitHub runs 8 workflows, as lci | same |

GitHub tag runs: v1 https://github.com/sankalphs/lci-difftest/actions/runs/48280780309, v2 48281240419, rel/v3 48281689507,
ign1 48282123210, x-rc1 48282544726, skm 48283287832 (one run per workflow; the rest in `out/ti-tag--tag-*/gh.json`).

## Comment candidates

- None. #433 (closed 2026-12-08, after 5b2d0a9) is fixed on main for tag pushes too (`workflow.SkipMarker` covers every push,
  head commit message only); GitHub agrees: a `[skip ci]` commit starts no tag-push run, a `[skip ci]` annotated tag message
  on a plain commit does. #110 and #457 (closed after 5b2d0a9) are the empty-string half of finding 1; the fix keeps blanks.

## Notes

- A workflow file that has only `on: workflow_dispatch` (or a push trigger with a filter that never matches) is not registered on
  GitHub when it is only on a non-default branch: `gh workflow run` gives HTTP 404 `workflow ... not found on the default branch`.
  The ti-disp workflows have a plain `push:` trigger; their jobs have `if: github.event_name == 'workflow_dispatch'`, so the
  push run is a run with skipped jobs that registers the file.
- Windows only, lci-only behavior (no GitHub run to compare): in a clone where the tag is a loose ref, `lci plan --tag FXTAG-TI-V1`
  (only `fxtag-ti-v1` exists) is accepted, replays `refs/tags/FXTAG-TI-V1` and filters with that case (2 of 10 workflows run).
  NTFS ref lookup is case-insensitive (the #338 root); a fresh clone has packed tags and refuses the name. `--tag refs/tags/<t>`
  is read as `<t>`; `--tag tags/<t>` is refused. Not reported.
- Tag pushes went one at a time (GitHub creates no events for more than 3 tags in one push).

## Checked and matching

- `INPUT_*` env vars (`INPUT_S`, `INPUT_CASE`, `INPUT_MY-IN`, ...) are not set in run steps of a dispatch run on both.
- `inputs.my-in` / `github.event.inputs.my-in` (hyphen), `inputs.UPin` and `inputs.upin` (case-insensitive lookup), inputs without
  `type:` (string), `format('{0}', inputs.b)`, `inputs.b == true`, `inputs.b == 'true'`, `!inputs.b`, `!github.event.inputs.bf`
  (string `"false"` is truthy), `inputs.b && 'yes' || 'no'`, step `if: inputs.b` (planted exit 3), boolean no-default = `false`,
  `toJSON(inputs)` and `toJSON(github.event.inputs)` values (sorted), choice value with a leading blank refused by both,
  missing required boolean/choice refused by both.
- Tag push selection (fixture ti-tag, 12 workflows, 6 tags with runs): `tags: ['fxtag-ti-*']` (not `rel/v3`), `fxtag-ti-**`,
  `!` exclude then re-include by order (`fxtag-ti-x-rc1`), `!` exclude only, `tags-ignore`, `branches` + `tags`,
  `branches-ignore` + `tags`, branch-only `branches` and `branches-ignore: ['**']` (no tag run), `paths` and `paths-ignore: ['**']`
  with tags (paths not evaluated), plain `on: push`. All MATCH on both hosts.
- Tag contexts (values read from gh.json, linux.json and windows.json for v1, v2, rel/v3): `github.ref`, `ref_name` (also
  `fxtag-ti-rel/v3`), `ref_type`, `ref_protected` `false`, `GITHUB_REF_PROTECTED` `false`, `github.base_ref`/`head_ref` `""`,
  `event.ref`, `event.created/deleted/forced`, `sha == event.after` (true for lightweight, false for annotated, on both),
  `sha == head_commit.id` true, `head_commit.message`, `commits[0].message`: MATCH apart from #271 and #58.
  `ref_protected: true` (a protected tag rule) was not tested.

## Ruled out

- `n: 1e3`, `" 7 "`, `0x10`, `nd` typed `5`: #109 (closed after 5b2d0a9). `b: TRUE`: #111. No-value inputs `""` vs `null`,
  extra payload keys, `inputs: {}` giving `github.event.inputs` `{}`: #110. Tag `event.base_ref` null: #271. Unset
  `GITHUB_BASE_REF`/`GITHUB_HEAD_REF` on push: #58. `[skip ci]` tagged commit runs: #433. All fixed on main after 5b2d0a9.
- Environment inputs were only printed; no value was given (GitHub refuses an environment that does not exist, ADR 0106).
- Not rerun, covered earlier: boolean `1`/`yes` (wm.md, q.md); choice value outside the options (q.md); undeclared input
  (q.md, xp.md); 25/26 inputs (xp.md); environment input with a default or a given value (wm.md); dispatch on a tag (#422).
