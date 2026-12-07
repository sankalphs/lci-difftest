"""Print GitHub job conclusions and markers of fixtures (sanity check of the planted results)."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for name in sys.argv[1:]:
    d = json.load(open(os.path.join(ROOT, 'out', name, 'gh.json')))
    print('#', name)
    for k, j in sorted(d['jobs'].items()):
        if 'ubuntu' not in k and '--all' not in sys.argv:
            continue
        print(' ', k, j['conclusion'], json.dumps(j.get('markers', {}), ensure_ascii=False))
