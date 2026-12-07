"""Group report.md marker diffs of an xo fixture by case id. python findings/xo_cmp.py <fixture> [case-filter]"""
import re, sys, collections
name = sys.argv[1]
filt = sys.argv[2] if len(sys.argv) > 2 else None
side = None
groups = collections.OrderedDict()
other = []
for line in open(f'out/{name}/report.md', encoding='utf-8'):
    m = re.match(r'## (\w+) \(', line)
    if m:
        side = m.group(1)
        continue
    m = re.match(r"- `([^`]*)` marker `([^`]*)`: GitHub=(.*) lci=(.*)$", line.rstrip('\n'))
    if not m:
        if line.startswith('- '):
            other.append((side, line.strip()[:200]))
        continue
    job, key, gv, lv = m.groups()
    job = 'L' if 'ubuntu' in job else 'W'
    k = key
    mm = re.match(r'm\.(\w+)\.(?:_x2F)?(?:xo-)?([a-z]+\d+[a-z]?)', key)
    mm2 = re.match(r'm\.(\w+)\.(?:(q\d+|x\d+|n\d+[a-z]?)_x2F|(q\d+|x\d+|n\d+[a-z]?)$)', key)
    if key.startswith('s.'):
        cid = key[2:].lstrip('d') if name == 'xo-names' else key[2:]
    elif key.startswith('m.all.'):
        r = re.match(r'm\.all\.xo-([a-z0-9]+)', key)
        cid = r.group(1) if r else key
    elif mm2:
        cid = mm2.group(2) or mm2.group(3)
    else:
        cid = key
    if filt and not re.search(filt, cid):
        continue
    groups.setdefault(cid, []).append((side[0].upper(), job, key, gv, lv))
for cid, items in groups.items():
    sides = sorted({s for s, *_ in items})
    print(f'### {cid} ({"".join(sides)}, {len(items)})')
    for s, j, k, gv, lv in items[:8]:
        print(f'  {s}{j} {k}: GH={gv[:70]} lci={lv[:70]}')
    if len(items) > 8:
        print(f'  ... +{len(items) - 8}')
for s, l in other[:20]:
    print('OTHER', s, l)
