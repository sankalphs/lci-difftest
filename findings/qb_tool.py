"""QB helper: summarize lci plan JSON, list GitHub push runs of a SHA.

Usage:
  python findings/qb_tool.py plan <plan.json>         -> one line: run workflows, diff_base, notes
  python findings/qb_tool.py gh <sha> [<branch|tag>]  -> workflows GitHub started for the SHA (push events)
"""
import json
import subprocess
import sys

REPO = "sankalphs/lci-difftest"


def plan(path):
    d = json.load(open(path, encoding="utf-8"))
    if not d.get("ok", True) and "result" not in d:
        print("ERROR", json.dumps(d.get("error"))[:400])
        return
    r = d["result"]
    g = r.get("git", {})
    run = sorted(w["name"] for w in r["workflows"] if w["status"] == "run")
    print("RUN:", ",".join(run))
    print("git:", {k: g.get(k) for k in ("branch", "upstream", "diff_base", "changed_files", "changed_known") if k in g})
    for w in sorted(r["workflows"], key=lambda w: w["name"]):
        print(f"  {w['name']:7} {w['status']:4} {w.get('reason',''):12} {w.get('filter','')}: {'; '.join(w.get('filter_notes') or [])[:160]}")


def gh(sha, ref=None):
    out = subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs?head_sha={sha}&per_page=100"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    d = json.loads(out)
    rows = []
    for r in d.get("workflow_runs", []):
        if ref and r["head_branch"] != ref:
            continue
        rows.append((r["name"], r["event"], r["head_branch"], r["status"], r["conclusion"], r["id"]))
    names = sorted(x[0] for x in rows if x[1] == "push")
    print("GH:", ",".join(names), f"(total {d.get('total_count')})")
    for x in sorted(rows):
        print("  ", *x)


if __name__ == "__main__":
    if sys.argv[1] == "plan":
        plan(sys.argv[2])
    else:
        gh(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
