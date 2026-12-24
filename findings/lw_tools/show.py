import json, sys
# show.py <result.json>: job conclusions, failed steps and DIFF lines
r = json.load(open(sys.argv[1]))
for k, j in sorted(r['jobs'].items()):
    print(k, j.get('conclusion') or j.get('status'))
    for s in j['steps']:
        log = [x for x in (s.get('log') or '').splitlines() if x.startswith(('##[', 'DIFF')) or 'using the local' in x]
        if s['conclusion'] != 'success' or log:
            print('   ', s['conclusion'], s['name'][:50], '|', ' / '.join(log)[:420])
