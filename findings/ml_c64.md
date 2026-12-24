The **post** step of a JavaScript action in a local composite action still has no `GITHUB_ACTION_PATH`. On GitHub it has the folder of the composite action, as in the main step.

GitHub https://github.com/sankalphs/lci-difftest/actions/runs/51491880406 (`ml-path1`, marker `nestpost_g`): `"GITHUB_ACTION_PATH": "<workspace>/./comp"`, in the host job and in the container job. lci: the variable is missing in both; in the main step it is there.

lci main e0abca6, Linux (Ubuntu 24.04). In 5b2d0a9 the variable is missing in the main step too, so the fix reached only the main step.
