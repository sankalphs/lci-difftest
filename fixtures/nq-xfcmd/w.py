import sys,os
f,var,p,t=sys.argv[1:5]
t=t.replace('@16LE','').replace('@16BE','')
b=eval("b'''"+t+"'''").replace(b'@',p.encode())
if t.endswith(r'\xff\xfe'): b=b'\xff\xfe'+(p+'A=wide\n').encode('utf-16-le')
if t.endswith(r'\xfe\xff'): b=b'\xfe\xff'+(p+'A=wide\n').encode('utf-16-be')
open(os.environ[var],'ab').write(b)
