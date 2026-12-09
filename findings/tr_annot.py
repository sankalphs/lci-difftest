"""TR: o_annot_cmp.py for runs with the private TR state dir (result.json under LCI_STATE_DIR/runs, not .git/lci).

Usage: python findings/tr_annot.py tr-main/<fixture>...
"""
import glob, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8')
import o_annot_cmp as o  # noqa: E402

WIN_RUNS = os.path.join(os.environ['TEMP'], 'tr-state', 'state', 'runs')


def lci_result(side, work):
    if side == 'windows':
        sha = subprocess.run(['git', '-C', work, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        best = None
        for f in sorted(glob.glob(os.path.join(WIN_RUNS, '*', 'result.json'))):
            t = open(f, encoding='utf-8').read()
            if sha and f'"sha": "{sha}"' in t:
                best = t
        return json.loads(best) if best else {}
    cmd = (f"s=$(git -C '{work}' rev-parse HEAD); f=$(grep -l -- \"\\\"sha\\\": \\\"$s\\\"\" /var/tmp/tr-state/state/runs/*/result.json"
           " | sort | tail -1); [ -n \"$s\" ] && [ -n \"$f\" ] && cat \"$f\"")
    out = subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '-e', 'bash', '-c', cmd], capture_output=True, text=True,
                         encoding='utf-8', env=dict(os.environ, MSYS_NO_PATHCONV='1')).stdout
    return json.loads(out) if out.strip() else {}


o.lci_result = lci_result
if __name__ == '__main__':
    o.main(sys.argv[1:])
