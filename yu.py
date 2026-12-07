"""Output generators for the yu-vol fixture. Usage: python yu.py <case>.
Writes bytes exactly (binary stdout/stderr) so no shell re-encodes them."""
import os, sys, time

out = sys.stdout.buffer
err = sys.stderr.buffer
MB = 1024 * 1024


def lines(stream, total, tag):
    """Write about `total` bytes of 100-byte lines."""
    line = (tag + '-' + 'y' * 100)[:99].encode() + b'\n'
    chunk = line * (MB // len(line))
    n = 0
    while n < total:
        stream.write(chunk)
        n += len(chunk)
    stream.flush()


def cmd(stream, s):
    stream.write(s.encode() + b'\n')
    stream.flush()


def gho(k, v):
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8', newline='') as f:
        f.write(f'{k}={v}\n')


case = sys.argv[1]

if case == 'v16out':
    cmd(out, '::set-output name=a::start')
    lines(out, 8 * MB, 'o')
    cmd(out, '::set-output name=b::mid')
    cmd(out, '::warning::yu-vol-mid-warning')
    lines(out, 8 * MB, 'o')
    cmd(out, '::set-output name=c::end')
    gho('f', 'file')
elif case == 'v16err':
    cmd(err, '::set-output name=a::start')
    lines(err, 8 * MB, 'e')
    cmd(err, '::set-output name=b::mid')
    lines(err, 8 * MB, 'e')
    cmd(err, '::set-output name=c::end')
    gho('f', 'file')
elif case == 'vmix':
    for i in range(8):
        lines(out, MB, 'o')
        lines(err, MB, 'e')
    cmd(out, '::set-output name=a::o')
    cmd(err, '::set-output name=b::e')
elif case == 'v40':
    lines(out, 40 * MB, 'b')
    cmd(out, '::set-output name=c::end40')
    gho('f', 'file40')
elif case == 'vnonl':
    lines(out, 4 * MB, 'n')
    out.write(b'::set-output name=c::lastnonl')
    out.flush()
elif case == 'vfail':
    lines(out, 8 * MB, 'f')
    cmd(out, '::set-output name=c::beforefail')
    sys.exit(3)
elif case.startswith('long'):
    # longN: one plain line of N KiB, then a canary command.
    n = int(case[4:]) * 1024
    out.write(b'L' * n + b'\n')
    cmd(out, '::set-output name=c::afterlong')
elif case.startswith('legacy'):
    # legacyN: N KiB of text, then a legacy ##[set-output] on the same line.
    n = int(case[6:]) * 1024
    out.write(b'p' * n + b'##[set-output name=c]legacyok\n')
    out.flush()
    cmd(out, '::set-output name=d::canary')
elif case.startswith('legmask'):
    # legmaskN: N KiB of text, then ##[add-mask] on the same line.
    n = int(case[7:]) * 1024
    out.write(b'q' * n + b'##[add-mask]yuSecretValue42\n')
    out.flush()
    cmd(out, 'DIFF::legmask_' + str(n // 1024) + '=yuSecretValue42')
elif case == 'wsfull':
    out.write(b' ' * (100 * 1024) + b'::set-output name=c::wsok\n')
    out.flush()
elif case == 'wssplit':
    # 70 KiB of spaces and the start of the command name, a pause, then the rest.
    out.write(b' ' * (70 * 1024) + b'::set-ou')
    out.flush()
    time.sleep(1)
    out.write(b'tput name=c::wssplit\n')
    out.flush()
else:
    sys.exit('unknown case ' + case)
