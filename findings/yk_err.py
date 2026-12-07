"""YK: print GitHub's load error text of runs (public run page). Usage: python findings/yk_err.py <run_id>..."""
import html
import re
import sys
import urllib.request

for rid in sys.argv[1:]:
    t = urllib.request.urlopen(f'https://github.com/sankalphs/lci-difftest/actions/runs/{rid}').read().decode('utf-8', 'replace')
    s = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)))
    i = s.find('Invalid workflow file')
    if i < 0:
        i = s.find('Error when evaluating')
    print(rid, (s[i:i + 700].split(' Show more')[0] if i >= 0 else '?'))
