#!/usr/bin/env python3
"""Extra PR checks (prefix k), Windows lci only. PRs must still be open.

  pr_k_extra.py mode <fixture> <headpr|iso>   -> out/<fixture>--<mode>/ (compared to the --pr gh.json)
  pr_k_extra.py opened <fixture>              -> --event-file with action opened, against the H1 (opened) runs
"""
import json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pr_k as P  # noqa: E402

D = P.D


def mode(name, m):
    st = json.load(open(P.state_path(name)))
    d = D.out_dir(name + '--' + m)
    shutil.copy(os.path.join(D.out_dir(name + '--pr'), 'gh.json'), os.path.join(d, 'gh.json'))
    try:
        P.run_win(st, m, os.path.join(d, 'windows.json'))
    except Exception as e:
        print('ERROR', name, m, e)
    w = json.load(open(os.path.join(d, 'windows.json'), encoding='utf-8'))
    print('lci exit', w['exit'], 'error', json.dumps(w.get('error'))[:500])
    D.compare(name + '--' + m)


def opened(name):
    st = json.load(open(P.state_path(name)))
    v = name + '--open'
    d = D.out_dir(v)
    json.dump({'name': v, 'branch': st['head'], 'sha': st['h1'], 'pushed': 0},
              open(os.path.join(d, 'meta.json'), 'w'), indent=1)
    D.gh(v)
    ev = json.load(open(os.path.join(D.out_dir(name + '--pr'), 'event.json')))
    ev = {'action': 'opened', 'number': ev['number'], 'pull_request': ev['pull_request'],
          'repository': ev['repository']}
    evp = os.path.join(d, 'event.json')
    json.dump(ev, open(evp, 'w'), indent=1)
    P.run_win(st, 'ef', os.path.join(d, 'windows.json'), (evp,))
    D.compare(v)


if __name__ == '__main__':
    if sys.argv[1] == 'mode':
        mode(sys.argv[2], sys.argv[3])
    else:
        opened(sys.argv[2])
