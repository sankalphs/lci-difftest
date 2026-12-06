"""Runner context checks. argv: tag. Reads RC (toJSON(runner)) and CTX_* from env."""
import json
import os
import re
import sys

tag = sys.argv[1]
rc = json.loads(os.environ["RC"])
print(f"DIFF::{tag}_runner_keys=" + ",".join(sorted(rc)))
print(f"DIFF::{tag}_runner_debug=[{rc.get('debug', '<absent>')}]")


def same(a, b):
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


for ctx, envn in [("temp", "RUNNER_TEMP"), ("tool_cache", "RUNNER_TOOL_CACHE"), ("workspace", "RUNNER_WORKSPACE"),
                  ("name", "RUNNER_NAME"), ("os", "RUNNER_OS"), ("arch", "RUNNER_ARCH"),
                  ("environment", "RUNNER_ENVIRONMENT")]:
    v = rc.get(ctx)
    e = os.environ.get(envn)
    print(f"DIFF::{tag}_ctx_eq_env_{ctx}={v is not None and e is not None and same(str(v), e)}")

temp = os.environ["RUNNER_TEMP"]
print(f"DIFF::{tag}_temp_exists={os.path.isdir(temp)}")
guid = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
ents = sorted(guid.sub("G", n) for n in os.listdir(temp)) if os.path.isdir(temp) else []
print(f"DIFF::{tag}_temp_entries=" + ",".join(ents))
tc = os.environ.get("RUNNER_TOOL_CACHE", "")
print(f"DIFF::{tag}_tool_cache_exists={os.path.isdir(tc)}")
print(f"INFO::{tag}_tool_cache_entries={len(os.listdir(tc)) if os.path.isdir(tc) else -1}")
ws = os.environ["GITHUB_WORKSPACE"]
print(f"DIFF::{tag}_workspace_parent_is_runner_workspace={same(os.path.dirname(ws), os.environ.get('RUNNER_WORKSPACE', ''))}")
print(f"DIFF::{tag}_temp_in_runner_workspace_parent="
      f"{same(os.path.dirname(temp), os.path.dirname(os.environ.get('RUNNER_WORKSPACE', '')))}")
print(f"DIFF::{tag}_CI={os.environ.get('CI')}")
print(f"DIFF::{tag}_GITHUB_ACTIONS={os.environ.get('GITHUB_ACTIONS')}")
print(f"DIFF::{tag}_RUNNER_DEBUG={os.environ.get('RUNNER_DEBUG', '<unset>')}")
