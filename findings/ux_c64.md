Found by differential testing (lci 5b2d0a9): (node action in a composite: no GITHUB_ACTION_PATH): side effect: a user `GITHUB_ACTION_PATH` from the
  composite inner step `env:` reaches the inner node action in lci; GitHub replaces it with the composite's path
  (`compcn_GITHUB_ACTION_PATH`, `cstepcn_GITHUB_ACTION_PATH`: GitHub `runner`, lci `cenv`).
