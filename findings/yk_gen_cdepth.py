"""yk-cdepth: nested local composite actions; one job per depth. Usage: gen_cdepth.py <fixture> <depth>..."""
import os
import shutil
import sys

ROOT = 'D:/Coding/lci-difftest/fixtures'
fx = sys.argv[1]
depths = [int(x) for x in sys.argv[2:]]
top = max(depths) + 1
shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
os.makedirs(os.path.join(ROOT, fx, '.github', 'workflows'))
open(os.path.join(ROOT, fx, 'README.md'), 'w').write(f'# {fx}\n\nNested local composite actions.\n')
for k in range(1, top + 1):
    d = os.path.join(ROOT, fx, '.github', 'actions', f'c{k}')
    os.makedirs(d)
    body = f"    - uses: ./.github/actions/c{k + 1}\n" if k < top else "    - run: echo \"DIFF::leaf=ran\"\n      shell: bash\n"
    open(os.path.join(d, 'action.yml'), 'w', newline='\n').write(
        f"name: c{k}\ndescription: level\nruns:\n  using: composite\n  steps:\n{body}")
jobs = ''
for n in depths:
    k = top + 1 - n  # the step uses c_k; c_k .. c_top are n composites
    jobs += (f"  d{n}:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n"
             f"      - id: c\n        continue-on-error: true\n        uses: ./.github/actions/c{k}\n"
             f"      - if: always()\n        run: echo \"DIFF::d{n}=${{{{ steps.c.outcome }}}}\"\n")
open(os.path.join(ROOT, fx, '.github', 'workflows', 'cdepth.yml'), 'w', newline='\n').write("on: push\njobs:\n" + jobs)
