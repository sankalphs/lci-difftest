import sys,time
f,t,n=sys.argv[1],sys.argv[2],int(sys.argv[3])
for i in range(200):
    try:
        if open(f).read().count(t)>=n: print('DIFF::saw '+t); sys.exit()
    except FileNotFoundError: pass
    time.sleep(.1)
print('DIFF::missed '+t); print(open(f).read()); sys.exit(1)
