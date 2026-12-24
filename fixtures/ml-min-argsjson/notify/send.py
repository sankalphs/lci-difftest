import json, sys
print("argv:", sys.argv[1:])
print("DIFF::argc=%d" % len(sys.argv[1:]))
print("DIFF::text=" + json.loads(sys.argv[1])["text"])
