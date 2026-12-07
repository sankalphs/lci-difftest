More cases from the YAML syntax fuzz (fixtures `xr-fuzz1`..`xr-fuzz4`):

- **#60 (negative zero)**: env `X: -0.0` GitHub `0`, lci `-0` (d23, [47754735481](https://github.com/sankalphs/lci-difftest/actions/runs/47754735481)).
- **#60**: also env `X: -0` GitHub `0`, lci `-0` (n33, [47759737886](https://github.com/sankalphs/lci-difftest/actions/runs/47759737886)).

lci version: 5b2d0a9 (Windows and WSL, same result).
