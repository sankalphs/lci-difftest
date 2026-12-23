# planted: MODE is not a prerequisite, as compiler flags in many Makefiles
app.txt: src/app.in
	sed 's/@MODE@/$(MODE)/' $< > $@
	@echo rebuilt
