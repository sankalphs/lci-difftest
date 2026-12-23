import random,sys,json
seed=int(sys.argv[1]); n=int(sys.argv[2]); R=random.Random(seed)
S=['t','u','a','b','c','B','.hid','e','empty','s p','lib','node_modules','p','dist','.cache','v','la','lu','loop','*','**','*','**','?','[ab]','[!a]','[^a]','[a-c]','.*','*.txt','1.txt','2.txt','3.*','*.{txt,md}','{a,b}','\\{a,b\\}','[x]','[[]x]','x','x.y.txt','*.t?t','b*','b[-_]*','*-*','[*]','a*b','**.txt','***','lr.txt','broken.txt','+(a|b)','@(a|b)','!(a)','[[:alpha:]]','[]a]','[a','\\a','.env','root.txt','app.js*','é.txt','?.txt','!n.txt','#c.txt','[!.]*','*.TXT']
def pat():
    k=R.randint(1,4); s=[R.choice(S) for _ in range(k)]
    if R.random()<.75: s=[R.choice(['t','t','t','u','*','**','./t'])]+s
    p='/'.join(s)
    if R.random()<.12: p+='/'
    if R.random()<.08: p='$WS/'+p
    return p
out=[]
for i in range(n):
    m=R.choice([1,1,1,2,2,3,4]); L=[]
    for j in range(m):
        q=pat()
        if j and R.random()<.5: q=R.choice(['!','! ','!!'])[:R.choice([1,1,2])]+q
        elif R.random()<.03: q='!'+q
        L.append(q)
    out.append('\n'.join(L))
json.dump(out,open(sys.argv[3],'w'),ensure_ascii=False)
