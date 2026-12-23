import sys,os; sys.path.insert(0,'tools')
from ino import I
i=I(); d=os.path.dirname(os.environ['GITHUB_ENV']); i.add(d)
print('DIFF::cmd='+' '.join(sorted(a+':'+n.split('_')[0] for _,a,n in i.read(3))))
