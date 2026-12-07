"""Multiset compare of GitHub check-run annotations and lci result.json annotations (YM).

Usage: python findings/ym_annot_cmp.py <fixture>...   (from D:\\Coding\\lci-difftest, after `all`)
Unlike o_annot_cmp.py it counts duplicates and keeps the raw GitHub path (".github" = no file).
Writes out/<fixture>/ym_annotations.md and prints it.
"""
import collections, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import o_annot_cmp as o  # noqa: E402

LEVEL = {'failure': 'error', 'warning': 'warning', 'notice': 'notice'}


def gh_raw(job_id):
    for _ in range(3):
        r = subprocess.run(['gh', 'api', '--paginate', f'repos/{o.REPO}/check-runs/{job_id}/annotations'],
                           capture_output=True, text=True, encoding='utf-8')
        if r.returncode == 0:
            break
    res = []
    for a in json.loads(r.stdout or '[]'):
        if o.NOISE.match(a['message'] or ''):
            continue
        res.append((LEVEL.get(a['annotation_level'], a['annotation_level']), a['message'], a.get('title') or '',
                    a.get('path') or '', a.get('start_line') or 0, a.get('end_line') or 0,
                    a.get('start_column') or 0, a.get('end_column') or 0))
    return res


def lci_raw(res):
    names = {}
    for job in res.get('jobs', []):
        for i, leg in enumerate(job.get('legs') or []):
            wf = job['key'].split('/')[0]
            names[(job['key'], leg.get('index', i))] = wf + '/' + leg.get('name', job['id'])
    by = {}
    for a in res.get('annotations', []):
        k = names.get((a['job'], a['leg'])) or f"{a['job']}#{a['leg']}"
        by.setdefault(k, []).append((a['level'], a['message'], a.get('title', ''), a.get('file', ''),
                                     a.get('line', 0), a.get('end_line', 0), a.get('col', 0),
                                     a.get('end_column', 0), a.get('step'), a.get('action', '')))
    return by


def main(names):
    for name in names:
        d = os.path.join(o.ROOT, 'out', name)
        ghr = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))
        lines = [f'# ym annotations {name}', '']
        for side in ('windows', 'linux'):
            p = os.path.join(d, side + '.json')
            if not os.path.exists(p):
                continue
            loc = json.load(open(p, encoding='utf-8'))
            la = lci_raw(o.lci_result(side, loc['work']))
            lines += [f'## {side}', '']
            for k, g in sorted(ghr['jobs'].items()):
                if g['os'] != side or g['conclusion'] == 'skipped':
                    continue
                jid = g['url'].rstrip('/').split('/')[-1]
                ga = gh_raw(jid)
                ll = la.get(k, [])
                lines.append(f'### `{k}` job {jid}: GitHub {len(ga)}, lci {len(ll)}')
                lines += ['  - GH  ' + repr(x) for x in ga]
                lines += ['  - LCI ' + repr(x) for x in ll]
                gc = collections.Counter((x[0], x[1], x[2]) for x in ga)
                lc = collections.Counter((x[0], x[1], x[2]) for x in ll)
                if gc != lc:
                    lines.append(f'  - DIFF level/msg/title: only GH {dict(gc - lc)!r} only lci {dict(lc - gc)!r}')
            lines.append('')
        open(os.path.join(d, 'ym_annotations.md'), 'w', encoding='utf-8').write('\n'.join(lines))
        print('\n'.join(lines))


if __name__ == '__main__':
    main(sys.argv[1:])
