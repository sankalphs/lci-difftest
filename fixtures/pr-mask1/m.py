import sys, time, json, base64, urllib.parse
def w(s, t=0):
    sys.stdout.buffer.write(s if isinstance(s, bytes) else s.encode()); sys.stdout.flush(); time.sleep(t)
def esc(s): return s.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
def pesc(s): return esc(s).replace(':', '%3A').replace(',', '%2C')
def mask(s): w('::add-mask::' + esc(s) + '\n')
P = 'pw%41/x=7&k'       # a value with % (as core.setSecret + core.error print it)
def pct():
    mask(P)
    w('plain ' + P + '\n')
    w('escaped-text ' + esc(P) + '\n')
    for c in ('error', 'warning', 'notice', 'group', 'debug'): w(f'::{c}::token {esc(P)} bad\n')
    w('::endgroup::\n')
    w(f'::error title=T,file=a.py::in {esc(P)}\n')
    w('##[error]legacy ' + P.replace('%', '%25') + '\n')
    w('##[group]legacy ' + P.replace('%', '%25') + '\n##[endgroup]\n')
def semi():
    mask('ab;cd]ef/g')
    w('plain ab;cd]ef/g\n##[error]x ab%3Bcd%5Def/g y\n##[group]x ab%3Bcd%5Def/g y\n##[endgroup]\n')
def multi():
    mask('line one\n  line two  \nab\n\nthree')
    w('line one\n  line two  \nab x\nthree\n::error::line one%0A  line two  %0Aab\n' + 'two only line two\n')
    w(repr('line one\n  line two  \nab\n\nthree') + '\n' + json.dumps('line one\n  line two  \nab\n\nthree') + '\n')
def b64():
    s = 'S3cretValue-42é'; mask(s)
    for i in range(4): w(base64.b64encode(b'u' * i + s.encode() + b'zz') .decode() + '\n')
    w(base64.b64encode(s.encode()).decode() + '\n' + base64.urlsafe_b64encode(s.encode()).decode() + '\n' + s.encode().hex() + '\n')
    w(json.dumps(s) + '\n' + urllib.parse.quote(s) + '\n' + s.upper() + '\n' + s[::-1] + '\n')
def jsn():
    s = 'q"uo\\te\'s<a>&b\tz1/é'; mask(s)
    w(s + '\n' + json.dumps(s) + '\n' + json.dumps(s, ensure_ascii=False) + '\n' + json.dumps(json.dumps(s, ensure_ascii=False)) + '\n' + repr(s) + '\n')
    w(urllib.parse.quote(s, safe='') + '\n' + urllib.parse.quote_plus(s) + '\n' + s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;') + '\n')
    w(s.replace("'", "''") + '\n' + s.replace("'", "'\\''") + '\n')
def split():
    mask('splitsecret99')
    w('a splitse', .5); w('cret99 b\n')
    w('a splitse\ncret99 b\n'); w('a splitse\rcret99\n')
    w('x' * 65530 + 'splitsecret99' + 'y' * 10 + '\n')
    w('z' * 65530, .4); w('splitsecret99\n')
    w('spl\x1b[1mitsecret99\n')
def overlap():
    mask('abcdef'); mask('defghi'); mask('cde')
    w('abcdefghi\nabcde\nXabcdefdefghiY\nabcdef abcdef\nabcdefabcdef\n')
def short():
    mask('7'); mask('e'); w('17 elephants 7e7\n'); 
def later():
    w('early latesecret1\n'); mask('latesecret1'); w('after latesecret1\n')
def crlfmask():
    w('::add-mask::crsecret1%0D%0Acrsecret2\r\n'); w('crsecret1 crsecret2\n')
def nul():
    mask('nu\0lsec'); w(b'nu\0lsec\nnulsec\n')
def bad():
    w(b'::add-mask::ba\xffdsec\n'); w(b'ba\xffdsec\nba\xfedsec\n'); w('ba\ufffddsec\n')
def lead():
    w('::add-mask::  padsec  \n'); w('padsec|  padsec  |\n')
def ucase():
    mask('Nfc\u00e9sec'); w('Nfc\u00e9sec\nNfce\u0301sec\nnfc\u00e9sec\n')
def tailesc():
    mask(P); w('::error::first ' + esc(P) + '\nlast ' + P + '\n'); sys.exit(4)
if __name__ == '__main__':
    k = sys.argv[1]; print('@@' + k, flush=True); time.sleep(.3); globals()[k]()
