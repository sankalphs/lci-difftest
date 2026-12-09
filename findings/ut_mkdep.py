#!/usr/bin/env python3
"""UT: make tiny npm tarballs ut-dep-<v>.tgz (no scripts, no deps) and the package.json of fixtures/ut-reuse/web.
Usage: python findings/ut_mkdep.py <outdir> <version>...
"""
import gzip, io, json, os, sys, tarfile

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
for v in sys.argv[2:]:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w', format=tarfile.USTAR_FORMAT) as t:
        for name, data in (('package/package.json', json.dumps({'name': 'ut-dep', 'version': v, 'main': 'index.js'}, indent=1) + '\n'),
                           ('package/index.js', f"module.exports = '{v}';\n")):
            b = data.encode()
            ti = tarfile.TarInfo(name)
            ti.size, ti.mode, ti.mtime = len(b), 0o644, 499162500
            t.addfile(ti, io.BytesIO(b))
    raw = buf.getvalue()
    with open(os.path.join(out, f'ut-dep-{v}.tgz'), 'wb') as f:
        f.write(gzip.compress(raw, mtime=0))
    print('wrote', f'ut-dep-{v}.tgz')
