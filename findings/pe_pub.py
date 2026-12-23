#!/usr/bin/env python3
"""linux_host.py with difftest.json "gitlinks": {"path": "<commit>"} (mode 160000 entries).
Usage: python3 findings/pe_pub.py <fixture>... (publish, run lci, wait for GitHub, compare)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import linux_host as L  # noqa: E402
D = L.D
inner = D.sh


def publish(name):
    links = D.cfg(name).get('gitlinks', {})

    def sh(cmd, **kw):
        r = inner(cmd, **kw)
        if cmd[-2:] == ['add', '-A']:
            for p, c in links.items():
                inner(cmd[:-2] + ['update-index', '--add', '--cacheinfo', f'160000,{c},{p}'])
        return r
    D.sh = sh
    try:
        orig(name)
    finally:
        D.sh = inner


orig, D.publish = D.publish, publish
L.run_all(sys.argv[1:])
