import base64, json, sys, urllib.parse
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
