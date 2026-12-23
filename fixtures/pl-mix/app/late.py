import sys,time
time.sleep(6.5)
for i in range(20000): print('x'*100)
sys.stdout.flush()
open(sys.argv[1],'w').write('done')
