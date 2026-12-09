# UY: size and count limits (lci 5b2d0a9, Windows + WSL vs GitHub)

No new bug on 5b2d0a9. Each lci difference in this area is a known issue (#137, #99) or a GitHub runner slowdown.
There are two comment candidates. One (#137) shows that main's fix under-counts job outputs: this can be a new
"(main only)" issue, as #570 and #592-#594 were. The orchestrator decides.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| uy-mask | MATCH; `uy_scan.py`: no raw value in any lci log | `cut`: GitHub cancelled (5 min timeout: about 8 s per 64 KiB line, 20-30 s per 128 KiB line); `uy_scan.py`: GitHub and lci mask every case |
| uy-io | `node`: GitHub cancelled at the 140k composite step (timeout); all markers before it match; no INPUT_ warning (#99, `uy_c99.md`) | `jobs.yml` `r`, `rc`: GitHub cancelled (300k value in `run:`, timeout), not compared (see uy-jobs2); other markers match |
| uy-jobout | ubuntu only | #137 (5b2d0a9 has no limit); GitHub data for main in `uy_c137.md` |
| uy-jobout2 | ubuntu only | #137 (same) |
| uy-jobout3 | ubuntu only | #137 (same); GitHub job `c` timed out (5 min) |
| uy-jobs2 | ubuntu only | MATCH (only report noise: lci lists the call job `call`, GitHub only `call / w`) |

GitHub runs: uy-mask 48247619315; uy-io 48247627374, 48247627473; uy-jobout 48247635599; uy-jobout2 48249530127;
uy-jobout3 48250246920; uy-jobs2 48252924907 (all https://github.com/sankalphs/lci-difftest/actions/runs/<id>).

## Comment candidates

- **#137** (job outputs over 1 MiB, closed; fixed on main by `maxJobOutputs`): main counts only 2 bytes per UTF-16 unit
  of the values (`internal/runner/leg.go:459`, `:497`; main was not run, this comes from the source). GitHub counts
  2 x UTF-8 bytes of the name and the value, plus a fixed part of 9-37. These fail on GitHub and pass on main (false
  green):
  - 174,760 x U+4E2D (main counts 349,520);
  - 263,000 x U+00E9;
  - 524,279 or 524,288 ASCII chars;
  - a 1000-char name with 524,000 ASCII chars.

  Table, runs and the suggested fix: `findings/uy_c137.md`. Reopen #137 or file a new "(main only)" issue.
- **#99** (runner-made annotations missing): on windows-latest, GitHub warns `Environment variable 'INPUT_V' exceeds the
  maximum supported length ... 32766` for each node-action input over 32766 chars (main and post step). lci gives no
  annotation, on 5b2d0a9 and on main. Details: `findings/uy_c99.md`.

## Notes

- Installed lci is 5b2d0a9 (Windows and WSL). `D:\Coding\lci` is main (4e2d132b). 5b2d0a9 has no job-output limit
  (`git show 5b2d0a9:internal/runner/leg.go` has no `maxJobOutputs`), so the over-limit cases are #137 as filed.
- actions/runner limits (src, shallow clone 2026-12-09, deleted after):
  - Handler.cs `_environmentVariableMaximumSize = 32766` (Windows warning for INPUT_* and PATH);
  - Constants `CompositeActionsMaxDepth = 9`;
  - CreateArtifactsFileCommand 1 MiB / 500 subjects (ADR 0119);
  - FileCommandManager summary 1 MiB;
  - ExpressionConstants MaxLength 21000 / MaxDepth 50 (#134);
  - ExecutionContext issue caps 10 / 4096 (#203);
  - CompositeActionHandler `MaxDisplayNameLength = 1000` (display only).
- GitHub is slow with big values. These GitHub jobs hit `timeout-minutes: 5`. The cancellations are not lci bugs:
  - lines of 64-128 KiB with a mask registered;
  - a `run:` script that holds a 300,000-char job output;
  - a composite step whose `with:` holds 140,000 chars on windows-latest;
  - a step whose `run:` compares 7 big job outputs with `!= ''`.
- lci cuts a log line over 64 KiB into pieces of at most 64 KiB in the step log; GitHub keeps one line. This is the known
  64 KiB log cut (Sathvikar01/lci#468, Sathvikar01/lci#560), not a new finding. Masking is not affected.
- Memory: free commit memory was 5.8-7.5 GB before each run. No lci run was slow or big (each under 15 s).
- Drivers: `findings/uy_gen.py` (generates uy-io, uy-jobout, uy-jobout2, uy-jobout3), `findings/uy_scan.py` (scans the
  GitHub and lci logs of uy-mask for raw values; prints only tags and counts). The scan needs the lci clones, which are
  deleted now: rerun the harness first.

## Checked and matching

| case | fixture / job | result |
|---|---|---|
| `::add-mask::` value that starts at byte 65500-65540, 131060 or 131070 of one line, on stdout and stderr | uy-mask `cut` | GitHub (both OSes) and lci (Windows, WSL): masked, no raw value in the logs |
| mask value split over two writes near byte 65536 | uy-mask `cut` | masked on all sides |
| 70,000-char mask value: alone, after 65,000 bytes, in a 141 KB line, on stderr | uy-mask `long` | masked on all sides; `long_len=70000` |
| multi-line mask (`%0A`); second line after 65,530 bytes | uy-mask `ml` | each line masked on all sides |
| 3000 masks; 20,000 lines with 2 masks each | uy-mask `many` | 40,000 `***` on all sides; no raw value |
| node action input of 40k / 100k / 140k chars | uy-io `node` | lengths and sha256 match; Linux 140k fails to start on both (E2BIG); Windows runs on both |
| 1000 `with:` keys (and 1000 declared inputs with default '') | uy-io `node`, `envbig` | `k=1000` on all sides (declared defaults become INPUT_ vars on both) |
| node action output of 200,000 chars, read in `run:` | uy-io `node` | `200000 True` |
| GITHUB_STATE of 100 and 140,000 chars, read by the post step | uy-io `node`, `state` | 100: match; 140k: the Linux post step fails on both (job failure); the Windows post step reads 140000 on both |
| composite input of 140k chars in the script text and in `env:` | uy-io `node` | Linux: script 140000 and env failure on both; Windows: GitHub timed out before the step |
| GITHUB_ENV value of 140,000 chars; later run and node steps; step `env:` override; reset through GITHUB_ENV | uy-io `envbig` | Linux: run and node steps fail (E2BIG), override step runs, reset works (`s5=5 failure,failure,success`) on both; Windows: all run on both |
| `toJSON(fromJSON(250 KB mixed JSON))`, `join()` of 40,000 strings, `toJSON(x.items.*)` | uy-io `expr` | length, sha256 and 8 part hashes equal on all 4 sides (580 KB, 430 KB, 503 KB) |
| 1200 job outputs read with `toJSON(needs.p.outputs)`; 100,000-char output through 2 `needs` hops; 100,000-char reusable-call output (in `env:`) | uy-jobs2 `r` | `r_keys=1200`, key hash, both 100k values: length and sha256 equal |
| job output size under the limit: 524,000 ASCII, 250-char name, 87,381 CJK, 300,000 `"` | uy-jobout* | pass on GitHub and lci |

## Ruled out

- Not compared, because GitHub timed out: a 300,000-char job output through two hops and through a reusable call in
  `run:` text (uy-io `r`, `rc`). uy-jobs2 compared the same chain with 100,000 chars in `env:`.
- Covered by earlier children (not rerun):
  - YK: 513 jobs, needs fan-in 300, 1501 steps.
  - V, YK, YU: 10,000 step outputs, 1000-char output names, 3 MiB step output, GITHUB_ENV values of 30k-140k chars,
    5000 env vars, 500 GITHUB_PATH entries, PATH over 32766 chars, 40 KB scripts, 16-40 MiB output.
  - #135: matrix of 256/257 legs. #137: job outputs over 1 MiB. #134: expression and template size. #242: a command
    over 1 MiB. Cache keys of 512 chars and 10 keys: lci copies actions/cache checkKey.
- Not tested, because GitHub hangs or is very slow there (YU, YK): 1 MiB GITHUB_ENV, 1 MB log lines, 1 MiB step summary.
  Also not tested: 500/501 artifacts per job (too many GitHub minutes).
