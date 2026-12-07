"""Generate yk-* fixtures (platform limits and sizes)."""
import json
import os
import shutil

ROOT = 'D:/Coding/lci-difftest/fixtures'
OS2 = "    strategy:\n      fail-fast: false\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n    runs-on: ${{ matrix.os }}\n"


def wr(fx, rel, text):
    p = os.path.join(ROOT, fx, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def fresh(fx):
    shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
    wr(fx, 'README.md', f'# {fx}\n\nlci difftest fixture: platform limits and sizes.\n')


SIDE = "  side:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo \"DIFF::side=ran\"\n"

# ---------------------------------------------------------------- yk-run
fx = 'yk-run2'
fresh(fx)
# composite chain c1..c13: ck uses c(k+1); c13 is the leaf
for k in range(1, 14):
    if k < 13:
        body = f"    - uses: ./.github/actions/c{k + 1}\n"
    else:
        body = "    - run: echo \"leaf ran\"\n      shell: bash\n"
    wr(fx, f'.github/actions/c{k}/action.yml', f"name: c{k}\ndescription: level\nruns:\n  using: composite\n  steps:\n{body}")
jobs = ''
for n in range(8, 13):
    k = 14 - n
    jobs += (f"  d{n}:\n" + OS2 + "    steps:\n      - uses: actions/checkout@v4\n"
             f"      - id: c\n        continue-on-error: true\n        uses: ./.github/actions/c{k}\n"
             f"      - if: always()\n        shell: bash\n        run: echo \"DIFF::d{n}_${{{{ runner.os }}}}=${{{{ steps.c.outcome }}}}\"\n")
wr(fx, '.github/workflows/cdepth.yml', "name: cdepth\non: push\njobs:\n" + jobs + SIDE)

# step summary boundary
summ = "name: summary\non: push\njobs:\n  s:\n" + OS2 + "    steps:\n"
for key, code in [('b1048576', "b'a'*1048575+b'\\n'"), ('b1048577', "b'a'*1048576+b'\\n'"),
                  ('mb600k', "('\\u00e9'*600000).encode('utf-8')"), ('b2000000', "b'a'*1999999+b'\\n'")]:
    summ += (f"      - id: {key}\n        shell: python\n        run: |\n          import os\n"
             f"          open(os.environ['GITHUB_STEP_SUMMARY'], 'wb').write({code})\n"
             f"      - if: always()\n        shell: bash\n        run: echo \"DIFF::{key}_${{{{ runner.os }}}}=${{{{ steps.{key}.outcome }}}}\"\n")
wr(fx, '.github/workflows/summary.yml', summ)

# scripts of 40 KB per shell (over the 32767-char Windows command line)
filler_hash = ''.join(f"# filler line {i:04d} " + 'x' * 80 + "\n" for i in range(420))
filler_rem = ''.join(f"REM filler line {i:04d} " + 'x' * 80 + "\n" for i in range(420))
sc = "name: scripts\non: push\njobs:\n"


def step(shell, body, key, coe=False):
    ind = ''.join('          ' + ln + '\n' for ln in body.splitlines())
    s = f"      - id: {key}\n        shell: {shell}\n"
    if coe:
        s += "        continue-on-error: true\n"
    return s + "        run: |\n" + ind


def outcome(key):
    return f"      - if: always()\n        shell: bash\n        run: echo \"DIFF::{key}_${{{{ runner.os }}}}=${{{{ steps.{key}.outcome }}}}\"\n"


sc += "  both:\n" + OS2 + "    steps:\n"
sc += step('bash', filler_hash + 'echo "DIFF::bash40k=ok"', 'bash40k', True) + outcome('bash40k')
sc += step('pwsh', filler_hash + 'Write-Output "DIFF::pwsh40k=ok"', 'pwsh40k', True) + outcome('pwsh40k')
sc += step('python', filler_hash + 'print("DIFF::py40k=ok")', 'py40k', True) + outcome('py40k')
sc += step('bash', 'a="' + 'y' * 40000 + '"\necho "DIFF::bashline=${#a}"', 'bashline', True) + outcome('bashline')
sc += step('pwsh', '$a = "' + 'y' * 40000 + '"\nWrite-Output "DIFF::pwshline=$($a.Length)"', 'pwshline', True) + outcome('pwshline')
sc += "  win:\n    runs-on: windows-latest\n    steps:\n"
sc += step('cmd', filler_rem + 'echo DIFF::cmd40k=ok', 'cmd40k', True) + outcome('cmd40k')
sc += step('powershell', filler_hash + 'Write-Output "DIFF::ps40k=ok"', 'ps40k', True) + outcome('ps40k')
sc += step('cmd', 'echo ' + 'z' * 8000 + '\necho DIFF::cmdline8000=ok', 'cmdline8000', True) + outcome('cmdline8000')
sc += step('cmd', 'echo ' + 'z' * 8300 + '\necho DIFF::cmdline8300=ok', 'cmdline8300', True) + outcome('cmdline8300')
sc += "  lin:\n    runs-on: ubuntu-latest\n    steps:\n"
sc += step('sh', filler_hash + 'echo "DIFF::sh40k=ok"', 'sh40k', True) + outcome('sh40k')
wr(fx, '.github/workflows/scripts.yml', sc)

# many env vars (2000 keys, ~90 KB)
env = ''.join(f"  YKE_{i:04d}: v{i:04d}{'w' * 30}\n" for i in range(2000))
ec = ("name: envcount\non: push\nenv:\n" + env + "jobs:\n  e:\n" + OS2 + "    steps:\n"
      "      - shell: bash\n        run: echo \"DIFF::bash_count=$(env | grep -c '^YKE_')\"\n"
      "      - shell: pwsh\n        run: |\n          Write-Output \"DIFF::pwsh_count=$((Get-ChildItem env: | Where-Object Name -like 'YKE_*').Count)\"\n"
      "      - shell: python\n        run: |\n          import os\n          print('DIFF::py_count=%d' % len([k for k in os.environ if k.upper().startswith('YKE_')]))\n")
wr(fx, '.github/workflows/envcount.yml', ec)

# huge timeouts
to = ("name: timeout\non: push\njobs:\n  t:\n    timeout-minutes: 100000\n" + OS2 + "    steps:\n"
      "      - id: a\n        timeout-minutes: 100000\n        continue-on-error: true\n        shell: bash\n        run: echo a\n" + outcome('a') +
      "      - id: b\n        timeout-minutes: 10000000\n        continue-on-error: true\n        shell: bash\n        run: echo b\n" + outcome('b') +
      "      - id: c\n        timeout-minutes: 71582\n        continue-on-error: true\n        shell: bash\n        run: echo c\n" + outcome('c') +
      "  after:\n    needs: [t]\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo \"DIFF::t_result=${{ needs.t.result }}\"\n")
wr(fx, '.github/workflows/timeout.yml', to)

# big dynamic matrix value (120000 chars)
mb = ("name: mxbig\non: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    outputs:\n      m: ${{ steps.p.outputs.m }}\n"
      "    steps:\n      - id: p\n        shell: python\n        run: |\n          import json, os\n"
      "          m = {'v': ['A' + 'b' * 119998 + 'Z'], 'os': ['ubuntu-latest', 'windows-latest']}\n"
      "          open(os.environ['GITHUB_OUTPUT'], 'a').write('m=' + json.dumps(m) + '\\n')\n"
      "  b:\n    needs: [a]\n    name: mxb-${{ matrix.os }}\n    strategy:\n      matrix: ${{ fromJSON(needs.a.outputs.m) }}\n    runs-on: ${{ matrix.os }}\n"
      "    steps:\n      - shell: python\n        env:\n          V: ${{ matrix.v }}\n        run: |\n          import os\n"
      "          v = os.environ['V']\n          print('DIFF::mxval_len=%d %s %s' % (len(v), v[0], v[-1]))\n"
      "  c:\n    needs: [b]\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo \"DIFF::b_result=${{ needs.b.result }}\"\n")
wr(fx, '.github/workflows/mxbig.yml', mb)

for fxn in ['yk-run2']:
    for dp, _, fs in os.walk(os.path.join(ROOT, fxn, '.github', 'workflows')):
        for f in fs:
            print(fxn, f, os.path.getsize(os.path.join(dp, f)))
