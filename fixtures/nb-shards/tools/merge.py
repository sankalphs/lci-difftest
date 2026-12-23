import glob, json, sys
r = {}
for f in sorted(glob.glob(sys.argv[1] + '/*.json')): r.update(json.load(open(f)))
json.dump(dict(sorted(r.items())), sys.stdout, indent=1)
