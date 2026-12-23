import sys,os,subprocess; sys.path.insert(0,'tools')
from ino import I
i=I(); i.add('.'); i.add('src')
open('n.tmp','w').write('x'); os.rename('n.tmp','n.txt'); os.chmod('n.txt',0o755); os.remove('n.txt')
os.utime('src/v.txt'); print('DIFF::ev='+' '.join(a+':'+n for _,a,n in i.read(1)))
subprocess.run(['git','status','--porcelain']); subprocess.run('true')
print('DIFF::quiet='+' '.join(a+':'+n for _,a,n in i.read(3)))
