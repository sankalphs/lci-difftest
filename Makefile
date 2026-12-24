# "test" and "gen" have no .PHONY: a folder named test makes make say "up to date"
all: gen/out.txt
gen/out.txt: proto/msg.txt
	mkdir -p gen && tr a-z A-Z < $< > $@
test:
	@echo "RAN make test"; exit 1
check:
	@echo "RAN make check"
.PHONY: check
