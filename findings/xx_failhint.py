"""xx: result.failures[*].hint must print the promised log (agents.md: "in hint the command that prints
the whole log"), also for non-ASCII output. Also a negative control for the schema validator used by
xx_check.py: mutated envelopes and event lines must be rejected.

Usage: python xx_failhint.py <lci> <scratch_root outside any git work tree>
"""
import copy, json, os, shlex, shutil, subprocess, sys

LCI, ROOT = sys.argv[1], os.path.abspath(sys.argv[2])
WIN = sys.platform == "win32"
RO = "windows-latest" if WIN else "ubuntu-latest"
ENV = dict(os.environ, GIT_AUTHOR_NAME="xx", GIT_AUTHOR_EMAIL="xx@example.invalid",
           GIT_COMMITTER_NAME="xx", GIT_COMMITTER_EMAIL="xx@example.invalid")
WF = f"""on: push
jobs:
  fail:
    name: Tëst ✓ 日本
    runs-on: {RO}
    strategy:
      fail-fast: false
      matrix:
        n: [1, 2]
    steps:
      - run: echo setup
      - name: Schritt ä
        shell: bash
        run: |
          for i in 1 2 3; do echo "Grüße 日本 line-$i shard ${{{{ matrix.n }}}}"; done
          exit 3
"""
if os.path.exists(ROOT):
    shutil.rmtree(ROOT, onerror=lambda f, x, e: (os.chmod(x, 0o700), f(x)))
repo = os.path.join(ROOT, "r")
subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
os.makedirs(os.path.join(repo, ".github", "workflows"))
with open(os.path.join(repo, ".github", "workflows", "ci.yml"), "w", encoding="utf-8", newline="\n") as f:
    f.write(WF)
subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
subprocess.run(["git", "commit", "-qm", "x"], cwd=repo, env=ENV, check=True)
p = subprocess.run([LCI, "run", "--json"], cwd=repo, capture_output=True)
doc = json.loads(p.stdout)
fails = doc["result"]["failures"]
print("run exit", p.returncode, "failures", len(fails))
for f in fails:
    argv = shlex.split(f["hint"])
    for extra in ([], ["--json"]):
        q = subprocess.run([LCI] + argv[1:] + extra, cwd=repo, capture_output=True)
        out = q.stdout.decode("utf-8", "replace")
        if extra:
            out = json.loads(out)["result"].get("lines") and "\n".join(json.loads(q.stdout)["result"]["lines"]) or out
        missing = [t for t in f["tail"] if t not in out]
        print(f"  {f['hint']} {' '.join(extra)} -> exit {q.returncode}, tail lines missing: {missing}")

# negative control
import jsonschema
env = json.loads(subprocess.run([LCI, "schema"], capture_output=True).stdout)["result"]
ev = json.loads(subprocess.run([LCI, "schema", "events"], capture_output=True).stdout)["result"]
V, EV = jsonschema.Draft202012Validator(env), jsonschema.Draft202012Validator(ev)
evs = subprocess.run([LCI, "run", "--events"], cwd=repo, capture_output=True).stdout.decode().splitlines()
line = json.loads(evs[0])
muts = []
d = copy.deepcopy(doc); d["result"]["bogus"] = 1; muts.append(("result.bogus", V, d))
d = copy.deepcopy(doc); del d["result"]["failures"]; muts.append(("drop result.failures", V, d))
d = copy.deepcopy(doc); d["error"]["code"] = "run.nope"; muts.append(("bad error.code", V, d))
d = copy.deepcopy(doc); d["result"]["failures"][0]["leg"] = "x"; muts.append(("failures[0].leg string", V, d))
d = copy.deepcopy(doc); del d["error"]; muts.append(("ok false without error", V, d))
d = copy.deepcopy(line); del d["ts"]; muts.append(("event without ts", EV, d))
d = copy.deepcopy(line); d["event"] = "nope"; muts.append(("event name nope", EV, d))
print("unmutated envelope errors:", len(list(V.iter_errors(doc))), "event errors:", len(list(EV.iter_errors(line))))
for name, val, d in muts:
    n = len(list(val.iter_errors(d)))
    print(f"  mutation {name}: {'REJECTED' if n else 'ACCEPTED (validator too loose)'}")
shutil.rmtree(ROOT, onerror=lambda f, x, e: (os.chmod(x, 0o700), f(x)))
