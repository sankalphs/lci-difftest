import hashlib, json, os, pathlib, sys
d = pathlib.Path(sys.argv[1])
print(json.dumps({"subject": [{"name": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(d.iterdir())],
                  "git": os.environ["GITHUB_SHA"], "ref": os.environ["GITHUB_REF"], "builder": os.environ["GITHUB_WORKFLOW_REF"]}, indent=1))
