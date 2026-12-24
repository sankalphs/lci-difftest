schema_gen.sh: schema.txt
	@echo "generate $@"
	@echo "echo $$(cat schema.txt)" > $@

grammar_tab.txt: grammar.y
	my-bison -o $@ $<
