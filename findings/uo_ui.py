"""UO: findings/ui_lci.py for runs of the lci MAIN build (private LCI_STATE_DIR).

python findings/uo_ui.py <fixture>   (after `python findings/uo_tool.py both <fixture>`)
Reads GitHub from out/<fixture>/gh-*.log and lci from the newest run under the private state dirs
(%TEMP%/uo-state/state/runs, WSL /var/tmp/uo-state/state/runs) whose result.json names the fixture branch.
"""
import glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_lci  # noqa: E402

TEMP = os.environ.get('TEMP', '')
ROOTS = {'windows': os.path.join(TEMP, 'uo-state', 'state', 'runs'),
         'linux': ui_lci.win_path('/var/tmp/uo-state/state/runs')}


def newest(fx, side):
    best = None
    for rj in glob.glob(os.path.join(ROOTS[side], '*', 'result.json')):
        if ('fx/' + fx) not in open(rj, encoding='utf-8', errors='replace').read():
            continue
        if best is None or os.path.getmtime(rj) > os.path.getmtime(best):
            best = rj
    return os.path.dirname(best) if best else None


def lci_side(fx, side):
    rd = newest(fx, side)
    print(f'  [{side}] run dir: {os.path.basename(rd) if rd else None}')
    return _side(rd) if rd else {}


def _side(rd):
    res = json.load(open(os.path.join(rd, 'result.json'), encoding='utf-8'))
    jobs = {}
    for job in res.get('jobs', []):
        for leg in job.get('legs') or []:
            rows = []
            ui_lci.walk(leg.get('steps'), rows)
            info = []
            for name, summ, log, num in rows:
                hx = open(os.path.join(rd, summ), 'rb').read()[:200].hex() if summ else 'NONE'
                info.append((name, num, summ, hx, ''))
            jobs[job['id'] + '/' + leg.get('name', '')] = info
    return jobs


if __name__ == '__main__':
    ui_lci.lci_side = lci_side
    ui_lci.main()
