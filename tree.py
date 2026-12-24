import os,sys,json,hashlib,stat
def ent(p):
    s=os.lstat(p)
    if stat.S_ISLNK(s.st_mode): return 'L '+os.readlink(p)
    if stat.S_ISDIR(s.st_mode): return 'D '+oct(s.st_mode&0o777)
    return 'F %o %d %s'%(s.st_mode&0o777,s.st_size,hashlib.md5(open(p,'rb').read()).hexdigest()[:8])
r={}
for a,b,c in os.walk('.'):
    if a=='.': b[:]=[x for x in b if x!='.git']
    for x in b+c:
        p=os.path.join(a,x); r[p]=ent(p)
import collections
g=collections.OrderedDict()
for p in sorted(r):
    k=p.split('/')[1]; g.setdefault(k,{})[p]=r[p]
for i,(k,v) in enumerate(g.items()):
    print('DIFF::tr_%s=%s'%(''.join(c if c.isascii() and c.isalnum() else '_' for c in k),json.dumps(v)))
