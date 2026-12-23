#!/usr/bin/env python3
"""NO collect: download small packages of 5 ecosystems, keep those with .github/workflows. Usage: python3 -I collect.py <dir> [workers]
Archives are data: only regular files with safe relative paths are written, below <dir>/src/<eco>__<name>/."""
import sys, os, json, re, io, tarfile, zipfile, urllib.request, concurrent.futures as cf, gzip
import importlib.util
sp = importlib.util.spec_from_file_location('names', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'names.py')); N = importlib.util.module_from_spec(sp); sp.loader.exec_module(N)
OUT = os.path.abspath(sys.argv[1]); os.makedirs(OUT + '/src', exist_ok=True)
MAXZ, MAXF, MAXT = 3_000_000, 300_000, 2_000_000
def get(u, lim=20_000_000):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'pkg-survey/1.0'}), timeout=40)
    b = r.read(lim + 1)
    if len(b) > lim: raise ValueError('too-large')
    return b
def J(u): return json.loads(get(u))
def lic(files, meta):
    t = ' '.join(v[:3000].decode('utf8', 'replace') for k, v in files.items() if '/' not in k and re.match(r'(?i)(licen[sc]e|copying|unlicense|mit-license)', k))
    r = []
    if re.search(r'Permission is hereby granted, free of charge', t): r.append('MIT')
    if re.search(r'Redistribution and use in source and binary forms', t): r.append('BSD')
    if re.search(r'Apache License', t): r.append('Apache-2.0')
    if re.search(r'Permission to use, copy, modify, and(/or)? distribute', t): r.append('ISC')
    if re.search(r'free and unencumbered software', t): r.append('Unlicense')
    if re.search(r'GENERAL PUBLIC|Mozilla Public', t): r.append('COPYLEFT')
    return r
def unpack(b, kind):
    f = {}
    if kind == 'zip':
        z = zipfile.ZipFile(io.BytesIO(b))
        it = [(i.filename, i.file_size, (lambda i=i: z.read(i)), (i.external_attr >> 16) & 0o111) for i in z.infolist() if not i.is_dir()]
    else:
        t = tarfile.open(fileobj=io.BytesIO(b))
        if kind == 'gem':
            t = tarfile.open(fileobj=io.BytesIO(t.extractfile('data.tar.gz').read()))
        it = [(m.name, m.size, (lambda m=m: t.extractfile(m).read()), m.mode & 0o111) for m in t.getmembers() if m.isreg()]
    for n, s, rd, x in it:
        f[n] = (s, rd, x)
    return f
def job(eco, name, url, strip, meta):
    r = {'eco': eco, 'name': name, 'url': url, **meta}
    try:
        b = get(url, MAXZ); kind = 'zip' if url.endswith('.zip') else 'gem' if eco == 'gem' else 'tar'
        ent = unpack(b, kind); files = {}; ex = []; tot = 0; big = 0
        if sum(v[0] for v in ent.values()) > 40_000_000: raise ValueError('unpacked too large')
        for n, (s, rd, x) in ent.items():
            p = n[len(strip):] if strip and n.startswith(strip) else ('/'.join(n.split('/')[1:]) if strip is None else n)
            if not p or p.startswith('/') or '\\' in p or '\0' in p or '..' in p.split('/') or '.git' in p.split('/'): continue
            tot += s; big = max(big, s)
            if s <= MAXF: files[p] = rd(); 
            if x: ex.append(p)
        wf = [p for p in files if re.match(r'\.github/workflows/[^/]+\.ya?ml$', p)]
        r.update(n=len(files), total=tot, big=big, lic=lic(files, meta), wf=wf)
        if wf:
            d = OUT + '/src/' + eco + '__' + re.sub(r'[^A-Za-z0-9.-]', '_', name)
            keep = r['ok'] = bool(big <= MAXF and tot <= MAXT and r['lic'] and 'COPYLEFT' not in r['lic'])
            r['dir'] = d; r['exec'] = ex
            for p, c in files.items():
                if not keep and not p.startswith('.github/'): continue
                q = os.path.join(d, p)
                assert os.path.realpath(q).startswith(OUT + '/src/')
                os.makedirs(os.path.dirname(q), exist_ok=True)
                open(q, 'wb').write(c)
    except Exception as e:
        r['err'] = repr(e)[:200]
    return r
def crate(n):
    v = [json.loads(l) for l in get('https://index.crates.io/' + ('1/' if len(n)==1 else '2/' if len(n)==2 else '3/'+n[0]+'/' if len(n)==3 else n[:2]+'/'+n[2:4]+'/') + n.lower()).decode().splitlines()]
    v = [x['vers'] for x in v if not x['yanked'] and '-' not in x['vers']][-1]
    return job('crate', n, f'https://static.crates.io/crates/{n}/{n}-{v}.crate', f'{n}-{v}/', {'v': v})
def pypi(n):
    d = J(f'https://pypi.org/pypi/{n}/json'); s = [u for u in d['urls'] if u['packagetype'] == 'sdist' and u['url'].endswith('.gz')]
    return job('pypi', n, s[0]['url'], None, {'v': d['info']['version']})
def gomod(n):
    e = re.sub('[A-Z]', lambda m: '!' + m.group().lower(), n); v = J(f'https://proxy.golang.org/{e}/@latest')['Version']
    return job('go', n, f'https://proxy.golang.org/{e}/@v/{v}.zip', f'{n}@{v}/', {'v': v})
def npm(n):
    d = J(f'https://registry.npmjs.org/{n.replace("/", "%2f")}/latest'); return job('npm', n, d['dist']['tarball'], None, {'v': d['version']})
def gem(n):
    v = J(f'https://rubygems.org/api/v1/gems/{n}.json')['version']; return job('gem', n, f'https://rubygems.org/downloads/{n}-{v}.gem', '', {'v': v})
def pack(n):
    p = J(f'https://repo.packagist.org/p2/{n}.json')['packages'][n][0]; return job('packagist', n, p['dist']['url'], None, {'v': p['version']})
def safe(f, n):
    try: return f(n)
    except Exception as e: return {'eco': f.__name__, 'name': n, 'err': repr(e)[:200]}
if __name__ == '__main__':
    only = sys.argv[2].split(',') if len(sys.argv) > 2 else ['crate','pypi','gomod','npm','gem','pack']
    todo = []
    if 'crate' in only:
        cs = []
        for p in range(1, 7): cs += [c['id'] for c in J(f'https://crates.io/api/v1/crates?sort=downloads&per_page=100&page={p}')['crates']]
        todo += [(crate, n) for n in cs if not re.match(r'windows|winapi|web-sys|js-sys', n)]
    for k, f, l in (('pypi', pypi, N.PYPI), ('gomod', gomod, N.GO), ('npm', npm, N.NPM), ('gem', gem, N.GEMS), ('pack', pack, N.PACKAGIST)):
        if k in only: todo += [(f, n) for n in dict.fromkeys(l)]
    with cf.ThreadPoolExecutor(12) as x: res = list(x.map(lambda a: safe(*a), todo))
    json.dump(res, open(OUT + '/index-' + '-'.join(only) + '.json', 'w'), indent=0)
    for e in sorted({r['eco'] for r in res}):
        q = [r for r in res if r['eco'] == e]
        print(e, 'seen', len(q), 'err', sum('err' in r for r in q), 'with workflows', sum(bool(r.get('wf')) for r in q), 'usable', sum(bool(r.get('ok')) for r in q))
