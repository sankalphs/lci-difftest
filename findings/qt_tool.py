"""QT driver. One lci run at a time, --parallel 1.

  python findings/qt_tool.py sum <lci.json>          print invalid files, job statuses and DIFF markers
  python findings/qt_tool.py gh <sha>                 GitHub runs of a sha: per workflow file conclusion,
                                                      job conclusions, DIFF markers (prints only those)
Local runs: clone fx/<fixture> into %TEMP%/qt-scratch and run
  lci run --json --no-cache --os-policy all --parallel 1 > <out>.json
"""
import json, os, re, subprocess, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
MARK = re.compile(r'DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
REPO = 'sankalphs/lci-difftest'


def marks(text):
    m = {}
    for line in text.splitlines():
        line = re.sub(r'^﻿?\d{4}-\d\d-\d\dT[\d:.]+Z ', '', line).rstrip('\r')
        mm = MARK.match(line)
        if mm:
            m[mm.group(1)] = mm.group(2)[:200]
    return m


def summ(path):
    j = json.load(open(path, encoding='utf-8'))
    r = j.get('result') or {}
    print('ok', j.get('ok'), 'error', (j.get('error') or {}).get('message', '')[:200])
    for iw in r.get('invalid_workflows') or []:
        print('INVALID', iw.get('file') or iw.get('path'), '|', json.dumps(iw)[:400])
    full = j.get('_full') or {}
    ld = r.get('log_dir')
    if not full and ld and os.path.exists(os.path.join(ld, 'result.json')):
        full = json.load(open(os.path.join(ld, 'result.json'), encoding='utf-8'))
    for jb in full.get('jobs', r.get('jobs', [])) or []:
        for lg in jb.get('legs') or [jb]:
            mk = {}
            errs = []
            for st in lg.get('steps') or []:
                lp = os.path.join(ld or '', st.get('log') or '')
                mk.update(st.get('_marks') or {})
                if st.get('log') and os.path.isfile(lp):
                    mk.update(marks(open(lp, encoding='utf-8', errors='replace').read()))
                if st.get('status') not in ('passed', 'success'):
                    errs.append(f"{st.get('name','')[:40]}:{st.get('status')}:{(st.get('error') or '')[:300]}")
            print('JOB', jb.get('id'), lg.get('status'), lg.get('reason', ''), (lg.get('error') or '')[:300], mk, errs)
    anns = full.get('annotations') or r.get('annotations') or []
    if anns:
        print('ANNOTATIONS', len(anns), 'omitted', full.get('annotations_omitted', r.get('annotations_omitted')))


def gh(sha):
    runs = json.loads(subprocess.check_output(['gh', 'api', f'repos/{REPO}/actions/runs?head_sha={sha}&per_page=100'],
                                              encoding='utf-8'))['workflow_runs']
    for rn in sorted(runs, key=lambda x: x['path']):
        line = [os.path.basename(rn['path']), str(rn['status']), str(rn['conclusion']), str(rn['id'])]
        jobs = json.loads(subprocess.check_output(['gh', 'api', f"repos/{REPO}/actions/runs/{rn['id']}/jobs?per_page=100"],
                                                  encoding='utf-8'))['jobs']
        for jb in jobs:
            mk = {}
            if jb['conclusion'] not in ('skipped', None):
                try:
                    log = subprocess.check_output(['gh', 'api', '--allow-escape-sequences', f"repos/{REPO}/actions/jobs/{jb['id']}/logs"],
                                                  encoding='utf-8', errors='replace', stderr=subprocess.DEVNULL)
                    mk = marks(log)
                except subprocess.CalledProcessError:
                    mk = {'_log': 'none'}
            line.append(f"[{jb['name'][:40]} {jb['conclusion']} {mk}]")
        print(' '.join(line))


if __name__ == '__main__':
    {'sum': summ, 'gh': gh}[sys.argv[1]](*sys.argv[2:])
