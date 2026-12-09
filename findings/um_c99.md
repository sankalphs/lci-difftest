Found by differential testing (lci 5b2d0a9): upload-artifact `retention-days: 400` (above the repo maximum 90): GitHub warns `Retention days cannot be
  greater than the maximum allowed retention set within the repository. Using 90 instead.`; lci writes only a
  notice (`retention-days is not applied ...`). download-artifact `artifact-ids: "<id>,<id>"` (one ID twice): GitHub
  warns `Could not find the following artifact IDs: ` (empty list, a quirk of `artifacts.length <
  artifactIds.length`); lci gives no warning. The other shim warnings (no files found, missing IDs) exist in the
  lci step log as `##[warning]` but are not in `result.json` annotations (already in #99). Fixture um-opts, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48235858414 (`python findings/o_annot_cmp.py um-opts`).
