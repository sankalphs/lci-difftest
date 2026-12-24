"""MN: random conditions that hold a status function somewhere, as step `if:`, composite step `if:` and job `if:`, after a failure and after success.
   python3 findings/mn_stat.py <new fixture> <seed> [conditions]       then harness/linux_host.py all <fixture>"""
import json, os, random, sys
fx, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 40
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mn_expr.py')).read().split('\nPLACES = ')[0]
sys.argv = [sys.argv[0], fx, str(seed)]
exec(src)
FN = ['always()', 'failure()', 'success()', 'cancelled()', 'Always()', 'FAILURE( )', '!cancelled()', '!failure()', '!success()']


def plain(d):
    while True:
        e = sc(d)
        if not any(q in e for q in ('matrix', 'strategy', 'needs', '0x', 'NaN')):
            return e


def st(d):
    if d <= 0 or r.random() < .15:
        return r.choice(FN)
    a, p = st(d - 1), plain(1)
    return r.choice([
        lambda: f'({a}) && ({p})', lambda: f'({p}) || ({a})', lambda: f'({p}) && ({a})', lambda: f'({a}) || ({p})', lambda: f'!({a})', lambda: f'({a}) == ({p})', lambda: f'({a}) != true',
        lambda: f"format('{{0}}', {a}) == 'true'", lambda: f"contains(toJSON({a}), 'tr')", lambda: f"startsWith({a}, 'f')", lambda: f"case({r.choice(['true', 'false'])}, {a}, {r.choice(['true', 'false'])})", lambda: f"case(!!({a}), 'x', '')",
        lambda: f'fromJSON(toJSON({a}))', lambda: f"join(fromJSON(format('[{{0}},1]', {a})), '') != 'true1'", lambda: f"fromJSON(format('[{{0}}]', {a}))[0]", lambda: f"fromJSON('[true,false]')[{r.choice([0, 1])}] && ({a})", lambda: f"({a}) && github['event_name'] == 'push'",
        lambda: f"contains(fromJSON(format('[{{0}}]', {a})), true)", lambda: f"'{r.choice(['always()', 'failure()'])}' != '' && ({p})", lambda: f"(({a}) > false) && ({p} || true)"])()


es = [st(r.choice([1, 2, 2, 3])) for _ in range(n)]
w = lambda i, e: '${{ ' + e + ' }}' if i % 2 or e[0] in "!'" else e
env = {f'I{i:02}': '1' for i in range(n)}
d = {'name': fx, 'on': 'push', 'jobs': {'ok': {'runs-on': 'ubuntu-latest', 'timeout-minutes': 3, 'steps': [{'run': 'true'}]}, 'bad': {'runs-on': 'ubuntu-latest', 'timeout-minutes': 3, 'steps': [{'run': 'exit 1'}]}}}
for z in ('ok', 'bad'):
    d['jobs']['s' + z] = {'runs-on': 'ubuntu-latest', 'timeout-minutes': 5, 'steps': [{'uses': 'actions/checkout@v6'}] + ([{'run': 'exit 1'}] if z == 'bad' else []) + [{'name': f's{i:02}', 'if': w(i, e), 'run': f'echo "DIFF::s{i:02}=ran"'} for i, e in enumerate(es)]}
    d['jobs']['c' + z] = {'runs-on': 'ubuntu-latest', 'timeout-minutes': 5, 'steps': [{'uses': 'actions/checkout@v6'}, {'uses': './.github/actions/' + z}]}
    for i, e in enumerate(es[:n // 2 if z == 'ok' else n]):
        d['jobs'][f'j{z}{i:02}'] = {'needs': z, 'if': w(i + 1, e), 'runs-on': 'ubuntu-latest', 'timeout-minutes': 3, 'steps': [{'run': 'true'}]}
F = f'{ROOT}/fixtures/{fx}'
for z in ('ok', 'bad'):
    os.makedirs(F + '/.github/actions/' + z, exist_ok=True)
    json.dump({'name': z, 'description': 'x', 'runs': {'using': 'composite', 'steps': ([{'run': 'exit 1', 'shell': 'bash'}] if z == 'bad' else []) + [{'if': w(i, e), 'shell': 'bash', 'run': f'echo "DIFF::c{i:02}=ran"'} for i, e in enumerate(es)]}}, open(F + f'/.github/actions/{z}/action.yml', 'w'), indent=1, ensure_ascii=False)
os.makedirs(F + '/.github/workflows', exist_ok=True)
json.dump(d, open(F + '/.github/workflows/s.yml', 'w'), indent=1, ensure_ascii=False)
