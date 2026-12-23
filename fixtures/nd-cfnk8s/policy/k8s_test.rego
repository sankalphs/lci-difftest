package k8s_test

import data.k8s
import rego.v1

dep(img, n) := {"kind": "Deployment", "metadata": {"name": "d"}, "spec": {"replicas": n, "template": {"spec": {"containers": [{"name": "c", "image": img}]}}}}

test_latest if count(k8s.deny) == 1 with input as [dep("a:latest", 2)]

test_replicas if count(k8s.deny) == 1 with input as [dep("a:1", 1)]

test_untagged if count(k8s.deny) == 1 with input as [dep("a", 2)]
