SCHEMAS := $(wildcard schema/*.json)
GEN := $(SCHEMAS:schema/%.json=gen/%.sql)

.PHONY: all check
all: $(GEN)

gen/%.sql: schema/%.json tools/gen.py
	python3 tools/gen.py $< > $@
	@echo "generated $@"

check: all
	git diff --exit-code --stat -- gen
