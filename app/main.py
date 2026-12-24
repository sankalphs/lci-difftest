import yaml  # not in requirements.txt: a planted bug

print(yaml.safe_load("a: 1"))
