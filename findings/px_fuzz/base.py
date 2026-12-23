from pxlib import *; import gen
c={}
for s in gen.SEEDS:
    g=gen.gen(s); k,t=next(g); c[k]=t

L,O=lci(c),oracle(c)
for k in c: print(k,L[k],'\n   ',O[k])
