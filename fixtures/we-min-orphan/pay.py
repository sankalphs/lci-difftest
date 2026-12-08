import json, os
e = json.load(open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8"))
sha = os.environ["GITHUB_SHA"]
def p(k, v):
    print(f"DIFF::{k}={v}")
def s(x):
    return (x or "")[:10]
p("created", e.get("created")); p("forced", e.get("forced")); p("deleted", e.get("deleted"))
p("base_ref", e.get("base_ref")); p("before", s(e.get("before"))); p("after", s(e.get("after")))
p("after_is_sha", e.get("after") == sha)
c = e.get("compare") or ""
p("compare", c.split("/", 5)[-1] if c.startswith("http") else c)
cs = e.get("commits")
p("commits_type", type(cs).__name__)
cs = cs or []
p("commits_n", len(cs))
p("commit_ids", ",".join(s(x.get("id")) for x in cs))
p("commit_msgs", "|".join((x.get("message") or "").splitlines()[0] if x.get("message") else "" for x in cs))
p("commit_distinct", ",".join(str(x.get("distinct")) for x in cs))
h = e.get("head_commit")
p("head_type", type(h).__name__)
if isinstance(h, dict):
    p("head_id", s(h.get("id"))); p("head_msg", (h.get("message") or "").replace("\n", "\\n"))
    p("head_keys", ",".join(sorted(h.keys())))
    for k in ("added", "removed", "modified"):
        if k in h:
            p("head_" + k, ",".join(h[k]))
if cs:
    p("commit0_keys", ",".join(sorted(cs[0].keys())))
p("top_keys", ",".join(sorted(k for k in e.keys() if k not in ("sender", "pusher", "repository", "organization", "enterprise", "installation"))))
