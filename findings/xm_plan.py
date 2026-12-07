#!/usr/bin/env python3
"""XM: run `lci plan --json` for every measured ref of an XM build repo (Windows or WSL).

  python3 xm_plan.py <build-repo> <manifest.json> <out.json> <work-dir> <lci> [--run]

The work dir gets a clone of the build repo (remote branches = the pushed base refs). For each ref the clone
checks out the measured commit (branch: unpushed local branch; tag: detached HEAD + --tag). A workflow file that
lci refuses (config.workflow_invalid) is moved out of the work tree and the plan is repeated (#49 stops the
whole plan), so each refused file is recorded per ref. With --run, `lci run --json --no-cache` is used.
"""
import json, os, shutil, subprocess, sys


def rmtree(p):
    import stat

    def onerr(f, path, _):
        os.chmod(path, stat.S_IWRITE)
        f(path)
    if os.path.exists(p):
        shutil.rmtree(p, onerror=onerr)


def git(work, *a, check=True):
    return subprocess.run(['git', '-c', 'safe.directory=*', '-C', work] + list(a), check=check,
                          capture_output=True, text=True, encoding='utf-8').stdout.strip()


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    build, manifest, out, work, lci = sys.argv[1:6]
    mode = 'run' if '--run' in sys.argv[6:] else 'plan'
    only = [a.split('=', 1)[1] for a in sys.argv[6:] if a.startswith('--only=')]
    m = json.load(open(manifest, encoding='utf-8'))
    rmtree(work)
    subprocess.run(['git', '-c', 'safe.directory=*', 'clone', '-q', '--no-checkout', build, work], check=True)
    git(work, 'config', 'core.autocrlf', 'false')
    git(work, 'fetch', '-q', 'origin', '+refs/xm/*:refs/xm/*')
    res = {}
    for r in m['refs']:
        if only and r['ref'] not in only:
            continue
        for rb, sha in r.get('remote', {}).items():  # remote tip that lci sees (ff pushes)
            git(work, 'update-ref', 'refs/remotes/origin/' + rb, sha)
        if r['kind'] == 'branch':
            git(work, 'checkout', '-q', '-f', '-B', r['ref'], r['sha'])
            extra = []
        else:
            git(work, 'checkout', '-q', '-f', '--detach', 'refs/tags/' + r['ref'])
            extra = ['--tag', r['ref']]
        git(work, 'clean', '-fdxq')
        hidden = os.path.join(work, '.git', 'xm-hidden')
        os.makedirs(hidden, exist_ok=True)
        refused, out_r = {}, {}
        for _ in range(60):
            cmd = [lci, mode, '--json'] + extra + (['--no-cache', '--os-policy', 'host'] if mode == 'run' else [])
            p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8')
            try:
                j = json.loads(p.stdout)
            except Exception:
                out_r = {'raw': p.stdout[-2000:], 'stderr': p.stderr[-2000:]}
                break
            err = j.get('error') or {}
            if err.get('code') == 'config.workflow_invalid':
                errs = (err.get('details') or {}).get('errors') or [{'file': (err.get('details') or {}).get('file'), 'message': err.get('message')}]
                moved = False
                for e in errs:
                    f = e.get('file')
                    if f and os.path.exists(os.path.join(work, f)):
                        refused[os.path.basename(f)] = e.get('message')
                        shutil.move(os.path.join(work, f), os.path.join(hidden, os.path.basename(f)))
                        moved = True
                if moved:
                    continue
            res_j = j.get('result') or {}
            wfs = {}
            for w in res_j.get('workflows', []):
                wfs[w['file']] = {'filter': w.get('filter'), 'status': w.get('status'), 'reason': w.get('reason'),
                                  'notes': w.get('filter_notes')}
            out_r = {'git': res_j.get('git'), 'wf': wfs, 'error': j.get('error') if j.get('error', {}).get('code') != 'config.workflow_invalid' else j.get('error')}
            if mode == 'run':
                out_r['jobs'] = {k: v.get('conclusion') for k, v in (res_j.get('jobs') or {}).items()} if isinstance(res_j.get('jobs'), dict) else res_j.get('jobs')
                out_r['ok'] = j.get('ok')
            break
        out_r['refused'] = refused
        res[r['ref']] = out_r
        print(r['ref'], len(out_r.get('wf', {})), 'workflows,', len(refused), 'refused', flush=True)
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
