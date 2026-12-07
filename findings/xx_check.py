"""xx: audit lci's machine interface against its own contract.

Usage: python xx_check.py <lci> <scratch_root> <out.json> [case-name-substring ...]
<scratch_root> must be outside any git work tree (else the not-a-repo / bare cases see the parent repo).

Builds small scratch repos under <scratch_root> (deleted first), runs each case with --json,
and checks: one JSON document on stdout (no BOM/CR/extra text), schema validation (lci schema),
error.code in the registry, exit code == registry exit code, exit code in the command's
documented exit_codes, error.details keys named by the hint exist. Writes all raw results to
<out.json> and prints one line per problem.
"""
import json, os, re, shutil, subprocess, sys

LCI, ROOT, OUT = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3]
ONLY = sys.argv[4:]
WIN = sys.platform == "win32"
HOST_RUNS_ON = "windows-latest" if WIN else "ubuntu-latest"

ENV = dict(os.environ)
ENV.update(GIT_AUTHOR_NAME="xx", GIT_AUTHOR_EMAIL="xx@example.invalid",
           GIT_COMMITTER_NAME="xx", GIT_COMMITTER_EMAIL="xx@example.invalid",
           NO_COLOR="1")


def sh(args, cwd, check=True):
    p = subprocess.run(args, cwd=cwd, env=ENV, capture_output=True)
    if check and p.returncode:
        raise SystemExit(f"setup failed: {args}: {p.stderr.decode(errors='replace')}")
    return p


def mkrepo(name, files, commit=True, init=True):
    d = os.path.join(ROOT, name)
    os.makedirs(d)
    if init:
        sh(["git", "init", "-q", "-b", "main", d], ROOT)
        sh(["git", "config", "core.autocrlf", "false"], d)
    for rel, text in files.items():
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    if commit and init:
        sh(["git", "add", "-A"], d)
        sh(["git", "commit", "-q", "-m", "init"], d)
    return d


def wf(body):
    return {".github/workflows/ci.yml": body}


OK = f"""name: CI
on: push
jobs:
  pass:
    runs-on: {HOST_RUNS_ON}
    steps:
      - run: echo ok
"""
FAIL = f"""name: CI
on: push
jobs:
  pass:
    runs-on: {HOST_RUNS_ON}
    steps:
      - run: echo ok
  fail:
    runs-on: {HOST_RUNS_ON}
    strategy:
      matrix:
        n: [1, 2]
    steps:
      - run: echo setup
      - name: unit tests
        shell: bash
        run: |
          for i in 1 2 3; do echo "line-$i shard ${{{{ matrix.n }}}}"; done
          exit 3
"""
UNI = f"""name: CI ü
on: push
jobs:
  uni:
    name: Tëst ✓ 日本
    runs-on: {HOST_RUNS_ON}
    steps:
      - name: Schritt ä
        shell: bash
        run: |
          echo "Grüße 日本 ✓"
          exit 1
"""
BADYAML = "name: CI\non: push\njobs:\n  a:\n    runs-on: [unclosed\n"
CYCLE = f"""on: push
jobs:
  a:
    needs: b
    runs-on: {HOST_RUNS_ON}
    steps: [{{run: echo a}}]
  b:
    needs: a
    runs-on: {HOST_RUNS_ON}
    steps: [{{run: echo b}}]
"""
BADEXPR = f"""on: push
jobs:
  a:
    runs-on: {HOST_RUNS_ON}
    steps:
      - run: echo ${{{{ ((( }}}}
"""
SETUPFAIL = f"""on: push
jobs:
  build:
    runs-on: {HOST_RUNS_ON}
    env:
      BAD: ${{{{ fromJSON('nope') }}}}
    steps:
      - run: echo hi
"""
DISPATCH = f"""on:
  workflow_dispatch:
    inputs:
      name:
        required: true
        type: string
      n:
        type: number
jobs:
  d:
    runs-on: {HOST_RUNS_ON}
    steps:
      - run: echo "${{{{ inputs.name }}}}"
"""


def setup():
    if os.path.exists(ROOT):
        shutil.rmtree(ROOT, onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
    os.makedirs(ROOT)
    R = {}
    R["ok"] = mkrepo("ok", wf(OK))
    R["fail"] = mkrepo("fail", wf(FAIL))
    R["uni"] = mkrepo("uni", wf(UNI))
    R["badyaml"] = mkrepo("badyaml", wf(BADYAML))
    R["cycle"] = mkrepo("cycle", wf(CYCLE))
    R["badexpr"] = mkrepo("badexpr", wf(BADEXPR))
    R["setupfail"] = mkrepo("setupfail", wf(SETUPFAIL))
    R["dispatch"] = mkrepo("dispatch", wf(DISPATCH))
    R["nowf"] = mkrepo("nowf", {"README.md": "x\n"})
    R["empty"] = mkrepo("empty", {}, commit=False)
    R["emptywf"] = mkrepo("emptywf", wf(OK), commit=False)
    R["norepo"] = mkrepo("norepo", wf(OK), init=False)
    R["lciunknown"] = mkrepo("lciunknown", {**wf(OK), ".lci.yml": "bogus_key: 1\n"})
    R["lcibad"] = mkrepo("lcibad", {**wf(OK), ".lci.yml": "parallel: lots\n"})
    R["dirty"] = mkrepo("dirty", wf(OK))
    with open(os.path.join(R["dirty"], "untracked.txt"), "w") as f:
        f.write("x\n")
    R["detached"] = mkrepo("detached", wf(OK))
    sh(["git", "checkout", "-q", "--detach"], R["detached"])
    bare = os.path.join(ROOT, "bare.git")
    sh(["git", "init", "-q", "--bare", bare], ROOT)
    R["bare"] = bare
    # repo with a local bare remote (no GitHub owner): push/post can never reach GitHub
    R["pushable"] = mkrepo("pushable", wf(OK))
    remote = os.path.join(ROOT, "remote.git")
    sh(["git", "init", "-q", "--bare", remote], ROOT)
    sh(["git", "remote", "add", "origin", remote], R["pushable"])
    R["subdir"] = os.path.join(R["ok"], ".github")
    R["bashstep"] = mkrepo("bashstep", wf(OK.replace("      - run: echo ok", "      - shell: bash\n        run: echo ok")))
    R["initrepo"] = mkrepo("initrepo", wf(OK))
    R["twowf"] = mkrepo("twowf", {".github/workflows/ci.yml": OK,
                                  ".github/workflows/other.yml": OK})
    R["pronly"] = mkrepo("pronly", wf(OK.replace("on: push", "on: pull_request")))
    R["gap"] = mkrepo("gap", wf(OK + "      - uses: some-owner-xx/unknown-action@v1\n"))
    R["exprinv"] = mkrepo("exprinv", wf(OK.replace(f"runs-on: {HOST_RUNS_ON}", "runs-on: ${{ fromJSON('nope') }}")))
    R["exprinv2"] = mkrepo("exprinv2", wf(OK.replace("steps:", "timeout-minutes: ${{ fromJSON('[1') }}\n    steps:")))
    R["foreignhook"] = mkrepo("foreignhook", wf(OK))
    hp = os.path.join(R["foreignhook"], ".git", "hooks", "pre-push")
    with open(hp, "w", newline="\n") as f:
        f.write("#!/bin/sh\nexit 0\n")
    return R


def cases(R):
    C = []

    def add(name, repo, *argv, env=None, events=False, timeout=300):
        C.append(dict(name=name, repo=repo, argv=list(argv), env=env or {}, events=events,
                      timeout=timeout))

    # global / no repo
    add("missing_command", "norepo", "--json")
    add("unknown_command", "norepo", "nope", "--json")
    add("unknown_global_flag", "norepo", "--bogus", "--json")
    add("version", "norepo", "version", "--json")
    add("version_extra_arg", "norepo", "version", "extra", "--json")
    add("help", "norepo", "help", "--json")
    add("help_run", "norepo", "help", "run", "--json")
    add("help_nope", "norepo", "help", "nope", "--json")
    add("dash_h", "norepo", "run", "-h", "--json")
    add("commands", "norepo", "commands", "--json")
    add("schema_run", "norepo", "schema", "run", "--json")
    add("schema_nope", "norepo", "schema", "nope")
    add("schema_bogus_flag", "norepo", "schema", "--bogus")
    add("json_eq_false_err", "norepo", "nope", "--json=false")
    add("json_bad_bool", "norepo", "version", "--json=maybe")
    add("cwd_missing", "norepo", "version", "--cwd", os.path.join(ROOT, "nope"), "--json")
    add("cwd_file", "norepo", "plan", "--cwd", os.path.join(R["ok"], ".github", "workflows", "ci.yml"), "--json")
    add("json_after_dashdash", "norepo", "version", "--", "--json")
    # not a git repo
    for c in ("plan", "list", "run", "status", "post", "trace"):
        add(f"norepo_{c}", "norepo", c, "--json")
    add("norepo_logs", "norepo", "logs", "pass", "--json")
    # empty repo (no commits)
    for c in ("plan", "list", "run", "status", "post"):
        add(f"empty_{c}", "empty", c, "--json")
        add(f"emptywf_{c}", "emptywf", c, "--json")
    # bare repo
    for c in ("plan", "run", "status"):
        add(f"bare_{c}", "bare", c, "--json")
    # no workflows
    for c in ("plan", "list", "run", "status"):
        add(f"nowf_{c}", "nowf", c, "--json")
    # invalid YAML, cycle, bad expression
    for r in ("badyaml", "cycle", "badexpr"):
        for c in ("plan", "list", "run"):
            add(f"{r}_{c}", r, c, "--json")
    for r in ("lciunknown", "lcibad"):
        for c in ("plan", "run"):
            add(f"{r}_{c}", r, c, "--json")
    # ok repo
    add("ok_plan", "ok", "plan", "--json")
    add("ok_list", "ok", "list", "--json")
    add("ok_run", "ok", "run", "--json")
    add("ok_run_events", "ok", "run", "--events", events=True)
    add("ok_status_local", "ok", "status", "--local", "--json")
    add("ok_status", "ok", "status", "--json")
    add("ok_post_noremote", "ok", "post", "--json")
    add("ok_logs", "ok", "logs", "pass", "--json")
    add("ok_logs_leg", "ok", "logs", "pass", "--leg", "9", "--json")
    add("ok_logs_step", "ok", "logs", "pass", "--step", "99", "--json")
    add("ok_logs_run", "ok", "logs", "pass", "--run", "nope", "--json")
    add("ok_logs_nojob", "ok", "logs", "nope", "--json")
    add("ok_logs_noarg", "ok", "logs", "--json")
    add("ok_trace", "ok", "trace", "--json")
    add("ok_trace_badstatus", "ok", "trace", "--status", "nope", "--json")
    add("ok_trace_badmode", "ok", "trace", "--mode", "nope", "--json")
    add("ok_trace_badrun", "ok", "trace", "--run", "nope", "--json")
    add("ok_cache_info", "ok", "cache", "info", "--json")
    add("ok_cache_clean_dry", "ok", "cache", "clean", "--dry-run", "--json")
    add("ok_cache_nope", "ok", "cache", "nope", "--json")
    add("ok_cache_noarg", "ok", "cache", "--json")
    add("ok_hook_install", "ok", "hook", "install", "--json")
    add("ok_hook_install_again", "ok", "hook", "install", "--json")
    add("ok_hook_uninstall", "ok", "hook", "uninstall", "--json")
    add("ok_hook_nope", "ok", "hook", "nope", "--json")
    add("ok_tools_list", "ok", "tools", "list", "--json")
    add("ok_tools_nope", "ok", "tools", "nope", "--json")
    add("ok_tools_install_noarg", "ok", "tools", "install", "--json")
    add("ok_tools_install_bad", "ok", "tools", "install", "perl@5", "--json")
    add("ok_uninstall_bogus", "ok", "uninstall", "--bogus", "--json")
    add("ok_subdir_plan", "subdir", "plan", "--json")
    add("ok_run_cached", "ok", "run", "--json")
    add("ok_run_failed_none", "ok", "run", "--failed", "--json")
    add("ok_run_require_parity", "ok", "run", "--require-parity", "--json")
    # bad flag values
    for fl, v in (("--parallel", "abc"), ("--parallel", "0"), ("--parallel", "-1"),
                  ("--os-policy", "nope"), ("--actions-cache", "nope"), ("--event", "nope"),
                  ("--inputs", "notjson"), ("--rerun", "nope"), ("--job", "nope"),
                  ("--workflow", "nope"), ("--secret", "XX_SURELY_UNSET_123"),
                  ("--memory-headroom", "-5"), ("--job", " , "), ("--pr", "abc"),
                  ("--event-file", os.path.join(ROOT, "nope.json")), ("--secret-file", os.path.join(ROOT, "nope.env")),
                  ("--tag", "")):
        add(f"ok_run_bad{fl}={v}", "ok", "run", fl, v, "--json")
    add("ok_run_dup_flag", "ok", "run", "--parallel", "1", "--parallel", "2", "--json")
    add("ok_run_extra_arg", "ok", "run", "extra", "--json")
    add("ok_post_badstate", "ok", "post", "--state", "nope", "--json")
    add("ok_post_badremote", "ok", "post", "--remote", "nope", "--json")
    add("ok_status_badremote", "ok", "status", "--remote", "nope", "--json")
    add("ok_watch_interval", "ok", "watch", "--interval", "0", "--json")
    add("ok_watch_maxruns", "ok", "watch", "--max-runs", "-1", "--json")
    add("ok_init_write_only", "ok", "init", "--write", "--json")
    add("ok_watch_one", "ok", "watch", "--max-runs", "1", "--json", events=True)
    # dirty / detached
    add("dirty_run", "dirty", "run", "--json")
    add("dirty_status", "dirty", "status", "--local", "--json")
    add("dirty_post", "dirty", "post", "--json")
    add("dirty_push", "dirty", "push", "--json")
    add("detached_run", "detached", "run", "--json")
    add("detached_status", "detached", "status", "--local", "--json")
    add("detached_post", "detached", "post", "--json")
    # untested commit
    add("pushable_post_untested", "pushable", "post", "--json")
    add("pushable_status_untested", "pushable", "status", "--json")
    add("pushable_push", "pushable", "push", "--json")
    add("pushable_status_after", "pushable", "status", "--json")
    add("pushable_post_after", "pushable", "post", "--json")
    add("pushable_push_dryrun", "pushable", "push", "--json", "--", "--dry-run")
    # failing runs
    add("fail_run", "fail", "run", "--json")
    add("fail_run_events", "fail", "run", "--events", events=True)
    add("fail_status", "fail", "status", "--local", "--json")
    add("fail_post", "fail", "post", "--json")
    add("fail_post_state_failure", "fail", "post", "--state", "failure", "--json")
    add("fail_trace_failure", "fail", "trace", "--status", "failure", "--json")
    add("fail_logs_ambig", "fail", "logs", "fail", "--json")
    add("fail_run_failed", "fail", "run", "--failed", "--json")
    add("uni_run", "uni", "run", "--json")
    add("uni_plan", "uni", "plan", "--json")
    add("uni_list", "uni", "list", "--json")
    add("setupfail_run", "setupfail", "run", "--json")
    add("dispatch_run_noinputs", "dispatch", "run", "--event", "workflow_dispatch", "--json")
    add("dispatch_run_badtype", "dispatch", "run", "--event", "workflow_dispatch", "--inputs", '{"name":"x","n":"abc"}', "--json")
    add("dispatch_plan_inputs_wrong_event", "dispatch", "plan", "--inputs", '{"name":"x"}', "--json")
    add("dispatch_plan_ok", "dispatch", "plan", "--event", "workflow_dispatch", "--inputs", '{"name":"x"}', "--json")
    add("bash_override_missing", "ok", "run", "--no-cache", "--json",
        env={"LCI_BASH": os.path.join(ROOT, "nope", "bash.exe")})
    add("doctor", "ok", "doctor", "--json")
    # wave 2
    for c in ("post", "push", "trace", "list"):
        add(f"bare_{c}", "bare", c, "--json")
    add("bare_status_local", "bare", "status", "--local", "--json")
    add("bare_logs", "bare", "logs", "pass", "--json")
    add("bare_hook_install", "bare", "hook", "install", "--json")
    add("bare_init", "bare", "init", "--json")
    add("bare_run_isolate", "bare", "run", "--isolate", "--json")
    add("bare_cache_info_legs", "bare", "cache", "info", "--json", timeout=900)
    add("bash_override_missing2", "bashstep", "run", "--no-cache", "--json",
        env={"LCI_BASH": os.path.join(ROOT, "nope", "bash.exe")})
    add("bash_override_missing_plan", "bashstep", "plan", "--json",
        env={"LCI_BASH": os.path.join(ROOT, "nope", "bash.exe")})
    add("bash_override_missing_doctor", "bashstep", "doctor", "--json",
        env={"LCI_BASH": os.path.join(ROOT, "nope", "bash.exe")})
    add("ok_plan_pr", "ok", "plan", "--pr", "1", "--json")
    add("ok_run_pr", "ok", "run", "--pr", "1", "--json")
    add("ok_plan_wfrun", "ok", "plan", "--workflow-run", "1", "--json")
    add("ok_plan_tag_missing", "ok", "plan", "--tag", "v9.9.9", "--json")
    add("ok_init", "initrepo", "init", "--json")
    add("ok_init_again", "initrepo", "init", "--json")
    add("ok_init_triggers", "initrepo", "init", "--triggers", "--json")
    add("ok_init_require_check", "initrepo", "init", "--require-check", "--json")
    add("fail_logs_tail0", "fail", "logs", "ci.yml/fail", "--step", "2", "--tail", "0", "--json")
    add("emptywf_status_local", "emptywf", "status", "--local", "--json")
    add("emptywf_logs", "emptywf", "logs", "pass", "--json")
    add("detached_push", "detached", "push", "--json")
    # wave 3: remaining error codes
    add("w3_twowf_run", "twowf", "run", "--json")
    add("w3_twowf_logs_ambig", "twowf", "logs", "pass", "--json")
    add("w3_twowf_wf_ambig", "twowf", "run", "--workflow", "CI", "--json")
    add("w3_twowf_job_ambig_plan", "twowf", "plan", "--job", "pass", "--json")
    add("w3_partial_run", "ok", "run", "--job", "pass", "--json")
    add("w3_partial_status", "ok", "status", "--local", "--json")
    add("w3_pronly_run", "pronly", "run", "--json")
    add("w3_pronly_status", "pronly", "status", "--local", "--json")
    add("w3_pronly_post", "pronly", "post", "--json")
    add("w3_gap_run", "gap", "run", "--json")
    add("w3_gap_status", "gap", "status", "--local", "--json")
    add("w3_gap_post", "gap", "post", "--json")
    add("w3_gap_post_strict", "gap", "post", "--strict", "--json")
    add("w3_gap_run_parity", "gap", "run", "--require-parity", "--json")
    add("w3_exprinv_plan", "exprinv", "plan", "--json")
    add("w3_exprinv_run", "exprinv", "run", "--json")
    add("w3_exprinv2_plan", "exprinv2", "plan", "--json")
    add("w3_exprinv2_run", "exprinv2", "run", "--json")
    add("w3_foreignhook", "foreignhook", "hook", "install", "--json")
    add("w3_foreignhook_chain", "foreignhook", "hook", "install", "--chain", "--json")
    add("w3_foreignhook_uninstall", "foreignhook", "hook", "uninstall", "--json")
    add("w3_run_job_list", "twowf", "run", "--job", "ci.yml/pass,other.yml/pass", "--json")
    add("w3_trace_status_list", "twowf", "trace", "--status", "success,failure", "--json")
    # text mode: errors go to stderr as "error: <message> [<code>]" + "hint: <hint>", stdout empty
    for n, r, a in (("t_unknown_cmd", "ok", ["nope"]), ("t_bad_flag", "ok", ["run", "--bogus"]),
                    ("t_fail_run", "fail", ["run"]), ("t_guard", "dirty", ["post"]),
                    ("t_quiet_ok", "ok", ["version", "--quiet"]), ("t_bare_status", "bare", ["status", "--local"])):
        C.append(dict(name=n, repo=r, argv=a, env={}, events=False, timeout=300, text=True))
    return C


def load_schema():
    p = subprocess.run([LCI, "schema"], capture_output=True)
    env = json.loads(p.stdout)["result"]
    p = subprocess.run([LCI, "schema", "events"], capture_output=True)
    ev = json.loads(p.stdout)["result"]
    p = subprocess.run([LCI, "help", "--json"], capture_output=True)
    help_ = json.loads(p.stdout)["result"]
    return env, ev, help_


def main():
    import jsonschema
    R = setup()
    env_schema, ev_schema, help_ = load_schema()
    V = jsonschema.Draft202012Validator(env_schema)
    EV = jsonschema.Draft202012Validator(ev_schema)
    codes = {e["code"]: e for e in help_["error_codes"]}
    cmd_exits = {c["name"]: c["exit_codes"] for c in help_["commands"]}
    results, problems = [], []
    for c in cases(R):
        if ONLY and not any(o in c["name"] for o in ONLY):
            continue
        env = dict(ENV)
        env.update(c["env"])
        try:
            p = subprocess.run([LCI] + c["argv"], cwd=R[c["repo"]], env=env, capture_output=True,
                               timeout=c["timeout"], stdin=subprocess.DEVNULL)
            rc, out, err = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as e:
            rc, out, err = "timeout", e.stdout or b"", e.stderr or b""
        if WIN and isinstance(rc, int) and rc >= 2**31:
            rc -= 2**32
        rec = dict(name=c["name"], argv=c["argv"], repo=c["repo"], exit=rc,
                   stdout=out.decode("utf-8", "replace"), stderr=err.decode("utf-8", "replace")[-3000:])
        probs = []
        if c.get("text"):
            se = err.decode("utf-8", "replace")
            if rc not in (0, 1) and out.strip():
                probs.append(f"text error printed to stdout: {out[:200]!r}")
            if rc != 0 and not re.search(r"^error: .* \[[a-z]+\.[a-z_]+\]$", se, re.M):
                probs.append(f"text error lacks 'error: <message> [<code>]': {se[:200]!r}")
            if rc != 0 and not re.search(r"^hint: \S", se, re.M):
                probs.append(f"text error lacks 'hint:': {se[:200]!r}")
            if "--quiet" in c["argv"] and rc == 0 and out:
                probs.append(f"--quiet printed on success: {out[:200]!r}")
            rec["problems"] = probs
            results.append(rec)
            print(f"{c['name']}: exit={rc} {'; '.join(probs)}", flush=True)
            continue
        if out.startswith(b"\xef\xbb\xbf"):
            probs.append("stdout has BOM")
        if b"\r" in out:
            probs.append("stdout has CR")
        if b"\x1b[" in out:
            probs.append("stdout has ANSI")
        if not out.endswith(b"\n"):
            probs.append("stdout does not end with newline")
        docs = []
        text = out.decode("utf-8", "replace")
        if c["events"]:
            for i, line in enumerate(text.splitlines()):
                try:
                    docs.append(json.loads(line))
                except Exception:
                    probs.append(f"non-JSON stdout line {i}: {line[:120]!r}")
            for d in docs[:-1]:
                if "event" not in d:
                    probs.append(f"event line without event: {str(d)[:120]}")
                    continue
                for e in EV.iter_errors(d):
                    probs.append(f"event schema: {d.get('event')}: {e.json_path}: {e.message[:200]}")
            env_doc = docs[-1] if docs else None
            if env_doc is not None and "event" in env_doc:
                probs.append("last line is an event, not the envelope")
        else:
            dec = json.JSONDecoder()
            s = text.lstrip()
            if s != text:
                probs.append(f"leading text before JSON: {text[:len(text)-len(s)][:120]!r}")
            try:
                env_doc, end = dec.raw_decode(s)
                rest = s[end:]
                if rest.strip():
                    probs.append(f"extra stdout after JSON: {rest.strip()[:200]!r}")
            except Exception as ex:
                env_doc = None
                probs.append(f"stdout not JSON: {text[:200]!r}")
        if env_doc is not None:
            rec["doc"] = env_doc
            for e in V.iter_errors(env_doc):
                probs.append(f"schema: {e.json_path}: {e.message[:300]}")
            ok = env_doc.get("ok")
            err_o = env_doc.get("error") or {}
            code = err_o.get("code")
            cmd = env_doc.get("command")
            if rc == 0 and ok is not True:
                probs.append("exit 0 but ok is not true")
            if rc != 0 and ok is True:
                probs.append(f"exit {rc} but ok true")
            if code:
                if code not in codes:
                    probs.append(f"undocumented error.code {code}")
                elif rc != codes[code]["exit_code"]:
                    probs.append(f"exit {rc} != registry exit {codes[code]['exit_code']} of {code}")
                for k in re.findall(r"error\.details\.([a-z_]+)", err_o.get("hint", "")):
                    if k not in (err_o.get("details") or {}):
                        probs.append(f"hint names error.details.{k}, details has {sorted((err_o.get('details') or {}).keys())}")
            if cmd in cmd_exits and isinstance(rc, int) and rc not in cmd_exits[cmd]:
                probs.append(f"exit {rc} not in documented exit codes {cmd_exits[cmd]} of {cmd}")
        rec["problems"] = probs
        results.append(rec)
        code = (env_doc or {}).get("error", {}).get("code") if env_doc else None
        print(f"{c['name']}: exit={rc} code={code} {'; '.join(probs)}", flush=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
