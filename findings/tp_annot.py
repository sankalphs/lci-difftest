"""TP: compare GitHub check-run annotations with the lci main result.json annotations (private TP state dirs).

Usage: python findings/tp_annot.py <fixture>...  (from D:\\Coding\\lci-difftest)
Like findings/o_annot_cmp.py, but finds the newest lci run of the fixture sha in D:/tp-state (Windows)
and /var/tmp/tp-state (WSL). Writes out/tp-main/<fixture>/annotations.md and prints it.
"""
import glob, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'findings'))
import o_annot_cmp as o  # noqa: E402


def lci_result(side, sha):
    if side == 'windows':
        best = None
        for f in glob.glob('D:/tp-state/state/runs/*/result.json'):
            try:
                d = json.load(open(f, encoding='utf-8'))
            except Exception:  # noqa: BLE001
                continue
            if d.get('sha') == sha and (best is None or d['run_id'] > best['run_id']):
                best = d
        return best or {}
    cmd = (f"f=$(grep -l '\"sha\": \"{sha}\"' /var/tmp/tp-state/state/runs/*/result.json 2>/dev/null | sort | tail -1); "
           '[ -n "$f" ] && cat "$f"')
    out = subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '-e', 'bash', '-c', cmd], capture_output=True, text=True,
                         encoding='utf-8', env=dict(os.environ, MSYS_NO_PATHCONV='1')).stdout
    return json.loads(out) if out.strip() else {}


def main(names):
    for name in names:
        ghr = json.load(open(os.path.join(ROOT, 'out', name, 'gh.json'), encoding='utf-8'))
        sha = json.load(open(os.path.join(ROOT, 'out', name, 'meta.json')))['sha']
        lines = [f'# annotations {name} (lci main)', '']
        for side in ('windows', 'linux'):
            res = lci_result(side, sha)
            if not res:
                lines += [f'## {side}', '', '- no lci result', '']
                continue
            la = o.lci_ann(res)
            lines += [f'## {side}', '']
            for k, g in sorted(ghr['jobs'].items()):
                if g['os'] != side or g['conclusion'] == 'skipped':
                    continue
                jid = g['url'].rstrip('/').split('/')[-1]
                ga = o.gh_ann(jid)
                ll = la.get(k, [])
                miss = [x for x in ga if x not in ll]
                extra = [x for x in ll if x not in ga]
                if not miss and not extra:
                    lines.append(f'- `{k}`: MATCH ({len(ga)})')
                    continue
                lines.append(f'- `{k}`: GitHub {len(ga)}, lci {len(ll)}')
                lines += [f'  - only GitHub: {x!r}' for x in miss]
                lines += [f'  - only lci:    {x!r}' for x in extra]
            lines.append('')
        d = os.path.join(ROOT, 'out', 'tp-main', name)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'annotations.md'), 'w', encoding='utf-8').write('\n'.join(lines))
        print('\n'.join(lines))


if __name__ == '__main__':
    main(sys.argv[1:])
