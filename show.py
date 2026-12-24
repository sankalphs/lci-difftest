import os,json
v=os.environ["V"]
try: v=json.dumps(json.loads(v))
except Exception: v="raw "+ascii(v)
print("DIFF::%s=%s"%(os.environ["K"],v))
