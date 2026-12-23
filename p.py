import os,json
print('DIFF::%s=%s' % (os.environ['K'], json.dumps(os.environ['V'])))
