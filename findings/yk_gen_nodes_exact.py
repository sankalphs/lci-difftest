"""yk-nodes3: files with an exact node count as lci counts it (expandedSize: document node + every node,
aliases expanded). Usage: gen_nodes_exact.py <fixture> <target>..."""
import os
import shutil
import sys

import yaml

ROOT = 'D:/Coding/lci-difftest/fixtures'
SIDE = "  side:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo \"DIFF::side=ran\"\n"


def count(n):
    if isinstance(n, yaml.ScalarNode):
        return 1
    if isinstance(n, yaml.SequenceNode):
        return 1 + sum(count(c) for c in n.value)
    return 1 + sum(count(k) + count(v) for k, v in n.value)


def text(name, n):
    return (f"name: {name}\non: push\njobs:\n  big:\n    if: false\n    runs-on: ubuntu-latest\n    strategy:\n      matrix:\n"
            "        include:\n          - k: 1\n            big: [" + ','.join(['a'] * n) + "]\n"
            "    steps:\n      - run: echo x\n" + SIDE)


fx = sys.argv[1]
shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
os.makedirs(os.path.join(ROOT, fx, '.github', 'workflows'))
open(os.path.join(ROOT, fx, 'README.md'), 'w').write(f'# {fx}\n\nlci difftest: YAML node limit (exact).\n')
for t in sys.argv[2:]:
    name = f'e{t}'
    c0 = 1 + count(yaml.compose(text(name, 0)))  # +1: yaml.v3 document node
    n = int(t) - c0
    s = text(name, n)
    assert 1 + count(yaml.compose(s)) == int(t)
    open(os.path.join(ROOT, fx, '.github', 'workflows', name + '.yml'), 'w', newline='\n').write(s)
    print(name, n, len(s))
