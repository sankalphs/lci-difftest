"""Compare ##[error] texts of setup-node case steps: GitHub Windows job log vs lci Windows leg logs.

usage: python findings/wv_errcmp.py <fixture> <job> <gh-log-file>
"""
import json
import os
import re
import subprocess
import sys

fx, job, ghlog = sys.argv[1], sys.argv[2], sys.argv[3]
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
work = json.load(open(os.path.join(root, "out", fx, "windows.json"), encoding="utf8"))["work"]


def norm(s):
    s = re.sub(r"[A-Za-z]:\\[^ .]*lci-difftest-work\\[^ .]*|/home/runner/work/lci-difftest/lci-difftest|D:\\a\\lci-difftest\\lci-difftest", "<WS>", s)
    return s.strip()


# GitHub: per "Run actions/setup-node" group, the error lines that follow before the next group.
gh, cur = [], None
for line in open(ghlog, encoding="utf8", errors="replace"):
    line = line.rstrip("\n")[29:]
    if line.startswith("##[group]Run "):
        cur = [] if "actions/setup-node" in line else None
        if cur is not None:
            gh.append(cur)
    elif cur is not None and line.startswith("##[error]"):
        cur.append(norm(line[9:]))

out = subprocess.run(["lci", "logs", job, "--leg", "1", "--json"], cwd=work, capture_output=True, text=True).stdout
steps = [s for s in json.loads(out)["result"]["steps"] if re.match(r"^[eap]\d\d ", s["name"])]
gh = gh[1:1 + len(steps)]  # group 0 is the first plain setup-node step
for s, g in zip(steps, gh):
    o = subprocess.run(["lci", "logs", job, "--leg", "1", "--step", str(s["number"])], cwd=work,
                       capture_output=True, text=True, encoding="utf8", errors="replace").stdout
    l = [norm(x[9:]) for x in o.splitlines() if x.startswith("##[error]")]
    same = [x.lower() for x in l] == [x.lower() for x in g]
    print(("SAME " if same else "DIFF ") + s["name"])
    if not same:
        print("   gh :", g)
        print("   lci:", l)
