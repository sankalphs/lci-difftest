Seen in a real run (lci 5b2d0a9, WSL Ubuntu-26.04), not only by hand:

- The WSL VM restarted under memory pressure while lci fetched `DeLaGuardo/setup-clojure`.
- `~/.cache/lci/actions/DeLaGuardo/setup-clojure/6d46099…` was left with all 43 files, including `action.yml` and `.lci-fetched`, at 0 bytes (data not flushed before the VM stopped).
- The next run took the entry as intact and planned the step as `unsupported:remote-action-type` (empty `action.yml`). `lein` and `clj-kondo` were then missing, and the job failed at a later step. The run gave no hint that the cache entry was broken.
- Deleting the entry fixed it; the rerun matched GitHub.

So the marker check also needs to cover a crash where the marker itself exists but every file is empty: for example write the files, fsync them, then write the marker with content (a digest) and check it, or verify that `action.yml` parses before the entry counts as cached.

Fixture: `fixtures/zm-clojure` in sankalphs/lci-difftest (run 2; GitHub https://github.com/sankalphs/lci-difftest/actions/runs/47716138525).
