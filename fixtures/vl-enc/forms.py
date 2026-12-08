import base64, json, os, re, shlex, sys, urllib.parse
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
