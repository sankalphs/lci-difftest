AWK = gawk
CASES = sales top json
-include local.mk
test: $(CASES:%=build/%.done) build/sales.json
	@sort -o build/results.tsv build/results.tsv; ! grep FAIL build/results.tsv
build/sales.json: data/sales.csv lib/csv.awk | build
	$(AWK) -v OUT=json -f sales.awk $< > $@
build/%.done: %.case data/sales.csv lib/csv.awk sales.awk | build
	@sh ./$< > build/$*.txt 2>&1; \
	if diff -u expected/$*.txt build/$*.txt; then r=ok; else r=FAIL; echo "::error file=awk/$<,title=golden $*::output differs"; fi; \
	printf '%s\t%s\n' $* $$r >> build/results.tsv; touch $@
build:
	@mkdir -p build
lint: | build
	@$(AWK) --lint -v OUT=text -f sales.awk data/sales.csv 2>&1 > /dev/null | grep -v extension > build/lint.txt; \
	sed -n 's/^gawk: \([^:]*\):\([0-9]*\):.* warning: \(.*\)/::error file=awk\/\1,line=\2::\3/p' build/lint.txt; test ! -s build/lint.txt
.PHONY: test lint
