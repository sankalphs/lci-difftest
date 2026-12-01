import argparse, glob, json, os
p = argparse.ArgumentParser(); p.add_argument('--shards', type=int); p.add_argument('--timings'); p.add_argument('--table', action='store_true'); p.add_argument('dir')
a = p.parse_args()
t = json.load(open(a.timings)) if os.path.exists(a.timings) else {}
files = sorted(glob.glob(a.dir + '/test_*.py'))
avg = sum(t.values()) / len(t) if t else 1
bins = [[0, []] for _ in range(a.shards)]
for f in sorted(files, key=lambda f: (-t.get(f, avg), f)):
    b = min(bins, key=lambda b: b[0]); b[0] += t.get(f, avg); b[1].append(f)
if a.table:
    print('| shard | weight | files |\n|---|---|---|'); [print(f'| {i+1} | {b[0]} | {" ".join(b[1])} |') for i, b in enumerate(bins)]
else:
    inc = [{'shard': i + 1, 'files': b[1], **({'tz': 'Pacific/Apia'} if i == 1 else {})} for i, b in enumerate(bins) if b[1]]
    print('matrix=' + json.dumps({'include': inc}, separators=(',', ':'))); print('shards=%d' % len(inc))
