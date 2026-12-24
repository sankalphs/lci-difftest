import os,sys,json
d,pre=sys.argv[1:3]
r=[]
for a,b,c in os.walk(d):
    for x in b+c: r.append(os.path.relpath(os.path.join(a,x),d))
r.sort()
print('DIFF::'+pre+'='+json.dumps(r))
