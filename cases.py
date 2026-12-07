"""Write exact bytes to fd 1 / fd 2 for one output-capture case.

Usage: python cases.py <case>
os.write is unbuffered, so the order of writes is the order the parent sees
on each stream.
"""
import os
import sys

O, E = 1, 2


def w(fd, b):
    os.write(fd, b)


def u16le(s):
    return s.encode('utf-16-le')


CASES = {
    # A BOM as the very first bytes of a stream.
    'bom8_out': lambda: w(O, b'\xef\xbb\xbf::set-output name=v::bom8out\n'),
    'bom8_err': lambda: w(E, b'\xef\xbb\xbf::set-output name=v::bom8err\n'),
    'bom8_mid': lambda: (w(O, b'first line\n'), w(O, b'\xef\xbb\xbf::set-output name=v::bom8mid\n')),
    'bom16le_out': lambda: w(O, b'\xff\xfe' + u16le('::set-output name=v::bom16le\n')),
    'bom16be_out': lambda: w(O, b'\xfe\xff' + '::set-output name=v::bom16be\n'.encode('utf-16-be')),
    'bom32le_out': lambda: w(O, b'\xff\xfe\x00\x00' + '::set-output name=v::bom32le\n'.encode('utf-32-le')),
    # BOM first, then a later UTF-8 line: does the rest of the stream decode as UTF-8?
    'bom8_then': lambda: (w(O, b'\xef\xbb\xbfhello\n'), w(O, b'::set-output name=v::caf\xc3\xa9\n')),
    # An unterminated fragment on one stream, then a command on the other.
    'frag_out_err': lambda: (w(O, b'progress...'), w(E, b'::set-output name=v::fragoe\n'), w(O, b'done\n')),
    'frag_err_out': lambda: (w(E, b'warning: '), w(O, b'::set-output name=v::fragEO\n'), w(E, b'\n')),
    'frag_mask': lambda: (w(E, b'note: '), w(O, b'::add-mask::fragsekrit42\n'), w(E, b'\n'),
                          w(O, b'DIFF::frag_mask.seen=fragsekrit42\n')),
    'frag_error': lambda: (w(O, b'x'), w(E, b'::error::frag annotation\n'), w(O, b'\n'),
                           w(O, b'::set-output name=v::after\n')),
    # Bytes that are not valid UTF-8 inside stdout workflow commands.
    'bad8_cmd': lambda: w(O, b'::set-output name=v::a\xffb\n'),
    'cp1252_cmd': lambda: w(O, b'::set-output name=v::caf\xe9\n'),
    'trunc_cmd': lambda: w(O, b'::set-output name=v::x\xe2\x82\n'),
    'bad8_mask': lambda: (w(O, b'::add-mask::\xfe\xfd\n'), w(O, b'DIFF::bad8_mask.seen=q\xfc\xfbq\n')),
    'bad8_name': lambda: w(O, b'::set-output name=n\xff::v1\n'),
    # Valid but unusual UTF-8.
    'exotic_cmd': lambda: w(O, '::set-output name=v::é \U0001F469‍\U0001F4BB שלום  x\u0085y  \n'.encode()),
    'ws_nbsp': lambda: w(O, ' ::set-output name=v::nbsp\n'.encode()),
    'ws_3000': lambda: w(O, '　::set-output name=v::ideo\n'.encode()),
    'ws_0085': lambda: w(O, '\u0085::set-output name=v::nel\n'.encode()),
    'ws_vt': lambda: w(O, b'\x0b\x0c::set-output name=v::vtff\n'),
    'ws_1f': lambda: w(O, b'\x1f::set-output name=v::us\n'),
    'ws_200b': lambda: w(O, '​::set-output name=v::zwsp\n'.encode()),
    'ws_feff_mid': lambda: (w(O, b'x\n'), w(O, '﻿::set-output name=v::feffmid\n'.encode())),
    'ansi_prefix': lambda: w(O, b'\x1b[0m::set-output name=v::ansi\n'),
    'ansi_value': lambda: w(O, b'::set-output name=v::\x1b[31mred\x1b[0m\n'),
    # Many lines quickly, then a marker.
    'many': lambda: (w(O, b''.join(b'line %d\n' % i for i in range(100000))), w(O, b'DIFF::many.end=ok\n')),
}

if __name__ == '__main__':
    CASES[sys.argv[1]]()
