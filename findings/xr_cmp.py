"""XR: compare per-file results (after xk_tool local/wsl/gh).

  python findings/xr_cmp.py errs <fx>    GitHub error text of refused runs -> out/<fx>/xr-errs.json
  python findings/xr_cmp.py blobs <fx>   pushed blob sha == local file sha for every workflow file
  python findings/xr_cmp.py cmp <fx>     write out/<fx>/xr-report.md

Buckets per file: both refuse (match), GitHub refuses / lci runs, lci refuses / GitHub runs,
marker diffs, job conclusion diffs, no GitHub run.
"""
import html, json, os, re, subprocess, sys, urllib.request
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xk_tool  # noqa: E402

ROOT = xk_tool.ROOT
REPO = 'sankalphs/lci-difftest'
out = xk_tool.out


def errs(name):
    ghr = json.load(open(os.path.join(out(name), 'xk-gh.json'), encoding='utf-8'))
    res = {}
    for wf, r in sorted(ghr.items()):
        if r['legs']:
            continue
        try:
            t = urllib.request.urlopen(r['url']).read().decode('utf-8', 'replace')
        except Exception as e:  # noqa: BLE001
            res[wf] = f'? {e}'
            continue
        s = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)))
        i = s.find('Invalid workflow file')
        if i < 0:
            i = s.find('Error when evaluating')
        msg = s[i:i + 700] if i >= 0 else '?'
        res[wf] = msg.split(' Show more')[0][:500]
        print(wf, res[wf][:200])
    json.dump(res, open(os.path.join(out(name), 'xr-errs.json'), 'w', encoding='utf-8'), indent=1)


def blobs(name):
    sha = json.load(open(os.path.join(out(name), 'meta.json')))['sha']
    tree = json.loads(subprocess.run(['gh', 'api', f'repos/{REPO}/git/trees/{sha}?recursive=1'],
                                     capture_output=True, text=True, check=True).stdout)['tree']
    remote = {t['path']: t['sha'] for t in tree if t['type'] == 'blob'}
    wd = os.path.join(ROOT, 'fixtures', name, '.github', 'workflows')
    bad = 0
    for f in sorted(os.listdir(wd)):
        loc = subprocess.run(['git', 'hash-object', '--no-filters', os.path.join(wd, f)], capture_output=True,
                             text=True, check=True).stdout.strip()
        rem = remote.get('.github/workflows/' + f)
        if loc != rem:
            bad += 1
            print('BLOB DIFF', f, loc, rem)
    print('blobs checked', len(os.listdir(wd)), 'bad', bad)


def lrefused(l):
    return l['code'] not in ('', 'run.job_failed') and not l['legs']


def cmp(name, sides='windows,linux'):
    d = out(name)
    ghr = json.load(open(os.path.join(d, 'xk-gh.json'), encoding='utf-8'))
    ep = os.path.join(d, 'xr-errs.json')
    gerr = json.load(open(ep, encoding='utf-8')) if os.path.exists(ep) else {}
    lines = [f'# {name} (xr_cmp)', '']
    summary = {}
    for side in sides.split(','):
        p = os.path.join(d, f'xk-{side}.json')
        if not os.path.exists(p):
            continue
        loc = json.load(open(p, encoding='utf-8'))
        lines += [f'## {side}', '']
        nd = nm = 0
        for wf in sorted(set(ghr) | set(loc)):
            g, l = ghr.get(wf), loc.get(wf)
            if g is None:
                lines.append(f'- **{wf}**: NO GitHub run; lci exit {l["exit"]} {l["code"]} {l["error"][:200]}')
                nd += 1
                continue
            if l is None:
                lines.append(f'- **{wf}**: no lci result')
                nd += 1
                continue
            grf, lrf = not g['legs'], lrefused(l)
            if grf and lrf:
                nm += 1
                lines.append(f'- {wf}: both refuse. GitHub: {gerr.get(wf, "?")[:220]} | lci: {l["error"][:220]}')
                continue
            if grf:
                lines.append(f'- **{wf}** ({g["url"]}): GITHUB REFUSES, lci runs (exit {l["exit"]}). GitHub: {gerr.get(wf, "?")[:300]}')
                nd += 1
                continue
            if lrf:
                lines.append(f'- **{wf}** ({g["url"]}): LCI REFUSES, GitHub runs ({g["conclusion"]}). lci: {l["error"][:300]}')
                nd += 1
                continue
            diffs = []
            gm, lm = {}, {}
            for lg in g['legs']:
                gm.update(lg['markers'])
            for lg in l['legs']:
                lm.update(lg['markers'])
            for k in sorted(set(gm) | set(lm)):
                a, b = gm.get(k), lm.get(k)
                a2 = xk_tool.norm_val(a) if a is not None else None
                b2 = xk_tool.norm_val(b) if b is not None else None
                if a2 != b2:
                    diffs.append(f'MARK {k}: GitHub={a2} lci={b2}')
            gs = sorted(lg['status'] for lg in g['legs'])
            ls = sorted(xk_tool.ST.get(lg['status'], lg['status']) for lg in l['legs'])
            if gs != ls:
                diffs.append(f'JOBS GitHub={gs} lci={ls} lci-errors={[lg["error"][:150] for lg in l["legs"] if lg["error"]]}')
            gn = sorted(lg['name'] for lg in g['legs'])
            ln = sorted(lg['name'] for lg in l['legs'])
            if gn != ln:
                diffs.append(f'NAMES GitHub={gn} lci={ln}')
            if diffs:
                lines.append(f'- **{wf}** ({g["url"]}):')
                lines += ['  - ' + x[:600] for x in diffs]
                nd += len(diffs)
            else:
                nm += 1
        summary[side] = (nd, nm)
        lines.append('')
    open(os.path.join(d, 'xr-report.md'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines))
    print('summary (diffs, matched files)', summary)


if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    {'errs': errs, 'blobs': blobs, 'cmp': cmp}[cmd](name, *sys.argv[3:])
