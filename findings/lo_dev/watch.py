#!/usr/bin/env python3
"""How much a cheap check would see: a list of names, sizes and mtimes of few fixed places, before and after the run.
watch.py [prefix...]: for each stored run (default mode, run 1) the changed places outside of the workspace, and those that the list sees."""
import json, os, re, sys
W = os.path.join(os.environ['LO_WORK'], 'res', 'new')
H = r'^/home/dev/'
WATCH = [r'^/etc/([^/]+/){0,2}[^/]+$', r'^/(opt|usr/local/(bin|lib|share|sbin)|usr/share|usr/bin)/[^/]+$', r'^/var/lib/dpkg/status$', r'^/var/spool/cron', H + r'\.[^/]+$', H + r'[^/.][^/]*$',
         H + r'\.(ssh|docker|kube|aws|gnupg|cargo|gradle|m2|local|local/bin|cargo/bin|rustup|rustup/toolchains|config|config/[^/]+|local/lib/[^/]+/site-packages)/[^/]+$', H + r'(bin|go/bin)/[^/]+$',
         r'^/usr/local/lib/node_modules/[^/]+$', r'^/var/lib/gems/[^/]+/gems/[^/]+$', r'^/root/\.[^/]+$']
WATCH = [re.compile(x) for x in WATCH]
OWN = re.compile(r'^/home/dev/(work|code)/repo(/|$)|^/tmp/|^/var/tmp|^/home/dev/\.cache/lci|^/home/dev/work(/lci-difftest|/_temp|/\.lci|$)|/telemetry(/|$)|^procs$|^ports$|^/dev/shm|^/home/dev/\.config/go$')
CACHE = re.compile(H + r'(\.cache|\.npm|\.cargo/(registry|git|\.[^/]+)|go/pkg|go$|\.m2/repository|\.gradle/(caches|daemon|native)|\.local/share/pnpm|\.yarn|\.java)|^/root/\.(npm|cache)')
n = out = seen = cacheonly = 0
miss = []
for fx in sorted(os.listdir(W)):
    if not fx.startswith(tuple(sys.argv[1:]) or ('',)):
        continue
    try:
        d = [json.loads(l) for l in open(os.path.join(W, fx, 'default.d1'))]
    except OSError:
        continue
    n += 1
    o = [p for p, w, t in d if not OWN.search(p) and not (w == 'changed' and t == 'mtime')]
    r = [p for p in o if not CACHE.search(p)]
    if o and not r:
        cacheonly += 1
    if not r:
        continue
    out += 1
    s = [p for p in r if any(x.search(p) for x in WATCH)]
    seen += bool(s)
    if s:
        print(fx, len(r), 'seen', len(s), s[:3])
    else:
        miss.append((fx, r[:4]))
print('runs', n, 'caches only', cacheonly, 'changed more than caches', out, 'seen by the list', seen)
for m in miss:
    print('  not seen', m)
