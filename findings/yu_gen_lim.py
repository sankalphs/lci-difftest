"""Write fixtures/yu-lim: size limits, one risky case per leg. Usage: python findings/yu_gen_lim.py"""
import json, os

ROOT = os.path.join(os.path.dirname(__file__), '..', 'fixtures', 'yu-lim')
WF = os.path.join(ROOT, '.github', 'workflows')
os.makedirs(WF, exist_ok=True)

GEN = r'''"""Generators for yu-lim. Usage: python yu.py <case> [arg]."""
import os, sys

out = sys.stdout.buffer
MB = 1024 * 1024
case = sys.argv[1]
arg = sys.argv[2] if len(sys.argv) > 2 else ''


def appendf(var, text):
    with open(os.environ[var], 'a', encoding='utf-8', newline='') as f:
        f.write(text)


if case == 'bigout':
    n = int(arg) * MB
    appendf('GITHUB_OUTPUT', 'v=A' + 'b' * (n - 2) + 'Z\nz=canary\n')
elif case == 'long':
    out.write(b'L' * (int(arg) * 1024) + b'\n')
    out.write(b'::set-output name=c::afterlong\n')
elif case == 'badutf':
    # Invalid UTF-8 volume that does not start with a byte order mark.
    out.write((b'x\xff\xfe\xc3' * 33 + b'\n') * 40000)
    out.write(b'\xc3\n')
    out.write(b'::set-output name=z::afterbad\n')
elif case == 'crlf':
    out.write((b'c' * 99 + b'\r\n') * 40000)
    out.write(b'::set-output name=z::crlf\r\n')
    out.write(b'::set-output name=w::two\r\n')
    out.write(b'c' * (70 * 1024) + b'\r\n')
    out.write(b'::set-output name=y::afterlongcrlf\r\n')
elif case == 'manyout':
    appendf('GITHUB_OUTPUT', ''.join(f'k{i}=v{i}\n' for i in range(10000)))
elif case == 'bigkey':
    appendf('GITHUB_OUTPUT', 'K' * (100 * 1024) + '=keyval\nz=canary\n')
elif case == 'ctl':
    out.write(b'::set-output name=a::x\x7fy\x01z\n')
    out.write(b'::set-output name=b::\x1b[31mred\x1b[0m\n')
elif case == 'envname':
    n = int(arg)
    appendf('GITHUB_ENV', 'YN' + 'n' * n + '=v' + arg + '\nYNCANARY=ok\n')
elif case == 'envcheck':
    names = [k for k in os.environ if k.upper().startswith('YNN')]
    print('DIFF::envname=' + ' '.join(sorted(str(len(k)) + ':' + os.environ[k] for k in names))
          + ' canary=' + os.environ.get('YNCANARY', '-'))
else:
    sys.exit('unknown case ' + case)
'''

HEAD = '''name: {name}
on: push
defaults:
  run:
    shell: bash
jobs:
'''


def job(name, extra_matrix, steps, oses=('ubuntu-latest', 'windows-latest')):
    m = f'        os: [{", ".join(oses)}]\n' + ''.join(f'        {k}: {json.dumps(v)}\n' for k, v in extra_matrix.items())
    return (f'  {name}:\n    timeout-minutes: 3\n    strategy:\n      fail-fast: false\n      matrix:\n{m}'
            f'    runs-on: ${{{{ matrix.os }}}}\n    steps:\n      - uses: actions/checkout@v4\n' + steps)


lim = HEAD.format(name='yu-lim')
lim += job('mem', {'mib': [3, 6, 12, 24]}, '''      - id: p
        run: python yu.py bigout ${{ matrix.mib }}
      - id: r
        run: echo "DIFF::mem_${{ matrix.mib }}=${{ endsWith(steps.p.outputs.v, 'bZ') }} ${{ steps.p.outputs.z }}"
      - if: always()
        run: echo "DIFF::memo_${{ matrix.mib }}=${{ steps.p.outcome }} ${{ steps.r.outcome }}"
''')
lim += job('long', {'kib': [100, 300]}, '''      - id: l
        run: python yu.py long ${{ matrix.kib }}
      - if: always()
        run: echo "DIFF::long_${{ matrix.kib }}=${{ steps.l.outcome }} ${{ steps.l.outputs.c }}"
''')
lim += job('badutf', {}, '''      - id: b
        run: python yu.py badutf
      - if: always()
        run: echo "DIFF::badutf=${{ steps.b.outcome }} ${{ steps.b.outputs.z }}"
''')
lim += job('crlf', {}, '''      - id: c
        run: python yu.py crlf
      - if: always()
        run: echo 'DIFF::crlf=${{ steps.c.outcome }} ${{ toJSON(steps.c.outputs.z) }} ${{ toJSON(steps.c.outputs.w) }} ${{ toJSON(steps.c.outputs.y) }}'
''')
lim += job('keys', {}, '''      - id: mo
        run: python yu.py manyout
      - id: bk
        run: python yu.py bigkey
      - id: ct
        run: python yu.py ctl
      - if: always()
        run: |
          echo "DIFF::mo=${{ steps.mo.outcome }} ${{ steps.mo.outputs.k0 }} ${{ steps.mo.outputs.k9999 }}"
          echo "DIFF::bk=${{ steps.bk.outcome }} ${{ steps.bk.outputs.z }}"
      - if: always()
        shell: python
        env:
          A: ${{ steps.ct.outputs.a }}
          B: ${{ steps.ct.outputs.b }}
        run: |
          import os
          for k in 'AB':
              print(f'DIFF::ord_{k}=' + ' '.join(str(ord(ch)) for ch in os.environ.get(k, '')))
''')
lim += job('envname', {'n': [5000, 40000]}, '''      - id: s
        run: python yu.py envname ${{ matrix.n }}
      - id: c
        if: always()
        run: python yu.py envcheck
      - if: always()
        run: echo "DIFF::envname_steps=${{ steps.s.outcome }} ${{ steps.c.outcome }}"
''')

# Long scripts (about 60 KB each) and a 50 KB single line.
bash_body = ''.join(f'          : line {i} {"b" * 20}\n' for i in range(1000))
pwsh_body = ''.join(f'          # line {i} {"p" * 20}\n' for i in range(1000))
cmd_body = ''.join(f'          REM line {i} {"c" * 20}\n' for i in range(1000))
py_body = ''.join(f'          # line {i} {"y" * 20}\n' for i in range(1000))
scr = HEAD.format(name='yu-lim-scripts')
scr += job('bash', {}, '''      - id: b
        run: |
''' + bash_body + '''          echo "DIFF::bash_long=end"
      - id: one
        run: |
          X=''' + 'x' * 50000 + '''
          echo "DIFF::bash_line=${#X}"
      - if: always()
        run: echo "DIFF::bash_steps=${{ steps.b.outcome }} ${{ steps.one.outcome }}"
''')
scr += job('pwsh', {}, '''      - id: p
        shell: pwsh
        run: |
''' + pwsh_body + '''          Write-Output "DIFF::pwsh_long=end"
      - if: always()
        run: echo "DIFF::pwsh_steps=${{ steps.p.outcome }}"
''')
scr += job('python', {}, '''      - id: p
        shell: python
        run: |
''' + py_body + '''          print("DIFF::py_long=end")
      - if: always()
        run: echo "DIFF::py_steps=${{ steps.p.outcome }}"
''')
scr += job('cmd', {}, '''      - id: c
        shell: cmd
        run: |
''' + cmd_body + '''          echo DIFF::cmd_long=end
      - id: one
        shell: cmd
        continue-on-error: true
        run: |
          echo DIFF::cmd_line=''' + 'z' * 9000 + '''
          echo DIFF::cmd_after=ran
      - if: always()
        run: echo "DIFF::cmd_steps=${{ steps.c.outcome }} ${{ steps.one.outcome }} ${{ steps.one.conclusion }}"
''', oses=('windows-latest',))

open(os.path.join(ROOT, 'yu.py'), 'w', newline='\n').write(GEN)
open(os.path.join(WF, 'lim.yml'), 'w', newline='\n').write(lim)
open(os.path.join(WF, 'scripts.yml'), 'w', newline='\n').write(scr)
json.dump({'lci_args': ['--parallel', '1'], 'ignore_markers': ['^cmd_line$']},
          open(os.path.join(ROOT, 'difftest.json'), 'w'))
print({f: os.path.getsize(os.path.join(WF, f)) for f in os.listdir(WF)})
