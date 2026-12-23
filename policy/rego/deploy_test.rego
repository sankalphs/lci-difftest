package deploy_test

import data.deploy

test_single if count(deploy.deny) == 1 with input as {"name": "a", "replicas": 1, "image": "registry.example/a"} with data.single as []

test_image if count(deploy.deny) == 1 with input as {"name": "a", "replicas": 2, "image": "x/a"}
