"""xx: run the examples of `lci help --json` (and the agents.md command table) as written.

Usage: python xx_examples.py <lci> <scratch_root>
Builds a repo whose names fit the examples (workflow "CI" in ci.yml, job test with a 2-leg matrix
and 3 steps, job lint, a workflow_dispatch input "name"), runs a passing then a failing commit, then
runs each example. Examples that change shared state (cache clean of tools, tools remove/install,
uninstall --yes) or need GitHub (--pr 42, --workflow-run) are skipped. Prints exit code and error
code per example; usage.* errors mean the example does not run as written.
"""
import json, os, re, shlex, shutil, subprocess, sys

LCI, ROOT = sys.argv[1], os.path.abspath(sys.argv[2])
WIN = sys.platform == "win32"
RUNS_ON = "windows-latest" if WIN else "ubuntu-latest"
ENV = dict(os.environ, GIT_AUTHOR_NAME="xx", GIT_AUTHOR_EMAIL="xx@example.invalid",
           GIT_COMMITTER_NAME="xx", GIT_COMMITTER_EMAIL="xx@example.invalid", NPM_TOKEN="dummy")
SKIP = re.compile(r"cache clean(?!.*--dry-run)|tools (install|remove)|uninstall|--pr 42|--workflow-run 1234")

CI = f"""name: CI
on:
  push:
  pull_request:
  workflow_dispatch:
    inputs:
      name:
        type: string
jobs:
  lint:
    runs-on: {RUNS_ON}
    steps:
      - run: echo lint
  test:
    runs-on: {RUNS_ON}
    strategy:
      fail-fast: false
      matrix:
        n: [1, 2]
    steps:
      - run: echo one
      - run: echo two
      - name: unit tests
        shell: bash
        run: test -z "$FAIL"
        env:
          FAIL: ${{{{ vars.FAIL }}}}
"""


def git(*a, cwd):
    subprocess.run(["git", *a], cwd=cwd, env=ENV, check=True, capture_output=True)


def main():
    if os.path.exists(ROOT):
        shutil.rmtree(ROOT)
    os.makedirs(ROOT)
    repo = os.path.join(ROOT, "ex")
    git("init", "-q", "-b", "main", repo, cwd=ROOT)
    git("config", "core.autocrlf", "false", cwd=repo)
    os.makedirs(os.path.join(repo, ".github", "workflows"))
    with open(os.path.join(repo, ".github", "workflows", "ci.yml"), "w", newline="\n") as f:
        f.write(CI)
    with open(os.path.join(repo, ".lci.yml"), "w", newline="\n") as f:
        f.write("vars:\n  FAIL: \"1\"\n")
    git("add", "-A", cwd=repo)
    git("commit", "-qm", "init", cwd=repo)
    remote = os.path.join(ROOT, "remote.git")
    git("init", "-q", "--bare", remote, cwd=ROOT)
    git("remote", "add", "origin", remote, cwd=repo)
    subprocess.run([LCI, "run", "--json"], cwd=repo, env=ENV, capture_output=True)
    help_ = json.loads(subprocess.run([LCI, "help", "--json"], capture_output=True).stdout)["result"]
    examples = [e for c in help_["commands"] for e in c.get("examples", [])]
    examples += ["lci run --event workflow_dispatch --inputs '{\"name\":\"value\"}' --json",
                 "lci run --rerun last --json", "lci run --require-parity --json",
                 "lci trace --status failure --json", "lci logs ci.yml/test --step 3 --json",
                 "lci run --failed --json", "lci init --triggers --write", "lci cache clean --actions"]
    for ex in examples:
        if SKIP.search(ex):
            print(f"SKIP  {ex}")
            continue
        argv = shlex.split(ex)[1:]
        watch = argv[0] == "watch" and "--max-runs" not in argv
        try:
            p = subprocess.run([LCI] + argv, cwd=repo, env=ENV, capture_output=True,
                               timeout=20 if watch else 600, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired as e:
            print(f"    {ex} -> still running after 20 s (watch; stopped); stderr: {(e.stderr or b'')[:150]!r}")
            continue
        code = None
        try:
            code = (json.loads(p.stdout).get("error") or {}).get("code")
        except Exception:
            m = re.search(r"\[([a-z]+\.[a-z_]+)\]", p.stderr.decode(errors="replace"))
            code = m.group(1) if m else None
        flag = "BAD " if code and code.startswith("usage.") else "    "
        print(f"{flag}{ex} -> exit {p.returncode} {code or ''}")


main()
