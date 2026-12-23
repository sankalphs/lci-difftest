"""NU: YAML 1.2 loader for nu_reduce.py and nu_meta.py"""
import json, re
import yaml


class Y(yaml.SafeLoader):
    """YAML 1.2 booleans: `on` stays a string"""


Y.yaml_implicit_resolvers = {k: [q for q in v if q[0] != 'tag:yaml.org,2002:bool'] for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()}
Y.add_implicit_resolver('tag:yaml.org,2002:bool', re.compile('^(true|false|True|False)$'), list('tTfF'))


def load(p):
    d = yaml.load(open(p), Loader=Y)
    return json.loads(json.dumps(d))
