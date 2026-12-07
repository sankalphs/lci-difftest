"""xx: every flag in `lci help --json` must be accepted, and unlisted flags refused.

Usage: python xx_flags.py <lci> <git-repo-dir>
Each call adds one extra positional argument, so a command whose flags all parse stops at
usage.unexpected_argument (or another non-unknown_flag error) before it does any work.
Prints one line per mismatch.
"""
import json, subprocess, sys

LCI, REPO = sys.argv[1], sys.argv[2]
help_ = json.loads(subprocess.run([LCI, "help", "--json"], capture_output=True).stdout)["result"]
FIRST = {"cache": ["info"], "hook": ["install"], "logs": ["pass"], "tools": ["list", "node@20"],
         "help": ["run"], "schema": ["run"]}
PROBE = ["verbose", "debug", "force", "yes", "dry-run", "output", "format", "version", "color",
         "no-cache", "remote", "isolate", "leg", "step", "events", "strict", "job", "workflow",
         "event", "parallel", "all", "local", "chain", "purge", "tail", "run", "state", "per-job",
         "no-combined", "write", "triggers", "require-check", "interval", "max-runs", "poll",
         "failed", "rerun", "require-parity", "tag", "pr", "workflow-run", "event-file", "inputs",
         "os-policy", "memory-headroom", "hosted", "actions-cache", "secret", "secret-file",
         "status", "mode", "tools", "legs", "runs", "actions", "npm", "no-color", "quiet", "cwd"]


def call(cmd, flagargs):
    args = [cmd] + FIRST.get(cmd, []) + ["x1", "x2", "x3"] + flagargs + ["--json"]
    p = subprocess.run([LCI] + args, cwd=REPO, capture_output=True, timeout=120,
                       stdin=subprocess.DEVNULL)
    try:
        d = json.loads(p.stdout)
    except Exception:
        return p.returncode, "non-json:" + p.stdout.decode(errors="replace")[:100], args
    return p.returncode, (d.get("error") or {}).get("code"), args


bad = 0
SKIP = sys.argv[3:]  # pass "uninstall" unless LCI is a throw-away copy of the binary
for c in help_["commands"]:
    name = c["name"]
    if name in SKIP:
        continue
    listed = {f["name"]: f for f in c.get("flags", [])} | {f["name"]: f for f in help_["global_flags"]}
    for fname, f in listed.items():
        if fname == "help":
            continue
        v = {"int": ["--" + fname, "1"], "string": ["--" + fname, "x"]}.get(f["type"], ["--" + fname])
        rc, code, args = call(name, v)
        if code in ("usage.unknown_flag", None) or "non-json" in str(code):
            bad += 1
            print(f"LISTED NOT ACCEPTED: lci {' '.join(args)} -> exit {rc} {code}")
    for fname in PROBE:
        if fname in listed:
            continue
        rc, code, args = call(name, ["--" + fname])
        if code != "usage.unknown_flag":
            bad += 1
            print(f"ACCEPTED NOT LISTED: lci {' '.join(args)} -> exit {rc} {code}")
print("mismatches:", bad)
