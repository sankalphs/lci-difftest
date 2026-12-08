Found by differential testing (lci 5b2d0a9): (fresh checkout git config): submodules too: GitHub runs `git submodule foreach 'git config --local gc.auto 0'`
  after a `submodules:` checkout; lci's submodule clones have no `gc.auto` (vv-sub `*.lib.cfg`, `*.rel.cfg`, both OSes).
