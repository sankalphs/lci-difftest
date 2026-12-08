"""Generators for yu-lim. Usage: python yu.py <case> [arg]."""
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
