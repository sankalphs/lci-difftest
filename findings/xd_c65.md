Related key-order case (low, ADR 0117 limitation): fromJSON objects.

- OS: both
- Fixture: `xd-min-jsonorder2` (also `xd-fuzz2` T218, `xd-fuzz1` P053/P068/K047)

```yaml
env:
  OBJ: '{"b":1,"a":2}'
jobs:
  jo:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env:
          DIRECT: ${{ toJSON(fromJSON(env.OBJ)) }}
          PAREN: ${{ toJSON((fromJSON(env.OBJ))) }}
          OR: ${{ toJSON(false || fromJSON(env.OBJ)) }}
          AND: ${{ toJSON(true && fromJSON(env.OBJ)) }}
          STAR: ${{ join(fromJSON(env.OBJ).*, ',') }}
        run: |
          for k in DIRECT PAREN OR AND STAR; do echo "DIFF::$k=$(printf %s "${!k}" | tr -d '\n ')"; done
```

- Steps: `python harness/difftest.py all xd-min-jsonorder2`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47737575723): `DIRECT`, `PAREN`, `OR` and `AND` are all `{"b":1,"a":2}`. `STAR` is `1,2`.
- Actual (lci): `DIRECT={"b":1,"a":2}` (right), but `PAREN`, `OR` and `AND` are `{"a":2,"b":1}`, and `STAR=2,1`. In `xd-fuzz1` (https://github.com/sankalphs/lci-difftest/actions/runs/47734179060), `fromJSON(env.DOC).obj.*` lists the values in byte order of the keys, where GitHub uses the JSON order.
- Design note: ADR 0117 (`docs/decisions/0117-parity-fixes-batch-8.md`, the #588 fix) says `toJSON(fromJSON(text))` keeps the order, and "Other ways to reach an object (a context that holds a decoded object) still sort." So the sort is a documented limitation. The ADR names only contexts, not parentheses, `||`/`&&` or `.*` on fromJSON data. This is low; the orchestrator can decide between a comment on #65 and no report.
- Likely cause: `internal/expr/rewrite.go:482` `orderedJSON` keeps the order (#588) only when the `toJSON` argument starts with the `fromJSON(` token. Any wrapper falls back to act's Go map. `wildcards` (`rewrite.go:1176-1180`, `filterStart`) walks the decoded map in sorted key order.
- Duplicate check: #65 covers `X.*` order for contexts (`needs.*` random; `inputs`/`env`/`matrix`/step outputs sorted). Its text says "a needs entry is not JSON data", which suggests that JSON data is handled. This shows that fromJSON data is sorted too. Suggest a comment on #65 for the `.*` part. Searched "key order fromJSON" on both repos: #80 (matrix job names), Sathvikar01#588 (closed, the fix above), #728, #585. None covers parentheses or `||`.

lci version: 5b2d0a9 (Windows and WSL).
