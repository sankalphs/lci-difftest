"""TN: summarize tn_vx.sh outputs. Usage: python findings/tn_vxsum.py <out_prefix>..."""
import json, sys


def wf_rows(path):
    try:
        d = json.load(open(path, encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        return f'unreadable: {e}'
    r = d.get('result', d)
    out = []
    for w in r.get('workflows') or r.get('plan', {}).get('workflows') or []:
        out.append(f"{w.get('file') or w.get('name')}:{w.get('status') or w.get('decision') or ''}"
                   f"{'/' + (w.get('reason') or w.get('filter') or '') if (w.get('reason') or w.get('filter')) else ''}")
    for j in r.get('jobs') or []:
        out.append(f"{j.get('id') or j.get('job')}:{j.get('status')}{'/' + j['reason'] if j.get('reason') else ''}")
    extra = {k: r.get(k) for k in ('diff_base',) if r.get(k)}
    g = r.get('git') or {}
    if g:
        extra.update({k: g.get(k) for k in ('upstream', 'diff_base') if g.get(k)})
    return ' '.join(out) + (' ' + json.dumps(extra) if extra else '')


for p in sys.argv[1:]:
    for part in ('543-plan', '543-run', '544-plan', '544-ctl'):
        print(p.split('/')[-1], part, wf_rows(f'{p}-{part}.json')[:600])
