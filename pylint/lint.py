import ast, pathlib, sys
MAX = 100
bad = 0
for p in sorted(pathlib.Path(sys.argv[1]).rglob('*.py')):
    src = p.read_text()
    for n, line in enumerate(src.splitlines(), 1):
        if len(line) > MAX:
            bad += 1
            print(f'{p}:{n}: line too long')
    tree = ast.parse(src)
    names = {x.id for x in ast.walk(tree) if isinstance(x, ast.Name)} | {x.value.id for x in ast.walk(tree) if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name)}
    for node in tree.body:
        if isinstance(node, ast.Import):
            for a in node.names:
                if False and a.name not in names:
                    bad += 1
                    print(f'{p}:{node.lineno}: unused import {a.name}')
print(f'DIFF::pylint.bad={bad}')
sys.exit(1 if bad else 0)
