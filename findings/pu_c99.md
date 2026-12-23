Checked on main e0abca6 (Linux): annotations that the runner makes for docker steps and services differ. The step and job results match.

| case | GitHub | lci |
|---|---|---|
| Dockerfile of a local action does not build (`pu-da1`, job `buildfail`) | error `Docker build failed with exit code 1` | none |
| service is unhealthy (`pu-sv1`, job `sick`) | errors `Failed to initialize container redis:7-alpine` and `One or more containers failed to start.` | none |
| image of a service does not exist (`pu-sv1`, job `noimg`) | error `Docker pull failed with exit code 1`, and a warning for each of 2 retries | none |
| bad service option (`pu-sv1`, job `badopt`) | error `Exit code 125 returned from process: file name '/usr/bin/docker', ...` | none |
| docker action gets `with: args` and `with: entrypoint` that it does not declare (`pu-da1`, job `dump`) | none | warning `Unexpected input(s) 'args', 'entrypoint', valid inputs are [...]` |
| action that is only a Dockerfile, with `foo` and `args` (`pu-da1`, job `forms`) | warning `Unexpected input(s) 'foo', valid inputs are ['entryPoint', 'args']` | warning `Unexpected input(s) 'foo', 'args', valid inputs are ['']` |

Runs: `pu-da1` https://github.com/sankalphs/lci-difftest/actions/runs/51266255805, `pu-sv1` https://github.com/sankalphs/lci-difftest/actions/runs/51266262044.

Repro: `python3 harness/linux_host.py all pu-da1 pu-sv1`, then `python3 findings/ph_ann.py pu-da1 pu-sv1` in sankalphs/lci-difftest.
