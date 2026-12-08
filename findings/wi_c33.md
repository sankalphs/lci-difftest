One more case (found by differential testing, lci 5b2d0a9): the same holds for a node action
  inside a composite, and an inner node step without `id` gets no `GITHUB_ACTION` at all. GitHub gives every inner
  step the name of the top-level workflow step. `wi-proc`, job `comp`,
  https://github.com/sankalphs/lci-difftest/actions/runs/47992955880:
  outer step `id: c1` → inner node action `id: a` gets `GITHUB_ACTION=c1` on GitHub, `a` in lci; inner node action
  without id gets `c1` on GitHub, unset in lci. Outer step without id → `__self` on GitHub for both inner steps; lci
  `a` and unset. Both hosts. Root as #33 (and #130 for the unset case).
