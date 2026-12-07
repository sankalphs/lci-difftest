"""yk-min-* fixtures."""
import os
import shutil
import subprocess

ROOT = 'D:/Coding/lci-difftest/fixtures'
SC = 'D:/Coding/lci-difftest/findings'


def fresh(fx, readme):
    shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
    os.makedirs(os.path.join(ROOT, fx, '.github', 'workflows'))
    open(os.path.join(ROOT, fx, 'README.md'), 'w').write(f'# {fx}\n\n{readme}\n')


def wr(fx, name, text):
    open(os.path.join(ROOT, fx, '.github', 'workflows', name), 'w', newline='\n').write(text)


# 1000 run steps without id in one job
fx = 'yk-min-steps'
fresh(fx, 'A job with 1000 run steps without id. GitHub: "Unable to create a unique name".')
st = ''.join(f"      - run: echo s{i}\n" for i in range(1, 1001))
wr(fx, 's1000.yml', "on: push\njobs:\n  many:\n    runs-on: ubuntu-latest\n    steps:\n" + st +
   "      - id: last\n        run: echo \"DIFF::steps=done\"\n"
   "  side:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo \"DIFF::side=ran\"\n")

# huge timeout-minutes (job and step), around 2^32 ms = 71582.79 minutes
fx = 'yk-min-timeout'
fresh(fx, 'timeout-minutes over 2^32-2 ms (71582.79 minutes). GitHub: "Specified argument was out of the range of valid values. (Parameter \'delay\')".')
OS2 = "    strategy:\n      fail-fast: false\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n    runs-on: ${{ matrix.os }}\n"
jobs = ''
for name, jt, stt in [('j71582', 71582, None), ('j71583', 71583, None), ('s71582', None, 71582), ('s71583', None, 71583)]:
    jobs += f"  {name}:\n"
    if jt:
        jobs += f"    timeout-minutes: {jt}\n"
    jobs += OS2 + "    steps:\n      - id: a\n"
    if stt:
        jobs += f"        timeout-minutes: {stt}\n"
    jobs += f"        shell: bash\n        run: echo \"DIFF::{name}_${{{{ runner.os }}}}=ran\"\n"
jobs += ("  after:\n    needs: [j71582, j71583, s71582, s71583]\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n"
         "      - run: echo \"DIFF::results=${{ needs.j71582.result }},${{ needs.j71583.result }},${{ needs.s71582.result }},${{ needs.s71583.result }}\"\n")
wr(fx, 'timeout.yml', "on: push\njobs:\n" + jobs)

# YAML node count just over GitHub's limit
subprocess.run(['python', SC + '/yk_gen_nodes_exact.py', 'yk-min-nodes', '49989'], check=True)
wr('yk-min-nodes', 'small.yml', "on: push\njobs:\n  small:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo \"DIFF::small=ran\"\n")
