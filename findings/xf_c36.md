Also for a called job that times out:

- OS: both. Fixture `xf-reuse`, run https://github.com/sankalphs/lci-difftest/actions/runs/47736332214.
- The called job `inner` (timeout 1 min) sets output `o=set`, then times out (`cancelled`). GitHub: `needs.call.outputs.o=set` in the next job; lci: empty. The call job is also listed as `skip:if-false` in lci. This is #36 (failed call) with a cancelled call. Suggest a comment on #36, no new issue.

lci version: 5b2d0a9 (Windows and WSL).
