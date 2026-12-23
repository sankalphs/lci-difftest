import subprocess,collections
g=collections.OrderedDict((('feat','Features'),('fix','Fixes')))
log=subprocess.run(['git','log','--reverse','--no-merges','--format=%s'],capture_output=True,text=True,check=True).stdout.splitlines()
print('# Changelog\n')
for k,t in g.items():
    x=[l.split(': ',1)[1] for l in log if l.split('(')[0].split(':')[0]==k and ': ' in l]
    if x: print('## '+t+'\n'); [print('- '+i) for i in x]; print()
