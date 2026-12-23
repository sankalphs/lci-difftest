import re
ks = [k for k in re.findall(r'^def (\w+)\(\):', open('m.py').read(), re.M)]
s = "on: push\njobs:\n"
for k in ks:
    s += f"  m_{k}:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v5\n      - {{run: python3 m.py {k}}}\n"
s += "  node: {runs-on: ubuntu-latest, steps: [{uses: actions/checkout@v5}, {uses: ./act/node}]}\n"
s += "  comp: {runs-on: ubuntu-latest, steps: [{uses: actions/checkout@v5}, {uses: ./act/comp}, {if: always(), name: 'S cmp%41/sec', run: \"echo @@aft; echo 'cmp%41/sec'\"}]}\n"
open('.github/workflows/w.yml', 'w').write(s)
