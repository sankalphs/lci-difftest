import json,os
for k,(p,f) in json.load(open('c.json')).items():
    print('DIFF::back_%s=%s'%(k,os.path.exists(f)))
