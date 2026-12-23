import os, sys, time, subprocess
O, E = sys.stdout.buffer, sys.stderr.buffer
def o(b): O.write(b if isinstance(b, bytes) else b.encode()); O.flush()
def e(b): E.write(b if isinstance(b, bytes) else b.encode()); E.flush()
def alt():
    for i in range(20): o(f'o{i}\n'); e(f'e{i}\n')
def altslow():
    for i in range(10): o(f'o{i}\n'); time.sleep(.05); e(f'e{i}\n'); time.sleep(.05)
def partial(): o('no newline'); e('err no newline')
def partial2(): o('part'); time.sleep(.3); e('errline\n'); time.sleep(.3); o('rest\n')
def long64():
    for n in (65534, 65535, 65536, 65537, 70000, 131072): o(f'{n}:' + 'x' * n + ':end\n')
def long1m(): o('A' * (1 << 20) + '\nafter\n')
def many(): o(''.join(f'l{i}\n' for i in range(20000)))
def empty(): o('\n\na\n\n\nb\n   \n\t\nc\n\n\n')
def cr(): o('10%\r20%\r30%\ndone\n' + 'a\r\nb\r\n' + 'c\r\r\nd\n\re\n')
def crtail(): o('p1\rp2\r'); time.sleep(.2); o('p3\r\nx\r')
def tabs(): o('a\tb\n\tlead\ntrail  \t\n  lead2\n')
def ctrl(): o(b''.join(b'c%02x:' % i + bytes([i]) + b':\n' for i in range(32) if i not in (10, 13)) + b'c7f:\x7f:\n' + '\u0085|\u2028|\u2029|\u200b|\ufeff|\u00a0|\u0080\n'.encode())
def ansi(): o('\x1b[31mred\x1b[0m\n\x1b[1;32mgreen\x1b[m x\n\x1b]8;;http://e.x\x1b\\link\x1b]8;;\x1b\\\n\x1b[2K\x1b[1Gprog\n\x1b[0m\n')
def badutf(): o(b'a\xffb\n\xc3\n\xe2\x82\n\xf0\x9f\x98x\n\xed\xa0\x80\n\xc0\xaf\nok\xe9\n')
def bom(): o(b'\xef\xbb\xbfbom1\n\xef\xbb\xbfbom2\n'); e(b'\xef\xbb\xbfebom\n')
def utf16(): o('\ufeffhello\nworld é\n'.encode('utf-16-le'))
def utf16nobom(): o('hello\nworld\n'.encode('utf-16-le'))
def emoji():
    b = 'x😀y é ﷽ 👨‍👩‍👧\n'.encode()
    for c in b: o(bytes([c])); time.sleep(.005)
def group(): o('::group::G1\nin1\n::group::G2\nin2\n::endgroup::\n::endgroup::\nout\n::endgroup::\n::group::\nx\n::endgroup::tail\n::group::a%0Ab%25c%3A\ny\n::endgroup::\n')
def debug(): o('::debug::dbg text\n::debug::\n##[debug]legacy dbg\nafter\n')
def ann(): o('::notice::n1\n::warning file=a.py,line=3,title=T::w1\n::error::e1%0Ae2%25 x\n::error::\n::warning::  \n::notice title=only::\n::ERROR::upper\n::error::a%3Ab%2Cc\n')
def blanks(): o('  ::warning::lead\n\t::error::tab\nmid ::error::text\n::error ::sp\n:: error::x\n::error\n::error:\n:::error::x\n::error:: lead blank  \n')
def unknown(): o('::foo::bar\n::foo a=b::bar\n##[foo]bar\n##[section]sec\n##[command]cmd\n##[error]lerr\n##[warning]lwarn\n##[notice]lnot\nmid ##[error]lmid\n##[group]lg\nz\n##[endgroup]\n##[error file=a;line=2]m%5Dx%3By%0Az\n')
def echo(): o('::echo::on\n::set-output name=a::b\n::add-mask::zzzqq1\n::warning::w\n::debug::d\n::group::g\n::endgroup::\n::echo::off\n::set-output name=a::c\nzzzqq1\n')
def stop(): o('::stop-commands::tok12345\n::warning::no\n::group::no\n##[error]no\ntok12345\n::tok12345::\n::warning::yes\n')
def nul(): o(b'a\0b\n\0\n\0\0lead\n')
def x1f(): o('unit\x1fsep\x1ers\x1dgs\n')
C = {k: v for k, v in list(globals().items()) if callable(v) and k not in 'oe' and k not in ('os',)}
if __name__ == '__main__':
    k = sys.argv[1]; print('@@' + k, flush=True); time.sleep(.3); C[k]()
