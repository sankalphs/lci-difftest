zt-min-review: not a push fixture (the harness cannot run it).
Branch zt-prr (PR #24 of sankalphs/lci-difftest, closed) had zt-pr.yml and zt-events.yml (85c171a);
zt-review.yml here is a reduction of zt-events.yml (its pull_request_review part) and did not run by itself.
review-edited.event.json is the real payload of GitHub run 47724237271 (pull_request_review, edited).
lci: clone zt-prr, detach at merge commit b635609, `lci run --json --event-file review-edited.event.json`
(harness/zo_local.py ... ef <payload>). lci plans it as pull_request: runs zt-pr.yml, skips zt-review.yml.
