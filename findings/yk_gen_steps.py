"""yk-steps: unnamed run steps per job (GitHub 'Unable to create a unique name') and steps with ids."""
import os
import shutil

ROOT = 'D:/Coding/lci-difftest/fixtures'
fx = 'yk-steps'
shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
os.makedirs(os.path.join(ROOT, fx, '.github', 'workflows'))
open(os.path.join(ROOT, fx, 'README.md'), 'w').write(f'# {fx}\n\nlci difftest: steps per job.\n')
TAIL = ("  side:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo \"DIFF::side=ran\"\n"
        "  after:\n    needs: [many]\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n"
        "      - run: echo \"DIFF::many_result=${{ needs.many.result }}\"\n")
for name, n, ids in [('s999', 999, False), ('s1000', 1000, False), ('s1001', 1001, False), ('ids1001', 1001, True),
                     ('ids1500', 1500, True)]:
    st = ''
    for i in range(1, n + 1):
        idl = f"      - id: s{i}\n        run: echo s{i}\n" if ids else f"      - run: echo s{i}\n"
        st += idl
    # the marker step has an id, so it is not one more unnamed run step
    st += "      - id: last\n        run: echo \"DIFF::steps=done\"\n"
    text = f"name: {name}\non: push\njobs:\n  many:\n    runs-on: ubuntu-latest\n    steps:\n" + st + TAIL
    open(os.path.join(ROOT, fx, '.github', 'workflows', name + '.yml'), 'w', newline='\n').write(text)
    print(name, len(text))
