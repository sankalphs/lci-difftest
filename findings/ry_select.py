#!/usr/bin/env python3
"""RY: list s*/r* fixtures of the current wave with their recorded state.

Prints JSON lines to stdout: fixture, old side status, recorded mtime (UTC), min, issues, flags.
"""
import glob, json, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALL = time.mktime(time.strptime('2026-12-14 15:35:28', '%Y-%m-%d %H:%M:%S')) - time.timezone  # UTC
sys.path.insert(0, os.path.join(ROOT, 'findings'))
import sa_tool as S  # noqa: E402


def issue_map():
    filed = json.load(open(os.path.join(ROOT, 'findings', 'filed.json'), encoding='utf-8'))
    m = {}
    for p in glob.glob(os.path.join(ROOT, 'findings', 'issues-*.json')):
        try:
            arr = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        for e in arr if isinstance(arr, list) else []:
            url = filed.get(e.get('key', ''))
            if not url:
                continue
            n = int(url.rsplit('/', 1)[1])
            for fx in re.findall(r'[Mm]inimal fixtures?:? *`([a-z0-9-]+)`', e.get('body', '')) + \
                    re.findall(r'`([sr][a-z]-[a-z0-9-]+)`', e.get('body', '')):
                m.setdefault(fx, set()).add(n)
    return m


HEAVY = re.compile(r'setup-java|setup-dotnet|setup-ruby|setup-php|setup-perl|setup-beam|setup-zig|setup-deno|'
                   r'terraform|gradle|maven|cargo|rustup|docker|services:|container:|--isolate|--hosted|'
                   r'pull_request|workflow_run|repository_dispatch|schedule:', re.I)


def main():
    im = issue_map()
    for fx in sorted(os.listdir(os.path.join(ROOT, 'fixtures'))):
        if not re.match(r'^[sr][a-z]-', fx):
            continue
        d = os.path.join(ROOT, 'out', fx)
        rec = {'fx': fx, 'min': '-min-' in fx}
        if not os.path.exists(os.path.join(d, 'gh.json')) or not os.path.exists(os.path.join(d, 'meta.json')):
            rec['skip'] = 'no gh.json/meta'
            print(json.dumps(rec))
            continue
        rec['old'] = S.sides(os.path.join(d, 'report.md'))
        mt = {s: os.path.getmtime(os.path.join(d, s + '.json')) for s in ('windows', 'linux')
              if os.path.exists(os.path.join(d, s + '.json'))}
        rec['after_install'] = {s: t > INSTALL for s, t in mt.items()}
        rec['secs'] = {}
        for s in ('windows', 'linux'):
            p = os.path.join(d, s + '.json')
            if os.path.exists(p):
                try:
                    j = json.load(open(p, encoding='utf-8'))
                    rec['secs'][s] = j.get('seconds')
                    rec.setdefault('args', j.get('cmd', [])[5:])
                except Exception:
                    pass
        txt = S.fx_text(fx)
        fdir = os.path.join(ROOT, 'fixtures', fx)
        rec['heavy'] = sorted(set(m.group(0).lower() for m in HEAVY.finditer(txt)))
        rec['driver'] = [f for f in ('zl.json', 'u.json') if os.path.exists(os.path.join(fdir, f))]
        rec['wsl_lacks'] = S.wsl_lacks(txt)
        rec['issues'] = sorted(im.get(fx, []))
        print(json.dumps(rec))


if __name__ == '__main__':
    main()
