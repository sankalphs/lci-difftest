package deploy

deny contains msg if {
	input.replicas < 2
	not input.name in data.single
	msg := sprintf("%s: %d replica", [input.name, input.replicas])
}

deny contains msg if {
	not startswith(input.image, "registry.example/")
	msg := sprintf("image %s", [input.image])
}
