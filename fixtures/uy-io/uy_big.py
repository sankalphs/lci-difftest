import json, os, random
r = random.Random(7)
vals = [1, -2, 1.5, 0.25, -3.75, 123456789, 9007199254740991, 1e5, 2.5e-3, True, False, None,
        'plain', 'quo"te', 'back\\slash', 'nl\nline', 'tab\tx', 'ctl\u0001x', 'café', '中文',
        '\U0001F600', '<tag>&amp;', "it's", '', ' lead', 'trail ', '{{ x }}', '${{ y }}']
def item(d):
    if d > 3 or r.random() < 0.6:
        return r.choice(vals)
    if r.random() < 0.5:
        return [item(d + 1) for _ in range(r.randint(0, 4))]
    return {'k%d_%s' % (i, r.choice(['a', 'B', 'c_d', 'é'])): item(d + 1) for i in range(r.randint(0, 4))}
obj = {'items': [item(0) for _ in range(9000)], 'n': 9000}
j = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
arr = json.dumps(['e%05d-%s' % (i, r.choice(['x', 'yy', 'café', '中'])) for i in range(40000)], ensure_ascii=False)
with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
    f.write('j<<UYEOF\n%s\nUYEOF\n' % j)
    f.write('a<<UYEOF\n%s\nUYEOF\n' % arr)
print('DIFF::gen=%d %d' % (len(j), len(arr)))
