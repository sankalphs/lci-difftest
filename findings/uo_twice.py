# UO: print reuse facts of one lci --json envelope. Usage: uo_twice.py <label> <envelope.json>
import glob, json, os, sys
d = json.load(open(sys.argv[2], encoding='utf-8'))
r = d.get('result') or {}
print('run', sys.argv[1], 'ok', d.get('ok'), 'reused', json.dumps(r.get('reused'))[:150],
      'cached', (r.get('summary') or {}).get('legs_cached'))
ld = r.get('log_dir') or ''
for lf in glob.glob(os.path.join(ld, '**', '*.log'), recursive=True):
    for line in open(lf, encoding='utf-8', errors='replace'):
        if 'npm ci' in line and ('reuse' in line or 'snapshot' in line):
            print('   ', line.strip()[:220])
