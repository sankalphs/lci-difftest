# lci-difftest

Fixtures with planted bugs. Each fixture runs on real GitHub Actions (branch `fx/<name>`),
with lci on Windows and with lci in WSL (Ubuntu). `harness/difftest.py all <name>` compares
job conclusions, step conclusions, failing exit codes and `DIFF::key=value` log markers.
Results: `out/<name>/report.md`.
