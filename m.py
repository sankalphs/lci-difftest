import base64,json,urllib.parse,html,sys
S=[('a',"nqs a&b=c/d+e"),('b','nqs"q<x>\'y'),('c','nqspl;in$(x)`t'),('d','"nqsquoted"'),('e','nqs\\back\\slash'),('f','nqs\u00e9\u4e2d-uni'),('g','nqsabcdef'),('h','nqs%41%25x'),('i','NqsMiXed')]
def forms(s):
    b=s.encode()
    yield 'raw',s
    yield 'up',s.upper()
    yield 'quote',urllib.parse.quote(s,safe='')
    yield 'quotep',urllib.parse.quote_plus(s)
    yield 'quotel',urllib.parse.quote(s,safe='').lower()
    yield 'uri',urllib.parse.quote(s,safe="~()*!.'")
    yield 'json',json.dumps(s,ensure_ascii=False)[1:-1]
    yield 'jsona',json.dumps(s)[1:-1]
    yield 'xml',html.escape(s,quote=False)
    yield 'xmlq',html.escape(s)
    yield 'xmla',s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;').replace("'",'&apos;')
    yield 'expr',s.replace("'","''")
    yield 'cmd',s.replace('\\"','\\\\"').replace('"','\\"')
    yield 'trimq',s.strip('"')
    yield 'b64',base64.b64encode(b).decode()
    yield 'b64s1',base64.b64encode(b'x'+b).decode()
    yield 'b64s2',base64.b64encode(b'xy'+b).decode()
    yield 'b64u',base64.urlsafe_b64encode(b).decode()
    yield 'b64user',base64.b64encode(b'user:'+b).decode()
    yield 'b64pre',base64.b64encode(b'ab:'+b).decode()
    yield 'b64nl',base64.b64encode(b+b'\n').decode()
    yield 'hex',b.hex()
    yield 'ps1',s.split('&')[0]
    yield 'ps2',s.split('&')[-1]
    yield 'rev',s[::-1]
    yield 'data',s.replace('%','%25')
if sys.argv[1]=='mask':
    for k,s in S: print('::add-mask::'+s.replace('%','%25').replace('\r','%0D').replace('\n','%0A'))
else:
    for k,s in S:
        for n,f in forms(s): print('DIFF::m_%s_%s=[%s]'%(k,n,f))
        print('DIFF::m_%s_out=pre%spost %s,%s'%(k,s,s,s+s))
