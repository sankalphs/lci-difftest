"""xx: docs/agents.md: "At most 5 failures are listed (failures_omitted counts the rest), and only the
first 3 have a tail. The whole failed run stays within 4096 bytes ... The first failure and its hint
always stay." Stress it: many failing jobs, long names, long/non-ASCII lines, annotations.

Usage: python xx_budget.py <lci> <scratch_root>
"""
import json, os, shutil, subprocess, sys

LCI, ROOT = sys.argv[1], os.path.abspath(sys.argv[2])
WIN = sys.platform == "win32"
RUNS_ON = "windows-latest" if WIN else "ubuntu-latest"
ENV = dict(os.environ, GIT_AUTHOR_NAME="xx", GIT_AUTHOR_EMAIL="xx@example.invalid",
           GIT_COMMITTER_NAME="xx", GIT_COMMITTER_EMAIL="xx@example.invalid")


def job(i, kind):
    name = ("Jöb ✓ 日本 " * 6) + str(i)
    if kind == "annot":
        body = 'for k in $(seq 1 12); do echo "::error file=src/a_very_long_file_name_$k.go,line=$k,title=T$k::' + "ä" * 120 + ' $k"; echo "::warning::' + "w" * 200 + '"; done; exit 1'
    elif kind == "longline":
        body = 'for k in 1 2 3 4 5; do printf "%0.s日本語" $(seq 1 400); echo; done; exit 2'
    else:
        body = 'echo short; exit 3'
    return f"""  job_{i}_{'x' * 40}:
    name: {name}
    runs-on: {RUNS_ON}
    steps:
      - name: {'Step ✓ ' * 15}
        shell: bash
        run: |
          {body}
"""


def run_case(tag, kinds):
    repo = os.path.join(ROOT, tag)
    subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
    os.makedirs(os.path.join(repo, ".github", "workflows"))
    wf = "on: push\njobs:\n" + "".join(job(i, k) for i, k in enumerate(kinds))
    with open(os.path.join(repo, ".github", "workflows", "a_long_workflow_file_name_for_budget.yml"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write(wf)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "x"], cwd=repo, env=ENV, check=True)
    for mode in (["run", "--json"], ["run", "--events"]):
        p = subprocess.run([LCI, *mode, "--parallel", "4"], cwd=repo, capture_output=True, timeout=900)
        last = p.stdout.rstrip(b"\n").split(b"\n")[-1] if mode[1] == "--events" else p.stdout
        d = json.loads(last)
        r = d.get("result", {})
        f = r.get("failures", [])
        size = len(last.rstrip(b"\n"))
        tails = [len(x.get("tail") or []) for x in f]
        print(f"{tag} {' '.join(mode)}: exit {p.returncode} bytes={size} failures={len(f)} "
              f"omitted={r.get('failures_omitted')} tails={tails} annotations={len(r.get('annotations') or [])} "
              f"annotations_omitted={r.get('annotations_omitted')} first_hint={bool(f and f[0].get('hint'))}")


if os.path.exists(ROOT):
    shutil.rmtree(ROOT)
os.makedirs(ROOT)
run_case("plain8", ["plain"] * 8)
run_case("annot6", ["annot"] * 6)
run_case("longline4", ["longline"] * 4)
run_case("mix", ["annot", "longline", "plain", "annot", "longline", "plain", "annot"])
