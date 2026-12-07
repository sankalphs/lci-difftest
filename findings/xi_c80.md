Also the key order in the name of a leg that include adds. Fixture `xi-min-mx-incname`.

- OS: both
- Fixture: `xi-min-mx-incname` (n1-n9). Also 18 random cases in `xi-fuzz2` (q002, q006, q010, q016, q018, q027, q037, q047, q050, q056, q076, q103, q106, q123, q126, q127, q132, q145) and `xi-fuzz1` c050.

The files are as in finding 1 (same step). `n1.yml` has this `matrix:` line:

```yaml
      matrix: {b: [1], a: [2], include: [{z: 9, a: 5, b: 6}]}
```

- Expected (GitHub): `n1 (5, 6, 9)`, so `a`, `b` (vector keys, in entry order, not matrix order), then `z`. https://github.com/sankalphs/lci-difftest/actions/runs/47740319336. Also n5 `{a: [x], include: [{c: 1}, {c: 2, a: q}]}` gives `n5 (q, 2)` (https://github.com/sankalphs/lci-difftest/actions/runs/47740319332). n9 `{d: 4, c: 2, a: q}` gives `(q, 4, 2)`. A key that an earlier include added is not a vector key (n3/n5). An include-only matrix has no vector keys, so the entry order stays (n8, xi-fuzz1 c026: matches).
- Actual (lci): `n1 (9, 5, 6)`, `n5 (2, q)`, `n9 (4, 2, q)`: the plain entry order.
- Likely cause: `internal/planner/matrix.go:179-197` builds the new combo's `order` from `includeKeys[i]` (entry order). `legName` (matrix.go:442) prints `cb.order`. A fix puts the keys of `vals` first (entry order), then the others.
- Impact: display names only, but required status checks and `lci` job selection by name use them.
- Duplicate check: #80 is the fromJSON include order (sorted vs JSON order). This is the YAML include rule for a new combination. A comment on #80 would also fit.

lci version: 5b2d0a9 (Windows and WSL, same result).
