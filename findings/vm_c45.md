Found by differential testing (lci 5b2d0a9): (third-party entries in the shared tool cache): `lci tools list`, `lci cache info` and `lci cache clean --tools`
  only know `go`, `node`, `python` (`toolcache.OwnedDirs`, `CountAll`). Entries that actions write into the default
  `RUNNER_TOOL_CACHE` (julia ~0.5-1 GB, zig, deno, jq, lua, ...) are not listed, not counted and never cleaned; only
  `lci uninstall --purge` removes them (default root). The user has no lci command to find or repair a broken entry
  (finding 1, the #499 comment above).
