"""WT load cases: one workflow file per case, each with `push` plus an `on:` form of another event.

python findings/wt_cases.py gen <fixture dir>   write .github/workflows/<case>.yml into the fixture
python findings/wt_cases.py lci [lci]           lci plan --json per case in a scratch repo (prints verdicts)
"""
import json, os, shutil, subprocess, sys, tempfile

CASES = {
    # repository_dispatch
    "rd_odd": "  repository_dispatch:\n    types: ['a b', 'x/y:z', 'uéü', '*', 'Deploy']\n",
    "rd_scalar": "  repository_dispatch:\n    types: deploy\n",
    "rd_emptystr": "  repository_dispatch:\n    types: ['']\n",
    "rd_branches": "  repository_dispatch:\n    branches: [main]\n",
    "rd_long": "  repository_dispatch:\n    types: ['" + "x" * 120 + "']\n",
    # release
    "rel_ok": "  release:\n    types: [published, created, prereleased]\n",
    "rel_bad": "  release:\n    types: [publish]\n",
    "rel_tags": "  release:\n    tags: ['v*']\n",
    "rel_scalar": "  release:\n    types: published\n",
    # issues / issue_comment
    "iss_scalar": "  issues:\n    types: opened\n",
    "ic_types": "  issue_comment:\n    types: [created, edited, deleted]\n",
    "ic_branches": "  issue_comment:\n    branches: [main]\n",
    # create / delete
    "cr_branches": "  create:\n    branches: [main]\n",
    "cr_types": "  create:\n    types: [branch]\n",
    "del_tags": "  delete:\n    tags: ['v*']\n",
    "cr_list": "  create: []\n",
    # workflow_run
    "wr_scalar": "  workflow_run:\n    workflows: wt-up\n    types: [completed]\n",
    "wr_emptylist": "  workflow_run:\n    workflows: []\n",
    "wr_noworkflows": "  workflow_run:\n    types: [completed]\n",
    "wr_null": "  workflow_run:\n",
    "wr_inprog": "  workflow_run:\n    workflows: [wt-up]\n    types: [in_progress]\n",
    "wr_badtype": "  workflow_run:\n    workflows: [wt-up]\n    types: [success]\n",
    "wr_both": "  workflow_run:\n    workflows: [wt-up]\n    branches: [main]\n    branches-ignore: [dev]\n",
    "wr_paths": "  workflow_run:\n    workflows: [wt-up]\n    paths: ['src/**']\n",
    "wr_tags": "  workflow_run:\n    workflows: [wt-up]\n    tags: ['v*']\n",
    "wr_many": "  workflow_run:\n    workflows: [a, b, c, d, e, f, g, h]\n",
    "wr_bang": "  workflow_run:\n    workflows: ['!wt-up']\n",
    "wr_glob": "  workflow_run:\n    workflows: ['wt-*']\n",
    "wr_num": "  workflow_run:\n    workflows: [1, true]\n",
    "wr_dup": "  workflow_run:\n    workflows: [wt-up, wt-up]\n",
    # merge_group
    "mg_ok": "  merge_group:\n    types: [checks_requested]\n",
    "mg_branches": "  merge_group:\n    branches: [main]\n",
    "mg_bad": "  merge_group:\n    types: [foo]\n",
    "mg_paths": "  merge_group:\n    paths: ['src/**']\n",
    "mg_null": "  merge_group:\n",
    # schedule edge (not cron text, #157 covers that)
    "wr_emptystr": "  workflow_run:\n    workflows: ''\n",
    "wr_typesempty": "  workflow_run:\n    workflows: [wt-up]\n    types: []\n",
    "wr_brempty": "  workflow_run:\n    workflows: [wt-up]\n    branches: []\n",
    "rd_typesempty": "  repository_dispatch:\n    types: []\n",
    "rel_typesempty": "  release:\n    types: []\n",
    "wr_emptymap": "  workflow_run: {}\n",
    "rd_emptymap": "  repository_dispatch: {}\n",
    "sch_two": "  schedule:\n    - cron: '0 0 * * *'\n    - cron: '0 0 * * *'\n",
}

TEMPLATE = """name: {name}
on:
  push:
{case}jobs:
  ok:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran_{name}=yes"
"""


def body(name):
    return TEMPLATE.format(name=name, case=CASES[name])


SECOND = ["wr_emptystr", "wr_typesempty", "wr_brempty", "rd_typesempty", "rel_typesempty", "wr_emptymap", "rd_emptymap"]


def gen(dst, only=None):
    wf = os.path.join(dst, ".github", "workflows")
    os.makedirs(wf, exist_ok=True)
    for n in (only or CASES):
        with open(os.path.join(wf, n + ".yml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(body(n))


def run_lci(lci):
    d = tempfile.mkdtemp(prefix="wt_load_")
    try:
        subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
        wf = os.path.join(d, ".github", "workflows")
        os.makedirs(wf)
        res = {}
        for n in CASES:
            for f in os.listdir(wf):
                os.remove(os.path.join(wf, f))
            with open(os.path.join(wf, n + ".yml"), "w", encoding="utf-8", newline="\n") as f:
                f.write(body(n))
            p = subprocess.run([lci, "plan", "--json"], cwd=d, capture_output=True, text=True, encoding="utf-8")
            try:
                j = json.loads(p.stdout)
            except Exception:
                res[n] = ("?", p.stdout[:200] + p.stderr[:200])
                continue
            if j.get("ok"):
                wfs = j["result"].get("workflows", [])
                st = ",".join(sorted({w.get("status", "") for w in wfs})) or "-"
                res[n] = ("ACCEPT", st)
            else:
                res[n] = ("REFUSE", j["error"]["message"][:160])
        for n, (v, m) in res.items():
            print(f"{n}\t{v}\t{m}")
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    if sys.argv[1] == "gen":
        gen(sys.argv[2], SECOND if len(sys.argv) > 3 else None)
    else:
        run_lci(sys.argv[2] if len(sys.argv) > 2 else "lci")
