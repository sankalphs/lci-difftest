# ui-sum1

Step summary cases. The `dumper` post step prints the raw summary bytes (`DIFF::raw.<case>`) and the runner's
masked upload copy (`SCRUB::<case>`, the `<summary>-scrubbed` file) of every recorded step summary.
Planted failures: `c-fail` (continue-on-error), `c-timeout` (step timeout), job `fail` fails on purpose,
job `big` writes summaries over 1 MiB.
