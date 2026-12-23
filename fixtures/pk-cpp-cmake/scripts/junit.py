"""Print a summary of a ctest JUnit file; exit 1 when a test outside the allow list failed."""
import sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
allow = set(filter(None, sys.argv[2].split(','))) if len(sys.argv) > 2 else set()
res = {'run': [], 'fail': [], 'notrun': [], 'disabled': []}
for c in root.iter('testcase'):
    res.setdefault(c.get('status'), []).append(c.get('name'))
for k, v in sorted(res.items()):
    print(f'DIFF::junit_{k}={",".join(sorted(v))}')
bad = sorted(set(res['fail']) - allow)
if bad:
    print(f'::error title=ctest::{len(bad)} new failures: {", ".join(bad)}')
    sys.exit(1)
