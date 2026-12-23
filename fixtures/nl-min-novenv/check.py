import yaml

assert yaml.safe_load("a: 1") == {"a": 1}
print("ok")
