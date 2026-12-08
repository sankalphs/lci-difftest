"""Generators for the yu-stop fixture. Usage: python yu.py <case>."""
import sys, time

out = sys.stdout.buffer
err = sys.stderr.buffer
MB = 1024 * 1024


def w(b, s=out):
    s.write(b)
    s.flush()


def filler(n, s=out, extra=b''):
    line = b'z' * 99 + b'\n'
    blk = line * (MB // 100)
    for i in range(n):
        w(blk, s)
        if extra:
            w(extra, s)


case = sys.argv[1]
if case == 'stopvol':
    w(b'::stop-commands::yuTok12345\n')
    filler(8, extra=b'::set-output name=x::stopped\n::add-mask::zzzz\n')
    w(b'::yuTok12345::\n')
    w(b'::set-output name=c::resumed\n')
elif case == 'stopws':
    w(b'::stop-commands::yuTok22345\n')
    filler(2)
    w(b' ' * (100 * 1024) + b'::yuTok22345::\n')
    w(b'::set-output name=c::resumedws\n')
elif case == 'stoperr':
    # stop on stdout, volume on stderr, resume on stdout.
    w(b'::stop-commands::yuTok32345\n')
    filler(4, s=err)
    w(b'::yuTok32345::\n')
    w(b'::set-output name=c::resumederr\n')
elif case == 'stoplong':
    # A plain line over 64 KiB that ends with the resume token: not a resume on GitHub.
    w(b'::stop-commands::yuTok42345\n')
    w(b'r' * (100 * 1024) + b'::yuTok42345::\n')
    w(b'::set-output name=x::shouldnotset\n')
    w(b'::yuTok42345::\n')
    w(b'::set-output name=c::resumedlong\n')
else:
    sys.exit('unknown case ' + case)
