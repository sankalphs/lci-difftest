"""XL triage: per workflow, status + warnings (no Node 20 noise) + marker diffs, one side.

  python findings/xl_triage.py <fixture> <ubuntu|windows> [wf-substring]
"""
import json, re, sys

fx, os_ = sys.argv[1], sys.argv[2]
flt = sys.argv[3] if len(sys.argv) > 3 else ''
d = f'out/{fx}/'
g = json.load(open(d + 'xl-gh.json', encoding='utf-8'))
loc = json.load(open(d + ('xl-linux.json' if os_ == 'ubuntu' else 'xl-windows.json'), encoding='utf-8'))
ACT = re.compile(r'\S*[/\\]\.github[/\\]actions[/\\]')


def legs(rec):
    return [x for x in rec['legs'] if os_ in x['name']]


def norm(ws):
    return [ACT.sub('ACT/', x)[:170] for x in ws if 'Node.js 20 is deprecated' not in x]


for wf in sorted(g):
    if flt not in wf:
        continue
    if wf not in loc:
        print(wf, 'missing local')
        continue
    ga, la = legs(g[wf]), legs(loc[wf])
    if not ga or not la:
        print('==', wf, 'legs', len(ga), len(la), g[wf]['conclusion'], loc[wf].get('code'), loc[wf].get('error', '')[:150])
        continue
    a, b = norm(ga[0].get('warns', [])), norm(la[0].get('warns', []))
    ma, mb = ga[0]['markers'], la[0]['markers']
    md = [k for k in sorted(set(ma) | set(mb)) if ma.get(k) != mb.get(k)]
    if a or b or md or ga[0]['status'] != {'passed': 'success', 'failed': 'failure'}.get(la[0]['status'], la[0]['status']):
        print('==', wf, ga[0]['status'], la[0]['status'])
        for x in a:
            print('  GH ', x)
        for x in b:
            print('  lci', x)
        for k in md:
            print('  M', k, '|', (ma.get(k) or 'None')[:120], '|', (mb.get(k) or 'None')[:120])
