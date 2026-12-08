"""VL: derived forms of secrets and built-in regex masks. Dummy values only.

python findings/vl_gen.py write          # write fixtures/vl-* (no secret values in them)
python findings/vl_gen.py envfiles       # write <work>/vl-*.env for lci (Windows %TEMP% and WSL ~/difftest-work)
python findings/vl_gen.py setsecrets     # gh secret set VL_* on sankalphs/lci-difftest
python findings/vl_gen.py delsecrets     # delete them
python findings/vl_gen.py delenv         # delete the env files
"""
import os
import subprocess
import sys
import tempfile

REPO = 'sankalphs/lci-difftest'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Fake random values. None of them is a real credential.
ENC = {
    'VL_B0': 'vlB0>?k7Zr2x',            # 12 bytes (3k)
    'VL_B1': 'vlB1>?k7Zr2xW',           # 13 bytes (3k+1)
    'VL_B2': 'vlB2>?k7Zr2xWq',          # 14 bytes (3k+2)
    'VL_URL': 'vl url+p/q?r&s=t%u',
    'VL_JSON': 'vl"js\\on\tt/ab',
    'VL_XML': 'vl<x>&"q\'z',
    'VL_AMP': 'vlprefix&vlsuffix9',
    'VL_AMPP': 'vlpre6x&+Yvlpost6',
    'VL_DQ': '"vlquoted-123"',
    'VL_SQ': "vl'sq'val9",
    'VL_CASE': 'vlCaseMix77',
    'VL_ML': 'vl-ml-aaa\nvl-ml-bbb\nvl-ml-ccc',
    'VL_LONG': 'vlLong-7Hq2Xv9Lp3Wm5Ns8Kd4Rf6Tg1Yb0Zc7Je2Ua9Io3Pe5Ar8St4Dh6Fl1Gm0Bx7Cv2Nq',
    'VL_UNI': 'vl-caf\u00e9-\u00fc8',
}
SHORT = {
    'VL_S1': '^',
    'VL_S2': '}{',
    'VL_S3': 'k9v',
    'VL_W': 'build',
}
ALL = {**ENC, **SHORT}


def dq(v):
    return '"' + v.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t') + '"'


def env_text(d):
    return '# Dummy test values only (same as the VL_ repo secrets of sankalphs/lci-difftest).\n' + ''.join(
        f'{n}={dq(v)}\n' for n, v in d.items())


def w(path, text):
    path = os.path.join(ROOT, 'fixtures', path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def env_block(names, indent='      '):
    return ''.join(f'{indent}{n}: ${{{{ secrets.{n} }}}}\n' for n in names)


LENS = r'''import hashlib, os, sys
for n in sys.argv[1:]:
    v = os.environ.get(n, '').encode('utf-8')
    h = hashlib.sha256(v).hexdigest()[:10].translate(str.maketrans('abcdef', 'ghirst'))
    print('DIFF::len_' + n.lower().replace('vl_', '') + '=' + str(len(v)) + ':' + h, flush=True)
'''

FORMS = r'''import base64, json, os, re, shlex, sys, urllib.parse
from xml.sax.saxutils import escape as xesc
sys.stdout.reconfigure(encoding='utf-8')
def p(k, v):
    print(f'DIFF::{k}=[{v}]', flush=True)
E = os.environ
b64 = lambda b: base64.b64encode(b).decode()
for n in ('VL_B0', 'VL_B1', 'VL_B2'):
    s = E[n].encode(); k = n[3:].lower()
    p(k + '_b64', b64(s))
    p(k + '_b64nl', b64(s + b'\n'))
    p(k + '_sfx', b64(s + b'!tail'))
    for pre in (b'a', b'ab', b'abc', b'vluser:'):
        p(f'{k}_pre{len(pre)}', b64(pre + s))
        p(f'{k}_pre{len(pre)}sfx', b64(pre + s + b'!tail'))
    p(k + '_b64url', base64.urlsafe_b64encode(s).decode())
    p(k + '_nopad', b64(s).rstrip('='))
    p(k + '_b32', base64.b32encode(s).decode())
    p(k + '_hex', s.hex())
    p(k + '_up', s.decode().upper())
    p(k + '_low', s.decode().lower())
    p(k + '_rev', s.decode()[::-1])
v = E['VL_URL']
p('url_data', urllib.parse.quote(v, safe=''))
p('url_plus', urllib.parse.quote_plus(v, safe=''))
p('url_lowhex', re.sub(r'%[0-9A-F]{2}', lambda m: m.group(0).lower(), urllib.parse.quote(v, safe='')))
p('url_path', urllib.parse.quote(v))
p('url_js', urllib.parse.quote(v, safe="-_.!~*'()"))
p('url_json', json.dumps(v)[1:-1])
p('url_shq', shlex.quote(v))
v = E['VL_JSON']
p('json_esc', json.dumps(v)[1:-1])
p('json_slash', json.dumps(v)[1:-1].replace('/', '\\/'))
p('json_cmdline', v.replace('"', '\\"').replace('\t', '<TAB>'))
p('json_u0009', json.dumps(v)[1:-1].replace('\\t', '\\u0009'))
p('json_dq', json.dumps(v))
p('json_shq', shlex.quote(v).replace('\t', '<TAB>'))
v = E['VL_XML']
p('xml_esc', xesc(v, {'"': '&quot;', "'": '&apos;'}))
p('xml_html', __import__('html').escape(v))
p('xml_num', ''.join(f'&#{ord(c)};' if c in '<>&"\'' else c for c in v))
p('xml_json', json.dumps(v)[1:-1])
p('xml_url', urllib.parse.quote(v, safe=''))
p('xml_sq', v.replace("'", "''"))
p('xml_cmdline', v.replace('"', '\\"'))
for n in ('VL_AMP', 'VL_AMPP'):
    v = E[n]; k = n[3:].lower(); i = v.index('&')
    p(k + '_pre_amp', v[:i + 1])
    p(k + '_pre', v[:i])
    p(k + '_post', v[i + 1:])
    p(k + '_pre_amp2', v[:i + 2])
    p(k + '_post2', v[i + 2:])
    p(k + '_post3', v[i + 3:])
v = E['VL_DQ']
p('dq_trim', v.strip('"'))
p('dq_trim_one', v[1:])
v = E['VL_SQ']
p('sq_expr', v.replace("'", "''"))
p('sq_shq', shlex.quote(v))
p('sq_ps', v.replace("'", "`'"))
v = E['VL_CASE']
p('case_up', v.upper()); p('case_low', v.lower()); p('case_title', v.title())
v = E['VL_ML']
for i, l in enumerate(v.split('\n')):
    p(f'ml_line{i}', l)
p('ml_joined', ' | '.join(v.split('\n')))
p('ml_json', json.dumps(v)[1:-1])
p('ml_b64', b64(v.encode()))
p('ml_b64crlf', b64(v.replace('\n', '\r\n').encode()))
p('ml_url', urllib.parse.quote(v, safe=''))
print('DIFF::ml_crlf=[' + v.replace('\n', '\r\n') + ']', flush=True)
v = E['VL_LONG'].encode()
p('long_b64', b64(v))
for i, l in enumerate(base64.encodebytes(v).decode().split('\n')):
    if l:
        p(f'long_wrap{i}', l)
p('long_b64nl', b64(v + b'\n'))
v = E['VL_UNI']
p('uni_raw', v)
p('uni_json_ascii', json.dumps(v)[1:-1])
p('uni_json_raw', json.dumps(v, ensure_ascii=False)[1:-1])
p('uni_url', urllib.parse.quote(v, safe=''))
p('uni_b64', b64(v.encode()))
p('uni_up', v.upper())
p('uni_nfd', __import__('unicodedata').normalize('NFD', v))
p('uni_latin1_b64', b64(v.encode('latin-1')))
for k in ('J_JSON', 'J_UNI', 'J_XML', 'J_ML'):
    p('tojson_' + k[2:].lower(), E[k].replace('\n', '<LF>'))
'''

AMASK = r'''import base64, json, sys, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
def p(k, v):
    print(f'DIFF::{k}=[{v}]', flush=True)
v = 'vl-am-val/x+y z9>?&"q'
print('::add-mask::' + v, flush=True)
p('am_raw', v)
p('am_b64', base64.b64encode(v.encode()).decode())
p('am_b64nl', base64.b64encode(v.encode() + b'\n').decode())
p('am_pre1', base64.b64encode(b'a' + v.encode()).decode())
p('am_url', urllib.parse.quote(v, safe=''))
p('am_json', json.dumps(v)[1:-1])
p('am_xml', v.replace('&', '&amp;').replace('"', '&quot;').replace('>', '&gt;'))
p('am_cmdline', v.replace('"', '\\"'))
p('am_up', v.upper())
'''

OUTS = r'''import base64, os, urllib.parse
E = os.environ
s = E['VL_B1']
b = s.encode()
o = {
    'o_raw': s,
    'o_b64': base64.b64encode(b).decode(),
    'o_b64nl': base64.b64encode(b + b'\n').decode(),
    'o_pre1': base64.b64encode(b'a' + b).decode(),
    'o_up': s.upper(),
    'o_url': urllib.parse.quote(E['VL_URL'], safe=''),
    'o_json': E['VL_JSON'].replace('\\', '\\\\').replace('"', '\\"').replace('\t', '\\t'),
    'o_part': s[:4],
    'o_plain': 'vl-not-secret',
}
with open(E['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
    for k, v in o.items():
        f.write(f'{k}={v}\n')
for k, v in o.items():
    print(f'DIFF::len_{k}={len(v)}', flush=True)
'''

SHORTPY = r'''import base64, os, sys
sys.stdout.reconfigure(encoding='utf-8')
def p(k, v):
    print(f'DIFF::{k}=[{v}]', flush=True)
E = os.environ
b64 = lambda b: base64.b64encode(b).decode()
for n in ('VL_S1', 'VL_S2', 'VL_S3', 'VL_W'):
    s = E[n]; k = 'x' + str(['VL_S1', 'VL_S2', 'VL_S3', 'VL_W'].index(n))
    p(k + '_word', 'pre' + s + 'post')
    p(k + '_b64', b64(s.encode()))
    p(k + '_b64nl', b64(s.encode() + b'\n'))
    p(k + '_pre1', b64(b'a' + s.encode()))
    p(k + '_up', s.upper())
    p(k + '_hexlen', str(len(b64(s.encode()))))
p('w_words', 'rebuild building builder Build BUILD')
p('w_b64shift1', b64(b'uild'))
p('w_b64shift2', b64(b'ild'))
p('w_plain_ild', 'aWxk')
'''

RX = r'''import sys
sys.stdout.reconfigure(encoding='utf-8')
def p(k, v):
    print(f'DIFF::{k}=[{v}]', flush=True)
def raw(v):
    print('vlraw ' + v, flush=True)
A = 'aB3dE5fG7hJ9kL1mN2pQ4rS6tU8vW0xY2zA4cE6g'  # fake random alnum
cases = [
    ('url1', 'https://vluser:vlP4ss-x9@example.invalid/path'),
    ('url2', 'http://u:p@h.invalid'),
    ('url3', 'https://vluser@example.invalid/x'),
    ('url4', 'git+https://vluser:vlP4ss-x9@example.invalid/r.git'),
    ('url5', 'ftp://a:vlftp-pw7@h.invalid/'),
    ('url6', 'vluser:vlP4ss-x9@example.invalid'),
    ('url7', 'https://vluser:vl%40pw@example.invalid'),
    ('url8', 'https://:vltok-only@example.invalid'),
    ('url9', 'see https://vluser:vlP4ss-x9@example.invalid/x?y=1 end'),
    ('url10', 'redis://default:vlRedisPw1@h.invalid:6379'),
    ('url11', 'https://x-access-token:vlTok' + A[:20] + '@github.com/o/r'),
    ('pw1', 'Password: vl-colon-pw'),
    ('pw2', '"password":"vl-json-pw"'),
    ('pw3', 'PASSWORD=vl-up-pw;Server=x'),
    ('pw4', 'pwd=vl-pwd-1;uid=sa'),
    ('pw5', 'password=vl-pw-sp and more'),
    ('pw6', 'db_password=vl-dbpw'),
    ('pw7', 'user_pwd=vl-upwd'),
    ('pw8', 'Server=tcp:x;User ID=sa;Password=vl-conn-pw;Encrypt=true'),
    ('pw9', "password='vl quoted pw'"),
    ('pw10', '--password vl-flag-pw'),
    ('pw11', 'password=vl-amp-pw&user=bob'),
    ('pw12', 'x password=a'),
    ('pw13', 'pwd=;next'),
    ('pw14', 'PassWord=vlMixed'),
    ('pw15', 'password="vl dq pw";x=1'),
    ('pw16', 'pass:password=abc'),
    ('jwt1', 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9' + '.' + 'eyJzdWIiOiJ2bC1mYWtlIiwibmFtZSI6InZsIn0' + '.' + A[:43]),
    ('jwt2', 'Bearer ' + 'eyJhbGciOiJub25lIn0' + '.' + 'eyJ2bCI6MX0' + '.'),
    ('ghp', 'gh' + 'p_' + A[:36]),
    ('gho', 'gh' + 'o_' + A[:36]),
    ('ghs', 'gh' + 's_' + A[:36]),
    ('ghu', 'gh' + 'u_' + A[:36]),
    ('ghr', 'gh' + 'r_' + A[:36]),
    ('ghpat', 'github' + '_pat_' + A[:22] + '_' + (A + A)[:59]),
    ('ghs_old', 'v1.' + 'a' * 0 + '0123456789abcdef0123456789abcdef01234567'),
    ('npm', 'np' + 'm_' + A[:36]),
    ('aws', 'AK' + 'IA' + 'VLFAKE0123456789'[:16]),
    ('sas1', 'https://vlacct.blob.core.windows.net/c/b?sv=2022-11-02&ss=b&srt=sco&sp=rl&se=2030-01-01T00:00:00Z&sig=' + 'vlFakeSig0123' + '%2BAbC%3D'),
    ('sas2', 'sig=' + 'vlFakeSig0123AbCdEf%2Fx%3D'),
    ('sas3', 'SharedAccessSignature=sv=2022-11-02&sig=' + 'vlFakeSig9'),
    ('azkey', 'DefaultEndpointsProtocol=https;AccountName=vlacct;AccountKey=' + (A * 3)[:86] + '==;EndpointSuffix=core.windows.net'),
    ('slack', 'xo' + 'xb-' + '123456789012-123456789012-' + A[:24]),
    ('basic', 'Authorization: Basic ' + 'dmx1c2VyOnZscGFzcw=='),
    ('bearer', 'Authorization: Bearer vl-bearer-tok-' + A[:20]),
    ('apikey', 'api_key=vl-apikey-1'),
    ('secret', 'client_secret=vl-cs-1'),
    ('token', 'token=vl-tok-1'),
]
for k, v in cases:
    p(k, v)
for k, v in cases[:3] + cases[11:16]:
    raw(v)
'''


def wf(name, body):
    return f'name: {name}\non: push\n' + body


def write():
    names = list(ENC)
    w('vl-enc/README.md', 'VL: derived forms of secrets (dummy values).\n')
    w('vl-enc/lens.py', LENS)
    w('vl-enc/forms.py', FORMS)
    w('vl-enc/amask.py', AMASK)
    w('vl-enc/outs.py', OUTS)
    w('vl-enc/difftest.json', '{"lci_args": ["--parallel", "1", "--secret-file", "../vl-enc.env"]}\n')
    env = env_block(names, '      ') + (
        "      J_JSON: ${{ toJSON(secrets.VL_JSON) }}\n"
        "      J_UNI: ${{ toJSON(secrets.VL_UNI) }}\n"
        "      J_XML: ${{ toJSON(secrets.VL_XML) }}\n"
        "      J_ML: ${{ toJSON(secrets.VL_ML) }}\n")
    lens_args = ' '.join(names)
    w('vl-enc/.github/workflows/enc.yml', wf('enc', f'''jobs:
  enc:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    defaults:
      run:
        shell: bash
    env:
{env}    steps:
      - uses: actions/checkout@v4
      - run: python lens.py {lens_args}
      - run: python forms.py
      - run: python amask.py
      - name: after add-mask step
        run: |
          echo "DIFF::am_next_raw=[vl-am-val/x+y z9>?&\\"q]"
          echo "DIFF::names=[$(env | cut -d= -f1 | grep '^VL_' | sort | tr '\\n' ' ')]"
          printf 'DIFF::shq_url=[%q]\\n' "$VL_URL"
          printf 'DIFF::shq_json=[%q]\\n' "$VL_JSON"
          printf 'DIFF::b64cmd=[%s]\\n' "$(printf '%s' "$VL_B1" | base64)"
          printf 'DIFF::b64cmd_echo=[%s]\\n' "$(echo "$VL_B1" | base64)"
          echo "::warning::w_b64nl=[$(echo "$VL_B1" | base64)]"
      - run: echo "DIFF::ok=1"
'''))
    w('vl-enc/.github/workflows/outs.yml', wf('outs', f'''jobs:
  prod:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    env:
      VL_B1: ${{{{ secrets.VL_B1 }}}}
      VL_URL: ${{{{ secrets.VL_URL }}}}
      VL_JSON: ${{{{ secrets.VL_JSON }}}}
    outputs:
      o_raw: ${{{{ steps.s.outputs.o_raw }}}}
      o_b64: ${{{{ steps.s.outputs.o_b64 }}}}
      o_b64nl: ${{{{ steps.s.outputs.o_b64nl }}}}
      o_pre1: ${{{{ steps.s.outputs.o_pre1 }}}}
      o_up: ${{{{ steps.s.outputs.o_up }}}}
      o_url: ${{{{ steps.s.outputs.o_url }}}}
      o_json: ${{{{ steps.s.outputs.o_json }}}}
      o_part: ${{{{ steps.s.outputs.o_part }}}}
      o_plain: ${{{{ steps.s.outputs.o_plain }}}}
    steps:
      - uses: actions/checkout@v4
      - id: s
        shell: bash
        run: python outs.py
      - shell: bash
        env:
          S_B64: ${{{{ steps.s.outputs.o_b64 }}}}
          S_B64NL: ${{{{ steps.s.outputs.o_b64nl }}}}
          S_URL: ${{{{ steps.s.outputs.o_url }}}}
        run: |
          echo "DIFF::step_b64_len_${{{{ runner.os }}}}=${{#S_B64}}"
          echo "DIFF::step_b64nl_len_${{{{ runner.os }}}}=${{#S_B64NL}}"
          echo "DIFF::step_url_len_${{{{ runner.os }}}}=${{#S_URL}}"
  cons:
    needs: prod
    runs-on: ubuntu-latest
    env:
      VL_B1: ${{{{ secrets.VL_B1 }}}}
      VL_URL: ${{{{ secrets.VL_URL }}}}
      VL_JSON: ${{{{ secrets.VL_JSON }}}}
      O_RAW: ${{{{ needs.prod.outputs.o_raw }}}}
      O_B64: ${{{{ needs.prod.outputs.o_b64 }}}}
      O_B64NL: ${{{{ needs.prod.outputs.o_b64nl }}}}
      O_PRE1: ${{{{ needs.prod.outputs.o_pre1 }}}}
      O_UP: ${{{{ needs.prod.outputs.o_up }}}}
      O_URL: ${{{{ needs.prod.outputs.o_url }}}}
      O_JSON: ${{{{ needs.prod.outputs.o_json }}}}
      O_PART: ${{{{ needs.prod.outputs.o_part }}}}
      O_PLAIN: ${{{{ needs.prod.outputs.o_plain }}}}
    steps:
      - run: |
          for n in O_RAW O_B64 O_B64NL O_PRE1 O_UP O_URL O_JSON O_PART O_PLAIN; do
            v="${{!n}}"; echo "DIFF::needs_len_$n=${{#v}}"
          done
'''))
    # short secrets: own fixture, own secret file
    sn = list(SHORT)
    w('vl-short/README.md', 'VL: short secrets (dummy values).\n')
    w('vl-short/lens.py', LENS)
    w('vl-short/short.py', SHORTPY)
    w('vl-short/difftest.json', '{"lci_args": ["--parallel", "1", "--secret-file", "../vl-short.env"]}\n')
    w('vl-short/.github/workflows/short.yml', wf('short', f'''jobs:
  short:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    defaults:
      run:
        shell: bash
    env:
{env_block(sn)}    steps:
      - uses: actions/checkout@v4
      - run: python lens.py {' '.join(sn)}
      - run: python short.py
'''))
    # regex maskers: no secrets
    w('vl-rx/README.md', 'VL: built-in regex masks (fake values, no secrets).\n')
    w('vl-rx/rx.py', RX)
    w('vl-rx/difftest.json', '{"lci_args": ["--parallel", "1"]}\n')
    w('vl-rx/.github/workflows/rx.yml', wf('rx', '''jobs:
  rx:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: python rx.py
'''))
    print('written')


def work_dirs():
    win = os.path.join(tempfile.gettempdir(), 'lci-difftest-work')
    return win


def envfiles():
    win = work_dirs()
    os.makedirs(win, exist_ok=True)
    texts = {'vl-enc.env': env_text(ENC), 'vl-short.env': env_text(SHORT)}
    for fn, t in texts.items():
        with open(os.path.join(win, fn), 'w', encoding='utf-8', newline='\n') as f:
            f.write(t)
    # WSL: copy through a temp file in the scratch work dir
    for fn in texts:
        src = os.path.join(win, fn).replace('\\', '/')
        wsrc = '/mnt/' + src[0].lower() + src[2:]
        subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '-e', 'bash', '-c',
                        f'mkdir -p ~/difftest-work && cp "{wsrc}" ~/difftest-work/{fn}'],
                       check=True, env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('env files written')


def delenv():
    win = work_dirs()
    for fn in ('vl-enc.env', 'vl-short.env'):
        try:
            os.remove(os.path.join(win, fn))
        except FileNotFoundError:
            pass
        subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '-e', 'bash', '-c', f'rm -f ~/difftest-work/{fn}'],
                       env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('env files deleted')


def setsecrets():
    for n, v in ALL.items():
        for attempt in range(3):
            p = subprocess.run(['gh', 'secret', 'set', n, '-R', REPO], input=v.encode('utf-8'), capture_output=True)
            if p.returncode == 0:
                break
        print(n, 'ok' if p.returncode == 0 else p.stderr.decode(errors='replace'))


def delsecrets():
    for n in ALL:
        for attempt in range(3):
            p = subprocess.run(['gh', 'secret', 'delete', n, '-R', REPO], capture_output=True)
            if p.returncode == 0:
                break
        print(n, 'deleted' if p.returncode == 0 else p.stderr.decode(errors='replace').strip())


if __name__ == '__main__':
    {'write': write, 'envfiles': envfiles, 'setsecrets': setsecrets, 'delsecrets': delsecrets,
     'delenv': delenv}[sys.argv[1]]()
