import json, pathlib, sys

v = json.loads((pathlib.Path(sys.argv[1]) / "values.json").read_text())
dep = {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": "web"},
       "spec": {"replicas": v["replicas"], "template": {"spec": {"containers": [{"name": "web", "image": v["image"]}]}}}}
svc = {"apiVersion": "v1", "kind": "Service", "metadata": {"name": "web"}, "spec": {"ports": [{"port": 80}]}}
print("\n---\n".join(json.dumps(d, sort_keys=True) for d in (dep, svc)))
