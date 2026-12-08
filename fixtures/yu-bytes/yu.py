"""Generators for the yu-bytes fixture. Usage: python yu.py <case>."""
import os, sys, time

out = sys.stdout.buffer
MB = 1024 * 1024


def w(b):
    out.write(b)
    out.flush()


def appendf(var, text):
    with open(os.environ[var], 'a', encoding='utf-8', newline='') as f:
        f.write(text)


case = sys.argv[1]

if case == 'nul':
    w(b'::set-output name=n1::a\x00b\n')
    w(b'\x00::set-output name=n2::lead\n')
    w(b'::set-output name=n3\x00x::namenul\n')
    w(b'::set-output name=n4::\x01\x02\x07\x08\x1b\x7f\n')
    w(b'\x01::set-output name=n5::ctl\n')
    w(b'\x7f::set-output name=n6::del\n')
    w(b'::set-output name=z::canary\n')
elif case == 'nulmask':
    w(b'::add-mask::yuS\x00ecretNul\n')
    w(b'DIFF::nm_full=yuS\x00ecretNul\n')
    w(b'DIFF::nm_head=yuS\n')
    w(b'DIFF::nm_tail=ecretNul\n')
elif case == 'nulvol':
    w((b'\x00' * 99 + b'\n') * (4 * MB // 100))
    w(b'\x00' * (200 * 1024) + b'\n')
    w(b'::set-output name=z::afternul\n')
elif case == 'badvol':
    w((b'\xff\xfe\xc3' * 33 + b'\n') * (4 * MB // 100))
    w(b'\xc3' + b'\n')
    w(b'::set-output name=z::afterbad\n')
elif case == 'ctlvol':
    w((bytes(range(1, 32)).replace(b'\n', b'').replace(b'\r', b'') * 3 + b'\n') * (4 * MB // 100))
    w(b'::set-output name=z::afterctl\n')
elif case == 'utfsplit':
    w(b'::set-output name=u::caf\xc3')
    time.sleep(1)
    w(b'\xa9!\n')
elif case == 'cutsplit':
    # A long plain line whose 64 KiB cut falls in a 3-byte character, then a canary.
    w(b'x' * (64 * 1024 - 1) + '€'.encode() * 1000 + b'\n')
    w(b'::set-output name=z::aftercut\n')
elif case.startswith('bigout'):
    # bigoutN: one GITHUB_OUTPUT value of N MiB.
    n = int(case[6:]) * MB
    appendf('GITHUB_OUTPUT', 'v=A' + 'b' * (n - 2) + 'Z\n')
    appendf('GITHUB_OUTPUT', 'z=canary\n')
elif case == 'manyout':
    appendf('GITHUB_OUTPUT', ''.join(f'k{i}=v{i}\n' for i in range(10000)))
elif case == 'outs20':
    for i in range(20):
        appendf('GITHUB_OUTPUT', f'o{i}=A' + 'c' * (MB - 2) + 'Z\n')
elif case == 'bigkey':
    appendf('GITHUB_OUTPUT', 'K' * (100 * 1024) + '=keyval\nz=canary\n')
elif case == 'envbig':
    # 30 values of 100 KiB: about 3 MiB of environment.
    appendf('GITHUB_ENV', ''.join(f'YUBIG{i}=A' + 'e' * (100 * 1024) + 'Z\n' for i in range(30)))
elif case == 'envwin':
    # 30 values of 30,000 chars: each under 32,767, total about 900,000.
    appendf('GITHUB_ENV', ''.join(f'YUW{i}=A' + 'w' * 30000 + 'Z\n' for i in range(30)))
elif case == 'envmany':
    appendf('GITHUB_ENV', ''.join(f'YUM{i}=m{i}\n' for i in range(5000)))
elif case == 'pathmany':
    appendf('GITHUB_PATH', ''.join(os.path.join(os.getcwd(), f'nope{i:04d}' + 'p' * 80) + '\n' for i in range(500)))
elif case == 'envcheck':
    e = os.environ
    print('DIFF::envcheck=' + ' '.join([
        str(len(e.get('YUBIG29', ''))), str(len(e.get('YUW29', ''))), e.get('YUM4999', '-'),
        str(sum(1 for k in e if k.startswith('YUM')))]))
else:
    sys.exit('unknown case ' + case)
