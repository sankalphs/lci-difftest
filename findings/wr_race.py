#!/usr/bin/env python3
"""WR probe: does `lci plan/run --pr N` test a stale merge commit right after a head push?

Usage: wr_race.py <fixture> <rounds> [run]
Publishes the fixture with wr_pr.publish (PR fx/wr-base-N <- fx/wr-head-N), clones the head branch into
%TEMP%/wr-race, then per round: empty commit on the head, push, and at once `lci plan --pr N --json`
(or `lci run --pr N --isolate --json --parallel 1` with 'run'), plus API polls. Writes out/<fixture>--race/race.json.
"""
import json, os, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wr_pr as W  # noqa: E402

D, K = W.D, W.K


def api_pr(n):
    pr = json.loads(D.sh(['gh', 'api', f'repos/{D.REPO}/pulls/{n}']))
    return {'head': pr['head']['sha'], 'merge': pr.get('merge_commit_sha'), 'mergeable': pr.get('mergeable'),
            't': round(time.time(), 1)}


def main():
    name, rounds = sys.argv[1], int(sys.argv[2])
    mode = sys.argv[3] if len(sys.argv) > 3 else 'plan'
    out = D.out_dir(name + '--race')
    sp = K.state_path(name)
    st = json.load(open(sp)) if os.path.exists(sp) else W.publish(name)
    n = st['number']
    work = os.path.join(tempfile.gettempdir(), 'wr-race-' + name)
    if not os.path.isdir(work):
        subprocess.run(['git', 'clone', '-q', '--branch', st['head'], D.URL, work], check=True)
    g = lambda *a: subprocess.run(['git', '-C', work] + list(a), check=True, capture_output=True, text=True,
                                  env=K.GENV).stdout.strip()
    # Let GitHub settle the first merge commit.
    for _ in range(60):
        p = api_pr(n)
        if p['merge'] and p['mergeable'] is not None:
            break
        time.sleep(3)
    res = []
    for r in range(rounds):
        if mode == 'run':  # toggle bad.txt: even rounds add it (check fails), odd rounds remove it
            bad = os.path.join(work, 'bad.txt')
            if os.path.exists(bad):
                g('rm', '-q', 'bad.txt')
            else:
                open(bad, 'w').write('planted\n')
                g('add', 'bad.txt')
            g('commit', '-q', '-m', f'race {r} bad={os.path.exists(bad)}')
        else:
            g('commit', '-q', '--allow-empty', '-m', f'race {r}')
        head = g('rev-parse', 'HEAD')
        g('push', '-q', D.URL, st['head'])
        t_push = time.time()
        before = api_pr(n)
        if mode == 'run':
            cmd = ['lci', 'run', '--pr', str(n), '--isolate', '--json', '--parallel', '1', '--no-cache']
        else:
            cmd = ['lci', 'plan', '--pr', str(n), '--json']
        p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
        try:
            env = json.loads(p.stdout)
        except Exception:
            env = {'raw': p.stdout[-500:] + p.stderr[-500:]}
        rp = (env.get('result') or {}).get('replay') or {}
        prj = rp.get('pull_request') or {}
        merge = prj.get('merge_sha') or prj.get('merge_commit_sha') or (env.get('result') or {}).get('sha')
        p2 = subprocess.run(['git', '-C', work, 'rev-parse', f'{merge}^2'], capture_output=True, text=True).stdout.strip() if merge else ''
        polls = [before]
        for _ in range(10):
            polls.append(api_pr(n))
            if polls[-1]['head'] == head and polls[-1]['merge'] and polls[-1]['mergeable'] is not None:
                break
            time.sleep(2)
        row = {'round': r, 'pushed_head': head, 'bad_in_head': os.path.exists(os.path.join(work, 'bad.txt')), 'lci_seconds_after_push': round(time.time() - t_push, 1),
               'lci_exit': p.returncode, 'lci_error': env.get('error'), 'lci_replay': rp, 'lci_sha': merge,
               'lci_merge_parent2': p2, 'stale': bool(merge) and p2 != head, 'api_polls': polls}
        res.append(row)
        print(json.dumps({k: row[k] for k in ('round', 'lci_exit', 'stale', 'lci_sha', 'lci_merge_parent2', 'pushed_head')}),
              'api0', before, flush=True)
        json.dump(res, open(os.path.join(out, f'race-{mode}.json'), 'w'), indent=1)
        time.sleep(20)


if __name__ == '__main__':
    main()
