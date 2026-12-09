Found by differential testing (lci 5b2d0a9): (closed): `.nvmrc` = `#pinned\n20.18.0` — the regex takes `#pinned` on both; GitHub fails
  `Unable to find Node version '#pinned'`, lci 5b2d0a9 passes with `##[notice]cannot read the version request "#pinned"` (c1).
