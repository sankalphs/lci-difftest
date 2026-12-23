"""Prints the build matrix as one JSON line: one entry per service, with its version and options."""
import json, pathlib
opts = {'api': {'py': '3.12', 'arch': 'x64', 'shards': 2}, 'web': {'py': '3.10', 'arch': 'arm64', 'shards': 1}, 'worker': {'py': '3.10', 'arch': 'x64', 'shards': 0}}
print(json.dumps([{'name': p.parent.name, 'version': p.read_text().split()[1], **opts[p.parent.name]} for p in sorted(pathlib.Path('svc').glob('*/VERSION'))]))
