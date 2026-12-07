"""Group xs report.md marker diffs by case. python findings/xs_cmp.py <fixture>
Prints: case  L:GH|lci  W:GH|lci  (hash values shortened to 8 chars; '' = empty; None = missing)."""
import re, sys, collections
name = sys.argv[1]
rows = collections.OrderedDict()
for line in open(f'out/{name}/report.md', encoding='utf-8'):
    m = re.match(r"- `[^`]*\((ubuntu|windows)-latest\)` marker `([^`]*)`: GitHub=(.*) lci=(.*)$", line.rstrip('\n'))
    if not m:
        continue
    os_, key, gv, lv = m.groups()
    short = lambda v: v if len(v) < 20 else v[1:9]
    rows.setdefault(key, {})[os_[0].upper()] = (short(gv), short(lv))
for k, v in rows.items():
    print(f'{k:8} ' + '  '.join(f'{o}:{g}|{l}' for o, (g, l) in sorted(v.items())))
