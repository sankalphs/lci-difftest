import json, os, sys
T = sys.argv[1]; e = os.environ
P = lambda k, o: print("DIFF::%s_%s=%s" % (T, k, json.dumps(o, ensure_ascii=False)))
P("args", sys.argv[2:]); P("in", {k[6:]: v for k, v in sorted(e.items()) if k.startswith("INPUT_")}); P("e", {k: v for k, v in sorted(e.items()) if k[:2] in ("F_", "R_", "JW")})
P("g", {k: e.get(k) for k in ("GITHUB_WORKSPACE", "RUNNER_TEMP", "RUNNER_TOOL_CACHE", "RUNNER_WORKSPACE", "GITHUB_EVENT_PATH", "GITHUB_ACTION_PATH", "HOME", "GITHUB_OUTPUT")})
P("ls", sorted(os.listdir("/github")))
