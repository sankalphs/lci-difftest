package k8s

import rego.v1

deny contains msg if {
	some r in input
	r.kind == "Deployment"
	some c in r.spec.template.spec.containers
	endswith(c.image, ":latest")
	msg := sprintf("%s uses a latest tag", [c.name])
}

deny contains msg if {
  some r in input
	r.kind == "Deployment"
	r.spec.replicas < 2
	msg := sprintf("%s needs 2 replicas", [r.metadata.name])
}
