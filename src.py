import json, os
out = open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8')
for k, v in json.load(open('data.json', encoding='utf-8')).items():
    out.write('%s<<EOF_%s\n%s\nEOF_%s\n' % (k, k, v, k))
