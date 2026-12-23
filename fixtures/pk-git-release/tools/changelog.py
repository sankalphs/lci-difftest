"""changelog.py REPO FROM TO: group conventional commits."""
import re, subprocess, sys
repo, a, b = sys.argv[1:4]
log = subprocess.run(["git", "-C", repo, "log", "--no-merges", "--format=%h%x00%s", f"{a}..{b}"], check=True, capture_output=True, text=True).stdout
out = {}
for line in log.splitlines():
    h, s = line.split("\0")
    m = re.match(r"(\w+)(\(.*?\))?(!)?: (.*)", s)
    out.setdefault("breaking" if m and m[3] else m[1] if m else "other", []).append(m[4] if m else s)
for k in ("breaking", "feat", "fix", "chore"):
    if k in out:
        print(f"### {k}\n")
        for s in out[k]:
            print(f"- {s}")
        print()
