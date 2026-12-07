"""Print docker/metadata-action outputs as DIFF:: markers. Env: P (prefix), OUTCOME, VERSION, TAGS, LABELS, JSON."""
import json, os

p = os.environ['P']
e = os.environ.get
print(f"DIFF::{p}_outcome={e('OUTCOME', '')}")
print(f"DIFF::{p}_version={e('VERSION', '')}")
tags = [t for t in (e('TAGS') or '').splitlines() if t]
print(f"DIFF::{p}_tags={','.join(tags)}")
for line in (e('LABELS') or '').splitlines():
    if '=' not in line:
        continue
    k, v = line.split('=', 1)
    if k.endswith('.created'):
        continue
    print(f"DIFF::{p}_label_{k.rsplit('.', 1)[-1]}={v}")
j = e('JSON') or ''
if j:
    try:
        d = json.loads(j)
        print(f"DIFF::{p}_json_keys={','.join(sorted(d))}")
    except ValueError as x:
        print(f"DIFF::{p}_json_err={x}")
print(f"DIFF::{p}_env_version={e('DOCKER_METADATA_OUTPUT_VERSION', '<unset>')}")
