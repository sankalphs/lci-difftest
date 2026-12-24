TAG ?= local
NAME ?= nobody

build:
	go build -ldflags "-X main.tag=$(TAG)" -o bin/greet .

hello:
	@echo "DIFF::make=$(NAME)"
