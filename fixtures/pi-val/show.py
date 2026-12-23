import json, os, sys
# show.py env PREFIX | json PREFIX (JSON object in $J) : one DIFF line per value, as ASCII JSON
kind, pre = sys.argv[1:3]
if kind == 'env':
    d = {k[2:]: v for k, v in os.environ.items() if k.startswith('X_')}
else:
    d = json.loads(os.environ['J'])
for k in sorted(d):
    if k.startswith('c') and k[1:2].isdigit():
        print('DIFF::%s.%s=%s' % (k, pre, json.dumps(d[k], sort_keys=True)))
