#!/usr/bin/env python3
"""One `lci run` (twice) on a developer machine that is thrown away; everything that is different afterwards.

lo_run.py [--old] [--keep] [--skip-done] [--runs N] [--tag T] MODE FIXTURE...     MODE: default | isolate | hosted
lo_run.py show FIXTURE...                                            damage and GitHub comparison from the stored results
Environment: LO_WORK (own folder: tc/ is a warm tool cache, res/ the results), LCI_NEW and LCI_OLD (binaries), HTTPS_PROXY.
Containers: lo-<pid>, image lo-dev (3 GB; a container can need 1 to 2 GB more, so look at the disk); no docker socket, no privileged mode.
Because the proxy listens on 127.0.0.1 of the host, the containers use the network of the host.
"""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
W = os.path.realpath(os.environ['LO_WORK'])
URL = 'https://github.com/sankalphs/lci-difftest.git'
CA = '/etc/ssl/certs/ca-certificates.crt'
PATHS = '/home/dev/.local/bin:/home/dev/bin:/home/dev/.cargo/bin:/home/dev/go/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'


def sh(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, errors='replace', **k)


def case(fx, mode, old, keep, runs, tag):
    name = f'lo-{os.getpid()}'
    base = 'code' if mode == 'hosted' else 'work'   # --hosted uses ~/work when the user has none
    port = str(20000 + os.getpid() % 10000)
    px = os.environ['HTTPS_PROXY']
    assert '@' not in px, 'the proxy address has a password'
    host = px.split('//')[1].split(':')
    env = {'HOME': '/home/dev', 'USER': 'dev', 'LOGNAME': 'dev', 'SHELL': '/bin/bash', 'LANG': 'C.UTF-8', 'PATH': PATHS, 'LO_PORT': port, 'LO_BASE': '/home/dev/' + base,
           'HTTPS_PROXY': px, 'https_proxy': px, 'NO_PROXY': 'localhost,127.0.0.1', 'no_proxy': 'localhost,127.0.0.1', 'NODE_EXTRA_CA_CERTS': CA,
           'SSL_CERT_FILE': CA, 'PIP_CERT': CA, 'REQUESTS_CA_BUNDLE': CA, 'CURL_CA_BUNDLE': CA,
           'JAVA_TOOL_OPTIONS': f'-Dhttps.proxyHost={host[0]} -Dhttps.proxyPort={host[1]} -Dhttp.nonProxyHosts=localhost|127.0.0.1'}
    od = os.path.join(W, 'res', tag or 'new', fx)
    os.makedirs(od, exist_ok=True)
    lci = os.environ['LCI_OLD' if old else 'LCI_NEW']
    cmd = ['docker', 'run', '-d', '--init', '--name', name, '--network', 'host', '--memory', '5g', '--add-host', 'intranet.example.invalid:10.1.2.3', '--add-host', os.uname().nodename + ':127.0.1.1',
           '-v', HERE + ':/lo/dev:ro', '-v', os.path.join(W, 'tc') + ':/lo/tc:ro', '-v', lci + ':/lo/bin/lci:ro']
    for k, v in env.items():
        cmd += ['-e', f'{k}={v}']
    r = sh(*cmd, 'lo-dev')
    if r.returncode:
        return print(fx, mode, 'docker run failed', r.stderr[-300:])
    X = lambda u, c, t=900: sh('docker', 'exec', '-u', u, name, 'bash', '-c', 'umask 022; ' + c, timeout=t)  # noqa: E731
    try:
        X('root', 'touch /.lo-throwaway /.nr-throwaway; ln -s /lo/bin/lci /usr/local/bin/lci; mkdir -p /lo/out; chmod 777 /lo/out')
        X('dev', 'test $LO_BASE = ~/work || mv ~/work $LO_BASE; mkdir -p ~/.cache/lci && cp -a /lo/tc/. ~/.cache/lci/; cd $LO_BASE && setsid nohup python3 -m http.server --bind 127.0.0.1 $LO_PORT >/dev/null 2>&1 & sleep 1')
        c = X('dev', f'cd $LO_BASE && git clone -q --single-branch -b fx/{fx} {URL} repo && cd repo && git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx} && git rev-parse HEAD')
        if c.returncode:
            return print(fx, mode, 'clone failed', c.stderr[-300:])
        S = 'python3 /lo/dev/snap.py '
        X('dev', 'bash /lo/dev/health.sh > /lo/out/h0')
        X('root', S + 'take /lo/out/s0')
        args = {'default': '', 'isolate': '--isolate', 'hosted': '--hosted'}[mode]
        cfgp = os.path.join(ROOT, 'fixtures', fx, 'difftest.json')
        extra = json.load(open(cfgp)).get('lci_args', []) if os.path.exists(cfgp) else []
        for n in range(1, runs + 1):
            try:
                X('dev', f'timeout 420 python3 /lo/dev/inside.py /lo/out/r{n}.json --os-policy strict --no-cache {args} {" ".join(extra)}', 460)
            except subprocess.TimeoutExpired:
                print(fx, mode, 'run', n, 'timeout')
            X('root', S + f'take /lo/out/s{n}')
            d = X('root', S + f'diff /lo/out/s{n-1} /lo/out/s{n}').stdout
            open(os.path.join(od, f'{mode}.d{n}'), 'w').write(d)
            h = X('dev', f'bash /lo/dev/health.sh | tee /lo/out/h{n}').stdout
            open(os.path.join(od, f'{mode}.h{n}'), 'w').write(h)
            open(os.path.join(od, f'{mode}.r{n}.json'), 'w').write(X('root', f'cat /lo/out/r{n}.json').stdout)
            X('root', S + f'take /lo/out/s{n}')                    # the checks themselves do not count
        open(os.path.join(od, f'{mode}.h0'), 'w').write(X('dev', 'cat /lo/out/h0').stdout)
        open(os.path.join(od, f'{mode}.calls'), 'w').write(X('dev', 'cat /var/tmp/systemctl.calls 2>/dev/null').stdout)
        open(os.path.join(od, f'{mode}.dockerdiff'), 'w').write(sh('docker', 'diff', name).stdout)
    finally:
        if keep:
            print('kept', name)
        else:
            sh('docker', 'rm', '-f', name)
    show(fx, mode, tag, runs)


RULES = [  # path class; the first that matches counts
    ('lci: run records in .git/lci', r'^/home/dev/(?:work|code)/repo/\.git/lci(/|$)'), ('lci: cache folder', r'^/home/dev/\.cache/lci(/|$)'),
    ('lci: slots and temp in /tmp', r'^/tmp/lci'), ('lci: ~/work of --hosted', r'^/home/dev/work(/lci-difftest|/_temp|/\.lci|$)'), ('repo: .git', r'^/home/dev/(?:work|code)/repo/\.git(/|$)'), ('repo: files', r'^/home/dev/(?:work|code)/repo(/|$)'),
    ('home: other work', r'^/home/dev/(code|other|work/(?!lci-difftest|_temp|\.lci))(/|$)'),
    ('home: shell files', r'^/home/dev/\.(bashrc|profile|bash_profile|zshrc|bash_login)$'), ('home: git config', r'^/home/dev/(\.gitconfig|\.config/git|\.netrc|\.git-credentials|\.gitignore)'),
    ('home: ssh', r'^/home/dev/\.ssh'), ('home: logins', r'^/home/dev/\.(aws|kube|docker|npmrc|pypirc|config/gh|gnupg)'),
    ('home: tool config', r'^/home/dev/(\.cargo/config|\.config/pip|\.config/go|\.gemrc|\.m2/(settings|toolchains)|\.gradle/gradle.properties|\.rustup/settings|\.config)'),
    ('home: installed tools', r'^/home/dev/(\.local|bin|go/bin|\.cargo/bin|\.rustup|\.nvm|\.bun|\.deno|\.dotnet|\.gem|\.sdkman)'),
    ('home: caches', r'^/home/dev/(\.cache|\.npm|\.cargo|go|\.m2|\.gradle|\.nuget|\.bundle|\.local/share/pnpm|\.yarn|\.node-gyp|\.java)'), ('home: other', r'^/home/dev'),
    ('root home', r'^/root'), ('/etc: apt', r'^/etc/apt'), ('/etc: git', r'^/etc/gitconfig'), ('/etc: hosts, zone, users', r'^/etc/(hosts|localtime|timezone|passwd|shadow|group|gshadow|subuid|subgid|hostname|resolv)'), ('/etc: other', r'^/etc'),
    ('/usr/local', r'^/usr/local'), ('/opt', r'^/opt'), ('/usr, /var by apt', r'^/(usr|var|lib|bin|sbin|boot)'), ('/tmp', r'^/(tmp|var/tmp)'), ('crontab', r'^/var/spool/cron'), ('/dev/shm', r'^/dev/shm'), ('processes', r'^procs$'), ('ports', r'^ports$'), ('other', r''),
]
RULES = [(n, re.compile(p)) for n, p in RULES]


def cls(p):
    return next(n for n, r in RULES if r.match(p))


def diffs(fx, mode, n, tag):
    p = os.path.join(W, 'res', tag or 'new', fx, f'{mode}.d{n}')
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def health(fx, mode, tag, a, b):
    r = []
    for n in (a, b):
        p = os.path.join(W, 'res', tag or 'new', fx, f'{mode}.h{n}')
        r.append(dict(l.rstrip('\n').split('=', 1) for l in open(p) if '=' in l) if os.path.exists(p) else {})
    return [(k, r[0].get(k), r[1].get(k)) for k in r[0] if r[0].get(k) != r[1].get(k)]


def show(fx, mode, tag, runs=2):
    od = os.path.join(W, 'res', tag or 'new', fx)
    print(f'=== {fx} {mode} {tag or ""}')
    g = os.path.join(W, 'gh', fx + '.json')                          # ghget.py
    g = g if os.path.exists(g) else os.path.join(ROOT, 'out', fx, 'gh.json')
    gj = json.load(open(g))['jobs'] if os.path.exists(g) else None
    for n in range(1, runs + 1):
        try:
            r = json.load(open(os.path.join(od, f'{mode}.r{n}.json')))
        except (OSError, ValueError):
            print(f'  run {n}: no result')
            continue
        print(f'  run {n}: exit {r["exit"]}', 'error ' + json.dumps(r['error'])[:200] if r.get('error') and 'job_failed' not in str(r['error']) else '', f'plan warnings {len(r["plan"].get("warnings") or [])}')
        for w in (r.get('warnings') or []):
            print('    warning:', str(w)[:260])
        for w in (r.get('gaps') or []):
            print('    gap:', json.dumps(w)[:200])
        for k in sorted(set(gj or {}) | set(r['jobs'])):
            x, y = (gj or {}).get(k), r['jobs'].get(k)
            if gj is None:
                print('    job', k, y['conclusion'], y['reason'], y['tail'][-160:].replace('\n', '|') if y['conclusion'] == 'failure' else '')
                continue
            if x is None or y is None:
                print('    job', k, 'only on', 'GitHub ' + x['conclusion'] if x else 'lci ' + y['conclusion'])
                continue
            if x['conclusion'] != y['conclusion']:
                print('    JOB', k, 'GitHub', x['conclusion'], 'lci', y['conclusion'], y['reason'], '|', y['tail'][-300:].replace('\n', '|'))
            for m in sorted(set(x['markers']) | set(y['markers'])):
                if x['markers'].get(m) != y['markers'].get(m):
                    print('    marker', k, m, 'GitHub', repr(x['markers'].get(m))[:90], 'lci', repr(y['markers'].get(m))[:90])
        c = {}
        for p, w, t in diffs(fx, mode, n, tag):
            c.setdefault(cls(p), []).append((p, w, t))
        for k, v in c.items():
            ch = [x for x in v if x[1] != 'new']
            print(f'    [{k}] {sum(x[1] == "new" for x in v)} new, {sum(x[1] == "changed" for x in v)} changed, {sum(x[1] == "gone" for x in v)} gone:',
                  '; '.join(f'{p} {w} {t}' if w != 'new' else p for p, w, t in ((ch + v)[:3] if not k.startswith('lci') else v[:1]))[:330])
        for k, a, b in health(fx, mode, tag, n - 1, n):
            print(f'    HEALTH {k}: {a!s:.140} -> {b!s:.200}')


def main():
    a = sys.argv[1:]
    old = keep = skip = False
    runs, tag = 2, None
    while a and a[0].startswith('--'):
        o = a.pop(0)
        if o == '--old':
            old, tag = True, tag or 'old'
        elif o == '--skip-done':
            skip = True
        elif o == '--keep':
            keep = True
        elif o == '--runs':
            runs = int(a.pop(0))
        elif o == '--tag':
            tag = a.pop(0)
    if a[0] == 'show':
        for fx in a[1:]:
            for m in ('default', 'isolate', 'hosted'):
                if os.path.exists(os.path.join(W, 'res', tag or 'new', fx, f'{m}.d1')):
                    show(fx, m, tag, runs)
        return
    for fx in a[1:]:
        if skip and os.path.exists(os.path.join(W, 'res', tag or 'new', fx, a[0] + '.h2')):
            continue
        case(fx, a[0], old, keep, runs, tag)
        sys.stdout.flush()


main()
