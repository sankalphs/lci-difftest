import json, sys

d = json.load(open(sys.argv[1]))
print("-- generated from %s, do not edit" % sys.argv[1])
print("CREATE TABLE %s (%s);" % (d["name"], ", ".join("%s %s" % kv for kv in d["cols"].items())))
