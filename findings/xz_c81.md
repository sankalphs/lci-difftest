More evidence from differential testing (XZ, lci 5b2d0a9, Windows and WSL):

(lenient `fromJSON`): GitHub's runner also accepts Unicode whitespace between tokens and raw control characters inside strings. lci fails each case with `Invalid JSON`. Runs https://github.com/sankalphs/lci-difftest/actions/runs/47776550384 and https://github.com/sankalphs/lci-difftest/actions/runs/47777593972 (`json.yml`).
  - Whitespace: `fromJSON(' 1')`, `'1　'`, `'\u000b1'`, `'\u000c1'`, and a NUL after the value all give `1`. A BOM (`'﻿1'`) fails on both sides.
  - Raw control characters: `fromJSON('"<TAB>"')` gives `"\t"`, a raw LF gives `"a\nb"`, a raw NUL gives `"a\u0000b"`.
  - `fromJSON(env.HX)` with `0x10` gives `16`; #81 already lists this.
