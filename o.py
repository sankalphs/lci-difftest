import os,json
d=json.loads(os.environ["O"])
print("DIFF::result="+d["result"])
for k,v in sorted(d["outputs"].items()): print("DIFF::"+k+"="+json.dumps(v))
